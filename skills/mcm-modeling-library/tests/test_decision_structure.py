"""Controlled changes to the objective, the quantifier, the role and the roster."""

from pathlib import Path
import sys
import json
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from intake import standalone
from decision_structure import discover, body_scope, DIGEST
from match_tasks import brief

links = "\nU,V\nA,B\nB,C\nC,A\nD,E\nE,A"
tablets = "\nBundle,charge,members\nX1,8,A B\nX2,5,B C\nX3,4,D A\nX4,7,B E"
shared = "Select from the listed bundles. Each bundle has its own cost and a list of members. "
CASES = [
    (
        "partition",
        shared
        + "Each member must be covered exactly once. Minimize total cost. Give the selected indices."
        + tablets,
    ),
    (
        "conflict_free",
        shared
        + "Each member may be covered at most once. Maximize the number of selected bundles. Give the selected indices."
        + tablets,
    ),
    (
        "set_cover",
        shared
        + "Each member must be covered at least once. Minimize total cost. Give the selected indices."
        + tablets,
    ),
    (
        "budget_coverage",
        shared
        + "Pick at most 2 bundles. Maximize the number of distinct members covered by the union. Count each person only once."
        + tablets,
    ),
    (
        "link_cover",
        "Choose the fewest vertices in this graph. Each given edge must have at least one endpoint selected. Return a set of identifiers."
        + links,
    ),
    (
        "domination",
        "Choose the fewest vertices in this graph. Each vertex must be selected itself or be adjacent to a selected neighbor. No vertex may be omitted."
        + links,
    ),
    (
        "labeling",
        "Assign a color to every vertex. Adjacent vertices must have different colors. Minimize the number of distinct labels used on this graph."
        + links,
    ),
    (
        "shared_partition",
        "Split every vertex into one of two groups. Count edges whose endpoints are on opposite sides. Maximize the number of such pairs."
        + links,
    ),
    (
        "complete_subgraph",
        "Select the largest possible group of vertices so every pair must be connected by a listed edge. Each chosen vertex must be linked to every other member of the group."
        + links,
    ),
    (
        "conflict_free",
        "Select the largest possible group of vertices with no adjacent pair. For each edge the two vertices cannot both be chosen. Maximize the number of selected vertices."
        + links,
    ),
    (
        "distance_sum",
        "Choose exactly 3 vertices for maximum diversity. Maximize the sum of pairwise distances between all selected pairs."
        + links,
    ),
    (
        "permutation",
        "Order the vertices in a single row. Each vertex appears exactly once. At every gap count the number of links crossing it. Minimize the largest count."
        + links,
    ),
    (
        "pair_payoff",
        "Choose a subset of individual articles with maximum total profit under a single weight limit. Each article has a base value. Add a bonus when both members of a pair are selected together."
        + tablets,
    ),
    (
        "weighted_selection",
        "Choose a subset of individual articles with maximum total profit under a single weight limit. Each article has a base value. Every article may be taken only once."
        + tablets,
    ),
    (
        "tree_design",
        "Choose the connections needed to link all required terminals into a connected network. Optional vertices are allowed. Minimize total length of the chosen edges."
        + tablets,
    ),
    (
        "tour",
        "Choose the route from a depot to visit every customer exactly once and return to the depot. Minimize total travel distance. Start at time 0."
        + tablets,
    ),
    (
        "arrival_sum",
        "Choose the route from a depot to visit every customer exactly once and return to the depot. Minimize the sum of arrival times at customer stops. Start at time 0."
        + tablets,
    ),
    (
        "tardiness",
        "Schedule each job exactly once on 2 identical machines. Each job has a due date and a fixed duration. Minimize the worst lateness measured as finish after its deadline."
        + tablets,
    ),
    (
        "workshop",
        "Schedule each job exactly once on 2 identical machines. Each job has a fixed duration. Minimize the finish time of the last job, with no operations overlapping on one machine."
        + tablets,
    ),
    (
        "resource_schedule",
        "Choose the start times of all tasks, respecting every predecessor and duration. At each time the resources in use must not exceed capacity. Minimize project finish time."
        + tablets,
    ),
    (
        "partition",
        "下面给定若干候选组。选择若干组使每个对象恰好一次被覆盖，不能重复，不能漏掉任何一个指定对象。按入选组的费用求和，目标是找到总费用最少的方案。请列出选择的各组编号。"
        + tablets,
    ),
    (
        "conflict_free",
        "下面给定若干候选组。选择若干组，每个对象最多一次，同一对象不能同时分给两个组，允许漏掉部分对象。按入选组的数量计分，目标是同时选出的组数最多。请列出选择的各组编号。"
        + tablets,
    ),
    (
        "set_cover",
        "下面给定若干候选组。选择若干组使每个对象至少一次被覆盖，可以重复，不能漏掉任何一个指定对象。按入选组的费用求和，目标是找到总费用最少的方案。请列出选择的各组编号。"
        + tablets,
    ),
    (
        "labeling",
        "单位之间若共享某条线路就有冲突，所有冲突已在下面列出。给每个单位指定一个编号，相邻的两个单位必须取不同的编号，其余允许同一编号。目标是使用的编号种数最少，给出一套可执行的分配。"
        + links,
    ),
]


