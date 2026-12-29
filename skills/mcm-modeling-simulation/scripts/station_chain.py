"""A steady-state comparator for a nonblocking series of M/M/c stations."""

from math import fsum, isfinite
from numbers import Integral, Real


def _rate(v):
    if isinstance(v, bool) or not isinstance(v, Real) or not isfinite(v):
        raise ValueError("Use finite rates in the same units")
    return float(v)


def station_chain(arrival, servers, service, *, pooled=None):
    """Mean sojourn through all stages, one visit per stage.

    Each stage has its own per-server rate. An unpooled stage uses independent
    random equal splitting into single queues, never shortest-line routing.
    There is no finite buffer, routing feedback, rejection, or abandonment.
    """
    rate = _rate(arrival)
    try:
        counts, mu = list(servers), list(map(_rate, service))
        flags = [True] * len(counts) if pooled is None else list(pooled)
    except TypeError as e:
        raise ValueError("Enter one count, service rate and pooling flag per stage") from e
    if not counts or len(mu) != len(counts) or len(flags) != len(counts):
        raise ValueError("Use equal nonempty dimensions")
    if rate < 0 or min(mu) <= 0 or not all(type(f) is bool for f in flags):
        raise ValueError("Check arrival, service rates and pooling flags")
    if any(isinstance(c, bool) or not isinstance(c, Integral) or c < 1 for c in counts):
        raise ValueError("Each stage must have a positive integer capacity")
    caps = [_rate(int(c) * v) for c, v in zip(counts, mu)]
    rho = [_rate(rate / c) for c in caps]
    if max(rho) >= 1:
        return dict(
            status="UNSTABLE",
            utilization=rho,
            capacity=min(caps),
            wait_probability=None,
            wait=None,
            sojourn=None,
            total=None,
        )
    probability, wait, time = [], [], []
    for c, v, pool, u, cap in zip(counts, mu, flags, rho, caps):
        if pool:
            # Erlang B recursion avoids evaluating factorials and large powers.
            offered = rate / v
            b = 1.0
            for i in range(1, int(c) + 1):
                b = (offered * b) / (i + offered * b)
            prob = b / (1 - u + u * b)
            delay = prob / (cap - rate)
        else:
            prob = u
            delay = u * int(c) / (cap - rate)
        probability.append(prob)
        wait.append(_rate(delay))
        time.append(_rate(delay + 1 / v))
    return dict(
        status="STABLE",
        utilization=rho,
        capacity=min(caps),
        wait_probability=probability,
        wait=wait,
        sojourn=time,
        total=_rate(fsum(time)),
    )
