"""No full-panel lookahead. Check individual horizons and previously unseen phases."""

import math
import sys
from pathlib import Path
import json
import warnings
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from stable_paths import annual_path, hourly_path, hourly_batch, _hourly_options, MENU


@pytest.mark.parametrize("size", [1, 3, 6, 7, 8, 14, 20, 38])
def test_flat_annual(size):
    r = annual_path([0.4] * size, 40, bounds=(0, 1))
    assert r["path"] == [0.4] * 40 and r["status"] == ("SHORT_HISTORY" if size < 8 else "CANDIDATE")
    assert r["mae_penalty_bound"] == 0
    assert r["origin"] == size - 1
    json.dumps(r, allow_nan=False)


@pytest.mark.parametrize("n", [8, 9, 16, 25])
def test_exact_formula_and_saturation(n):
    y = [12 + 3 * j for j in range(n)]
    r = annual_path(y, 75)
    for t in (1, 10, 75):
        v = 3 * (
            0.35 * 32 * (1 - math.exp(-t / 32))
            + 0.65 * (8 * (1 - math.exp(-t / 8)) + 2 * (1 - math.exp(-t / 20)))
        )
        assert r["path"][t - 1] == pytest.approx(y[-1] + v)
    # A time reversal should imply a reversed sign, not unconditional growth.
    raw = annual_path([-v for v in y], 75)
    assert raw["path"] == pytest.approx([-v for v in r["path"]])
    assert r["stable"] == 1 and r["recent"] == 1


def test_interval_limits_are_not_votes():
    x = list(range(1, 21))
    a = annual_path(x, 40, bounds=[0.0, 22.0], budget=0.5)
    assert all(0 <= v <= 22 for v in a["path"]) and max(a["raw"]) == 22
    assert a["shrink"] < 1 and a["mae_penalty_bound"] == pytest.approx(0.5)
    assert annual_path(x, 15, budget=0)["path"] == [20.0] * 15
    assert annual_path(x, 10, bounds=[-200, 25])["path"] == pytest.approx(
        annual_path(x, 40, bounds=[-200, 25])["path"][:10]
    )
    with pytest.raises(ValueError):
        annual_path([0.3], 1, budget=0.1)


def test_trend_reversal_and_alternation():
    r = annual_path([1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 22, 24, 20, 18, 16, 14], 12)
    assert r["stable"] == 0 and r["trend"]["far"] == 0
    assert annual_path([-1, 1] * 12, 5)["recent"] == 0


@pytest.mark.parametrize("v", [None, True, "3", [], np.nan, np.inf, 2.5, 0, -1])
def test_invalid_count(v):
    with pytest.raises(ValueError):
        annual_path(range(9), v)


@pytest.mark.parametrize("v", [None, True, "33", 1 + 5j, np.nan, np.inf, {}])
def test_invalid_observation(v):
    with pytest.raises(ValueError):
        annual_path([1, 2, v], 12)
    with pytest.raises(ValueError):
        hourly_path([2] * 540 + [v])


@pytest.mark.parametrize(
    "bounds", [(3, 2), (3, 3), (True, 4), (2,), [1, np.inf], [2, 4, 5], "23", (0, 1)]
)
def test_invalid_bounds(bounds):
    with pytest.raises(ValueError):
        annual_path(range(10), 2, bounds=bounds)


@pytest.mark.parametrize("size", [24, 25, 127, 504, 527, 528, 533, 700, 960, 1344, 1402])
def test_phase_and_maturity(size):
    a = [(7 * i + 3) % 24 for i in range(size)]
    o = hourly_path(a)
    assert o["reference"] == a[-24:] * 2 and o["path"] == pytest.approx(a[-24:] * 2)
    assert o["mae_penalty_bound"] == 0 and o["mae_penalty_limit"] == 0
    if size < 528:
        assert not o["starts"] and o["peak_forecast"] is None and o["status"] == "SHORT_HISTORY"
        return
    assert o["starts"][-1] + 48 == size
    assert min(o["starts"]) - o["history_start"] >= 336
    assert o["status"] == "CANDIDATE" and sum(o["weights"]) == pytest.approx(1)
    assert o["peak_forecast"] == pytest.approx(max(a[-24:]))
    assert all(0 <= k - 24 and k + 48 <= size for k in o["analog_start"])
    assert o["analog_start"] == [size - i * 24 for i in range(2, 7)]
    json.dumps(o, allow_nan=False)


def test_explicit_zero_ties():
    r = hourly_path([0.0] * 700)
    assert r["weights"] == pytest.approx([0.1] * 10)
    assert r["median_peak"] == r["peak_forecast"] == 0 and not any(r["path"])


