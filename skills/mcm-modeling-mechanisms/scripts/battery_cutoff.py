"""Piecewise constant discharge, one RC pair and affine OCV, fixed temperature.

Return the first terminal voltage cutoff or zero charge. No extrapolation
beyond supplied intervals. State of charge is a fraction and time is seconds.
"""
import math
from numbers import Real


def _number(x):
    if isinstance(x, bool) or not isinstance(x, Real) or not math.isfinite(x):
        raise ValueError('Finite real input required')
    return float(x)


def battery_cutoff(durations_s, currents_a, *, initial_soc, capacity_ah, ocv_empty_v,
                   ocv_span_v, r0_ohm, r1_ohm, c1_f, cutoff_v, initial_vp=0.):
    """Use constant coefficients. Check current jumps before evolving each segment."""
    dt = [_number(x) for x in durations_s]
    current = [_number(x) for x in currents_a]
    z, q, a, b, r0, r1, c, cutoff, vp = map(_number, [
        initial_soc, capacity_ah, ocv_empty_v, ocv_span_v, r0_ohm, r1_ohm, c1_f,
        cutoff_v, initial_vp])
    if (not dt or len(dt) != len(current) or min(dt) <= 0 or min(current) < 0
            or not 0 <= z <= 1 or q <= 0 or b < 0 or r0 < 0 or r1 <= 0 or c <= 0):
        raise ValueError('Check aligned durations, nonnegative discharge, SOC and circuit parameters')
    tau = r1*c
    if not 0 < tau < math.inf or not math.isfinite(3600*q):
        raise ValueError('Rescale time or capacity')
    elapsed = 0.
    trace = []

    for index, (duration, amps) in enumerate(zip(dt, current)):
        rate = amps/(3600*q)
        if amps > 0 and (rate == 0 or not math.isfinite(rate)):
            raise ValueError('Rescale discharge rate')
        empty = z / rate if rate else (0. if z == 0 else math.inf)
        horizon = min(empty, duration)

        def state(t):
            soc = 0. if t == empty else z - rate*t
            polar = vp + (amps*r1 - vp) * (-math.expm1(-t/tau))
            voltage = a + b*soc - amps*r0 - polar
            if not all(map(math.isfinite, (voltage, polar, soc))):
                raise ValueError('Nonfinite circuit state')
            return soc, polar, voltage

        # With I >= 0 and affine nondecreasing OCV, the voltage is either
        # decreasing or concave. Its minimum on a segment is at an endpoint.
        start_v = state(0.)[2]
        event = 'empty' if empty <= duration else None
        if z > 0 and start_v <= cutoff:
            horizon, event = 0., 'voltage'
        elif z > 0 and state(horizon)[2] <= cutoff:
            left, right = 0., horizon
            for _ in range(64):
                mid = (left+right)/2
                if state(mid)[2] > cutoff:
                    left = mid
                else:
                    right = mid
            horizon, event = right, 'voltage'
        z, vp, voltage = state(horizon)
        elapsed += horizon
        if not math.isfinite(elapsed):
            raise ValueError('Rescale elapsed time')
        trace.append(dict(segment=index, seconds=horizon, end_s=elapsed,
                          soc=z, vp_v=vp, start_v=start_v, end_v=voltage))
        if event:
            return dict(event=event, time_to_empty_s=elapsed, observed_s=elapsed, trace=trace)
    return dict(event='right_censored', time_to_empty_s=None, observed_s=elapsed, trace=trace)
