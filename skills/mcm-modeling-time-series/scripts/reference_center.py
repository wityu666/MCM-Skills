"""Pointwise minimax added absolute loss with a fixed, ex ante reference set.

No observations or labels are read here. Use complete comparable baseline
paths that were computable on the same publication clock. This scenario is
not authorized to override a specified forecast or to relax hard budgets.
"""

from math import isfinite
from numbers import Real
from statistics import fmean

if __package__:
    from .path_limits import _vector
else:
    from path_limits import _vector


def reference_center(references, *, bounds=(0, 100), primary_limit=None):
    """Minimize worst excess vs *any* declared reference, one lead at a time.

    Rows are forecasts, columns are leads. An optional nonnegative primary_limit
    is a hard maximum displacement from the first row only, in original units.
    For a fixed baseline j the maximum excess in path MAE is the average
    distance to j, attained at y=r_j. The reported fixed-reference worst
    need not be globally minimal when paths cross. Fallback choices are
    never learned from future observations.
    """
    if not isinstance(references, (list, tuple)) or len(references) < 2:
        raise ValueError("Provide at least two complete forecast rows")
    paths = [_vector(row) for row in references]
    a = _vector(bounds)
    if (
        len(a) != 2
        or not a[0] < a[1]
        or not isfinite(a[1] - a[0])
        or any(len(q) != len(paths[0]) or min(q) < a[0] or max(q) > a[1] for q in paths)
    ):
        raise ValueError("Use one finite reporting scale, domain and horizon")
    if primary_limit is not None and (
        isinstance(primary_limit, bool)
        or not isinstance(primary_limit, Real)
        or not isfinite(primary_limit)
        or primary_limit < 0
    ):
        raise ValueError("Use a finite nonnegative primary limit")
    cap = None if primary_limit is None else float(primary_limit)
    answer = []
    floor = []
    radius = []
    distance = []
    applied = []
    for i, col in enumerate(zip(*paths)):
        lo, hi = min(col), max(col)
        width = hi - lo
        mid = lo + width / 2
        low = max(lo, col[0] - cap) if cap is not None else lo
        high = min(hi, col[0] + cap) if cap is not None else hi
        use = min(high, max(low, mid))
        answer.append(use)
        if use != mid:
            applied.append(i + 1)
        floor.append(width / 2)
        radius.append(max(hi - use, use - lo))
        distance.append(abs(use - col[0]))

    # Scale before summing to avoid overflow in averages of large levels.
    def mean(x):
        scale = max(x)
        return scale * fmean(v / scale for v in x) if scale else 0.0

    penalties = []
    for p in paths:
        diff = [abs(u - v) for u, v in zip(answer, p)]
        penalties.append(
            dict(maximum=max(diff), path=mean(diff), last_block=mean(diff[-5:]), terminal=diff[-1])
        )
    return dict(
        status="SCENARIO",
        path=answer,
        primary_limit=cap,
        clipped_leads=applied,
        primary_displacement=distance,
        minimum_unconstrained=floor,
        worst_per_step=radius,
        reference_count=len(paths),
        horizon=len(answer),
        penalties=penalties,
        worst_fixed_mae=max(c["path"] for c in penalties),
        mean_step_bound=mean(radius),
        worst_terminal=radius[-1],
        maximum=max(radius),
    )
