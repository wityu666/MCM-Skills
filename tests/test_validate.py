"""Tamper a private package copy to exercise integrity and portability failures."""
import json
import hashlib
from pathlib import Path
import shutil
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from validate import validate

REPOSITORY = Path(__file__).resolve().parents[1]


@pytest.fixture
def private_package(tmp_path):
    destination = tmp_path / 'repository'
    shutil.copytree(REPOSITORY / 'skills', destination / 'skills',
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.pytest_cache'))
    return destination


@pytest.mark.parametrize('rule', [
    'not-a-card / temperature / update',
    'disc-mst not_a_fact / roads / connect',
    'disc-mst / only-one',
    'disc-mst / a / b|',
    'disc-mst / ([ / c',
])
def test_relation_table_requires_known_cards_facts_and_nondegenerate_evidence(private_package,rule):
    p=private_package/'skills/mcm-modeling-library/assets/method-relations.txt'
    p.write_text(rule+'\n')
    report=validate(private_package)
    assert report['status']=='FAIL'
    assert any(r['file'].endswith('assets/method-relations.txt')for r in report['errors'])


@pytest.mark.parametrize('change', ['unbound', 'invalid_count', 'untested'])
def test_maturity_evidence_is_current(private_package, change):
    where = private_package / 'skills/mcm-modeling-inverse/tests/maturity_profile_evidence.json'
    record = json.loads(where.read_text())
    if change == 'unbound':
        record['source_files'] = record['source_files'][1:]
    elif change == 'invalid_count':
        record['tests'] = True
    else:
        record['status'] = 'UNTESTED'
    where.write_text(json.dumps(record))
    decision = validate(private_package)
    assert decision['status'] == 'FAIL'
    assert any(x['file'].endswith(where.name) for x in decision['errors'])


def test_real_bundle_is_valid():
    result = validate(REPOSITORY)
    assert result['status'] == 'PASS', result['errors']
    assert result['counts']['skills'] == 26
    assert result['counts']['cards'] == 252
    assert result['counts']['implementation_bindings'] == 64
    assert result['counts']['source_records'] == 326
    assert result['counts']['task_routes'] == 223
    assert result['counts']['example_pairs'] == 252
    assert result['counts']['octave_files'] == 192
    for section, names in {
        'mcm-result-verifier':['guarded_issue'],
        'mcm-modeling-statistics':['count_bands','target_checks'],
        'mcm-modeling-discrete':['cyclic_menu'],
        'mcm-modeling-simulation':['group_deadline'],
        'mcm-modeling-time-series':['annual_references','panel_trend','trend_check','trajectory_budget'],
    }.items():
        for name in names:
            for suffix in ('.py','.m'):
                assert (REPOSITORY/'skills'/section/'scripts'/(name+suffix)).is_file()
                assert (REPOSITORY/'skills'/section/'tests'/('test_'+name+suffix)).is_file()
    assert (REPOSITORY/'skills/mcm-modeling-statistics/scripts/score_bands.m').is_file()
    assert (REPOSITORY/'skills/mcm-modeling-inverse/scripts/maturity_profile.m').is_file()
    assert (REPOSITORY/'skills/mcm-result-verifier/scripts/domain_transfer.m').is_file()
    assert result['counts']['relation_rows'] == 1332
    assert result['counts']['relation_cards'] == 246
    assert result['counts']['delivery_terms'] == 5634
    assert result['counts']['transfer_terms'] == 138572
    assert result['counts']['transfer_methods'] == 252
    assert (REPOSITORY/'skills/mcm-modeling-time-series/scripts/commuter_path.m').is_file()
    assert (REPOSITORY/'skills/mcm-modeling-time-series/tests/test_commuter_path.m').is_file()
    resources = json.loads((REPOSITORY/'skills/mcm-modeling-library/assets/task-routes.json').read_text())
    assert len(resources['outputs']) == 204 and len(resources['facts']) == 210
    assert resources['outputs']['local_action_menu'] != resources['outputs']['successive_actions']
    assert resources['outputs']['review_priority'] != resources['outputs']['class_label']
    assert resources['outputs']['within_unit_trend'] != resources['outputs']['monitoring_measures']
    assert resources['outputs']['observed_onset'] != resources['outputs']['first_occurrence']
    assert resources['outputs']['reported_threshold_time'] != resources['outputs']['threshold_time']


@pytest.mark.parametrize('path', [
    'mcm-modeling-control/scripts/local_menu.py',
    'mcm-modeling-library/scripts/task_scope.py',
    'mcm-modeling-library/scripts/intake.py',
    'mcm-modeling-library/scripts/evidence_review.py',
    'mcm-modeling-library/scripts/related_questions.py',
    'mcm-modeling-library/scripts/target_mode.py',
    'mcm-modeling-library/scripts/relations.py',
    'mcm-modeling-library/scripts/workplan.py',
    'mcm-modeling-library/scripts/compare_choices.py',
    'mcm-modeling-library/assets/independent-example.json',
    'mcm-result-verifier/scripts/path_audit.py',
    'mcm-result-verifier/scripts/previous_windows.py',
    'mcm-result-verifier/scripts/previous_windows.m',
    'mcm-modeling-time-series/scripts/phase_bridge.py',
    'mcm-modeling-time-series/scripts/levels.py',
    'mcm-modeling-time-series/scripts/change_path.m',
    'mcm-modeling-library/scripts/local_similarity.py',
    'mcm-modeling-library/assets/question-examples.json',
    'mcm-result-verifier/scripts/forecast_stability.py',
    'mcm-result-verifier/scripts/verify_answer_map.py',
    'mcm-result-verifier/scripts/forecast_stability.m',
    'mcm-modeling-control/scripts/local_menu.m',
    'mcm-modeling-library/scripts/query_models.py',
    'mcm-modeling-library/scripts/match_tasks.py',
    'mcm-modeling-paper-writing/scripts/check_claims.py',
    'mcm-modeling-time-series/tests/verify_chronos_tiny.py',
    'mcm-modeling-mechanisms/scripts/battery_cutoff.m',
    'mcm-data-researcher/scripts/panel_counts.py',
    'mcm-data-researcher/tests/test_panel_counts.m',
    'mcm-modeling-numerical/scripts/local_stability.py',
    'mcm-modeling-numerical/tests/test_local_stability.py',
    'mcm-result-verifier/scripts/decision_checks.py',
    'mcm-result-verifier/scripts/decision_checks.m',
    'mcm-result-verifier/scripts/domain_transfer.m',
    'mcm-result-verifier/scripts/domain_transfer.py',
    'mcm-result-verifier/tests/test_domain_transfer.py',
    'mcm-modeling-inverse/scripts/maturity_profile.py',
    'mcm-modeling-inverse/scripts/maturity_profile.m',
    'mcm-modeling-inverse/tests/test_maturity_profile.py',
])
def test_changed_tool_or_reference_is_not_certified_by_old_reports(private_package, path):
    p = private_package / 'skills' / path
    p.write_bytes(p.read_bytes() + b'\n')
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any('hash mismatch' in e['error'] for e in result['errors'])


def test_contradictory_matching_prerequisites_fail(private_package):
    p = private_package / 'skills/mcm-modeling-library/assets/task-routes.json'
    data = json.loads(p.read_text())
    route = next(r for r in data['routes'] if r['id']=='transport')
    next(m for m in route['methods'] if m['card']=='opt-milp')['requires'].remove('linearizable')
    p.write_text(json.dumps(data))
    assert any('Inconsistent route conditions' in e['error'] for e in validate(private_package)['errors'])


@pytest.mark.parametrize('kind,expected',[
    ('output','Unresolved modeling output type'),('context','Invalid signal filter'),
    ('gap','Invalid knowledge gap'), ('duplicated','Invalid or repeated route'),
    ('fact','Missing condition')])
def test_broken_topic_index_is_rejected(private_package,kind,expected):
    p = private_package/'skills/mcm-modeling-library/assets/task-routes.json'
    data = json.loads(p.read_text())
    if kind=='output':data['outputs']['new']=['sentinel-missing']
    if kind=='context':data['routes'][0]['context_any']=[]
    if kind=='gap':data['gaps'][0]['note']=' '
    if kind=='duplicated':data['routes'][0]['signals'].append(data['routes'][0]['signals'][0])
    if kind=='fact':del data['facts']['intervention_timing']
    p.write_text(json.dumps(data))
    assert any(expected in e['error'] for e in validate(private_package)['errors'])


def test_source_level_cannot_overstate_guide(private_package):
    p = private_package / 'skills/mcm-modeling-library/assets/source-coverage.json'
    data = json.loads(p.read_text())
    record = next(r for r in data['records'] if r['guide_card_ids'])
    record['guide_levels'][record['guide_card_ids'][0]] = 'REAL_CASE_REPRODUCED'
    p.write_text(json.dumps(data))
    assert any('guide level mismatch' in e['error'] for e in validate(private_package)['errors'])


def test_unrelated_source_hash_does_not_replace_offline_run(private_package):
    p = private_package / 'skills/mcm-modeling-time-series/tests/chronos_tiny_run.json'
    data = json.loads(p.read_text())
    data['adapter_sha256'] = '0' * 64
    p.write_text(json.dumps(data))
    assert any('offline inference evidence' in e['error'] for e in validate(private_package)['errors'])


@pytest.mark.parametrize('text,expected', [
    ('\n[missing](references/not-present.md)\n', 'Missing bundled resource'),
    ('\n[escape](../../outside.md)\n', 'escapes bundled skills'),
    ('\nUse $mcm-not-installed.\n', 'Unbundled skill call'),
    ('\nUse $cumcm-live-python-coder.\n', 'Dependency on an unbundled'),
    ('\nRead /Users/example/private/model.py.\n', 'Machine-specific path'),
])
def test_nonportable_dependency_rejected(private_package, text, expected):
    path = private_package / 'skills/mcm-suite/SKILL.md'
    path.write_text(path.read_text(encoding='utf-8') + text, encoding='utf-8')
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any(expected in error['error'] for error in result['errors'])


def test_changed_implementation_invalidates_evidence(private_package):
    path = private_package / 'skills/mcm-modeling-discrete/assets/discrete_reference.py'
    path.write_text(path.read_text(encoding='utf-8') + '\n# Changed source\n', encoding='utf-8')
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any('hash mismatch' in error['error'] for error in result['errors'])


def test_missing_current_evidence_rejected(private_package):
    family = private_package / 'skills/mcm-modeling-evaluation'
    cards = json.loads((family / 'references/cards.json').read_text())
    tested = next(card for card in cards if card['knowledge_level'] == 'REFERENCE_IMPL_TESTED')
    path = family / tested['implementation_evidence']['python']['report']
    path.unlink()
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any('Missing bundled resource' in error['error'] for error in result['errors'])


@pytest.mark.parametrize('change,expected', [
    (lambda report: {}, 'passing evidence report'),
    (lambda report: {**report, 'status': 'FAIL'}, 'passing evidence report'),
    (lambda report: {**report, 'scope': ' '}, 'nonempty scope'),
    (lambda report: {**report, 'tests': 0}, 'positive integer test count'),
    (lambda report: {**report, 'tests': True}, 'positive integer test count'),
    (lambda report: {**report, 'tests': 1.5}, 'positive integer test count'),
    (lambda report: {**report, 'runtime': {}}, 'python runtime evidence'),
    (lambda report: {**report, 'source_files': []}, 'source_files must be a nonempty array'),
    (lambda report: {**report, 'test_files': []}, 'test_files must be a nonempty array'),
])
def test_tested_claim_requires_actual_report_metadata(private_package, change, expected):
    path = private_package / 'skills/mcm-modeling-evaluation/tests/release_evidence.json'
    report = json.loads(path.read_text(encoding='utf-8'))
    path.write_text(json.dumps(change(report)), encoding='utf-8')
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any(expected in error['error'] for error in result['errors'])


def test_tested_report_must_bind_the_declared_implementation(private_package):
    family = private_package / 'skills/mcm-modeling-evaluation'
    path = family / 'tests/release_evidence.json'
    report = json.loads(path.read_text(encoding='utf-8'))
    other_file = family / 'tests/test_entropy_topsis.py'
    # A valid hash for a different bundled file does not test the declared source.
    report['source_files'] = [{'path': 'tests/test_entropy_topsis.py',
                               'sha256': hashlib.sha256(other_file.read_bytes()).hexdigest()}]
    path.write_text(json.dumps(report), encoding='utf-8')
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any('does not bind its python implementation source' in error['error']
               for error in result['errors'])


def edit_family_and_catalog(repository, family_name, edit):
    """Keep catalog integrity valid so evidence regressions exercise their own gate."""
    path = repository / ('skills/mcm-modeling-' + family_name) / 'references/cards.json'
    cards = json.loads(path.read_text(encoding='utf-8'))
    for card in cards:
        edit(card)
    path.write_text(json.dumps(cards), encoding='utf-8')
    by_id = {card['id']: card for card in cards}
    catalog_path = repository / 'skills/mcm-modeling-library/assets/catalog.json'
    catalog = json.loads(catalog_path.read_text(encoding='utf-8'))
    for index, card in enumerate(catalog['cards']):
        if card['id'] in by_id:
            catalog['cards'][index] = {**by_id[card['id']], 'card_source': card['card_source'],
                                       'card_source_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    catalog_path.write_text(json.dumps(catalog), encoding='utf-8')


@pytest.mark.parametrize('replacement', [{}, {'python': 'NOT_RUN'}, None])
def test_tested_knowledge_grade_needs_current_evidence(private_package, replacement):
    def edit(card):
        if card['knowledge_level'] == 'REFERENCE_IMPL_TESTED':
            card['implementation_evidence'] = replacement
    edit_family_and_catalog(private_package, 'evaluation', edit)
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any('tested knowledge level needs current tested implementation evidence' in error['error']
               for error in result['errors'])


def test_python_report_cannot_supply_matlab_execution_evidence(private_package):
    def edit(card):
        if card['knowledge_level'] == 'REFERENCE_IMPL_TESTED':
            card['implementation_evidence']['matlab'] = dict(card['implementation_evidence']['python'])
    edit_family_and_catalog(private_package, 'evaluation', edit)
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any('matlab runtime evidence' in error['error'] for error in result['errors'])


def test_language_runtime_label_alone_does_not_change_source_language(private_package):
    report_path = private_package / 'skills/mcm-modeling-evaluation/tests/release_evidence.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    report['runtime']['matlab'] = 'R2026a'
    report_path.write_text(json.dumps(report), encoding='utf-8')
    def edit(card):
        if card['knowledge_level'] == 'REFERENCE_IMPL_TESTED':
            card['implementation_evidence']['matlab'] = dict(card['implementation_evidence']['python'])
    edit_family_and_catalog(private_package, 'evaluation', edit)
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any('matlab claim needs a matching implementation source' in error['error']
               for error in result['errors'])


def test_matlab_source_must_be_bound_by_its_report(private_package):
    family = private_package / 'skills/mcm-modeling-mechanisms'
    report_path = family / 'tests/release_evidence.json'
    report = json.loads(report_path.read_text(encoding='utf-8'))
    report['runtime']['matlab'] = 'R2026a'
    report_path.write_text(json.dumps(report), encoding='utf-8')
    def edit(card):
        if card['id'] == 'mech-heat-diffusion-cn':
            matlab = card['implementation_evidence']['matlab']
            matlab.update({'status': 'PASS', 'report': 'tests/release_evidence.json'})
    edit_family_and_catalog(private_package, 'mechanisms', edit)
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any('does not bind its matlab implementation source' in error['error']
               for error in result['errors'])


def test_stale_catalog_hash_rejected(private_package):
    path = private_package / 'skills/mcm-modeling-library/assets/catalog.json'
    payload = json.loads(path.read_text(encoding='utf-8'))
    payload['cards'][0]['card_source_sha256'] = '0' * 64
    path.write_text(json.dumps(payload), encoding='utf-8')
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any('Stale family-card hash' in error['error'] for error in result['errors'])


def test_duplicate_json_keys_rejected(private_package):
    path = private_package / 'skills/mcm-modeling-library/assets/catalog.json'
    path.write_text('{"cards": [], "cards": []}', encoding='utf-8')
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any('Duplicate JSON key' in error['error'] for error in result['errors'])


@pytest.mark.parametrize('fault', ['unknown','duplicate','empty','new_field','wrong_language','no_pair'])
def test_lookup_or_condition_corruption(private_package,fault):
    assets = private_package/'skills/mcm-modeling-library/assets'
    if fault in ('unknown','duplicate','empty'):
        src = assets/'task-routes.json'
        value = json.loads(src.read_bytes())
        row = next(r for r in value['routes'] if r.get('additional_conditions'))
        one = row['additional_conditions'][0]
        row['additional_conditions'] = {'unknown':['bogus'], 'duplicate':[one,one], 'empty':[]}[fault]
        fragment = 'route-level condition'
    else:
        src = assets/'question-examples.json'
        value = json.loads(src.read_bytes())
        first = value['examples'][0]
        fragment = 'example ID or language'
        if fault=='new_field':
            first['score'] = 100
        elif fault=='wrong_language':
            first['zh'] = 'Missing original language'
        else:
            value['examples'].pop()
            fragment = 'Unpaired method examples'
    src.write_text(json.dumps(value),encoding='utf-8')
    result = validate(private_package)
    assert result['status']=='FAIL'
    assert any(fragment in e['error'] for e in result['errors'])


def test_external_symlink_is_rejected_without_reading_target(private_package, tmp_path, monkeypatch):
    external = tmp_path / 'private-external.json'
    external.write_text('{"private": "not package data"}', encoding='utf-8')
    path = private_package / 'skills/mcm-modeling-control/references/cards.json'
    path.unlink()
    path.symlink_to(external)
    original = Path.read_text

    def guarded_read(candidate, *args, **kwargs):
        if candidate.resolve() == external.resolve():
            raise AssertionError('Validator attempted to read outside the package')
        return original(candidate, *args, **kwargs)

    monkeypatch.setattr(Path, 'read_text', guarded_read)
    result = validate(private_package)
    assert result['status'] == 'FAIL'
    assert any('Symlink resource' in error['error'] for error in result['errors'])
    assert any('escapes bundled skills' in error['error'] for error in result['errors'])

@pytest.mark.parametrize('file', ['transfer-weights.json','delivery-type.json'])
@pytest.mark.parametrize('change', ['unbound','stale','structure'])
def test_routing_parameter_data_is_bound_and_checked(private_package,file,change):
    lib=private_package/'skills/mcm-modeling-library'
    report=lib/'tests/release_evidence.json'
    p=lib/'assets'/file
    d=json.loads(report.read_text())
    row=next(r for r in d['source_files'] if r['path']=='assets/'+file)
    if change=='unbound':
        d['source_files'].remove(row)
    elif change=='stale':
        p.write_bytes(p.read_bytes()+b' ')
    else:
        obj=json.loads(p.read_text())
        if file.startswith('transfer'):
            obj['methods'][0]='unknown-method-unauthorized'
        else:
            obj['offset']=[0,0,True]
        p.write_text(json.dumps(obj))
        row['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
    report.write_text(json.dumps(d))
    z=validate(private_package)
    assert z['status']=='FAIL'
    match=file if change=='structure' else 'release_evidence.json'
    assert any(t['file'].endswith(match) for t in z['errors'])
