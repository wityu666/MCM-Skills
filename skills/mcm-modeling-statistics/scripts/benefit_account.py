"""Conditional programme return with explicit measurement and opportunity cost."""

from numbers import Real, Integral
from math import isfinite, fsum


def benefit_account(offers, baseline, changes, costs, *, unit=1_000_000):
    """Account for one common outcome window and non-overlapping target cohorts.

    Changes are assumed risk *differences per assigned offer*. They may be
    negative. There is no implicit conversion from a response rate or a
    conditional rate among participants. The routine does not estimate effects.
    If costs include shared overhead, allocate each cost once before use.
    """
    try:
        rows = [list(r) for r in (offers, baseline, changes, costs)]
    except TypeError as e:
        raise ValueError("Use one vector for each field") from e
    if not rows[0] or len(set(map(len, rows))) != 1:
        raise ValueError("Enter aligned, nonempty vectors")

    def finite(x):
        return not isinstance(x, bool) and isinstance(x, Real) and isfinite(x)

    if not finite(unit) or unit <= 0:
        raise ValueError("Positive currency unit required")
    if any(isinstance(n, bool) or not isinstance(n, Integral) or not 0 <= n <= 10**15 for n in rows[0]):
        raise ValueError("Use nonnegative integer assigned counts")
    if any(not finite(x) for r in rows[1:] for x in r):
        raise ValueError("All given assumptions and costs must be finite numbers")
    if min(rows[3]) < 0:
        raise ValueError("Use nonnegative costs")
    gross = fsum(rows[3])
    if gross <= 0:
        raise ValueError("Return has no positive monetary denominator")
    gains, risks = [], []
    for n, p, u in zip(*rows[:3]):
        probability = float(p) + float(u)
        if not 0 <= p <= 1 or not 0 <= probability <= 1:
            raise ValueError("Verify both baseline and post-intervention risks")
        gains.append(int(n) * float(u))
        risks.append(probability)
    total = sum(map(int, rows[0]))
    value = fsum(gains)
    rate = value / gross * float(unit)
    if not isfinite(rate):
        raise ValueError("Rescale currency")
    return dict(
        status="CONDITIONAL",
        post=risks,
        increments=gains,
        assigned=total,
        cost=gross,
        difference=value,
        per_assigned=value / total if total else None,
        per_cost_unit=rate,
        unit=float(unit),
        causal_estimate=False,
    )
