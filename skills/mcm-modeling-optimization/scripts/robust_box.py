"""Worst-case linear costs on a jointly calibrated box for a finite menu of plans."""
import numpy as np


def _array(x, dimension):
    raw = np.asarray(x)
    if raw.ndim != dimension or not raw.size or raw.dtype.kind not in 'iuf' or not np.isfinite(raw).all():
        raise ValueError('Expected a nonempty real array with finite coefficients')
    return raw.astype(float)


def robust_box(plans, lower, upper):
    """Score all rows against the same cost box. Verify feasibility separately.

    Negative exposures are allowed. Column j's coefficient is in [lower_j, upper_j].
    The worst corner for one plan is not necessarily worst for the other plans.
    """
    x, a, b = _array(plans, 2), _array(lower, 1), _array(upper, 1)
    if x.shape[1] != a.size or a.shape != b.shape or np.any(a > b):
        raise ValueError('Check plan dimensions and ordered box endpoints')
    worst_corner = np.where(x >= 0, b, a)
    best_corner = np.where(x >= 0, a, b)
    with np.errstate(invalid='raise', over='raise'):
        try:
            worst = np.sum(x * worst_corner, axis=1)
            best = np.sum(x * best_corner, axis=1)
        except FloatingPointError as exc:
            raise ValueError('Rescale coefficients or plans to avoid overflow') from exc
    return {'worst': worst, 'best': best, 'worst_corner': worst_corner,
            'minimax_rows': np.flatnonzero(worst == np.min(worst)),
            'scope': 'finite menu, cost uncertainty only'}
