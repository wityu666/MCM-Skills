"""One-step lag rules on a complete relative clock. Retain missing inputs, dates and zeros."""
from math import fsum, isfinite
from numbers import Integral, Real


def _integer(x,minimum=0):
    if isinstance(x,bool) or not isinstance(x,Integral) or x<minimum:
        raise ValueError('Expected a nonnegative clock index or positive lag')
    return int(x)


def _values(y):
    if isinstance(y,(str,bytes,set,frozenset,dict)):
        raise ValueError('Use an ordered time series')
    out=[]
    for v in y:
        if v is not None and (isinstance(v,bool) or not isinstance(v,Real) or not isfinite(v)):
            raise ValueError('Use a finite real or an explicit None slot')
        out.append(None if v is None else float(v))
    return out


def issue_lags(history, lags, *, released=None):
    """Forecast slot len(history). Slots start at 0. Release at t is usable at the end of t."""
    if isinstance(released,(str,bytes,set,frozenset,dict)) or isinstance(lags,(str,bytes,set,frozenset,dict)):
        raise ValueError('Release dates and lag rules must be ordered')
    hist = _values(history)
    at = list(range(len(hist))) if released is None else list(released)
    if len(at)!=len(hist) or any((x is None and v is not None) or
            (x is not None and _integer(x)<i) for i,(x,v) in enumerate(zip(at,hist))):
        raise ValueError('Specify one valid publication index per measured slot')
    steps=[_integer(k,1) for k in lags]
    if not steps or len(steps)!=len(set(steps)):
        raise ValueError('Specify distinct lags')
    return _issue(hist,at,steps,len(hist))


def _issue(hist,at,steps,t):
    issued=[]
    for k in steps:
        j=t-k
        reason=('short_history' if j<0 else 'missing' if hist[j] is None
                else 'unreleased' if at[j]>=t else None)
        issued.append(dict(lag=k,donor=j,value=hist[j] if reason is None else None,reason=reason))
    return issued


def compare_lags(values, lags, *, targets, released=None, as_of=None):
    """Audit specified dates. Always score the intersection, including real zero outcomes.

    For a historical readback of fixed data, as_of defaults to the last observed
    slot. A later evaluation clock may include late labels. This function never
    selects a lag from the requested scoring segment.
    """
    if any(isinstance(z,(str,bytes,set,frozenset,dict)) for z in (released,targets,lags)):
        raise ValueError('Supply ordered times and rules')
    raw=_values(values)
    at=list(range(len(raw))) if released is None else list(released)
    steps=list(lags)
    issue_lags(raw,steps,released=at)
    days=[_integer(t,1) for t in targets]
    if days!=sorted(set(days)) or not days or days[-1]>=len(raw):
        raise ValueError('Supply unique, increasing target slots inside the clock')
    when=len(raw)-1 if as_of is None else _integer(as_of)
    if days[-1]>when:
        raise ValueError('Cannot score not-yet-reached targets')
    rows=[]
    for t in days:
        forecasts=_issue(raw,at,steps,t)
        why=('missing_actual' if raw[t] is None else
             'unreleased_actual' if at[t]>when else None)
        good=why is None and all(r['reason'] is None for r in forecasts)
        rows.append(dict(target=t,origin=t-1,actual=raw[t] if why is None else None,
                         forecasts=forecasts,label_issue=why,paired=good))
    support=[r for r in rows if r['paired']]
    total=fsum(abs(r['actual']) for r in support)
    metrics=[]
    for i,k in enumerate(steps):
        loss=fsum(abs(r['actual']-r['forecasts'][i]['value']) for r in support)
        mae=loss/len(support) if support else None
        wape=loss/total if total else None
        if any(x is not None and not isfinite(x) for x in (loss,mae,wape)):
            raise ValueError('Rescale the measurements before scoring')
        metrics.append(dict(lag=int(k),mae=mae,wape=wape,absolute_sum=loss if support else None))
    return dict(n_declared=len(rows),n=len(support),zero_count=sum(r['actual']==0 for r in support),
                absolute_total=total if support else None,rows=rows,metrics=metrics)
