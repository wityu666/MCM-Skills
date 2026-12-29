"""Run paired meaning changes, not topic-name lookups."""

from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from intake import standalone


def screen(q, **kwargs):
    return standalone(dict(text=q, **kwargs), breakdown=True, related=True)["tasks"][0]


def order(d):
    return [k["card_id"] for k in d["comparison_order"]]


@pytest.mark.parametrize(
    "text,yes,no",
    [
        (
            "A motor moves with steady drift and independent Gaussian noise with variance proportional to elapsed time. What is the chance of crossing a mark?",
            "sim-brownian",
            None,
        ),
        (
            "Starting at a given altitude, a stage falls in air with drag proportional to speed squared. Find its speed on reaching the ground.",
            "mech-ode-ivp",
            None,
        ),
        (
            "Each operating mode has a distribution of observations and known transition probabilities. Which single sequence of states best explains the readings?",
            "ml-hmm",
            "ctrl-kalman-linear",
        ),
        (
            "A series of hourly residuals has periods of volatility. Use past errors and their magnitude to forecast the conditional standard deviation.",
            "ts-garch",
            None,
        ),
        (
            "A line receives continuous inflow with known supply rate and throughput. Find the longest interval with a waiting amount above the threshold.",
            "sim-fluid-wait",
            "mech-logistic-growth",
        ),
        (
            "Arrange an acceptable pairing with separate tutors to maximize total quality.",
            "disc-matching",
            None,
        ),
        (
            "Each alternative has a cost in every scenario. Minimize the worst extra cost over the cheapest feasible choice in that scenario.",
            "opt-minimax-regret",
            None,
        ),
        (
            "Estimate a total volume from flow readings assuming linear change at a constant rate between records, with a straight line in each interval.",
            "num-quadrature",
            None,
        ),
        (
            "对各区进行等机会抽取，区内不放回不重复抽取。全部抽样后估计不同层的建设比例。",
            None,
            "stat-all-distinct",
        ),
        (
            "An item is turned away when all parallel servers and all waiting places are occupied. Estimate the long-run loss fraction.",
            None,
            "sim-station-chain",
        ),
        (
            "两条曲线一条连续递增而另一条递减，两端差值符号相反，求交点并把误差控制在每小时二十升。",
            "num-bisection",
            "ts-calendar-paths",
        ),
        ("图表轴是标准化变量的线性组合，坐标轴彼此垂直。尽量让投影保留样本方差。", "eval-pca", None),
        ("比较并列等级评分的单调关系强弱。", "stat-correlation", None),
        ("每人多次测试，个体斜率各自不同，小组可从全体借用信息。", "stat-mixed-effects", None),
        (
            "每期状态和可选动作、转移概率、奖励和长期折现收益已知，决定采取什么措施以使回报最大。",
            "sim-mdp",
            None,
        ),
    ],
)
def test_intake(text, yes, no):
    r = screen(text)
    if yes:
        assert yes in order(r)[:3], order(r)
        assert yes not in order(screen(text, excluded_methods=[yes]))
    if no:
        assert no not in order(r)
    assert r["declared_facts"] == {}


@pytest.mark.parametrize(
    "q",
    [
        "The archived sheet contains the totals. Check the caption for discrepancies against that sheet.",
        "Compare the approved lists and identify any missing or repeated entries without changing them.",
        "请核对归档表格与配图标题是否一致，只标出错项。",
    ],
)
def test_reconcile_supplied_material(q):
    z = screen(q)
    assert z["work_review"] == "REUSE" and not order(z)
    assert not any(a["method_review"]["candidates"] for a in z["draft_work"]["tasks"])


def test_cannot_treat_every_document_as_audit():
    a = screen(
        "Write a caption based on the approved table. Include a clear explanation of the discrepancy."
    )
    assert a["work_review"] == "COMMUNICATION" and not order(a)
    r = screen(
        "Estimate future demand using a time series of monthly sales. Check the archived table for errors."
    )
    assert r["work_review"] != "REUSE"


def test_explicit_card_veto_in_related_material():
    r = screen(
        "Find ten items of highest total value for a knapsack with limited weight. Each is indivisible.",
        method_facts=dict(one_resource=False),
    )
    assert "disc-knapsack" not in order(r)
    assert "disc-knapsack" not in [z["card_id"] for z in r["related_questions"]]
