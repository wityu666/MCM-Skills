"""Finite-menu no-passing schedules with proven adjacent sufficiency.

Not a general job-shop optimizer. All starts are from tick 1, durations are
elapsed ticks to completion, both labels and ticks in the witness start at 1.
Zero lags are allowed only in an acyclic within-tick order.
"""
from numbers import Integral
import numpy as np


def ordered_schedule(lags, durations, horizon, *, pattern=None, prefix=()):
    """Maximize completed jobs when adjacent time-invariant lags suffice.

    lags[i,j] is a nonnegative integer, or +inf when j cannot follow i.
    A boolean (period, types) pattern restricts which type may occupy each
    position in the sequence. prefix contains fixed (start, one-based type)
    rows. Assumes free later starts, unlimited waiting, no other dependence
    on absolute dates, and no per-type totals. Returns a feasible witness
    for this model only. Replay every original constraint independently.
    """
    if (not isinstance(horizon, Integral) or isinstance(horizon,(bool,np.bool_))
            or not 1<=horizon<2**50):
        raise ValueError('invalid horizon')
    horizon=int(horizon)
    d=np.asarray(durations)
    if (d.ndim!=1 or not len(d) or d.dtype.kind not in 'iuf' or not np.isfinite(d).all()
            or (d<0).any() or (d>=2**50).any() or np.any(d!=np.floor(d))):
        raise ValueError('expected nonnegative integer duration offsets')
    n=len(d)
    a=np.asarray(lags)
    if (a.shape!=(n,n) or a.dtype.kind not in 'iuf' or (a<0).any()
            or np.isnan(a).any() or (a!=np.floor(a)).any()):
        raise ValueError('expected a square nonnegative integer lag table, +inf forbids an arc')
    # A zero-cost cycle would invalidate the n*horizon termination bound.
    z=(a==0)
    indegree=z.sum(0)
    free=list(np.flatnonzero(indegree==0))
    done=0
    while free:
        j=free.pop()
        done+=1
        for v in np.flatnonzero(z[j]):
            indegree[v]-=1
            if not indegree[v]:free.append(v)
    if done!=n:raise ValueError('cyclic zero lags need a within-tick ordering constraint')
    mask=np.ones((1,n),bool) if pattern is None else np.asarray(pattern)
    if mask.ndim!=2 or mask.shape[0]==0 or mask.shape[1]!=n or mask.dtype.kind!='b':
        raise ValueError('expected a nonempty boolean position pattern')
    plan=[]
    for pos,item in enumerate(prefix):
        if (not isinstance(item,(list,tuple)) or len(item)!=2 or any(
                isinstance(v,(bool,np.bool_)) or not isinstance(v,Integral) for v in item)):
            raise ValueError('prefix requires integer pairs')
        t,u=map(int,item)
        if (not 1<=u<=n or t<1 or t>horizon or t+int(d[u-1])>horizon
                or not mask[pos%len(mask),u-1]
                or (plan and t-plan[-1][0]<a[plan[-1][1]-1,u-1])):
            raise ValueError('infeasible prefix')
        plan.append((t,u))
    a=a.astype(float)
    d=d.astype(float)
    last=np.full(n,np.inf)
    if plan:last[plan[-1][1]-1]=plan[-1][0]
    back=[]
    for pos in range(len(plan),n*horizon):
        if pos==0:
            val=np.ones(n)
            parent=np.full(n,-1)
        else:
            trial=last[:,None]+a
            parent=np.argmin(trial,axis=0)
            val=trial[parent,np.arange(n)]
        val[(val+d>horizon)|~mask[pos%len(mask)]]=np.inf
        if not np.isfinite(val).any():break
        back.append(parent)
        last=val
    added=[]
    if back:
        j=int(np.argmin(last));t=int(last[j])
        for ptr in reversed(back):
            added.append((t,j+1))
            i=int(ptr[j])
            if i>=0:t-=int(a[i,j])
            j=i
    plan.extend(reversed(added))
    return dict(count=len(plan),added=len(added),schedule=plan)
