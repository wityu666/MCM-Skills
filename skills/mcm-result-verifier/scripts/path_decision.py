"""Validate complete, matched long-horizon forecast paths before choosing a challenger.

Validation rows may be unavailable; no test outcome can give permission.
Each record is one unit, one issue origin and one contiguous path. Weights
are single scalars for the complete path. Referenced timestamps are integer
ticks on one measurement clock; release is when the last label became known.
"""

from collections import defaultdict
from math import fsum, isfinite
from numbers import Real, Integral
from statistics import fmean

if __package__:
    from .forecast_stability import _overlap_check
else:
    from forecast_stability import _overlap_check


FIELDS = frozenset(
    ("unit", "region", "origin", "available", "released", "actual", "baseline", "candidate")
)


def _tick(x):
    if isinstance(x, bool) or not isinstance(x, Integral) or abs(x) >= 2**53:
        raise ValueError("Use exact integer years on a common clock")
    return int(x)


def _path(row, name, h):
    a = row[name]
    if isinstance(a, (bytes, str, dict, set, frozenset)):
        raise ValueError("Pass a complete numeric trajectory")
    try:
        a = list(a)
    except TypeError as err:
        raise ValueError("Expected a path of observations") from err
    if len(a) != h or any(isinstance(x, bool) or not isinstance(x, Real) or not isfinite(x) for x in a):
        raise ValueError("Missing/nonfinite value or mismatched time horizon")
    return tuple(map(float, a))


def _check(records, h, cutoff, expected):
    cells, assigned, times, out = {}, {}, set(), []
    for item in records:
        if not isinstance(item, dict) or item.keys() != FIELDS:
            raise ValueError("Use exactly the documented record fields")
        uid, reg = item["unit"], item["region"]
        if any(not isinstance(x, str) or not x or x.strip() != x for x in (uid, reg)):
            raise ValueError("Use stable unit and region identifiers")
        if assigned.setdefault(uid, reg) != reg:
            raise ValueError("A unit cannot switch regions inside one study")
        t, a, r = map(_tick, (item["origin"], item["available"], item["released"]))
        if not a <= t < _tick(t + h) <= r <= cutoff:
            raise ValueError("Only matured labels and prefix-only forecasts are admissible")
        if (uid, t) in times:
            raise ValueError("Duplicate unit and origin")
        times.add((uid, t))
        y, b, c = (_path(item, key, h) for key in ("actual", "baseline", "candidate"))
        for j, v in enumerate(y, 1):
            if cells.setdefault((uid, t + j), v) != v:
                raise ValueError("Overlapping windows disagree on the observed value")
        row = dict(unit=uid, region=reg, origin=t)
        for key, path in (("baseline", b), ("candidate", c)):
            err = [abs(v - q) for v, q in zip(y, path)]
            if not all(map(isfinite, err)):
                raise ValueError("Rescale before computing losses")
            row[key] = (fmean(err), fmean(err[-min(5, h) :]), err[-1])
        out.append(row)
    if expected is not None:
        need = []
        for pair in expected:
            if (
                not isinstance(pair, (tuple, list))
                or len(pair) != 2
                or not isinstance(pair[0], str)
                or not pair[0]
                or pair[0] != pair[0].strip()
            ):
                raise ValueError("Expected (unit, origin) pairs")
            need.append((pair[0], _tick(pair[1])))
        if times != set(need) or len(need) != len(set(need)):
            raise ValueError("Validation roster is incomplete, duplicated or unexpected")
    return out


