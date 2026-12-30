#!/usr/bin/env python3
"""Independently check a reader's judgment against a repeatable local screen.

The reader must see only the questions and the mathematical catalog before
writing the notes. The caller supplies the reader, this script never sends
requests, searches the internet or reads evaluation labels.
"""
import argparse
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys

from compare_choices import compare
from method_contrasts import contrast, next_checks
from intake import read_file, standalone
from match_tasks import review_project
from query_models import reject_constant, unique_object

LIB = Path(__file__).resolve().parents[1]
SUPPORT = {"CONDITIONS_OPEN", "SAME_CARD", "DIFFERENT"}
FIXED = {"REUSE", "COMMUNICATION"}
NOTES = ("target", "source", "relation", "baseline", "disproof")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip()) and value.strip() == value


def _mapping(rows):
    result = {}
    if not isinstance(rows, list) or not rows:
        raise ValueError("Provide complete independent readings")
    for t in rows:
        if not isinstance(t, dict) or not _nonempty(t.get("task_id")) or t["task_id"] in result:
            raise ValueError("Expected one unique record per question")
        result[t["task_id"]] = t
    return result


def reconcile(screen, readings, cards):
    """Do not combine answer keys or change the original comparison order."""
    proposals = _mapping(readings)
    auto = _mapping(screen["tasks"])
    if proposals.keys() != auto.keys():
        raise ValueError("Question identifiers differ")
    out = []
    for key, item in auto.items():
        note = proposals[key]
        if note.get("request") != item["request"]:
            raise ValueError("Question text differs for " + key)
        if not all(_nonempty(note.get(k)) for k in NOTES) or note["source"] not in item["request"]:
            raise ValueError("Incomplete or unanchored judgment for " + key)
        role, routine = note.get("work_review"), item["work_review"]
        names = note.get("comparison_order")
        if role not in FIXED | {"CANDIDATES", "MANUAL_REVIEW", "INSUFFICIENT", "MIXED_REVIEW"}:
            raise ValueError("Unrecognized reader role")
        if not isinstance(names, list) or any(
            not isinstance(x, dict) or not _nonempty(x.get("card_id")) for x in names
        ):
            raise ValueError("Bad reader method list")
        ids = [w["card_id"] for w in names]
        if len(ids) != len(set(ids)) or (role == "CANDIDATES") != bool(ids):
            raise ValueError("Role or repeated candidate conflict")
        entries = []
        for cid in ids:
            proposal = {k: note[k] for k in NOTES}
            proposal.update(task_id=key, method=cid)
            record = compare(screen, cards, [proposal])[0]
            entries.append(record)
        fixed_order = [r["card_id"] for r in item["comparison_order"]]
        if role in FIXED or routine in FIXED:
            status = "NO_NEW_WORK" if role == routine and not fixed_order else "ROLE_CONFLICT"
        elif routine in ("MIXED_REVIEW", "INSUFFICIENT") or role != "CANDIDATES":
            status = "RECHECK_SCOPE"
        elif routine not in {"CANDIDATES", "MANUAL_REVIEW"}:
            status = "RECHECK_SCOPE"
        elif not entries or entries[0]["status"] not in SUPPORT:
            status = "RECHECK_CONDITIONS"
        elif not fixed_order:
            status = "UNMATCHED_REVIEW"
        elif ids[0] != fixed_order[0]:
            status = "DIFFERENT_FIRST"
        else:
            status = "SAME_FIRST"
        eligible = status in {"SAME_FIRST", "UNMATCHED_REVIEW", "DIFFERENT_FIRST"}
        # Keep ranks, including any positions that failed a check. Never
        # silently backfill a rejected first choice with a lower option.
        positions = [
            dict(
                rank=j,
                card_id=m,
                state=record["status"],
                pending=eligible and record["status"] in SUPPORT,
            )
            for j, (m, record) in enumerate(zip(ids, entries), 1)
        ]
        out.append(
            dict(
                task_id=key,
                request=item["request"],
                screen_role=routine,
                reader_role=role,
                screen_order=fixed_order,
                reader_order=positions,
                status=status,
                reader_evidence={s: note[s] for s in NOTES},
                review=entries,
            )
        )
    for row in out:
        row["checks_for_decision"] = next_checks(row)
    return dict(
        status="NEEDS_REVIEW",
        scope="Independent proposal check. No automatic adoption or rescoring.",
        by_status=dict(sorted(Counter(q["status"] for q in out).items())),
        tasks=out,
    )


def catalog_view(cards):
    columns = ("id", "name", "family", "purpose", "minimum_data", "assumptions", "mathematics")
    return [{k: card[k] for k in columns} for card in cards]