@pytest.mark.parametrize("size", [528, 700, 1344, 1567])
def test_independent_origin_replay_and_forecast_budget(size):
    rng = np.random.default_rng(size)
    y = rng.normal(size=(3, size))
    r = hourly_batch(y, budget=0.23)
    assert np.max(abs(r["path"] - r["reference"]).mean(1) - r["mae_penalty_limit"]) < 1e-10
    for j, start in enumerate(r["starts"]):
        base = size - min(56, size // 24) * 24
        forecasts, offsets = _hourly_options(y[:, base:start], None)
        obs = y[:, start : start + 48]
        assert np.all(offsets >= 48)
        assert np.allclose(abs(forecasts - obs[:, None, :]).mean(2), r["losses"][:, j])
    for truth in (r["path"], r["reference"], rng.normal(size=(3, 48))):
        ratio = abs(r["path"] - truth).mean(1) - abs(r["reference"] - truth).mean(1)
        assert np.all(ratio <= r["mae_penalty_bound"] + 1e-11)
    for i, line in enumerate(y):
        u = hourly_path(line, budget=0.23)
        assert u["path"] == pytest.approx(r["path"][i]) and u["weights"] == pytest.approx(
            r["weights"][i]
        )
    reverse = hourly_batch(y[::-1], budget=0.23)
    assert np.allclose(reverse["path"][::-1], r["path"])


def test_future_contamination_and_history_limits():
    rng = np.random.default_rng(52)
    a = rng.normal(size=1980)
    b = a.copy()
    b[:100] += 1e6
    b[1800:] -= 1e6
    assert hourly_path(a[:1800])["path"] == pytest.approx(hourly_path(b[:1800])["path"])
    assert annual_path(a[:1800], 10)["path"] == pytest.approx(annual_path(b[:1800], 10)["path"])
    a = abs(a)
    r = hourly_path(a, lower=0)
    assert min(r["path"]) >= 0 and r["peak_forecast"] >= 0
    assert hourly_path(a, budget=0)["path"] == r["reference"]


@pytest.mark.parametrize(
    "bad",
    [
        np.arange(2),
        np.ones((2, 3, 4)),
        [[]],
        [[0] * 30, [1] * 24],
        ["200 " * 24],
        np.ones((0, 24)),
        np.zeros((2, 24), dtype=bool),
    ],
)
def test_bad_shapes(bad):
    with pytest.raises(ValueError):
        hourly_batch(bad)


@pytest.mark.parametrize("bad", [-0.1, False, math.nan, math.inf, "invalid"])
def test_invalid_budget(bad):
    with pytest.raises(ValueError):
        hourly_path(range(90), budget=bad)
    with pytest.raises(ValueError):
        annual_path(range(30), 4, budget=bad)


def test_years_scale_and_weekly_copies():
    rng = np.random.default_rng(160)
    y = rng.lognormal(size=24 * 50)
    a = hourly_path(y)
    b = hourly_path(10 * y)
    assert b["path"] == pytest.approx(np.array(a["path"]) * 10)
    assert b["weights"] == pytest.approx(a["weights"])
    p, _ = _hourly_options(y[None], None)
    assert p[0, MENU.index("day")].tolist() == y[-24:].tolist() * 2
    assert p[0, MENU.index("week")].tolist() == y[-168:-120].tolist()
    actual = np.median([y[-k * 168 : -k * 168 + 48] for k in range(1, 5)], axis=0)
    assert actual == pytest.approx(p[0, MENU.index("week_median")])


def test_lower_is_not_a_missing_repair():
    with pytest.raises(ValueError):
        hourly_path([1] * 799 + [-0.1], lower=0)
    with pytest.raises(ValueError):
        hourly_path([1] * 800, lower=True)
    with pytest.raises(ValueError):
        hourly_path([0] * 23)
    with pytest.raises(ValueError):
        annual_path([], 4)


@pytest.mark.parametrize("hours", [528, 700, 1344, 1601])
def test_exact_integer_ties_prefer_recent(hours):
    # Each historical descriptor is a rotation of one integer-valued day.
    # A one-third unit shift breaks equality if summation is unordered.
    row = np.zeros(hours)
    for distance in range(2, hours // 24):
        j = hours - distance * 24
        row[j - 24 : j] = np.roll([1] * 8 + [0] * 16, distance)
    result = hourly_path(row)
    assert result["analog_start"] == [hours - 24 * d for d in range(2, 7)]
