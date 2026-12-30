"""Limit extra absolute error against multiple predeclared baselines.

At each step k the user supplies reference paths r_j and budgets b_j >= 0.
The necessary and sufficient condition for |p-y|-|r_j-y| <= b_j for every
possible y in the common domain is |p-r_j| <= b_j. Necessity follows at
y=r_j. This is not a guarantee on |p-y|, a probability, or a forecast interval.
"""

from math import isfinite
from numbers import Real
from statistics import fmean


def _vector(x):
    if isinstance(x, (str, bytes, set, frozenset, dict)):
        raise ValueError("Use an ordered numeric array")
    try:
        values = list(x)
    except TypeError as e:
        raise ValueError("Use ordered numeric entries") from e
    if not values or any(
        isinstance(v, bool) or not isinstance(v, Real) or not isfinite(v) for v in values
    ):
        raise ValueError("Every requested step must have a finite value")
    return list(map(float, values))


def path_limits(proposal, references, budgets, *, bounds=(0, 100)):
    """Project one complete path or report every incompatible lead.

    One reference path per row. Give one nonnegative scalar per row in
    original units. Step numbers are one-based. The minimum common budget
    increment is diagnostic only. No relaxation is applied. Feasible
    projections commute with horizon extension for fixed input prefixes.
    """
    p, b, box = map(_vector, (proposal, budgets, bounds))
    if not isinstance(references, (list, tuple)) or not references:
        raise ValueError("Declare ordered reference paths")
    paths = [_vector(row) for row in references]
    if (
        len(box) != 2
        or not box[0] < box[1]
        or not isfinite(box[1] - box[0])
        or len(b) != len(paths)
        or min(b) < 0
        or any(len(v) != len(p) or min(v) < box[0] or max(v) > box[1] for v in paths)
    ):
        raise ValueError("Verify lengths, limits, domain and comparable units")
    lower = []
    upper = []
    missing = []
    out = []
    for k, raw in enumerate(p):
        low = max([box[0]] + [v[k] - cost for v, cost in zip(paths, b)])
        high = min([box[1]] + [v[k] + cost for v, cost in zip(paths, b)])
        lower.append(low)
        upper.append(high)
        missing.append(max(0.0, 0.5 * (low - high)))
        out.append(max(low, min(high, raw)))
    # Do not return a partly feasible trajectory as a complete forecast.
    conflicts = [i + 1 for i, (a, c) in enumerate(zip(lower, upper)) if a > c]
    stats = dict(
        lower=lower,
        upper=upper,
        shortfall=missing,
        minimum_common_increase=max(missing),
        conflict_leads=conflicts,
        horizon=len(p),
        budgets=b,
        bounds=box,
    )
    if conflicts:
        return dict(**stats, status="INCOMPATIBLE", path=None, penalties=None)
    summary = []
    for ref in paths:
        delta = [abs(a - c) for a, c in zip(out, ref)]
        summary.append(
            dict(
                maximum=max(delta), path=fmean(delta), last_block=fmean(delta[-5:]), terminal=delta[-1]
            )
        )
    return dict(**stats, status="FEASIBLE", path=out, penalties=summary)