def brief(result):
    lines = ["# 独立读题与初筛复核", "", "保留两条判断，尚未批准采用任何方法。"]
    if result.get("project_warning"):
        lines.append(result["project_warning"])
        lines.extend(result["warnings"])
    for row in result["tasks"]:
        e = row["reader_evidence"]
        lines.extend(
            [
                "",
                "## " + row["task_id"] + "　" + row["status"],
                "",
                "待求量　" + e["target"],
                "原文　" + e["source"],
                "独立判断　"
                + row["reader_role"]
                + "　"
                + "、".join(m["card_id"] for m in row["reader_order"]),
                "脚本原序　" + row["screen_role"] + "　" + "、".join(row["screen_order"]),
                "关系　" + e["relation"],
                "基准　" + e["baseline"],
                "可证伪的检验　" + e["disproof"],
            ]
        )
        lines.extend(row["checks_for_decision"])
        for j, note in enumerate(row["review"], 1):
            lines.append(
                f"- 第 {j} 项　"
                + note["status"]
                + "　"
                + "。".join(
                    dict.fromkeys(s.rstrip("。") for s in note["failed"] + note["missing"] + note["checks"])
                )
            )
    for item in result.get("changes", []):
        lines.extend(["## 条件对照　" + " / ".join(item["ids"]), "核对状态　" + item["status"]])
        if item.get("bridge"):
            lines.append(item["bridge"])
    return "\n\n".join(line for line in lines if line)


def audit_files(questions, notes, *, project=False):
    """Repeat screening on supplied raw questions, avoiding editable report fields."""
    if project:
        root = questions.resolve(strict=True)
        candidate = (root / "contracts/problem.json").resolve(strict=True)
        if not candidate.is_relative_to(root):
            raise ValueError("The problem contract must be inside the project")
    source = questions / "contracts/problem.json" if project else questions
    question_bytes, raw, book = (q.read_bytes() for q in (source, notes, LIB / "assets/catalog.json"))
    data = json.loads(
        raw.decode("utf-8-sig"), object_pairs_hook=unique_object, parse_constant=reject_constant
    )
    catalog = json.loads(
        book.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant
    )
    screen = review_project(questions) if project else standalone(read_file(questions))
    if not isinstance(data, dict) or "tasks" not in data:
        raise ValueError("Reader notes must contain tasks")
    if (
        digest(book) != screen["catalog_sha256"]
        or source.read_bytes() != question_bytes
        or notes.read_bytes() != raw
        or project
        and digest(question_bytes) != screen["problem_sha256"]
    ):
        raise ValueError("Inputs changed during reconciliation")
    result = reconcile(screen, data["tasks"], catalog["cards"])
    result.update(
        questions_sha256=digest(question_bytes),
        notes_sha256=digest(raw),
        catalog_sha256=digest(book),
        method_relations_sha256=screen["method_relations_sha256"],
        delivery_type_sha256=screen["delivery_type_sha256"],
        transfer_weights_sha256=screen["transfer_weights_sha256"],
        task_routes_sha256=screen["task_routes_sha256"],
    )
    if project:
        result.update(
            context_sha256=screen["context_sha256"],
            warnings=screen["warnings"],
            unresolved=screen["unresolved"],
            coupled_tasks=screen["coupled_tasks"],
        )
        if screen["warnings"] or screen["coupled_tasks"] or screen["unresolved"]:
            result["project_warning"] = "核对合同、输入和任务依赖后再决定是否采用。"
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--file", type=Path, help="Raw text or intake JSON/JSONL")
    mode.add_argument("--root", type=Path, help="Existing MCM practice or contest root")
    mode.add_argument(
        "--catalog", action="store_true", help="Print only the mathematical catalog, no ranked results"
    )
    p.add_argument("--brief", action="store_true", help="Show the reasons for each disagreement")
    p.add_argument("--reader", type=Path, help="Independent JSON notes, top-level tasks")
    p.add_argument(
        "--contrast",
        nargs=2,
        action="append",
        metavar=("LEFT", "RIGHT"),
        help="Compare two task IDs after independent reading. Repeat for further pairs.",
    )
    args = p.parse_args()
    try:
        if args.catalog:
            if args.reader or args.brief or args.contrast:
                p.error("--catalog does not read notes or produce a brief")
            data = json.loads(
                (LIB / "assets/catalog.json").read_text(encoding="utf-8"),
                object_pairs_hook=unique_object,
                parse_constant=reject_constant,
            )
            out = catalog_view(data["cards"])
        else:
            if not args.reader:
                p.error("Supply --reader for a comparison")
            out = audit_files(args.root or args.file, args.reader, project=args.root is not None)
            if args.contrast:
                by_id = _mapping(out["tasks"])
                if any(q not in by_id for pair in args.contrast for q in pair):
                    raise ValueError("Use existing task IDs in each comparison")
                if len({frozenset(pair) for pair in args.contrast}) != len(args.contrast):
                    raise ValueError("Do not repeat a pair in either order")
                out["changes"] = [contrast([by_id[a], by_id[b]]) for a, b in args.contrast]
        print(brief(out) if args.brief else json.dumps(out, ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, TypeError, ValueError, KeyError, ArithmeticError, RecursionError) as err:
        print(json.dumps(dict(status="ERROR", error=str(err)), ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
