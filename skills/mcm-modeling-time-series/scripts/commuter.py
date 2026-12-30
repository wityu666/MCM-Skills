"""Nonnegative hourly counts on a declared local weekday calendar; no holiday input."""

from math import isfinite
from numbers import Integral, Real
from statistics import fmean, median


def _value(x):
    if isinstance(x, bool) or not isinstance(x, Real) or not isfinite(x) or x < 0:
        raise ValueError("Supply observations or bounds in finite nonnegative units")
    return float(x)


def commuter_path(history, start_weekday, *, relative_budget=0.15):
    """Issue 48 hourly counts starting at midnight on Monday=0 ... Sunday=6.

    Supply chronological reporting slots, keeping missing values as None.
    The reference is same weekday and hour over the preceding four weeks.
    Weekend denotes Saturday/Sunday. Do not infer the date from the data.
    The budget limits *added* MAE relative to the above reference, as a
    fraction of its mean. It is not a claim about relative forecast error.
    """
    if (
        not isinstance(start_weekday, Integral)
        or isinstance(start_weekday, bool)
        or not 0 <= start_weekday <= 6
    ):
        raise ValueError("Declare the weekday of the first target midnight, Monday=0")
    budget = _value(relative_budget)
    if isinstance(history, (str, bytes, dict, set, frozenset)):
        raise ValueError("Supply an ordered series with None gaps")
    try:
        values = [None if a is None else _value(a) for a in history]
    except TypeError as e:
        raise ValueError("An ordered series is required") from e
    n = len(values)
    if n < 672:
        raise ValueError("Need four weeks of observations before target midnight")
    x = values[-672:]
    if x.count(None) > 33:
        raise ValueError("Less than 95 percent of the retained clock is observed")
    days = [x[i : i + 24] for i in range(0, 672, 24)]
    weekday = int(start_weekday)
    ref = []
    broad = []
    week_mean = []
    support = []
    kind_support = []
    for h in range(48):
        available = [x[h - 168 * j] for j in range(1, 5) if x[h - 168 * j] is not None]
        if not available:
            raise ValueError("A target hour has no prior same-weekday observation")
        category = ((weekday + h // 24) % 7) >= 5
        wider = [
            d[h % 24]
            for i, d in enumerate(days)
            if ((weekday + i) % 7 >= 5) == category and d[h % 24] is not None
        ]
        ref.append(median(available))
        week_mean.append(fmean(available))
        broad.append(median(wider))
        support.append(len(available))
        kind_support.append(len(wider))
    # Compare yesterday with the same weekday in the preceding three weeks.
    # Retain only common clock positions. A day with gaps is not a shorter workday.
    rows = [days[j] for j in (6, 13, 20, 27)]
    common = [j for j in range(24) if all(r[j] is not None for r in rows)]
    adj = 1.0
    if len(common) >= 18:
        levels = [fmean(d[k] for k in common) for d in rows]
        base = median(levels[:3])
        if base > 0:
            adj = 1 + 0.15 * (min(1.75, max(0.45, levels[-1] / base)) - 1)
    raw = [(0.5 * a + 0.25 * b + 0.25 * c) * adj for a, b, c in zip(ref, week_mean, broad)]
    dist = fmean(abs(p - q) for p, q in zip(raw, ref))
    bound = budget * fmean(ref)
    if not all(isfinite(t) for t in (*raw, *ref, *week_mean, *broad, dist, bound)):
        raise ValueError("Rescale the inputs before forecasting")
    weight = min(1.0, bound / dist) if dist > 0 else 1.0
    path = [a + weight * (b - a) for a, b in zip(ref, raw)]
    return dict(
        status="CANDIDATE",
        origin=n - 1,
        history_start=n - 672,
        start_weekday=weekday,
        missing=x.count(None),
        support=support,
        kind_support=kind_support,
        matched=len(common),
        adjustment=adj,
        reference=ref,
        weekday_mean=week_mean,
        day_type=broad,
        path=path,
        raw=raw,
        shrink=weight,
        mae_penalty_limit=bound,
        mae_penalty_bound=fmean(abs(p - q) for p, q in zip(path, ref)),
    )