@pytest.mark.parametrize("expected,text", CASES)
def test_relation_evidence(expected, text):
    report = standalone(dict(text=text))
    item = report["tasks"][0]
    z = item["decision_structure"]
    assert z["name"] == expected and z["test"] and z["formulation"]
    assert z["source_sha256"] == report["decision_structure_sha256"] == DIGEST
    assert item["work_review"] == "CANDIDATES"
    head = item["comparison_order"][0]
    assert head["card_id"] == z["card_id"] and head["disposition"] == "CONDITIONAL"
    assert head["missing"] and not head["failed"] and z["conditions"]
    assert len({c["card_id"] for c in item["comparison_order"]}) == len(item["comparison_order"])
    assert set(a["key"] for a in z["fragments"]) == {"relation", "action", "target"}
    assert len(z["fragments"]) >= 5
    pos = 0
    for sig in z["fragments"]:
        assert sig["start"] >= pos and text[sig["start"] : sig["end"]] == sig["text"]
        pos = sig["end"]
    assert "按离散约束优先核验" in brief(report)


def task(raw, **kwargs):
    return standalone(dict(text=raw, **kwargs), related=True, breakdown=True)["tasks"][0]


@pytest.mark.parametrize(
    "cue,review",
    [
        ("Check whether the given solution is feasible. Do not solve again.", "REUSE"),
        ("Only audit the approved schedule.", "REUSE"),
        ("Translate the list into Chinese.", "COMMUNICATION"),
        ("仅复核已有方案，不允许重新计算。", "REUSE"),
        ("Only summarize the selected bundles. No new calculations.", "COMMUNICATION"),
        ("Please verify this plan.", "REUSE"),
        ("Write a memo for the board.", "MIXED_REVIEW"),
    ],
)
def test_roster_instruction(cue, review):
    row = task(CASES[0][1] + "\n" + cue)
    assert "decision_structure" not in row and row["work_review"] == review
    if review != "MIXED_REVIEW":
        assert not row["comparison_order"]
        assert not any(q["method_review"]["candidates"] for q in row["draft_work"]["tasks"])


@pytest.mark.parametrize(
    "cue",
    [
        "Do not use integer programming.",
        "Without MILP, please.",
        "不得使用整数规划。",
        "Do not use mixed-integer linear programming.",
        "No MILP allowed.",
        "Avoid integer optimization.",
        "Do not use MILP for this assignment.",
    ],
)
def test_veto_after_answer_format(cue):
    raw = CASES[1][1] + '\nReturn answers in this JSON format.\n{"bundles": []}\n' + cue
    row = task(raw)
    assert "opt-milp" in row["excluded_methods"]
    assert not any(i["card_id"] == "opt-milp" for i in row["comparison_order"])
    assert not any("opt-milp" in q["method_review"]["candidates"] for q in row["draft_work"]["tasks"])
    assert not row.get("decision_structure")


