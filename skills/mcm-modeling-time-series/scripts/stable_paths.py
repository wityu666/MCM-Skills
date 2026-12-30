"""Auditable point forecasts for an already released, regular prefix.

One function targets hourly 48-step paths with no publication gap. The other
targets annual levels, including shares when both bounds are supplied.
Inputs are never auto-filled. Neither method estimates counterfactual effects.
"""

from math import expm1, isfinite
from numbers import Integral, Real
from statistics import median, fmean

HOURS = 48
MENU = (
    "day",
    "week",
    "week_median",
    "week_blend",
    "recent_change",
    "phase_anomaly",
    "phase_return",
    "analog_three",
    "analog_five",
    "phase_slope",
)


def _float(x):
    if isinstance(x, bool) or not isinstance(x, Real) or not isfinite(x):
        raise ValueError("Use finite real observations and limits")
    return float(x)


def _positive(n):
    if isinstance(n, bool) or not isinstance(n, Integral) or n < 1:
        raise ValueError("Use a positive integer horizon")
    return int(n)


def _slope(x):
    return median((b - x[i]) / (j - i) for j, b in enumerate(x) for i in range(j))


def _coherence(x):
    distance = sum(abs(b - a) for a, b in zip(x, x[1:]))
    if not isfinite(distance):
        raise ValueError("Rescale before differencing")
    return min(1.0, abs(x[-1] - x[0]) / distance) if distance else 0.0


def _damp(h, tau):
    return -tau * expm1(-h / tau)


def annual_path(history, horizon, *, bounds=None, budget=None):
    """Project robust local and persistent slopes separately, in input units.

    The last observed value is the reference. A nonnegative optional budget
    is in mean annual absolute changes. Bounds must also contain the history.
    Prefer structural scenarios when future interventions are not specified.
    """
    h = _positive(horizon)
    if isinstance(history, (str, bytes, dict, set, frozenset)):
        raise ValueError("Pass the ordered prefix, not a string")
    try:
        x = list(map(_float, history))
    except TypeError as err:
        raise ValueError("Pass an annual time series") from err
    if not x:
        raise ValueError("An empty prefix has no last observation")
    if bounds is not None:
        if not isinstance(bounds, (tuple, list)) or len(bounds) != 2:
            raise ValueError("Provide two ordered finite bounds")
        lo, hi = map(_float, bounds)
        if not lo < hi or min(x) < lo or max(x) > hi:
            raise ValueError("Bounds must contain the historical data")
    if budget is not None and _float(budget) < 0:
        raise ValueError("The path budget must be nonnegative")
    n = len(x)
    scale = _float(fmean(abs(a - b) for a, b in zip(x, x[1:]))) if n > 1 else None
    if budget is not None and scale is None:
        raise ValueError("No scale for a budget on one observation")
    radius = _float(budget * scale) if budget is not None else None
    out = dict(
        n=n,
        origin=n - 1,
        reference=x[-1],
        horizon=h,
        scale=scale,
        mae_penalty_limit=radius,
        bounds=None if bounds is None else [lo, hi],
    )
    if n < 8:
        return dict(
            out,
            status="SHORT_HISTORY",
            recent=None,
            stable=None,
            trend=None,
            path=[x[-1]] * h,
            raw=[x[-1]] * h,
            shrink=0.0,
            mae_penalty_bound=0.0,
        )
    z = x[-16:]
    short, medium, long = map(_slope, (z[-5:], z[-9:], z))
    mid = median((short, medium, long))
    drift = (z[-1] - z[0]) / (len(z) - 1)
    grad = median([a - b for a, b in zip(z[1:], z)][-7:])
    recent = min(1.0, max(0.0, (_coherence(z[-5:]) - 0.4) / 0.5))
    stable = (
        min(1.0, max(0.0, (_coherence(z) - 0.3) / 0.6))
        if (short > 0 and long > 0 or short < 0 and long < 0)
        else 0.0
    )
    local = 0.5 * (short + mid) * (0.15 + 0.85 * recent)
    far = stable * (0.5 * mid + 0.25 * short + 0.25 * drift)
    medium_run = (0.4 * grad + 0.3 * mid + 0.3 * drift) * (0.4 + 0.6 * stable)
    raw = []
    for t in range(1, h + 1):
        # A persistent direction gets a longer memory. The slow extra term
        # decays too. A nearly alternating prefix cannot force unbounded drift.
        forecast = local * _damp(t, 5) + far * (_damp(t, 32) - _damp(t, 5))
        robust = medium_run * _damp(t, 8) + 0.1 * drift * _damp(t, 20)
        ratio = 0.4 if bounds is not None else 0.65
        v = _float(x[-1] + (1 - ratio) * forecast + ratio * robust)
        raw.append(min(hi, max(lo, v)) if bounds is not None else v)
    distance = _float(fmean(abs(p - x[-1]) for p in raw))
    w = 1.0 if radius is None or not distance else min(1.0, radius / distance)
    path = [_float(x[-1] + w * (p - x[-1])) for p in raw]
    if bounds is not None:
        path = [min(hi, max(lo, v)) for v in path]
    return dict(
        out,
        status="CANDIDATE",
        recent=recent,
        stable=stable,
        shrink=w,
        trend=dict(short=short, medium=medium, long=long, local=local, far=far, medium_run=medium_run),
        path=path,
        raw=raw,
        mae_penalty_bound=fmean(abs(p - x[-1]) for p in path),
    )


