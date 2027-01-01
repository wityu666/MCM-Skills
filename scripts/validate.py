#!/usr/bin/env python3
"""Check bundled skills, model-card integrity and portable resource dependencies.

This is a static package check, not a mathematical, contest or rendering pass.
Only files under the repository's skills directory are inspected.
"""
import argparse
from collections import Counter
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

import yaml

from suite_config import EXPECTED_CARD_COUNT, EXPECTED_SKILLS, MODEL_FAMILIES

LOCAL_PATH = re.compile(r'(?:/(?:Users|Volumes|private|home|Applications)/|/opt/anaconda\w*/|file:(?://|/)|[A-Za-z]:[\\/]Users[\\/])')
EXTERNAL_SKILL = re.compile(r'(?:\$cumcm[-\w]*|cumcm-live-[\w-]+|\$modeling-[\w-]+|\.\./modeling-[\w-]+)')
SKILL_CALL = re.compile(r'\$(mcm-[a-z0-9-]+)\b')
MD_LINK = re.compile(r'(?<!!)\[[^\]]*\]\(([^)]+)\)')
HASH = re.compile(r'[0-9a-f]{64}\Z')
TEXT_SUFFIXES = {'.md', '.json', '.yaml', '.yml', '.py', '.m', '.txt', '.csv', '.tex'}
TESTED_STATUSES = {'PASS', 'TESTED'}
IMPLEMENTATION_SUFFIXES = {'python': {'.py', '.ipynb'}, 'matlab': {'.m', '.mlx'}}


def digest(path):
    hasher = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            hasher.update(block)
    return hasher.hexdigest()


def unique_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError('Duplicate JSON key: ' + name)
        result[name] = value
    return result


def reject_constant(value):
    raise ValueError('Nonfinite JSON value: ' + value)


def finite_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError('Nonfinite JSON value: ' + value)
    return number


def read_json(path, boundary=None):
    if boundary is not None and not path.resolve().is_relative_to(boundary):
        raise ValueError('JSON resource escapes bundled skills')
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object,
                      parse_constant=reject_constant, parse_float=finite_float)


def resolve_resource(base, relative, skills):
    if not isinstance(relative, str) or not relative.strip():
        raise ValueError('Resource path must be a nonempty string')
    if Path(relative).is_absolute() or '\\' in relative:
        raise ValueError('Resource path must be relative')
    path = (base / relative).resolve()
    if not path.is_relative_to(skills):
        raise ValueError('Resource escapes bundled skills: ' + relative)
    if not path.is_file():
        raise ValueError('Missing bundled resource: ' + relative)
    return path


def frontmatter(text):
    if not text.startswith('---\n'):
        raise ValueError('Missing YAML front matter')
    parts = text.split('---', 2)
    if len(parts) != 3:
        raise ValueError('Unterminated YAML front matter')
    value = yaml.safe_load(parts[1])
    if not isinstance(value, dict):
        raise ValueError('Front matter must be an object')
    return value


def evidence_bindings(report, base, skills, identifier, require_tested):
    """Check report hashes without treating their presence as proof of a run."""
    bound_sources = set()
    count = 0
    for key in ['source_files', 'test_files']:
        bindings = report.get(key, [])
        if not isinstance(bindings, list) or (require_tested and not bindings):
            requirement = 'a nonempty array' if require_tested else 'an array'
            raise ValueError(identifier + ' evidence ' + key + ' must be ' + requirement)
        for binding in bindings:
            if not isinstance(binding, dict) or not HASH.fullmatch(str(binding.get('sha256', ''))):
                raise ValueError(identifier + ' invalid evidence hash binding')
            bound_path = resolve_resource(base, binding.get('path'), skills)
            if digest(bound_path) != binding['sha256']:
                raise ValueError(identifier + ' evidence file hash mismatch: ' + binding['path'])
            if key == 'source_files':
                bound_sources.add(bound_path)
            count += 1
    return bound_sources, count


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def text_list(values):
    return isinstance(values, list) and bool(values) and all(map(has_text, values))


