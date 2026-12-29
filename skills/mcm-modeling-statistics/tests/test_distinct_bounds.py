"""Enumerate the full sample space for a second-moment and no-repeat check."""

import itertools
import math
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from distinct_bounds import distinct_bounds


@pytest.mark.parametrize(
    "masses", [[1], [0, 0.5, 0.5], [0.125, 0.25, 0.625], [0.1, 0.2, 0.25, 0.15, 0.3]]
)
@pytest.mark.parametrize("n", [0, 1, 2, 3, 4, 5, 6])
def test_compare_with_enumeration(n, masses):
    q = distinct_bounds(n, masses, exact=True)
    u = v = w = 0
    for sample in itertools.product(range(len(masses)), repeat=n):
        probability = math.prod(masses[k] for k in sample)
        pairs = sum(a == b for a, b in itertools.combinations(sample, 2))
        u += probability * (not pairs)
        v += probability * pairs
        w += probability * pairs * pairs
    assert q["distinct_recursion"] == pytest.approx(u, abs=1e-12)
    assert q["expected_pairs"] == pytest.approx(v)
    assert q["second_moment"] == pytest.approx(w)
    assert q["collision"][0] - 1e-11 <= 1 - u <= q["collision"][1] + 1e-11


def test_moments_and_tiny_probabilities():
    q = distinct_bounds(11, [1 / 365] * 365, exact=True)
    assert q["distinct_recursion"] == pytest.approx(math.prod(1 - j / 365 for j in range(11)))
    assert distinct_bounds(2, [0.7, 0.3])["distinct_recursion"] is None
    assert distinct_bounds(10**12, [0.25] * 4)["distinct"] == [0, 0]
    a = distinct_bounds(3, [0.5, 0.5])
    b = distinct_bounds(3, [2 / 3, 1 / 6, 1 / 6], exact=True)
    assert a["pair"] == pytest.approx(b["pair"])
    assert b["distinct_recursion"] > 0 == a["distinct_recursion"]


@pytest.mark.parametrize(
    "n,p",
    [
        (True, [1]),
        (-1, [1]),
        (1.1, [1]),
        (1, []),
        (1, [None]),
        (3, [0.3, 0.3]),
        (2, [True]),
        (3, [-1, 2]),
        (3, [math.inf]),
        (2, None),
    ],
)
def test_bad(n, p):
    with pytest.raises(ValueError):
        distinct_bounds(n, p)
