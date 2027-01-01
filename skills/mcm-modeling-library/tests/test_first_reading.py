"""Boundary tests on new operations, headings, citations and qualified inputs."""

from pathlib import Path
import json
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import transfer_rank as rank
from intake import standalone


def task(text, **extra):
    row = standalone(dict(text=text, **extra), breakdown=True, related=True)["tasks"][0]
    source = {part["id"]: part["text"] for part in row["source"]["clauses"]}
    for job in row["draft_work"]["tasks"]:
        assert source[job["clause"]][job["offset"] : job["stop"]] == job["source_excerpt"]
    return row


def test_headings_and_quoted_work():
    t = task(
        "Requirement X: Calculate the maximum load on a support. "
        "Requirement Y : Repeat part X using thinner rods. "
        "Requirement Z: Write a short article about the findings."
    )
    assert t["work_review"] == "MIXED_REVIEW"
    assert not t["comparison_order"]
    roles = t["draft_work"]["tasks"]
    assert any(j["role"] == "analysis" and "Repeat" in j["source_excerpt"] for j in roles)
    assert any(j["role"] == "communication" and "article" in j["source_excerpt"] for j in roles)
    assert all(
        j["method_review"]["status"] != "COMMUNICATION" for j in roles if j["role"] == "analysis"
    )
    z = task("Translate this form only. “Part A: Estimate costs. Part B: Write a report.”")
    assert z["work_review"] == "COMMUNICATION" and not z["comparison_order"]


def test_no_review_from_an_actor_or_a_glossary():
    z = task(
        "Visitors can vote and review entries. Analyze the resulting distribution. "
        "• Are the votes associated with the duration? Review: an assessment of one entry."
    )
    items = z["draft_work"]["tasks"]
    assert not any(t["role"] == "review" for t in items)
    assert any(t["role"] == "analysis" and t["source_excerpt"].startswith("Are the") for t in items)
    a = task("Are participants more likely to write a comment after receiving a reply?")
    assert a["work_review"] not in ("COMMUNICATION", "REUSE")


@pytest.mark.parametrize(
    "text,expected",
    [
        ("We need twenty years of annual forecasts. We have no observations.", "INSUFFICIENT"),
        ("没有观测数据。预测下月逐日用量。", "INSUFFICIENT"),
        (
            "The appendix has a step-by-step derivation. Check whether the worksheet follows it.",
            "REUSE",
        ),
        ("请按正文统一附录的记号，原表和数值不动。", "COMMUNICATION"),
        (
            "Please tighten these existing labels and footnotes. Keep their units unchanged.",
            "COMMUNICATION",
        ),
    ],
)
def test_no_solutions_from_other_jobs(text, expected):
    t = task(text)
    assert t["work_review"] == expected
    assert not t["comparison_order"]


def test_new_quantity_comes_before_check():
    row = task(
        "Reconstruct the continuous curve from the supplied knots with piecewise cubic "
        "polynomials, matching first and second derivatives. Check whether it overshoots the table."
    )
    assert row["work_review"] == "CANDIDATES"


def test_incomplete_source_retains_both_sides():
    t = task(
        "Under these conditions, what can we conclude about, Requirement Y : "
        "Repeat part X under the second assumption."
    )
    items = t["draft_work"]["tasks"]
    assert any(t["role"] == "unresolved" for t in items)
    assert any("Repeat part" in t["source_excerpt"] and t["role"] == "analysis" for t in items)


def test_fragments_cannot_be_counted_as_independent_words():
    words = rank.weighted_terms("TrAutomobile and another 421", 2)
    assert words["~auto"][:2] == words["trautomobile"][:2] == (0, 12)
    assert "and" not in words and "~auto" not in rank.weighted_terms("automobile", 1)
    item = dict(
        version=2,
        methods=["one", "two"],
        labels=["review", "solve", "write"],
        bias=[0, 1, 0],
        terms={k: [2, [1, 2, 3], [[0, 1]]] for k in ["~auto", "~mobi", "~bile"]},
    )
    raw = json.dumps(item).encode()
    decision = rank.assess("automobile", model=rank.read_parameters(raw))
    assert decision["proposal"] == "one" and not decision["fragments"]
    for version, term in [(1, "~auto"), (2, "~longer"), (2, "~23xy"), (4, "~wrong-length"), (5, "valid")]:
        item["version"] = version
        item["terms"] = {term: [2, [1, 2, 3], [[0, 1]]]}
        with pytest.raises(ValueError):
            rank.read_parameters(json.dumps(item).encode())