def check_guide(card):
    """Every guide must support inspection, even when there is no runnable model."""
    key = card['id']
    if not has_text(card.get('baseline')):
        raise ValueError(key + ' lacks a baseline')
    for field in ('minimum_data', 'assumptions', 'algorithm_steps', 'failure_modes'):
        if not text_list(card.get(field)):
            raise ValueError(key + ' incomplete ' + field)
    math_fields = card.get('mathematics')
    if not isinstance(math_fields, dict):
        raise ValueError(key + ' lacks mathematics')
    for example in [card.get('fallback')] + [math_fields.get(f) for f in ('notation','core','objective_constraints')]:
        if not (has_text(example) or text_list(example)):
            raise ValueError(key + ' has incomplete mathematics or fallback')
    for language in ('python','matlab'):
        info = card.get(language)
        if not isinstance(info, dict) or not all(text_list(info.get(k)) for k in
                                                 ('apis', 'dependencies', 'implementation_notes')):
            raise ValueError(key + ' lacks concrete ' + language + ' implementation guidance')
    for field in ('verification', 'references'):
        if not isinstance(card.get(field), list) or not card[field]:
            raise ValueError(key + ' lacks ' + field)
    for row in card['verification']:
        if not isinstance(row, dict) or not all(has_text(row.get(k)) for k in ('check','method','expected')):
            raise ValueError(key + ' has an incomplete verification procedure')
    for row in card['references']:
        if not isinstance(row, dict) or not has_text(row.get('title')):
            raise ValueError(key + ' lacks a reference title')
        if row.get('evidence') == 'verified_primary':
            if not has_text(row.get('checked_at')) or not has_text(row.get('url')):
                raise ValueError(key + ' verified reference lacks URL or date')
            date.fromisoformat(row['checked_at'])
        elif row.get('evidence') != 'reference_only' or row.get('checked_at') is not None:
            raise ValueError(key + ' unsupported or misdated reference claim')
        elif not (has_text(row.get('url')) or has_text(row.get('source_label'))):
            raise ValueError(key + ' reference has no source')


