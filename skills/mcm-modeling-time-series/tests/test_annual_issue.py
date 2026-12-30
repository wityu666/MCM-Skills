"""Publication clocks, structural breaks, corrupt inputs, and path horizon checks."""

from pathlib import Path
import sys
from statistics import fmean
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from annual_issue import annual_issue
from annual_blend import annual_blend
from prefix_guard import prefix_guard
from stable_paths import hourly_path
from levels import change_path
from gapped_hours import gapped_hours
from calendar_paths import weekly_guard, phase_reversion
from phase_bridge import phase_bridge
from commuter import commuter_path


def issue(x=None, releases=None, **settings):
    years = list(range(1980, 2026))
    base = dict(
        years=years,
        values=list(range(len(years))) if x is None else x,
        released=[y + 2 for y in years] if releases is None else releases,
        origin=2022,
        horizon=16,
        length=20,
        period=7,
        point_limit=1.5,
        comparable_since=1990,
    )
    return annual_issue(**(base | settings))


def test_gap_bridge_uses_real_calendar_and_prefix_only():
    fixed = issue()
    assert fixed["status"] == "ISSUED" and fixed["delay"] == 2
    assert fixed["latest_release"] == fixed["origin"] == 2022
    assert fixed["history_start"] == 2001 and fixed["available_through"] == 2020
    assert fixed["first_target"] == 2023 and fixed["last_target"] == 2038
    x = list(range(21, 41))
    forecasts = fixed["forecasts"]
    assert forecasts["cycle"][:8] == [36, 37, 38, 39, 40, 34, 35, 36]
    assert forecasts["mean30"] == [30.5] * 16 and forecasts["last"] == [40.0] * 16
    assert forecasts["blend"] == annual_blend(x, 18, period=7, point_limit=1.5)["path"][2:]
    assert forecasts["prefix"] == prefix_guard(x, 18, point_limit=1.5)["path"][2:]
    assert fixed == issue(x=list(range(41)) + [None, 900, None, -300, 40])
    assert fixed == issue(years=range(1980, 2023), x=range(43), releases=range(1982, 2025))
    longer = issue(horizon=41)
    for k, v in forecasts.items():
        assert v == longer["forecasts"][k][:16]
        assert fixed["penalties"][k]["path"] == pytest.approx(fmean(abs(a - 40) for a in v))
        if k in fixed["controlled"]:
            assert fixed["penalties"][k]["maximum"] <= 1.5 + 1e-10
    assert fixed["penalties"]["cycle"]["maximum"] > 1.5


def test_unavailability_not_zero_and_no_lookaround():
    values = list(range(46))
    values[31] = None
    assert issue(x=values)["reason"] == "MISSING_VALUE"
    ds = list(range(1982, 2028))
    ds[31] = None
    assert issue(x=values, releases=ds)["reason"] == "PUBLICATION_GAP"
    ds[31] = 2023
    assert issue(releases=ds)["reason"] == "PUBLICATION_GAP"
    assert issue(comparable_since=2002)["reason"] == "SCOPE_BREAK"
    assert issue(comparable_since=2001)["status"] == "ISSUED"
    assert issue(origin=1990)["reason"] == "SHORT_HISTORY"
    assert issue(x=values, comparable_since=2012)["forecasts"] == {}
    values[31] = 0
    assert issue(x=values)["forecasts"]["mean30"] == [(sum(range(21, 41)) - 31) / 20] * 16


@pytest.mark.parametrize(
    "settings",
    [
        dict(origin=True),
        dict(length=1),
        dict(horizon=0),
        dict(period=1),
        dict(period=30),
        dict(comparable_since=2040),
        dict(years=range(1980, 2025)),
        dict(years=[1980] * 46),
        dict(years=set(range(1980, 2026))),
        dict(years=range(1980, 2072, 2)),
        dict(releases=range(1979, 2025)),
        dict(releases=[None] * 46),
        dict(releases=range(2000, 2010)),
        dict(origin=2040),
        dict(x=[False] * 46),
        dict(bounds=[0, 1]),
        dict(bounds=[40, 40]),
        dict(x=[1, float("nan")] * 23),
        dict(x={1: 3}),
        dict(point_limit=False),
        dict(point_limit=-1),
    ],
)
def test_invalid_inputs(settings):
    with pytest.raises(ValueError):
        issue(**settings)


@pytest.mark.parametrize(
    "fn",
    [
        hourly_path,
        gapped_hours,
        weekly_guard,
        phase_reversion,
        phase_bridge,
        lambda x: commuter_path(x, 3),
        lambda x: change_path(x, 3),
    ],
)
def test_hourly_history_must_be_ordered(fn):
    with pytest.raises(ValueError):
        fn(set(range(700)))
