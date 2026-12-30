"""Specific target versus shared background, and a second source of evidence."""

from pathlib import Path
import sys
import hashlib
import json
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
from intake import standalone
from math_evidence import (
    observe,
    OPERATIONS,
    RULES,
    SPECIFIC,
    STANDARD,
    _witness,
    _fields_only,
    RULE_DIGEST,
    CORE_REFERENTS,
    _eligible_evidence,
)
from match_tasks import brief


def row(t, **kw):
    return standalone(dict(text=t, **kw), breakdown=True, related=True)["tasks"][0]


def order(q):
    return [a["card_id"] for a in q["comparison_order"]]


@pytest.mark.parametrize(
    "text,must,exclude",
    [
        (
            "A line is fitted to independent readings with equal precision and common variance. Estimate slope and intercept.",
            "stat-ols",
            "stat-wls",
        ),
        (
            "The readings have unequal precision. Each error variance is known. Fit a regression line and estimate its slope.",
            "stat-wls",
            None,
        ),
        (
            "A laterally insulated rod is in steady state. Its right and left ends are kept at different temperatures and heat generation in both segments is uniform. Where is the hottest point for the given thermal conductivity?",
            "mech-steady-bar",
            "mech-heat-diffusion-cn",
        ),
        (
            "The wire initially has a given temperature profile, with both ends at zero. Use the heat diffusion equation and advance a time step. What is the new temperature?",
            "mech-heat-diffusion-cn",
            None,
        ),
        (
            "On each date the current state determines which actions are available. The transition probabilities are known for each action. Find the strategy that minimizes discounted future cost.",
            "sim-mdp",
            None,
        ),
        (
            "The process starts with an observed state and transitions with specified probabilities. Under a fixed policy what is the distribution after five steps?",
            "sim-markov",
            None,
        ),
        ("选择四个互相正交的单位向量，保存样本的线性投影，让标准化数据中保留的方差最大。", "eval-pca", None),
        (
            "选出已有商品清单中至少有十分之一的订单会一起出现的组合，计算两种商品共现的条件比例和提升度。",
            "ml-association-apriori",
            None,
        ),
        (
            "A stationary trend was removed from two series. Estimate the adjustment to a deviation from their stable linear combination, using lagged changes to predict both levels.",
            "ts-vecm",
            None,
        ),
        (
            "Estimate the largest vertical difference between the empirical cumulative curves of two independent samples. Do these distributions differ?",
            "stat-ks-test",
            None,
        ),
        (
            "A bar has two sections, steady uniform heating, fixed ends and no lateral losses. Give the peak temperature and heat flux at the two ends.",
            "mech-steady-bar",
            None,
        ),
        (
            "The output depends on past readings and delayed inputs. Estimate the coefficients of a linear prediction using previous observed values.",
            "ctrl-arx-identification",
            None,
        ),
        (
            "A single narrowband component changes amplitude gradually. Estimate its changing frequency from the derivative of its phase.",
            "sig-hilbert-analytic",
            None,
        ),
        (
            "How should a filter suppress noise in the high frequency band, preserve the signal and limit delay?",
            "sig-linear-filter",
            None,
        ),
        (
            "We know the length and travel time of each directed edge. From one source find the shortest path to each terminal with nonnegative weights.",
            "disc-dijkstra",
            None,
        ),
        (
            "有一台服务设备，顾客泊松到达，独立服务时间服从指数分布。求稳态平均排队等待和平均队长。",
            "sim-mm1",
            None,
        ),
        (
            "Each independent trial draws a loss from the proposed distribution. Simulate a large number of runs to estimate mean loss with its standard error.",
            "sim-monte-carlo",
            None,
        ),
        (
            "A fitted score is monotone in the true risk. Learn a probability calibration on an independent set with verified outcomes. Do the empirical frequencies in a second batch agree?",
            "ml-probability-calibration",
            None,
        ),
        (
            "Give the boundaries and area assigned to each of a set of point sensors. Each location belongs to the closest sensor in Euclidean distance.",
            "sig-delaunay-voronoi",
            None,
        ),
    ],
)
def test_role_boundaries(text, must, exclude):
    q = row(text)
    assert must in order(q)[:3], (must, order(q), q["work_review"])
    if exclude:
        assert exclude not in order(q)
    assert must not in order(row(text, excluded_methods=[must]))
    assert not q["declared_facts"]


