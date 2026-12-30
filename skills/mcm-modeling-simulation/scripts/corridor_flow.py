"""Flows in one direction and one lane group, with merge queues and finite storage.

Lengths, speeds and headways share a consistent system (e.g. miles, hours,
seconds per vehicle). Stream density and capacity are mean quantities.
External arrivals are counts per interval, not rates. No safety inference.
"""

from numbers import Real
import numpy as np


def _array(values, dim):
    a = np.asarray(values)
    if a.ndim != dim or not a.size or a.dtype.kind not in "uif" or not np.isfinite(a).all():
        raise ValueError("Pass finite real values in the declared dimensions")
    if not isinstance(values, np.ndarray):
        if any(isinstance(x, (bool, np.bool_)) for x in np.asarray(values, dtype=object).flat):
            raise ValueError("Counts and dimensions must be numeric, not Boolean")
    out = a.astype(float)
    if not np.isfinite(out).all():
        raise ValueError("Rescale before conversion to floating point")
    return out


def _number(x):
    if isinstance(x, bool) or not isinstance(x, Real) or not np.isfinite(x):
        raise ValueError("Expected a finite real number")
    return float(x)


def corridor_flow(
    sections,
    entries,
    step_seconds,
    *,
    share,
    link=1.0,
    headways=(1.8, 1.0),
    pair=None,
    speeds=(60.0, 30.0),
    jam=180.0
):
    """Return the full mass ledger. Include zero-arrival rows until drained.

    One section row is [length, lanes, onward fraction, capacity loss].
    The last row must have zero onward fraction. Between groups call once
    per lane group and conserve all entry demand. Pair is the probability
    of two adjacent equipped vehicles, not a conditional probability.
    """
    d = _array(sections, 2)
    arr = _array(entries, 2)
    if d.shape[1] != 4 or arr.shape[1] != len(d) or np.any(arr < 0):
        raise ValueError("Use one entry column per section and nonnegative counts")
    L, n, b, loss = d.T
    p, r, dt, k = map(_number, [share, link, step_seconds, jam])
    head, coop = _array(headways, 1)
    v, w = _array(speeds, 1)
    f = p * p if pair is None else _number(pair)
    if (
        np.any(L <= 0)
        or np.any(n < 1)
        or np.any(n != np.floor(n))
        or np.any(b < 0)
        or np.any(b > 1)
        or b[-1] != 0
        or np.any(loss < 0)
        or np.any(loss >= 1)
        or min(head, coop, v, w, k, dt) <= 0
        or not 0 <= r <= 1
        or not 0 <= p <= 1
        or not max(0, 2 * p - 1) <= f <= p
    ):
        raise ValueError("Check lanes, direction, pair probabilities, limits and units")
    dt /= 3600.0
    if not dt or dt * max(v, w) > min(L):
        raise ValueError("One step must not carry a wave beyond a section")
    h = head * (1 - r * f) + coop * (r * f)
    if h <= 0 or not np.isfinite(h):
        raise ValueError("Use representable headway units")
    m = len(arr)
    with np.errstate(divide="raise", over="raise", invalid="raise"):
        try:
            cap = 3600 * n * (1 - loss) / h
            storage = L * n * k
            line_limit = n * k * (v / (v + w)) * w
            if (
                not np.isfinite([cap, storage, line_limit]).all()
                or np.any(cap <= 0)
                or np.any(storage <= 0)
                or np.any(line_limit <= 0)
            ):
                raise ValueError("Rescale the physical units")
            resident = np.zeros((m + 1, len(L)))
            queue = np.zeros_like(resident)
            departures = np.zeros_like(arr)
            released = np.zeros_like(arr)
            congested = np.zeros_like(arr, dtype=bool)
            for i, x in enumerate(arr):
                stock = resident[i]
                outside = queue[i] + x
                send = np.minimum(cap, v * stock / L) * dt
                upstream = np.r_[0.0, send[:-1] * b[:-1]]
                supply = np.minimum(cap, w * np.maximum(storage - stock, 0.0) / L) * dt
                request = upstream + outside
                eta = np.divide(supply, request, out=np.ones_like(request), where=request > 0)
                eta = np.minimum(1.0, eta)
                released[i] = outside * eta
                departures[i] = send * np.r_[eta[1:], 1.0]
                queue[i + 1] = outside - released[i]
                resident[i + 1] = stock + request * eta - departures[i]
                congested[i] = (upstream > 0) & (eta < 1 - 1.0e-10) & (supply < cap * dt - 1.0e-10)
            exits = departures * (1 - b)
            entered = arr.sum()
            error = arr.sum(1).cumsum() - exits.sum(1).cumsum() - (resident[1:] + queue[1:]).sum(1)
            tol = 1.0e-9 * max(1.0, entered)
            if (
                np.any(resident < -tol)
                or np.any(resident > storage + tol)
                or np.any(queue < -tol)
                or np.any(abs(error) > tol)
            ):
                raise ArithmeticError("Storage or mass balance failed")
            remaining = np.sum(resident[-1] + queue[-1])
            wait = queue[:-1].sum() * dt
            travel = resident[:-1].sum() * dt
            drained = bool(remaining <= tol)
            free = np.dot(departures.sum(0), L) / v
            delay = (wait + travel - free) * 60 / entered if drained and entered > 0 else None
        except FloatingPointError as e:
            raise ValueError("Rescale the physical units") from e
    return dict(
        status="DRAINED" if drained else "UNFINISHED",
        mean_headway=h,
        capacity=cap,
        fundamental_limit=np.minimum(cap, line_limit),
        remaining=float(remaining),
        departures=departures,
        admissions=released,
        exits=exits,
        resident=resident,
        queues=queue,
        backpressure=congested,
        max_balance_error=float(np.max(abs(error))),
        external_vehicle_hours=float(wait),
        road_vehicle_hours=float(travel),
        average_delay_minutes=None if delay is None else float(delay),
    )
