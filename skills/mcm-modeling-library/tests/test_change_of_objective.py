"""Change the final request while keeping other data on the page."""
import hashlib
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from intake import standalone
from output_guides import DIGEST
from request_context import joinable
from work_intent import _completed_output
from query_models import intent_signals
from delivery_type import score
from active_objective import fixed_contrast


def screen(text, **kwargs):
    row = standalone(dict(text=text, **kwargs), related=True, breakdown=True)["tasks"][0]
    assert row["request"] == text
    assert not row["declared_facts"] or kwargs.get("method_facts")
    for item in row["comparison_order"]:
        assert item["card_id"] not in row["excluded_methods"] and not item["failed"]
    if "operator_review" in row:
        p = row["operator_review"]
        assert p["card_id"] == row["comparison_order"][0]["card_id"]
        assert row["comparison_order"][0]["disposition"] == "CONDITIONAL"
        assert row["comparison_order"][0]["missing"]
        end = 0
        for part in p["fragments"]:
            assert end <= part["start"] and text[part["start"]:part["end"]] == part["text"]
            end = part["end"]
    return row


def order(r):
    return [item["card_id"] for item in r["comparison_order"]]


BASE = (
    "追踪同批新电池到首次永久退出。六节电池从启用日算起，第1、4天各一节因损坏退出，"
    "第2、5天各一节因主动交还退出，另两节在第3、6天仍在用时结束跟踪。"
    "这两种退出不可逆，停止观察与电池状态独立，没有并列事件。"
)
ALL = "把两种退出合并，求第5天仍在用的比例和每个退出前仍在观察的数量。"
ONE = "求到第5天因损坏而首先退出的累积概率，另一种先退出会使损坏事件不再可能。"
CHANGES = (
    "The last two changes in two aligned series are (2,3) and (1,2). The two levels each need one "
    "difference for stationarity. The preceding gap is 2. The short-run diagonal coefficients are "
    "0.2 and 0.4. The loading on the gap is (-0.4,0.3) and innovations have zero mean."
)
DIFF = (
    "For a calculation that uses just the stationary changes, write the joint one-lag recursion, "
    "check its stability and report the next forecast."
)
COST = (
    "预算为70元，可选两个渠道。每条线的开机费分别是1和3元，生产x吨还要付x²和2x²元，"
    "两条线均可连续调量，容量分别为6吨与5吨，要求总计送出4吨。"
)
PAID = "两条线都已预热，启动费已付，求新增开销最低的连续分配方案。"
SCORE = (
    "The locked scores and observed class labels are (0.7,1), (0.6,1), (0.7,0), (0.3,0). "
    "Each missed positive costs 4 and a false positive costs 2. Inspect at most two items."
)
AUC = (
    " On these data how often does a randomly chosen positive outrank a randomly chosen negative? "
    "Weight ties as half. Show all cross-class pairs."
)


@pytest.mark.parametrize("separator", ["", "\n", "\r\n"])
@pytest.mark.parametrize("setup,action,lead", [
    (BASE, ALL, "stat-risk-set"),
    (BASE, ONE, "stat-competing-incidence"),
    (COST, PAID, "opt-qp"),
    (CHANGES, DIFF, "ts-var"),
    (SCORE, AUC, "ml-preprocessing-validation"),
])
def test_one_task(setup, action, lead, separator):
    row = screen(setup + separator + action)
    assert row["work_review"] == "CANDIDATES" and order(row)[0] == lead


@pytest.mark.parametrize("separator", ["\n\n", "\n2. ", "\nPart 2: ", "\nD. ", "\f", "\r", "\n第3问 "])
def test_section_boundary(separator):
    q = CHANGES + separator + DIFF
    assert not joinable(q)
    assert "operator_review" not in screen(q)


@pytest.mark.parametrize("question,method", [
    (COST + PAID, "opt-qp"), (BASE + ALL, "stat-risk-set"),
    (CHANGES + "\n" + DIFF, "ts-var"), (SCORE + AUC, "ml-preprocessing-validation"),
])
def test_no_revival(question, method):
    row = screen(question, excluded_methods=[method])
    assert method not in order(row)
    assert not row.get("operator_review")


