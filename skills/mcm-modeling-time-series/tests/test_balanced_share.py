from pathlib import Path
from statistics import fmean
import random
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prefix_guard import prefix_guard
from balanced_share import balanced_share
from share_guard import share_guard


@pytest.mark.parametrize("f", [prefix_guard, balanced_share])
@pytest.mark.parametrize("n", [2, 4, 5, 7, 8, 9, 13, 16, 20, 30, 65])
@pytest.mark.parametrize("shape", ["constant", "wavy", "linear", "variable"])
def test_prefix_cost_and_full_path(f, n, shape):
    rng = random.Random(n * 1051)
    x = dict(
        constant=[65.0] * n,
        wavy=[25 + 50 * (k % 2) for k in range(n)],
        linear=list(range(n)),
        variable=[rng.random() * 100 for _ in range(n)],
    )[shape]
    r = f(iter(x), 41)
    assert r["path"][:5] == f(x, 5)["path"]
    assert r["path"][:16] == f(x, 16)["path"]
    assert r["point_bound"] >= r["endpoint_penalty_bound"] >= 0
    assert 0 <= min(r["path"]) <= max(r["path"]) <= 100
    assert f(x, 17, point_limit=0)["path"] == [x[-1]] * 17
    assert f(x, 17, point_limit=0.35)["point_bound"] <= 0.35 + 1e-12
    equivalent = f([v / 100 for v in x], 41, bounds=(0, 1))
    assert [v * 100 for v in equivalent["path"]] == pytest.approx(r["path"], abs=1e-9)
    truth = [rng.uniform(-20, 120) for _ in range(41)]
    penalty = [abs(a - y) - abs(x[-1] - y) for a, y in zip(r["path"], truth)]
    assert fmean(penalty) <= r["mae_penalty_bound"] + 1e-12
    if f is prefix_guard:
        for j in range(1, 42):
            assert sum(abs(z - x[-1]) for z in r["path"][:j]) <= j * r["prefix_limit"] + 1e-10
        assert r["prefix_limit"] <= 6 + 1e-12
    else:
        assert max(penalty) <= 12 + 1e-10
        assert 0 <= r["ten_weight"] <= 0.5 and 0 <= r["five_weight"] <= 0.5
        assert 0 <= r["blend_weight"] <= 1 and 0 <= r["anchor_weight"] <= 1
        if n <= 8:
            assert r["blend_weight"] == 0


def test_extension_can_change_the_old_budget():
    x = list(range(20))
    assert share_guard(x, 5)["path"] != share_guard(x, 41)["path"][:5]
    fixed = prefix_guard(x, 41)
    assert fixed["path"][:5] == share_guard(x, 5)["path"]
    assert fixed["mae_penalty_bound"] == pytest.approx(fixed["prefix_limit"])
    assert prefix_guard(x, 20, budget=0)["path"] == [19.0] * 20
    assert balanced_share([3.0], 5)["path"] == [3.0] * 5


@pytest.mark.parametrize("f", [prefix_guard, balanced_share])
@pytest.mark.parametrize(
    "x,h,k",
    [
        ([1, 2], 49, dict(point_limit=float("nan"))),
        ([1, 2], 1, dict(point_limit=False)),
        ([1, 2], 1, dict(point_limit=-0.1)),
        ([1, 2], 1, dict(bounds=None)),
        ([2, 3], 0, {}),
        ([0, -1], 1, {}),
        ([1, float("inf")], 2, {}),
        ([1, True], 2, {}),
        ([], 3, {}),
        (None, 1, {}),
        ("12", 3, {}),
        ([2, 3], 1.5, {}),
        ([2, None], 3, {}),
    ],
)
def test_fail_closed(f, x, h, k):
    with pytest.raises(ValueError):
        f(x, h, **k)
