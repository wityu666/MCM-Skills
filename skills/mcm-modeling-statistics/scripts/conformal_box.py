"""Split conformal bands for one response or a joint vector.

Rows must be exchangeable units, not overlapping time windows. Fit both the
predictor and positive coordinate scales before seeing calibration outcomes.
Equal input endpoints give absolute-residual calibration. Different endpoints
give conservative, expansion-only conformalized trial intervals.
"""
import math
from numbers import Real

import numpy as np


def _matrix(values):
    array = np.asarray(values)
    if array.dtype.kind not in 'iuf' or array.ndim not in (1, 2) or not array.size:
        raise ValueError('Give real, nonempty n-by-d arrays or single-response vectors')
    x = array.astype(float).reshape(len(array), -1)
    if not np.isfinite(x).all():
        raise ValueError('Missing or nonfinite observations require an explicit policy')
    return x


def conformal_box(y, lower, upper, new_lower, new_upper, *, alpha, scale=None):
    """Return a joint box using one maximum score per row, without shrinking.

    A vector means n rows and one target. Use shape (1,d) for one new vector.
    Unbounded sets are represented explicitly rather than clipped to max score.
    """
    if isinstance(alpha, bool) or not isinstance(alpha, Real) or not 0 < alpha < 1:
        raise ValueError('Miscoverage alpha must lie strictly between zero and one')
    y, lo, hi, a, b = map(_matrix, [y, lower, upper, new_lower, new_upper])
    if y.shape != lo.shape or y.shape != hi.shape or a.shape != b.shape or a.shape[1] != y.shape[1]:
        raise ValueError('Inconsistent observations, endpoints or response dimensions')
    if np.any(lo > hi) or np.any(a > b):
        raise ValueError('Crossed interval endpoints')
    n, d = y.shape
    weights = np.ones(d) if scale is None else np.asarray(scale)
    if (weights.shape != (d,) or weights.dtype.kind not in 'iuf'
            or not np.isfinite(weights).all() or np.any(weights <= 0)):
        raise ValueError('Supply one fixed positive training scale per response')
    weights = weights.astype(float)
    # Compare the target to representable rank boundaries. For example,
    # floating point 100 * 0.29 rounds just below 29.
    level = float(alpha)
    tail = math.floor((n + 1) * level)
    if (tail + 1) / (n + 1) <= level:
        tail += 1
    elif tail / (n + 1) > level:
        tail -= 1
    rank = (n + 1) - tail
    summary = {'calibration_units': n, 'responses': d, 'rank': rank}
    if rank > n:
        return dict(summary, status='UNBOUNDED', radius=None, lower=None, upper=None)
    with np.errstate(over='raise', divide='raise', invalid='raise'):
        try:
            scores = np.maximum(np.maximum(lo - y, y - hi), 0) / weights
            maxima = np.max(scores, axis=1)
            q = np.partition(maxima, rank-1)[rank-1]
            left, right = a - q * weights, b + q * weights
        except FloatingPointError as exc:
            raise ValueError('Rescale responses or training scales') from exc
    return dict(summary, status='FINITE', radius=float(q), lower=left, upper=right)