@pytest.mark.parametrize("text,role", [
    ("Can you verify whether the last row balances? The inventory sheet starts at 47, adds 14, removes 5 and closes at 55. Keep all original amounts.", "REUSE"),
    ("Our editor needs an audit of the error table, not another fit. It reports one mean over 10 units and one over 17. Are they matched?", "REUSE"),
    ("The existing review is based on two readings, one at t=0 and one at t=3. Assess just the claim “always positive” in the submitted note.", "REUSE"),
    ("附表有没有违反结算边界？金额不得小于零。已经打印的第五行是负2，第六行是8。请定位超差项。", "REUSE"),
    ("班次已完全定稿，早班从七点起，晚班从三点起。请把这些已定稿的条件串成两句自然的中文，保持原意，不加理由。", "COMMUNICATION"),
    ("An accepted schedule assigns 7 visits to Zone A and 8 to Zone B. Make an instruction card from the approved schedule. Preserve both counts.", "COMMUNICATION"),
])
def test_fixed_work(text, role):
    row = screen(text)
    assert row["work_review"] == role
    assert not row["comparison_order"]
    assert all(not v["method_review"].get("output_tests") for v in row["draft_work"]["tasks"])


@pytest.mark.parametrize("q", [
    "Please audit the inventory table, without changing it. Compute the least-cost allocation satisfying the new capacity of 40.",
    "附表有没有违反上限？每组最多有12人。请先检查，然后重新计算最优分配。",
    "Calculate a new forecast from the observations. Verify whether the last row balances.",
    "Given six numbers, verify whether this row balances and then predict the demand for tomorrow.",
    "Please confirm whether the last row balances. Then derive an optimal allocation of 8 machines.",
    "The original conclusion is fixed. Do not draft a card from the agreed ordering. Verify their sums.",
])
def test_fixed_review_cannot_cancel_other_work(q):
    assert not _completed_output(q, intent_signals(q), score(q))


@pytest.mark.parametrize("text,reject", [
    ("Compare the expected losses in four scenarios and recommend a feasible strategy to reduce losses.", "opt-miqp"),
    ("Determine when two vehicles on these paths are too close for the first time.", "mech-logistic-growth"),
    ("We have a sample of 10 log entries. Each unit is assigned to one of two possible orders. Give the smallest cost.", "opt-miqp"),
    ("只核对原方案，预测单位没有写清，既有报告能否说明当时的排队总时长？", "sim-finite-source"),
])
def test_required_quantities_survive_vocabulary_shift(text, reject):
    assert reject not in order(screen(text))


def test_change_model_for_nonseasonal_output():
    s = ("This series has no seasonal pattern. After one difference, each change equals 0.3 times "
         "the preceding change plus its innovation and 0.5 times the previous innovation. The last "
         "change is 2, last level 11 and last innovation 1. Forecast the next two levels.")
    r = screen(s)
    assert order(r)[0] == "ts-arima" and "ts-sarima" not in order(r)
    assert "ts-sarima" in r["target_conflicts"]
    assert "ts-arima" not in order(screen(s, method_facts={"ordered_history": False}))


def test_share_bounds_need_fixed_weights_and_denominators():
    text = ("对各组用固定构成，失联者一律回到各自分母。两组权重各半，在不限制失联结果的假设下，"
            "请算已观察组和对比组的差值最低和最高各是多少？")
    for item in ("固定构成", "各自分母", "失联", "最低和最高"):
        assert fixed_contrast("stat-standardized-bounds", text)
        assert not fixed_contrast("stat-standardized-bounds", text.replace(item, ""))


def test_request_checks_have_literal_witness_and_no_promotion():
    q = "Determine when two vehicles on these paths are too close for the first time."
    r = screen(q)
    tasks = r["draft_work"]["tasks"]
    case, = [u for t in tasks for u in t["method_review"].get("output_tests",[]) if u["test"] == "joint_event"]
    assert not case["confirmed"] and case["basis"] == "CHECK_ONLY"
    assert case["source_sha256"] == DIGEST == hashlib.sha256(
        (Path(__file__).resolve().parents[1] / "scripts/output_guides.py").read_bytes()
    ).hexdigest()
    assert case["countercheck"] and case["relation"] and case["requested"]
    assert not set(case["inspect"]).intersection(order(r))
    for part in case["fragments"]:
        assert part["text"] == tasks[0]["source_excerpt"][part["start"]:part["end"]]
    for text in ("Only check the existing statement “" + q + "” against the printed log.", "Example only. “" + q + "”"):
        assert not any(t["method_review"].get("output_tests") for t in screen(text)["draft_work"]["tasks"])
