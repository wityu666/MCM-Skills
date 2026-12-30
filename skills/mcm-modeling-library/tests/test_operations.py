"""Compare the requested quantities rather than the nouns in each story."""

import copy
import json
import hashlib
import sys
from pathlib import Path
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
from intake import standalone
from math_evidence import OPERATIONS, STANDARD, SPECIFIC, _witness, observe, RULE_DIGEST
from method_contrasts import PAIRS, shortlist_checks
from match_tasks import brief
from compare_choices import compare

CARDS = json.loads((HERE / "assets/catalog.json").read_bytes())["cards"]


def solve(text, **fields):
    return standalone({"text": text, **fields}, related=True)["tasks"][0]


def ids(row):
    return [x["card_id"] for x in row["comparison_order"]]


EXAMPLES = [
    (
        "A narrowband oscillator produces a signal whose phase varies slowly. Recover the local cycles per second and amplitude after suppressing its negative frequencies.",
        "sig-hilbert-analytic",
        None,
    ),
    (
        "光纤测到单分量振动，负频率清零后要怎样用相位的导数求瞬时频率，并标出幅度太低的时段？",
        "sig-hilbert-analytic",
        None,
    ),
    (
        "We recorded velocity every second. Estimate the net displacement and repeat at half the spacing.",
        "num-quadrature",
        "observation_grid",
    ),
    ("传感器每隔一秒记录一个带符号的速度，求终点相对原点的位移。", "num-quadrature", "observation_grid"),
    (
        "We recorded displacement every second. Estimate the speed at the middle time using equally far measurements on either side.",
        "num-finite-difference",
        "observation_grid",
    ),
    (
        "小球位置只在离散时刻记录。用某点两侧对称的读数求瞬时速度。",
        "num-finite-difference",
        "observation_grid",
    ),
    (
        "A camera carriage follows a polynomial in each interval. Both velocity and acceleration must be continuous and the two ends are clamped. Recover a piecewise cubic through the observations.",
        "num-spline",
        "spline_boundary",
    ),
    (
        "一辆电梯沿相邻时刻之间匀速运动。用各时刻给定的高度重建整个轨迹。",
        "num-piecewise-linear",
        "observation_grid",
    ),
    (
        "Follow the trajectory from the initial position given by x=1, with dx/dt=3−x. How long until the first time x=2?",
        "mech-ode-ivp",
        "initial_law",
    ),
    (
        "At each cycle position copy the most recent corresponding observation and forecast the next cycle without smoothing.",
        "ts-seasonal-naive",
        "complete_season",
    ),
    (
        "The first differences are stable with a previous change and a lagged shock as regressors. Forecast the original level for the next few periods.",
        "ts-arima",
        "stationary_changes",
    ),
    (
        "Two levels wander but one linear combination is stable. Estimate how each series adjusts after a deviation and forecast both levels.",
        "ts-vecm",
        "series_relation",
    ),
    (
        "Two players announce prices in sequence. One must commit first and the other selects its most profitable response after seeing it. Which choice gives the first player the best payoff?",
        "game-stackelberg",
        "payoff_law",
    ),
    (
        "每次都让两款不同的产品对阵。胜算是两个分值差的指数。估计相对实力和下一次二选一的获胜概率。",
        "stat-bradley-terry",
        "repeated_pairs",
    ),
    (
        "Each pupil may use a different instrument, exactly one per pupil and no instrument more than once. Choose a compatible assignment with the highest total score.",
        "disc-matching",
        "bipartite_pairs",
    ),
    (
        "有向边允许负值，起点和终点给定。经过同一节点可以多次计费，求费用最低的路径，处理可达负环。",
        "disc-bellman-ford",
        "signed_reach",
    ),
    (
        "Each trip has a departure time, duration, and carrying capacity. Freight may wait for connections. Find the maximum that can be delivered by the deadline.",
        "disc-time-expanded-flow",
        "transfer_calendar",
    ),
    (
        "A list specifies which alternative maximizes the payoff in each scenario. Without scenario probabilities, choose the option with the smallest worst gap to the best outcome in hindsight.",
        "opt-minimax-regret",
        "full_scenarios",
    ),
    (
        "We have a current risk score and verified labels. Learn a monotone mapping to probabilities and check the corresponding frequencies on a second independent batch.",
        "ml-probability-calibration",
        "calibration_pairs",
    ),
    (
        "There are known unit costs of missed cases and false alarms. Choose the threshold with the lowest cost subject to a specified inspection capacity.",
        "stat-capacity-cutoff",
        "review_budget",
    ),
    (
        "Stations have gray pixels with different brightness. Pick the threshold that minimizes the within class variance of two nonempty groups.",
        "sig-otsu",
        None,
    ),
    (
        "The production line mixes two normal components with separate means and standard deviations. Estimate the posterior probabilities of belonging to each source.",
        "ml-gaussian-mixture",
        None,
    ),
    (
        "The measurements form a dissimilarity matrix. Repeatedly merge the closest two groups using the largest cross-group distance and report each merge height.",
        "ml-hierarchical-clustering",
        "feature_matrix",
    ),
    (
        "The covariance matrix contains an independent error for each indicator and common factors. Estimate the factor loadings and the specific variance.",
        "eval-factor-analysis",
        "profile_sample",
    ),
    (
        "For each part the score is known for each machine. Every part needs one machine and each machine may run at most once. Select the highest total score assignment.",
        "disc-matching",
        "bipartite_pairs",
    ),
    (
        "各年度的排放总量与其中清洁部分都已给出。把总体占比的变化分成组内比率变化与构成变化。",
        "stat-share-account",
        "denominator_pair",
    ),
]


