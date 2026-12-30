from pathlib import Path
from statistics import fmean
import itertools
import random
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from path_limits import path_limits


def test_exact_closest_and_all_conflicts():
    a = [[1, 2, 5, 6], [3, 1, 5, 9]]
    ok = path_limits([0, 2, 300, -10], a, [2, 1])
    assert ok["path"] == [2, 2, 6, 8]
    assert ok["penalties"][0]["maximum"] == 2 and ok["penalties"][1]["maximum"] == 1
    failed = path_limits([0] * 4, a, [0.5, 0.5])
    assert failed["conflict_leads"] == [1, 4] and failed["shortfall"] == [0.5, 0, 0, 1]
    assert failed["path"] is None and failed["penalties"] is None
    assert failed["status"] == "INCOMPATIBLE" and failed["minimum_common_increase"] == 1
    assert path_limits([0] * 4, a, [1.5, 1.5])["path"][-1] == 7.5
    assert path_limits([0] * 4, a, [1.499, 1.499])["path"] is None


@pytest.mark.parametrize("seed", range(12))
def test_truth_independent_penalties_and_extension(seed):
    rng = random.Random(seed)
    p = [rng.randrange(-20, 121) for _ in range(41)]
    r = [[rng.randrange(20, 51) for _ in p] for _ in range(4)]
    b = [16.0, 21.0, 17.0, 15.0]
    before = (list(p), [list(z) for z in r], list(b))
    got = path_limits(p, r, b)
    q = got["path"]
    assert before == (p, r, b) and got["status"] == "FEASIBLE"
    assert path_limits(p[:16], [x[:16] for x in r], b)["path"] == q[:16]
    for i, ref in enumerate(r):
        worst = [max(abs(u - y) - abs(v - y) for y in (0.0, v, u, 100.0)) for u, v in zip(q, ref)]
        s = got["penalties"][i]
        assert max(worst) == s["maximum"] <= b[i]
        assert fmean(worst) == s["path"]
        assert fmean(worst[-5:]) == s["last_block"] and worst[-1] == s["terminal"]
    assert path_limits(q, r, b)["path"] == q


def test_uniform_increment_matches_pairwise_gap():
    for r in itertools.product(range(0, 9, 2), repeat=3):
        budgets = [0.25, 0.5, 1.0]
        q = path_limits([3.0], [[x] for x in r], budgets, bounds=(0, 8))
        expected = max(
            0.0, max((abs(x - y) - a - b) / 2 for x, a in zip(r, budgets) for y, b in zip(r, budgets))
        )
        assert expected == q["minimum_common_increase"]
        if expected > 0:
            assert q["path"] is None


@pytest.mark.parametrize(
    "a,r,b",
    [
        ([0.1], [], []),
        ([1], [[1]], [-1]),
        ([1], [[101]], [1]),
        ([2], [[1, 2]], [1]),
        ([False], [[1]], [1]),
        ([1], [[1]], [True]),
        ([1], [[1]], {0: 0}),
        ([2], [{1}], [2]),
        ([1], [[None]], [1]),
        ([1], [[1]], [float("inf")]),
        ([1], [[1]], [1, 2]),
    ],
)
def test_refuse_ambiguous_paths(a, r, b):
    with pytest.raises(ValueError):
        path_limits(a, r, b)
