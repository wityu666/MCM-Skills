"""Check close alternatives, independent witnesses, and exact routing boundaries."""

from pathlib import Path
import json
import sys

import pytest

LIB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIB / "scripts"))
from intake import standalone
from math_evidence import TARGETS, _SUBTASKS, SPECIFIC, OPERATIONS, observe, RULE_DIGEST
from match_tasks import brief

IDS = {v["id"] for v in json.loads((LIB / "assets/catalog.json").read_bytes())["cards"]}


def ask(s, **kw):
    return standalone(dict(text=s, **kw), breakdown=True, related=True)["tasks"][0]


def order(r):
    return [c["card_id"] for c in r["comparison_order"]]


def test_target_section_integrity():
    assert TARGETS and OPERATIONS[-len(TARGETS) :] == TARGETS
    assert set(_SUBTASKS) <= IDS
    assert all(a not in b and set(b) <= IDS for a, b in _SUBTASKS.items())
    assert all(len(p) >= 3 and key in IDS for key, _, p in TARGETS)


@pytest.mark.parametrize(
    "text,model",
    [
        (
            "三组泵站的运行支出与场景概率均已知。问支出最贵的 8% 的平均费用，分界那一档按所需占比切开。",
            "opt-scenario-cvar",
        ),
        (
            "For several feasible projects compare the average loss over the most expensive 12 percent of outcomes, using fractional scenario weights at the cutoff.",
            "opt-scenario-cvar",
        ),
        (
            "各备选在每个状态的开销均已给出。若早知状态就能挑到最低金额，现在哪个选择的最大差额最小？",
            "opt-minimax-regret",
        ),
        (
            "Gas prices vary in an interval. Choose a single mix that earns the most and stays feasible for every allowed value, under the same capacity.",
            "opt-robust",
        ),
        (
            "A crew can buy supplies in advance and top up after seeing demand. Each scenario has a known probability. Minimize the expected total bill.",
            "opt-stochastic",
        ),
        (
            "Both targets favor high values. Remove options only if a rival is at least as good on both and strictly better on one.",
            "opt-multiobjective",
        ),
        (
            "按列给指标权重，再求各对象与最好、最差两个参照点的欧氏距离。用距最差点的距离占两者之和的比例排序。",
            "eval-topsis",
        ),
        (
            "The readings come from an unknown mix of two normal populations without labels. Estimate the two means and the probability each observation belongs to the higher population.",
            "ml-gaussian-mixture",
        ),
        (
            "You can observe the system after every period and choose a different action in each state. The transition probabilities and discounted rewards are known. Find the optimal policy.",
            "sim-mdp",
        ),
        (
            "A signal has one drifting component. Use a phase derivative and the quadrature component to recover instantaneous frequency and amplitude.",
            "sig-hilbert-analytic",
        ),
        (
            "将观测矩阵的正交方向按增益排序。只保留前几个可靠方向并截断其余项，用残差检查重建。",
            "inverse-tsvd",
        ),
        (
            "给出一张二维表，行和列分别对应两个坐标，在相邻四角构成的矩形内沿每一方向做线性插值。",
            "num-grid-interpolation",
        ),
        (
            "Estimate the local rate of change of a smooth function at a boundary. Halve the step size to check second-order accuracy.",
            "num-finite-difference",
        ),
        ("样本分组时可以有噪声点。在给定半径内含自己至少若干点才是核心，按连通关系分组。", "ml-dbscan"),
        (
            "再生水厂的供给与需求已知。各有向弧给出每吨成本和容量，允许中转，怎样调拨才能使总运费最低？",
            "disc-mincost-flow",
        ),
        (
            "每日温度和吃水量可能互相影响。联合预测两个序列，允许对方过去两个值和自身滞后值同时进入。",
            "ts-var",
        ),
    ],
)
def test_first_method_and_provenance(text, model):
    z = ask(text)
    assert z["work_review"] == "CANDIDATES"
    assert order(z)[0] == model
    for x in z.get("math_evidence", []):
        bits = x["fragments"]
        assert all(text[f["start"] : f["end"]] == f["text"] for f in bits)
        assert all(a["end"] <= b["start"] for a, b in zip(bits, bits[1:]))
        p = x.get("support", {})
        if p.get("output_first"):
            idx = p["operation_row"] - 1
            assert OPERATIONS[idx] in TARGETS and OPERATIONS[idx][0] == x["card_id"]
            assert p["rule_sha256"] == RULE_DIGEST
            assert p["confirmed_groups"] == p["required_groups"] == len(bits)