def _drop_group(series, key):
    """Equal-weight origins after re-averaging remaining members, even if the panel is unbalanced."""
    cells = defaultdict(lambda: defaultdict(list))
    for r, v in series:
        cells[r["origin"]][r[key]].append(v)
    keys = sorted({k for values in cells.values() for k in values})
    if len(keys) < 2:
        return None, None
    by_origin = []
    for values in cells.values():
        if len(values) == 1:
            return None, None
        # Subtracting an aggregate for the largest magnitude group may
        # lose small gains. Re-sum its complement explicitly.
        total = fsum(q for vs in values.values() for q in vs)
        n = sum(len(vs) for vs in values.values())
        dominant = max(values, key=lambda k: abs(fsum(values[k])))
        adjusted = {}
        for k, vs in values.items():
            v = (
                fsum(y for group, ys in values.items() if group != k for y in ys)
                if k == dominant
                else fsum((total, -fsum(vs)))
            )
            adjusted[k] = v / (n - len(vs))
        by_origin.append((total / n, adjusted))
    score = {k: fmean(a.get(k, d) for d, a in by_origin) for k in keys}
    weakest = min(keys, key=score.get)
    return score[weakest], weakest


def _summary(rows, h, j):
    pairs = [(r, r["baseline"][j] - r["candidate"][j]) for r in rows]
    amounts, base, other, units = (defaultdict(list) for _ in range(4))
    for row, g in pairs:
        t = row["origin"]
        amounts[t].append(g)
        base[t].append(row["baseline"][j])
        other[t].append(row["candidate"][j])
        units[row["unit"]].append(g)
    time = sorted(amounts)
    values = [fmean(amounts[t]) for t in time]
    g0, u0 = _drop_group(pairs, "unit")
    g1, u1 = _drop_group(pairs, "region")
    return dict(
        baseline=fmean(fmean(v) for v in base.values()),
        candidate=fmean(fmean(v) for v in other.values()),
        gain=fmean(values),
        row_gain=fmean(g for _, g in pairs),
        unit_gain=fmean(fmean(x) for x in units.values()),
        min_delete_unit=g0,
        critical_unit=u0,
        min_delete_region=g1,
        critical_region=u1,
        worst_origin=min(values),
        **_overlap_check(time, values, h)
    )


def path_decision(
    records, *, horizon, locked_at, minimum=3, panel=True, tolerance=0.0, expected_keys=None
):
    """Decide on a prespecified full-path method. The output never reports award odds.

    Require agreement of overall, final block and endpoint performance
    against one predeclared baseline. Pass records separately for other
    competitors. A fallback is not evidence of equal accuracy. For one
    genuine series pass panel=False. Do not pool regions to create time.
    """
    h, minimum, cutoff = map(_tick, (horizon, minimum, locked_at))
    if h < 1 or minimum < 3 or type(panel) is not bool:
        raise ValueError(
            "Use a positive horizon, at least three disjoint origins and a valid panel flag"
        )
    if (
        isinstance(tolerance, bool)
        or not isinstance(tolerance, Real)
        or not isfinite(tolerance)
        or tolerance < 0
    ):
        raise ValueError("Use a nonnegative finite threshold in the reporting unit")
    rows = _check(records, h, cutoff, expected_keys)
    origins = sorted({r["origin"] for r in rows})
    spaced = []
    for t in origins:
        if not spaced or t - spaced[-1] >= h:
            spaced.append(t)
    units = {r["unit"] for r in rows}
    if not panel and len(units) > 1:
        raise ValueError("Use panel=True whenever there are multiple series")
    reasons = []
    if len(spaced) < minimum:
        reasons.append("INSUFFICIENT_DISJOINT_ORIGINS")
    results = {}
    for j, name in enumerate(("path", "last_block", "endpoint")):
        if not rows:
            results[name] = None
            continue
        z = _summary(rows, h, j)
        results[name] = z
        for k in ["gain", "row_gain", "unit_gain", "min_without_window"] + (
            ["min_delete_unit", "min_delete_region"] if panel else []
        ):
            if z[k] is None or z[k] <= tolerance:
                reasons.append(name + "." + k)
    return dict(
        choice="BASELINE" if reasons else "CANDIDATE",
        reasons=reasons,
        n=len(rows),
        origins=len(origins),
        disjoint=spaced,
        units=len(units),
        horizon=h,
        locked_at=cutoff,
        panel=panel,
        minimum=minimum,
        tolerance=float(tolerance),
        results=results,
    )
