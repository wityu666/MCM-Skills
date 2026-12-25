"""Empirical weighted upper-tail losses for already feasible, precommitted plans."""
import math
from numbers import Real

import numpy as np


def _real(values, name, ndim):
    raw = np.asarray(values)
    if raw.ndim != ndim or not raw.size or raw.dtype.kind not in 'fiu':
        raise ValueError(f'{name} must be a nonempty {ndim}D real array')
    arr = raw.astype(float)
    if not np.all(np.isfinite(arr)):
        raise ValueError(f'{name} must be finite')
    return arr


def scenario_cvar(losses, probabilities, *, alpha):
    """Return each plan's expected loss, left alpha-quantile and upper CVaR.

    Each row fixes ONE plan across all columns, which are joint scenarios.
    Explicit probabilities are required. Hard constraints are checked upstream.
    For a discrete loss, only the required fraction of the VaR atom enters the tail.
    """
    if isinstance(alpha, bool) or not isinstance(alpha, Real) or not 0 < alpha < 1:
        raise ValueError('alpha must lie strictly between 0 and 1')
    matrix = _real(losses, 'losses', 2)
    p = _real(probabilities, 'probabilities', 1)
    if p.size != matrix.shape[1] or (p < 0).any() or (p > 1).any():
        raise ValueError('Give one nonnegative probability per scenario')
    total = math.fsum(p)
    if not math.isclose(total, 1, rel_tol=0, abs_tol=1e-12):
        raise ValueError('Probabilities must sum to one')
    p = p / total
    results = []
    for row in matrix:
        order = np.argsort(row, kind='stable')
        order = order[p[order] > 0]
        # Accumulate from the shorter side. Round the complementary CDF back
        # to input precision before comparing at a decimal breakpoint.
        level = float(alpha)
        if level <= .5:
            cumulative = np.cumsum(p[order], dtype=np.longdouble)
            cumulative[-1] = 1
            idx = np.searchsorted(cumulative, level*(1-8*np.finfo(float).eps), side='left')
        else:
            tail_mass = np.cumsum(p[order[::-1]], dtype=np.longdouble).astype(float)
            tail_mass[-1] = 1
            count = int(np.sum(1 - tail_mass * (1-8*np.finfo(float).eps) >= level))
            idx = len(order)-1-count
        var = float(row[order[idx]])
        # Slice exactly 1-alpha probability mass, including fractional atoms.
        remaining = 1 - level
        parts = []
        for j in order[::-1]:
            mass = min(remaining, float(p[j]))
            parts.append(float(row[j]) * (mass / (1 - level)))
            remaining -= mass
            if remaining <= 0:
                break
        expected = math.fsum(float(loss)*float(prob) for loss, prob in zip(row, p))
        tail = math.fsum(parts)
        if not math.isfinite(tail) or not math.isfinite(expected):
            raise ValueError('Rescale losses to avoid overflow')
        results.append({'mean': expected, 'var': var, 'cvar': tail})
    return results
