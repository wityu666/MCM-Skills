"""Prefix-only stress candidate for a bounded yearly level, on its original scale.

Compare to last and share_guard on the same issued observations. This function
does not select itself, repair missing dates, estimate uncertainty, or
infer that a smooth historical series will stay smooth.
"""

from math import expm1, isfinite
from numbers import Real
from statistics import fmean

if __package__:
    from .stable_paths import annual_path, _coherence
else:
    from stable_paths import annual_path, _coherence


def _ramp(z):
    return min(1.0, max(0.0, z))


def _clip(z, cap):
    return max(-cap, min(cap, z))


def anchored_share(history, horizon, *, bounds=(0, 100), point_limit=None):
    """Return a horizon-consistent conditional path and pointwise loss budget.

    The caller supplies a contiguous, regular annual prefix known at issue.
    Use one independent level (not an unbalanced mix of parts) per call.
    Physical bounds and the optional displacement cap are in input units.
    Penalty bounds are relative to last-observation absolute error; they are
    not prediction intervals or a maximum error against the unknown truth.
    """
    if isinstance(history, (str, bytes, dict, set, frozenset)) or bounds is None:
        raise ValueError("Provide an ordered prefix and two finite bounds")
    try:
        values = list(history)
    except TypeError as error:
        raise ValueError("Expected a single ordered annual prefix") from error
    if point_limit is not None:
        if (
            isinstance(point_limit, bool)
            or not isinstance(point_limit, Real)
            or not isfinite(point_limit)
            or point_limit < 0
        ):
            raise ValueError("Use a finite nonnegative cap in data units")
        point_limit = float(point_limit)
    # The unbudgeted trajectory is prefix-invariant: computing extra years
    # cannot modify its earlier values. Do not divide by forecast horizon.
    annual = annual_path(values, horizon, bounds=bounds, budget=None)
    x = [float(z) for z in values]
    lo, hi = annual["bounds"]
    width = hi - lo
    if not isfinite(width) or width * 0.02 <= 0:
        raise ValueError("Rescale annual units and bounds")
    n, last = len(x), x[-1]
    short = _coherence(x[-5:])
    medium = _coherence(x[-13:])
    strength = _ramp((n - 8) / 8.0)
    weight = strength * _ramp((short - 0.65) / 0.25)
    persistent = strength * _ramp((min(short, medium) - 0.80) / 0.20)
    # The fallback is halfway toward the trailing five-year mean. A sample
    # shorter than five observations gives only the last observed level.
    revert = 0.5 * fmean(z - last for z in x[-5:]) if n >= 5 else 0.0
    v = annual["scale"]
    length = width * 0.02
    if v is None or v == 0:
        shrink = 1.0
    elif v > length:
        r = (length / v) ** 2
        shrink = r / (1 + r)
    else:
        shrink = 1 / (1 + (v / length) ** 2)
    cap1, cap2 = width * 0.03, width * 0.12
    cap = (1.0 - persistent) * cap1 + persistent * cap2
    if point_limit is not None:
        cap = min(cap, point_limit)
    path = []
    for step, r in enumerate(annual["path"], 1):
        trend = shrink * (r - last)
        bounded = (1 - persistent) * _clip(trend, cap1) + persistent * _clip(trend, cap2)
        level = revert * (-expm1(-step / 5.0))
        delta = _clip((1 - weight) * level + weight * bounded, cap)
        path.append(min(hi, max(lo, last + delta)))
    distances = [abs(z - last) for z in path]
    return dict(
        status="LAST_ONLY" if n < 5 else "LEVEL_ONLY" if n <= 8 else "CANDIDATE",
        n=n,
        horizon=int(horizon),
        origin=n - 1,
        bounds=[lo, hi],
        reference=last,
        short_consistency=short,
        long_consistency=medium,
        history_strength=strength,
        local_weight=weight,
        persistence_weight=persistent,
        reversion=revert,
        scale=v,
        scale_weight=shrink,
        point_limit=point_limit,
        path=path,
        point_bound=max(distances),
        uniform_limit=cap,
        mae_penalty_bound=fmean(distances),
        endpoint_penalty_bound=distances[-1],
    )
