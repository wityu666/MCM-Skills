"""Product-limit survival through observed follow-up, with explicit censoring."""
from numbers import Real
from math import isfinite


def _time(t):
    if isinstance(t,bool)or not isinstance(t,Real)or not isfinite(t) or t<0:
        raise ValueError('An observed nonnegative duration is required')
    return float(t)


def risk_set(durations,failures,at):
    """Each subject starts at time zero. True means observed event, False right censored.

    Events use the risk set just before time t, then tied censors are removed.
    Return None outside observed follow-up unless survival is already zero.
    """
    t=list(map(_time,durations));e=list(failures);a=_time(at)
    if len(t)!=len(e) or any(type(v)is not bool for v in e):
        raise ValueError('Pair each unit with one Boolean event flag')
    grouped={}
    for x,flag in zip(t,e):
        g=grouped.setdefault(x,[0,0])
        g[0 if flag else 1]+=1
    n=len(t);s=1.;rows=[]
    for x,(d,c) in sorted(grouped.items()):
        if x>a:break
        s*=(n-d)/n
        rows.append(dict(time=x,at_risk=n,failed=d,censored=c,survival=s))
        n-=d+c
    supported=bool(t) and (a<=max(t) or s==0.)
    return dict(n=len(t),at=a,initially_at_risk=sum(z>=a for z in t),
                through_time=n,survival=s if supported else None,history=rows,
                status='ESTIMATED' if supported else 'UNSUPPORTED')
