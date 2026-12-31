"""Different requested quantities on shared facts. No retrieval or filenames used as votes."""

from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from intake import standalone
from requested_quantity import probe
from math_evidence import _witness


def view(q, **kw):
    return standalone(dict(text=q, **kw), related=True, breakdown=True)["tasks"][0]


def first(r):
    return next((x["card_id"] for x in r["comparison_order"]), None)


def test_control_cost_and_request_for_review_are_separate():
    shell = (
        "At each tick actuator input changes a measured error. Each step incurs the "
        "squared error and a squared command cost. Over an infinite horizon with no discount, "
    )
    q = shell + "find the optimal feedback gain and give the first command for an initial error of 12."
    assert first(view(q)) == "ctrl-lqr-discrete"
    v = view(
        "The signed-off plan for a 6-hour shift has two workers scheduled at 09:00 and 10:00. "
        "Could you audit the sheet and identify any conflicting intervals? Leave the plan intact."
    )
    assert v["work_review"] == "REUSE" and not first(v)


def test_input_terms_do_not_convert_a_spoken_line_into_a_model():
    q = (
        "The label says “Calculate a 25-year forecast of the count using the last two readings.” "
        "Make it sound natural when spoken aloud. Keep all the facts."
    )
    r = view(q)
    assert r["work_review"] == "COMMUNICATION" and not first(r)
    assert not any(t["method_review"]["candidates"] for t in r["draft_work"]["tasks"])


@pytest.mark.parametrize(
    "s,expected",
    [
        (
            "Estimate the standard error of the sample mean. Draw records with replacement from the observed sample, comparing the averages over repeated draws.",
            "stat-bootstrap",
        ),
        (
            "Two effects are observed in four groups. Each observation has a shared random intercept of variance 3 plus independent errors of variance 2. Find the correlation within the same group.",
            "stat-mixed-effects",
        ),
        (
            "For a positive and negative example compare the two scores. Award half credit on ties. What is the mean score over independent pairs?",
            "ml-preprocessing-validation",
        ),
        (
            "按给出的误报数和漏报数计算综合分，用查准率和另一比例的调和平均。每个分母分别写明。",
            "ml-preprocessing-validation",
        ),
        (
            "Only one clerk serves customers. Interarrival and service times are independent exponentials and the waiting space is unlimited. Find the average waiting time in steady operation.",
            "sim-mm1",
        ),
        (
            "Three power converters have a total capacity of 40. Which ones to activate depends on a fixed fee and a squared rate term; continuous production quantities can vary. Find the cheapest allocation.",
            "opt-miqp",
        ),
        (
            "Estimate how long an arriving vehicle spends in line. There is one single clerk. Service and arrival gaps are memoryless, the waiting area is unlimited. What is the steady average waiting time?",
            "sim-mm1",
        ),
        (
            "两个测点都报告了四个角的读数，沿平行于坐标轴的线函数为线性。请给出四个测量值对应的权重，求坐标中心的温度。",
            "num-grid-interpolation",
        ),
        (
            "在一张无向图中铺设主干线，把所有节点接通。每段可共用且每千米成本相同，最少铺几千米？",
            "disc-mst",
        ),
        (
            "同一台机器每晚有新样本。用相互独立的状态读数作条件更新，下一状态只依赖现态。给定观测更新前和更新后的中间概率是多少？",
            "ml-hmm",
        ),
        (
            "每个组件均不可分，质量与价值已列出。载重有限，装哪些物件才能得到最高总价值？",
            "disc-knapsack",
        ),
    ],
)
def test_operator_from_a_short_request(s, expected):
    a = view(s)
    assert a["work_review"] == "CANDIDATES" and first(a) == expected
    if "operator_review" in a:
        z = a["operator_review"]
        assert z["card_id"] == expected and z["strength"] == "direct"
        pos = 0
        for b in z["fragments"]:
            assert b["start"] >= pos and s[b["start"] : b["end"]] == b["text"]
            pos = b["end"]


def test_prohibition_and_context_are_stronger_than_a_new_cue():
    q = "Each item has a known weight, a price and separate points. Choose a subset within the truck weight limit maximizing total profit. Take each item only once."
    for conditions in [
        dict(excluded_methods=["disc-knapsack"]),
        dict(method_facts={"one_resource": False}),
    ]:
        r = view(q, **conditions)
        assert "disc-knapsack" not in [m["card_id"] for m in r["comparison_order"]]
    q = "Only check the supplied table of scores. Are the reported mean score and half credit for ties between positive and negative cases correct? Do not recompute."
    x = view(q)
    assert not x.get("operator_review")
    quoted = "Only quote “Fit a common parameter by minimizing the squared measurement errors for an unknown power.”"
    assert probe(quoted, _witness, lambda *_: True) is None


def test_horizon_and_counterexample_denials():
    q = "At each step the error and command are both squared. Find the best feedback gain for this finite horizon of 6 periods."
    assert "ctrl-lqr-discrete" not in [c["card_id"] for c in view(q)["comparison_order"]]
    s = "A convex hull of points is shown near the waterline. Compute the flooded area from the shared edges of the grid and its elevation table."
    assert first(view(s)) != "sig-convex-hull"
    q = "The renewal sample has 9 observations. Estimate the standard deviation of means over repeated draws without replacement."
    assert not any(m["card_id"] == "stat-bootstrap" for m in view(q)["comparison_order"])
