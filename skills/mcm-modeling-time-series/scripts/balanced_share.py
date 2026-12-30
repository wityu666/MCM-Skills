"""A second candidate for a bounded annual level, independent of the requested path length.

Blend damped trends with level estimates when differences alternate. All weights
are defined on the available prefix. They are research choices, not estimators
of causal regimes, support for extrapolation, or prediction intervals.
"""

from math import expm1, fsum, isfinite
from statistics import fmean
from numbers import Real

if __package__:
    from .anchored_share import anchored_share, _clip, _ramp
    from .stable_paths import annual_path
else:
    from anchored_share import anchored_share, _clip, _ramp
    from stable_paths import annual_path


def balanced_share(history, horizon, *, bounds=(0, 100), point_limit=None):
    """Issue a bounded conditional path and an absolute-error penalty limit vs last.

    The input must be regularly spaced, gap free, released, and in bounds.
    Pass percentage points for both the observations and the optional cap, or
    provide bounds and a cap on another common scale. Five to eight observed
    years use only the slow level response in anchored_share. Shorter histories
    get only last. Validate the full path, tail and endpoint before selection.
    """
    if isinstance(history, (str, bytes, dict, set, frozenset)):
        raise ValueError("Expected a released contiguous annual history")
    try:
        x = list(history)
    except TypeError as exc:
        raise ValueError("Expected a released contiguous annual history") from exc
    anchor = anchored_share(x, horizon, bounds=bounds)
    if point_limit is not None:
        if (
            isinstance(point_limit, bool)
            or not isinstance(point_limit, Real)
            or not isfinite(point_limit)
            or point_limit < 0
        ):
            raise ValueError("Use a finite nonnegative cap in data units")
        point_limit = float(point_limit)
    x = list(map(float, x))
    lo, hi = anchor["bounds"]
    w, last, n = hi - lo, x[-1], len(x)
    limit = 0.12 * w
    if point_limit is not None:
        limit = min(limit, point_limit)
    scale = max((abs(b - a) for a, b in zip(x, x[1:])), default=0.0)
    rho = rough = 0.0
    if scale and n > 2:
        d = [(b - a) / scale for a, b in zip(x, x[1:])]
        rho = fsum(a * b for a, b in zip(d, d[1:])) / fsum(v * v for v in d)
        rough = fmean(abs(b - a) for a, b in zip(d, d[1:])) / fmean(map(abs, d))
    anti = _ramp((-rho - 0.1) / 0.4)
    noise = _ramp((rough - 1.15) / 0.4)
    first = 0.25 * (anti + noise)
    second = 0.5 * anti * noise
    swing = _ramp((anchor["short_consistency"] - anchor["long_consistency"] - 0.5) / 0.3)
    confidence = swing * _ramp((rho + 0.15) / 0.15)
    strength = _ramp((n - 8) / 12.0)
    raw = annual_path(x, horizon, bounds=bounds, budget=None)["path"]
    to5 = fmean(a - last for a in x[-5:])
    to10 = fmean(a - last for a in x[-10:])
    prediction = []
    for k, (a, t) in enumerate(zip(anchor["path"], raw), 1):
        damp = _clip(anchor["scale_weight"] * (t - last), 0.02 * w)
        center = 0.65 * damp + 0.35 * (a - last)
        trend = (1 - first) * center + first * to5 * (-expm1(-k / 5.0))
        blended = (1 - confidence) * trend + confidence * (a - last)
        level = (1 - second) * blended + second * to10
        delta = (1 - strength) * (a - last) + strength * level
        v = min(hi, max(lo, last + _clip(delta, limit)))
        if not isfinite(v):
            raise ValueError("Rescale annual series")
        prediction.append(v)
    diff = [abs(a - last) for a in prediction]
    return dict(
        status=anchor["status"],
        n=n,
        horizon=int(horizon),
        origin=n - 1,
        bounds=[lo, hi],
        reference=last,
        point_limit=point_limit,
        path=prediction,
        difference_lag_ratio=rho,
        roughness=rough,
        five_weight=first,
        ten_weight=second,
        anchor_weight=confidence,
        blend_weight=strength,
        uniform_limit=limit,
        point_bound=max(diff),
        mae_penalty_bound=fmean(diff),
        endpoint_penalty_bound=diff[-1],
    )
