"""The action, not the shape of a number in a table, controls the domain."""

from pathlib import Path
import sys

import pytest

LIB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIB / "scripts"))
from intake import standalone
from match_tasks import brief
import resource_plan as rp


MIX = """Subject: Monthly allocation
Choose our activity levels to maximize total contribution. At most 40 production hours are available and the spend limit is 81.
- Bronze uses 2 hours and costs 3 per unit. Each unit contributes 5 to the total.
- Green uses 4 hours and costs 7 per unit. Each unit contributes 8 to the total.
- Blue uses 6 hours and costs 9 per unit. Each unit contributes 10 to the total.
{domain}
Please confirm the resource usage for your recommendation."""
CN = "为使总利润最大化，请分配两个车间的原料用量，合计不得超过60吨，每吨原料分别产生5元和8元的利润，总工时为100小时，分别每吨耗时2和3小时。原料可分割，允许小数。"
POOL = (
    "Choose shipment amounts to minimize cost. Each liter through a common tank costs 3. "
    "Each of 2 sites needs at least 50 liters. The concentration in the intermediate pool "
    "and outgoing amounts are unknown. Establish a model of the quality and cost."
)


def row(text, **meta):
    return standalone(dict(text=text, **meta), breakdown=True)["tasks"][0]


@pytest.mark.parametrize(
    "domain,cid",
    [
        ("Whole batches are required.", "opt-milp"),
        ("Quantities do not need to be whole numbers.", "opt-lp"),
        ("Any fractional amount is allowed.", "opt-lp"),
        ("There are no integer variables. Quantities can be split.", "opt-lp"),
        ("Batches must be integers.", "opt-milp"),
        ("No fixed setup cost. No whole units required.", "opt-lp"),
        ("Each batch is divisible. There is a fixed setup cost for each operation used.", "opt-milp"),
        ("No fractional amounts allowed.", "opt-milp"),
        ("Partial batches are not allowed.", "opt-milp"),
        ("Half runs are allowed. All activity levels are continuous variables.", "opt-lp"),
        ("每种原料可分割，但两项互斥。", "opt-milp"),
        ("允许小数，不要求整数。", "opt-lp"),
        ("不允许拆分。", "opt-milp"),
    ],
)
def test_only_the_domain_changes(domain, cid):
    text = "  İ — " + MIX.format(domain=domain)
    item = row(text)
    assert item["work_review"] == "CANDIDATES" and item["declared_facts"] == {}
    first = item["comparison_order"][0]
    assert first["card_id"] == cid and first["missing"] and not first["failed"]
    assert first["disposition"] == "CONDITIONAL" and first["limited_to"] == "resource_domain"
    assert item["resource_review"]["check_signs"]
    assert item["resource_review"]["precedence"] == "provisional"
    assert len({v["card_id"] for v in item["comparison_order"]}) == len(item["comparison_order"])
    info = item["resource_review"]
    spans = info["fragments"]
    assert len(spans) >= 5 and all(u["end"] <= v["start"] for u, v in zip(spans, spans[1:]))
    for s in [*spans, info["domain"]]:
        assert 0 <= s["start"] < s["end"] <= len(text) and text[s["start"] : s["end"]] == s["text"]
    assert any(v["role"] == "decision" for v in item["draft_work"]["tasks"])


@pytest.mark.parametrize(
    "domain,expected",
    [
        ("The only goal is to audit this plan.", "REUSE"),
        ("Please check the final list only.", "REUSE"),
        ("Only check the proposed figures.", "REUSE"),
        ("Do not solve it.", "REUSE"),
        ("Already solved. Review only.", "REUSE"),
        ("Only translate this into Chinese.", "COMMUNICATION"),
        ("已确定，请仅翻译邮件。", "COMMUNICATION"),
        ("Whole units. Then write a memo on the allocation.", "MIXED_REVIEW"),
    ],
)
def test_review_and_mixed_scope(domain, expected):
    q = MIX.format(domain=domain)
    x = row(q)
    assert not rp.block_plan(q) and not rp._pick(q)
    assert x["work_review"] == expected and not x["comparison_order"]
    assert "resource_review" not in x
    if expected == "MIXED_REVIEW":
        assert x["split_review"]


@pytest.mark.parametrize(
    "meta",
    [
        dict(excluded_methods=["opt-milp"]),
        dict(kind="communication"),
        dict(kind="analysis"),
        dict(method_facts={"integer_decisions": False}),
        dict(method_facts={"linearizable": None}),
        dict(acceptance="Supply a cost breakdown."),
        dict(source_anchor="Q2, table 4"),
        dict(deliverables=["a plan"]),
        dict(structure="A binary choice in each row."),
        dict(output_types=["finite_assignment"]),
    ],
)
def test_no_override_of_structured_input(meta):
    v = row(MIX.format(domain="Whole batches are required."), **meta)
    assert "resource_review" not in v
    assert set(meta.get("excluded_methods", [])).isdisjoint(c["card_id"] for c in v["comparison_order"])


@pytest.mark.parametrize(
    "suffix",
    [
        "A second task is to simulate more demand.",
        "Expected profit depends on uncertain demand.",
        "Minimize waiting time with an arrival rate of 5 per hour.",
        "This is the linear relaxation for comparison only.",
        "Assume a quadratic cost for each of the three outputs.",
        "Use two competing objectives and compute a trade-off curve.",
        "The route to each customer has a hard time window.",
        "Do not use linear programming.",
        "\nQuestion 2. Estimate a trend.",
        "\fPart A. Estimate a trend.",
    ],
)
def test_data_from_different_goals_cannot_create_linear_evidence(suffix):
    q = MIX.format(domain="Whole units. " + suffix)
    assert not rp.block_plan(q) and not rp._pick(q)


def test_no_inference_from_interval_or_quoted_integer_data():
    q = MIX.format(domain="The activity levels are between 0 and 25. The example says “whole batches”.")
    note = rp.block_plan(q)
    assert note["ambiguous"] and not note["integrality_evidence"]
    assert not rp.block_plan(None) and not rp._pick("X" * 40001)
    assert not rp._pick("“" + CN + "”")


def test_chinese_measurement_and_pool_are_distinct():
    text = CN.replace("原料可分割，允许小数", "原料只允许整批，必须取整")
    cases = [CN, text, POOL]
    report = standalone([dict(text=q) for q in cases], breakdown=True, related=True)
    assert [m["comparison_order"][0]["card_id"] for m in report["tasks"]] == [
        "opt-lp",
        "opt-milp",
        "opt-nlp",
    ]
    assert "决策域待核" in brief(report)
    for m in report["tasks"]:
        assert m["comparison_order"][0]["disposition"] == "CONDITIONAL"
        assert m["resource_review"]["check"]
        assert m["declared_facts"] == {}


def test_missing_or_unsupported():
    assert not rp._pick("Please minimize cost under capacity limits.")
    assert not rp._pick("At the 4 locations there are 21 units and a maximum cost of 25.")
    assert not rp._pick(POOL + " A fixed cost applies if a site is used.")
    assert not rp._pick("The goal of the poster is to explain the plan.")
    assert not rp._pick(
        "See the example. “Choose whole units and minimize the cost under a budget of 30.”"
    )
