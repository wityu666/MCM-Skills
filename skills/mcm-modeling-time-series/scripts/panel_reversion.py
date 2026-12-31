"""A conditional same-unit panel path using prefix-only estimates.

Each row is one comparable unit. Never preselect rows on future survival.
The peer effect and the unit's persistent difference are different terms.
Use separate calls for different units of measure or publication calendars.
"""

from numbers import Integral, Real
import numpy as np


def _array(x, ndim):
    a = np.asarray(x)
    if a.ndim != ndim or a.size == 0 or a.dtype.kind not in "iuf" or not np.isfinite(a).all():
        raise ValueError("Need a nonempty, finite numeric array of the stated dimension")
    if not isinstance(x, np.ndarray):
        for v in np.asarray(x, dtype=object).flat:
            if isinstance(v, (bool, np.bool_)):
                raise ValueError("Logical flags are not measurements")
    return a.astype(float)


def _tick(i):
    if isinstance(i, (bool, np.bool_)) or not isinstance(i, Integral) or abs(i) >= 2**53:
        raise ValueError("Use exact integer ticks, horizons and lags")
    return int(i)


def _level(z, steps):
    """Partial reversion with nonnegative local persistence, capped below one."""
    n = z.shape[1]
    mean = z.mean(axis=1)
    u = z - mean[:, None]
    den = (u[:, :-1] ** 2).sum(axis=1)
    num = (u[:, 1:] * u[:, :-1]).sum(axis=1)
    corr = np.divide(num, den, out=np.zeros_like(den), where=den > 0)
    rho = np.where(den > 0, np.clip(corr + 1.2 / n, 0.0, 0.98), 0.0)
    p = rho[:, None] ** steps
    floor = rho * (0.4 + 0.6 * rho)
    weight = p + floor[:, None] * (1.0 - p)
    return mean[:, None] + weight * (z[:, -1] - mean)[:, None], p, rho


def panel_reversion(history, horizon, *, bounds, delay=0, point_limit=None, pooling="repeatability"):
    """Unscored candidate for a regular, already-released rectangular panel.

    history = units by equally spaced years ending at a common cutoff.
    Omit incomplete training rows before calling and retain their IDs in
    a coverage ledger. Do not impute absences or interpolate data gaps.
    delay counts known unreleased slots between cutoff and decision date.
    The first returned point is at cutoff+delay+1. point_limit is a hard
    displacement limit from each unit's last value, in input units.
    Pooling modes use the same data. The repeatability mode uses the first
    and final thirds, whereas spread compares level variation to annual noise.
    Theoretical penalty bounds concern excess absolute error relative to
    last. They do not bound the error from an unknown future outcome.
    """
    if not isinstance(pooling, str) or pooling not in ("spread", "repeatability"):
        raise ValueError("Declare spread or repeatability before issue")
    raw = _array(history, 2)
    n, m = raw.shape
    h, d = _tick(horizon), _tick(delay)
    if n < 2 or m < 10 or h < 1 or d < 0:
        raise ValueError(
            "Use two or more peers, at least ten released years and a positive horizon"
        )
    _tick(h + d)
    limits = _array(bounds, 1)
    if len(limits) != 2 or not limits[0] < limits[1]:
        raise ValueError("Provide the ex ante physical or reporting range")
    lo, hi = limits
    if np.any(raw < lo) or np.any(raw > hi):
        raise ValueError("A history lies outside the declared bounds")
    if point_limit is not None and (
        isinstance(point_limit, (bool, np.bool_))
        or not isinstance(point_limit, Real)
        or not np.isfinite(point_limit)
        or point_limit < 0
    ):
        raise ValueError("A point limit must be nonnegative and finite")
    steps = np.arange(h, dtype=np.float64) + d + 1.0
    last = raw[:, -1, None]
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        try:
            # Normalize about a historical observation; bounds are not priors.
            anchor = raw.min()
            width = raw.max() - anchor
            if not np.isfinite(width) or not np.isfinite(hi - lo):
                raise ValueError("Rescale all values and bounds to the same units")
            if width == 0:
                width = 1.0
            x = (raw - anchor) / width
            common = np.median(x, axis=0, keepdims=True)
            rel = x - common
            common_path, _, common_rho = _level(common, steps)
            relative_path, transient, rho = _level(rel, steps)
            # Relative locations that repeat across disjoint eras should
            # not be shrunk as much as transient location differences.
            q = m // 3
            early, late = rel[:, :q].mean(axis=1), rel[:, -q:].mean(axis=1)
            scale = early @ early + late @ late
            support = None if scale == 0 else float(np.clip(2 * (early @ late) / scale, -1., 1.))
            if pooling == "spread":
                spread = np.mean(rel.mean(axis=1) ** 2)
                noise = np.mean(np.median(np.abs(np.diff(rel, axis=1)), axis=1) ** 2)
                stable = spread / (spread + 3.0 * noise) if spread + noise > 0 else 0.0
            else:
                stable = max(0., support or 0.)**2
            retained = stable + (1.0 - stable) * transient
            raw_path = anchor + width * (common_path + retained * relative_path)
            path = np.clip(raw_path, lo, hi)
            if point_limit is not None:
                path = last + np.clip(path - last, -float(point_limit), float(point_limit))
                path = np.clip(path, lo, hi)
            # Preserve time-constant rows if the entire panel is constant in time.
            if np.all(raw == last):
                path = np.repeat(last, h, axis=1)
            distance = np.abs(path - last)
            peer_path = (anchor + width * common_path).reshape(-1)
            per_row = distance.mean(axis=1)
            if not all(np.isfinite(v).all() for v in (path, peer_path, per_row)):
                raise ValueError("Nonfinite result. Rescale all measures together")
        except (OverflowError, FloatingPointError) as exc:
            raise ValueError("Numerically unsafe scale. Change the units") from exc
    return dict(
        status="CANDIDATE",
        units=n,
        years=m,
        delay=d,
        horizon=h,
        path=path,
        reference=last.ravel().copy(),
        center=peer_path,
        common_persistence=float(common_rho[0]),
        unit_persistence=rho,
        retention_floor=float(stable),
        cross_epoch_agreement=support,
        pooling=pooling,
        point_limit=point_limit,
        point_bound=distance.max(axis=1),
        mae_penalty_bound=per_row,
        terminal_penalty_bound=distance[:, -1],
        clipped=(raw_path < lo) | (raw_path > hi),
        steps=steps.astype(np.int64),
    )


