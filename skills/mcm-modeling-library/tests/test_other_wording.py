"""Exercise mathematical output, override rules and direct evidence with no external files."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from intake import standalone
from math_evidence import BROAD, RULES, SPECIFIC, observe
from query_models import route_index


def one(text, **attrs):
    return standalone({"text": text, **attrs}, breakdown=True, related=True)["tasks"][0]


def order(row):
    return [c["card_id"] for c in row["comparison_order"]]


def test_self_contained_relations():
    cards = {c["id"] for c in json.loads((ROOT / "assets/catalog.json").read_bytes())["cards"]}
    f = route_index()["facts"]
    assert BROAD and SPECIFIC and RULES == SPECIFIC + BROAD
    for key, keys, groups in BROAD:
        assert key in cards and set(keys) <= f.keys() and 3 <= len(groups) <= 8
        assert all(not g.search("") for g in groups)


CHECKS = [
    "Both inspectors submitted their totals. Check whether the stated subtotal is correct without altering the agreed plan.",
    "The treasurer's worksheet assigns P and R to the same hour. Inspect it for violations and leave everyone in their current slot.",
    "Cross-check the published graph against the period ledger, listing inconsistent units and missing entries.",
    "Check whether the committee's printed schedule is valid. No replacement timetable is needed.",
    "An invoice bills 324 for 8 boxes at 39 apiece. Identify the arithmetic mistake, if any.",
    "报表把未通过率从四分之一改为两成，正文称下降5%。逐项复核原稿有无单位错误。",
    "请核查排定的次序是否违反最晚开始时间，其他内容原样保留。",
    "收到的发票写着两项折扣。请对照收据，找出总额是否有误。",
    "只复算已列出的两个率，给出勘误清单。",
]
WRITING = [
    "The conclusion is settled. Recast it in two sentences for residents, retaining every figure.",
    "Turn the supplied finding into a notice for visitors. Keep the facts unchanged.",
    "已批准的关闭日期、替代路线与负责人都附在原稿里，请转述为给居民的两句提示，不要加新建议。",
]


@pytest.mark.parametrize(
    "text,role", [(q, "REUSE") for q in CHECKS] + [(q, "COMMUNICATION") for q in WRITING]
)
def test_carrying_existing_values(text, role):
    r = one(text)
    assert r["work_review"] == role and not order(r) and not r.get("math_evidence")


@pytest.mark.parametrize(
    "text",
    [
        "Audit the draft schedule and then optimize staffing next month.",
        "Inspect the ledger for violations and also estimate next month's costs.",
        "请检查原来的报价表是否正确，另请预测明年价格。",
        "Compare predicted and reported values, then estimate the slope for a new site.",
    ],
)
def test_fresh_request_is_not_signed_off_as_carryover(text):
    assert one(text)["work_review"] not in ("COMMUNICATION", "REUSE")


LINK = "Lengths along the connected lines must be paid only once. Which roads should we build at the lowest overall cost so every village can be reached?"
TIME = "一只传感器被追踪到首次失灵，尚正常的在独立的试验截止日停止观察。怎样估计使用满一年仍工作的比例？"
EVENTS = "Before the first application, each account is unflagged. Both an upgrade and a closure end observation and prevent the other outcome. What proportion first close by day thirty given independent censoring?"
EQUILIBRIUM = "Each player first sees the opponent's payoff table. Identify the combination where neither can improve their payoff by changing their own move."
BAG = "Every item has a separate value and volume. What subset of whole items should we take for the most profit without exceeding the available space?"
CASES = [
    (LINK, "disc-mst", "vertex_network"),
    (TIME, "stat-risk-set", "independent_censor"),
    (EVENTS, "stat-competing-incidence", "absorbing_events"),
    (EQUILIBRIUM, "game-nash", "payoff_law"),
    (BAG, "disc-knapsack", "one_resource"),
]


@pytest.mark.parametrize("question,cid,fact", CASES)
def test_first_choice_is_grounded(question, cid, fact):
    r = one(question)
    assert order(r)[0] == cid and len(set(order(r))) == len(order(r))
    assert r["comparison_order"][0]["disposition"] == "CONDITIONAL"
    assert r["declared_facts"] == {}
    proof = next(d for d in r["math_evidence"] if d["card_id"] == cid)
    assert fact in proof["conditions"]
    stop = 0
    for p in proof["fragments"]:
        assert p["start"] >= stop and question[p["start"] : p["end"]] == p["text"]
        stop = p["end"]
    assert len(proof["fragments"]) >= 3 and proof["relation"] and proof["countercheck"]


@pytest.mark.parametrize("question,cid,fact", CASES)
def test_new_cues_cannot_bypass_prohibitions(question, cid, fact):
    for r in [one(question, excluded_methods=[cid]), one(question, method_facts={fact: False})]:
        assert cid not in order(r)
        assert not any(e["card_id"] == cid for e in r.get("math_evidence", []))


def test_partial_keeps_unconfirmed_group():
    q = "A new alloy conducts electricity. Both ends are fixed at different temperatures. How can we find the hottest point and verify conservation of heat?"
    r = one(q)
    e = next(z for z in r["math_evidence"] if z["card_id"] == "mech-steady-bar")
    c = next(z for z in r["comparison_order"] if z["card_id"] == e["card_id"])
    assert c["disposition"] == "CONDITIONAL" and c["limited_to"] == "partial_relation"
    support = e["support"]
    row = BROAD[support["alternate_row"] - 1]
    assert row[0] == c["card_id"] and not row[2][support["missing_group"] - 1].search(q)
    assert support["required_groups"] == len(row[2]) == len(e["fragments"]) + 1
    assert e["card_id"] not in order(one(q, method_facts={"bar_segments": False}))


@pytest.mark.parametrize("wording", ["无放回", "不放回", "层内不重复"])
def test_unrepeated_survey_cannot_be_a_collision(wording):
    q = (
        "一份分层抽样调查独立进行。各层等概率"
        + wording
        + "抽样，给出全部编号。求总体出现缺陷的比例与标准误。"
    )
    assert not {"stat-all-distinct", "stat-bootstrap"} & set(order(one(q)))


def test_flip_in_required_solution():
    r = one(EQUILIBRIUM)
    assert "game-stackelberg" not in order(r)
    seq = one(
        "The planner announces a price before the buyer sees it and chooses a product. Which price maximizes the planner's profit under that response?"
    )
    assert order(seq)[0] == "game-stackelberg"
    assert "stat-competing-incidence" not in order(one(TIME))
    assert order(one(EVENTS))[0] == "stat-competing-incidence"


def test_markers_prevent_cross_question_fusion():
    source = "1. Every item has a separate value and volume.\n2. What whole subset should we take?"
    assert "disc-knapsack" not in observe(source, rules=BROAD)
    assert not any(x.get("limited_to") == "alternative_relation" for x in one(source)["comparison_order"])


def test_same_evidence_after_renumbering():
    a = [dict(id=f"q{j}", text=s) for j, s in enumerate((LINK, TIME, BAG))]
    b = [dict(id=f"x{k+30}", text=v["text"]) for k, v in enumerate(reversed(a))]
    key = lambda vals: {
        r["request"]: (order(r), r["work_review"], r.get("math_evidence"))
        for r in standalone(vals)["tasks"]
    }
    assert key(a) == key(b)


def test_later_resampling_request_is_preserved():
    from query_models import match_routes

    text = "各层均不重复抽样，估计总体比例的标准误。"

    def routes(t):
        return {r["id"] for r, matched in match_routes(t)}

    assert "sample-replay" not in routes(text)
    assert "sample-replay" in routes(text + "另对企业整群做重复抽样，比较区间。")
    assert "sample-replay" in routes(text + "另按整组有放回重抽样，比较均值。")


@pytest.mark.parametrize(
    "question,expected",
    [
        ("只把已经核准的表格变成给司机读的两句提醒，数字和口径保持不变。", "COMMUNICATION"),
        ("主管拿到签好的清单，只要查一下已勾的项目是否满足额度，不要重新选择。", "REUSE"),
        (
            "Compare the two adopted schedules without changing either. Which already published entry violates the labour agreement?",
            "REUSE",
        ),
        ("原报告已写成六小时。只判断这句话是否符合原始记录和约定。", "REUSE"),
        ("把批准的结果写成一句操作提示，无需计算或核对。", "COMMUNICATION"),
        ("请核对草稿是否符合要求，无需再估算未来增长。", "REUSE"),
    ],
)
def test_scope_of_writing_and_checking(question, expected):
    r = one(question)
    assert r["work_review"] == expected and not order(r)


def test_check_followed_by_new_work():
    q = "请核对草稿是否符合要求，再估计明年的通勤人次。"
    assert one(q)["work_review"] not in {"REUSE", "COMMUNICATION"}


@pytest.mark.parametrize(
    "question,first,mode",
    [
        (
            "Which course should students be assigned, given the scores in a square matrix? Select one entry in each row and one entry in each column so that their sum is largest.",
            "disc-matching",
            "none",
        ),
        (
            "Every machine can be turned on for a fixed opening fee, and cost per unit is constant up to the capacity. Find the cheapest production plan to meet demand.",
            "opt-milp",
            "none",
        ),
        (
            "在独立截止时随访结束，仍未出现故障的对象只知道其下限。按各失效时间估计存活概率。",
            "stat-risk-set",
            "retrospective",
        ),
        (
            "给定各节点的温度和热扩散系数，端点固定。根据给出的平均差分格式推进一步，各内点温度是多少？",
            "mech-heat-diffusion-cn",
            "mechanism",
        ),
        (
            "On a ring of identical lamps each lamp turns on when both neighbours were on at the preceding tick. Advance all cells simultaneously. What is visible after ten steps?",
            "sim-cellular",
            "mechanism",
        ),
    ],
)
def test_operands_override_an_incidental_dimension(question, first, mode):
    r = one(question)
    assert order(r)[0] == first and r["forecast_mode"] == mode


def test_absence_of_competition_is_not_absorption_by_a_second_outcome():
    q = "Give the probability of continued operation by day 5, with exact failure times and follow-up ending independently. No other event prevents failure."
    assert "stat-competing-incidence" not in order(one(q))


def test_penalizing_adjacent_differences_is_not_interpolation():
    q = "已知读数，反推相邻的未知量，目标是读数误差的平方和再加上未知量差的平方和。什么值使这项代价最小？"
    r = one(q)
    assert order(r)[0] in {"inverse-tikhonov", "opt-qp"}
    assert "num-piecewise-linear" not in order(r)


def test_release_and_not_just_event_time():
    q = "只能比较在预测时已发布的序列。如何取共同起点，给出沿用前两期和前一期的两种办法在历史记录上的绝对误差？"
    r = one(q)
    assert "ts-paired-lags" in order(r)[:3] and r["forecast_mode"] == "retrospective"
    assert "ts-paired-lags" not in order(one(q, method_facts={"forecast_clock": False}))
