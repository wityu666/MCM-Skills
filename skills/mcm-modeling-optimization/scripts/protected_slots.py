"""Finite equal-cost allocation robust to the disappearance of any one group."""

from collections import defaultdict
from math import fsum, isfinite
from numbers import Integral, Real


def protected_slots(values, groups, count, *, available=None):
    """Maximize total benefit minus the largest group benefit exactly.

    Select exactly count interchangeable fixed-price units. Benefits are
    additive finite nonnegative *inputs*. The function neither identifies
    treatment effects nor handles bundles with minimum commitments. Repeated
    slots with one group and descending marginal gains may represent one
    recipient. Ties within each recipient require earlier slots first.
    """
    try:
        value, group = list(values), list(groups)
        use = list(available) if available is not None else [True] * len(value)
    except TypeError as e:
        raise ValueError("Enter vectors of marginal benefits and group IDs") from e
    if not value or len(value) != len(group) or len(use) != len(value):
        raise ValueError("All vectors must have the same nonzero length")
    if any(isinstance(x, bool) or not isinstance(x, Real) or not isfinite(x) or x < 0 for x in value):
        raise ValueError("Use finite nonnegative marginal benefits")
    if any(isinstance(k, bool) or not isinstance(k, Integral) or not 1 <= k <= 10**15 for k in group):
        raise ValueError("Use positive integer group IDs")
    if (
        isinstance(count, bool)
        or not isinstance(count, Integral)
        or not 0 <= count <= sum(v is True for v in use)
        or any(type(v) is not bool for v in use)
    ):
        raise ValueError("Check the boolean eligibility flags and number of available units")
    value = list(map(float, value))
    n = int(count)
    group = list(map(int, group))
    ranked = sorted((i for i, ok in enumerate(use) if ok), key=lambda i: (-value[i], i))
    if not isfinite(sum(value)):
        raise ValueError("Use smaller units for benefits")
    # A group is optimally filled in descending benefit order, conditional
    # on its count. Thresholds only have to be tried at its prefix sums.
    prefix, loads = {}, defaultdict(float)
    for i in ranked:
        loads[group[i]] += value[i]
        prefix[i] = loads[group[i]]
    caps = sorted({0.0, *prefix.values()})
    best = None
    for cap in caps:
        eligible = [i for i in ranked if prefix[i] <= cap][:n]
        if len(eligible) != n:
            continue
        contributions = defaultdict(list)
        for i in eligible:
            contributions[group[i]].append(value[i])
        totals = {g: fsum(w) for g, w in contributions.items()}
        worst = max(totals.values(), default=0.0)
        gross = fsum(totals.values())
        safe = fsum(sorted(totals.values())[:-1])
        if best is None or (safe, gross) > best[0]:
            best = (
                (safe, gross),
                dict(
                    selected=eligible,
                    nominal=gross,
                    protected=safe,
                    worst_loss=worst,
                    exposed_groups=sorted(g for g, t in totals.items() if t == worst),
                    threshold=cap,
                    breakpoints=len(caps),
                ),
            )
    return best[1]
