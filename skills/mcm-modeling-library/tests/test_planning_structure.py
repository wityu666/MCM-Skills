"""Tiny independent planning examples and boundary counterexamples."""

from pathlib import Path
import sys
import pytest

LIB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIB / "scripts"))
from intake import standalone
from planning_structure import diagnose
from resource_plan import planning_task
from query_models import knowledge_gaps
from delivery_type import mixed_scope

Q = "Under a capacity limit of 25, choose which line to open. Pay a fixed charge of 4 plus a quadratic cost for the output. Meet a demand of 8."
S = "Choose a base shipment before demand is known. There are 3 scenarios with probabilities 0.2, 0.5 and 0.3. After demand is revealed, buy emergency supplies. Minimize expected cost."
R = "Choose routes for a fleet of 3 vehicles to visit each customer exactly once. Service windows run from 9 to 11 and the depot has a capacity limit of 12."
J = "Find a schedule of 4 jobs on 3 machines. Each job must follow the sequence in its file. Operations cannot overlap on the same machine. The objective is to minimize total duration by day 8."
C = "Choose a mix of staff at 3 stations. To minimize hourly cost, assign staff with different skills subject to a utilization cap of 0.8. The arrival rate is 24 per hour and throughput depends on the staff present."
A = "Choose which of 5 warehouses to open under a fixed charge of 8 per warehouse. Ship enough to meet a demand of 9. Minimize total cost."
B = "At cost 4 per trip, choose the number of vehicles for a fleet of 3 trucks. Cargo volume is 30. Each vehicle capacity is 10. Minimize cost."
P = "Choose execution modes for 7 project activities. Each activity has 2 modes. A predecessor finishes before its successor. The objective is to minimize total duration under a budget of 95."
W = "Choose amounts to minimize the weighted sum of cost and emissions. Both objectives have importance weights. Meet demand of 10 with 2 plants of capacity 8 each."
L = "Minimize total freight cost from 3 suppliers to 8 destinations. Supply limits are 21 per source, demand is 5 per customer. We ship divisible amounts."
CN = "如何安排3台设备加工4件工件？工序先后已给，同一设备上的工序不能重叠，每台工作时长为8小时，要求总完工时间最短。"
EXAMPLES = [
    (Q, "on_off_curvature", "opt-miqp"),
    (R, "route_and_clock", "opt-milp"),
    (J, "precedence_and_machine", "opt-milp"),
    (S, "before_and_after", "opt-stochastic"),
    (C, "integer_staff_load", "opt-milp"),
    (A, "facility_switch", "opt-milp"),
    (B, "fleet_and_load", "opt-milp"),
    (P, "mode_and_precedence", "opt-milp"),
    (W, "conflicting_objectives", "opt-multiobjective"),
    (L, "divisible_shipping", "opt-lp"),
    (CN, "precedence_and_machine", "opt-milp"),
]


@pytest.mark.parametrize("text,rule,card", EXAMPLES)
def test_independent_structure(text, rule, card):
    support = planning_task(text)
    assert support and support["reason"] == rule
    item = standalone(text, breakdown=True)["tasks"][0]
    top = item["comparison_order"][0]
    assert top["card_id"] == card and top["disposition"] == "CONDITIONAL" and top["missing"]
    assert item["work_review"] == "CANDIDATES" and item["declared_facts"] == {}
    fragments = support["fragments"]
    assert all(text[k["start"] : k["end"]] == k["text"] for k in fragments)
    assert all(k["end"] <= w["start"] for k, w in zip(fragments, fragments[1:]))
    assert {k["key"] for k in fragments} == {"relation", "objective", "scope"}
    assert planning_task(text + " Only translate this memo.") is None
    assert planning_task("Only check the submitted plan. " + text) is None
    assert planning_task(text + "\nPart 2. Find the change in policy.") is None


def test_incoming_letter_and_requested_letter():
    old = "Memo: allocation\n" + Q + "\nPlease confirm the result."
    items = standalone([dict(text=old), dict(text=Q + " Then write a memo for the sponsor.")])["tasks"]
    assert items[0]["work_review"] == "CANDIDATES"
    assert items[1]["work_review"] == "MIXED_REVIEW" and not items[1]["comparison_order"]
    assert not mixed_scope("Derive the formula and prepare for execution.")
    assert mixed_scope("Derive the formula and prepare a short letter.")


