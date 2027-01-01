"""Offline inference must never grant eligibility or overwrite quoted requirements."""

import json
from hashlib import sha256
from pathlib import Path
import sys

import pytest

LIB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIB / "scripts"))
import transfer_rank as transfer
import delivery_type as delivery
from intake import standalone
from match_tasks import brief


def ask(text, **kw):
    return standalone(dict(text=text, **kw), breakdown=True, related=True)["tasks"][0]


VOTING = (
    "We have several teams with different numbers of votes, and a proposal needs a fixed "
    "threshold. Give each team the fraction of orders in which their arrival first passes the threshold."
)
BOX = (
    "An inert load falls onto layers of crushable boxes. Determine the size of the boxes. "
    "Determine how many boxes to stack."
)
TRAFFIC = (
    "Cooperative cars change queue delay on a road as the share of vehicles in dedicated lanes changes. "
    "Determine the effects on traffic. Determine whether a dedicated lane would improve delay."
)
PACK = (
    "Pack spheres with disjoint interiors inside a solid. Determine the maximum volume fraction. "
    "Determine how many balls are required to reach a coverage threshold."
)


SLOPE = (
    "At 15, 18 and 21 degrees our instrument reads 9.2, 9.7 and 10.1 cm. "
    "Estimate the slope at 18 degrees using the measurements on either side."
)


def test_voting_has_direct_mathematical_support():
    # The pivotal event is specified. Do not rely on a lexical tie
    # between general allocations and the 0/1 voting game.
    item = ask(VOTING)
    first = item["comparison_order"][0]
    assert first["card_id"] == "game-weighted-voting"
    assert first["missing"] and not first["failed"]
    assert first["disposition"] == "CONDITIONAL"
    op = item["operator_review"]
    assert op["strength"] == "direct" and op["card_id"] == first["card_id"]
    assert len(op["fragments"]) >= 5 and not item["declared_facts"]
    assert all(VOTING[p["start"]:p["end"]] == p["text"] for p in op["fragments"])


def test_readback_and_literal_witnesses():
    report = standalone(
        dict(text=SLOPE, id="Qx", language="zh", title="Do not use for routing"), breakdown=True
    )
    assert report["delivery_type_sha256"] == sha256(delivery.WEIGHTS.read_bytes()).hexdigest()
    assert report["transfer_weights_sha256"] == sha256(transfer.PARAMS.read_bytes()).hexdigest()
    x = report["tasks"][0]
    assert x["declared_facts"] == {}
    assert x["transfer_review"] == ask(SLOPE)["transfer_review"]
    first = x["comparison_order"][0]
    assert first["card_id"] == "num-finite-difference"
    assert first["limited_to"] == "language_association" and first["disposition"] == "CONDITIONAL"
    assert first["missing"] and not first["failed"]
    note = x["transfer_review"]
    assert (
        note["digest"] == report["transfer_weights_sha256"]
        and note["previous_first"] != note["proposal"]
    )
    assert "词项共现" in brief(report)
    for q in [VOTING, SLOPE, "İ → 甲乙. " + VOTING, "İ → 甲乙. " + SLOPE]:
        cs = transfer.assess(q)["fragments"]
        assert len(cs) >= 3
        assert all(q[v["start"] : v["end"]] == v["text"] for v in cs)
        assert all(a["end"] <= b["start"] for a, b in zip(cs, cs[1:]))


def test_numeric_ids_do_not_vote():
    changed = VOTING + " 73, 19.5%."
    other = VOTING + " 6592, 3.1%."
    for fn in [delivery.score, transfer.assess]:
        assert fn(changed) == fn(other)
    assert (
        transfer.features("arrival 23 weights").keys()
        == transfer.features("arrival 400 weights").keys()
    )
    assert not transfer.can_propose(VOTING + "\nAnother independent task follows.")
    assert not transfer.can_propose("Do not use this model. " + VOTING)
    assert transfer.assess("⚪⚪") is None


def test_automatic_suggestions_do_not_reopen_declared_work(monkeypatch):
    def forbidden(*a, **k):
        pytest.fail("Classifier reached during contract interpretation")

    monkeypatch.setattr(delivery, "route", forbidden)
    monkeypatch.setattr(transfer, "assess", forbidden)
    for fields in [
        dict(kind="model"),
        dict(kind="analysis"),
        dict(kind="communication"),
        dict(excluded_methods=["game-weighted-voting"]),
        dict(method_facts={"ordered_history": False}),
        dict(structure="Review the allocation."),
    ]:
        row = standalone(dict(text=VOTING, **fields))["tasks"][0]
        assert not row.get("transfer_review") and not row.get("delivery_check")


@pytest.mark.parametrize(
    "frag",
    ["version", "label", "bias", "duplicate", "index", "bool", "huge", "order", "term", "feature"],
)
def test_corrupt_transfer(frag):
    cfg = dict(
        version=1,
        methods=["model", "alternative"],
        bias=[0, 1, 2],
        labels=["review", "solve", "write"],
        terms={"estimate": [1, [0, 1, 2], [[0, 0.1], [1, -0.1]]]},
    )
    row = cfg["terms"]["estimate"]
    if frag == "version":
        cfg["version"] = True
    if frag == "label":
        cfg["labels"].reverse()
    if frag == "bias":
        cfg["bias"][-1] = float("nan")
    if frag == "duplicate":
        cfg["methods"] = ["model", "model"]
    if frag == "index":
        row[2][0][0] = -1
    if frag == "bool":
        row[2][0][0] = True
    if frag == "huge":
        row[2][0][1] = 10**360
    if frag == "order":
        row[2].reverse()
    if frag == "term":
        cfg["terms"]["a full sentence is not a feature"] = row
    if frag == "feature":
        row[0] = 0.1
    with pytest.raises(ValueError):
        transfer.read_parameters(json.dumps(cfg).encode())


