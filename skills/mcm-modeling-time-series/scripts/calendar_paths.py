"""Daily/weekly comparisons on a regular hourly grid. No fitted model or test input.

Each slot represents the same clock, with each missing observation explicitly
marked None. Resolve time zones and repeated clock hours before using this file.
"""
from math import exp, isfinite, fsum
from numbers import Real, Integral
from statistics import median


METHODS = ('daily', 'weekly', 'phase_median')


def phase_reversion(history, *, horizon=48, period=24, cycles=28, tau=12., coverage=.95):
    """Shrink persistence toward each future phase's past median.

    A separate, fixed candidate for repeated phases within a day or cycle.
    No fit and no guarantee. tau is in observation steps. Input ends at the
    most recent released value, exactly one step before the first target.
    Missing phase donors are omitted, never interpreted as zeros.
    """
    for value in (horizon, period, cycles):
        if isinstance(value,bool) or not isinstance(value,Integral) or value < 1:
            raise ValueError('Provide positive integer steps, period and cycles')
    if (any(isinstance(x,bool) or not isinstance(x,Real) or not isfinite(x)
            for x in (tau,coverage)) or tau <= 0 or not 0 < coverage <= 1):
        raise ValueError('Use a positive time constant and valid coverage')
    if isinstance(history,(str,bytes,dict,set,frozenset)):
        raise ValueError('Use a regular series with explicit None gaps')
    raw = list(history)
    if any(z is not None and (isinstance(z,bool) or not isinstance(z,Real)
                              or not isfinite(z)) for z in raw):
        raise ValueError('Supply finite values or None')
    n = int(period)*int(cycles)
    y = [float(z) if z is not None else None for z in raw[-n:]]
    if len(y) < n or y[-1] is None or y.count(None) > n*(1-coverage)+1e-12:
        raise ValueError('A complete clock, recent value and sufficient coverage are required')
    centers = []
    support = []
    for i in range(min(period,horizon)):
        group = [z for z in y[i::period] if z is not None]
        if not group:
            raise ValueError('No observations for a required phase')
        centers.append(median(group))
        support.append(len(group))
    weights = [exp(-(j+1)/tau) for j in range(horizon)]
    pred = [w*y[-1] + (1-w)*centers[j % period] for j,w in enumerate(weights)]
    if not all(isfinite(v) for v in pred+centers):
        raise ValueError('Rescale inputs')
    return dict(path=pred, centers=centers, support=support, weights=weights,
                last=y[-1], missing=y.count(None), history_start=len(raw)-n)


def _cycle(history, h, weeks):
    n = len(history)
    if n < 168:
        raise ValueError('Supply at least a full week')
    out = []
    for j in range(h):
        day = n-24+j % 24
        phase = n-168+j % 168
        group = [history[i] for i in range(phase, max(-1, phase-168*weeks), -168)
                 if history[i] is not None]
        if not group:
            raise ValueError('No observed weekly phase in this prefix')
        center = median(group)
        if not isfinite(center):
            raise ValueError('Rescale hourly inputs')
        a = history[day]
        if a is None:
            earlier = [history[i] for i in range(day, -1, -168) if history[i] is not None]
            if not earlier:
                raise ValueError('Missing daily donor has no observed weekly phase')
            a = median(earlier)
        out.append((a, history[phase] if history[phase] is not None else center, center))
    return {k:list(row) for k,row in zip(METHODS,zip(*out))}


def weekly_guard(history, *, horizon=48, minimum=3, weeks=4, coverage=.95, buffer=0):
    """Select once per origin using disjoint full-length path losses.

    Starting at the end of the visible prefix, reserve consecutive horizon-
    length validation paths with at least one full training week. Omit an
    incomplete validation target instead of inventing its missing outcomes.
    Only training donors may be imputed. Loss advantage is in original units.
    """
    if any(isinstance(x,bool) or not isinstance(x,Integral) or x<1
           for x in (horizon, minimum, weeks)) or minimum<2:
        raise ValueError('Check horizon, validation support and training weeks')
    if any(isinstance(x,bool) or not isinstance(x,Real) or not isfinite(x)
           for x in (coverage,buffer)) or not 0<coverage<=1 or buffer<0:
        raise ValueError('Invalid coverage or improvement tolerance')
    if isinstance(history,(str,bytes,dict,set,frozenset)):
        raise ValueError('Use a vector of observed hours and explicit None gaps')
    a = list(history)
    if any(x is not None and (isinstance(x,bool) or not isinstance(x,Real) or not isfinite(x))
           for x in a):
        raise ValueError('Expected finite hourly observations, or None')
    y = [float(x) if x is not None else None for x in a[-168*weeks:]]
    n = len(y)
    missing = y.count(None)
    if n < 168*weeks or missing > (1-coverage)*n+1e-12:
        raise ValueError('Insufficient available history')
    paths = _cycle(y, horizon, weeks)
    folds, dropped = [], []
    for end in reversed(range(n-horizon,167,-horizon)):
        x = y[end:end+horizon]
        if None in x:
            dropped.append(dict(start=end, reason='missing outcome'))
            continue
        try:
            old = _cycle(y[:end], horizon, weeks)
        except ValueError:
            dropped.append(dict(start=end, reason='no seasonal donor'))
            continue
        loss = {k:fsum(abs(t-b) for t,b in zip(x,v))/horizon for k,v in old.items()}
        if not all(isfinite(v) for v in loss.values()):
            raise ValueError('Rescale before computing losses')
        folds.append(dict(start=end, mae=loss))
    scores = {}
    chosen = METHODS[0]
    best = float(buffer)
    for k in METHODS:
        delta = [r['mae']['daily']-r['mae'][k] for r in folds]
        lo = None
        if len(delta)>=2:
            delta.remove(max(delta))
            lo = fsum(delta)/len(delta)
        if len(folds)>=minimum and lo>best:
            best, chosen = lo, k
        scores[k] = lo
    return dict(baseline='daily', chosen=chosen, history_start=len(a)-n, missing=missing,
                folds=folds, excluded=dropped, min_without=scores, forecasts=paths,
                selected=paths[chosen], enough_paths=len(folds)>=minimum)
