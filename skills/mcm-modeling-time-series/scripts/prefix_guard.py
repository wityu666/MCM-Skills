"""Past-only annual trend with a cumulative deviation constraint on *every* prefix."""

from math import isfinite
from statistics import fmean

if __package__:
    from .share_guard import share_guard
else:
    from share_guard import share_guard


def prefix_guard(history, horizon, *, bounds=(0, 100), budget=6, turnover=0.02, point_limit=None):
    """Constrain the same damped proposal in chronological order, never rescale old steps.

    Unused displacement allowance may be carried forward within a path.
    The point limit is in original units. Neither guarantee is a confidence
    interval. Ask for a point limit if a late jump must be ruled out.
    """
    base = share_guard(
        history, horizon, bounds=bounds, budget=budget, turnover=turnover, point_limit=point_limit
    )
    ref, lo, hi = base["reference"], *base["bounds"]
    allowance = base["mae_penalty_limit"]
    weight = base["weight"]
    carry = 0.0
    path, used = [], []
    for raw in base["raw"]:
        carry += allowance
        if not isfinite(carry):
            raise ValueError("Rescale the series and budget")
        cap = carry if point_limit is None else min(carry, float(point_limit))
        step = min(cap, max(-cap, weight * (raw - ref)))
        value = min(hi, max(lo, ref + step))
        path.append(value)
        used.append(abs(value - ref))
        carry = max(0.0, carry - used[-1])
    return dict(
        status=base["status"],
        n=base["n"],
        horizon=base["horizon"],
        origin=base["origin"],
        reference=ref,
        bounds=base["bounds"],
        path=path,
        point_limit=base["point_limit"],
        point_bound=max(used),
        scale=base["scale"],
        weight=weight,
        prefix_limit=allowance,
        mae_penalty_bound=fmean(used),
        endpoint_penalty_bound=used[-1],
    )