@pytest.mark.parametrize("text,key,denial", EXAMPLES)
def test_explicit_operations(text, key, denial):
    record = solve(text)
    assert key in ids(record)[:3], (record["work_review"], ids(record))
    assert record["declared_facts"] == {}
    assert key not in ids(solve(text, excluded_methods=[key]))
    assert ids(record) == ids(standalone(text)["tasks"][0])
    for hit in record.get("math_evidence", []):
        supporting = hit.get("support", {})
        spans = hit["fragments"]
        assert all(text[p["start"] : p["end"]] == p["text"] for p in spans)
        assert all(a["end"] <= b["start"] for a, b in zip(spans, spans[1:]))
        if "operation_row" in supporting:
            card, _, pattern = OPERATIONS[supporting["operation_row"] - 1]
            assert card == hit["card_id"]
            assert supporting["rule_sha256"] == RULE_DIGEST
            assert (
                len(pattern) == len(spans) == supporting["confirmed_groups"] == supporting["required_groups"]
            )
    if not denial:
        return
    row = solve(text, method_facts={denial: False})
    assert key not in ids(row)
    assert all(p["card_id"] != key for p in row["related_questions"])
    proposed = dict(
        task_id=row["task_id"],
        method=key,
        source=text,
        target="same output",
        relation="fixed operator",
        baseline="single input",
        disproof="a counterexample",
    )
    status = compare({"tasks": [row]}, CARDS, [proposed])[0]
    assert status["status"] in ("CONFLICT", "SPLIT_OR_VERIFY"), status


@pytest.mark.parametrize(
    "topic",
    [
        "A single response variable is modelled with an intercept. The samples come from independent stations with normal measurement variance. How can the linear effect be checked?",
        "The fitted trend line has errors below the target and uses the old velocity record. How big is the last residual?",
        "A force controller is updated every second. It records speed and displacement. What is the accumulated displacement error used by the controller?",
        "Two independent groups have a common variance and roughly normal errors. Check equality of their means from the readings.",
        "A sensor has measured displacement with Gaussian errors every second. We need the current estimate of position after each noisy reading.",
        "An experiment varies the diameter of a wire and monitors the cross-sectional area. Does refining the force grid determine the unknown product?",
        "The task is to choose integer start times with at least one feasible schedule and a matching upper bound.",
        "两份合同在不同天气下给出了成本。没有任何概率，求各个情景中比最佳方案多花多少。",
        "无人重新采样，本组资料为等概率分层不放回的样本。如何估计总体比例？",
    ],
)
def test_descriptive_nouns_do_not_prove_operations(topic):
    found = observe(topic, rules=OPERATIONS)
    assert not set(found) & {
        "eval-factor-analysis",
        "opt-robust",
        "opt-scenario-cvar",
        "num-quadrature",
        "stat-bootstrap",
    }


@pytest.mark.parametrize(
    "text,expected",
    [
        ("请按已执行的旧规则逐行核对班次表，保留原样，只标出冲突。", "REUSE"),
        (
            "The printed appendix claims that the totals agree. Please verify those entries against the original rows.",
            "REUSE",
        ),
        (
            "The existing cost sheet contains the forecast and one observed number. Recompute the stated error without changing the forecast.",
            "REUSE",
        ),
        ("原稿把早班的平均值写成了全天平均值。只复核原稿中的分母是否正确，列出可能错列的行。", "REUSE"),
        ("请用已审定的数字写三句新闻摘要，不增加判断。", "COMMUNICATION"),
        (
            "Rephrase the approved findings into two sentences for tenants. Preserve every amount.",
            "COMMUNICATION",
        ),
        (
            "A leaflet for the ferry terminal has already been approved. Write a caption for the poster in plain language.",
            "COMMUNICATION",
        ),
    ],
)
def test_check_vs_communicate(text, expected):
    r = solve(text)
    assert r["work_review"] == expected
    assert not ids(r) and not r.get("comparison_checks")


