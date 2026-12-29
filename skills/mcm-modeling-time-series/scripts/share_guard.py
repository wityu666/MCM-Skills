"""A conservative alternative to annual_path for bounded, volatile shares."""

from math import isfinite
from numbers import Real
from statistics import fmean

if __package__:
    from .stable_paths import annual_path
else:
    from stable_paths import annual_path


def share_guard(history, horizon, *, bounds=(0, 100), budget=6, turnover=0.02, point_limit=None):
    """Dampen annual changes relative to a declared range and turnover scale.

    The released prefix must contain at least two observations. The product
    budget * turnover * (upper - lower) / 2 bounds additional full-path MAE
    relative to the last observed value for ANY outcomes. It is neither a
    bound on endpoint error nor an interval for the forecast target.
    Optional point_limit is a nonnegative maximum displacement from the
    last value in input units at every step, including the endpoint.
    """
    if bounds is None or budget is None:
        raise ValueError("Specify both the physical bounds and a finite budget")
    if (isinstance(turnover, bool) or not isinstance(turnover, Real)
            or not isfinite(turnover) or not 0 < turnover <= 1):
        raise ValueError("Use a turnover fraction in (0,1]")
    if point_limit is not None:
        if (isinstance(point_limit, bool) or not isinstance(point_limit, Real)
                or not isfinite(point_limit) or point_limit < 0):
            raise ValueError("Use a finite, nonnegative point limit in input units")
        point_limit = float(point_limit)
    out = annual_path(history, horizon, bounds=bounds, budget=budget)
    lo, hi = out["bounds"]
    length = (hi - lo) * float(turnover)
    if not isfinite(length) or length <= 0:
        raise ValueError("Rescale the data and bounds")
    cap = 0.5 * float(budget) * length
    if not isfinite(cap):
        raise ValueError("Rescale before computing a guarantee")
    s = out["scale"]
    # Evaluate the reciprocal branch for s > length to avoid overflow.
    if s <= length:
        g = 1 / (1 + (s / length) ** 2)
    else:
        ratio = (length / s) ** 2
        g = ratio / (1 + ratio)
    ref = out["reference"]
    pred = [min(hi, max(lo, ref + g * (z - ref))) for z in out["path"]]
    if point_limit is not None:
        pred = [min(ref + point_limit, max(ref - point_limit, z)) for z in pred]
        cap = min(cap, point_limit)
    return dict(
        out,
        point_limit=point_limit,
        point_bound=max(abs(z - ref) for z in pred),
        base_path=out["path"],
        base_shrink=out["shrink"],
        turnover=float(turnover),
        weight=g,
        path=pred,
        shrink=out["shrink"] * g,
        uniform_limit=cap,
        mae_penalty_limit=min(cap, g * out["mae_penalty_limit"]),
        mae_penalty_bound=fmean(abs(z - ref) for z in pred),
    )
