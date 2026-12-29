"""Guard against sentence fragments, incorrect carry-over and silent narrowing."""

from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from intake import standalone
from match_tasks import brief


def check(q, **extra):
    return standalone(dict(text=q, **extra), breakdown=True)["tasks"][0]


def ids(t):
    return [v["card_id"] for v in t["comparison_order"]]


def test_source_claim_preserved_and_single_pair_distinguished():
    q = (
        "Every visitor is believed to have a different color tag. "
        "Develop and analyze a model to estimate the probability that this is true. "
        "Compare the odds of false identification by two labels."
    )
    a = check(q)
    plan = a["draft_work"]["tasks"]
    assert len(plan) == 2 and plan[0]["context_clauses"] == ["C001"]
    assert "stat-all-distinct" in plan[0]["method_review"]["candidates"]
    assert "stat-report-odds" in plan[1]["method_review"]["direct"]
    assert "stat-logit" not in ids(a) and "ml-svc" not in ids(a)
    assert not a["declared_facts"]
    assert all(
        z["condition"] == "CONDITIONAL"
        for z in plan[0]["method_review"]["supports"]
        if z["basis"] == "adjacent"
    )
    assert "stat-all-distinct" not in ids(
        check("Develop a model to estimate the probability that this is true.")
    )


def test_parallel_counters_and_benchmarks():
    text = (
        "Make a model to determine the optimal number of service desks. "
        "Explicitly consider the case of one service desk per incoming queue. "
        "Under what conditions is this more effective than the current practice?"
    )
    t = check(text)
    plan = t["draft_work"]["tasks"]
    assert len(plan) == 3
    assert plan[-1]["context_clauses"] == ["C002"] and plan[-1]["possible_upstream"] == ["D002"]
    assert "sim-station-chain" in plan[0]["method_review"]["direct"]
    assert "sim-station-chain" in plan[2]["method_review"]["candidates"]
    assert "sim-station-chain" not in plan[2]["method_review"]["direct"]
    assert "VERIFY_CONTEXT" in brief(standalone(text, breakdown=True))
    for mark in [
        dict(method_facts={"markov_queue": False}),
        dict(method_facts={"open_stages": False}),
        dict(excluded_methods=["sim-station-chain"]),
    ]:
        other = check(text, **mark)
        assert "sim-station-chain" not in ids(other)
        assert all(
            "sim-station-chain" not in z["method_review"]["candidates"]
            for z in other["draft_work"]["tasks"]
        )


def test_passive_brief_and_two_writing_parts():
    q = (
        "Your team has been asked to develop a model to choose annual grant amounts. "
        "This strategy should include a ranked list and an estimated return on investment for a charitable fund. "
        "The plan must be based on a defensible subset of two data sets. "
        "In addition to the required one-page summary, your report must include a letter to the director. "
        "The letter should be at most two pages."
    )
    a = check(q)
    plan = a["draft_work"]["tasks"]
    assert not ids(a) and a["work_review"] == "MIXED_REVIEW"
    assert [t["role"] for t in plan][-3:] == ["review", "communication", "communication"]
    assert "C005" in a["draft_work"]["constraints"]
    assert any("stat-benefit-account" in z["method_review"]["candidates"] for z in plan)
    assert all(not z["method_review"]["candidates"] for z in plan[-2:])
    assert check("Please include the required one-page summary.")["work_review"] == "COMMUNICATION"
    for item in plan:
        c = next(k for k in a["source"]["clauses"] if k["id"] == item["clause"])
        assert item["source_excerpt"] == c["text"][item["offset"] : item["stop"]]


def test_cross_page_and_disjoint_questions_have_no_context():
    for marker in ["\f", "\n2. "]:
        r = check(
            "A bank of service desks provides parallel queues."
            + marker
            + "Under what conditions is this more effective?"
        )
        assert not r["draft_work"]["tasks"][-1]["context_clauses"]
    a = check(
        "A service desk monitors four queues.\n\nDo not estimate the optimal number of service desks. Write a one-page summary."
    )
    assert not any(z["method_review"]["candidates"] for z in a["draft_work"]["tasks"])


@pytest.mark.parametrize(
    "output,card,fact",
    [
        ("population_distinctness", "stat-all-distinct", "iid_categories"),
        ("report_error_odds", "stat-report-odds", "report_process"),
        ("station_delay", "sim-station-chain", "open_stages"),
        ("conditional_program_return", "stat-benefit-account", "assigned_effect"),
        ("protected_allocation", "opt-protected-slots", "single_outage"),
        ("linked_source_audit", "stat-empirical-summary", "unique_link"),
    ],
)
def test_output_veto(output, card, fact):
    assert card in ids(check("Compute the requested quantity.", output_types=[output]))
    r = check("Compute the requested quantity.", output_types=[output], method_facts={fact: False})
    assert card not in ids(r)
    assert card not in r["output_review"][0]["candidates"]


@pytest.mark.parametrize(
    "q,cid",
    [
        ("求每一组至少一对同色的概率，已知独立抽样分布。", "stat-all-distinct"),
        ("比较阳性后报警是误报的赔率。", "stat-report-odds"),
        ("对三个串联排队环节计算共享服务台的平均等待。", "sim-station-chain"),
        ("估计奖学金项目每万元能让多少学生返校，报告公益回报。", "stat-benefit-account"),
        ("在等额批次中选择名额，最大化任一地区失效后的保留收益。", "opt-protected-slots"),
    ],
)
def test_bilingual_specific_routes(q, cid):
    assert cid in ids(check(q))[:3]


def test_generality_and_carried_restrictions():
    t = check(
        "Prioritize a review selection under a budget.",
        output_types=["review_priority"],
        method_facts={"one_resource": False},
    )
    assert "disc-knapsack" not in ids(t)
    a = check(
        "Estimate the waiting time for parallel queues. Compare two counters.",
        output_types=["station_delay"],
    )
    assert all(not r["method_review"]["candidates"] for r in a["draft_work"]["tasks"])
    r = check(
        "Estimate the charitable return for students at each school.",
        method_facts={"identification": False},
    )
    assert "stat-benefit-account" in ids(r) and any("归因" in s for s in r["gaps"])
    assert "stat-all-distinct" not in ids(
        check("No two adjacent jobs may overlap. Schedule every job.")
    )
