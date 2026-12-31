"""Bounded variable projection for a = offset, b = amplitude and one shape k.

Fit y = a + b f(x, k) on the ORIGINAL response scale with diagonal
observation scales. Search all sampled shape basins, solve the conditional
two-variable box exactly, and audit numerical identifiability separately.
A level set of the weighted sum of squares is a sensitivity set, not
automatically a confidence region, a posterior, or a prediction interval.
"""

from numbers import Integral, Real

import numpy as np


def _vector(v, name, allow_empty=False):
    a = np.asarray(v)
    if (
        a.ndim != 1
        or not allow_empty
        and not len(a)
        or a.dtype.kind not in "iuf"
        or not np.isfinite(a).all()
        or (not isinstance(v, np.ndarray) and any(isinstance(t, (bool, np.bool_)) for t in v))
    ):
        raise ValueError(f"{name} must be a finite real vector")
    return a.astype(float)


def _bounds(x, name):
    a = _vector(x, name)
    if len(a) != 2 or not a[0] <= a[1]:
        raise ValueError(f"{name} must be an ordered pair")
    return a


def _curve(x, k, law):
    if law == "power":
        if np.any(x <= 0):
            raise ValueError("Power inputs must be strictly positive")
        return x**k
    if law in ("rise", "decay"):
        if np.any(x < 0):
            raise ValueError("Exponential inputs must be nonnegative")
        return -np.expm1(-x * k) if law == "rise" else np.exp(-x * k)
    if law == "gaussian":
        return np.exp(-0.5 * (x / k) ** 2)
    if law == "sine":
        return np.sin(k * x)
    raise ValueError("Choose power, rise, decay, gaussian or sine")


def _derivative(x, k, law, phi):
    if law == "power":
        return phi * np.log(x)
    if law == "rise":
        return x * np.exp(-x * k)
    if law == "decay":
        return -x * phi
    if law == "gaussian":
        return (x / k) ** 2 * phi / k
    return x * np.cos(x * k)


def _clip(x, bounds):
    return max(bounds[0], min(bounds[1], x))


def _box(phi, y, sigma, al, bl):
    """Condition on k. Check interior, both edges per free coordinate and all corners."""
    w = 1 / sigma**2
    w0 = w.sum()
    u = (w @ phi) / w0
    v = (w @ y) / w0
    centered = phi - u
    den = w @ (centered * centered)
    ss = w @ (phi * phi)
    candidates = []
    if den > 0:
        b = (w @ (centered * (y - v))) / den
        a = v - u * b
        if bl[0] <= b <= bl[1] and al[0] <= a <= al[1]:
            candidates.append((a, b))
    for a in sorted(set(al)):
        b = _clip((w @ (phi * (y - a))) / ss, bl) if ss > 0 else bl[0]
        candidates.append((a, b))
    for b in sorted(set(bl)):
        candidates.append((_clip(v - u * b, al), b))
    options = []
    for a, b in candidates:
        z = (a + b * phi - y) / sigma
        options.append((z @ z, a, b))
    return min(options)


def _golden(evaluate, lo, hi):
    ratio = (np.sqrt(5.0) - 1.0) / 2.0
    p, q = hi - ratio * (hi - lo), lo + ratio * (hi - lo)
    for _ in range(76):
        if evaluate(p)[0] <= evaluate(q)[0]:
            hi, q = q, p
            p = hi - ratio * (hi - lo)
        else:
            lo, p = p, q
            q = lo + ratio * (hi - lo)
        if hi - lo <= 8 * np.finfo(float).eps * max(abs(hi), abs(lo), np.finfo(float).tiny):
            break
    return min((evaluate(t)[0], t) for t in (lo, p, q, hi))[1]


def _profile_level(grid, evaluate, limit):
    """Bracket each sampled entry and exit. Return the endpoint INSIDE the set."""
    mask = np.asarray([evaluate(t)[0] <= limit for t in grid])
    left = np.flatnonzero(mask & ~np.r_[False, mask[:-1]])
    right = np.flatnonzero(mask & ~np.r_[mask[1:], False])

    def inside(i, j):
        low, high = grid[i], grid[j]
        for _ in range(55):
            mid = low + 0.5 * (high - low)
            if evaluate(mid)[0] <= limit:
                low = mid
            else:
                high = mid
        return low

    parts = [
        [inside(i, i - 1) if i else grid[i], inside(j, j + 1) if j + 1 < len(grid) else grid[j]]
        for i, j in zip(left, right)
    ]
    return np.asarray(parts), grid[mask]


