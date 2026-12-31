from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from path_challenge import challenge_paths


def trial(fast=1.0):
    return [
        dict(
            unit=s,
            region=s,
            origin=t,
            available=t,
            released=t + 6,
            actual=[0] * 6,
            forecasts=dict(flat=[5] * 6, recent=[fast] * 6, adaptive=[1.5] * 6),
        )
        for t in (0, 6, 12, 18)
        for s in "abc"
    ]


def decide(rows, **options):
    args = dict(
        candidate="adaptive",
        references=["flat", "recent"],
        expected_keys=[(r["unit"], r["origin"]) for r in trial()],
        horizon=6,
        locked_at=24,
    )
    return challenge_paths(rows, **(args | options))


def test_no_weak_reference_shortcut():
    q = decide(trial())
    assert q["choice"] == "flat" and q["status"] == "RETAIN" and q["failed_against"] == ["recent"]
    assert q["comparisons"]["flat"]["choice"] == "CANDIDATE"
    assert decide(trial(), references=["recent", "flat"])["choice"] == "recent"
    assert decide(trial(2), tolerance=0.5)["status"] == "RETAIN"
    rows = trial(2)
    for r in rows:
        r["actual"] = iter(r["actual"])
        r["forecasts"] = {k: iter(v) for k, v in r["forecasts"].items()}
    first = decide(iter(rows), references=iter(["flat", "recent"]))
    assert first["choice"] == "adaptive" and first["status"] == "PASS"


def test_no_valid_record_is_not_zero():
    a = decide([], expected_keys=[])
    assert not a["comparisons"] and a["status"] == "UNSCORED" and a["choice"] == "flat"
    rows = trial(3)
    del rows[1]["forecasts"]["flat"]
    v = decide(rows[:-1])
    assert v["missing_paths"] == dict(flat=1, recent=0, adaptive=0)
    assert v["missing_records"] == [("c", 18)] and not v["comparisons"]
    rows[1]["available"] = 1
    with pytest.raises(ValueError):
        decide(rows[:-1])


@pytest.mark.parametrize(
    "change",
    [
        "unordered",
        "duplicated",
        "unexpected",
        "same",
        "partial",
        "negative",
        "unreleased",
        "leaked",
        "other",
        "bad",
        "moved",
        "one",
        "extra",
        "unseen",
    ],
)
def test_invalid_evidence(change):
    rows = trial(2)
    opts = {}
    if change == "unordered":
        opts["references"] = {"flat", "recent"}
    if change == "duplicated":
        rows.append(rows[0])
    if change == "unexpected":
        opts["expected_keys"] = []
    if change == "same":
        opts["candidate"] = "recent"
    if change == "partial":
        rows[1]["forecasts"]["flat"].pop()
    if change == "negative":
        opts["tolerance"] = -1
    if change == "unreleased":
        opts["locked_at"] = 23
    if change == "leaked":
        rows[-1]["available"] = 19
    if change == "other":
        rows[-1]["actual"][2] = False
    if change == "bad":
        rows[-1]["forecasts"]["recent"][1] = float("nan")
    if change == "moved":
        rows[-1]["region"] = "new"
    if change == "one":
        opts["references"] = ["flat"]
    if change == "extra":
        rows[-1]["forecasts"]["unlisted"] = [0] * 6
    if change == "unseen":
        del rows[-1]["forecasts"]["adaptive"]
        rows[1]["released"] = 28
    with pytest.raises(ValueError):
        decide(rows, **opts)


def test_only_endpoint_or_group_fails():
    rows = trial(2)
    for r in rows:
        r["forecasts"]["adaptive"] = [0] * 5 + [2.3]
    result = decide(rows)
    assert result["failed_against"] == ["recent"]
    assert "endpoint.gain" in result["comparisons"]["recent"]["reasons"]
    data = [r for r in trial(2) if r["origin"] > 0 or r["unit"] == "a"]
    q = decide(data, expected_keys=[(r["unit"], r["origin"]) for r in data])
    assert q["status"] == "RETAIN"
    assert q["comparisons"]["recent"]["results"]["path"]["min_delete_region"] is None