@pytest.mark.parametrize(
    "text,role",
    [
        (
            "Give only a note for a client based on the signed schedule, without recalculating costs.",
            "COMMUNICATION",
        ),
        (
            "Write a short update to the committee using only the verified conclusions. No calculations.",
            "COMMUNICATION",
        ),
        ("请仅把已经确认的结果整理成一句提示，作为海报标题，数字不动。", "COMMUNICATION"),
        (
            "Recount the recorded total under the rule printed in the report. Do not supply any new estimates.",
            "REUSE",
        ),
        ("请替我校对图纸所列数值和单位是否一致，原文不用改。", "REUSE"),
        ("Verify the existing table. Which totals disagree with the reported values?", "REUSE"),
        ("按上一版名单逐行复核原排名，指出哪一行编号写错，别改原方案。", "REUSE"),
        ("Do not write a memo. Write a letter to the chair from the approved totals.", "COMMUNICATION"),
        ("Do not write a memo and do not generate forecasts. Just check the printed table.", "REUSE"),
    ],
)
def test_no_solve(text, role):
    r = row(text)
    assert r["work_review"] == role and not order(r)
    assert not any(t["method_review"]["candidates"] for t in r["draft_work"]["tasks"])


@pytest.mark.parametrize(
    "text",
    [
        "Write no memo and choose the optimal assignment of the specified workers.",
        "Forecast sales tomorrow. Do not write a memo.",
        "利用历史表预测下月销售金额，不需要撰写备忘录。",
        "请预测下月需求，不要写备忘录。",
    ],
)
def test_no_document(text):
    r = row(text)
    assert r["work_review"] not in ("COMMUNICATION", "REUSE", "MIXED_REVIEW")
    d = r["draft_work"]
    assert d["negative_actions"] and d["tasks"]
    assert not any(q["role"] == "communication" for q in d["tasks"])
    clauses = {q["id"]: q["text"] for q in r["source"]["clauses"]}
    for q in d["negative_actions"]:
        assert clauses[q["clause"]][q["at"] :].startswith(q["verb"])


@pytest.mark.parametrize(
    "text,key",
    [
        (
            "We record the speed and displacement of a feedback controller. The uncertainty of a sensor reading is independent of yesterday's command.",
            "num-quadrature",
        ),
        (
            "Different groups are permitted one slot each. For the known current schedule check the reported number of hours.",
            "opt-robust",
        ),
        (
            "A laterally insulated rod with controlled ends is in a stationary temperature regime.",
            "mech-heat-diffusion-cn",
        ),
        (
            "Each trial yields control settings and a total cost. The test has a fixed decision, and no probabilities are supplied.",
            "opt-scenario-cvar",
        ),
        (
            "The choices have a fixed fee and an upper capacity. We would like to review the introduction.",
            "disc-matching",
        ),
        (
            "A set of pixels has a known total and mean intensity. Measurements have a fixed exposure.",
            "sig-otsu",
        ),
        ("An event is recorded when a road closes. Its time may change.", "stat-episode-recall"),
        (
            "Every box has the same label and known dimensions, and every item has the same handling times.",
            "stat-all-distinct",
        ),
        (
            "A cargo train travels an equal distance after every stop. Each of the total monthly readings is recorded on paper.",
            "disc-time-expanded-flow",
        ),
    ],
)
def test_no_new_relation_on_nouns(text, key):
    assert key not in observe(text, rules=OPERATIONS)


def test_weak_inference_has_positional_evidence_and_no_label_input():
    request = "Labels at the ends of an alert window must not be counted twice. Each permitted warning can precede the next reported event within ten minutes. What fraction of events was caught?"
    q = row(request)
    signature = _fields_only()
    picks = [
        v for v in q.get("math_evidence", []) if v.get("support", {}).get("scope") == "cross-checked cues"
    ]
    assert picks and len(picks) <= 2
    assert signature.hash == hashlib.sha256((HERE / "assets/catalog.json").read_bytes()).hexdigest()
    for v in picks:
        s = v["support"]
        cid = v["card_id"]
        index = s["relation_row"] - 1
        k, facts, pats = RULES[index]
        assert k == cid and s["source_sha256"] == signature.hash and s["rule_sha256"] == RULE_DIGEST
        assert s["required_groups"] == len(pats)
        ok = [t for i, t in enumerate(pats, 1) if i != s.get("missing_group")]
        assert len(ok) == s["confirmed_groups"] >= 3
        assert _witness(request, ok, 0) == v["fragments"]
        if "missing_group" in s:
            assert not (len(STANDARD) <= index < len(SPECIFIC))
        m = next(t for t in q["comparison_order"] if t["card_id"] == cid)
        assert m["disposition"] == "CONDITIONAL" and m["missing"] and m["limited_to"] == "evidence_check"
        assert cid in brief({"tasks": [q], "status": "NEEDS_REVIEW", "scope": "test"})
    assert not row(request, excluded_methods=["stat-episode-recall"]).get("math_evidence")
    assert "stat-episode-recall" not in order(row(request, method_facts={"event_clock": False}))
    for v in [request + "\n\n2. Other task.", request + "\fPage two", request + "\n3. New decision"]:
        assert not any(
            s.get("support", {}).get("scope") == "cross-checked cues" for s in row(v).get("math_evidence", [])
        )


