"""Independent exact enumeration over active bounds for small continuous subproblems."""

from itertools import product
from fractions import Fraction
from pathlib import Path
from random import Random
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from activation_quadratic import activation_quadratic as solve


def exhaustive(a, d):
    # Any global minimum must be a stationary point on some box face.
    candidates = []
    for kinds in product([0, 1, 2], repeat=len(a)):
        fixed = sum(r[0] for g, r in zip(kinds, a) if g == 2)
        open_rows = [r for g, r in zip(kinds, a) if g == 1]
        if open_rows:
            price = (d - fixed + sum(Fraction(c, 2 * h) for _, _, c, h in open_rows)) / sum(
                Fraction(1, 2 * h) for _, _, _, h in open_rows
            )
        elif fixed != d:
            continue
        z = [
            0 if k == 0 else u if k == 2 else (price - c) / (2 * h) for k, (u, _, c, h) in zip(kinds, a)
        ]
        if any(v < 0 or v > r[0] for v, r in zip(z, a)):
            continue
        assert sum(z) == d
        candidates.append(sum((v > 0) * f + c * v + h * v * v for v, (_, f, c, h) in zip(z, a)))
    return min(candidates) if candidates else None


@pytest.mark.parametrize("seed", range(25))
def test_all_faces(seed):
    g = Random(seed)
    for size in range(1, 6):
        a = [
            [g.randint(1, 8), g.randint(0, 28), g.randint(0, 15), g.randint(1, 8)] for _ in range(size)
        ]
        d = g.randint(0, sum(r[0] for r in a) + 3)
        v = solve(a, d)
        want = exhaustive(a, d)
        if want is None:
            assert v["status"] == "INFEASIBLE" and v["cost"] is None and v["flows"] is None
            continue
        assert v["status"] == "FEASIBLE" and abs(sum(v["flows"]) - d) < 1e-10
        assert abs(v["cost"] - float(want)) < 1e-8 and abs(v["lower"] - float(want)) < 1e-8
        assert v["gap"] >= 0
        for j, (r, x) in enumerate(zip(a, v["flows"])):
            assert 0 <= x <= r[0] + 1e-10 and (v["mask"] & (1 << j) or not x)


def test_hand_and_extreme():
    r = [[5, 4, 0, 1]] * 2
    assert solve(r, 2)["mask"] == 1
    assert solve(r, 4)["cost"] == 16 and solve(r, 4)["flows"] == [2, 2]
    assert solve(r, 0)["mask"] == 0
    assert solve(r, 11)["status"] == "INFEASIBLE"
    v = solve([[100000, 100000, 100000, 100000]] * 12, 1200000)
    assert v["subsets"] == 1 and v["flows"] == [100000] * 12
    assert solve([[1, 1, 0, 1], [3, 1, 0, 2]], 1)["cost"] == 2
    assert solve([[1, 0, 0, 1], [3, 0, 0, 2]], 1)["flows"] == pytest.approx([2 / 3, 1 / 3])


@pytest.mark.parametrize(
    "rows,d",
    [
        ([], 1),
        ([[2, 1, 2, 1]] * 13, 1),
        ([[0, 1, 2, 3]], 1),
        ([[1, 1, 1, 0]], 1),
        ([[1, 1, 1, -1]], 1),
        ([[1, 1, 2]], 2),
        ([[4, False, 3, 1]], 3),
        ([[5, 3, float("inf"), 1]], 3),
        ([[1, 1, float("nan"), 2]], 0),
        ([[1, 0, 1, 1]], True),
        ([[1, 0, 0, 1]], 1.5),
        ([[1, 1, 1, 1]], -1),
        ([[2, 1, 2, 3]], 1200001),
        ([[1, 0, 0, 1]], 0j),
        ([1, 2, 3, 4], 2),
        ([[1, 1, 100001, 1]], 0),
    ],
)
def test_domain(rows, d):
    with pytest.raises(ValueError):
        solve(rows, d)
