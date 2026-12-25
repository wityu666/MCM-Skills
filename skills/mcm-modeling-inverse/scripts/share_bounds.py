"""Sharp marginal share bounds under one known additive-score elimination.

Given public scores s, unknown shares v >= 0 summing to 1, and an outcome
determined by the LOWEST s[i]+v[i]. No rankings, multiple eliminations, saves
or total-count identification. A positive margin is an additional assumption.
"""
from numbers import Integral, Real

import numpy as np


def share_bounds(scores, eliminated, *, margin=0.):
    """Return min/max for each share and a feasible witness per endpoint.

    Python indices start at zero. Public scores must already be expressed in
    units commensurate with the shares. Ties are allowed if margin is zero.
    """
    raw = np.asarray(scores)
    if raw.ndim != 1 or raw.size < 2 or raw.dtype.kind not in 'fiu' or not np.isfinite(raw).all():
        raise ValueError('Give a finite, real public score for each active participant')
    if (isinstance(eliminated, bool) or not isinstance(eliminated, Integral)
            or not 0 <= eliminated < len(raw)):
        raise ValueError('Invalid eliminated index')
    if (isinstance(margin, bool) or not isinstance(margin, Real)
            or not np.isfinite(margin) or margin < 0):
        raise ValueError('Invalid nonnegative margin')
    # Subtract a common reference. Each survivor must get >= max(0,t+gap_j)
    # when the eliminated share is t. Feasibility is monotone in t.
    s = raw.astype(float)
    e = int(eliminated)
    others = np.flatnonzero(np.arange(len(s)) != e)
    with np.errstate(over='raise', invalid='raise'):
        try:
            gap = (s[e] - s[others]) + float(margin)
        except FloatingPointError as exc:
            raise ValueError('Rescale public scores') from exc

    def minimum(t):
        v = np.zeros(s.size)
        v[e] = t
        v[others] = np.maximum(0., t + gap)
        return v

    base = minimum(0.)
    if np.sum(base) > 1 + 1e-12:
        return {'status': 'INFEASIBLE', 'lower': None, 'upper': None,
                'lower_witness': None, 'upper_witness': None}
    lo, hi = 0., 1.
    for _ in range(60):
        mid = (lo + hi) / 2
        if minimum(mid).sum() <= 1:
            lo = mid
        else:
            hi = mid
    top = minimum(lo)
    at_zero = np.tile(base, (s.size, 1))
    remaining = max(0., 1 - base.sum())
    upper = at_zero.copy()
    lower = at_zero.copy()
    # Maximize each survivor by giving it all residual mass at t=0.
    # Minimize it by assigning the surplus to a DIFFERENT survivor.
    upper[e] = top
    lower[e, others[0]] += remaining
    for i, j in enumerate(others):
        upper[j, j] += remaining
        if others.size == 1:  # two contestants: v_j = 1 - t
            lower[j] = top
        else:
            lower[j, others[(i+1) % others.size]] += remaining
    witnesses = np.vstack([lower, upper])
    if (np.any(witnesses < 0) or np.any(np.abs(witnesses.sum(axis=1)-1) > 1e-10)
            or np.any(witnesses[:, others] + 1e-10 < witnesses[:, [e]] + gap)):
        raise ArithmeticError('Witness verification failed. Rescale public scores')
    return {'status': 'BOUNDED', 'lower': lower.diagonal().copy(),
            'upper': upper.diagonal().copy(), 'lower_witness': lower,
            'upper_witness': upper}
