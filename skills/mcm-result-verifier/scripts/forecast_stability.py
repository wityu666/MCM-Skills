"""Decision-time audit and conservative validation-only selection for MCM forecasts.

Rows carry one target per group member and origin, plus matched predictions
on the same scale. Outcomes are never used to select a method after lock.
A positive gain means lower MAE than the declared reference. No significance
or exchangeability is inferred from a deterministic leave-one-period audit.
"""
from collections import defaultdict
import csv
import json
import argparse
from math import fsum, isfinite
from numbers import Integral,Real
from pathlib import Path
import sys

FIELDS=('unit','origin','available','target','released','role','actual','baseline','candidate')


def _number(v):
    if isinstance(v,bool) or not isinstance(v,Real) or not isfinite(v):
        raise ValueError('Every matched score needs a finite real value')
    return float(v)


def _tick(v):
    if isinstance(v,bool) or not isinstance(v,Integral) or abs(v)>=2**53:
        raise ValueError('Use exact integer time indices')
    return int(v)


def _rows(records,lock):
    seen=set()
    truth={}
    splits={}
    for row in records:
        if not isinstance(row,dict) or set(row)!=set(FIELDS):
            raise ValueError('Expected one matched forecast record with the documented fields')
        unit=row['unit']
        if not isinstance(unit,str) or not unit.strip() or unit.strip()!=unit:
            raise ValueError('Give a stable nonblank series or item ID')
        at,known,t,release=(_tick(row[k])for k in FIELDS[1:5])
        if not known<=at<t<=release:raise ValueError('Check feature, origin, target and truth-release order')
        if t-at>=2**53:raise ValueError('Use an exact integer forecast horizon')
        if row['role'] not in ('validation','test'):raise ValueError('Unknown split')
        if (row['role']=='validation'and release>lock)or(row['role']=='test'and at<lock):
            raise ValueError('The decision time must separate mature validation labels from test origins')
        if splits.setdefault(at,row['role'])!=row['role']:raise ValueError('One origin cannot cross alternative splits')
        key=unit,at,t
        if key in seen:raise ValueError('Duplicate unit, origin and target')
        seen.add(key)
        y,b,c=(_number(row[k])for k in FIELDS[6:])
        if truth.setdefault((unit,t),(y,release))!=(y,release):
            raise ValueError('A unit and target must share a single evaluation vintage')
        yield dict(unit=unit,origin=at,available=known,target=t,released=release,
                   role=row['role'],actual=y,baseline=b,candidate=c)


def _blend(b,c,w):
    return _number((1-w)*b+w*c)


def _mean(xs):
    vals=list(xs)
    if not vals:raise ValueError('Empty group')
    return _number(fsum(vals)/len(vals))


