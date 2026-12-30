"""Verify an integer weighted upper bound for a two-size packing in 3D.

Lengths, box endpoints and checking sites are integers in one common unit.
The center boxes may overlap. Their union MUST include all possible centers
of the corresponding radius. A feasible-center *sample* is not an outer cover.
This checker only verifies the price argument given that premise.
"""

from numbers import Integral
import numpy as np


def _integer(n, low, high):
    if isinstance(n, bool) or not isinstance(n, Integral) or not low <= n <= high:
        raise ValueError("Expected a bounded integer in the common coordinate unit")
    return int(n)


def _matrix(table, n):
    data = np.asarray(table, dtype=object)
    if data.shape == (0,):
        return np.empty((0, n), dtype=np.int64)
    if data.ndim != 2 or data.shape[1] != n:
        raise ValueError("Malformed list of boxes or prices")
    for i, v in enumerate(data.flat):
        if n == 4 and i % 4 == 3:
            _integer(v, 1, 2**52)
        else:
            _integer(v, -10000, 10000)
    return data.astype(np.int64)


def _floor_price(ds, r, big):
    full = 2 * r * r
    if not big:
        return np.maximum(full - ds, 0)
    # Only points strictly inside a large ball can have a nonzero
    # contribution. For each radius bind cases 0, 1, and >=2 active smalls.
    out = np.zeros(ds.shape, dtype=np.int64)
    near = ds < 4 * r * r
    d = ds[near]
    if not len(d):
        return out
    u = np.ceil(np.sqrt(10000 * d)).astype(np.int64)
    # Check the integer upper square root independently of platform sqrt.
    if np.any(u * u < 10000 * d):
        raise ArithmeticError("Failed upper-root check")
    one = (300 * r - u) ** 2 // 10000
    many = (7 * r * r - d) ** 2 // (2 * np.maximum(1, d))
    many[d == 0] = full
    out[near] = np.minimum(full, np.minimum(one, many))
    return out


def sphere_cover_bound(radius, small_boxes, large_boxes, prices):
    """Return the maximum permitted n_small + 8*n_large by this certificate.

    Each closed box is [x0,y0,z0,x1,y1,z1]. Each checking point is
    [x,y,z,positive_integer_weight]. The only ball radii are r and 2r.
    Cap is conditional on complete outer covers and disjoint interiors.
    A zero minimum price returns NO_BOUND, never an impossibility claim.
    """
    r = _integer(radius, 1, 2048)
    sites = _matrix(prices, 4)
    if not len(sites):
        raise ValueError("At least one checking site is required")
    total = sum(int(x) for x in sites[:, 3])
    factor = 2 * r * r
    if total * factor * 8 >= 2**53:
        raise ValueError("Rescale weights for an exact cross-language integer check")
    minima = []
    for big, boxes in enumerate((small_boxes, large_boxes)):
        b = _matrix(boxes, 6)
        if np.any(b[:, :3] > b[:, 3:]):
            raise ValueError("Reversed center box")
        price = None
        chunk = max(1, 400000 // len(sites))
        for start in range(0, len(b), chunk):
            q = b[start : start + chunk]
            ds = sum(
                np.maximum(abs(q[:, i, None] - sites[:, i]), abs(q[:, i + 3, None] - sites[:, i])) ** 2
                for i in range(3)
            )
            v = _floor_price(ds, r, big) @ sites[:, 3]
            price = min(int(v.min()), price) if price is not None else int(v.min())
        minima.append(price)
    numerator = total * factor * 8
    lower = [v * (1 if big else 8) for big, v in enumerate(minima) if v is not None]
    denom = min(lower, default=numerator)
    cap = (numerator // denom if denom else None) if lower else 0
    # Absence of both covers is conditional on neither radius fitting.
    if not lower:
        numerator = 0
    return dict(
        status="NO_BOUND" if cap is None else "CONDITIONAL_BOUND",
        cap=cap,
        numerator=numerator,
        denominator=denom,
        min_prices=minima,
        weight_sum=total,
        price_scale=factor,
        check_sites=len(sites),
        outer_coverage_verified=False,
    )