@pytest.mark.parametrize("cue", ["No MILP is required.", "No MILP is forbidden.", "整数规划不被禁止。"])
def test_no_false_prohibition(cue):
    assert "opt-milp" not in task(CASES[1][1] + "\n" + cue)["excluded_methods"]


def test_bound_facts_and_untrusted_roster():
    raw = CASES[0][1]
    for extra in [dict(method_facts={"integer_decisions": False}), dict(excluded_methods=["opt-milp"])]:
        row = task(raw, **extra)
        assert "decision_structure" not in row
        assert "opt-milp" not in [v["card_id"] for v in row["comparison_order"]]
    original = task(raw)
    layout = '\nReturn the result in this simple JSON layout.\n{"bundles": [1, 2]}'
    row = task(raw + layout)
    assert row["request"] == raw + layout
    assert row["layout_review"]["start"] == len(raw)
    assert row["layout_review"]["end"] == len(raw + layout)
    assert row["decision_structure"] == original["decision_structure"]
    assert body_scope(raw + '\nUse JSON as input below.\n{"totals":[1,2]}') != raw
    for s in [
        "Also explain why the solution is optimal.",
        "Write a memo.",
        "Use continuous variables only.",
        "另请证明可行性。",
    ]:
        q = raw + layout + "\n" + s
        assert body_scope(q) == q
    assert not discover(raw + "\nThis is an existing solution. Only verify the given schedule.")
    assert not discover(raw + "\nA continuous relaxation is required.")
    assert not discover(raw + "\nEach item can be purchased in any quantity.")
    assert not discover('Translate the following quote only.\n"' + raw.replace("\n", " ") + '"')
    assert not discover("Select a plan.\n" + tablets)
    assert not discover(raw + "\nQuestion 2: Calculate the forecast.")
    assert not discover(raw.split("\n")[0])
    assert not discover(raw * 800)
    assert not discover(None)


def test_no_evidence_from_machine_fields():
    z = CASES[0][1].split("\n")[0]
    body = json.dumps([dict(oid=a, members=[a, "V7"]) for a in ("B2", "D3", "F4", "G5")], indent=2)
    note = discover(z + "\n" + body)
    assert note["name"] == "partition"
    assert max(k["end"] for k in note["fragments"]) <= len(z)
    cited = json.dumps(
        [dict(other="Choose a maximum of 9 out of 12 items to fill the budget.", n=i) for i in range(4)],
        indent=2,
    )
    assert not discover("Supporting records for a licensing discussion.\n" + cited)
    assert not discover(
        "\n".join(["Assess the situation.", '{"output":"minimum total","method":"A"}'] * 10)
    )
    assert not discover("A new plan with prices is below.\n" + body)


def test_review_line_followed_by_optimization_not_only_review():
    from decision_structure import roster_role

    assert not roster_role(
        CASES[2][1] + "\nPlease review the materials. Our plan is to maximize total profit under budget."
    )
    assert not discover(
        "Choose the highest total value among items under budget 30. Weights, sizes and costs appear in the table. Pick a subset of objects. Items are available in any quantity."
        + tablets
    )
    assert not discover(
        "Choose a subset of items under a budget. Total weight must be below 15 while the sum of costs is below 20. Maximize total value. Each can be taken once."
        + tablets
    )


def test_roster_calls_are_independent():
    q = CASES[0][1]
    z = discover(q)
    z["fragments"][0]["text"] = "changed"
    assert discover(q)["fragments"][0]["text"] != "changed"
    assert discover(q.replace("X1", "Z9"))["name"] == "partition"
    assert not discover(q + "\nOnly check our submitted plan.")
    assert not discover(q.replace("\n", " "))
    assert not discover(q + "\nWithout using integer programming, find the best solution.")
