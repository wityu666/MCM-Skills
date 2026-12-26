"""Spectral diagnostic for a specified real local linearization.

This is not a proof that the supplied point is an equilibrium or that a
nonlinear system is globally stable. See references/stability.md.
"""
import math
import numbers
import numpy as np


def _nonnegative(x, name):
    if isinstance(x, (bool, np.bool_)) or not isinstance(x, numbers.Real):
        raise ValueError(f"{name} must be a real scalar")
    if not math.isfinite(x) or x < 0:
        raise ValueError(f"{name} must be nonnegative and finite")
    return float(x)


def local_stability(operator, *, time, residual, residual_tol, margin_tol=1e-8):
    """Time is 'continuous' for f'(x*) and 'discrete' for the step map F'(x*).

    residual is the caller's scaled infinity norm of f(x*) or F(x*)-x*.
    A positive margin is the distance of the leading spectral value inside
    the stability boundary. A near-defective eigenbasis is flagged separately.
    """
    if not isinstance(time, str) or time not in {"continuous", "discrete"}:
        raise ValueError("time must be continuous or discrete")
    q = _nonnegative(residual, "residual")
    qtol = _nonnegative(residual_tol, "residual_tol")
    tol = _nonnegative(margin_tol, "margin_tol")
    a = np.asarray(operator)
    if (a.ndim != 2 or a.shape[0] != a.shape[1] or not a.size or a.dtype.kind not in "fiu"
            or not np.isfinite(a).all()):
        raise ValueError("a finite, real, nonempty square matrix is required")
    a = np.asarray(a, dtype=np.float64)
    if not np.isfinite(a).all():
        raise ValueError("operator outside the float64 range")
    result = dict(time=time, residual=q, residual_tol=qtol, margin_tol=tol,
                  status="RESIDUAL_TOO_LARGE", margin=None, eigenbasis_condition=None)
    if q > qtol:
        return result
    result["status"] = "INCONCLUSIVE_NUMERICS"
    try:
        roots, basis = np.linalg.eig(a)
        condition = float(np.linalg.cond(basis))
    except np.linalg.LinAlgError:
        return result
    if not np.isfinite(roots).all() or not math.isfinite(condition):
        return result
    result["eigenbasis_condition"] = condition
    gap = -np.max(roots.real) if time == "continuous" else 1-np.max(abs(roots))
    if not math.isfinite(gap):
        return result
    result["margin"] = float(gap)
    # A conservative numerical warning, not a certified perturbation bound.
    eps = np.finfo(float).eps
    with np.errstate(over="ignore"):
        scale = max(1.0, float(np.linalg.norm(a, np.inf)))
        guard = 32*a.shape[0]*eps*scale*condition
    if condition >= 1/math.sqrt(eps) or not math.isfinite(guard):
        return result
    if abs(gap) <= max(tol, guard):
        result["status"] = "INCONCLUSIVE_BOUNDARY"
    else:
        result["status"] = "LOCALLY_ASYMPTOTICALLY_STABLE" if gap > 0 else "UNSTABLE"
    return result
