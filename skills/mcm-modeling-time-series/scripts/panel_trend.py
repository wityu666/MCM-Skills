"""Conditional long-run panel forecast. Use with released, same-unit histories.

This is a challenger, never a model-selection decision. It compares a
line through historical levels with a fixed level and an issued path, and
shrinks the change as a whole. There is no target argument. Resolve release
lags, all common definitions, panel composition and baseline identity upstream.
"""
from numbers import Real
import numpy as np

if __package__:
    from .panel_reversion import _array, _tick
else:
    from panel_reversion import _array, _tick


def _plain(x, size):
    if np.ma.isMaskedArray(x):
        raise ValueError("Resolve masked arrays explicitly before issue")
    values = _array(x, size)
    if not np.isfinite(values).all():
        raise ValueError("Rescale the supplied values")
    return values


def _compute(x, reference, caps, delay, bounds):
    n, m = x.shape
    last = x[:, [-1]]
    h = reference.shape[1]
    t = delay + np.arange(1, h + 1)
    clip = lambda z: np.clip(z, 0.0, 1.0)
    # Work in relative levels, so arbitrary reporting units do not decide
    # whether a direction should be taken seriously.
    offset = x.min()
    span = float(x.max() - offset) or 1.0
    y = (x - offset) / span
    k = m // 3
    a, b, c = (np.median(z, axis=1) for z in (y[:, :k], y[:, k:-k], y[:, -k:]))
    # Equal block medians can round to opposite signs after a unit conversion.
    def direction(difference):
        return np.where(abs(difference) <= 64.0 * np.finfo(float).eps, 0.0, np.sign(difference))

    common = abs(direction(c - a).mean())
    sustained = (direction(b - a) * direction(c - b) > 0.0).mean()
    avg = y.mean(1)
    across = np.median(abs(avg - np.median(avg)))
    within = np.median(abs(y - avg[:, None]).mean(1))
    separation = across / (across + within) if across + within else 0.0
    trend = (
        clip((common - 0.32) / 0.52)
        * clip((sustained - 0.38) / 0.43)
        * clip((n - 3) / 12.0)
        * clip((separation - 0.10) / 0.55)
    )
    changes = np.diff(y, axis=1)
    movement = abs(changes).sum(1)
    net = np.divide(
        abs(y[:, -1] - y[:, 0]), movement, out=np.zeros(n), where=movement > 0.0
    )
    level = clip((0.88 - sustained) / 0.5) * clip((0.88 - np.median(net)) / 0.5)
    active = clip((np.diff(x, axis=1) != 0.0).mean(1) / 0.65)
    trend_weight = active * trend
    level_weight = (1.0 - trend_weight) * level
    tick = np.arange(m) - (m - 1.0) / 2
    slope = ((y - avg[:, None]) @ tick) / float(tick @ tick) * span
    linear = np.clip(last + slope[:, None] * t, *bounds)
    horizon = clip(t / 18.0)
    mean = np.clip(offset + avg[:, None] * span, *bounds)
    # Constant prefixes have zero allowance. Avoid making an arbitrary
    # solver-dependent movement fraction from cancellation in their mean.
    constant = (x == x[:, [-1]]).all(axis=1)
    mean[constant] = last[constant]
    proposal = reference + horizon * (
        0.45 * trend_weight[:, None] * (linear - reference)
        + 0.35 * level_weight[:, None] * (mean - reference)
    )
    proposal = np.clip(proposal, *bounds)
    diff = abs(proposal - reference)
    peak = diff.max(1)
    scale = abs(np.diff(x, axis=1)).mean(1)
    limit = scale * caps
    # One scalar per unit, to preserve convex trajectory restrictions.
    part = np.divide(limit, peak, out=np.ones(n), where=peak > limit)
    part[limit == 0.] = 0.
    path = np.clip(reference + part[:, None] * (proposal - reference), *bounds)
    # Cap *rounded* outputs too. Never widen a limit when adding a tiny
    # change to a very large level.
    active_rows = np.flatnonzero((abs(path - reference) > limit[:, None]).any(axis=1))
    for i in active_rows:
        low, high = 0.0, part[i]
        best = reference[i].copy()
        for _ in range(64):
            trial = low + (high - low) * 0.5
            if trial == low or trial == high:
                break
            p = np.clip(reference[i] + trial * (proposal[i] - reference[i]), *bounds)
            if np.max(abs(p - reference[i])) <= limit[i]:
                low, best = trial, p
            else:
                high = trial
        part[i] = low
        path[i] = best
    gap = abs(path - reference)
    if not all(np.isfinite(v).all() for v in (proposal, scale, limit, path, gap, slope)):
        raise ValueError("Rescale the supplied level or change")
    if np.any(gap > limit[:, None]):
        raise ValueError("No representable path at this scale")
    return dict(
        status="SCENARIO", path=path, reference=reference.copy(), proposal=proposal,
        steps=t, delay=delay, slope=slope, agreement=float(common), sustained=float(sustained),
        separation=float(separation), line_support=trend_weight, level_support=level_weight,
        change_limit=float(caps), fraction=part, scale=scale, budget=limit,
        point_bound=gap.max(1), mae_penalty_bound=gap.mean(1),
        tail_penalty_bound=gap[:, -5:].mean(1), terminal_penalty_bound=gap[:, -1],
    )


def panel_trend(history, reference, *, bounds, delay=0, change_limit=8.0):
    """Issue one scenario for at least two aligned annual histories.

    history has 12..256 observations per row. reference is a prespecified
    n-by-h forecast, starting delay+1 periods after the last observation.
    Use identical row/lead keys. The default constants were explored on
    25-year histories and 41-year horizons, with retrospective outcomes.
    For any truth, extra absolute error versus reference is at most
    change_limit times that unit's mean absolute historical first difference.
    The limit is never an accuracy guarantee, a probability or an interval.
    """
    x = _plain(history, 2)
    r = _plain(reference, 2)
    box = _plain(bounds, 1)
    lag = _tick(delay)
    if lag < 0 or lag + r.shape[1] >= 2**52:
        raise ValueError("Delay and target indices must be exact nonnegative integers")
    if x.shape[0] < 2 or x.shape[0] != r.shape[0] or not 12 <= x.shape[1] <= 256:
        raise ValueError("Use matching panel rows with 12 to 256 observations")
    if (isinstance(change_limit, (bool, np.bool_)) or not isinstance(change_limit, Real)
            or not 0 <= change_limit <= 100):
        raise ValueError("Use a finite multiplier between 0 and 100")
    if (len(box) != 2 or not box[0] < box[1]
            or any(z.min() < box[0] or z.max() > box[1] for z in (x, r))):
        raise ValueError("Give two ordered bounds covering the whole history and reference")
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        try:
            if not np.isfinite(box[1] - box[0]):
                raise ValueError("Rescale the bounds")
            return _compute(x, r, float(change_limit), lag, box)
        except (OverflowError, FloatingPointError) as exc:
            raise ValueError("Rescale the supplied levels") from exc