def _overlap_check(origins, gains, h):
    """Omit every forecast window intersecting one reference window.

    Windows are (origin, origin+h]. Adjacent disjoint blocks are kept.
    Return no minimum if any deletion has an empty complement. The
    computation is origin-equal and describes fixed (not refitted) forecasts.
    """
    from bisect import bisect_left, bisect_right
    n = len(gains)
    # The operands are finite binary64 values. An exact common scale keeps
    # cancellation in a deleted block from changing the sign of its remainder.
    fractions = [float(d).as_integer_ratio() for d in gains]
    scale = max(b for _, b in fractions)
    prefix = [0]
    for a, b in fractions:
        prefix.append(prefix[-1] + a * (scale // b))
    sizes, kept = [], []
    for t in origins:
        lo = bisect_right(origins, t-h)
        hi = bisect_left(origins, t+h)
        nleft = lo+n-hi
        sizes.append(hi-lo)
        if not nleft:
            kept.append(None)
            continue
        total = prefix[lo] + prefix[-1] - prefix[hi]
        kept.append(_number(total / (scale*nleft)))
    if not all(x is not None for x in kept):
        return dict(min_without_window=None, critical_window=None, max_origins_removed=max(sizes))
    worst = min(range(n), key=kept.__getitem__)
    return dict(min_without_window=kept[worst], critical_window=origins[worst],
                max_origins_removed=max(sizes))


def _summary(rows,w,tol):
    if not rows:return None
    groups=defaultdict(list)
    for r in rows:
        y,b,c=r['actual'],r['baseline'],r['candidate']
        base=_number(abs(y-b));err=_number(abs(y-_blend(b,c,w)))
        groups[r['origin']].append((base,err,_number(base-err)))
    bins=[]
    members=defaultdict(list)
    for r in rows:
        y,b,c=r['actual'],r['baseline'],r['candidate']
        members[r['unit']].append(abs(y-b)-abs(y-_blend(b,c,w)))
    for k,pairs in sorted(groups.items()):
        b,c,d=map(_mean,zip(*pairs))
        bins.append(dict(origin=k,n=len(pairs),baseline=b,candidate=c,gain=d))
    changes=[x['gain']for x in bins]
    total=fsum(changes);n=len(changes)
    # Subtraction from an already rounded sum can erase the entire remainder.
    # Retain compensation around the largest contribution.
    loo=[_number(fsum((total,-v))/(n-1))for v in changes] if n>1 else []
    if loo:
        pos=max(range(n),key=lambda j:abs(changes[j]))
        loo[pos]=_mean(changes[:pos]+changes[pos+1:])
    for i,v in enumerate(loo):bins[i]['without_origin']=v
    g=_number(total/n)
    row=_mean(t[2]for v in groups.values()for t in v)
    ids=sorted(members)
    member_means={k:_mean(members[k])for k in ids}
    weak=min(ids,key=lambda u:member_means[u])
    # Each series receives one vote. Removing the largest gain minimizes
    # the mean over the remaining units, also on an unbalanced panel.
    # Sum the remaining contributions directly to avoid cancellation.
    strongest=max(ids,key=lambda k:member_means[k])
    without_unit=(_mean(member_means[k] for k in ids if k!=strongest) if len(ids)>1 else None)
    unit_sensitive=None if without_unit is None else without_unit<=tol
    worst=min(bins,key=lambda a:a['gain'])
    horizon=rows[0]['target']-rows[0]['origin']
    if any(t['target']-t['origin']!=horizon for t in rows):raise ValueError('Mixed forecast horizons')
    gap=min((v['origin']-u['origin']for u,v in zip(bins,bins[1:])),default=None)
    return dict(n=len(rows),origins=n,horizon=horizon,units=len(ids),
                baseline_mae=_mean(r['baseline']for r in bins),candidate_mae=_mean(r['candidate']for r in bins),
                origin_gain=g,row_gain=row,unit_gain=_mean(member_means.values()),
                worst_unit=weak,worst_unit_gain=member_means[weak],
                critical_unit=strongest if len(ids)>1 else None,min_without_unit=without_unit,
                unit_omission_sensitive=unit_sensitive,
                worst_origin=worst['origin'],worst_target=worst['origin']+horizon,worst_origin_gain=min(changes),
                members_improved=sum(v>tol for v in member_means.values()),
                members_worse=sum(v< -tol for v in member_means.values()),
                members_tied=sum(abs(v)<=tol for v in member_means.values()),
                by_unit=[dict(unit=k,n=len(members[k]),gain=member_means[k])for k in ids],
                positive=sum(v>tol for v in changes),negative=sum(v< -tol for v in changes),
                tied=sum(abs(v)<=tol for v in changes),min_without=min(loo,default=None),
                flips=[bins[i]['origin']for i,x in enumerate(loo)if (x>tol)!=(g>tol)],
                overlapping=gap is not None and gap<horizon,
                nonoverlap_chain=_spaced([b['origin']for b in bins],horizon),by_origin=bins,
                **_overlap_check([b['origin'] for b in bins],changes,horizon))


def _spaced(origins,h):
    count=0;latest=None
    for t in origins:
        if latest is None or t>=latest+h:count+=1;latest=t
    return count


def _weights(weights):
    w=[_number(x)for x in weights]
    if not w or len(set(w))!=len(w)or min(w)<0 or max(w)>1 or 0. not in w or 1. not in w:
        raise ValueError('Give distinct blend weights in [0,1], including both endpoints')
    return sorted(w)


def _evidence(diag, minimum, tol):
    """State what has been observed, independently of the selection rule."""
    if not diag:return 'NO_SCORE'
    if diag['nonoverlap_chain']<minimum:return 'LIMITED_SUPPORT'
    if diag['origin_gain']<=tol:return 'NO_MEAN_GAIN'
    if min(diag['unit_gain'],diag['row_gain'])<=tol:return 'WEIGHTING_SENSITIVE'
    if diag['min_without'] is None or diag['min_without']<=tol:return 'OMISSION_UNSTABLE'
    if diag['members_worse']:return 'SOME_UNITS_WORSE'
    return 'DESCRIPTIVE_GAIN'


def evaluate(records, *, locked_at, weights=(0,.25,.5,.75,1), minimum=3,
             tolerance=0., worst_allowed=None, reused=False, expected_keys=None,
             require_unit_robustness=False, require_window_robustness=False):
    """Audit a panel of matched point forecasts, separated by horizon.

    Select per-horizon convex blends on validation, never on test. The default
    decision guard is illustrative. Positive gain must survive omitting each
    validation origin and neither row nor entity weighting may reverse it.
    The optional worst_allowed bounds loss increase for any one origin.
    The gate also requires at least minimum temporally spaced origins.
    If require_unit_robustness is True, every single-unit deletion must also
    retain positive unit-weighted validation gain above tolerance. One unit
    has no such denominator. This check does not create new time origins.
    If require_window_robustness is True, omit all windows intersecting
    each validation window in turn. The remaining origin-equal mean must
    still beat the baseline. This does not remove shared training history.
    For a joint decision freeze a shared weight or test the joint constraint
    separately. No independent-sample claim follows from spacing.
    """
    at=_tick(locked_at);need=_tick(minimum);tol=_number(tolerance)
    if type(reused)is not bool or need<2 or tol<0:raise ValueError('Invalid reuse flag, support or tolerance')
    if type(require_window_robustness) is not bool:
        raise ValueError('Declare whether overlapping windows must be omitted')
    if type(require_unit_robustness)is not bool:
        raise ValueError('Declare whether replicated units are required')
    if worst_allowed is not None and _number(worst_allowed)<0:raise ValueError('Worst loss allowance must be nonnegative')
    ws=_weights(weights)
    raw=list(_rows(records,at))
    if expected_keys is not None:
        keys=[]
        for k in expected_keys:
            if not isinstance(k,(tuple,list))or len(k)!=3 or not isinstance(k[0],str)or not k[0]or k[0].strip()!=k[0]:
                raise ValueError('Invalid expected unit, origin, target')
            keys.append((k[0],_tick(k[1]),_tick(k[2])))
        if len(set(keys))!=len(keys)or set(keys)!={(q['unit'],q['origin'],q['target'])for q in raw}:
            raise ValueError('A declared evaluation row is missing, duplicated or unexpected')
    groups=defaultdict(list)
    for r in raw:groups[r['target']-r['origin']].append(r)
    output=[]
    for horizon,group in sorted(groups.items()):
        train=[r for r in group if r['role']=='validation']
        test=[r for r in group if r['role']=='test']
        candidates=[]
        for w in ws:
            diag=_summary(train,w,tol)
            reasons=[]
            if not diag or diag['nonoverlap_chain']<need:
                reasons.append('INSUFFICIENT_SPACED_ORIGINS')
            if diag is not None:
                if diag['origin_gain']<=tol:reasons.append('NO_MEAN_GAIN')
                if diag['min_without'] is None or diag['min_without']<=tol:reasons.append('OMISSION_UNSTABLE')
                if min(diag['unit_gain'],diag['row_gain'])<=tol:reasons.append('WEIGHTING_SENSITIVE')
                if require_unit_robustness:
                    if diag['min_without_unit'] is None:reasons.append('NO_UNIT_REPLICATION')
                    elif diag['min_without_unit']<=tol:reasons.append('UNIT_OMISSION_UNSTABLE')
                if require_window_robustness:
                    if diag['min_without_window'] is None:reasons.append('NO_DISJOINT_REMAINDER')
                    elif diag['min_without_window']<=tol:reasons.append('WINDOW_OMISSION_UNSTABLE')
                if worst_allowed is not None and diag['worst_origin_gain']< -worst_allowed:
                    reasons.append('WORST_ORIGIN_LIMIT')
            candidates.append(dict(weight=w,diagnostic=diag,reasons=reasons if w else []))
        live=[r for r in candidates if not r['reasons']]
        best=min(live,key=lambda r:(-r['diagnostic']['min_without'] if r['weight'] else 0.,r['weight']))
        w=best['weight']
        scored=_summary(test,w,tol)
        candidate=_summary(test,1.,tol)
        rows=[dict(unit=q['unit'],origin=q['origin'],target=q['target'],
                   baseline=q['baseline'],candidate=q['candidate'],selected=_blend(q['baseline'],q['candidate'],w))
              for q in sorted(test,key=lambda z:(z['origin'],z['unit']))]
        # A conservative decision can be costly. Report the cost without
        # letting test outcomes change which forecast was selected.
        cost=_number(scored['candidate_mae']-candidate['candidate_mae'])if test else None
        output.append(dict(horizon=horizon,weight=w,selection='VALIDATION_BLEND'if w else 'KEEP_BASELINE',
                         validation_support=_evidence(candidates[-1]['diagnostic'],need,tol),
                         selected_test_support=_evidence(scored,need,tol),
                         full_candidate_test_support=_evidence(candidate,need,tol),
                         selected_minus_candidate_mae=cost,
                         validation=candidates,test_selected=scored,test_full_candidate=candidate,predictions=rows))
    has_test=any(r['test_selected']is not None for r in output)
    return dict(status='NO_TEST_ROWS'if not has_test else 'DESCRIPTIVE_ONLY'if reused else 'LOCKED_COMPARISON',
                scope='Matched point forecasts. Positive means a reduction in MAE. No claim of future dominance.',
                locked_at=at,minimum=need,tolerance=tol,worst_allowed=worst_allowed,reused=reused,
                expected_grid_checked=expected_keys is not None,
                require_unit_robustness=require_unit_robustness,
                require_window_robustness=require_window_robustness,by_horizon=output)


def read_pairs(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        rows=csv.DictReader(f)
        if tuple(rows.fieldnames or [])!=FIELDS:raise ValueError('Unexpected columns or order')
        for r in rows:
            if None in r or None in r.values():raise ValueError('Missing fields or unequal row widths')
            for k in FIELDS[1:5]:r[k]=int(r[k])
            for k in FIELDS[6:]:r[k]=float(r[k])
            yield r


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('input',type=Path)
    a.add_argument('--locked-at',type=int,required=True)
    a.add_argument('--minimum',type=int,default=3)
    a.add_argument('--weights',type=float,nargs='+',default=[0,.25,.5,.75,1])
    a.add_argument('--tolerance',type=float,default=0.)
    a.add_argument('--worst-allowed',type=float)
    a.add_argument('--expected',type=Path,help='Predeclared CSV of unit,origin,target. Compare the exact set.')
    a.add_argument('--reused',action='store_true')
    a.add_argument('--require-window-robustness',action='store_true',
                   help='Require positive validation gain after removing every overlapping cluster')
    a.add_argument('--require-unit-robustness',action='store_true',
                   help='Require positive unit-weighted validation gain after each unit deletion')
    try:
        r=a.parse_args()
        keys=None
        if r.expected:
            with r.expected.open(encoding='utf-8-sig',newline='')as f:
                reader=csv.reader(f)
                if next(reader,None)!=['unit','origin','target']:
                    raise ValueError('Expected key file columns: unit,origin,target')
                keys=[(u,int(t),int(q))for u,t,q in reader]
        data=evaluate(read_pairs(r.input),locked_at=r.locked_at,minimum=r.minimum,weights=r.weights,
                      tolerance=r.tolerance,worst_allowed=r.worst_allowed,reused=r.reused,expected_keys=keys,
                      require_unit_robustness=r.require_unit_robustness,
                      require_window_robustness=r.require_window_robustness)
        print(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False))
    except (OSError,ArithmeticError,ValueError,TypeError,csv.Error)as exc:
        print(json.dumps(dict(status='ERROR',error=str(exc)),ensure_ascii=False));return 2
    return 0


if __name__=='__main__':sys.exit(main())