@pytest.mark.parametrize(
    "text,role",
    [
        (
            "Only the sum of 16 and 23 has been confirmed. Make a short heading and subtitle using only the agreed figures.",
            "COMMUNICATION",
        ),
        ("请将已决定的馆藏存放方案整理成会议纪要，保留日期，不加新的结论。", "COMMUNICATION"),
        (
            "Please convert the approved finding into a short museum label for young readers, under 40 words.",
            "COMMUNICATION",
        ),
        ("请只校对正文和图例的调查范围是否一致，不要重新估计。", "REUSE"),
        ("帮我审一下这段结论有没有超出原始记录的证据范围。", "REUSE"),
        (
            "Do the stated claim and the printed figure agree? Only check the scope of the existing conclusion.",
            "REUSE",
        ),
    ],
)
def test_no_model_for_noncomputational_work(text, role):
    ans = ask(text)
    assert ans["work_review"] == role and not order(ans)
    assert all(not z["method_review"]["candidates"] for z in ans["draft_work"]["tasks"])


@pytest.mark.parametrize(
    "text",
    [
        "A continuous response has opposite signs at the endpoints. Give the midpoint update that keeps a bracket.",
        "The supplied table contains unit costs and a daily limit for every directed arc. Supply matches demand. Which is the cheapest way to dispatch the required load?",
        "For the proposed values derive the average rate, then write a notice.",
        "请核对已给的报告，再预测下月的客流，不要起草简报。",
        "The previous result is on file. Find the coordinates that minimize total squared distance to assigned facilities.",
    ],
)
def test_inputs_do_not_set_the_requested_role(text):
    assert ask(text)["work_review"] not in {"COMMUNICATION", "REUSE"}


@pytest.mark.parametrize(
    "text,cid,fact",
    [
        (
            "Compare the average loss in the worst 2% of outcomes at the stated probabilities.",
            "opt-scenario-cvar",
            "scenario_probabilities",
        ),
        ("用方差明显大于均值的计数数据估计发生率。", "stat-negative-binomial", "overdispersion"),
        (
            "A linear sensor has orthogonal modes of known gain. Reconstruct the unknowns using retained directions only, set weaker modes to zero.",
            "inverse-tsvd",
            "inverse_linear",
        ),
        (
            "对每行给定的平面坐标，以半径内至少有四个邻点为核心判据，允许落单，输出连通分组。",
            "ml-dbscan",
            "feature_matrix",
        ),
    ],
)
def test_disallowed_even_in_draft_and_retrieval(text, cid, fact):
    for option in [dict(method_facts={fact: False}), dict(excluded_methods=[cid])]:
        ans = ask(text, **option)
        assert cid not in order(ans)
        assert cid not in [z["card_id"] for z in ans.get("related_questions", [])]
        assert all(cid not in z["method_review"]["candidates"] for z in ans["draft_work"]["tasks"])


def test_no_cross_boundary_or_noun_only_proof():
    for text, cid in [
        (
            "A. The inputs are sorted by gain and are orthonormal.\nB. Reconstruct the missing image and discard noise.",
            "inverse-tsvd",
        ),
        ("There is a price, a distribution, a target, a number and a cost.", "opt-scenario-cvar"),
        ("一项研究有两个状态和三种行程，本期费用已定。", "sim-mdp"),
        (
            "The file includes rows and columns of measurements, and the initial state.",
            "num-grid-interpolation",
        ),
    ]:
        assert cid not in observe(text, rules=TARGETS)


def test_post_contact_reading_does_not_estimate_an_impulse():
    text = (
        "A stationary hinged arm with known inertia receives a frictionless normal impact. "
        "The ratio of separation speed to approach speed is known. "
        "A sensor reading after separation supplies angle and velocity. "
        "The applied torque and its dependence on position are given. "
        "Find the first stop and the turning angle."
    )
    row = ask(text)
    assert order(row)[0] == "mech-ode-ivp"
    assert row["forecast_mode"] == "mechanism"
    assert row["physical_baselines"] and row["knowledge_gaps"]
    assert "mech-ode-ivp" not in order(ask(text, method_facts={"initial_law": False}))
    assert "mech-ode-ivp" not in order(ask(text, excluded_methods=["mech-ode-ivp"]))
    assert "初值" in brief({"tasks": [row], "status": "NEEDS_REVIEW", "scope": "check"})


