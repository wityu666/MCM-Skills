from pathlib import Path
import sys
import random
from statistics import fmean
from math import expm1
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from anchored_share import anchored_share


@pytest.mark.parametrize("n", [1, 2, 4, 5, 7, 8, 9, 16, 25, 64])
@pytest.mark.parametrize("kind", ["constant", "rising", "falling", "reversal", "noisy"])
def test_invariance_and_penalty(n, kind):
    rng = random.Random(643 + n)
    x = dict(
        constant=[50] * n,
        rising=[v + 1 for v in range(n)],
        falling=[95 - i for i in range(n)],
        reversal=[20 + 50 * (i % 2) for i in range(n)],
        noisy=[rng.randrange(101) for _ in range(n)],
    )[kind]
    r = anchored_share((i for i in x), 41)
    assert r["path"][:5] == anchored_share(x, 5)["path"]
    assert r["path"][:16] == anchored_share(x, 16)["path"]
    assert r["origin"] == n - 1
    assert max(r["path"]) <= 100 and min(r["path"]) >= 0
    assert r["point_bound"] <= r["uniform_limit"] + 1e-12
    assert r["endpoint_penalty_bound"] <= r["point_bound"]
    y = [rng.uniform(-40, 140) for _ in r["path"]]
    penalties = [abs(a - b) - abs(r["reference"] - b) for a, b in zip(r["path"], y)]
    assert max(penalties) <= r["point_bound"] + 1.0e-11
    assert fmean(penalties) <= r["mae_penalty_bound"] + 1.0e-11
    assert penalties[-1] <= r["endpoint_penalty_bound"] + 1.0e-11
    if n < 5 or kind == "constant":
        assert r["path"] == [x[-1]] * 41
    if n <= 8:
        assert r["local_weight"] == r["persistence_weight"] == 0.0
    z = anchored_share([v / 100 for v in x], 41, bounds=[0, 1])
    assert [v * 100 for v in z["path"]] == pytest.approx(r["path"], abs=1e-9)
    capped = anchored_share(x, 41, point_limit=1.75)
    assert capped["point_bound"] <= 1.75 + 1e-12
    assert anchored_share(x, 41, point_limit=0)["path"] == [x[-1]] * 41


def test_short_prefix_analytic():
    a = anchored_share([0, 0, 0, 0, 10], 5)
    assert a["path"][-1] == pytest.approx(10 + 4 * expm1(-1))
    assert a["status"] == "LEVEL_ONLY" and a["reference"] == 10
    z = anchored_share(list(range(20)), 100)
    assert z["point_bound"] == pytest.approx(12) and z["local_weight"] == 1.0
    assert z["persistence_weight"] == pytest.approx(1)
    assert anchored_share([0.2] * 3, 10, bounds=(-1, 1))["status"] == "LAST_ONLY"


@pytest.mark.parametrize(
    "args,kwargs",
    [
        (([], 3), {}),
        (([2, 3], 0), {}),
        (([1, 2, 3], 1.2), {}),
        (([True], 3), {}),
        ((5, 3), {}),
        (("1234", 2), {}),
        (([1, None], 4), {}),
        (([float("nan")], 2), {}),
        (([float("inf")], 4), {}),
        (([1, 2], 4), {"point_limit": True}),
        (([1, 2], 4), {"point_limit": -1}),
        (([1, 2], 4), {"bounds": None}),
        (([1, 2], 4), {"bounds": [0, 1]}),
        (([1], 4), {"bounds": (-1.7e308, 1.7e308)}),
        (([0], 1), {"bounds": (0, 5e-324)}),
    ],
)
def test_malformed(args, kwargs):
    with pytest.raises(ValueError):
        anchored_share(*args, **kwargs)