def check_routes(skills, cards):
    """Cross-check data-driven retrieval without executing code from the bundle."""
    library = skills / 'mcm-modeling-library/assets'
    data = read_json(library/'task-routes.json', skills)
    patterns = resolve_resource(skills, 'mcm-method-retriever/references/pattern-cards.md', skills)
    valid_patterns = set(re.findall(r'^## (P\d+) ', patterns.read_text(encoding='utf-8'), re.M))
    if not isinstance(data, dict) or data.get('schema_version') != 1:
        raise ValueError('Invalid task route schema')
    facts, routes = data.get('facts'), data.get('routes')
    if not isinstance(facts, dict) or not facts or not all(map(has_text, facts.values())):
        raise ValueError('Invalid task condition definitions')
    if not isinstance(routes, list) or not routes:
        raise ValueError('Empty task route list')
    registered = set()
    requirements = {}
    for row in routes:
        if not isinstance(row, dict) or not all(has_text(row.get(k)) for k in ('id','baseline','check','fallback')):
            raise ValueError('Incomplete route definition')
        key = row['id']
        if (key in registered or not text_list(row.get('signals'))
                or len(set(row['signals']))!=len(row['signals'])):
            raise ValueError('Invalid or repeated route ' + key)
        for field in ('unless', 'context_any'):
            if field in row and not text_list(row[field]):
                raise ValueError('Invalid signal filter for ' + key)
        if set(row['signals']).intersection(row.get('context_any', [])):
            raise ValueError('A context cue cannot repeat a trigger for ' + key)
        if 'additional_conditions' in row:
            extra = row['additional_conditions']
            if not text_list(extra) or len(extra) != len(set(extra)) or not set(extra) <= facts.keys():
                raise ValueError('Unknown or repeated route-level condition for ' + key)
        registered.add(key)
        if not isinstance(row.get('pattern_ids'), list) or not set(row['pattern_ids']) <= valid_patterns:
            raise ValueError('Unknown method pattern for ' + key)
        if not isinstance(row.get('methods'), list) or not row['methods']:
            raise ValueError('Missing route methods for ' + key)
        seen = set()
        for item in row['methods']:
            cid = item.get('card') if isinstance(item, dict) else None
            if cid not in cards or cid in seen:
                raise ValueError('Unknown or duplicate route card in ' + key)
            seen.add(cid)
            req = item.get('requires')
            if not isinstance(req, list) or not set(req) <= facts.keys():
                raise ValueError('Unknown task condition in ' + key)
            mode = item.get('role', 'candidate')
            if mode not in {'candidate','baseline','diagnostic','contrast','relaxation'}:
                raise ValueError('Unknown route role in ' + key)
            identity = (cid, mode)
            if requirements.setdefault(identity, set(req)) != set(req):
                raise ValueError('Inconsistent route conditions for ' + cid)
    outputs = data.get('outputs')
    if not isinstance(outputs, dict) or not outputs:
        raise ValueError('Missing output types')
    for key, types in outputs.items():
        if (not has_text(key) or not text_list(types) or not set(types) <= registered
                or len(types)!=len(set(types))):
            raise ValueError('Unresolved modeling output type ' + key)
    gaps = data.get('gaps', [])
    if not isinstance(gaps, list):
        raise ValueError('Knowledge gaps must be a list')
    available_routes = {r['id']:r for r in routes}
    for gap in gaps:
        if (not isinstance(gap, dict) or not has_text(gap.get('id')) or gap['id'] in registered
                or not has_text(gap.get('note')) or not text_list(gap.get('signals'))
                or not text_list(gap.get('context_any'))):
            raise ValueError('Invalid knowledge gap')
        registered.add(gap['id'])
        associated = available_routes.get(gap.get('route'))
        if (not associated or not all(associated.get(k)==gap[k] for k in ('signals','context_any'))
                or not all(m['requires'] for m in associated['methods'])):
            raise ValueError('Missing or inconsistent physical baseline for ' + gap['id'])
    if not {'review_budget','comparable_scores','comparable_windows','cost_calendar',
            'ordered_motion','shift_invariant','switching_account','nonanticipative_law',
            'stage_separable','control_history','action_grid','continuous_bracket',
            'difference_defined','forecast_clock','additive_series',
            'orthogonal_outline','episode_list','planar_mesh','thermal_inputs_2d',
            'attendance_model','recourse_terms','full_choice_sets','single_choice',
            'rank_rule','focal_exit','joint_shares',
            'reporting_scope','observation_window','transition_evidence','local_operator',
            'outcome_time','stable_denominators','transfer_law','pair_results',
            'event_clock','sample_design','physical_domain','network_sites','feasible_labels',
            'energy_model','at_risk','supported_history','identification','intervention_timing',
            'conserved_total','simplex','ordered_history','scenario_probabilities',
            'integer_decisions','continuous_only','continuous_mechanism','trip_rules',
            'nonnegative_edges','transfer_calendar','linearizable','divisible_flow'} <= facts.keys():
        raise ValueError('Missing condition for the task screening logic')
    return len(routes)


def check_coverage(skills, cards):
    base = skills/'mcm-modeling-library/assets'
    source = read_json(base/'material-index.json', skills)['candidate_records']
    records = read_json(base/'source-coverage.json', skills)
    names = {s['candidate_id']:s['name'] for s in source}
    rows = records['records']
    ids = {r['candidate_id'] for r in rows}
    if not names or len(source) != len(names) or ids != names.keys() or len(ids) != len(rows):
        raise ValueError('Source and coverage IDs differ or repeat')
    if dict(Counter(r['coverage_state'] for r in rows)) != records.get('counts'):
        raise ValueError('Source coverage totals differ')
    for row in rows:
        key = row['candidate_id']
        expected = {name:cards[name][0]['knowledge_level'] for name in row['guide_card_ids']}
        if names[key] != row['name'] or expected != row['guide_levels']:
            raise ValueError('Source and guide level mismatch for ' + key)
    return len(ids)


