#!/usr/bin/env python3
"""Trace each planned MCM requirement to evidence and passages in BOTH final papers.

Checks file identity, declared coverage and literal positions, never semantics,
correctness, completeness of the original plan, or contest eligibility.
A read-only supplement to the claim and numeric verifiers.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from verify_reported_values import _blocks, _bound, _norm, _path, _reject, _unique


def parse(data):
    return json.loads(data.decode('utf-8-sig'), object_pairs_hook=_unique,
                      parse_constant=_reject, parse_float=finite)


def finite(value):
    from math import isfinite
    result = float(value)
    if not isfinite(result):
        raise ValueError('Nonfinite number')
    return result


def require(value, message):
    if not value:
        raise ValueError(message)


def label(value):
    return isinstance(value, str) and bool(value) and value == value.strip()


def mapping(d, fields, label):
    require(isinstance(d, dict) and set(d) == set(fields), 'Invalid fields in '+label)


def verify(root, manifest):
    root = Path(root).resolve(strict=True)
    mapping(manifest, {'plan','documents','sources','answers'}, 'manifest')
    _, plan_bytes = _bound(root, manifest['plan'])
    plan = parse(plan_bytes)
    require(isinstance(plan, dict), 'Expected an object for the plan')
    keys = [k for k in ('requirements','criteria') if k in plan]
    require(len(keys) == 1, 'Keep one authoritative array of requirements')
    items = plan[keys[0]]
    require(isinstance(items, list) and items, 'Empty requirement plan')
    agenda = {}
    for q in items:
        require(isinstance(q, dict) and label(q.get('id')) and q['id'] not in agenda,
                'Missing or duplicate requirement ID')
        goal = q.get('expected', q.get('expectation'))
        require(label(goal), 'Missing expected answer for '+q['id'])
        agenda[q['id']] = goal

    # An answer cannot be its own source, even via another path or an alias.
    used = {hashlib.sha256(plan_bytes).hexdigest()}
    docs, sources = {}, set()
    for group in ['documents','sources']:
        registry = manifest[group]
        require(isinstance(registry, dict), 'Invalid registry '+group)
        for key, binding in registry.items():
            require(label(key) and key not in docs, 'Missing or reused artifact name')
            is_doc = group == 'documents'
            fields = {'path','sha256','language'} if is_doc else {'path','sha256'}
            mapping(binding, fields, key)
            path, data = _bound(root, {k:binding[k] for k in ('path','sha256')})
            digest = binding['sha256']
            require(data and digest not in used, 'Empty or aliased artifact '+key)
            used.add(digest)
            if is_doc:
                language = binding['language']
                require(language in ('zh','en'), 'Use zh or en')
                docs[key] = language, [_norm(s) for s in _blocks(path, data)]
            else:
                sources.add(key)

    answers = manifest['answers']
    require(isinstance(answers, list), 'Provide an answer array')
    seen, detail = set(), []
    for row in answers:
        require(isinstance(row, dict) and label(row.get('id')), 'Invalid answer ID')
        key = row['id']
        require(key in agenda and key not in seen, 'Unknown or repeated answer '+key)
        seen.add(key)
        state = row.get('state')
        require(state in ('answered','conditional','gap'), 'Unknown state for '+key)
        fields = {'id','state','boundary'}
        if state != 'gap':
            fields.update({'answer','locations','evidence'})
        mapping(row, fields, key)
        require(label(row['boundary']), 'Specify the boundary or reason for '+key)
        if state != 'gap':
            require(label(row['answer']), 'Empty answer '+key)
            refs = row['evidence']
            require(isinstance(refs,list) and refs and all(label(x) and x in sources for x in refs)
                    and len(refs) == len(set(refs)), 'Missing or repeated evidence for '+key)
            mapping(row['locations'], {'en','zh'}, key+' locations')
            for lang, loc in row['locations'].items():
                mapping(loc, {'document','at','text'}, key+' '+lang)
                name, pos, token = loc['document'], loc['at'], loc['text']
                require(label(name) and name in docs and docs[name][0] == lang,
                        'Unknown or wrong-language document for '+key)
                blocks = docs[name][1]
                require(type(pos) is int and 1 <= pos <= len(blocks), 'Invalid location '+key)
                require(label(token) and _norm(token) in blocks[pos-1],
                        'Passage not found for '+key+' '+lang)
        detail.append(dict(expected=agenda[key], **row))
    missing = [x for x in agenda if x not in seen]
    counts = Counter(r['state'] for r in detail)
    return {
        'scope':'Declared links and literal locations only. Check meaning, units, limits and inputs independently.',
        'status':'INCOMPLETE' if missing or counts['gap'] else 'LINKS_VERIFIED',
        'plan':manifest['plan'], 'planned':len(agenda), 'missing':missing,
        'counts':{k:counts[k] for k in ('answered','conditional','gap')},
        'linked':counts['answered']+counts['conditional'], 'items':detail
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--manifest', required=True)
    options = p.parse_args()
    try:
        root = options.root.resolve(strict=True)
        data = _path(root, options.manifest).read_bytes()
        response = verify(root, parse(data))
        response['map_sha256'] = hashlib.sha256(data).hexdigest()
        print(json.dumps(response, ensure_ascii=False, allow_nan=False, indent=2))
        return 0 if response['status'] == 'LINKS_VERIFIED' else 1
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, RecursionError,
            ImportError, BadZipFile, ParseError, ArithmeticError) as exc:
        print(json.dumps({'status':'ERROR','error':str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
