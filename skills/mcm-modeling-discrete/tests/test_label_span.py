from itertools import product
from pathlib import Path
import random
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from label_span import label_span, periodic_check


def brute(g):
    n = len(g)

    def feasible(q):
        return all(abs(q[i] - q[j]) >= g[i][j] for i in range(n) for j in range(i))

    for size in range(1, 2 + n * max(map(max, g))):
        for q in product(range(1, size + 1), repeat=n):
            if min(q) == 1 and feasible(q):
                return size
    raise AssertionError("no feasible separated allocation")


def test_exhaustive_three_sites_and_small_graphs():
    rng = random.Random(4902)
    graphs = [[[0, a, b], [a, 0, c], [b, c, 0]] for a, b, c in product(range(4), repeat=3)]
    for _ in range(25):
        g = [[0] * 4 for _ in range(4)]
        for i in range(4):
            for j in range(i):
                g[i][j] = g[j][i] = rng.randrange(4)
        graphs.append(g)
    for g in graphs:
        optimum = brute(g)
        r = label_span(g)
        assert r["lower"] == r["upper"] == optimum
        assert r["initial_lower"] <= optimum and r["status"] == "OPTIMAL"
        assert r["pairs"] == len(g) * (len(g) - 1) // 2 and r["min_slack"] >= 0
        for a in [1, 3, 8]:
            t = label_span(g, budget=a)
            assert t["lower"] <= optimum <= t["upper"] and t["visited"] <= a
            assert all(
                abs(t["labels"][i] - t["labels"][j]) >= w
                for i, row in enumerate(g)
                for j, w in enumerate(row)
            )


def test_interval_and_unused():
    g = [[0, 0, 0, 0], [0, 0, 1, 1], [0, 1, 0, 2], [0, 1, 2, 0]]
    a = label_span(g, budget=1)
    assert a["status"] == "BOUNDED" and a["lower"] == 3 and a["upper"] == 4
    assert label_span(g)["upper"] == 3
    a = label_span([[0, 11], [11, 0]])
    assert (a["used"], a["upper"]) == (2, 12)
    assert label_span([[0]])["min_slack"] is None


def test_periodic_not_open_boundary():
    witness = periodic_check([[1, 2], [2, 1]], [(0, 1, 1), (1, 0, 1), (-1, 0, 1)])
    assert witness["valid"] and witness["checked"] == 12
    bad = periodic_check([[1, 2, 1]], [(0, 1, 1)])
    assert bad["first"] == [0, 2, 0, 1, 1, 0] and bad["violations"] == 1
    assert not periodic_check([[2, 1]], [(0, -2, 1)])["valid"]


@pytest.mark.parametrize(
    "g",
    [
        [],
        [[1]],
        [[False]],
        [[0, 1], [0, 0]],
        [[0, 1], [1]],
        [[0, -1], [-1, 0]],
        [[0, 1.0], [1.0, 0]],
        [[0, 2**49], [2**49, 0]],
    ],
)
def test_reject(g):
    with pytest.raises(ValueError):
        label_span(g)


@pytest.mark.parametrize("u", [0, -1, False, 2.0, 10**9])
def test_invalid_cutoff(u):
    with pytest.raises(ValueError):
        label_span([[0]], budget=u)


@pytest.mark.parametrize(
    "tile,moves",
    [
        ([], [[1, 2, 1]]),
        ([[1]], []),
        ([[0]], [[1, 2, 0]]),
        ([[2], [1, 3]], [[1, 2, 0]]),
        ([[2]], [[0, 0, 1]]),
        ([[2]], [[0, 1, -1]]),
        ([[2]], [[1.2, 2, 1]]),
    ],
)
def test_bad_tile(tile, moves):
    with pytest.raises(ValueError):
        periodic_check(tile, moves)
