"""Test locator fidelity, incompatible mappings, exclusions and mixed objectives."""

from pathlib import Path
import sys, json, hashlib, pytest

LIB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIB / 'scripts'))
from task_scope import inventory, coverage, history_only
from match_tasks import review_project, task_routes, brief

cards = json.loads((LIB / 'assets/catalog.json').read_text())['cards']
idx = {k['id']: k for k in cards}


def task(q, **extra):
    return dict(
        dict(
            id='T',
            kind='model',
            request=q,
            deliverables=['result'],
            acceptance=['check units'],
            dependencies=[],
        ),
        **extra
    )


def inspect(q, **extra):
    return task_routes(task(q, **extra), idx, cards)


def primary(t):
    return [r['card_id'] for r in t['comparison_order']]


@pytest.mark.parametrize(
    'prompt',
    [
        'Explain the preceding forecasts in a newspaper article.',
        'Write a press release for the public summarizing the earlier results.',
        'Give a short letter to your director about the previous ranking.',
        'Prepare a policy brief on cost and risk for city residents.',
        '面向公众撰写一篇短文，解释已经给出的概率预测。',
        '给客户撰写执行摘要，汇报已有的分类。',
    ],
)
def test_writing_never_starts_prediction(prompt):
    r = inspect(prompt, kind='analysis')
    assert r['communication_output'] and not r['routes'] and r['gaps']
    assert not inspect(prompt, kind='communication')['routes']


@pytest.mark.parametrize(
    'q',
    [
        'Estimate total expenditure, then allocate the capacity and write a letter to the manager.',
        '按周预测未来需求，安排班次，撰写给主管的备忘录。',
    ],
)
def test_split_orders(q):
    r = inspect(q, kind='mixed', output_types=['numerical_forecast', 'time_slots'])
    assert len(r['split_review']) >= 2
    assert {'ts-naive', 'opt-milp'} <= set(primary(r))
    assert [x['output'] for x in r['output_review']] == ['numerical_forecast', 'time_slots']


def test_no_disappearing_calculation_in_a_writing_request():
    r = inspect('Write a short memo and calculate the demand forecast.', kind='analysis')
    assert r['routes'] and r['communication_output'] and r['split_review']


@pytest.mark.parametrize(
    'q',
    [
        'Do not use ARIMA. Give a forecast.',
        'Forecast next month without using ARIMA.',
        'Forecast next month. ARIMA is not allowed.',
        '不得采用 ARIMA。预测未来需求。',
        '使用时间序列，但禁止使用「ARIMA」。',
        'Forecast but avoid ARIMA.',
    ],
)
def test_exclusion_is_a_rejection(q):
    r = inspect(q, output_types=['numerical_forecast'])
    assert 'ts-arima' not in primary(r)
    assert 'ts-arima' in r['excluded_methods']
    assert all(
        c['disposition'] == 'REJECTED'
        for t in r['routes']
        for c in t['candidates']
        if c['card_id'] == 'ts-arima'
    )


@pytest.mark.parametrize(
    'q',
    [
        'Forecast using ARIMA rather than SARIMA.',
        'Do not exclude ARIMA when checking a forecast.',
        'A forecast uses ARIMA without future data.',
        'Do not use a future value when fitting ARIMA.',
        'Do not use SARIMA. Forecast with ARIMA.',
        '不禁止使用 ARIMA 预测未来需求。',
        '不排除 ARIMA。请给出时间序列预测。',
    ],
)
def test_negation_scope(q):
    r = inspect(q, output_types=['numerical_forecast'])
    assert 'ts-arima' in primary(r)


def test_id_ban_and_unknown_ids():
    r = inspect('Forecast next month', excluded_methods=['ts-arima', 'ml-tabpfn4'])
    assert not {'ts-arima', 'ml-tabpfn4'} & set(primary(r))
    assert any(c['card_id'] == 'ml-tabpfn4' and c['failed'] for v in r['routes'] for c in v['candidates'])
    for bad in ['ts-arima', ['unknown'], ['ts-arima'] * 2, [{}]]:
        with pytest.raises(ValueError):
            inspect('Estimate', excluded_methods=bad)


def test_present_estimate_not_future():
    for q in [
        '不要预测未来。仅描述时间序列。',
        'Describe past change. Do not forecast.',
        'Only describe trends, no forecasts required.',
    ]:
        assert history_only(q)
        assert 'ts-arima' not in primary(inspect(q, method_facts={'ordered_history': True}))
    assert not history_only('Do not forecast prices but forecast demand.')
    assert not history_only('Forecast future demand. No information is known after the deadline.')


def test_blocked_point_not_replaced_by_an_interval():
    r = inspect(
        'Forecast a total and report prediction intervals',
        output_types=['numerical_forecast', 'uncertainty_band'],
        method_facts={'ordered_history': True, 'forecast_clock': False},
    )
    assert all(not x.startswith('ts-') for x in primary(r))
    assert r['output_review'][0]['status'] == 'NO_PRIMARY'
    assert any('预测起点' in z for z in r['gaps'])


