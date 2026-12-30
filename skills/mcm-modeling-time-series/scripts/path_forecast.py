"""Compact forecasts for a complete, equally spaced, already released prefix.

This transparent heuristic is not an estimated ETS model.  It does not infer
the calendar, a level cap, or whether a new policy is going to take effect.
Fit/validate separately at the requested horizon. See references/path-forecast.md.
"""
from math import fsum, isfinite
from numbers import Integral, Real
from statistics import median

GRID = (0., .25, .5, .75, 1.)


def _count(x, name, low=1):
    if isinstance(x, bool) or not isinstance(x, Integral) or x < low:
        raise ValueError(f'{name} must be an integer of at least {low}')
    return int(x)


def _number(x):
    if isinstance(x, bool) or not isinstance(x, Real) or not isfinite(x):
        raise ValueError('A finite real observation is required')
    return float(x)


def _vector(values):
    if isinstance(values, (str, bytes, dict, set, frozenset)):
        raise ValueError('Expected a sequence of observations')
    try:
        return [_number(x) for x in values]
    except TypeError as err:
        raise ValueError('Expected a sequence of observations') from err


def _paths(y, m, h):
    n = len(y)
    if n < 2*m:
        raise ValueError('The candidate needs two complete cycles')
    k = min(3, n//m)
    start = n-k*m
    level = fsum(y[n-m:])/m
    grand = fsum(y[start:])/(k*m)
    cycle = [fsum(y[start+j::m])/k-grand for j in range(m)]
    slope = median(y[i]-y[i-m] for i in range(max(m, n-max(7, 3*m)), n))/m
    phi = .8**(1/m)
    seasonal = [y[n-m+j % m] for j in range(h)]
    damped = []
    distance = (m-1)/2
    for j in range(h):
        distance += phi**(j+1)
        damped.append(_number(level+cycle[j % m]+slope*distance))
    pool = [_number(.25*y[-1]+.25*a+.5*b) for a,b in zip(seasonal, damped)]
    return seasonal, damped, pool


def guard_path(history, period, horizon, *, windows=8, minimum=3, buffer=0., delay=0):
    """Combine a seasonal reference and a pool on past, disjoint, full paths.

    delay is the fixed gap from the last published value to the issue date.
    buffer is a predeclared minimum improvement in MAE, in target units. The
    first target follows the issue date. Index 0 denotes the first observation.
    Do not supply later, unavailable releases. The exact same publication gap
    is enforced at every historical origin.
    """
    m, h = _count(period, 'period'), _count(horizon, 'horizon')
    cap = _count(windows, 'windows')
    need = _count(minimum, 'minimum', 2)
    gap = _count(delay, 'delay', 0)
    tol = _number(buffer)
    if tol < 0:
        raise ValueError('Improvement buffer cannot be negative')
    y = _vector(history)
    n = len(y)

    def paths(end):
        return [q[gap:] for q in _paths(y[:end], m, h+gap)]

    s, d, p = paths(n)
    folds = []
    for i in range(1, cap+1):
        end = n-i*h-gap
        if end < max(2*m, 6):
            break
        a, _, b = paths(end)
        target = y[end+gap:end+gap+h]
        before = fsum(abs(t-x) for t,x in zip(target, a))/h
        gains = []
        for w in GRID:
            mae = fsum(abs(t-((1-w)*x+w*z)) for t,x,z in zip(target, a, b))/h
            gains.append(_number(before-mae))
        folds.append(dict(last_known=end-1, origin=end+gap-1, first=end+gap,
                          last=end+gap+h-1, baseline_mae=before, gains=gains))
    folds.reverse()
    weights = []
    best = 0.
    score = tol
    for j,w in enumerate(GRID):
        v = [row['gains'][j] for row in folds]
        # Removing a largest gain gives the smallest leave-one-visit mean.
        lo = None
        if len(v) >= 2:
            i = v.index(max(v))
            lo = _number(fsum(v[:i]+v[i+1:])/(len(v)-1))
        weights.append(dict(weight=w, min_without=lo))
        if len(v) >= need and lo > score:
            best, score = w, lo
    status = ('INSUFFICIENT_PATHS' if len(folds) < need else
              'MIXTURE' if best else 'KEEP_SEASONAL')
    return dict(origin=n-1+gap, last_known=n-1, horizon=h, period=m, delay=gap,
                minimum=need, buffer=tol, status=status, seasonal=s, damped=d, pool=p,
                last=[y[-1]]*h, path=[_number((1-best)*a+best*b) for a,b in zip(s,p)],
                weight=best, folds=folds, candidates=weights)


def bounded_path(history, period, horizon, *, delay=0, budget=None):
    """A deterministic structural alternative with an explicit MAE regret cap.

    The reference is the last full season repeated starting at the right phase.
    budget is an ex ante multiple of mean absolute seasonal differences, not
    a confidence level. This helper neither chooses between models on test
    outcomes nor presumes that short-series accuracy has been established.
    """
    m, h = _count(period, 'period'), _count(horizon, 'horizon')
    gap = _count(delay, 'delay', 0)
    limit = min(6., 1+(h/m)**.5) if budget is None else _number(budget)
    if limit < 0:
        raise ValueError('Specify a nonnegative path budget')
    y = _vector(history)
    n = len(y)
    s, d, _ = _paths(y, m, h+gap)
    s, d = s[gap:], d[gap:]
    scale = _number(fsum(abs(a-b) for a,b in zip(y[m:],y))/(n-m))
    recent = y[-max(5*m,18):]
    annual = fsum(abs(a-b) for a,b in zip(recent[m:],recent))
    variation = fsum(abs(a-b) for a,b in zip(recent[1:],recent))
    trend_weight = 0.
    last_weight = 0.
    drift = 0.
    if annual == 0:
        raw = s[:]
    elif m == 1:
        persistence = abs(recent[-1]-recent[0])/variation
        trend_weight = min(1., max(0., 2*persistence-.5))
        if trend_weight == 0 or ((recent[-1]-recent[0]) > 0) == ((y[-1]-y[0]) > 0):
            drift = .25*(1-trend_weight)*(y[-1]-y[0])/(n-1)
        raw = [_number(a+trend_weight*(b-a)+drift*(j+gap+1))
               for j,(a,b) in enumerate(zip(s,d))]
    else:
        ratio = (variation/(len(recent)-1))/(annual/(len(recent)-m))
        last_weight = .25*max(0., min(1., 3.-2.*ratio))
        trend_weight = .5
        raw = [_number((.5-last_weight)*a+.5*b+last_weight*y[-1]) for a,b in zip(s,d)]
    radius = _number(scale*limit)
    distance = _number(fsum(abs(a-b) for a,b in zip(raw,s))/h)
    factor = min(1., radius/distance) if distance else 1.
    path = [_number(a+(b-a)*factor) for a,b in zip(s,raw)]
    return dict(origin=n-1+gap, last_known=n-1, horizon=h, period=m, delay=gap,
                budget=limit, mae_increase_bound=radius, scale=scale,
                weight_on_damped=trend_weight, weight_on_last=last_weight,
                drift_slope=drift, factor=factor, seasonal=s, raw=raw, path=path)
