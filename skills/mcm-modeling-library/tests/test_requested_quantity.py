"""Test the mathematical target independently of a second situation in the text."""

from pathlib import Path
import hashlib
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from intake import standalone
from math_evidence import _witness
from requested_quantity import profiles, probe


def route(question, **fields):
    packet = standalone(dict(text=question, **fields), related=True, breakdown=True)
    row = packet["tasks"][0]
    if row.get("operator_review"):
        note = row["operator_review"]
        assert note["source_sha256"] == packet["requested_quantity_sha256"]
        assert row["work_review"] == "CANDIDATES"
        item = row["comparison_order"][0]
        assert note["card_id"] == item["card_id"]
        assert item["disposition"] == "CONDITIONAL" and item["missing"] and not item["failed"]
        assert note["card_id"] != note["previous_first"] and len(note["fragments"]) >= 2
        end = 0
        for part in note["fragments"]:
            assert part["start"] >= end and question[part["start"] : part["end"]] == part["text"]
            end = part["end"]
        if note["target"]:
            a, b = note["target"]
            assert any(s["start"] == a and s["end"] == b for s in note["fragments"])
    return row


def test_registry():
    import requested_quantity as q
    import json

    catalog = Path(q.__file__).parents[1] / "assets/catalog.json"
    assert q.DIGEST == hashlib.sha256(Path(q.__file__).read_bytes()).hexdigest()
    methods = {c["id"] for c in json.loads(catalog.read_text())["cards"]}
    assert {cid for cid, _ in profiles()} <= methods


BACKGROUND = (
    "Four bakeries can contribute to a fixed total volume continuously, up to their own capacity. "
    "They have an opening fee, a per-litre amount and a rate charged on litres squared. "
)
CHARGED = (
    BACKGROUND + "Which bakeries should open to minimize the total cost, paying all three charges?"
)
LINEAR = (
    BACKGROUND
    + "All bakeries are already open. We pay only the per-litre amount. Give the cheapest allocation."
)
SCORES = "We have old scores for 900 shipments, their verified labels, error costs and a limit of 30 review slots. "
CUTOFF = (
    SCORES
    + "Select the cutoff with lowest cost that never exceeds the limit, then check later shipments."
)
PROBS = (
    SCORES
    + "Estimate a nondecreasing conversion from the scores to the probability of a true claim on a new day."
)
TEMP = (
    "A uniform rod with known diffusivity is insulated on its sides and fixed at both ends. "
    "After reaching equilibrium with internal heat generation, its source is turned off. "
)
STEADY = TEMP + "Find the hottest point and the maximum temperature just before the switch."
EVOLVE = TEMP + "Use the initial temperature profile to estimate the temperature 30 seconds later."


@pytest.mark.parametrize(
    "a,b,an,bn",
    [
        (CHARGED, LINEAR, "opt-miqp", "opt-lp"),
        (CUTOFF, PROBS, "stat-capacity-cutoff", "ml-probability-calibration"),
        (STEADY, EVOLVE, "mech-steady-bar", "mech-heat-diffusion-cn"),
    ],
)
def test_one_inventory_different_questions(a, b, an, bn):
    assert route(a)["comparison_order"][0]["card_id"] == an
    assert route(b)["comparison_order"][0]["card_id"] == bn


def test_literals_never_authorize():
    assert probe("Write this down. “" + CUTOFF + "”", _witness, lambda *_: True) is None
    assert probe("Do not use the old model. " + CHARGED, _witness, lambda *_: True) is None
    for a, cid, fact in [
        (LINEAR, "opt-lp", "linearizable"),
        (PROBS, "ml-probability-calibration", "calibration_pairs"),
        (CHARGED, "opt-miqp", "integer_decisions"),
    ]:
        for meta in [dict(method_facts={fact: False}), dict(excluded_methods=[cid])]:
            row = route(a, **meta)
            assert not row.get("operator_review")
            assert cid not in [x["card_id"] for x in row["comparison_order"]]
        for cfg in ({"structure": "Review this formulation."}, {"kind": "model"}):
            assert "operator_review" not in route(a, **cfg)
    z = route("请只把已给的符号和量纲排成两列术语表，按原样保留单位。")
    assert not z["comparison_order"] and z["work_review"] == "COMMUNICATION"


def test_preexisting_answer_and_new_calculation_are_distinct():
    z = route(
        "The supplier claims the number in the existing table is conclusive. Is that reasoning sufficient?"
    )
    assert z["work_review"] == "REUSE" and not z["comparison_order"]
    r = route(
        "装置的读数为参数与位置的乘积。请判断能否用两个已知位置算出这个参数，再算一遍给定观测。"
    )
    assert r["work_review"] not in ("REUSE", "COMMUNICATION")
