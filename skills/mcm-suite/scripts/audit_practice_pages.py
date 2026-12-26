#!/usr/bin/env python3
"""Read-only page accounting for a historical MCM practice project.

This report is never a live, bilingual or submission preflight. A reader must
determine section identity from the final rendered pages and historical rules.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from artifact_safety import read_json, safe_path
from freeze_artifacts import digest
from pypdf import PdfReader
from pypdf.errors import PdfReadError

SPECIAL = {'letter','guide','memo','advertising','brief','poster','article'}
SECTIONS = {'summary','contents','solution','references','appendix','ai'} | SPECIAL
EXEMPTIBLE = {'references','appendix','ai'}


def _text(x):
    return isinstance(x, str) and bool(x.strip())


def _integer(x, minimum=1):
    return type(x) is int and x >= minimum


def _file(root, ref):
    if (not isinstance(ref, dict) or not _text(ref.get('path'))
            or Path(ref['path']).is_absolute() or '..' in Path(ref['path']).parts):
        raise ValueError('Project-relative path required')
    path = safe_path(root, ref['path'])
    if not path.is_file() or digest(path) != ref.get('sha256'):
        raise ValueError('Missing or changed file ' + ref['path'])
    return path


def count_pages(policy, labels):
    if not isinstance(policy,dict) or set(policy) != {'anchor','total_limit','solution_limit','excluded','required'}:
        raise ValueError('Expected precise policy fields and statement anchor')
    if not _text(policy['anchor']):
        raise ValueError('Provide statement page and rule location')
    for k in ('total_limit','solution_limit'):
        if policy[k] is not None and not _integer(policy[k]):
            raise ValueError('Limit must be a positive integer or unknown')
    required = policy['required']
    if (not isinstance(required,dict) or not set(required) <= SECTIONS or
            required.get('summary') != [1,1] or 'solution' not in required):
        raise ValueError('Require exactly one summary and a solution')
    if not isinstance(labels,list) or not labels or not all(
            _text(x) and x in SECTIONS for x in labels):
        raise ValueError('Unknown or missing page kind')
    exempt = policy['excluded']
    if (not isinstance(exempt,dict) or not set(exempt) <= EXEMPTIBLE or
            not all(_text(v) for v in exempt.values())):
        raise ValueError('Every allowed exclusion needs its own source evidence')
    count = Counter(labels)
    issues = []
    if labels[0] != 'summary':
        issues.append('Summary must be first')
    for section, spec in required.items():
        if (not isinstance(spec,list) or len(spec)!=2 or not _integer(spec[0])
                or (spec[1] is not None and not _integer(spec[1],spec[0]))):
            raise ValueError('Require positive min and max or null')
        if count[section]<spec[0] or (spec[1] is not None and count[section]>spec[1]):
            issues.append('Count out of range for ' + section)
    if 'ai' in labels and any(x!='ai' for x in labels[labels.index('ai'):]):
        issues.append('AI pages must be last')
    for kind in sorted(SPECIAL | {'references','appendix'}):
        if kind in labels:
            begin = labels.index(kind)
            if any(x!=kind for x in labels[begin:begin+count[kind]]):
                issues.append('Noncontiguous section ' + kind)
    counted = sum(n for k,n in count.items() if k not in exempt)
    # A separate solution cap includes the contents even when the report
    # author chose to place contents on a page of its own.
    solution = count['contents'] + count['solution']
    if policy['total_limit'] is not None and counted > policy['total_limit']:
        issues.append('Counted total exceeds limit')
    if policy['solution_limit'] is not None and solution > policy['solution_limit']:
        issues.append('Solution exceeds separate limit')
    return dict(status='OUT_OF_BOUNDS' if issues else (
        'PARTIAL_RULES' if policy['total_limit'] is None else 'COUNTS_WITHIN_DECLARED_LIMITS'),
        issues=issues, physical=len(labels), counted=counted, solution=solution, sections=dict(count))


def audit(root, review):
    root = Path(root).resolve(strict=True)
    context = read_json(safe_path(root,'context.json'))
    if (not isinstance(context,dict) or context.get('contest')!='MCM'
            or context.get('problem') not in ('A','B','C')
            or not _integer(context.get('year'),1985)
            or context.get('mode') not in ('practice','reproduce')):
        raise ValueError('Dated historical MCM A-C practice or reproduction required')
    review_path = safe_path(root,review)
    r = read_json(review_path)
    if (not isinstance(r,dict) or type(r.get('year')) is not int or r['year']!=context['year']
            or r.get('problem')!=context['problem'] or r.get('language') not in ('en','zh')):
        raise ValueError('Bind the review to this year, problem and language')
    statement = _file(root, r.get('statement'))
    paper = _file(root, r.get('pdf'))
    if statement.samefile(paper):
        raise ValueError('Statement and practice paper must differ')
    pdf = PdfReader(str(paper))
    if pdf.is_encrypted:
        raise ValueError('Encrypted paper')
    labels = r.get('pages')
    if not isinstance(labels,list) or len(labels)!=len(pdf.pages):
        raise ValueError('One listed section per physical PDF page is required')
    result = count_pages(r.get('policy'),labels)
    return dict(scope='historical_page_accounting_only', official_submission='NOT_SUBMITTED',
                year=context['year'],problem=context['problem'],language=r['language'],
                statement_sha256=digest(statement),pdf_sha256=digest(paper),
                review_sha256=digest(review_path),**result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--review',required=True)
    args = parser.parse_args()
    try:
        result = audit(args.root,args.review)
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        return int(bool(result['issues']))
    except (ValueError,TypeError,OSError,RecursionError,PdfReadError) as exc:
        print(json.dumps({'error':str(exc)}),file=sys.stderr)
        return 2


if __name__=='__main__':
    raise SystemExit(main())