@pytest.mark.parametrize(
    "text,rule",
    [
        (W + " Emissions are capped. This is a single objective.", "conflicting_objectives"),
        (C + " The expected waiting time must be below 4 minutes.", "integer_staff_load"),
        (Q + " We have quadratic constraints.", "on_off_curvature"),
        (L + " Add a fixed charge per vehicle.", "divisible_shipping"),
        (Q + " Only calculate the continuous relaxation.", "on_off_curvature"),
        (R.replace("fleet", "pool").replace("vehicles", "advantageous offers"), "route_and_clock"),
        (R + " Do not use any model.", "route_and_clock"),
        (
            S.replace("before demand is known", "now").replace("base shipment", "quantity"),
            "before_and_after",
        ),
    ],
)
def test_operator_or_scope_can_veto_the_shortcut(text, rule):
    assert (planning_task(text) or {}).get("reason") != rule


def test_underdetermined_and_conflicting_declarations():
    for opts in [
        dict(method_facts={"quadratic_form": False}),
        dict(excluded_methods=["opt-miqp"]),
        dict(method_facts={"integer_decisions": False}),
    ]:
        g = standalone(dict(text=Q, **opts))["tasks"][0]
        assert not g.get("resource_review")
        assert "opt-miqp" not in [v["card_id"] for v in g["comparison_order"]]
    assert not diagnose("Model the problem.", 3)
    assert not planning_task("A single input is missing.")


def test_physical_homonyms():
    assert not knowledge_gaps("Economic impact of power transfer in a high voltage transmission line.")
    assert not knowledge_gaps("Heat exchanger upgrade. Check the corners of the budget region.")
    assert knowledge_gaps(
        "Investigate power transfer following a collision, a rebound and normal impulse."
    )
    assert knowledge_gaps("Obtain the temperature field near corners of a heat exchanger plate.")


def test_switch_domain_and_hint_conflicts():
    fixed = (
        "Allocate a fixed total among turbines with continuous output. The turbines are already running. "
        "Minimize the quadratic energy cost subject to linear constraints."
    )
    wanted = "Choose integer activations using MIQP to minimize operating cost under a budget."
    for q, cid in [(fixed, "opt-qp"), (wanted, "opt-miqp")]:
        v = standalone(q)["tasks"][0]
        assert v["comparison_order"][0]["card_id"] == cid
    assert not planning_task(
        "Pick capacities 3, 5 or 10. There is no fixed charge. Minimize quadratic cost of flow under linear constraints."
    )
    assert not planning_task(
        "The objective is to minimize total cost for 4 customers on 3 routes with 2 service windows, a depot and travel times. Assigning vehicles is unnecessary. Only review our plan."
    )
    for opts in [
        dict(output_types=["quadratic_activation_plan"], method_facts={"quadratic_form": False}),
        dict(output_types=["quadratic_activation_plan"], method_facts={"integer_decisions": False}),
    ]:
        v = standalone(dict(text=wanted, **opts))["tasks"][0]
        assert "opt-miqp" not in [w["card_id"] for w in v["comparison_order"]]


def test_same_context_different_operator():
    cases = [
        (J + " Then prepare a report with conclusions.", True),
        (J + " Then prepare for execution.", False),
        (R + " Then prepare a briefing to the board.", True),
    ]
    for q, mixed in cases:
        assert mixed_scope(q) == mixed
    assert planning_task("Memo: delivery\n" + R)["reason"] == "route_and_clock"
    assert not planning_task(
        "This would be advantageous for 12 customers with routes, service windows and a depot. Choose the earliest time between 3 and 7 at minimum cost."
    )


def test_only_continuous_relaxation_and_mixed_request():
    v = standalone(Q + " Only calculate the continuous relaxation.", breakdown=True)["tasks"][0]
    assert v["comparison_order"][0]["card_id"] == "opt-qp"
    assert not {"opt-miqp", "opt-milp"}.intersection(m["card_id"] for m in v["comparison_order"])
    assert not any(
        {"opt-miqp", "opt-milp"}.intersection(m["method_review"]["candidates"])
        for m in v["draft_work"]["tasks"]
    )
    z = standalone(Q + " Then write a short letter to the director.")["tasks"][0]
    assert z["work_review"] == "MIXED_REVIEW" and z["split_review"]
