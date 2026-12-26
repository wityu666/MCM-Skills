"""Read paired, time-stamped losses without silently altering the evaluation set.

The estimand is a mean baseline minus candidate loss, positive is improvement.
Each experimental unit belongs to one role. A role is independent only if the
caller chose defensible units, an origin and a holdout before observing outcomes.
"""
import csv
from collections import defaultdict
from math import fsum,isfinite
from numbers import Integral,Real
from pathlib import Path
import numpy as np

FIELDS=('key','unit','origin','available','target','role','baseline','candidate')


def read_pairs(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        reader=csv.reader(f)
        try: hdr=next(reader)
        except StopIteration as e:raise ValueError('empty CSV') from e
        if tuple(hdr)!=FIELDS:raise ValueError('required columns and order: '+','.join(FIELDS))
        records=[]
        for values in reader:
            if len(values)!=len(FIELDS):raise ValueError('ragged row')
            r=dict(zip(hdr,values))
            for k in ('origin','available','target'):
                r[k]=int(r[k])
            for k in ('baseline','candidate'):
                r[k]=float(r[k])
            records.append(r)
    return records


def _integer(x):
    if isinstance(x,(bool,np.bool_)) or not isinstance(x,Integral):
        raise ValueError('expected an integer time, block count or seed')
    return int(x)


def _num(x):
    if isinstance(x,(bool,np.bool_)) or not isinstance(x,Real) or not isfinite(x) or x<0:
        raise ValueError('expected finite nonnegative losses')
    return float(x)


def _summary(rows):
    by_group=defaultdict(list)
    for r in rows:by_group[r['unit']].append(r)
    groups=[]
    for name,group in sorted(by_group.items()):
        n=len(group)
        base=fsum(r['baseline'] for r in group)/n
        alt=fsum(r['candidate'] for r in group)/n
        delta=fsum(r['baseline']-r['candidate']for r in group)/n
        groups.append(dict(unit=name,n=n,baseline=base,candidate=alt,gain=delta))
    if not groups:return None
    return dict(rows=len(rows),units=len(groups),baseline=fsum(r['baseline']for r in rows)/len(rows),
                candidate=fsum(r['candidate']for r in rows)/len(rows),
                row_gain=fsum(r['baseline']-r['candidate']for r in rows)/len(rows),
                unit_gain=fsum(q['gain'] for q in groups)/len(groups),
                improved=sum(q['gain']>0 for q in groups),
                tied=sum(q['gain']==0 for q in groups),
                worse=sum(q['gain']<0 for q in groups),
                worst_gain=min(q['gain'] for q in groups),by_unit=groups)


def compare(records,*,locked_at,test_reused=False,draws=0,seed=0,block_length=None):
    """Pair nonnegative scores already calculated on identical forecast targets.

    origin, available, target and locked_at are integer ticks in a shared clock.
    available is the latest as-of timestamp of *any* feature, label, preprocessing,
    fitting or tuning artifact used to generate either prediction. target is the
    label release tick; it must be strictly after the forecast origin. Use one row
    per experimental observation. A unique key must mark each aligned target.
    Unit summaries get equal weight. Bootstrap, if requested, is a diagnostic:
    resample independent units, or blocks of consecutive equal-spaced units.
    """
    lock=_integer(locked_at)
    draws=_integer(draws);seed=_integer(seed)
    if type(test_reused) is not bool or draws<0 or seed<0 or (draws and draws<100):
        raise ValueError('require explicit bool, nonnegative seed, 0 or >=100 resamples')
    if block_length is not None and (_integer(block_length)<1 or not draws):
        raise ValueError('a positive block length requires resampling')
    keys=set();units={};test=[];validation=[]
    for r in records:
        if not isinstance(r,dict) or set(r)!=set(FIELDS):raise ValueError('invalid fields')
        if not all(isinstance(r[k],str)and r[k]and r[k].strip()==r[k]for k in ('key','unit','role')):
            raise ValueError('invalid key, unit or role')
        if r['key'] in keys:raise ValueError('duplicate aligned observation')
        keys.add(r['key'])
        if units.setdefault(r['unit'],r['role'])!=r['role']:raise ValueError('unit crosses the split')
        at,seen,truth=(_integer(r[k])for k in ('origin','available','target'))
        if not seen<=at<truth:raise ValueError('unavailable input or already known target')
        row={**r,'baseline':_num(r['baseline']),'candidate':_num(r['candidate'])}
        if r['role']=='validation':
            if truth>lock:raise ValueError('validation truth not available at lock')
            validation.append(row)
        elif r['role']=='test':
            if at<lock:raise ValueError('test origin precedes lock')
            test.append(row)
        else:raise ValueError('unknown role')
    ctx=dict(test=_summary(test),validation=_summary(validation),locked_at=lock,
             test_reused=test_reused,interval=None,interval_status='NOT_REQUESTED')
    if not test:
        ctx.update(status='NO_TEST_ROWS',interval_status='NOT_ESTIMABLE')
        return ctx
    ctx['status']='DESCRIPTIVE_ONLY' if test_reused else 'LOCKED_COMPARISON'
    # A tuned-on-test run can still be described but never gains a holdout interval.
    if not draws:return ctx
    if test_reused:
        ctx.update(interval_status='REUSED_EVALUATION')
        return ctx
    units=ctx['test']['by_unit']
    n=len(units)
    if block_length is not None:
        times=defaultdict(set)
        for row in test:times[row['unit']].add(row['origin'])
        if any(len(t)!=1 for t in times.values()):
            raise ValueError('blocks require one origin per time unit')
        units=sorted(units,key=lambda x:min(times[x['unit']]))
        order=[min(times[x['unit']])for x in units]
        if n>1 and (len(set(order))!=n or len({b-a for a,b in zip(order,order[1:])})!=1):
            raise ValueError('blocks require distinct regularly spaced time units')
    b=block_length or 1
    if n<2*b:
        ctx.update(interval_status='TOO_FEW_UNITS')
        return ctx
    values=np.array([u['gain']for u in units],float)
    rng=np.random.default_rng(seed)
    deltas=np.empty(draws,float);width=(n+b-1)//b
    for j in range(draws):
        starts=rng.integers(0,n-b+1,width)
        idx=(starts[:,None]+np.arange(b)).ravel()[:n]
        deltas[j]=values[idx].mean()
    if not np.isfinite(deltas).all():raise ValueError('rescale losses')
    ctx.update(interval_status='EXPLORATORY',interval=dict(
        method='moving blocks' if block_length is not None else 'whole units',
        size=b,draws=draws,seed=seed,estimand='equal unit mean gain',
        limits=np.quantile(deltas,[.025,.975]).tolist()))
    return ctx