def test_new_plan_verbs_are_locatable_and_refusals_retained():
    for text in (
        "请给分组图，并列出各组的总量。不要重新训练分类器。",
        "The counts are in the table. For each recorded session, report the sum and show the two largest changes.",
        "Please turn the agreed conclusion into a museum label in plain language, using only 30 words.",
        "请把已核准的两条发现写成一段会议纪要。",
        "按给定的数值，估一下达到最大值需要多久。",
    ):
        r = ask(text)
        clauses = {q["id"]: q["text"] for q in r["source"]["clauses"]}
        assert r["draft_work"]["tasks"]
        for t in r["draft_work"]["tasks"]:
            assert clauses[t["clause"]][t["offset"] : t["stop"]] == t["source_excerpt"]


@pytest.mark.parametrize(
    "text, role",
    [
        (
            "The result is already approved. Turn the finding into a short nontechnical takeaway without introducing new data.",
            "COMMUNICATION",
        ),
        (
            "Please shorten this already approved conclusion without changing the numbers.",
            "COMMUNICATION",
        ),
        ("请给出一句面向参观者的介绍。只使用既定结论，数字不变，不要重新预测。", "COMMUNICATION"),
        (
            "The report claims that the solution is optimal. Point out unsupported claims, without calculating a new plan.",
            "REUSE",
        ),
        (
            "The author wrote ‘We select the highest score after seeing all labels.’ As a referee, examine just the validity of the claim.",
            "REUSE",
        ),
        ("已有表格写着“最优”。请只审查证明是否有缺口，不要替作者求解。", "REUSE"),
        ("这份公式是别人算好的，我只要知道量纲是否对得上，不让你再建模。", "REUSE"),
        (
            "Only audit the posted diagram. Is the original legend consistent with its quoted data?",
            "REUSE",
        ),
        ("Compare costs for all carriers and write a brief memo.", "MIXED_REVIEW"),
        ("联立方程求出平衡点，再写一段参观说明。", "MIXED_REVIEW"),
    ],
)
def test_request_outside_existing_evidence(text, role):
    r = ask(text)
    assert r["work_review"] == role
    if role != "MIXED_REVIEW":
        assert not order(r)
    else:
        assert r["split_review"]
        assert "analysis" in {t["role"] for t in r["draft_work"]["tasks"]}


def test_cutoff_vs_calibration():
    context = "A fixed risk score has independent labels on two new batches. "
    a = ask(
        context
        + "Learn a nondecreasing mapping from the score to empirical probability on the first batch, then check predicted frequencies on the other."
    )
    b = ask(
        context
        + "Only 18 cases can be reviewed. Select the threshold that minimizes false alarms and missed detections at that capacity, then report the cost on batch two."
    )
    assert order(a)[0] == "ml-probability-calibration"
    assert order(b)[0] == "stat-capacity-cutoff"


def test_declared_information_is_authoritative():
    r = ask(
        "A rural firm allows one car at a time. There is a measured route but no historical data. "
        "Forecast the next two years of monthly traffic using the same season last year."
    )
    assert "ts-seasonal-naive" not in order(r)
    r = ask(
        "Spot prices are recorded hourly. Forecast demand by copying the same day of last week.",
        method_facts={"ordered_history": False},
    )
    assert "ts-seasonal-naive" not in order(r)


def test_independent_source_excerpts_are_verifiable_without_examples():
    from math_evidence import RULES
    import source_support as source
    import math_evidence as evidence

    # Several partial formulations can support a comparison. They still
    # cannot certify every required input, voter eligibility or a label.
    claim = (
        "The network is directed and each rebate may be used on repeat visits. "
        "Find the least cost to each reachable point, list loops that let walkers "
        "drive a total arbitrarily low, and treat an unreachable cycle separately."
    )

    def candidate(s):
        return source.check(
            s,
            RULES,
            evidence.VETO,
            evidence._NEGATED,
            lambda k, t: k not in evidence.AUXILIARY and evidence._eligible_evidence(k, t),
            (evidence._WEAK, evidence._CONTEXT_GENERIC),
            evidence._fields_only().match(s),
        )

    note = candidate(claim)
    assert note and note["card_id"] == "disc-bellman-ford"
    for x in note["fragments"]:
        pat = RULES[x["rule"] - 1][2][x["group"] - 1]
        assert claim[x["start"] : x["end"]] == x["text"]
        assert pat.match(claim, x["start"]).end() == x["end"]
    assert len(set(v["text"].casefold() for v in note["fragments"])) == note["distinct"]
    assert not candidate("We have a figure. What is its title?")
    assert not candidate("Average cost? " * 8)
