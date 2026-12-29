import math
import sys
from pathlib import Path
from itertools import combinations
from random import Random
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from protected_slots import protected_slots


@pytest.mark.parametrize("seed", range(16))
def test_small_against_subsets(seed):
    rng = Random(seed)
    for j in range(2, 12):
        v = [rng.randrange(11) for _ in range(j)]
        g = [rng.randrange(1, 6) for _ in range(j)]
        flags = [rng.random() > 0.15 for _ in v]
        n = rng.randint(0, sum(flags))

        def score(indices):
            full = sum(v[i] for i in indices)
            return (min(sum(v[i] for i in indices if g[i] != k) for k in set(g)), full)

        r = protected_slots(v, g, n, available=flags)
        allowed = [i for i, t in enumerate(flags) if t]
        assert len(set(r["selected"])) == n and set(r["selected"]) <= set(allowed)
        target = max(map(score, combinations(allowed, n)))
        assert (r["protected"], r["nominal"]) == target == score(r["selected"])


def test_zero_cost_and_tied_groups():
    q = protected_slots([2, 2, 2, 2], [1, 1, 2, 2], 2)
    assert q["selected"] == [0, 2] and q["exposed_groups"] == [1, 2]
    assert protected_slots([3, 1, 1], [1, 1, 1], 1)["protected"] == 0
    assert protected_slots([0, 0], [1, 2], 0, available=[False, False])["selected"] == []
    assert protected_slots([1, 2, 3], [1, 2, 3], 2, available=[True, False, True])["protected"] == 1


@pytest.mark.parametrize(
    "v,k,n",
    [
        ([], [], 0),
        ([1], [1], 2),
        ([1], [1], 0.5),
        ([1], [1], False),
        ([1], [0], 1),
        ([1, 2], [1], 1),
        ([math.nan], [1], 1),
        ([-1], [2], 1),
        ([0.5], [True], 1),
    ],
)
def test_invalid(v, k, n):
    with pytest.raises(ValueError):
        protected_slots(v, k, n)