def _prediction_bounds(phi, query, y, sigma, al, bl, level, best):
    """Extremize each linear query over a 2-D ellipse intersected with a box."""
    loss, a, b = best
    lower = a + b * query
    upper = lower.copy()
    w = 1 / sigma**2
    s = w.sum()
    ss = w @ (phi * phi)
    u = (w @ phi) / s
    v = (w @ y) / s
    den = w @ ((phi - u) ** 2)

    def include(a1, b1):
        nonlocal lower, upper
        yes = (al[0] <= a1) & (a1 <= al[1]) & (bl[0] <= b1) & (b1 <= bl[1])
        response = a1 + b1 * query
        lower = np.where(yes, np.minimum(lower, response), lower)
        upper = np.where(yes, np.maximum(upper, response), upper)

    for a0 in sorted(set(al)):
        b0 = (w @ (phi * (y - a0))) / ss if ss > 0 else bl[0]
        room = level - w @ ((a0 + b0 * phi - y) ** 2)
        if room >= 0:
            d = np.sqrt(room / ss) if ss > 0 else bl[1] - bl[0]
            lower_b, upper_b = max(bl[0], b0 - d), min(bl[1], b0 + d)
            if lower_b <= upper_b:
                include(a0, lower_b)
                include(a0, upper_b)
    for b0 in sorted(set(bl)):
        a0 = v - u * b0
        room = level - w @ ((a0 + b0 * phi - y) ** 2)
        if room >= 0:
            d = np.sqrt(room / s)
            lower_a, upper_a = max(al[0], a0 - d), min(al[1], a0 + d)
            if lower_a <= upper_a:
                include(lower_a, b0)
                include(upper_a, b0)
    if den > 0 and al[0] < al[1] and bl[0] < bl[1]:
        b0 = w @ ((phi - u) * (y - v)) / den
        a0 = v - u * b0
        room = level - w @ ((a0 + b0 * phi - y) ** 2)
        if room >= 0:
            # The two orthogonal axes are the mean response and b.
            r = query - u
            factor = np.sqrt(room / (1 / s + r * r / den))
            for side in (-1, 1):
                b1 = b0 + side * factor * r / den
                a1 = v + side * factor / s - u * b1
                include(a1, b1)
    return lower, upper