@pytest.mark.parametrize(
    "text",
    [
        "Check the old schedule and then design a cheaper one.",
        "Review the published forecast errors. Also fit a new model for the unseen period.",
        "A dated tally lists all demands. Check the stated totals and choose the least costly feasible allocation.",
        "逐行复核旧表并估计下一天需求。",
        "只需检查旧表。然后再预测明年的流量。",
    ],
)
def test_new_objective_survives_existing_data(text):
    assert solve(text)["work_review"] not in ("REUSE", "COMMUNICATION")


def test_rule_sources():
    assert SPECIFIC == STANDARD + OPERATIONS
    assert RULE_DIGEST == hashlib.sha256((HERE / "assets/method-relations.txt").read_bytes()).hexdigest()
    assert all(len(row[2]) >= 3 for row in OPERATIONS)
    text = "Recorded velocity for the whole trip.\n\nA different job asks for total distance every quarter."
    assert not observe(text, rules=OPERATIONS).get("num-quadrature")
    raw = "A narrowband signal uses a phase derivative and changing amplitude. Give its instantaneous frequency."
    idx = {}
    result = observe(raw, rules=OPERATIONS, provenance=idx)
    k = "sig-hilbert-analytic"
    entry = idx[k]
    assert entry["rule_sha256"] == RULE_DIGEST
    referenced = OPERATIONS[entry["operation_row"] - 1]
    assert referenced[0] == k and result[k][1] == _witness(raw, referenced[2], 0)
    old = observe(raw, rules=STANDARD)
    assert not (set(old) - set(observe(raw)))


def test_contextual_alerts_are_not_general_results():
    q = "按水尺设置等高门槛，各格的标高已给出，水体共边过水。求进水总面积。"
    z = solve(q)
    assert z["knowledge_gaps"] and ids(z) == ["mech-connected-inundation"]
    assert z["comparison_order"][0]["limited_to"] == "idealized_local_relation"
    assert not ids(solve(q, method_facts={"static_inundation": False}))
    assert not ids(solve(q + "关键边界未给出。"))


@pytest.mark.parametrize("first,other,prompt", PAIRS)
def test_shortlist_preserves_positions_and_hard_gaps(first, other, prompt):
    def item(k, d="CONDITIONAL", role="candidate"):
        return dict(card_id=k, disposition=d, role=role, failed=[])

    order = [item(first), item(other, "REJECTED"), item(other, role="contrast"), item(other)]
    prev = copy.deepcopy(order)
    assert shortlist_checks(order) == [dict(first=first, alternative=other, position=4, check=prompt)]
    assert order == prev
    order[0]["failed"] = ["not usable"]
    assert not shortlist_checks(order)
    assert not shortlist_checks([item(first), *[item("absent") for _ in range(4)], item(other)])


def test_integration_brief_names_a_discriminator():
    q = "A single narrowband signal is sampled without aliasing. Compare the estimated local instantaneous frequency and amplitude based on phase with the spectrum of the full record."
    x = standalone(q)
    a = x["tasks"][0]
    check = next(t for t in a["comparison_checks"] if t["alternative"] == "sig-dft-fft")
    assert check["check"] in brief(x)
    assert check["first"] == "sig-hilbert-analytic" and ids(a)[check["position"] - 1] == "sig-dft-fft"


@pytest.mark.parametrize(
    "text,roles",
    [
        ("First check the printed total, then find a cheaper route.", ["review", "analysis"]),
        (
            "Recheck those calculations. Then compute the minimum number of items to order.",
            ["review", "analysis"],
        ),
        ("请检查原表，另请重新求解容量约束下的方案。", ["review", "analysis"]),
        ("只复核已有记录。随后预测明年的用电。", ["review", "forecast"]),
        ("给定各类误判的代价和审核预算。请从可用阈值中选择总成本最低的一项。", ["decision"]),
        ("怎样核算真实到达的车辆数？", ["analysis"]),
        ("Which route has the shortest positive transit time?", ["analysis"]),
    ],
)
def test_scope_and_offsets(text, roles):
    r = standalone(text, breakdown=True)["tasks"][0]
    work = r["draft_work"]["tasks"]
    assert [item["role"] for item in work] == roles
    lookup = {c["id"]: c["text"] for c in r["source"]["clauses"]}
    for t in work:
        assert t["source_excerpt"] == lookup[t["clause"]][t["offset"] : t["stop"]]
    if len(roles) > 1:
        assert r["work_review"] not in ("REUSE", "COMMUNICATION")
        assert not work[0]["method_review"]["candidates"]
        assert work[-1]["method_review"]["status"] not in ("REUSE", "COMMUNICATION")


