"""Paired multiclass scores for whole held units and multiple forecast dates.

Each input row is one unit at one issue. Keep a low-support future outcome
as an explicit class when it is part of the target. A missing label is never
silently converted to that class. Crediting an increment requires compatible
denominators. This audit alone cannot establish independent sampling.
"""

import numpy as np


def _table(v, ints=False):
    z = np.asarray(v)
    if z.dtype.kind not in ("iu" if ints else "iuf") or not np.isfinite(z).all():
        raise ValueError("Supply numeric arrays without gaps and exact integer keys")
    if not isinstance(v, np.ndarray) and any(
        isinstance(a, (bool, np.bool_)) for a in np.asarray(v, dtype=object).flat
    ):
        raise ValueError("Logical values are not numeric labels or forecasts")
    if ints and (np.any(z >= 2**50) or np.any(z <= -(2**50))):
        raise ValueError("Use small exact integer group IDs and times")
    return z.astype(np.int64 if ints else float)


def _average(y, groups):
    _, label = np.unique(groups, return_inverse=True)
    return np.bincount(label, weights=y) / np.bincount(label)


def _delete(units, origins, delta):
    # Require every issue to retain support. Do not average a different
    # mix of issue dates after deleting a whole unit or category.
    levels, g = np.unique(units, return_inverse=True)
    times, t = np.unique(origins, return_inverse=True)
    if len(levels) < 2:
        return None
    # Use only observed cells. Keep memory linear on sparse panels.
    estimates = np.zeros(len(levels))
    total = 0.0
    for i in range(len(times)):
        ix = t == i
        local = delta[ix]
        keys = g[ix]
        cells, k = np.unique(keys, return_inverse=True)
        if len(cells) < 2:
            return None
        all_sum = float(local.sum())
        all_mean = all_sum / len(local)
        total += all_mean
        sums = np.bincount(k, weights=local)
        left = len(local) - np.bincount(k)
        remain = all_sum - sums
        dominant = np.argmax(np.abs(sums))
        remain[dominant] = local[k != dominant].sum()
        estimates[cells] += remain / left - all_mean
    return float((total + estimates.min()) / len(times))


def cohort_scores(
    clock, outcomes, baseline, candidate, *, roster, development, scored_at, minimum=3, tolerance=0.0
):
    """Check clock [unit, category, origin, latest feature/fit, target end, label release].

    Use integer IDs, one-based class labels, equal-origin weighting and
    non-overlapping intervals (origin,end] of the same duration. Any declared
    inclusive/exclusive conversion belongs upstream. roster is a frozen n x 2
    array of [unit,origin]. development is an explicit vector of IDs seen in
    training, calibration or tuning. Supply complete path-end labels only.
    """
    c = _table(clock, True)
    p = _table(baseline)
    q = _table(candidate)
    y = _table(outcomes, True)
    r = _table(roster, True)
    d = _table(development, True)
    n = len(y) if y.ndim == 1 else 0
    if (
        not n
        or c.shape != (n, 6)
        or r.shape != (n, 2)
        or d.ndim != 1
        or not len(d)
        or p.ndim != 2
        or p.shape != q.shape
        or p.shape[0] != n
        or p.shape[1] < 2
    ):
        raise ValueError("Check row counts, keys, held split and probability dimensions")
    limits = _table([scored_at, minimum], True)
    if limits.shape != (2,) or minimum < 3:
        raise ValueError("Supply a scoring date and at least three issue dates")
    tol = _table([tolerance])
    if tol.shape != (1,) or tolerance < 0:
        raise ValueError("Use a nonnegative score tolerance")
    if np.any(y < 1) or np.any(y > p.shape[1]):
        raise ValueError("Use one-based response classes in the specified order")
    for z in (p, q):
        if (z < 0).any() or (z > 1).any() or (abs(z.sum(1) - 1) > 1.0e-10).any():
            raise ValueError("Each probability row must be in the simplex")
    unit, group, t, latest, end, released = c.T
    if (
        np.any(latest > t)
        or np.any(t >= end)
        or np.any(end > released)
        or np.any(released > scored_at)
        or len(np.unique(end - t)) != 1
    ):
        raise ValueError("Late inputs, immature labels or mixed horizons")
    if len(set(unit) & set(d)) or len(set(d)) != len(d):
        raise ValueError("Development IDs must be distinct and absent from evaluation")
    pairs = set(zip(unit, t))
    if len(pairs) != n or pairs != set(map(tuple, r)) or len(set(zip(unit, group))) != len(set(unit)):
        raise ValueError("Missing/duplicate unit and issue, or a changed category")
    dates = np.unique(t)
    if np.any(np.diff(dates) < end[0] - t[0]):
        raise ValueError("Do not count overlapping follow-up windows as separate dates")
    a = p.copy()
    b = q.copy()
    a[np.arange(n), y - 1] -= 1.0
    b[np.arange(n), y - 1] -= 1.0
    ref, cost = (z**2 for z in (a, b))
    ref = ref.sum(1)
    cost = cost.sum(1)
    delta = ref - cost
    per = _average(delta, t)
    by_date = float(per.mean())
    by_unit = float(_average(delta, unit).mean())
    by_row = float(delta.mean())
    drop_date = None if len(dates) < 2 else float(np.delete(per, np.argmax(per)).mean())
    drop_unit = _delete(unit, t, delta)
    drop_group = _delete(group, t, delta)
    checks = dict(
        date=by_date,
        row=by_row,
        unit=by_unit,
        without_date=drop_date,
        without_unit=drop_unit,
        without_group=drop_group,
    )
    failures = [k for k, v in checks.items() if v is None or v <= tolerance]
    if len(dates) < minimum:
        failures.append("few_dates")
    target = np.bincount(y - 1, minlength=p.shape[1])
    return dict(
        n=n,
        units=len(set(unit)),
        origins=dates,
        horizon=int(end[0] - t[0]),
        classes=target,
        baseline_loss=float(_average(ref, t).mean()),
        candidate_loss=float(_average(cost, t).mean()),
        baseline_by_row=ref,
        candidate_by_row=cost,
        gains=checks,
        gain_by_date=per,
        wins=int(np.sum(per > tolerance)),
        failures=failures,
        observed_share=target / n,
        forecast_share=q.mean(axis=0),
        status="RETAIN" if failures else "CONSISTENT_GAIN",
    )