@pytest.mark.parametrize(
    "bad",
    [
        {},
        dict(
            schema=1,
            classes=["review", "solve", "write"],
            offset=[True, 1, 2],
            weights={"abc": [1, 2, 3]},
        ),
        dict(
            schema=True,
            classes=["review", "solve", "write"],
            offset=[0, 1, 2],
            weights={"abc": [1, 2, 3]},
        ),
    ],
)
def test_bad_role_tables(bad):
    with pytest.raises(ValueError):
        delivery.read_parameters(json.dumps(bad).encode())


@pytest.mark.parametrize("module", [transfer, delivery])
def test_duplicated_json_keys(module):
    with pytest.raises(ValueError, match="Duplicate"):
        module.read_parameters(b'{"term": 1, "term": 2}')


@pytest.mark.parametrize(
    "text,expected",
    [
        (
            "The form says “Calculate the delivery cost”. Please translate the form into Chinese. Do not recompute anything.",
            "COMMUNICATION",
        ),
        (
            "Please verify the following quote for consistency. “Find the lowest cost path through all stations.”",
            "REUSE",
        ),
        (
            "Reorder the existing paragraphs, retaining all measured figures and units. Do not change conclusions.",
            "COMMUNICATION",
        ),
        ("请把图例说明译成英文，保留图中横轴、纵轴的单位和原有标记。", "COMMUNICATION"),
        ("这张图里把周期乘路程写成速度。请检查这行公式和给的单位能否同时成立。", "REUSE"),
        (
            "An existing timetable shows two appointments. Mark any clash in it and leave all times unchanged.",
            "REUSE",
        ),
        ("不需要建立新的模型。请把已经敲定的结论写成一段简短摘要。", "COMMUNICATION"),
    ],
)
def test_no_reactivation_in_drafts(text, expected):
    r = ask(text)
    assert r["work_review"] == expected
    assert not r["comparison_order"] and not r["related_questions"]
    assert not r["draft_work"]["shared_mechanisms"]
    assert all(not t["method_review"]["candidates"] for t in r["draft_work"]["tasks"])


@pytest.mark.parametrize(
    "text",
    [
        BOX + " Write a letter to the laboratory explaining the plan.",
        "质量与高度是变量。计算每个组合的单位体积成本。给市民写一封通俗的说明信。",
        "Compute the least cost of a fixed hub network, then write a report on resource use.",
    ],
)
def test_documents_do_not_erase_mathematics(text):
    row = ask(text)
    assert row["work_review"] == "MIXED_REVIEW"
    roles = {v["role"] for v in row["draft_work"]["tasks"]}
    assert "communication" in roles and roles & {"analysis", "decision"}


@pytest.mark.parametrize(
    "text,card,fact",
    [
        (TRAFFIC, "sim-corridor-flow", "road_storage"),
        (BOX, "mech-contact-envelope", "resistance_envelope"),
        (PACK, "opt-sphere-cover", "center_outer_cover"),
    ],
)
def test_available_and_denied_context(text, card, fact):
    a = ask(text)
    q = a["draft_work"]
    assert q["shared_mechanisms"]
    m = q["shared_mechanisms"][0]
    assert m["card_id"] == card and len(m["affected"]) >= 2
    assert not a["declared_facts"] and m["condition"] == "VERIFY_SCOPE"
    locations = {s["id"]: s["text"] for s in a["source"]["clauses"]}
    excerpt = " ".join(locations[key] for key in m["source_clauses"])
    assert all(excerpt[f["start"] : f["end"]] == f["text"] for f in m["fragments"])
    for kw in [dict(excluded_methods=[card]), dict(method_facts={fact: False})]:
        denied = ask(text, **kw)
        assert not denied["draft_work"]["shared_mechanisms"]
        assert card not in [s["card_id"] for s in denied["comparison_order"]]
        assert card not in [s["card_id"] for s in denied["related_questions"]]
        assert all(card not in t["method_review"]["candidates"] for t in denied["draft_work"]["tasks"])


@pytest.mark.parametrize("sep", ["\n\n", "\n2. ", "\f", "\nDefinition: A name for an experiment.\n"])
def test_no_splice_across_sections(sep):
    r = ask(
        "An inert parcel falls onto a thick crushable cushion."
        + sep
        + "Determine the size of the boxes. Determine how many boxes should be stacked."
    )
    assert not r["draft_work"]["shared_mechanisms"]


def test_quotation_is_not_evidence_for_another_paragraph():
    text = "The reference title is “The crushable boxes cushion the fall”. "
    r = ask(text + "Determine the size of the boxes. Determine how many boxes should be stacked.")
    assert not r["draft_work"]["shared_mechanisms"]
    cited = ask(BOX + " The project is called “Version Four”.")
    assert cited["draft_work"]["shared_mechanisms"]


def test_veto_scope_and_use_of_no_data_cells():
    q = (
        "A gridded terrain has known elevations, sea-connected coastal cells and a fixed still water level. "
        "Neighbours share a side and unknown cells are blocked. How much dry area is newly flooded?"
    )
    found = ask(q)
    method = "mech-connected-inundation"
    assert found["comparison_order"][0]["card_id"] == method
    assert found["comparison_order"][0]["limited_to"] == "idealized_local_relation"
    assert found["knowledge_gaps"]
    assert not ask(q + " The common elevation datum is unknown.")["comparison_order"]
    assert not ask(q, excluded_methods=[method])["comparison_order"]
