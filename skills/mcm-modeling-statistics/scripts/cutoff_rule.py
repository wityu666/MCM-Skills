"""Fix a binary review threshold from validation batches and check the frozen action."""
from math import fsum, isfinite
from numbers import Integral,Real


def _scalar(v):
    if isinstance(v,bool) or not isinstance(v,Real) or not isfinite(v):
        raise ValueError('Require finite numerical scores, thresholds and costs')
    return float(v)


def _rows(values):
    out=[]
    for score,truth in values:
        if isinstance(truth,bool) or not isinstance(truth,Integral) or truth not in (0,1):
            raise ValueError('Use one verified binary label per row')
        out.append((_scalar(score),int(truth)))
    if not out:
        raise ValueError('No scoreable cases')
    return out


def _audit(rows,t,cap,fp_cost,fn_cost,above):
    selected=[i for i,(s,_)in enumerate(rows) if (s>=t if above else s>t)]
    hit=sum(rows[i][1]for i in selected)
    count=len(selected)
    pos=sum(r[1]for r in rows)
    fp=count-hit
    fn=pos-hit
    return dict(cutoff=t,n=len(rows),sent=count,hits=hit,false_positive=fp,missed=fn,positive=pos,
                feasible=count<=cap,over=max(0,count-cap),indices=selected,
                precision=hit/count if count else None,recall=hit/pos if pos else None,
                loss=_scalar(fsum((fp*fp_cost,fn*fn_cost))))


def _settings(cap,fp_cost,fn_cost,include_equal):
    if (isinstance(cap,bool) or not isinstance(cap,Integral) or cap<0
            or type(include_equal) is not bool):
        raise ValueError('Use nonnegative integer capacity and an explicit equality rule')
    a,b=map(_scalar,(fp_cost,fn_cost))
    if min(a,b)<0:
        raise ValueError('Costs cannot be negative')
    return dict(cap=int(cap),fp_cost=a,fn_cost=b,include_equal=include_equal)


def select_cutoff(validation,cutoffs,*,cap,fp_cost,fn_cost,include_equal=True):
    """One validation batch. Tie break by lower load, then higher threshold.

    Unknown future feasibility is not guaranteed by a validation cap.
    """
    spec=_settings(cap,fp_cost,fn_cost,include_equal)
    data=_rows(validation)
    grid=[_scalar(v) for v in cutoffs]
    if not grid or len(grid)!=len(set(grid)):
        raise ValueError('Use a nonempty set of distinct cutoffs')
    table=[_audit(data,c,spec['cap'],spec['fp_cost'],spec['fn_cost'],include_equal)for c in grid]
    live=[r for r in table if r['feasible']]
    best=min(live,key=lambda x:(x['loss'],x['sent'],-x['cutoff'])) if live else None
    return dict(status='LOCKED'if best else 'NO_FEASIBLE_RULE',
                policy=dict(**spec,cutoff=best['cutoff'])if best else None,validation=table)


def check_cutoff(test,*,cutoff,cap,fp_cost,fn_cost,include_equal):
    """Audit an unchanged rule on one new batch. Never trim or refit on excess demand."""
    spec=_settings(cap,fp_cost,fn_cost,include_equal)
    r=_audit(_rows(test),_scalar(cutoff),spec['cap'],spec['fp_cost'],spec['fn_cost'],include_equal)
    return dict(status='EVALUATED' if r['feasible']else 'CAP_EXCEEDED',**r)
