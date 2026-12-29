import copy
import json
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from reconcile import audit_files, reconcile
from intake import standalone

CARDS = json.loads((ROOT / "assets/catalog.json").read_text())["cards"]


def judgment(text, *methods, role="CANDIDATES"):
    return dict(
        task_id="Q1",
        request=text,
        work_review=role,
        comparison_order=[dict(card_id=m) for m in methods],
        source=text,
        target="指定量",
        relation="先核状态与输出的关系。",
        baseline="固定原状。",
        disproof="检查零输入与单位。",
    )


def test_reconciliation_reports_empty_match_without_changing_screen():
    q = "Calculate the requested estimate."
    report = standalone(q)
    original = copy.deepcopy(report)
    note = judgment(q, "stat-empirical-summary")
    row = reconcile(report, [note], CARDS)["tasks"][0]
    assert row["status"] == "UNMATCHED_REVIEW"
    assert row["reader_order"][0]["pending"] and row["screen_order"] == []
    assert report == original


def test_veto_applies_at_original_position():
    q = "Find an optimal allocation."
    report = standalone(dict(text=q, excluded_methods=["opt-lp"]))
    z = reconcile(report, [judgment(q, "opt-lp", "opt-milp")], CARDS)["tasks"][0]
    assert z["reader_order"][0]["state"] == "CONFLICT"
    assert z["reader_order"][1]["rank"] == 2
    assert all(not s["pending"] for s in z["reader_order"])
    assert z["status"] == "RECHECK_CONDITIONS"


def test_scope_conflicts():
    q = "Write an executive summary of the existing results."
    a = standalone(q)
    assert (
        reconcile(a, [judgment(q, role="COMMUNICATION")], CARDS)["tasks"][0]["status"] == "NO_NEW_WORK"
    )
    for n in [judgment(q, "ts-ets"), judgment(q, role="REUSE")]:
        t = reconcile(a, [n], CARDS)["tasks"][0]
        assert t["status"] == "ROLE_CONFLICT" and not any(x["pending"] for x in t["reader_order"])


@pytest.mark.parametrize(
    "field,value",
    [
        ("task_id", "Q0"),
        ("request", "changed"),
        ("relation", ""),
        ("source", "invented"),
        ("work_review", "REUSE"),
        ("work_review", "UNKNOWN"),
        ("comparison_order", []),
        ("comparison_order", [dict(card_id="invalid")]),
        ("comparison_order", [dict(card_id="opt-milp")] * 2),
    ],
)
def test_untrusted_proposals(field, value):
    q = "Design the plan."
    note = judgment(q, "opt-milp")
    note[field] = value
    with pytest.raises(ValueError):
        reconcile(standalone(q), [note], CARDS)


def test_end_to_end(tmp_path):
    q = "Find the probability that all colors are different under independent draws."
    (tmp_path / "q.txt").write_text(q)
    p = tmp_path / "reader.json"
    p.write_text(json.dumps(dict(tasks=[judgment(q, "stat-all-distinct")])))
    z = audit_files(tmp_path / "q.txt", p)
    assert z["tasks"][0]["status"] == "SAME_FIRST"
    assert len(z["questions_sha256"]) == len(z["notes_sha256"]) == 64
    p.write_text('{"tasks": [], "tasks": []}')
    with pytest.raises(ValueError):
        audit_files(tmp_path / "q.txt", p)


def test_missing_and_duplicate_items():
    q = "Compute the sum."
    report = standalone(q)
    a = judgment(q, "num-quadrature")
    for notes in [[], [a, a], [a, dict(a, task_id="x")]]:
        with pytest.raises(ValueError):
            reconcile(report, notes, CARDS)


def test_project_reader_keeps_vetoes_and_warnings(tmp_path):
    from reconcile import brief, catalog_view

    q = "Compare a group of candidate projects."
    (tmp_path / "context.json").write_text(
        json.dumps(dict(year=2019, contest="MCM", problem="B", mode="practice"))
    )
    (tmp_path / "contracts").mkdir()
    raw = dict(
        schema_version=1,
        status="DRAFT",
        statement_files=[],
        tasks=[dict(id="Q1", request=q, excluded_methods=["disc-knapsack"])],
    )
    (tmp_path / "contracts/problem.json").write_text(json.dumps(raw))
    path = tmp_path / "independent.json"
    path.write_text(json.dumps(dict(tasks=[judgment(q, "disc-knapsack")])))
    out = audit_files(tmp_path, path, project=True)
    assert out["warnings"] and out["project_warning"] in brief(out)
    assert out["tasks"][0]["status"] == "RECHECK_CONDITIONS"
    assert "CONFLICT" in brief(out)
    projection = catalog_view(CARDS)
    assert len(projection) == len(CARDS)
    assert set(projection[0]) == set(
        ("id", "name", "family", "purpose", "minimum_data", "assumptions", "mathematics")
    )


def test_reader_cli(tmp_path):
    import subprocess

    tool = str(ROOT / "scripts/reconcile.py")

    def invoke(*args):
        return subprocess.run(
            [sys.executable, "-B", tool, *args],
            text=True,
            capture_output=True,
            cwd=tmp_path,
            timeout=60,
        )

    a = invoke("--catalog")
    assert a.returncode == 0 and len(json.loads(a.stdout)) == len(CARDS)
    q = "Compare two growth trajectories under a fixed carrying capacity."
    p = tmp_path / "question.txt"
    p.write_text(q)
    f = tmp_path / "notes.json"
    f.write_text(json.dumps(dict(tasks=[judgment(q, "mech-logistic-growth")])))
    r = invoke("--file", p, "--reader", f, "--brief")
    assert r.returncode == 0 and q in r.stdout and "mech-logistic-growth" in r.stdout
    f.write_text('{"tasks":null}')
    r = invoke("--file", p, "--reader", f)
    assert r.returncode == 2 and json.loads(r.stderr)["status"] == "ERROR" and not r.stdout


def test_external_contract_rejected_before_opening(tmp_path):
    project = tmp_path / "project"
    (project / "contracts").mkdir(parents=True)
    (tmp_path / "external.json").write_text("{}")
    (project / "contracts/problem.json").symlink_to(tmp_path / "external.json")
    with pytest.raises(ValueError, match="inside the project"):
        audit_files(project, tmp_path / "absent.json", project=True)


def test_bundled_example():
    r = audit_files(ROOT / "assets/reader-question.txt", ROOT / "assets/reader-example.json")
    assert r["by_status"] == {"SAME_FIRST": 1} and r["tasks"][0]["reader_order"][0]["pending"]
