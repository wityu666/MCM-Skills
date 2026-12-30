"""An optional recency-weighted annual combination for short validation records.

Accept a contiguous *released* prefix and ex ante limits. This produces a
scenario, not authorization to replace an incumbent. Historical pseudo-issues
are dependent. Use disjoint final evaluation dates and strong domain baselines.
"""

from math import exp, fsum, isfinite, sqrt
from numbers import Integral, Real
from statistics import fmean

if __package__:
    from .anchored_share import anchored_share
    from .prefix_guard import prefix_guard
else:
    from anchored_share import anchored_share
    from prefix_guard import prefix_guard


def _paths(x, h, bounds, period):
    out = [
        [x[-1]] * h,
        anchored_share(x, h, bounds=bounds)["path"],
        prefix_guard(x, h, bounds=bounds)["path"],
        *[[fmean(x[-j:])] * h for j in (5, 10, 30)],
    ]
    if period is not None:
        out.append([x[-period + i % period] for i in range(h)])
    return out


def annual_blend(history, horizon, *, bounds=(0, 100), period=None, point_limit=None):
    """Historical loss blend with a frozen expert set and one common vector of weights.

    Default level baselines use up to the last 5, 10 or 30 observations.
    Supply a period only with external justification. Each internal origin
    uses the next at most 16 already known years. Requesting a longer path
    never changes previously computed steps for the same input and options.
    """
    if isinstance(history, (str, bytes, dict, set, frozenset)):
        raise ValueError("Supply an ordered annual prefix")
    try:
        x = list(history)
    except TypeError as exc:
        raise ValueError("Supply an ordered annual prefix") from exc
    first = anchored_share(x, horizon, bounds=bounds, point_limit=point_limit)
    lo, hi = first["bounds"]
    if period is not None and (
        isinstance(period, bool) or not isinstance(period, Integral) or period < 2 or period > len(x)
    ):
        raise ValueError("Use a justified integer period supported by the prefix")
    x = list(map(float, x))
    n, h = len(x), int(horizon)
    names = ["last", "anchor", "prefix", "mean5", "mean10", "mean30"]
    if period is not None:
        period = int(period)
        names.append("cycle")
    # No fictitious zero loss for experts unavailable on a short prefix.
    folds = []
    totals = [0.0] * len(names)
    for end in range(max(8, period or 0), n, 2):
        length = min(n - end, 16)
        simulated = _paths(x[:end], length, (lo, hi), period)
        loss = [fmean(abs(v - y) for v, y in zip(g, x[end : end + length])) for g in simulated]
        weight = sqrt(length) * exp(-(n - end) / 15.0)
        folds.append(dict(origin=end - 1, steps=length, last_label=end + length - 1, weight=weight))
        for i, v in enumerate(loss):
            totals[i] += weight * v
    if not folds:
        values = first["path"]
        weights = [float(k == "anchor") for k in names]
        status = "NO_INTERNAL_VALIDATION"
        relative = None
    else:
        scale = fmean(totals)
        if not isfinite(scale):
            raise ValueError("Rescale the history")
        relative = [v / scale if scale else 0.0 for v in totals]
        changes = [b - a for a, b in zip(x, x[1:])]
        scale = max(map(abs, changes))
        rho = 0.0
        if scale:
            changes = [v / scale for v in changes]
            rho = fsum(a * b for a, b in zip(changes, changes[1:])) / fsum(v * v for v in changes)
        # More mass on stable level estimates when first differences reverse.
        mean_prior = 0.15 + min(1.0, max(0.0, (-rho - 0.15) / 0.20))
        priors = [1.25] * 3 + [mean_prior] * 3 + ([1.0] if period else [])
        smallest = min(relative)
        raw = [p * exp(-10.0 * (v - smallest)) for p, v in zip(priors, relative)]
        weights = [v / fsum(raw) for v in raw]
        estimates = _paths(x, h, (lo, hi), period)
        values = []
        for path in zip(*estimates):
            deviation = fsum(w * (p - x[-1]) for w, p in zip(weights, path))
            if point_limit is not None:
                deviation = min(float(point_limit), max(-float(point_limit), deviation))
            values.append(min(hi, max(lo, x[-1] + deviation)))
        status = "CANDIDATE"
    distances = [abs(v - x[-1]) for v in values]
    return dict(
        status=status,
        path=values,
        horizon=h,
        n=n,
        origin=n - 1,
        period=period,
        reference=x[-1],
        methods=names,
        weights=weights,
        validation=folds,
        relative_loss=relative,
        point_bound=max(distances),
        mae_penalty_bound=fmean(distances),
        endpoint_penalty_bound=distances[-1],
        point_limit=first["point_limit"],
        bounds=[lo, hi],
    )
