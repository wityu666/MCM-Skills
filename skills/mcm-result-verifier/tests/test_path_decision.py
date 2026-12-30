import sys
from copy import deepcopy
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from path_decision import path_decision


def make(n=5, h=4, units=3, step=None):
    step = step or h
    return [
        dict(
            unit=str(x),
            region=str(x % 2),
            origin=i * step,
            available=i * step,
            released=i * step + h,
            actual=[2.0] * h,
            baseline=[0.0] * h,
            candidate=[1.0] * h,
        )
        for i in range(n)
        for x in range(units)
    ]


def test_check_before_replacing_and_origin_omission():
    rows = make()
    keys = [(r["unit"], r["origin"]) for r in rows]
    previous = deepcopy(rows)
    q = path_decision(iter(rows), horizon=4, locked_at=20, expected_keys=keys)
    assert rows == previous and q["choice"] == "CANDIDATE"
    for part in q["results"].values():
        for k in ("gain", "min_delete_region", "min_delete_unit", "min_without_window"):
            assert part[k] == pytest.approx(1.0)
    assert q["disjoint"] == [0, 4, 8, 12, 16]
    rows[0]["candidate"][-1] = -16
    r = path_decision(rows, horizon=4, locked_at=20)
    assert r["choice"] == "BASELINE" and "endpoint.gain" in r["reasons"]
    assert r["results"]["path"]["gain"] > 0
    with pytest.raises(ValueError):
        path_decision(rows[:-1], horizon=4, locked_at=20, expected_keys=keys)


def test_nonuniform_roster_exact_reaverage():
    a = make(n=4, h=2)
    a.pop(3)
    a[0]["candidate"] = [-3.0, -3.0]
    r = path_decision(a, horizon=2, locked_at=8)
    assert r["results"]["path"]["min_delete_unit"] == pytest.approx(0.5)
    assert r["results"]["path"]["min_delete_region"] == pytest.approx(0.5)
    a = [v for v in a if v["origin"] != 0 or v["region"] == "0"]
    assert "path.min_delete_region" in path_decision(a, horizon=2, locked_at=8)["reasons"]


def test_roles_and_clocks():
    for part in ("actual", "baseline", "candidate"):
        r = make()
        r[2][part][0] = None
        with pytest.raises(ValueError):
            path_decision(r, horizon=4, locked_at=20)
    a = make(n=8, h=4, step=1)
    assert "INSUFFICIENT_DISJOINT_ORIGINS" in path_decision(a, horizon=4, locked_at=20)["reasons"]
    a[3]["actual"][0] = 0
    with pytest.raises(ValueError, match="Overlapping"):
        path_decision(a, horizon=4, locked_at=20)
    assert path_decision([], horizon=4, locked_at=20)["results"]["path"] is None
    q = make(units=1)
    assert path_decision(q, horizon=4, locked_at=20, panel=False)["choice"] == "CANDIDATE"
    assert path_decision(q, horizon=4, locked_at=20)["choice"] == "BASELINE"


@pytest.mark.parametrize(
    "change",
    [
        {"available": 1},
        {"origin": True},
        {"released": 21},
        {"released": 3},
        {"unit": " "},
        {"region": ""},
        {"foo": 1},
        {"actual": [1, 2]},
        {"actual": [1, 2, 3, float("inf")]},
        {"region": "new-group"},
    ],
)
def test_reject_bad_source(change):
    vals = make()
    vals[0].update(change)
    with pytest.raises(ValueError):
        path_decision(vals, horizon=4, locked_at=20)


def test_reject_mixed_series_and_ambiguous_request():
    values = make()
    for kw in (
        {"panel": False},
        {"minimum": 2},
        {"horizon": 0},
        {"locked_at": 17},
        {"tolerance": True},
    ):
        with pytest.raises(ValueError):
            path_decision(values, **dict(dict(horizon=4, locked_at=20), **kw))
    with pytest.raises(ValueError):
        path_decision(values + values[:1], horizon=4, locked_at=20)
    assert path_decision(values, horizon=4, locked_at=20, tolerance=1.0)["choice"] == "BASELINE"


@pytest.mark.parametrize("name", ["actual", "baseline", "candidate"])
def test_ordered_path_only(name):
    rows = make()
    rows[0][name] = {1, 2, 3, 4}
    with pytest.raises(ValueError):
        path_decision(rows, horizon=4, locked_at=20)
