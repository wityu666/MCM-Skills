"""Two estimators with explicit exposure, sampling and event denominators (stdlib)."""
from collections import defaultdict
from math import fsum,isfinite,sqrt
from numbers import Integral,Real


def _int(x,minimum=0):
    if isinstance(x,bool)or not isinstance(x,Integral)or x<minimum:
        raise ValueError('An exact integer is required')
    return int(x)


def _time(x):
    if isinstance(x,bool)or not isinstance(x,Real)or not isfinite(x)or x<0:
        raise ValueError('Use finite nonnegative durations')
    return float(x)


def stratified_fraction(rows):
    """Triples (finite population, drawn without replacement, positives).

    Disjoint, exhaustive strata with one independent SRSWOR per stratum.
    Census strata contribute no variance. A lone non-census draw does not
    identify within-stratum variance, so keep the point but omit the SE.
    """
    obs=[]
    for N,n,y in rows:
        a,b,c=_int(N,1),_int(n,1),_int(y)
        if not c<=b<=a:raise ValueError('Require positives <= sample <= population')
        obs.append((a,b,c))
    if not obs:raise ValueError('No declared strata')
    total=sum(r[0]for r in obs)
    parts=[]
    for a,b,c in obs:
        weight=a/total
        share=c/b
        var=(0. if b==a else None if b<2 else
             weight**2*(1-b/a)*share*(1-share)/(b-1))
        parts.append(dict(weight=weight,estimate=share,variance=var))
    v=None if any(x['variance']is None for x in parts)else fsum(x['variance']for x in parts)
    p=fsum(x['weight']*x['estimate']for x in parts)
    return dict(estimate=p,unweighted=fsum(x['estimate']for x in parts)/len(parts),total=total,
                n=sum(t[1]for t in obs),variance=v,se=None if v is None else sqrt(v),strata=parts)


def competing_incidence(durations,events,at,*,causes=2):
    """First observed terminal event, 0 right censor, 1..K mutually exclusive causes.

    Entry times are aligned to duration zero. No delayed entry. Censors
    leave after tied events. An absent risk set is not evidence of zero risk.
    """
    horizon=_time(at)
    cause_count=_int(causes,1)
    times=list(map(_time,durations))
    marks=list(map(_int,events))
    if len(times)!=len(marks)or any(e>cause_count for e in marks):
        raise ValueError('Pair each duration with one declared event code')
    table=defaultdict(lambda:[0]*(cause_count+1))
    for t,e in zip(times,marks):table[t][e]+=1
    records=[]
    n=len(times);s=1.;p=[0.]*cause_count
    for t,counts in sorted(table.items()):
        if t>horizon:break
        d=sum(counts[1:])
        p=[prev+s*count/n for prev,count in zip(p,counts[1:])]
        s*=(n-d)/n
        records.append(dict(time=t,risk=n,events=counts[1:],censored=counts[0],survival=s,cumulative=p[:]))
        n-=d+counts[0]
    if abs(fsum(p)+s-1)>1e-9:raise ArithmeticError('Probability mass not conserved')
    supported=bool(times) and (horizon<=max(times)or s==0)
    return dict(n=len(times),at=horizon,entering_risk=sum(t>=horizon for t in times),
                cumulative=p if supported else None,survival=s if supported else None,
                status='ESTIMATED' if supported else 'UNSUPPORTED',history=records)
