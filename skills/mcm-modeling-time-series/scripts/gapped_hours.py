"""A point-path candidate for a daily cycle with missing hourly readings.

One-hour slots, 28 days ending at the last observed slot, no publication gap.
No outcome data, no station pooling and no omission of true zeros.
"""
from math import exp, fsum, isfinite
from numbers import Real
from statistics import median


def gapped_hours(history, *, lower=None, budget=0.5):
    """Blend a phase anomaly and a level reversion on a complete clock.

    Missing observations are None. At least 95% coverage and one value for
    each phase are required. Return both the old comparator and the new path.
    budget limits full-path MAE deterioration relative to the comparator,
    in units of the mean absolute deviation from each phase's median.
    """
    if isinstance(history, (str, bytes, dict, set, frozenset)):
        raise ValueError("Provide the ordered hourly prefix")
    try:
        raw = list(history)
    except TypeError as exc:
        raise ValueError("Provide one ordered series") from exc

    def valid(v):
        return not isinstance(v, bool) and isinstance(v, Real) and isfinite(v)

    if not valid(budget) or budget < 0 or (lower is not None and not valid(lower)):
        raise ValueError("Check the displacement budget and lower bound")
    if any(v is not None and (not valid(v) or lower is not None and v < lower) for v in raw):
        raise ValueError("Use finite values within bounds or None gaps")
    x = [float(v) if v is not None else None for v in raw[-672:]]
    missing = x.count(None)
    if len(x) != 672 or x[-1] is None or missing > 33:
        raise ValueError("Need 28 days, at least 95% observed, including the last slot")
    centers, blend, support = [], [], []
    residuals = []
    for j in range(24):
        phase = [v for v in x[j::24] if v is not None]
        if not phase:
            raise ValueError("No observed donor for a phase")
        d = median(phase)
        centers.append(d)
        blend.append(0.75 * d + 0.25 * fsum(v / len(phase) for v in phase))
        support.append(len(phase))
        residuals.extend(abs(v - d) for v in phase)
    scale = fsum(residuals) / len(residuals)
    base, candidate = [], []
    for h in range(1, 49):
        i = (h - 1) % 24
        ref = centers[i] + exp(-h / 12) * (x[-1] - centers[i])
        start = (blend[i] + blend[-1]) / 2
        alt = blend[i] + exp(-h / 18) * (x[-1] - start)
        base.append(ref)
        candidate.append(max(alt, float(lower)) if lower is not None else alt)
    radius = scale * float(budget)
    distance = fsum(abs(a - b) for a, b in zip(base, candidate)) / 48
    factor = min(1.0, radius / distance) if distance else 1.0
    path = [b + factor * (a - b) for a, b in zip(candidate, base)]
    if lower is not None:
        path = [max(z, float(lower)) for z in path]
    bound = fsum(abs(a - b) for a, b in zip(path, base)) / 48
    if not all(isfinite(v) for v in [*path, *base, *candidate, radius, bound, scale]):
        raise ValueError("Use smaller input units")
    return dict(status="CANDIDATE", origin=len(raw) - 1, history_start=len(raw) - 672,
                missing=missing, support=support, centers=centers, mixed_centers=blend,
                reference=base, path=path, raw=candidate, scale=scale, shrink=factor,
                mae_penalty_bound=bound, mae_penalty_limit=radius)
