"""Small weak-form ODE identification reference, with no numerical derivatives of observations.

Supply one correctly aligned trajectory and a physically justified term library.
Use several independent trajectories for validation. No cross-trajectory windows.
"""
import numpy as np


def _array(x, name):
    raw = np.asarray(x)
    if raw.dtype.kind not in 'iuf' or raw.ndim not in (1, 2) or not raw.size:
        raise ValueError(f'{name} must be a real vector or matrix')
    data = raw.astype(float)
    if not np.isfinite(data).all():
        raise ValueError(f'{name} must be finite')
    return data


def weak_sindy(t, state, library, *, window, stride, threshold):
    """Fit x'(t) = library(t) @ coefficients using compact test functions.

    Shapes are (n,), (n, states) and (n, terms). The threshold applies to
    each term's relative contribution ||G_j|| |beta_j| / ||b||, per state.
    The returned coefficients have original units. This teaching variant
    uses unweighted least squares, not adaptive GLS or tensor approximation.
    """
    t = _array(t, 'time')
    x = _array(state, 'state')
    terms = _array(library, 'library')
    if t.ndim != 1 or np.any(np.diff(t) <= 0):
        raise ValueError('Time must be strictly increasing')
    if len(x) != t.size or len(terms) != t.size:
        raise ValueError('Time, state, and library rows must correspond')
    for v in (window, stride):
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, np.integer)) or v <= 0:
            raise ValueError('window and stride are positive integers')
    if not 5 <= window <= len(t):
        raise ValueError('Window must contain at least five observed time points')
    if (isinstance(threshold, (bool, np.bool_)) or
            not isinstance(threshold, (float, int, np.floating, np.integer)) or
            not np.isfinite(threshold) or threshold < 0):
        raise ValueError('Provide a finite nonnegative threshold')
    x = x.reshape(len(t), -1)
    terms = terms.reshape(len(t), -1)
    starts = range(0, len(t) - window + 1, stride)
    g = np.empty((len(starts), terms.shape[1]))
    b = np.empty((len(starts), x.shape[1]))
    # w is the composite trapezoid weight on a possibly irregular grid.
    for k, start in enumerate(starts):
        rows = slice(start, start + window)
        times = t[rows]
        width = times[-1] - times[0]
        s = (times - times[0]) / width
        phi = (4 * s * (1 - s)) ** 3
        dphi = 192 * (s * (1 - s)) ** 2 * (1 - 2 * s) / width
        dt = np.diff(times)
        w = (np.r_[0., dt] + np.r_[dt, 0.]) / 2
        g[k] = (w * phi) @ terms[rows]
        b[k] = -(w * dphi) @ (x[rows] - x[rows.start])
    scale = np.linalg.norm(g, axis=0)
    if (not np.isfinite(g).all() or not np.isfinite(b).all() or
            not np.isfinite(scale).all() or np.any(scale == 0)):
        raise ValueError('Degenerate or nonfinite weak system. Check scales and excitation')
    design = g / scale
    rank = int(np.linalg.matrix_rank(design))
    if rank < terms.shape[1]:
        raise ValueError('Nonidentifiable weak library. Reduce terms or add excitation')
    norms = np.linalg.norm(b, axis=0)
    if not np.isfinite(norms).all():
        raise ValueError('Nonfinite response scale')
    coef = np.zeros((terms.shape[1], x.shape[1]))
    for j, norm in enumerate(norms):
        if norm == 0:
            continue
        active = np.arange(terms.shape[1])
        while active.size:
            beta = np.linalg.lstsq(design[:, active], b[:, j] / norm, rcond=None)[0]
            keep = np.abs(beta) >= threshold
            if keep.all():
                coef[active, j] = beta * norm / scale[active]
                break
            active = active[keep]
    residual = np.linalg.norm(g @ coef - b, axis=0)
    condition = float(np.linalg.cond(design))
    if not (np.isfinite(coef).all() and np.isfinite(residual).all() and np.isfinite(condition)):
        raise ValueError('Nonfinite result. Rescale data')
    return {'coefficients': coef, 'rank': rank, 'condition': condition,
            'windows': len(starts), 'weak_residual_norm': residual}
