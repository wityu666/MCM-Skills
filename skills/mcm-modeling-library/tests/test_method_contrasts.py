"""Separate checks from grades and verify exact input handling, including CLI paths."""

from pathlib import Path
import copy, json, subprocess, sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from method_contrasts import PAIRS, TESTS, next_checks, contrast
from reconcile import audit_files

CARDS = {c["id"] for c in json.loads((ROOT / "assets/catalog.json").read_bytes())["cards"]}


def item(a, b, ident="x", status="DIFFERENT_FIRST"):
    return dict(
        task_id=ident,
        screen_order=[a] if a else [],
        reader_order=[dict(card_id=b)] if b else [],
        status=status,
    )


def test_all_pairs_distinct():
    assert len(PAIRS) == len(TESTS)
    assert all(len(k) == 2 and k <= CARDS for k in TESTS)


@pytest.mark.parametrize("a,b,test", PAIRS)
def test_direction_does_not_change_question(a, b, test):
    x = item(a, b)
    y = item(b, a, "y")
    original = copy.deepcopy([x, y])
    assert next_checks(x) == next_checks(y) == [test] and test.strip()
    result = contrast([x, y])
    assert result["screen_changed"] and result["reader_changed"] and result["bridge"] == test
    assert result["status"] == "COMPARE"
    assert [x, y] == original


def test_change_requires_both_answers():
    x = item("disc-dijkstra", "disc-dijkstra", status="SAME_FIRST")
    y = item("disc-dijkstra", "disc-bellman-ford", "b")
    z = contrast([x, y])
    assert z["same_screen_first"] and z["status"] == "DISAGREE_ON_CHANGE"
    assert z["bridge"] and z["reader_changed"]
    k = contrast([x, item(None, "disc-bellman-ford", "b", "UNMATCHED_REVIEW")])
    assert k["status"] == "SCREEN_INCOMPLETE" and k["screen_changed"] is None
    assert k["same_screen_first"] is None
    for params in ([x, x], [x], [], None):
        with pytest.raises(ValueError):
            contrast(params)


@pytest.mark.parametrize("status", ["ROLE_CONFLICT", "RECHECK_SCOPE", "RECHECK_CONDITIONS", "NO_NEW_WORK"])
def test_blocked_comparison(status):
    z = contrast(
        [item("disc-dijkstra", "disc-dijkstra"), item("disc-dijkstra", "disc-bellman-ford", "b", status)]
    )
    assert z["status"] == "RECHECK_SCOPE" and z["bridge"] is None


def test_cli_contrast_preserves_order_and_unknowns(tmp_path):
    q = tmp_path / "questions.jsonl"
    n = tmp_path / "notes.json"
    lines = [{"id": "a", "text": "请计算本次加总的数量。"}, {"id": "b", "text": "请计算另一组的数量。"}]
    q.write_text("".join(json.dumps(t) + "\n" for t in lines))
    rows = [
        dict(
            task_id=t["id"],
            request=t["text"],
            source=t["text"],
            target="任务量",
            relation="求数值目标",
            disproof="核查采样间隔",
            baseline="比较原始水平",
            work_review="CANDIDATES",
            comparison_order=[dict(card_id=cid)],
        )
        for t, cid in zip(lines, ["num-finite-difference", "num-quadrature"])
    ]
    n.write_text(json.dumps(dict(tasks=rows)))
    expected = audit_files(q, n)

    def cli(*args):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(ROOT / "scripts/reconcile.py"),
                "--file",
                str(q),
                "--reader",
                str(n),
                "--contrast",
                *args,
            ],
            text=True,
            capture_output=True,
            timeout=40,
        )

    run = cli("a", "b")
    assert run.returncode == 0, run.stderr
    data = json.loads(run.stdout)
    assert data.pop("changes")[0]["bridge"] == TESTS[frozenset(["num-finite-difference", "num-quadrature"])]
    assert expected == data
    assert cli("a", "a").returncode and cli("a", "outside").returncode
    assert cli("a", "b", "--contrast", "b", "a").returncode
