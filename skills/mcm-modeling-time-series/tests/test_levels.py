"""Check matching clock positions, mixed weekday support and decision limits."""
from pathlib import Path
from math import isclose
import random
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from levels import change_path
from commuter import commuter_path


@pytest.mark.parametrize("ratio,factor,strong", [
    (1, 1, False), (0, .5, True), (.5, .6, True), (.75, .8, True), (.80, .9, False),
    (1.1, 1.05, False), (1.25, 1.2, True), (1.50, 1.40, True), (3., 1.5, True)
])
def test_level_shift(ratio, factor, strong):
    x = [10.] * 504 + [10. * ratio] * 168
    r = change_path(x, 2)
    assert r["sustained"] is strong and r["factor"] == pytest.approx(factor)
    assert r["days_used"] == 7 and r["matched_hours"] == [24] * 7
    assert r["ratios"] == pytest.approx([min(2.5, max(.05, ratio))] * 7)
    assert r["path"] == pytest.approx([factor * v for v in commuter_path(x, 2)["path"]])


@pytest.mark.parametrize("weekday", range(7))
@pytest.mark.parametrize("budget", [0, .05, .5])
def test_scope_and_mae(weekday, budget):
    rng = random.Random(5074+weekday)
    x = [rng.random() * (20 if j<504 else 60) for j in range(672)]
    x[3] = x[602] = None
    r = change_path(x, weekday, relative_budget=budget)
    longer = change_path([999, *x], weekday, relative_budget=budget)
    assert longer["origin"] == 672 and longer["path"] == r["path"]
    assert 0 <= r["mae_penalty_bound"] <= r["mae_penalty_limit"] + 1e-10
    assert min(r["path"]) >= 0
    for value in [-100, 0, 100, rng.uniform(2, 42)]:
        def mae(seq):
            return sum(abs(t - value) for t in seq) / len(seq)
        assert abs(mae(r["path"])-mae(r["base_path"])) <= r["mae_penalty_bound"] + 1e-10
    if not budget:
        assert r["path"] == r["base_path"]


@pytest.mark.parametrize("invalid", [-1, 7, 2.5, True, "Sunday", None])
def test_clock(invalid):
    with pytest.raises(ValueError):
        change_path([9]*672, invalid)


@pytest.mark.parametrize("invalid", [float("nan"), -1, True, None, "0.5", float("inf")])
def test_budget(invalid):
    with pytest.raises(ValueError):
        change_path([9]*672, 0, relative_budget=invalid)


@pytest.mark.parametrize("bad", [None, 1, "hours", [0]*671, [-1]*672, [None]*672, [None]*34+[0]*638])
def test_history(bad):
    with pytest.raises(ValueError):
        change_path(bad, 0)


def test_two_or_more_weekday_peers_and_real_zeros():
    x = [10.]*672
    x[0]=x[168]=None
    x[504]=10000.
    t=change_path(x,2)
    assert t["matched_hours"][0]==23 and t["ratios"][0]==1.
    x[168]=30.
    t=change_path(x,2)
    assert t["matched_hours"][0]==24 and t["ratios"][0]==2.5
    x[504]=0.
    t=change_path(x,2)
    assert isclose(t["ratios"][0],230/250)


def test_low_support_is_explicit():
    x=[10]*672
    for i in range(4):
        x[504+24*i:511+24*i]=[None]*7
    r=change_path(iter(x),4)
    assert r["days_used"]==3 and r["ratios"][:4]==[None]*4
    assert r["path"]==r["base_path"] and r["status"]=="LIMITED_SUPPORT"
    none=change_path([0]*672,3)
    assert none["days_used"]==0 and none["factor"]==1 and none["path"]==[0.]*48


def test_scale_change_and_mixed_directions():
    x=[10]*504+[2]*96+[15]*72
    w=change_path(x,5)
    assert w["sustained"] is False and isclose(w["factor"],.6)
    scaled=change_path([100*z for z in x],5)
    assert scaled["path"]==pytest.approx([100*z for z in w["path"]])
    x=[10]*504+[2]*120+[15]*48
    w=change_path(x,5)
    assert w["sustained"] and w["factor"]==.5