def profile_calibration(
    x,
    y,
    law,
    shape_bounds,
    offset_bounds,
    amplitude_bounds,
    *,
    sigma,
    budget,
    x_new=(),
    grid_points=161,
):
    """Return a diagnostic fit for a specified one-shape family.

    Shapes k in power x**k, rise 1-exp(-kx), decay exp(-kx), gaussian
    exp(-(x/k)**2/2) and sine sin(kx) are positive. For the Gaussian give
    x relative to a KNOWN center. Specify support bounds in the original
    units; a fixed offset or amplitude uses equal bounds. sigma contains
    one positive scale per training row. budget is the allowed increase
    in sum((prediction-observation)**2/sigma**2) above the best fit.
    x_new never participates in fitting or model selection.

    Returned support is numerical. Inspect disjoint components and rerun
    on a finer shape grid. No guarantee against unresolved minima; avoid
    a unique-value claim at rank loss or when the budget touches a boundary.
    """
    x = _vector(x, "x")
    y = _vector(y, "y")
    s = _vector(sigma, "sigma")
    z = _vector(x_new, "x_new", allow_empty=True)
    kl, al, bl = (
        _bounds(a, n)
        for a, n in [
            (shape_bounds, "shape"),
            (offset_bounds, "offset"),
            (amplitude_bounds, "amplitude"),
        ]
    )
    if len(y) != len(x) or len(s) != len(x) or np.any(s <= 0):
        raise ValueError("x, y and positive scales must be aligned")
    if not isinstance(law, str) or not 0 < kl[0] < kl[1]:
        raise ValueError("Require a named law and two positive, distinct shape limits")
    if (
        isinstance(budget, (bool, np.bool_))
        or not isinstance(budget, Real)
        or not np.isfinite(budget)
        or budget < 0
    ):
        raise ValueError("Supply a finite nonnegative level budget")
    if (
        isinstance(grid_points, (bool, np.bool_))
        or not isinstance(grid_points, Integral)
        or not 17 <= grid_points <= 10001
    ):
        raise ValueError("Use 17 to 10001 shape grid points")
    free = np.array([al[0] < al[1], bl[0] < bl[1], True])
    if len(x) < sum(free):
        raise ValueError("Need at least as many observations as free parameters")
    with np.errstate(invalid="raise", divide="raise", over="raise", under="ignore"):
        try:
            grid = np.linspace(kl[0], kl[1], grid_points)
            if (
                np.any(np.diff(grid) <= 0)
                or not np.all(np.isfinite(1 / s**2))
                or np.any(1 / s**2 == 0)
            ):
                raise ValueError("Rescale units or narrow the grid")
            _curve(z, kl[0], law)
            cache = {}

            def evaluate(k):
                if k not in cache:
                    cache[k] = _box(_curve(x, k, law), y, s, al, bl)
                return cache[k]

            L = np.array([evaluate(t)[0] for t in grid])
            mids = (
                np.flatnonzero(
                    (L[1:-1] <= L[:-2])
                    & (L[1:-1] <= L[2:])
                    & ((L[1:-1] < L[:-2]) | (L[1:-1] < L[2:]))
                )
                + 1
            )
            span = max(float(np.max(L)), float(np.sum((y / s) ** 2)), np.finfo(float).tiny)
            flat = bool(np.ptp(L) <= 128 * np.finfo(float).eps * span)
            if flat:
                mids = []
            if len(mids) > 256:
                raise ValueError(
                    "Too many local minima. Tighten the shape interval or revise the law."
                )
            minima = [_golden(evaluate, grid[j - 1], grid[j + 1]) for j in mids]
            nodes = np.unique(np.r_[grid, minima])
            k = min(nodes, key=lambda h: (evaluate(h)[0], h))
            loss, a, b = evaluate(k)
            if not np.isfinite([loss, a, b, k]).all():
                raise ValueError("Nonfinite solution. Rescale inputs.")
            params = np.array([a, b, k])
            phi = _curve(x, k, law)
            jac = (
                np.column_stack((np.ones(len(x)), phi, b * _derivative(x, k, law, phi)))[:, free]
                / s[:, None]
            )
            norm = np.linalg.norm(jac, axis=0)
            J = jac / np.where(norm > 0, norm, 1.0)
            singular = np.linalg.svd(J, compute_uv=False)
            rank = int(np.sum(singular > max(J.shape) * np.finfo(float).eps * singular[0]))
            full = rank == len(singular)
            cond = float(singular[0] / singular[-1]) if full else None
            boundary = []
            for value, limits, label, active in zip(
                params, [al, bl, kl], ["offset", "amplitude", "shape"], free
            ):
                if active and np.min(np.abs(limits - value)) <= 1.0e-7 * (limits[1] - limits[0]):
                    boundary.append(label)
            level = loss + float(budget)
            if not np.isfinite(level):
                raise ValueError("Nonfinite budget. Rescale inputs.")
            components, inside = _profile_level(nodes, evaluate, level)
            support = np.unique(np.r_[inside, components.ravel()])
            touch = bool(components[0, 0] <= kl[0] or components[-1, 1] >= kl[1])
            best_pred = a + b * _curve(z, k, law)
            lows, highs = best_pred.copy(), best_pred.copy()
            if len(z):
                for h in support:
                    lo, hi = _prediction_bounds(
                        _curve(x, h, law), _curve(z, h, law), y, s, al, bl, level, evaluate(h)
                    )
                    lows, highs = np.minimum(lows, lo), np.maximum(highs, hi)
            fit = a + b * phi
            relative = (fit - y) / s
            if not all(
                np.isfinite(v).all()
                for v in (L, components, fit, relative, best_pred, lows, highs, singular)
            ):
                raise ValueError("Nonfinite fit. Rescale inputs.")
        except (FloatingPointError, OverflowError, np.linalg.LinAlgError) as exc:
            raise ValueError(
                "Numerically unsafe scale. Change units or admissible bounds."
            ) from exc
    flags = []
    if flat:
        flags.append("FLAT")
    if not full:
        flags.append("RANK_DEFICIENT")
    if full and cond >= 1e6:
        flags.append("ILL_CONDITIONED")
    if boundary:
        flags.append("ACTIVE_BOUND")
    if touch:
        flags.append("PROFILE_TOUCHES_BOUND")
    if len(components) > 1:
        flags.append("MULTIPLE_COMPONENTS")
    if law == "sine" and max(abs(x)) * np.max(np.diff(grid)) > np.pi / 6:
        flags.append("COARSE_OSCILLATIONS")
    return dict(
        parameters=params,
        rss=float(loss),
        fitted=fit,
        residuals=relative,
        dof=int(len(y) - sum(free)),
        rank=rank,
        scaled_singular=singular,
        scaled_condition=cond,
        active=boundary,
        flags=flags,
        status="LIMITED" if flags else "INTERIOR",
        grid=grid,
        profile=L,
        shape_components=components,
        support_grid=support,
        level=float(level),
        predictions=best_pred,
        lower=lows,
        upper=highs,
        outside=(z < min(x)) | (z > max(x)),
        profile_minima=len(minima),
    )
