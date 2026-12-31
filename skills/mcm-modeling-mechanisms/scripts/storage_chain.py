"""Serial storage routing with one optional delayed side store per reach.

An illustrative implicit finite-volume calculation on user-supplied, monotone
rating tables. This is not a momentum solver. No operation infers a real
hydrograph, channel geometry, propagation speed or inundation boundary.
"""

import numpy as np


def _values(x, shape=None, *, nonnegative=True):
    a = np.asarray(x)
    if (shape is not None and a.shape != shape) or not a.size or a.dtype.kind not in "iuf":
        raise ValueError("Require aligned, nonempty numeric input")
    if not isinstance(x, np.ndarray) and any(
        isinstance(t, (bool, np.bool_)) for t in np.asarray(x, dtype=object).flat
    ):
        raise ValueError("Use physical values, not logical flags")
    a = a.astype(float)
    if not np.isfinite(a).all() or (nonnegative and np.any(a < 0)):
        raise ValueError("Invalid sign or nonfinite rating")
    return a


def storage_chain(
    discharge, storage, stage, inputs, duration, *, side=None, lag=None, initial=None, side_initial=None
):
    """Route one column per reach, one row per interval of local inputs.

    discharge is a common rate grid, beginning at zero. storage, stage and
    side are reaches x grid points. The first two tables are strictly
    increasing. The optional side equilibrium is nondecreasing. Storage is
    measured above a reference state. A side store relaxes over lag time.
    initial is one rate per reach, side_initial is one side volume per reach.
    Without side_initial an existing side store starts in local equilibrium.
    duration is a vector of interval lengths. Time units must match discharge.
    Return boundary states, rates at right endpoints, and signed volume gaps.
    """
    grid = _values(discharge)
    src = _values(inputs)
    if grid.ndim != 1 or len(grid) < 2 or src.ndim != 2:
        raise ValueError("Use one rate grid and an interval by reach matrix")
    count, n = src.shape
    shape = (n, len(grid))
    volume = _values(storage, shape)
    height = _values(stage, shape, nonnegative=False)
    dt = _values(duration, (count,))
    if grid[0] != 0 or np.any(grid[1:] <= grid[:-1]) or np.any(dt <= 0):
        raise ValueError("Start the increasing rate grid at zero and use positive time steps")
    if (volume[:, 0] != 0).any() or (volume[:, 1:] <= volume[:, :-1]).any():
        raise ValueError("Require strictly increasing storage above a zero origin")
    if (height[:, 1:] <= height[:, :-1]).any():
        raise ValueError("Require strictly increasing stage")
    if (side is None) != (lag is None) or side is None and side_initial is not None:
        raise ValueError("Supply both side and lag, or neither")
    branch = np.zeros(shape) if side is None else _values(side, shape)
    tau = np.zeros(n) if lag is None else _values(lag, (n,))
    if (branch[:, 0] != 0).any() or (branch[:, 1:] < branch[:, :-1]).any():
        raise ValueError("Use nondecreasing side storage with a zero origin")
    start = np.zeros(n) if initial is None else _values(initial, (n,))
    if (start > grid[-1]).any():
        raise ValueError("Initial rate exceeds the supplied table")
    q, s, z, r = (np.zeros((count + 1, n)) for _ in range(4))
    q[0] = start
    if side_initial is not None:
        r[0] = _values(side_initial, (n,))
        if (r[0] > branch[:, -1]).any():
            raise ValueError("Initial side storage exceeds the supplied table")
    local = np.zeros((count, n))
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        try:
            if not np.isfinite(np.diff(height, axis=1)).all():
                raise ValueError("Change the vertical datum")
            for i in range(n):
                s[0, i] = np.interp(start[i], grid, volume[i])
                z[0, i] = np.interp(start[i], grid, height[i])
                if side_initial is None:
                    r[0, i] = np.interp(start[i], grid, branch[i])
            for j, step in enumerate(dt, 1):
                carry = 0.0
                beta = step / (step + tau)
                for i in range(n):
                    feed = carry + src[j - 1, i]
                    rhs = s[j - 1, i] + step * feed + beta[i] * r[j - 1, i]
                    knots = volume[i] + step * grid + beta[i] * branch[i]
                    if rhs > knots[-1]:
                        raise ValueError(f"Rating table exhausted at step {j}, reach {i}")
                    if not np.all(knots[1:] > knots[:-1]):
                        raise ValueError("Unresolved rating increments. Rescale data")
                    k = max(0, int(np.searchsorted(knots, rhs)) - 1)
                    w = (rhs - knots[k]) / (knots[k + 1] - knots[k])

                    def blend(v):
                        return (1 - w) * v[k] + w * v[k + 1]

                    carry = q[j, i] = blend(grid)
                    s[j, i] = blend(volume[i])
                    z[j, i] = blend(height[i])
                    r[j, i] = (1 - beta[i]) * r[j - 1, i] + beta[i] * blend(branch[i])
                    local[j - 1, i] = (
                        (s[j, i] - s[j - 1, i]) + (r[j, i] - r[j - 1, i]) - step * (feed - carry)
                    )
            total = (s + r).sum(axis=1)
            incoming = np.cumsum(dt * src.sum(axis=1))
            outgoing = np.cumsum(dt * q[1:, -1])
            gap = total[1:] - total[0] - incoming + outgoing
            time = np.r_[0.0, np.cumsum(dt)]
            if not np.all(time[1:] > time[:-1]) or not all(
                np.isfinite(a).all() for a in (time, q, s, z, r, total, local, incoming, outgoing, gap)
            ):
                raise ValueError("Nonfinite or unresolved step. Rescale inputs")
        except (FloatingPointError, OverflowError) as exc:
            raise ValueError("Rescale times, storage or discharge") from exc
    return dict(
        status="CONDITIONAL",
        time=time,
        outflow=q,
        stage=z,
        storage=s,
        side_storage=r,
        local_residual=local,
        total=total,
        residual=gap,
        cumulative_input=incoming,
        cumulative_output=outgoing,
    )
