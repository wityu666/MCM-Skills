"""Behavior on direct relationships, exclusions and partial mechanisms."""

from pathlib import Path
import sys
import json
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from intake import standalone
from math_evidence import observe, RULES, EXTRA, AUXILIARY
from match_tasks import brief, task_routes
from query_models import route_index

CARDS = json.loads((ROOT / "assets/catalog.json").read_bytes())["cards"]
INDEX = {c["id"]: c for c in CARDS}


def screen(q, **meta):
    return standalone(dict(text=q, **meta))["tasks"][0]


def top(row):
    return [x["card_id"] for x in row["comparison_order"]]


def test_valid_card_references():
    rules = route_index()
    for cid, keys, pattern in RULES:
        assert cid in INDEX and len(pattern) >= 2
        assert not (set(keys) | set(EXTRA.get(cid, ()))) - rules["facts"].keys()
    assert not (set(EXTRA) | AUXILIARY) - INDEX.keys()


EXERCISES = [
    ("证书有误。只给旧账单的数字打勾或标错。", None, "REUSE"),
    ("请校对现成的汇总表，核对两处总数。", None, "REUSE"),
    ("Use the approved statements to write an announcement of the results.", None, "COMMUNICATION"),
    (
        "Forecast three cycles by repeating the same phase of last week.",
        "ts-seasonal-naive",
        "CANDIDATES",
    ),
    (
        "箱子总重量不能超过容量，物品每件一份，价值可以相加。挑出总价值最高的组合。",
        "disc-knapsack",
        "CANDIDATES",
    ),
    (
        "Independent counts have variance greater than their mean. Fit a count model.",
        "stat-negative-binomial",
        "CANDIDATES",
    ),
    (
        "A family of sensors has orthonormal directions. Filter small gains on inversion and discard unreliable components.",
        "inverse-tsvd",
        "CANDIDATES",
    ),
    ("费用只付一次，所有房屋必须连通，选择总长度最低的无向电缆布局。", "disc-mst", "CANDIDATES"),
    ("以点集的控制点和权重精确表示圆弧，给出切线。", "sig-nurbs", "CANDIDATES"),
    (
        "Construct scores of the predictors and response that have maximal covariance.",
        "stat-pls",
        "CANDIDATES",
    ),
    ("按每个状态的动作、转移概率和折现收益求长期价值。", "sim-mdp", "CANDIDATES"),
    (
        "A vibrating wire has an initial temperature profile. Take one time step of heat diffusion on the grid.",
        "mech-heat-diffusion-cn",
        "CANDIDATES",
    ),
    (
        "Compare the mean loss in the worst 5% of the outcomes at the stated probabilities.",
        "opt-scenario-cvar",
        "CANDIDATES",
    ),
    ("观察两两对阵的次数和胜率，估计各方的相对实力。", "stat-bradley-terry", "CANDIDATES"),
    (
        "How do the largest and smallest eigenvalues of a matrix constrain its modes?",
        "num-eigen",
        "CANDIDATES",
    ),
    (
        "Fuzzy membership grades are combined with nonnegative weights. Calculate the evaluation matrix output.",
        "eval-fuzzy-comprehensive",
        "CANDIDATES",
    ),
    (
        "An angular servo has linear feedback, an infinite horizon and a quadratic cost. Find the stabilizing gain.",
        "ctrl-lqr-discrete",
        "CANDIDATES",
    ),
    (
        "给定装置两端边界温度和初温，按一维域计算下一时间步的热扩散。",
        "mech-heat-diffusion-cn",
        "CANDIDATES",
    ),
    (
        "让观测浓度随时间连续增长，增速与当前值及未占容量的比例成正比。何时达到预定值？",
        "mech-logistic-growth",
        "CANDIDATES",
    ),
    (
        "Estimate the underlying state using noisy camera readings with a known measurement variance and prior covariance.",
        "ctrl-kalman-linear",
        "CANDIDATES",
    ),
]


@pytest.mark.parametrize("text,method,state", EXERCISES)
def test_evidence_contract(text, method, state):
    row = screen(text)
    assert row["work_review"] == state
    assert not row["declared_facts"]
    if method:
        assert method in top(row)[:3], top(row)
        assert method not in top(screen(text, excluded_methods=[method]))
        assert top(row) == top(standalone(text, related=True)["tasks"][0])
    else:
        assert not top(row) and not row.get("math_evidence")
    for hit in row.get("math_evidence", []):
        assert hit["card_id"] in top(row) and hit["relation"] and hit["countercheck"]
        end = 0
        for e in hit["fragments"]:
            assert e["start"] >= end and text[e["start"] : e["end"]] == e["text"]
            end = e["end"]
        assert len(hit["fragments"]) >= 2


