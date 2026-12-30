"""A solver, structural baseline or prior cannot replace a requested endpoint."""

from pathlib import Path
import json
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from compare_choices import compare
from intake import standalone
from math_evidence import target_conflicts
from query_models import intent_signals


@pytest.mark.parametrize("text,expected,barred", [
    (
        "The initial bias is Gaussian. There is independent Gaussian noise in the state and sensor. "
        "Estimate the evolving bias and its uncertainty after each new reading.",
        "ctrl-kalman-linear", "sim-brownian",
    ),
    (
        "初始漂移为正态变量，过程和测量都含独立噪声。每次读数后估计漂移量，列出后验方差。",
        "ctrl-kalman-linear", "sim-brownian",
    ),
    (
        "For centered features, find a unit-norm projection direction to minimize squared reconstruction error.",
        "eval-pca", "opt-qp",
    ),
    (
        "数据已中心化，寻找单位向量作为投影方向，使原矩阵的重建平方误差最小。",
        "eval-pca", "opt-qp",
    ),
    (
        "A system with a discrete state and an input has quadratic total cost over an infinite horizon. "
        "Minimize the sum of squared state and command penalties with a constant feedback gain.",
        "ctrl-lqr-discrete", "opt-qp",
    ),
    (
        "A wire with ends at zero and given thermal diffusivity cools after shutdown. "
        "Find the temperature profile 20 minutes later and check time step error.",
        "mech-heat-diffusion-cn", "mech-steady-bar",
    ),
    (
        "杆的两端定温，已知热扩散率与导热系数。热源关闭后温度下降。求十分钟后温度，并检查网格精度。",
        "mech-heat-diffusion-cn", "mech-steady-bar",
    ),
    (
        "Each period has an independent menu of settings. Actions can be reused with no switching costs "
        "and no shared requirements. Choose the best allowed setting to maximize total profit.",
        "ctrl-local-menu", "disc-matching",
    ),
    (
        "每天的机器设置可重复使用，没有切换费用，无共享额度。已知可选档位与收益，给出最优选择。",
        "ctrl-local-menu", "disc-matching",
    ),
])
def test_conflict_survives_every_lookup(text, expected, barred):
    report = standalone(text, breakdown=True, related=True)
    row = report["tasks"][0]
    ordered = [c["card_id"] for c in row["comparison_order"]]
    assert expected == ordered[0]
    assert barred in row["target_conflicts"]
    assert barred not in ordered
    assert all(c["card_id"] != barred for c in row["related_questions"])
    assert all(barred not in d["method_review"]["candidates"] for d in row["draft_work"]["tasks"])
    independent = dict(task_id=row["task_id"], target="main target", source=text, method=barred,
                       baseline="simple alternative", relation="requested endpoint", disproof="change endpoint")
    result = compare(report, json.loads((ROOT / "assets/catalog.json").read_bytes())["cards"], [independent])[0]
    assert result["status"] == "CONFLICT"
    assert row["target_conflicts"][barred] in result["failed"]
    assert all(c["disposition"] != "REJECTED" for c in row["comparison_order"])


@pytest.mark.parametrize("text", [
    "Independent normal increments have variance proportional to time. Find the first passage probability.",
    "Minimize squared deviations under linear constraints on real-valued quantities with a fixed budget.",
    "Find both steady and transient temperatures after shutdown and separately find the time to cool.",
    "A colleague can repeat a task, but this week they may be assigned at most once. No shared budget.",
    "The power is turned off. Find the final steady temperature of the rod after hours of cooling.",
    "Compute the temperature two hours after shutdown.\n\nAt steady state find the flux.",
    "For a fixed unit vector, minimize a weighted sum of squared residuals with affine constraints.",
    "Simulate unconditional paths. Also find the posterior state after each noisy reading.",
    "Independent noise affects the observations. Find the cost of infinite horizon predictive control.",
])
def test_do_not_infer_a_conflict_without_a_target(text):
    assert not target_conflicts(text)


def test_individual_slope_is_a_separate_output():
    text = ("Individuals have repeated observations and random slopes with a common normal distribution. "
            "Estimate the individual slopes, their population variance, and intercept with equal measurement variance.")
    row = standalone(text)["tasks"][0]
    assert row["comparison_order"][0]["card_id"] == "stat-mixed-effects"


@pytest.mark.parametrize("text", [
    "Write a footnote explaining that the figures were rounded and the percentages use valid responses.",
    "请为原表撰写脚注，说明缺失值处理和保留位数。",
])
def test_footnote_without_analysis(text):
    q = standalone(text, breakdown=True, related=True)["tasks"][0]
    assert q["work_review"] == "COMMUNICATION"
    assert not q["comparison_order"] and not q["related_questions"]
    assert any(x["role"] == "communication" for x in q["draft_work"]["tasks"])


def test_negated_note_preserves_new_task():
    text = "Do not write a footnote. Estimate the linear regression slope and intercept with equal precision."
    assert not intent_signals(text)["writing"]
    assert standalone(text)["tasks"][0]["work_review"] == "CANDIDATES"


@pytest.mark.parametrize("text", [
    "在三路传感器间分配总量为十的连续份额，非负且各有上限。求相对目标的加权平方误差最小的方案。",
    "分配总计三十升流量，流量连续可调。支路有上限，选择相对目标的平方偏差最小的配置。",
    "Allocate continuous real-valued amounts to minimize squared deviations from a target under upper bounds.",
])
def test_affine_allocation_with_square_loss(text):
    row = standalone(text)["tasks"][0]
    assert row["comparison_order"][0]["card_id"] == "opt-qp"
    assert "opt-qp" not in row.get("target_conflicts", {})


def test_scope_cues_are_shared_with_input_checks():
    from query_models import knowledge_gaps, route_index
    data = route_index()
    routes = {r["id"]: r for r in data["routes"]}
    for gap in data["gaps"]:
        rule = routes[gap["route"]]
        for field in ("signals", "context_any"):
            assert rule[field] == gap[field]
        assert gap["note"] in knowledge_gaps(rule["signals"][-1] + " " + rule["context_any"][-1])
