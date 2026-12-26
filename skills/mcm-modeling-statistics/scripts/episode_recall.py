"""Score alarms for one fully observed episode on a discrete clock.

Conditional recall and full-event recall have different denominators. Use
separate episodes for players, devices, etc. Do not split an episode at an
arbitrary endpoint without defining how partial horizons are scored.
"""
import math
from numbers import Integral,Real
from bisect import bisect_right


def _tick(t):
    if isinstance(t,bool) or not isinstance(t,Integral) or not 0<=t<2**50:
        raise ValueError('nonnegative integer tick or budget required')
    return int(t)


def _real(x):
    if isinstance(x,bool) or not isinstance(x,Real) or not math.isfinite(x):
        raise ValueError('finite real number required')
    return float(x)


def _ordered(seq,end):
    x=list(map(_tick,seq))
    if (x and x[-1]>end) or any(b<=a for a,b in zip(x,x[1:])):
        raise ValueError('use strictly increasing unique ticks inside the episode')
    return x


def episode_recall(times,scores,events,*,end,horizon,cutoff,cooldown,budget):
    """Issue alerts on scores >=cutoff in time order; match only afterwards.

    A signal at t covers its first event in (t, min(t+horizon,end)].
    Credit each event once. A duplicate signal does not roll forward to
    claim a later event. end is a genuine terminal tick, not censoring.
    The opportunity set uses all eligible ticks before threshold or budget.
    """
    end,horizon,cooldown,budget=map(_tick,(end,horizon,cooldown,budget))
    times=_ordered(times,end);events=_ordered(events,end)
    score=list(map(_real,scores));cutoff=_real(cutoff)
    if (len(score)!=len(times) or (times and times[-1]>=end)
            or not horizon or not cooldown or not 0<=cutoff<=1 or not all(0<=v<=1 for v in score)):
        raise ValueError('invalid forecast tick, probability, horizon or cooldown')
    sent=[];ready=0
    for t,p in zip(times,score):
        if len(sent)>=budget:break
        if t>=ready and p>=cutoff:
            sent.append(t);ready=t+cooldown
    def target(t):
        j=bisect_right(events,t)
        if j<len(events) and events[j]<=t+horizon:return events[j]
        return None
    eligible={z for t in times if (z:=target(t)) is not None}
    hits=set();matched=[]
    for t in sent:
        y=target(t)
        if y is not None and y not in hits:
            hits.add(y);matched.append((t,y))
    a,h,e,n=map(len,(sent,hits,eligible,events))
    return dict(alerts=a,hits=h,false_alarms=a-h,eligible=e,events=n,
                precision=h/a if a else None,conditional_recall=h/e if e else None,
                recall=h/n if n else None,conditional_f1=2*h/(a+e) if a+e else None,
                f1=2*h/(a+n) if a+n else None,issued=sent,matched=matched)
