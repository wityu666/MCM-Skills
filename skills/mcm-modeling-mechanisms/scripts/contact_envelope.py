"""Couple a dimensionless parabolic envelope to a layered energy absorber.

All lengths share one arbitrary unit. These are bounds on a synthetic inert
load and a supplied resistance law. There is no human or safety model.
"""

from math import ceil, isfinite, sqrt
from numbers import Real, Integral


def _num(a):
    if not isinstance(a, Real) or isinstance(a, bool) or not isfinite(a):
        raise ValueError("Use a finite dimensionless scalar")
    return float(a)


def _pair(a):
    if isinstance(a, (str, bytes)):
        raise ValueError("Supply an ordered pair")
    try:
        low, high = map(_num, a)
    except TypeError as e:
        raise ValueError("Supply an ordered pair") from e
    if low > high:
        raise ValueError("Inverted range")
    return low, high


def contact_envelope(apex, curvature, obstacle, footprint, shifts, limits, cells, *, coupling=0.0):
    """Test a *fixed* layer depth and report geometry and separate margins.

    z=A-k*x^2. obstacle=(half-width,top), footprint=(width,breadth),
    shifts=(dx,dy) are half-ranges, limits=(weight,height_limit,peak_ratio).
    cells=(side,depth,weak_work_per_height,peak_force,stroke_fraction).
    Response inputs must bound all offsets in the intended contact set.
    Partial horizontal energy is a stress hypothesis; zero is vertical only.
    """
    if any(
        isinstance(v, (str, bytes, dict, set, frozenset))
        for v in (apex, curvature, obstacle, footprint, shifts, limits, cells)
    ):
        raise ValueError("Supply ordered dimensions, offsets and physical bounds")
    low, high = _pair(apex)
    slow, fast = _pair(curvature)
    try:
        a, b = map(_num, obstacle)
        x, y = map(_num, footprint)
        dx, dy = map(_num, shifts)
        weight, ceiling, cap = map(_num, limits)
        side, layers, work, force, stroke = cells
        side, work, force, stroke = map(_num, (side, work, force, stroke))
    except TypeError as e:
        raise ValueError("Incomplete envelope or response data") from e
    coupling = _num(coupling)
    if (
        isinstance(layers, bool)
        or not isinstance(layers, Integral)
        or not 1 <= layers < 2**53
        or min(slow, x, y, weight, side, cap, ceiling, low, stroke) <= 0
        or min(a, b, dx, dy, force, work) < 0
        or stroke > 1
        or not 0 <= coupling <= 1
        or work > stroke * force
    ):
        raise ValueError("Inconsistent cell response, envelope or dimensions")
    height = _num(side * int(layers))
    clear = _num(low - fast * a * a - b)
    if height >= low:
        return dict(status="NO_DESCENDING_CONTACT", feasible=False, height=height, clearance=clear)
    first = _num(sqrt((low - height) / fast))
    last = _num(sqrt((high - height) / slow))
    gap = _num(first - dx - x / 2 - a)
    span = _num(last - first + 2 * dx + x)
    nx, ny = ceil(_num(span / side)), ceil(_num((y + 2 * dy) / side))
    if any(z < 1 or z >= 2**53 for z in (nx, ny, layers, nx * ny * int(layers))):
        raise ValueError("Rescale the lengths or reduce the layer count")
    worst = _num(high - height + coupling / (4 * slow))
    residual = _num(height * (work - weight * stroke) - weight * worst)
    peak = _num(cap - force / weight)
    reasons = [
        s
        for s, v in (
            ("obstacle", clear),
            ("offset", gap),
            ("height", ceiling - height),
            ("work", residual),
            ("peak", peak),
        )
        if v < 0
    ]
    return dict(
        status="REJECT" if reasons else "PASS",
        feasible=not reasons,
        failures=reasons,
        height=height,
        clearance=clear,
        first=first,
        last=last,
        offset_margin=gap,
        span=span,
        nx=nx,
        ny=ny,
        layers=int(layers),
        count=nx * ny * int(layers),
        equivalent_fall=worst,
        work_margin=residual,
        peak_margin=peak,
    )