def issue_panel(
    years,
    values,
    releases,
    ids,
    *,
    origin,
    horizon,
    length,
    bounds,
    comparable_since,
    point_limit=None,
    pooling="repeatability"
):
    """Issue on one shared release calendar, retaining unavailable unit IDs.

    None means missing as of the referenced original release. Year labels
    describe slots, release years describe when a slot first becomes available.
    A None release in the selected window is a gap, not a scheduled delay.
    For distinct unit release calendars use separate calls and do not mix
    publication vintages. Ignore observation values after the issue origin.
    """
    t, h, k, start = map(_tick, (origin, horizon, length, comparable_since))
    _tick(t + h)
    if h < 1 or k < 10 or start > t:
        raise ValueError("Invalid estimation length, horizon or comparability date")
    if any(
        isinstance(v, (str, bytes, set, frozenset, dict)) for v in (years, values, releases, ids)
    ):
        raise ValueError("Provide ordered arrays")
    yrs = list(map(_tick, years))
    keys = list(ids)
    cols = list(releases)
    matrix = list(values)
    if (
        not keys
        or len(keys) != len(matrix)
        or any(not isinstance(x, str) or not x.strip() for x in keys)
        or len(keys) != len(set(keys))
        or not yrs
        or any(b - a != 1 for a, b in zip(yrs, yrs[1:]))
        or t not in yrs
        or len(cols) != len(yrs)
    ):
        raise ValueError("Use distinct unit IDs and an unbroken axis including origin")
    for row in matrix:
        if (
            isinstance(row, (str, bytes, set, frozenset, dict))
            or not hasattr(row, "__len__")
            or len(row) != len(yrs)
        ):
            raise ValueError("Need one slot per year, including missing ones")
    cutoff = yrs.index(t)
    for j in range(cutoff + 1):
        if cols[j] is not None and _tick(cols[j]) < yrs[j]:
            raise ValueError("Cannot publish a measurement before its year")
        if cols[j] is None and any(row[j] is not None for row in matrix):
            raise ValueError("Measurements require an explicit publication year")
    while cutoff >= 0 and cols[cutoff] is not None and cols[cutoff] > t:
        cutoff -= 1
    first = cutoff - k + 1
    info = dict(
        origin=t,
        horizon=h,
        first_target=t + 1,
        last_target=t + h,
        units=keys,
        eligible=[],
        missing=[],
        available_through=None,
        history_start=None,
        latest_release=None,
        delay=None,
        forecast=None,
    )

    def fail(reason):
        return dict(info, status="UNAVAILABLE", reason=reason)

    if first < 0:
        return fail("SHORT_HISTORY")
    if yrs[first] < start:
        return fail("SCOPE_BREAK")
    if any(j is None or j > t for j in cols[first : cutoff + 1]):
        return fail("PUBLICATION_GAP")
    info.update(
        history_start=yrs[first],
        available_through=yrs[cutoff],
        latest_release=int(max(cols[first : cutoff + 1])),
        delay=t - yrs[cutoff],
    )
    panel = []
    for key, row in zip(keys, matrix):
        part = list(row[first : cutoff + 1])
        if any(v is None for v in part):
            info["missing"].append(key)
        else:
            info["eligible"].append(key)
            panel.append(_array(part, 1))
    if len(panel) < 2:
        return fail("NO_PEERS")
    forecast = panel_reversion(
        panel, h, bounds=bounds, delay=info["delay"], point_limit=point_limit, pooling=pooling
    )
    return dict(info, status="ISSUED", reason=None, forecast=forecast)