def _hourly_options(history, lower):
    """Batch x hours, aligned to the requested origin, with at least 14 days."""
    import numpy as np

    n, steps = history.shape
    days = steps // 24
    batch = np.arange(n)[:, None]
    ix = np.arange(HOURS)
    v = history.reshape(n, days, 24)
    now = v[:, -1]
    day = now[:, ix % 24]
    last = now[:, [-1]]
    blocks = np.arange(1, min(4, days // 7) + 1)[:, None]
    wk = history[:, ix[None, :] - 168 * blocks]
    week = wk[:, 0, :]
    typical = np.median(v[:, -14:], axis=1)
    med = np.median(wk, axis=1)
    center = typical[:, ix % 24]
    exp12 = np.exp(-(ix + 1) / 12)
    exp6 = np.exp(-(ix + 1) / 6)
    delta = np.median(np.diff(v[:, -5:], axis=1), axis=1)
    # Position 0 is the most recent possible complete two-day target.
    # The one-day descriptor and the target are disjoint and both observed.
    offsets = np.arange(2, days)
    distance = now[:, None] - v[:, -1 - offsets]
    # Multiply centered distances by 24 before summing. Integer histories
    # then retain mathematical ties. Accumulate in slot order on both APIs.
    total = np.cumsum(distance, axis=2)[:, :, -1:]
    centered = distance * 24 - total
    cost = np.cumsum(np.abs(centered), axis=2)[:, :, -1]
    if not np.isfinite(cost).all():
        raise ValueError("Rescale before comparing hourly shapes")
    pick = np.argsort(cost, axis=1, kind="stable")[:, :5]
    off = 24 * offsets[pick]
    hist = history[batch[:, :, None], ix[None, None, :] - off[:, :, None]]
    corrections = distance[batch, pick]
    tail = corrections[:, :, -6:]
    a3 = np.median(hist[:, :3] + tail[:, :3].mean(axis=2, keepdims=True), axis=1)
    decay = np.exp(-(ix + 1) / 7)
    a5 = np.median(
        hist + corrections[:, :, [-1]] * decay + np.median(tail, axis=2, keepdims=True) * (1 - decay),
        axis=1,
    )
    options = np.stack(
        [
            day,
            week,
            med,
            0.6 * med + 0.4 * week,
            day + (last - v[:, -2, -1:]) * exp6,
            center + (last - typical[:, [-1]]) * exp12,
            center + (last - center) * exp12,
            a3,
            a5,
            day + delta[:, ix % 24] * (1 + ix // 24),
        ],
        axis=1,
    )
    if lower is not None:
        np.maximum(options, lower, out=options)
    if not np.isfinite(options).all():
        raise ValueError("Rescale hourly data")
    return options, off


def _matrix(rows):
    import numpy as np

    try:
        a = np.asarray(rows)
        if a.ndim != 2 or a.dtype.kind not in "iuf" or not a.shape[0]:
            raise ValueError()
        # Mixed boolean and numeric lists should never silently coerce to 0/1.
        if not isinstance(rows, np.ndarray) and any(
            isinstance(v, (bool, np.bool_)) for r in rows for v in r
        ):
            raise ValueError()
        a = a.astype(float, copy=False)
    except (TypeError, ValueError, OverflowError) as err:
        raise ValueError("Use a nonempty matrix of finite hourly prefixes") from err
    if not np.isfinite(a).all():
        raise ValueError("Check dimensions and any unreleased or missing slots")
    return a


def hourly_batch(histories, *, budget=1.5, lower=None):
    """Row-independent 48-hour panel. All inputs through the last released hour.

    At most 56 full days enter the fit. The daily reference uses the matching
    24-hour phase, including at validation origins. The path bound covers MAE,
    not every single error. Do not assume a fixed daily grid across DST.
    """
    import numpy as np

    a = _matrix(histories)
    if lower is not None:
        lower = _float(lower)
        if np.min(a) < lower:
            raise ValueError("Historical values below the supplied floor")
    if _float(budget) < 0:
        raise ValueError("Nonnegative displacement cap required")
    n, total = a.shape
    if total < 24:
        raise ValueError("Need one full day for the daily baseline")
    steps = min(56, total // 24) * 24
    x = a[:, -steps:]
    folds = min(12, max(0, (steps - 336) // 48))
    ix = np.arange(1, HOURS + 1)
    ref = x[:, (ix - 1) % 24 - 24]
    scalediff = np.abs(x[:, 24:] - x[:, :-24]).mean(1) if steps > 24 else np.zeros(n)
    limit = budget * scalediff
    if not np.isfinite(limit).all():
        raise ValueError("Rescale history before constructing the limit")
    if folds < 4:
        return dict(
            status="SHORT_HISTORY",
            path=ref.copy(),
            reference=ref,
            raw=ref.copy(),
            folds=folds,
            starts=np.empty(0, dtype=int),
            analog_start=np.empty((n, 0), dtype=int),
            losses=np.empty((n, 0, len(MENU))),
            weights=np.zeros((n, len(MENU))),
            median_peak=None,
            peak_correction=None,
            peak_forecast=None,
            scale=scalediff,
            mae_penalty_limit=limit,
            mae_penalty_bound=np.zeros(n),
            shrink=np.zeros(n),
        )
    starts = np.arange(total - 48 * folds, total, 48)
    options, off = _hourly_options(x, lower)
    losses = []
    peak_err = []
    samples = []
    for start in starts:
        stop = start - total + steps
        prefix = x[:, :stop]
        v, _ = _hourly_options(prefix, lower)
        obs = x[:, stop : stop + 48]
        samples.append(obs.max(1))
        losses.append(np.abs(v - obs[:, None, :]).mean(2))
        peak_err.append(obs.max(1)[:, None] - v.max(2))
    loss = np.stack(losses, axis=1)
    tiny = np.finfo(float).tiny
    rowmax = loss.max(axis=2, keepdims=True)
    safe = loss / np.where(rowmax > 0, rowmax, 1.0)
    normal = safe / np.maximum(safe.mean(2, keepdims=True), tiny)
    mu = normal.mean(1)
    # Each window contributes once. For a zero relative loss, split the mass
    # among exact winners. The positive-loss branch is unit-invariant.
    best = mu.min(axis=1, keepdims=True)
    w = np.divide(best, mu, out=np.ones_like(mu), where=mu > 0) ** 4
    w /= w.sum(1, keepdims=True)
    raw = (options * w[:, :, None]).sum(1)
    dist = abs(raw - ref).mean(1)
    factor = np.minimum(1.0, limit / np.where(dist > 0, dist, 1.0))
    factor = np.where(dist == 0, 1.0, factor)
    path = ref + (raw - ref) * factor[:, None]
    if lower is not None:
        path = np.maximum(path, lower)
    bound = np.abs(path - ref).mean(1)
    pe = np.stack(peak_err, axis=1)
    correction = (np.median(pe, axis=1) * w).sum(1)
    peak = (options.max(2) * w).sum(1) + correction
    if lower is not None:
        peak = np.maximum(peak, lower)
    if not all(np.isfinite(z).all() for z in (loss, raw, path, w, peak, bound, correction)):
        raise ValueError("Use a common smaller unit to represent the inputs")
    return dict(
        status="CANDIDATE",
        path=path,
        reference=ref,
        raw=raw,
        folds=folds,
        starts=starts,
        analog_start=total - off,
        losses=loss,
        weights=w,
        scale=scalediff,
        shrink=factor,
        mae_penalty_limit=limit,
        mae_penalty_bound=bound,
        median_peak=np.median(np.stack(samples), axis=0),
        peak_forecast=peak,
        peak_correction=correction,
    )


def hourly_path(history, *, budget=1.5, lower=None):
    """A JSON-ready one-series result. Positions are zero based, including target starts."""
    if isinstance(history, (str, bytes, dict, set, frozenset)):
        raise ValueError("Supply ordered hourly observations")
    try:
        x = list(history)
    except TypeError as err:
        raise ValueError("One finite, regular hourly series is required") from err
    r = hourly_batch([x], budget=budget, lower=lower)
    out = {
        k: (
            v
            if k in ("status", "folds") or v is None
            else v.tolist() if k == "starts" else v[0].tolist()
        )
        for k, v in r.items()
    }
    out.update(
        menu=list(MENU), origin=len(x) - 1, history_start=max(0, len(x) - min(56, len(x) // 24) * 24)
    )
    return out
