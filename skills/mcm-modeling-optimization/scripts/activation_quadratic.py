"""Small fixed-charge convex allocations, solved by subset enumeration.

Rows are [capacity, fixed cost, marginal cost at zero, quadratic coefficient].
Demand is an equality. There is no network, joint capacity or startup chronology.
Integer input units keep the breakpoints resolvable. Flows are continuous.
The reported lower estimate is a floating-point diagnostic, not interval arithmetic.
"""

from math import fsum, isfinite
from numbers import Real


def _scalar(x, low, high):
    if isinstance(x, bool) or not isinstance(x, Real) or not low <= x <= high or int(x) != x:
        raise ValueError("Use bounded integer data in preselected units")
    return int(x)


def _active(rows, demand, mask):
    indices = [j for j in range(len(rows)) if mask & (1 << j)]
    if sum(rows[j][0] for j in indices) < demand:
        return None
    # For a fixed set, the marginal-cost multiplier is monotone and
    # allocation is piecewise affine in it. Interpolate in the active band
    # using endpoint flows to avoid subtracting close large multipliers.
    knots = sorted({v for j in indices for u, _, c, a in [rows[j]] for v in (c, c + 2 * a * u)})
    x, left = [0.0] * len(rows), 0
    for right in knots:
        y = [0.0] * len(rows)
        for j in indices:
            u, _, c, a = rows[j]
            y[j] = min(u, max(0.0, (right - c) / (2 * a)))
        if fsum(y) >= demand:
            break
        x, left = y, right
    step = fsum(y) - fsum(x)
    if step <= 0:
        raise ArithmeticError("Cannot determine marginal-cost interval")
    t = (demand - fsum(x)) / step
    z = [a + t * (b - a) for a, b in zip(x, y)]
    price = left + t * (right - left)
    fixed = sum(rows[j][1] for j in indices)
    cost = fixed + fsum((rows[j][2] + rows[j][3] * z[j]) * z[j] for j in indices)

    # Evaluate min_{0<=x<=u} (a*x^2 + (c-price)*x) on each active row.
    def low(j):
        u, _, c, a = rows[j]
        q = min(u, max(0.0, (price - c) / (2 * a)))
        return (c - price + a * q) * q

    lower = fixed + price * demand + fsum(low(j) for j in indices)
    if not isfinite(cost) or abs(fsum(z) - demand) > 1e-8 or abs(cost - lower) > 1e-7 * max(1.0, cost):
        raise ArithmeticError("Recheck units and numerical precision")
    return cost, z, lower


def activation_quadratic(rows, demand):
    """Return a small allocation with a dual diagnostic and a zero-based bit mask."""
    try:
        raw = [list(row) for row in rows]
    except TypeError as exc:
        raise ValueError("Need a numeric row matrix") from exc
    if not 1 <= len(raw) <= 12 or any(len(row) != 4 for row in raw):
        raise ValueError("Need one to twelve rows with four columns")
    data = [[_scalar(x, int(j in (0, 3)), 100000) for j, x in enumerate(row)] for row in raw]
    d = _scalar(demand, 0, 1200000)
    if d == 0:
        return dict(
            status="FEASIBLE", mask=0, flows=[0.0] * len(data), cost=0.0, lower=0.0, gap=0.0, subsets=0
        )
    best, bound, tested = None, float("inf"), 0
    for mask in range(1, 1 << len(data)):
        part = _active(data, d, mask)
        if part is None:
            continue
        tested += 1
        value, z, lower = part
        bound = min(bound, lower)
        if best is None or value < best[0]:
            best = value, mask, z
    if not best:
        return dict(
            status="INFEASIBLE", mask=None, flows=None, cost=None, lower=None, gap=None, subsets=0
        )
    value, mask, z = best
    return dict(
        status="FEASIBLE",
        mask=mask,
        flows=z,
        cost=value,
        lower=bound,
        gap=max(0.0, value - bound),
        subsets=tested,
    )