@pytest.mark.parametrize(
    "question,method,fact",
    [
        ("求整个无向网络的最低成本连通树。", "disc-mst", "vertex_network"),
        (
            "Given a linear operator, discard small singular directions in a noisy inverse reconstruction.",
            "inverse-tsvd",
            "inverse_linear",
        ),
        (
            "Which shared scores maximize covariance between predictors and responses?",
            "stat-pls",
            "labels",
        ),
        (
            "Compare the average cost in the worst 3% using the stated outcome probabilities.",
            "opt-scenario-cvar",
            "scenario_probabilities",
        ),
        ("将样本分数与实际频率作分组校准。", "ml-probability-calibration", "calibration_pairs"),
        (
            "Predict three cycles by repeating the same phase of last week.",
            "ts-seasonal-naive",
            "complete_season",
        ),
    ],
)
def test_rejection_priority(question, method, fact):
    assert method in top(screen(question))
    assert method not in top(screen(question, method_facts={fact: False}))


def test_domains_and_negative_controls():
    assert "stat-pls" not in observe(
        "Construct the covariance matrix.\n\nNext find the largest weights for the response."
    )
    assert "disc-mst" not in observe("The maximum speed is measured in mph. The tree is growing.")
    assert "stat-pls" not in observe("A response is recorded.\fWhich scores have largest covariance?")
    assert "opt-milp" not in observe("Either group has at least one spare sample in each bag.")
    assert "mech-linear-compartments" not in observe("电池电流与比例有关，每分钟记一次流出。")
    assert "ctrl-lqr-discrete" not in observe(
        "A finite-horizon feedback law with a quadratic cost and fixed gain."
    )
    assert "opt-scenario-cvar" not in observe(
        "We have no probabilities. Predict the worst 5% mean loss."
    )
    assert "disc-knapsack" not in top(
        screen("背包中每件只带一份，重量和价值已知。", excluded_methods=["disc-knapsack"])
    )
    assert not top(
        screen(
            "Signal detection with an unresolved realistic propagation loss and ionosphere reflection."
        )
    )
    assert not top(screen("Compute a response", output_types=["contact_transfer"]))


def test_partial_physics_never_claims_verified_fact():
    s = (
        "A stationary rod of known inertia pivots about a fixed pin. "
        "Given the normal velocity and rebound coefficient, derive the angular speed after an impact."
    )
    r = screen(s)
    assert r["knowledge_gaps"] and not r["declared_facts"]
    assert top(r) == ["mech-normal-impact"]
    assert r["comparison_order"][0]["limited_to"] == "idealized_local_relation"
    assert r["comparison_order"][0]["disposition"] == "CONDITIONAL"
    assert r["math_evidence"][0]["unconfirmed"]
    assert not top(screen(s, method_facts={"impact_inputs": False}))
    assert not top(screen(s + " But the inertia is missing."))
    assert not top(screen(s, excluded_methods=["mech-normal-impact"]))


def test_cannot_inherit_other_tasks_or_model_suggestions():
    q = "Recover a signal by discarding small singular directions to limit inverse noise."
    batch = standalone(
        [{"id": "x", "text": q}, {"id": "y", "text": "Just check the printed score."}], related=True
    )
    assert batch["tasks"][0]["math_evidence"][0]["card_id"] == "inverse-tsvd"
    assert not top(batch["tasks"][1])
    assert "inverse-tsvd" in brief(batch)
    r = task_routes(dict(id="arbitrary", request=q), INDEX, CARDS)
    assert top(r) == top(batch["tasks"][0])
    assert "inverse-tsvd" not in top(screen("Explain the result.", structure=q))


def test_query_order_and_magnitude_do_not_select_the_method():
    questions = [
        {
            "id": str(k),
            "text": f"For weighted loss, compare the expected cost of the worst {k}% under given probabilities.",
        }
        for k in [3, 5, 22]
    ]

    def run(items):
        return {r["task_id"]: top(r) for r in standalone(items)["tasks"]}

    a = run(questions)
    assert a == run(questions[::-1])
    assert {v[0] for v in a.values()} == {"opt-scenario-cvar"}