def check_rank_data(path, skills, cards):
    """Validate release resources as data without importing package code."""
    d = read_json(resolve_resource(path.parent, path.name, skills), skills)
    labels = ['review', 'solve', 'write']

    def number(v):
        return type(v) in (int, float) and abs(v) <= 100 and math.isfinite(v)

    def vector(a):
        return isinstance(a, list) and len(a) == 3 and all(number(v) for v in a)

    if not isinstance(d, dict):
        raise ValueError('Expected a routing parameter object')
    if path.name == 'delivery-type.json':
        if (d.keys() != {'schema', 'classes', 'weights', 'offset'} or d['classes'] != labels
                or type(d['schema']) is not int or d['schema'] != 1 or not vector(d['offset'])
                or not isinstance(d['weights'], dict) or not d['weights']):
            raise ValueError('Invalid delivery-type schema')
        for term, coefficients in d['weights'].items():
            if (not vector(coefficients)
                    or not (re.fullmatch(r'[a-z]+(?: [a-z]+)?|[\u3400-\u9fff](?: [\u3400-\u9fff]){0,2}|@[QCESD]\d+', term)
                            or term.startswith('edge ') and term[5:].isalpha())):
                raise ValueError('Invalid delivery term or coefficient')
        return {'delivery_terms': len(d['weights'])}
    if (d.keys() != {'version', 'methods', 'terms', 'labels', 'bias'} or d['labels'] != labels
            or type(d['version']) is not int or d['version'] not in (1, 2, 3, 4) or not vector(d['bias'])
            or not isinstance(d['terms'], dict) or not d['terms'] or not text_list(d['methods'])
            or len(set(d['methods'])) != len(d['methods']) or not set(d['methods']) <= cards.keys()):
        raise ValueError('Invalid transfer-weight schema or unknown catalog ID')
    for term, item in d['terms'].items():
        if (not (re.fullmatch(r'[a-z]{2,}(?: [a-z]{2,})?|[\u3400-\u9fff]{1,3}|[#=∑√×≤≥±^%⇒²~→∫]', term)
                 or d['version'] in (2, 3, 4) and re.fullmatch(r'~[a-z]{4}', term))
                or not isinstance(item, list) or len(item) != 3 or not number(item[0]) or item[0] < 1
                or not vector(item[1]) or not isinstance(item[2], list)):
            raise ValueError('Invalid transfer feature')
        previous = -1
        for pair in item[2]:
            if (not isinstance(pair, list) or len(pair) != 2 or type(pair[0]) is not int
                    or not previous < pair[0] < len(d['methods']) or not number(pair[1])):
                raise ValueError('Invalid transfer index or coefficient')
            previous = pair[0]
    return {'transfer_terms': len(d['terms']), 'transfer_methods': len(d['methods'])}


