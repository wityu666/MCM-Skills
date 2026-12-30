from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from path_ladder import path_ladder


def panel():
    return [
        dict(
            origin=t,
            available=t,
            unit=u,
            region=u,
            released=t + 5,
            actual=[0.0] * 5,
            forecasts={"flat": [4.0] * 5, "stable": [1.0] * 5, "late": [0.0, 0.0, 0.0, 0.0, 2.0]},
        )
        for t in [0, 5, 10, 15]
        for u in "ab"
    ]


def evaluate(rows, **kw):
    opts = dict(
        order=["flat", "stable", "late"],
        expected_keys=[(r["unit"], r["origin"]) for r in rows],
        horizon=5,
        locked_at=20,
    )
    return path_ladder(rows, **(opts | kw))


def test_keeps_incumbent_when_endpoint_loses():
    rows = panel()
    r = evaluate(rows)
    assert r["accepted"] == ["flat", "stable"] and r["choice"] == "stable"
    assert r["checks"][1]["comparisons"]["flat"]["choice"] == "CANDIDATE"
    assert "endpoint.gain" in r["checks"][1]["comparisons"]["stable"]["reasons"]
    assert evaluate(rows[:4], locked_at=10)["choice"] == "flat"
    assert evaluate([])["choice"] == "flat"
    for row in rows:
        row["forecasts"]["late"] = iter([0.0] * 5)
        row["actual"] = iter(row["actual"])
    assert evaluate(rows)["choice"] == "late"


def test_validation_ledger_only():
    rows = panel()
    with pytest.raises(ValueError):
        evaluate(rows, locked_at=19)
    with pytest.raises(ValueError):
        evaluate(rows, expected_keys=[])
    with pytest.raises(ValueError):
        evaluate(rows, order={"flat", "stable", "late"})
    with pytest.raises(ValueError):
        evaluate(rows, order=["flat", "stable", "stable"])
    with pytest.raises(ValueError):
        evaluate(rows, panel=False)
    rows[-1]["forecasts"]["stable"][0] = float("nan")
    with pytest.raises(ValueError):
        evaluate(rows)


@pytest.mark.parametrize(
    "replace", ["missing", "extra", "unordered", "swapped", "delayed", "single", "unknown"]
)
def test_reject_bad_control(replace):
    rows = panel()
    r = rows[0]
    if replace == "missing":
        del r["forecasts"]["late"]
    if replace == "extra":
        r["forecasts"]["add"] = [4.0] * 5
    if replace == "unordered":
        r["actual"] = {0, 1, 2, 3, 4}
    if replace == "swapped":
        r["forecasts"]["late"] = "12345"
    if replace == "delayed":
        r["released"] = 25
    if replace == "single":
        r["forecasts"]["late"] = 1
    if replace == "unknown":
        r["role"] = "test"
    with pytest.raises(ValueError):
        evaluate(rows)
