"""Separate coincidence, a non-source positive and a positive's origin."""

from math import expm1, isfinite, log1p
from numbers import Integral, Real


def report_odds(
    coincidence, on_agreement, on_difference, sensitivity, prior, *, comparisons=1, independent=False
):
    """Use the same reporting threshold and denominator for every argument.

    prior is the chance that a *single* prespecified comparison is a true
    source. The search event is an additional non-source family calculation.
    Its bounds are never substituted into the single-comparison posterior.
    """
    values = (coincidence, on_agreement, on_difference, sensitivity, prior)
    if any(
        isinstance(x, bool) or not isinstance(x, Real) or not isfinite(x) or not 0 <= x <= 1
        for x in values
    ):
        raise ValueError("Use finite probabilities between zero and one")
    if (
        isinstance(comparisons, bool)
        or not isinstance(comparisons, Integral)
        or not 1 <= comparisons <= 10**15
        or type(independent) is not bool
    ):
        raise ValueError("Check comparison count and independence flag")
    q, a, b, s, p = map(float, values)
    k = int(comparisons)
    false = min(1.0, q * a + (1 - q) * b)
    wrong, right = (1 - p) * false, p * s
    total = wrong + right
    search = None
    if independent or k == 1:
        search = 1.0 if false == 1 else -expm1(k * log1p(-false))

    def odds(num, den):
        if den == 0:
            return {"value": None, "state": "INFINITE" if num else "UNDEFINED"}
        ratio = num / den
        if not isfinite(ratio):
            raise ValueError("Use log-odds for this extreme scale")
        return {"value": ratio, "state": "FINITE"}

    return dict(
        false_positive=false,
        non_source_odds=odds(false, 1 - false),
        positive_mass=total,
        wrong_given_positive=wrong / total if total else None,
        posterior_wrong_odds=odds(wrong, right),
        comparisons=k,
        any_non_source=[false, min(1.0, k * false)],
        independent_any=search,
    )
