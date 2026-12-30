#!/usr/bin/env python3
"""Read-only screening of stand-alone MCM questions (no initialized project).

For any contest or file-bound review use match_tasks.py --root instead.
No file paths or instructions in an input question are executed.
"""
import argparse
import json
import hashlib
from pathlib import Path
import sys

from query_models import validate_cards, unique_object, reject_constant, nonfinite
from match_tasks import task_routes, dependency_plan, task_id, brief, routing_resources
from task_scope import inventory
from workplan import draft
from obligations import review
from math_evidence import RULE_DIGEST

_META = {'id', 'problem_id', 'title', 'language', 'contest', 'problem', 'year'}
_TASK = {
    'kind',
    'structure',
    'output_types',
    'method_facts',
    'dependencies',
    'excluded_methods',
    'deliverables',
    'acceptance',
    'forecast_evidence',
    'source_anchor',
}


def check_fields(row, allowed):
    extra = set(row) - allowed
    if extra:
        raise ValueError('Unrecognized stand-alone fields: ' + ', '.join(sorted(map(str, extra))))
    if 'id' in row and 'problem_id' in row and row['id'] != row['problem_id']:
        raise ValueError('Conflicting id and problem_id')


def documents(data):
    if isinstance(data, str):
        return [dict(id='Q1', text=data)]
    if isinstance(data, list):
        return data
    if not isinstance(data, dict):
        raise ValueError('Supply text or a JSON object or array')
    if any(x in data for x in ('statement_files', 'clause_source', 'requirements', 'freeze_id')):
        raise ValueError('Use match_tasks.py --root for an existing file-bound project')
    if data.get('contest', 'MCM') != 'MCM' or data.get('problem') not in ('A', 'B', 'C', None):
        raise ValueError('This screen supports MCM A-C only')
    if 'questions' in data and 'tasks' in data:
        raise ValueError('Provide questions or tasks, not both')
    if 'questions' in data or 'tasks' in data:
        check_fields(data, _META | {'questions', 'tasks', 'problem_text'})
        rows = data.get('questions', data.get('tasks'))
        if not isinstance(rows, list):
            raise ValueError('Use an array of questions')
        return rows
    return [data]


def standalone(obj, *, related=False, local_model=None, breakdown=False, compare_file=None):
    rows = documents(obj)
    if not rows or nonfinite(obj):
        raise ValueError('Need at least one question and finite numbers')
    tasks = {}
    for j, r in enumerate(rows, 1):
        if not isinstance(r, dict):
            raise ValueError('One object per question')
        if any(
            k in r for k in ('statement_files', 'clause_source', 'requirements', 'freeze_id', 'requirement_ids')
        ):
            raise ValueError('Use the existing file-bound project instead of discarding its bindings')
        if r.get('contest', 'MCM') != 'MCM' or r.get('problem') not in ('A', 'B', 'C', None):
            raise ValueError('Only MCM A-C questions')
        key = r.get('id', r.get('problem_id', 'Q' + str(j)))
        texts = [r[k] for k in ('request', 'text', 'problem_text') if k in r]
        if any(x in r for x in ('questions', 'tasks')):
            raise ValueError('Flatten nested lists explicitly before independent screening')
        check_fields(r, _META | _TASK | {'text', 'request', 'problem_text'})
        if not texts or any(not isinstance(t, str) or not t.strip() or t != texts[0] for t in texts):
            raise ValueError('Provide exactly one unambiguous question text')
        task = {k: r[k] for k in r if k in _TASK}
        task.update(id=key, request=texts[0])
        key = task_id(task)
        if key in tasks:
            raise ValueError('Duplicate question identifier')
        tasks[key] = task
    graph, ancestors, loops = dependency_plan(tasks)
    folder = Path(__file__).resolve().parents[1] / 'assets'
    source = (folder / 'catalog.json').read_bytes()
    cards = json.loads(source.decode('utf-8'), object_pairs_hook=unique_object, parse_constant=reject_constant)[
        'cards'
    ]
    validate_cards(cards)
    index = {c['id']: c for c in cards}
    initial = {k: task_routes(t, index, cards) for k, t in tasks.items()}
    coupled = {s for block in loops for s in block}
    product = []
    for key, t in tasks.items():
        parents = [
            initial[k] for k in graph[key] if k not in coupled and not initial[k]['communication_output']
        ]
        item = task_routes(t, index, cards, parents) if parents and key not in coupled else initial[key]
        item['source'] = inventory(t['request'])
        if breakdown:
            item['draft_work'] = review(draft(item['source']), item['source'], t, item, cards, index, task_routes)
        item['depends_on'] = graph[key]
        item['affected_if_changed'] = [k for k in tasks if k != key and key in ancestors[k]]
        if key in coupled:
            item['gaps'].append('检测到耦合或循环，先检查联立解法、反馈时序或依赖编号。')
        product.append(item)
    background = (
        obj.get('problem_text') if isinstance(obj, dict) and ('questions' in obj or 'tasks' in obj) else None
    )
    if background is not None and (not isinstance(background, str) or not background.strip()):
        raise ValueError('Provide any shared background as nonempty text')
    report = dict(
        status='NEEDS_REVIEW',
        scope='Standalone MCM A-C screen. Not a frozen problem, solution or verified data source.',
        shared_background=background,
        background_scope='Retained for manual reconciliation. No method facts inferred.',
        catalog_sha256=hashlib.sha256(source).hexdigest(),
        task_routes_sha256=hashlib.sha256((folder / 'task-routes.json').read_bytes()).hexdigest(),
        method_relations_sha256=RULE_DIGEST,
        **routing_resources(),
        coupled_tasks=loops,
        tasks=product,
    )
    if related or local_model is not None:
        from related_questions import enrich

        enrich(report, cards, model_path=local_model)
    if compare_file is not None:
        from compare_choices import append_review

        append_review(report, cards, compare_file)
    return report


def read_file(path):
    path = Path(path)
    # Match task_scope.py's locator exactly, including CRLF and form feeds.
    raw = path.read_bytes().decode('utf-8-sig')

    def parse(v):
        return json.loads(v, object_pairs_hook=unique_object, parse_constant=reject_constant)

    if path.suffix.lower() == '.jsonl':
        return [parse(v) for v in raw.splitlines() if v.strip()]
    return parse(raw) if path.suffix.lower() == '.json' else raw


def main():
    p = argparse.ArgumentParser(description=__doc__)
    args = p.add_mutually_exclusive_group(required=True)
    args.add_argument('--text')
    args.add_argument('--file', type=Path)
    p.add_argument('--brief', action='store_true', help='Read a Markdown brief with per-clause checks')
    p.add_argument(
        '--related', action='store_true', help='Look up bilingual examples in addition to structural rules'
    )
    p.add_argument('--breakdown', action='store_true', help='Suggest separable obligations with source offsets')
    p.add_argument(
        '--compare', type=Path, help='Compare independent method notes with this screen. No ranking changes.'
    )
    p.add_argument('--local-model', type=Path, help='Also compare examples with a verified local E5 checkpoint')
    try:
        options = p.parse_args()
        obj = read_file(options.file) if options.file else options.text
        report = standalone(
            obj,
            related=options.related,
            local_model=options.local_model,
            breakdown=options.breakdown,
            compare_file=options.compare,
        )
        if options.brief:
            print(brief(report))
        else:
            print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
        return 0
    except (
        OSError,
        ImportError,
        UnicodeError,
        ValueError,
        KeyError,
        TypeError,
        RecursionError,
        ArithmeticError,
        RuntimeError,
    ) as err:
        print(json.dumps(dict(status='ERROR', error=str(err)), ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