@pytest.mark.parametrize(
    'q',
    [
        'At what price do the options have the same cost?',
        'Compare two policies and give their break-even points.',
        '两种方案成本相同的临界价格是多少？',
    ],
)
def test_crossing_needs_bracket(q):
    r = inspect(q)
    assert r['routes'][0]['topic'] == 'parameter-crossing'
    assert r['comparison_order'][0]['disposition'] == 'CONDITIONAL'
    t = inspect(q, method_facts={'continuous_bracket': False, 'difference_defined': True})
    assert 'num-bisection' not in primary(t) and 'num-symbolic' in primary(t)


def test_causal_claim_and_fixed_operations_are_not_confounded():
    r = inspect(
        'Evaluate an intervention under two service rules.',
        output_types=['service_counterfactual', 'intervention_effect'],
        method_facts={'identification': False, 'panel': True},
    )
    assert 'sim-events' in primary(r)
    assert 'stat-panel-fixed-effects' not in primary(r)


def test_locators_keep_pages_and_decimal_points():
    q = 'Title\n\n1. Find the cost\n   of each item at 1.5 units.\n2. Evaluate the policy.\f请给出上界。撰写一页备忘录。'
    t = inventory(q)
    assert t['text_sha256'] == hashlib.sha256(q.encode()).hexdigest()
    rows = t['clauses']
    assert [r['page'] for r in rows] == [1, 1, 1, 2, 2]
    assert rows[1]['lines'] == [3, 4] and '1.5' in rows[1]['text']
    assert 'audience' in rows[-1]['flags'] and len(t['review_ids']) == 4
    with pytest.raises(ValueError):
        inventory(' ')


def make(root):
    q = '1. Estimate the load.\n2. Write a memo to the mayor.\n3. Use only measured values.\n'
    (root / 'contracts').mkdir()
    (root / 'source.txt').write_text(q)
    (root / 'context.json').write_text(json.dumps(dict(contest='MCM', year=2020, mode='practice', problem='B')))
    f = inventory(q)
    p = dict(
        schema_version=1,
        status='DRAFT',
        tasks=[
            task('Estimate the load', requirement_ids=['R1']),
            task('Write a memo', kind='communication', id='M', requirement_ids=['R2'], dependencies=['T']),
        ],
        requirements=[
            dict(id='R1', anchor='p1', expected='load', role='model', clause_ids=['C001']),
            dict(id='R2', anchor='p1', expected='memo', role='communication', clause_ids=['C002']),
        ],
        statement_files=[dict(path='source.txt', sha256=f['text_sha256'])],
        clause_source=dict(path='source.txt', text_sha256=f['text_sha256']),
    )
    return p


def run(tmp_path, p):
    (tmp_path / 'contracts/problem.json').write_text(json.dumps(p))
    return review_project(tmp_path)


def test_inventory_completeness_does_not_imply_solution_quality(tmp_path):
    p = make(tmp_path)
    a = run(tmp_path, p)
    assert a['coverage']['source_pending'] == ['C003']
    assert 'C003' in brief(a)
    p['context_clauses'] = {'C003': 'Handled in the data restriction record.'}
    b = run(tmp_path, p)
    assert b['coverage']['assigned'] == 2 and not b['coverage']['issues']
    p['tasks'][0]['requirement_ids'] = ['R1', 'R2']
    p['tasks'].pop()
    r = run(tmp_path, p)['coverage']
    assert r['role_conflicts'] == ['R2'] and r['assigned'] == 1


def test_source_change_does_not_silently_reassign_a_clause(tmp_path):
    p = make(tmp_path)
    (tmp_path / 'source.txt').write_text('A new question')
    with pytest.raises(ValueError):
        run(tmp_path, p)


@pytest.mark.parametrize(
    'bad',
    ['unknown', 'duplicate', 'role', 'unreported', 'shadow', 'wrong_hash', 'blank', 'duplicate_requirement'],
)
def test_malformed_correspondence(tmp_path, bad):
    p = make(tmp_path)
    a = p['tasks'][0]
    r = p['requirements'][0]
    if bad == 'unknown':
        a['requirement_ids'] = ['R9']
    if bad == 'duplicate':
        a['requirement_ids'] *= 2
    if bad == 'role':
        r['role'] = 'paper'
    if bad == 'unreported':
        del p['requirements']
    if bad == 'shadow':
        p['context_clauses'] = {'C001': 'not a question'}
    if bad == 'wrong_hash':
        p['clause_source']['text_sha256'] = 'a' * 64
    if bad == 'blank':
        r['expected'] = '  '
    if bad == 'duplicate_requirement':
        p['requirements'].append(r)
    with pytest.raises(ValueError):
        run(tmp_path, p)


def test_missing_acceptance_arises_even_when_mapped(tmp_path):
    p = make(tmp_path)
    p['tasks'][0]['acceptance'] = []
    assert run(tmp_path, p)['coverage']['role_conflicts'] == ['R1']
    p['tasks'][0]['requirement_ids'] = []
    assert run(tmp_path, p)['coverage']['missing'] == ['R1']
