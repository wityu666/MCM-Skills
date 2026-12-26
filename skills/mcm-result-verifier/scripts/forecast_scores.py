"""Small, local, dependency-free checks for matched forecast tasks.

Keep invalid rows visible in a separate exception ledger. Never pass a missing
category as a zero or infer integer counts from rounded percentages.
"""
from decimal import Decimal
from math import fsum, isfinite, isclose
from numbers import Real


def _real(x):
    if isinstance(x, bool) or not isinstance(x, Real) or not isfinite(x):
        raise ValueError('Expected a finite real number')
    return float(x)


def _simplex(x):
    values = tuple(map(_real, x))
    if len(values) < 2 or min(values) < 0 or max(values) > 1 or not isclose(
            fsum(values), 1, rel_tol=0, abs_tol=1e-10):
        raise ValueError('Probabilities must be nonnegative and sum to one')
    return values


def rounded_percentages(values, step=1):
    """Check whether a simplex intersects the closed rounding intervals.

    Closed endpoints deliberately allow either tie convention. Normalizing
    observed weights gives an explicit proxy, never recovered latent counts.
    """
    step = _real(step)
    if not 0 < step <= 100:
        raise ValueError('Use a positive reporting step in percentage points')
    v = tuple(map(_real, values))
    if len(v) < 2 or min(v) < 0 or max(v) > 100 or fsum(v) <= 0:
        raise ValueError('Invalid or empty reported composition')
    unit = Decimal(str(step))
    a = [Decimal(str(x)) for x in v]
    if any(x % unit for x in a):
        raise ValueError('Value off the declared reporting grid')
    low = sum(max(0, x-unit/2) for x in a)
    high = sum(min(100, x+unit/2) for x in a)
    if not low <= 100 <= high:
        raise ValueError('Incompatible with ordinary rounding; inspect the source')
    return {'raw_sum': fsum(v), 'proxy': [x/fsum(v) for x in v]}


def composition(actual, forecast):
    """Daily observations have equal weight. Total variation is in [0,1]."""
    y, p = list(actual), list(forecast)
    if len(y) != len(p):
        raise ValueError('Missing pairs')
    if not y:
        return dict(n=0, mean_tv=None, category_mae=None)
    rows = []
    for a, b in zip(y, p):
        v, u = _simplex(a), _simplex(b)
        if len(v) != len(u) or (rows and len(rows[0]) != len(u)):
            raise ValueError('Class count or ordering contract changed')
        rows.append([abs(x-z) for x, z in zip(v, u)])
    mae = [fsum(col)/len(y) for col in zip(*rows)]
    return dict(n=len(y), mean_tv=fsum(mae)/2, category_mae=mae)


def intervals(actual, lower, upper, alpha):
    """Coverage, mean width and central interval score, on the same rows."""
    alpha = _real(alpha)
    if not 0 < alpha < 1:
        raise ValueError('alpha is the miscoverage, strictly between 0 and 1')
    y, lo, hi = [list(map(_real, xs)) for xs in (actual, lower, upper)]
    if len(y) != len(lo) or len(y) != len(hi):
        raise ValueError('Missing pairs')
    scores, widths, hits = [], [], 0
    for obs, a, b in zip(y, lo, hi):
        if a > b:
            raise ValueError('Crossed endpoints')
        widths.append(_real(b-a))
        scores.append(_real(b-a + (2/alpha)*max(a-obs, obs-b, 0)))
        hits += int(a <= obs <= b)
    n = len(y)
    return dict(n=n, hits=hits, coverage=hits/n if n else None,
                width=fsum(widths)/n if n else None,
                interval_score=fsum(scores)/n if n else None)


def classes(actual, forecast, levels):
    """Report accuracy, all per-class denominators and observed-class macro recall."""
    levels = list(levels)
    if len(levels) < 2 or len(set(levels)) != len(levels) or not all(
            type(v) is str and v.strip() and v == v.strip() for v in levels):
        raise ValueError('Supply distinct, nonempty class names in reporting order')
    positions = {key: i for i, key in enumerate(levels)}
    mat = [[0 for _ in levels] for _ in levels]
    obs, pred = list(actual), list(forecast)
    if len(obs) != len(pred):
        raise ValueError('Missing pairs')
    for a, b in zip(obs, pred):
        if a not in positions or b not in positions:
            raise ValueError('Unrecognized label')
        mat[positions[a]][positions[b]] += 1
    n = len(obs)
    recall = [row[i]/sum(row) if sum(row) else None for i,row in enumerate(mat)]
    valid = [r for r in recall if r is not None]
    hits = sum(row[i] for i, row in enumerate(mat))
    return dict(n=n, hits=hits, levels=levels, confusion=mat, recall=recall,
                accuracy=hits/n if n else None, observed_classes=len(valid),
                balanced_observed=fsum(valid)/len(valid) if valid else None,
                balanced_all=fsum(valid)/len(valid) if len(valid)==len(levels) else None)