def validate(root):
    root = Path(root).resolve()
    skills = root / 'skills'
    errors = []
    counts = {'skills': 0, 'cards': 0, 'relative_links': 0, 'skill_calls': 0,
              'implementation_bindings': 0, 'evidence_bindings': 0}

    def record(path, message):
        try:
            name = path.relative_to(root).as_posix()
        except ValueError:
            name = '<outside repository>'
        errors.append({'file': name, 'error': str(message)})

    if not skills.is_dir() or skills.is_symlink():
        record(skills, 'skills must be a real directory')
        return {'status': 'FAIL', 'scope': 'STATIC_PACKAGE_CHECK', 'counts': counts, 'errors': errors}
    folders = {path.name: path for path in skills.iterdir() if path.is_dir() and not path.is_symlink()}
    if set(folders) != set(EXPECTED_SKILLS):
        record(skills, 'Skill names differ; missing=' + ','.join(sorted(set(EXPECTED_SKILLS) - set(folders))) +
               '; extra=' + ','.join(sorted(set(folders) - set(EXPECTED_SKILLS))))
    counts['skills'] = len(folders)

    for path in skills.rglob('*'):
        if path.is_symlink():
            record(path, 'Symlink resource is not self-contained')
            continue
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeError) as error:
            record(path, error)
            continue
        if LOCAL_PATH.search(text):
            record(path, 'Machine-specific path found')
        if EXTERNAL_SKILL.search(text):
            record(path, 'Dependency on an unbundled/general or CUMCM skill found')
        for name in SKILL_CALL.findall(text):
            counts['skill_calls'] += 1
            if name not in folders:
                record(path, 'Unbundled skill call: ' + name)
        if path.suffix == '.md':
            for raw in MD_LINK.findall(text):
                target = raw.strip()
                if target.startswith('<'):
                    target = target[1:].split('>', 1)[0]
                else:
                    target = target.split(' ', 1)[0]
                parsed = urlsplit(target)
                if parsed.scheme == 'file':
                    record(path, 'Local file URI is not portable: ' + target)
                    continue
                if parsed.scheme or parsed.netloc or target.startswith('#'):
                    continue
                relative = unquote(parsed.path)
                if not relative:
                    continue
                try:
                    resolve_resource(path.parent, relative, skills)
                    counts['relative_links'] += 1
                except (OSError, ValueError) as error:
                    record(path, error)
        if path.suffix == '.json':
            try:
                read_json(path, skills)
            except (OSError, ValueError, RecursionError) as error:
                record(path, error)

    for name, folder in folders.items():
        try:
            skill_path = resolve_resource(folder, 'SKILL.md', skills)
            meta = frontmatter(skill_path.read_text(encoding='utf-8'))
            if meta.get('name') != name:
                raise ValueError('Front-matter name must match the folder')
            if not isinstance(meta.get('description'), str) or not meta['description'].strip():
                raise ValueError('description must be nonempty text')
            if not re.fullmatch(r'[a-z0-9-]{1,64}', name):
                raise ValueError('Invalid skill name')
            ui_path = resolve_resource(folder, 'agents/openai.yaml', skills)
            ui = yaml.safe_load(ui_path.read_text(encoding='utf-8'))
            if not isinstance(ui, dict) or not isinstance(ui.get('interface'), dict):
                raise ValueError('Agent UI must contain an interface object')
            for key in ['display_name', 'short_description', 'default_prompt']:
                value = ui['interface'].get(key)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError('Agent UI needs nonempty ' + key)
            if '$' + name not in ui['interface']['default_prompt']:
                raise ValueError('default_prompt must name this skill')
        except (OSError, ValueError, yaml.YAMLError, UnicodeError) as error:
            record(folder, error)

    family_cards = {}
    card_sources = []
    for family in MODEL_FAMILIES:
        references = skills / ('mcm-modeling-' + family) / 'references'
        card_sources.append((family, references / 'cards.json'))
        supplementary = references / 'supplemental-cards.json'
        if supplementary.exists():
            card_sources.append((family, supplementary))
    for family, path in card_sources:
        try:
            cards = read_json(path, skills)
            if not isinstance(cards, list):
                raise ValueError('Family model cards must be an array')
            for card in cards:
                if not isinstance(card, dict) or not isinstance(card.get('id'), str) or not card['id'].strip():
                    raise ValueError('Each card needs a nonempty id')
                identifier = card['id']
                if identifier in family_cards:
                    raise ValueError('Duplicate card id: ' + identifier)
                if card.get('family') != family:
                    raise ValueError('Wrong family for ' + identifier)
                for key in ['name', 'purpose', 'kind', 'knowledge_level']:
                    if not isinstance(card.get(key), str) or not card[key].strip():
                        raise ValueError(identifier + ' needs nonempty ' + key)
                if card['kind'] not in {'model', 'method', 'solver', 'auxiliary'}:
                    raise ValueError(identifier + ' has an unknown model-card kind')
                if card['knowledge_level'] not in {'INDEXED_ONLY', 'THEORY_GUIDE_REVIEWED',
                                                   'REFERENCE_IMPL_TESTED', 'REAL_CASE_REPRODUCED'}:
                    raise ValueError(identifier + ' has an unknown knowledge level')
                check_guide(card)
                family_cards[identifier] = (card, path)
                implementation = card.get('reference_implementation')
                if implementation is not None:
                    source = resolve_resource(path.parent.parent, implementation, skills)
                    counts['implementation_bindings'] += 1
                else:
                    source = None
                evidence = card.get('implementation_evidence', {})
                tested_languages = set()
                if isinstance(evidence, dict):
                    for language in ['python', 'matlab']:
                        item = evidence.get(language)
                        if not isinstance(item, dict):
                            if isinstance(item, str) and item in TESTED_STATUSES:
                                raise ValueError(identifier + ' claims tested implementation without a bundled report')
                            continue
                        implementation_source = source
                        if 'path' in item:
                            implementation_source = resolve_resource(path.parent.parent, item['path'], skills)
                        claims_tested = item.get('status') in TESTED_STATUSES
                        report_name = item.get('report', item.get('evidence'))
                        if claims_tested and not report_name:
                            raise ValueError(identifier + ' claims tested implementation without a bundled report')
                        if report_name:
                            report_path = resolve_resource(path.parent.parent, report_name, skills)
                            report = read_json(report_path, skills)
                            if not isinstance(report, dict):
                                raise ValueError(identifier + ' evidence report must be an object')
                            if claims_tested:
                                if report.get('status') not in TESTED_STATUSES:
                                    raise ValueError(identifier + ' tested claim needs a passing evidence report')
                                if not isinstance(report.get('scope'), str) or not report['scope'].strip():
                                    raise ValueError(identifier + ' tested report needs nonempty scope')
                                tests = report.get('tests')
                                if not isinstance(tests, int) or isinstance(tests, bool) or tests <= 0:
                                    raise ValueError(identifier + ' tested report needs a positive integer test count')
                                runtime = report.get('runtime', {})
                                if not isinstance(runtime, dict) or not isinstance(runtime.get(language), str) or not runtime[language].strip():
                                    raise ValueError(identifier + ' tested report lacks ' + language + ' runtime evidence')
                                if implementation_source is None or implementation_source.suffix not in IMPLEMENTATION_SUFFIXES[language]:
                                    raise ValueError(identifier + ' tested ' + language + ' claim needs a matching implementation source')
                            bound_sources, binding_count = evidence_bindings(
                                report, path.parent.parent, skills, identifier, claims_tested)
                            counts['evidence_bindings'] += binding_count
                            if claims_tested:
                                if implementation_source not in bound_sources:
                                    raise ValueError(identifier + ' tested report does not bind its ' + language + ' implementation source')
                                if 'tests' in item and (type(item['tests']) is not int or item['tests'] != report['tests']):
                                    raise ValueError(identifier + ' card and report test counts differ')
                                if identifier == 'ts-chronos3':
                                    binding = report.get('offline_inference', {})
                                    proof = resolve_resource(path.parent.parent, binding.get('path'), skills)
                                    detail = read_json(proof, skills)
                                    if (binding.get('sha256') != digest(proof) or detail.get('status') != 'PASS'
                                            or detail.get('adapter_sha256') != digest(implementation_source)
                                            or detail.get('script_sha256') != digest(resolve_resource(
                                                path.parent.parent, 'tests/verify_chronos_tiny.py', skills))):
                                        raise ValueError('Stale or missing offline inference evidence')
                                tested_languages.add(language)
                        declared_hash = item.get('source_sha256')
                        if declared_hash is not None:
                            if implementation_source is None or not HASH.fullmatch(str(declared_hash)) or digest(implementation_source) != declared_hash:
                                raise ValueError(identifier + ' implementation source hash mismatch')
                if card['knowledge_level'] in {'REFERENCE_IMPL_TESTED', 'REAL_CASE_REPRODUCED'} and not tested_languages:
                    raise ValueError(identifier + ' tested knowledge level needs current tested implementation evidence')
        except (OSError, ValueError, TypeError, AttributeError, RecursionError) as error:
            record(path, error)

    for name in ['mcm-modeling-library','mcm-modeling-paper-writing','mcm-modeling-time-series',
                 'mcm-data-researcher','mcm-modeling-numerical','mcm-result-verifier']:
        diagnostic = name in {'mcm-data-researcher','mcm-modeling-numerical','mcm-result-verifier'}
        report_path = skills / name / 'tests' / (
            'diagnostic_evidence.json' if diagnostic else
            'clock_evidence.json' if name=='mcm-modeling-time-series' else 'release_evidence.json')
        try:
            details = read_json(report_path, skills)
            if (not isinstance(details, dict) or details.get('status') != 'PASS'
                    or type(details.get('tests')) is not int or details['tests'] <= 0):
                raise ValueError('Invalid tool regression evidence')
            evidence_bindings(details, skills/name, skills, name, True)
            for key, glob in [('source_files','scripts/*.py'), ('test_files','tests/test_*.py')]:
                required = {p.relative_to(skills/name).as_posix() for p in (skills/name).glob(glob)}
                if name == 'mcm-modeling-library' and key == 'source_files':
                    required.update('assets/' + f for f in (
                        'delivery-type.json', 'transfer-weights.json', 'catalog.json',
                        'task-routes.json', 'question-examples.json', 'method-relations.txt'))
                if not required <= {entry['path'] for entry in details[key]}:
                    raise ValueError('Tool evidence omits a bundled source or regression test')
        except (OSError, ValueError, TypeError, RecursionError) as error:
            record(report_path, error)

    # This supplement extends a tested calibration card without superseding its original scope.
    base = skills / 'mcm-modeling-inverse'
    supplement = base / 'tests/maturity_profile_evidence.json'
    try:
        report = read_json(supplement, skills)
        if (not isinstance(report, dict) or report.get('status') != 'PASS'
                or type(report.get('tests')) is not int or report['tests'] <= 0):
            raise ValueError('Invalid age-response regression evidence')
        evidence_bindings(report, base, skills, 'maturity_profile', True)
        for category, required in [
            ('source_files', {'scripts/maturity_profile.py', 'scripts/profile_calibration.py'}),
            ('test_files', {'tests/test_maturity_profile.py'}),
        ]:
            if not required <= {r['path'] for r in report[category]}:
                raise ValueError('Incomplete age-response regression evidence')
    except (OSError, ValueError, TypeError, RecursionError) as error:
        record(supplement, error)

    for name, filename, checker in [('task_routes','task-routes.json',check_routes),
                                    ('source_records','source-coverage.json',check_coverage)]:
        try:
            counts[name] = checker(skills, family_cards)
        except (OSError, ValueError, TypeError, AttributeError, KeyError, RecursionError) as error:
            record(skills/'mcm-modeling-library/assets'/filename, error)

    for filename in ['delivery-type.json', 'transfer-weights.json']:
        parameter = skills/'mcm-modeling-library/assets'/filename
        try:
            counts.update(check_rank_data(parameter, skills, family_cards))
        except (OSError, ValueError, TypeError, ArithmeticError, RecursionError) as error:
            record(parameter, error)
    example_path = skills/'mcm-modeling-library/assets/question-examples.json'
    try:
        data = read_json(example_path, skills)
        if not isinstance(data,dict) or data.get('schema') != 1 or not isinstance(data.get('examples'),list):
            raise ValueError('Invalid bilingual examples')
        examples=data['examples']
        seen=set()
        for r in examples:
            if (not isinstance(r,dict) or set(r)!={'id','en','zh'} or not all(map(has_text,r.values())) or
                    not re.search('[一-龥]',r['zh']) or not re.search('[a-zA-Z]',r['en']) or
                    r['id'] not in family_cards or r['id']in seen):
                raise ValueError('Invalid or repeated example ID or language')
            seen.add(r['id'])
        if set(family_cards)!=seen:
            raise ValueError('Unpaired method examples')
        counts['example_pairs']=len(seen)
    except (OSError, ValueError, TypeError, AttributeError, RecursionError) as error:
        record(example_path,error)
    relation_path=skills/'mcm-modeling-library/assets/method-relations.txt'
    try:
        source=resolve_resource(relation_path.parent,relation_path.name,skills)
        facts=read_json(relation_path.with_name('task-routes.json'),skills)['facts']
        relations=set()
        known=set()
        for line in source.read_text(encoding='utf-8').splitlines():
            if line.startswith('#') or not line:
                continue
            parts=line.split(' / ')
            header=parts[0].split()
            if (not 3<=len(parts)<=9 or not header or header[0] not in family_cards or line in relations
                    or not set(header[1:])<=facts.keys() or len(header)!=len(set(header))
                    or any(not has_text(x) or re.compile(x,re.I).search('') for x in parts[1:])):
                raise ValueError('Malformed or repeated mathematical relation')
            known.add(header[0])
            relations.add(line)
        if not known:
            raise ValueError('Empty mathematical relation table')
        counts['relation_rows']=len(relations)
        counts['relation_cards']=len(known)
    except (OSError, ValueError, TypeError, AttributeError, RecursionError, KeyError, re.error) as error:
        record(relation_path,error)
    compatibility = skills/'mcm-modeling-library/tests/octave_compatibility.json'
    try:
        report = read_json(compatibility, skills)
        if (report.get('status') != 'PASS' or not report.get('runtime','').startswith('GNU OCTAVE ')
                or report.get('matlab_status') != 'NOT_EXECUTED' or not text_list(report.get('tests'))):
            raise ValueError('Unexpected Octave compatibility record')
        expected_files = {p.relative_to(skills).as_posix() for p in skills.glob('mcm-*/*/*.m')}
        if set(report['files_sha256']) != expected_files:
            raise ValueError('Octave report must bind each bundled MATLAB file')
        for relative, expected in report['files_sha256'].items():
            path = resolve_resource(skills, relative, skills)
            if path.suffix != '.m' or digest(path) != expected:
                raise ValueError('Octave compatibility file hash mismatch: ' + relative)
        if not report['files_sha256']:
            raise ValueError('No files bound to Octave compatibility record')
        counts['octave_files'] = len(report['files_sha256'])
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RecursionError) as error:
        record(compatibility, error)

    catalog_path = skills / 'mcm-modeling-library/assets/catalog.json'
    try:
        catalog = read_json(catalog_path, skills)
        if not isinstance(catalog, dict) or not isinstance(catalog.get('cards'), list):
            raise ValueError('Catalog must be an object with cards')
        cards = catalog['cards']
        counts['cards'] = len(cards)
        if len(cards) != EXPECTED_CARD_COUNT or len(family_cards) != EXPECTED_CARD_COUNT:
            raise ValueError('Expected exactly ' + str(EXPECTED_CARD_COUNT) + ' model cards')
        seen = set()
        for card in cards:
            if not isinstance(card, dict) or not isinstance(card.get('id'), str):
                raise ValueError('Catalog card needs a string id')
            identifier = card['id']
            if identifier in seen or identifier not in family_cards:
                raise ValueError('Duplicate or unknown catalog id: ' + identifier)
            seen.add(identifier)
            original, original_path = family_cards[identifier]
            source = resolve_resource(skills, card.get('card_source'), skills)
            if source != original_path:
                raise ValueError('Wrong family-card source: ' + identifier)
            if card.get('card_source_sha256') != digest(source):
                raise ValueError('Stale family-card hash: ' + identifier)
            content = {key: value for key, value in card.items() if key not in {'card_source', 'card_source_sha256'}}
            if content != original:
                raise ValueError('Catalog content differs from family card: ' + identifier)
        actual_counts = {
            'cards': len(cards),
            'families': dict(Counter(card['family'] for card in cards)),
            'kinds': dict(Counter(card['kind'] for card in cards)),
            'knowledge_levels': dict(Counter(card['knowledge_level'] for card in cards)),
        }
        if catalog.get('counts') != actual_counts:
            raise ValueError('Catalog counts differ from actual cards')
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as error:
        record(catalog_path, error)
    return {'status': 'PASS' if not errors else 'FAIL', 'scope': 'STATIC_PACKAGE_CHECK',
            'counts': counts, 'errors': errors}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1],
                        help='Repository root containing skills/')
    args = parser.parse_args(argv)
    try:
        result = validate(args.root)
    except (OSError, ValueError) as error:
        result = {'status': 'FAIL', 'scope': 'STATIC_PACKAGE_CHECK', 'errors': [{'error': str(error)}]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['status'] == 'PASS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
