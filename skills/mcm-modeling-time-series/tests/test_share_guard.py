"""Regression checks for controlled long-horizon displacement on bounded shares."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from share_guard import share_guard
from stable_paths import annual_path


@pytest.mark.parametrize("n", [2, 7, 8, 12, 25, 48])
@pytest.mark.parametrize("h", [1, 14, 41])
def test_arbitrary_trajectories(n, h):
    rng = np.random.default_rng(1103 + n * 100 + h)
    for start in (0, 35, 97):
        for sigma in (0, 0.3, 2.1, 12, 70):
            x = np.clip(start + rng.normal(size=n).cumsum() * sigma, 0, 100)
            result = share_guard(x, h)
            json.dumps(result, allow_nan=False)
            pred = np.array(result["path"])
            truth = rng.uniform(-20, 120, size=h)
            mae = np.abs(truth - pred).mean()
            naive = np.abs(truth - x[-1]).mean()
            d = np.abs(pred - x[-1]).mean()
            assert d == pytest.approx(result["mae_penalty_bound"])
            assert d <= result["mae_penalty_limit"] + 1e-12
            assert result["mae_penalty_limit"] <= result["uniform_limit"] == 6
            assert mae - naive <= d + 1e-11
            assert min(pred) >= 0 and max(pred) <= 100
            assert result["base_path"] == annual_path(x, h, bounds=(0, 100), budget=6)["path"]


@pytest.mark.parametrize("step", [0, 0.25, 2.0, 4.0, 10.0])
def test_units_and_reversal(step):
    x = np.arange(9) * step
    r = share_guard(x, 15)
    u = share_guard(x / 100, 15, bounds=(0, 1))
    z = share_guard(100 - x, 15)
    assert r["weight"] == pytest.approx(1 / (1 + (step / 2) ** 2))
    assert u["path"] == pytest.approx(np.array(r["path"]) / 100)
    assert z["path"] == pytest.approx(100 - np.array(r["path"]))
    assert u["uniform_limit"] == pytest.approx(0.06)
    assert share_guard(x, 15, budget=0)["path"] == [x[-1]] * 15


def test_equality_and_endpoint_counterexample():
    y = list(range(0, 16, 2))
    r = share_guard(y, 41)
    assert r["mae_penalty_bound"] == pytest.approx(6)
    assert r["path"][-1] - y[-1] > 6
    assert share_guard(y[:4], 12)["status"] == "SHORT_HISTORY"


@pytest.mark.parametrize(
    "arg",
    [dict(turnover=v) for v in (0, 1.5, -1, None, True, "4", np.nan, np.inf)]
    + [dict(budget=None), dict(budget=-1), dict(bounds=None), dict(bounds=[0, 1])],
)
def test_invalid(arg):
    with pytest.raises(ValueError):
        share_guard([3, 5, 8], 12, **arg)


@pytest.mark.parametrize("cap", [0, 0.5, 1, 4, 10])
def test_explicit_per_target_cap(cap):
    for sign in (-1, 1):
        s = 50 + sign * np.arange(17) * 1.5
        r = share_guard(s, 51, point_limit=cap)
        z = np.array(r["path"])
        assert r["point_bound"] == max(abs(z - s[-1])) <= cap
        assert r["mae_penalty_bound"] <= r["uniform_limit"] + 1e-12
        truth = np.sin(np.arange(51)) * 33 + 49
        assert np.all(abs(z - truth) - abs(s[-1] - truth) <= cap + 1e-12)
        assert r["uniform_limit"] == min(6, cap)
        raw = share_guard(s, 51)
        assert raw["point_limit"] is None
        assert np.allclose(z, np.clip(raw["path"], s[-1] - cap, s[-1] + cap))


@pytest.mark.parametrize("bad", [-1, True, np.inf, np.nan, "0.5"])
def test_invalid_point_cap(bad):
    with pytest.raises(ValueError):
        share_guard(list(range(15)), 12, point_limit=bad)
