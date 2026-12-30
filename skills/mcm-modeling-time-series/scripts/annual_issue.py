"""Issue a common annual path menu on a declared, regular publication clock.

Years are complete integer slots. Each input is the original release for
one year. Never supply subsequently revised values with the old release
dates. A missing slot is not zero. Use separate clocks for each vintage.
"""

from math import isfinite
from numbers import Integral, Real
from statistics import fmean

if __package__:
    from .annual_blend import annual_blend
    from .anchored_share import anchored_share
    from .balanced_share import balanced_share
    from .prefix_guard import prefix_guard
else:
    from annual_blend import annual_blend
    from anchored_share import anchored_share
    from balanced_share import balanced_share
    from prefix_guard import prefix_guard


def _tick(n):
    if isinstance(n, bool) or not isinstance(n, Integral) or abs(n) >= 2**53:
        raise ValueError("Use exact integer ticks, spans and release years")
    return int(n)


def _series(x):
    if isinstance(x, (str, bytes, set, frozenset, dict)):
        raise ValueError("Supply an ordered annual array")
    try:
        return list(x)
    except TypeError as e:
        raise ValueError("Expected annual records") from e


def annual_issue(
    years,
    values,
    released,
    *,
    origin,
    horizon,
    length,
    comparable_since,
    bounds=(0, 100),
    period=None,
    point_limit=None,
):
    """Return forecasts for origin+1 through origin+horizon or state why unavailable.

    Require an explicit row for every year up to and including origin.
    A scheduled but unpublished trailing observation has a release > origin
    and can be bridged. A missing value or publication gap inside the
    selected history suppresses the entire menu. No observations are
    borrowed across a change in definition. Length is fixed before issue.
    A point_limit constrains each of the four research candidates relative
    to last, not the raw level or cycle comparators. All rows after the
    decision date are ignored for estimation. No scoring or automatic switch.
    """
    yrs = list(map(_tick, _series(years)))
    v, dates = map(_series, (values, released))
    t, h, n, start = map(_tick, (origin, horizon, length, comparable_since))
    if not yrs or len(v) != len(yrs) or len(dates) != len(yrs):
        raise ValueError("Use equally long, nonempty columns")
    if any(b - a != 1 for a, b in zip(yrs, yrs[1:])) or not yrs[0] <= t <= yrs[-1]:
        raise ValueError("Provide each annual tick, including the issue year and explicit gaps")
    if n < 2 or h < 1 or start > t:
        raise ValueError("Use at least two historical years, a positive horizon and a valid regime")
    _tick(t + h)
    if period is not None and not 2 <= _tick(period) <= n:
        raise ValueError("Prespecify a supported period")
    if (
        not isinstance(bounds, (list, tuple))
        or len(bounds) != 2
        or any(isinstance(a, bool) or not isinstance(a, Real) or not isfinite(a) for a in bounds)
        or not bounds[0] < bounds[1]
    ):
        raise ValueError("Supply two ordered finite bounds")
    if point_limit is not None and (
        isinstance(point_limit, bool)
        or not isinstance(point_limit, Real)
        or not isfinite(point_limit)
        or point_limit < 0
    ):
        raise ValueError("Point limit must be a nonnegative finite number")
    # Truncate on the decision clock before inspecting measurements.
    j = t - yrs[0]
    for i in range(j + 1):
        if dates[i] is None:
            if v[i] is not None:
                raise ValueError("Each measured value requires its publication year")
        elif _tick(dates[i]) < yrs[i]:
            raise ValueError("Release predates its annual measurement")
    while j >= 0 and dates[j] is not None and dates[j] > t:
        j -= 1
    first = j - n + 1
    base = dict(
        origin=t,
        horizon=h,
        length=n,
        comparable_since=start,
        first_target=t + 1,
        last_target=t + h,
        available_through=None,
        history_start=None,
        delay=None,
        latest_release=None,
        forecasts={},
        penalties={},
    )

    def withheld(reason):
        return dict(base, status="UNAVAILABLE", reason=reason)

    if first < 0:
        return withheld("SHORT_HISTORY")
    if yrs[first] < start:
        return withheld("SCOPE_BREAK")
    if any(d is None or d > t for d in dates[first : j + 1]):
        return withheld("PUBLICATION_GAP")
    x = v[first : j + 1]
    if any(a is None for a in x):
        return withheld("MISSING_VALUE")
    delay = t - yrs[j]
    span = h + delay
    _tick(span)
    series = {}
    for k, model in (
        ("anchor", anchored_share),
        ("prefix", prefix_guard),
        ("balanced", balanced_share),
        ("blend", annual_blend),
    ):
        opts = {"period": period} if k == "blend" else {}
        result = model(x, span, bounds=bounds, point_limit=point_limit, **opts)
        series[k] = result["path"][delay:]
    x = list(map(float, x))
    controls = {"last": [x[-1]] * h, **{f"mean{k}": [fmean(x[-k:])] * h for k in (5, 10, 30)}}
    if period is not None:
        controls["cycle"] = [x[-int(period) + i % int(period)] for i in range(delay, span)]
    paths = {**controls, **series}
    costs = {}
    for key, path in paths.items():
        delta = [abs(a - x[-1]) for a in path]
        if len(path) != h or not all(map(isfinite, delta)):
            raise ValueError("Rescale observations and bounds")
        costs[key] = dict(maximum=max(delta), path=fmean(delta), terminal=delta[-1])
    base.update(
        status="ISSUED",
        reason=None,
        history_start=yrs[first],
        available_through=yrs[j],
        latest_release=int(max(dates[first : j + 1])),
        delay=delay,
        forecasts=paths,
        penalties=costs,
        reference=x[-1],
        controlled=list(series),
    )
    return base