@pytest.mark.parametrize(
    "text",
    [
        "请在现有表里只核对一下计算，别重新求解或更改选择。",
        "不要重新分配名额，只校核已有分配。",
        "只核对旧表，勿重新分配。",
    ],
)
def test_negated_second_action(text):
    out = standalone(text, breakdown=True)["tasks"][0]
    assert out["work_review"] == "REUSE"
    assert out["draft_work"]["negative_actions"]
    assert not ids(out)
    assert all(not a["method_review"]["candidates"] for a in out["draft_work"]["tasks"])


def test_false_premise_is_specific_to_operation():
    q = "The smooth function is given analytically. Use numerical quadrature and estimate the error."
    a = solve(q, method_facts={"observation_grid": False})
    assert "num-quadrature" in ids(a)
    assert "num-quadrature" not in a.get("operation_conflicts", {})


def test_conflict_cannot_return_after_splitting():
    q = "Recorded velocity samples are given at set intervals. Estimate the net displacement and verify the arithmetic."
    out = standalone({"text": q, "method_facts": {"observation_grid": False}}, breakdown=True)["tasks"][0]
    assert "num-quadrature" in out["operation_conflicts"]
    assert "num-quadrature" not in ids(out)
    assert all(
        "num-quadrature" not in part["method_review"]["candidates"] for part in out["draft_work"]["tasks"]
    )


@pytest.mark.parametrize(
    "request_text,verb",
    [
        ("Given a table of lengths, fit a curve and check the units.", "fit"),
        ("Learn a conversion from historical scores to empirical probabilities.", "learn"),
        ("Expand the band and preserve both endpoints.", "expand"),
        ("Count all orders consistent with the given rule.", "count"),
        ("请按每次读数更新位置估计。", "更新"),
        ("请算清总体占比的变化。", "算清"),
        ("请用表格算出所需车次。", "算出"),
    ],
)
def test_requests_with_an_introductory_phrase(request_text, verb):
    plan = standalone(request_text, breakdown=True)["tasks"][0]["draft_work"]
    assert any(verb in t["source_excerpt"].lower() for t in plan["tasks"])
    assert not plan["negative_actions"]


def test_no_substitution_from_a_different_numbered_task():
    source = "A. The clean narrowband signal has a recoverable phase.\nB. Estimate the pressure amplitude and frequency."
    assert "sig-hilbert-analytic" not in observe(source, rules=OPERATIONS)


def test_a_negation_in_a_previous_sentence_is_not_a_veto_on_later_work():
    msg = "Do not fit a new demand curve. Check the published total. Then calculate the minimum number of shifts using the supplied fixed costs."
    r = standalone(msg, breakdown=True)["tasks"][0]
    assert r["work_review"] not in ("REUSE", "COMMUNICATION")
    assert any(c["role"] == "review" for c in r["draft_work"]["tasks"])
    assert r["draft_work"]["tasks"][-1]["role"] == "analysis"


@pytest.mark.parametrize(
    "q", ["请分别算出总量与净量。", "分别预测甲公司与乙公司的需求。", "按类别计算每组数量。"]
)
def test_chinese_adverb_is_not_a_negative(q):
    plan = standalone(q, breakdown=True)["tasks"][0]["draft_work"]
    assert not plan["negative_actions"] and plan["tasks"]


def test_word_as_noun_and_then_as_action():
    q = "Return on investment is given. Supply and demand appear in the first table. Count data are measured daily. Count the nonzero entries."
    a = standalone(q, breakdown=True)["tasks"][0]
    assert [r["clause"] for r in a["draft_work"]["tasks"]] == ["C004"]


def test_calculation_before_writing():
    r = standalone("First compute the change, then write the conclusion.", breakdown=True)["tasks"][0]
    assert [t["role"] for t in r["draft_work"]["tasks"]] == ["analysis", "communication"]
    assert not r["draft_work"]["tasks"][1]["method_review"]["candidates"]


def test_previous_verification_then_a_new_goal():
    r = standalone("不要重新拟合，只核对已有记录。随后计算明日的最低成本。", breakdown=True)["tasks"][0]
    assert r["work_review"] not in ("COMMUNICATION", "REUSE")
    assert r["draft_work"]["tasks"][-1]["role"] == "analysis"


@pytest.mark.parametrize(
    "source,expected,clock",
    [
        (
            "We recorded velocity every second. Estimate the net displacement and repeat at half the spacing.",
            "num-quadrature",
            "retrospective",
        ),
        (
            "We recorded velocity every second. Estimate acceleration at the midpoint from two symmetric readings.",
            "num-finite-difference",
            "retrospective",
        ),
        (
            "按小时预测用量，输出未来 48 小时路径、峰值和首个超过容量的时刻。",
            "ts-calendar-paths",
            "time_series",
        ),
    ],
)
def test_documented_examples(source, expected, clock):
    a = solve(source)
    assert ids(a)[0] == expected
    assert a["forecast_mode"] == clock