def test_core_referents_are_scoped():
    assert set(CORE_REFERENTS) <= {
        q["id"] for q in json.loads((HERE / "assets/catalog.json").read_bytes())["cards"]
    }
    assert not _eligible_evidence("sim-mdp", "The policy is always a fixed policy.")
    assert not _eligible_evidence(
        "mech-route-work", "A block is displaced in a frictionless box and released."
    )
    assert not _eligible_evidence("disc-mincost-flow", "The price depends on stock and volume only.")
    assert not _eligible_evidence("sim-station-chain", "Compare two line segments with different endpoints.")
    assert not _eligible_evidence(
        "sim-finite-source", "A fixed population of machines and an outside pool of unlimited devices."
    )
    assert not _eligible_evidence("stat-risk-set", "A competing outcome prevents the event.")
    assert not _eligible_evidence("num-quadrature", "The heat equation is observed on a grid.")
    assert not _eligible_evidence("stat-hypothesis-tests", "Compare two distribution functions.")


@pytest.mark.parametrize(
    "spec",
    [
        "The waiting room has limited capacity.",
        "At most six may wait and further arrivals are rejected.",
        "There are two clerks working in parallel.",
        "Every arrival after the waiting places fill is turned away.",
        "排队区的空间有限，最多容纳五个人等候。",
        "系统满员后外来访客直接被劝返。",
    ],
)
def test_finite_service_never_returns_as_infinite_capacity(spec):
    from compare_choices import compare

    text = (
        "Customers arrive in a Poisson process and have independent exponential service at one desk. "
        + spec
        + " Estimate the average time in the queue."
    )
    p = standalone(text, breakdown=True, related=True)
    r = p["tasks"][0]
    assert "sim-mm1" not in order(r)
    assert all(q["card_id"] != "sim-mm1" for q in r["related_questions"])
    assert all("sim-mm1" not in a["method_review"]["candidates"] for a in r["draft_work"]["tasks"])
    key = dict(
        task_id=r["task_id"],
        target="time",
        relation="steady wait",
        source=spec,
        method="sim-mm1",
        baseline="direct replay",
        disproof="no space",
    )
    check = compare(p, json.loads((HERE / "assets/catalog.json").read_bytes())["cards"], [key])[0]
    assert check["status"] == "CONFLICT"


def test_finite_capacity_can_be_an_input_instead_of_a_literal():
    t = "For Poisson arrivals, a single server and exponential service, compute mean wait and queue length."
    y = row(t, method_facts={"finite_capacity": True})
    assert "sim-mm1" not in order(y)
    assert "sim-mm1" not in [k["card_id"] for k in y["related_questions"]]
    assert "sim-mm1" in order(row(t + " There is infinite capacity to wait."))
    assert "sim-mm1" not in order(row(t, method_facts={"single_server": False}))


def test_quadratic_and_proportional_errors():
    p = "Select correlated predictors and stabilize groups of coefficients with combined absolute and squared penalties."
    assert order(row(p))[0] == "stat-elasticnet"
    p = "A table lists case counts with known exposure. The variance equals the mean. Use a log rate model to estimate the comparison."
    assert "stat-poisson" in order(row(p))[:3]


def test_named_tasks_reject_unguarded_assumptions():
    p = "A table gives known durations for each departure, capacity and arrival. How many deliveries can arrive at the destination by the deadline?"
    for opts in [
        {"method_facts": {"transfer_calendar": False}},
        {"excluded_methods": ["disc-time-expanded-flow"]},
    ]:
        q = row(p, **opts)
        assert "disc-time-expanded-flow" not in order(q)
        assert "disc-time-expanded-flow" not in [u["card_id"] for u in q.get("related_questions", [])]


def test_reader_evidence_contract():
    text = "A single clerk with a well-defined queue. Is there room for everyone?"
    data = standalone(text, breakdown=True)
    assert data["status"] == "NEEDS_REVIEW"
    for r in data["tasks"]:
        assert r["request"] == text
        for q in r.get("math_evidence", []):
            assert all(text[f["start"] : f["end"]] == f["text"] for f in q["fragments"])


@pytest.mark.parametrize(
    "question,expected",
    [
        (
            "The draft caption describes a road length. Check it against the approved table and list the discrepancy.",
            "REUSE",
        ),
        (
            "The previous daily measurements have a fixed seasonal swing. Write the update and derive the formula for the forecast of the next six observations.",
            "CANDIDATES",
        ),
        (
            "A fixed trial reports independent normal draws. The measurements have the same precision. Fit a straight line and estimate its slope.",
            "CANDIDATES",
        ),
    ],
)
def test_scoping_existing_data_vs_requested_action(question, expected):
    a = row(question)
    assert a["work_review"] == expected
    if "normal draws" in question:
        assert order(a)[0] == "stat-ols" and "sim-monte-carlo" not in order(a)
    if expected == "REUSE":
        assert not order(a)
