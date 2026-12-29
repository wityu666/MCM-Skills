"""Regression examples with different wording, role changes and active refusals."""

from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from intake import standalone
from math_evidence import observe


def task(q, **extra):
    return standalone({"text": q, **extra}, breakdown=True, related=True)["tasks"][0]


def ids(row):
    return [a["card_id"] for a in row["comparison_order"]]


@pytest.mark.parametrize(
    "s,yes,no",
    [
        (
            "For adjoining districts, model simultaneous responses with equal weights for neighbours across shared borders.",
            "stat-spatial-lag",
            "game-shapley",
        ),
        (
            "Find the largest steady throughput from source to sink for the given arc capacities. Give a cut.",
            "disc-flow",
            "disc-floyd",
        ),
        (
            "Road costs are undirected. Connect all the villages and minimize total cost.",
            "disc-mst",
            "disc-floyd",
        ),
        (
            "How do the conditional odds predict exactly one option from the available alternatives?",
            "stat-choice-logit",
            None,
        ),
        (
            "Each month a different menu is offered, one option is bought. Estimate the odds for the available options.",
            "stat-choice-logit",
            None,
        ),
        (
            "The chain changes at random with transition probabilities given for each action in each state. Maximize reward in the long run.",
            "sim-mdp",
            None,
        ),
        (
            "There are three operations available. Choose a feedback law with minimum infinite sum of squared state error and control costs.",
            "ctrl-lqr-discrete",
            None,
        ),
        (
            "Classify new samples using distances to nearest labelled training vectors and a vote.",
            "ml-knn",
            None,
        ),
        ("箱内物品不可拆分，每件有重量与价值，一个容量上限下总价值怎么最大？", "disc-knapsack", None),
        (
            "In a rectangular grid the function is linear along each direction. Estimate the values inside one cell.",
            "num-grid-interpolation",
            None,
        ),
        ("给定纯线性映射的正交方向与增益，舍弃噪声放大较大的方向，求截断反演。", "inverse-tsvd", None),
        (
            "Evaluate the largest possible average loss in the worst five percent, allowing fractional probability mass.",
            "opt-scenario-cvar",
            None,
        ),
        ("每期更新一次，根据当前误差、累计量和误差的变化率设计控制器。", "ctrl-pid", None),
        (
            "An undirected graph has ties. Give fractional credit to intermediate vertices on each shortest path between unordered pairs.",
            "disc-network-metrics",
            None,
        ),
        (
            "Given two classes with equal covariance matrices, find a discriminating linear projection.",
            "stat-lda",
            None,
        ),
        (
            "We measured state with a noisy sensor under a known motion model. Estimate the state using the prior and observations.",
            "ctrl-kalman-linear",
            None,
        ),
        (
            "Estimate group-specific random slopes and intercepts. Assume a normal distribution for both groups.",
            "stat-mixed-effects",
            None,
        ),
        (
            "A clock supplies samples. Calculate a weighted sum on a grid to numerically integrate an arc length with an error check.",
            "num-quadrature",
            None,
        ),
        ("沿用原表只校对两处数值，逐项指出对错并复算。", None, "stat-ols"),
    ],
)
def test_scope(s, yes, no):
    r = task(s)
    if yes:
        assert yes in ids(r)[:5], ids(r)
    if no:
        assert no not in ids(r)[:5]
    for hit in r.get("math_evidence", []):
        assert all(s[a["start"] : a["end"]] == a["text"] for a in hit["fragments"])
        assert hit["card_id"] in ids(r)
    assert len(ids(r)) == len(set(ids(r)))


def test_weak_evidence_in_different_questions_does_not_combine():
    assert "game-shapley" not in observe("Adjoining areas share borders and pay rents.")
    assert "disc-mst" not in observe("1. Connect all stops.\n2. A tree has a minimum root length.")
    assert "sim-markov" not in observe(
        "Price of a state ticket.\n\nCalculate a probability after two steps."
    )
    assert "num-quadrature" not in observe("A step size is given.\fFind the integral of a curve.")


@pytest.mark.parametrize(
    "s",
    [
        "只帮我复算原表单的数字，排班和顺序不要改变。",
        "The agreed worksheet shows two figures. Recalculate those entries only.",
        "The report already gives both percentages. Please verify the arithmetic only.",
        "工作组已经确认方案，合计费用按表头写的公式填写。请复算，不对方案作修改。",
    ],
)
def test_no_new_method(s):
    r = task(s)
    assert r["work_review"] == "REUSE" and not ids(r)


@pytest.mark.parametrize(
    "s",
    [
        "Please polish the wording of this confirmed summary in 10 words. Keep all numbers.",
        "将已定三句话压缩成一行操作提示，数字保持原样。",
        "把已核准的事实改成一句新闻导语，不得增加结论。",
    ],
)
def test_no_dispatch_for_writing(s):
    x = task(s)
    assert x["work_review"] == "COMMUNICATION" and not ids(x)


def test_veto_takes_priority_over_physical_match():
    s = "给定均匀材料的折射率，在无损无磁介质之间求正入射的反射能量。"
    a = task(s)
    assert ids(a) == ["mech-specular-reflection"] and a["knowledge_gaps"]
    assert not ids(task(s, method_facts={"interface_inputs": False}))
    assert not ids(task(s, method_facts={"lossless_interface": False}))
    assert not ids(task(s, excluded_methods=ids(a)))
    assert not ids(task("实际海面反射随风浪如何变化？不能使用理想化模型。"))
    assert a["declared_facts"] == {}


def test_same_clock_explicitly_required():
    s = "Copy the last measured value at the same phase as a baseline forecast for two cycles."
    assert task(s)["forecast_mode"] == "time_series"
    assert "ts-seasonal-naive" not in ids(task(s, method_facts={"ordered_history": False}))
    assert "ts-seasonal-naive" not in ids(task(s, method_facts={"forecast_clock": False}))
