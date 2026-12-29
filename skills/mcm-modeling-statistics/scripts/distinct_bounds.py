"""Population-wide distinctness under independent categorical sampling.

All probabilities concern the specified representation. Frequencies cannot
be inferred from a single match, nor from marginal component frequencies.
"""

from math import comb, fsum, isfinite
from numbers import Integral, Real


def distinct_bounds(size, masses, *, exact=False):
    """Bound P(no coincident pair), optionally compute it by a finite recursion.

    Counts up to 10^15 fit within exact unit steps in binary64. For very
    small collisions read the collision fields directly, not 1 - distinct.
    Return both probabilities separately, without interpreting rounding to
    1 as certainty. Floating-point endpoints are not interval certificates.
    """
    if (
        isinstance(size, bool)
        or not isinstance(size, Integral)
        or not 0 <= size <= 10**15
        or type(exact) is not bool
    ):
        raise ValueError("Use a nonnegative integer cohort and a boolean exact flag")
    try:
        values = list(masses)
    except TypeError as e:
        raise ValueError("Provide probability masses") from e
    if not values or any(
        isinstance(p, bool) or not isinstance(p, Real) or not isfinite(p) or p < 0 or p > 1
        for p in values
    ):
        raise ValueError("Use finite probabilities")
    total = fsum(values)
    if abs(total - 1) > 1e-12:
        raise ValueError("Masses must sum to one")
    p = [float(x) / total for x in values if x]
    n = int(size)
    pair = fsum(t**2 for t in p)
    triple = fsum(t**3 for t in p)
    expected = comb(n, 2) * pair
    # Ordered edge pairs in the collision count squared. Shared vertices
    # produce the third moment; disjoint edges contribute the square.
    second = expected + 6 * comb(n, 3) * triple + 6 * comb(n, 4) * pair**2
    lo = min(1.0, expected**2 / second) if second else 0.0
    hi = min(1.0, expected)
    result = None
    if n <= 1:
        lo = hi = 0.0
        result = 1.0
    elif n > len(p):
        lo = hi = 1.0
        result = 0.0
    elif exact:
        # k! times the k-th elementary symmetric polynomial.
        a = [1.0] + [0.0] * n
        for i, t in enumerate(p, 1):
            for k in range(min(i, n), 0, -1):
                a[k] += k * t * a[k - 1]
        result = min(1.0, a[n])
    lo = min(lo, hi)
    return dict(
        size=n,
        support=len(p),
        pair=pair,
        triple=triple,
        expected_pairs=expected,
        second_moment=second,
        collision=[lo, hi],
        distinct=[1 - hi, 1 - lo],
        distinct_recursion=result,
    )
