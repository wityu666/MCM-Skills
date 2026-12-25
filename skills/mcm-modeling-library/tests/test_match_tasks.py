"""Actual contract handoffs: source drift, sparse facts, scope, feedback, mixed tasks."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

import pytest

LIBRARY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIBRARY / 'scripts'))
from match_tasks import review_project


def write(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding='utf-8')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def task(name, request, **opts):
    base = dict(id=name, request=request, deliverables=['本问的产物'], acceptance=['留存对照证据'],
                dependencies=[], kind='model')
    return dict(base, **opts)


def project(root, tasks, *, problem='C', status='FROZEN', models=None):
    write(root/'context.json', dict(contest='MCM', problem=problem, mode='practice', year=2026))
    digest = write(root/'inputs/statement.json', {'synthetic': True})
    problem_digest = write(root/'contracts/problem.json', dict(schema_version=1, status=status,
        freeze_id='P1', tasks=tasks, statement_files=[dict(path='inputs/statement.json', sha256=digest)]))
    if models is not None:
        write(root/'contracts/model.json', dict(status='FROZEN', problem_sha256=problem_digest,
             models=[dict(task_id=name) for name in models]))


def by_card(task, key):
    return next(c for route in task['routes'] for c in route['candidates'] if c['card_id'] == key)


def test_forecast_allocation_and_memo_have_distinct_requirements(tmp_path):
    project(tmp_path, [
        task('F', '预测未来每日需求及联合预测区间', method_facts={
            'ordered_history': True, 'exchangeable': False, 'pretrained_allowed': False}),
        task('X', '按容量做整数分配并考虑尾部风险', dependencies=[{'task_id': 'F', 'unit': 'items/day'}],
             method_facts={'integer_decisions': True, 'scenario_probabilities': False, 'linearizable': True}),
        task('M', '将预测和尾部风险写入一页备忘录', kind='communication', dependencies=['X']),
        task('A', '独立核查附件口径', kind='analysis')
    ], models=['F', 'X'])
    result = review_project(tmp_path)
    f, x, memo, audit = result['tasks']
    assert f['affected_if_changed'] == ['X', 'M']
    assert x['dependencies'][0]['unit'] == 'items/day'
    assert by_card(f, 'ts-naive')['role'] == 'baseline'
    assert by_card(f, 'ts-chronos3')['disposition'] == 'REJECTED'
    assert by_card(f, 'stat-conformal-box')['disposition'] == 'REJECTED'
    assert by_card(x, 'opt-scenario-cvar')['failed']
    assert by_card(x, 'opt-milp')['disposition'] == 'REVIEW'
    assert by_card(x, 'opt-lp')['role'] == 'relaxation'
    assert memo['communication_output'] and memo['routes'] == [] and not memo['gaps']
    assert not audit['affected_if_changed'] and audit['gaps']
    assert result['status'] == 'NEEDS_REVIEW'


def test_no_letter_inference_no_hidden_network_or_pretraining(tmp_path):
    project(tmp_path, [task('T', '表格分类并对比 TabPFN-4',
                             method_facts={'labels': True, 'hosted_allowed': None})], problem='A')
    before = {p: p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
    out = review_project(tmp_path)
    selected = by_card(out['tasks'][0], 'ml-tabpfn4')
    assert selected['disposition'] == 'CONDITIONAL' and len(selected['missing']) == 3
    assert before == {p: p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}


def test_statement_or_problem_change_preserves_notice_of_stale_mapping(tmp_path):
    project(tmp_path, [task('T', '反推未知票数')], models=['T'])
    (tmp_path/'inputs/statement.json').write_text('changed')
    contract = tmp_path/'contracts/problem.json'
    problem = json.loads(contract.read_text())
    problem['tasks'].append(task('X', '投票规则敏感性', dependencies=['T']))
    write(contract, problem)
    out = review_project(tmp_path)
    assert out['status'] == 'NEEDS_REVIEW' and len(out['warnings']) >= 2
    assert out['model']['matches_problem_sha256'] is False
    assert out['tasks'][1]['gaps']


def test_feedback_and_independent_work_are_not_flattened(tmp_path):
    project(tmp_path, [task('R','可持续旅游', dependencies=['C']), task('C','运力', dependencies=['R']),
                       task('X','建议书', kind='communication', dependencies=['R']),
                       task('I','独立计算', kind='analysis')])
    out = review_project(tmp_path)
    assert out['coupled_tasks'] == [['R','C']]
    assert out['tasks'][0]['affected_if_changed'] == ['C','X']
    assert out['status'] == 'NEEDS_REVIEW' and not out['tasks'][3]['depends_on']


def test_known_edge_sign_and_tie_rule_exclude_invalid_algorithms(tmp_path):
    project(tmp_path, [task('T','最短路径',method_facts={'nonnegative_edges':False}),
                       task('S','估计票数',method_facts={'single_elimination':False})])
    path, share = review_project(tmp_path)['tasks']
    assert by_card(path, 'disc-dijkstra')['disposition'] == 'REJECTED'
    assert by_card(path, 'disc-bellman-ford')['disposition'] == 'REVIEW'
    assert by_card(share, 'inverse-share-bounds')['disposition'] == 'REJECTED'


def test_continuous_mechanism_and_pretrained_outputs_have_distinct_roles(tmp_path):
    project(tmp_path, [task('T','连续时间电池模型与时间序列预测',
                             method_facts={'continuous_mechanism':True})])
    row = review_project(tmp_path)['tasks'][0]
    assert by_card(row, 'ts-chronos3')['role'] == 'support_only'
    assert by_card(row, 'mech-discharge-cutoff')['disposition'] == 'CONDITIONAL'


def test_mixed_communication_needs_explicit_mapping(tmp_path):
    combined = task('A', '预测未来并写一页 memo')
    combined.pop('kind')
    project(tmp_path, [combined])
    row = review_project(tmp_path)['tasks'][0]
    assert row['communication_output'] and not row['routes'] and row['gaps']
    project(tmp_path, [dict(combined,kind='mixed')])
    row = review_project(tmp_path)['tasks'][0]
    assert row['communication_output'] and by_card(row,'ts-naive')


@pytest.mark.parametrize('tasks,problem', [
    ([task('T','x')],'D'), ([task('T','x'),task('T','y')],'A'),
    ([task('T','x',dependencies=['U'])],'C'),
    ([task('T','x',method_facts={'nonnegative_edges':'false'})],'B'),
    ([task('T','x',method_facts={'labels_known':True})],'C'),
    ([task('T','x',method_facts={'integer_decisions':True,'continuous_only':True})],'C')])
def test_scope_bad_facts_and_dangling_assignments(tmp_path,tasks,problem):
    project(tmp_path,tasks,problem=problem)
    with pytest.raises(ValueError):
        review_project(tmp_path)


def test_invalid_json_not_mistaken_for_a_blank_project(tmp_path):
    project(tmp_path, [])
    assert review_project(tmp_path)['status'] == 'NEEDS_REVIEW'
    for s in ['{"contest":"ICM","contest":"MCM"}', '{"year":1e999}', '{"x":NaN}']:
        (tmp_path/'context.json').write_text(s)
        call = subprocess.run([sys.executable, '-B', str(LIBRARY/'scripts/match_tasks.py'),
                               '--root', str(tmp_path)], text=True, capture_output=True, cwd=tmp_path)
        assert call.returncode == 2 and json.loads(call.stderr)['status'] == 'ERROR'


def test_closure_and_unweighted_scenarios_remain_separate_decisions(tmp_path):
    project(tmp_path, [
        task('X', '整车发运，中转仓周三停运', method_facts={
            'integer_decisions': True, 'divisible_flow':False, 'static_flow':False}),
        task('R', '比较正常和故障时的成本与延迟', kind='analysis', dependencies=['X'],
             method_facts={'scenario_probabilities':False})], problem='B')
    x, r = review_project(tmp_path)['tasks']
    assert {'integer', 'transport'} <= {rule['topic'] for rule in x['routes']}
    assert by_card(x, 'disc-time-expanded-flow')['role'] == 'integer_dispatch'
    assert by_card(x, 'disc-time-expanded-flow')['disposition'] == 'CONDITIONAL'
    assert by_card(x, 'opt-milp')['disposition'] == 'CONDITIONAL'
    assert by_card(r, 'opt-scenario-cvar')['disposition'] == 'REJECTED'
    assert by_card(r, 'opt-stochastic')['disposition'] == 'REJECTED'
    assert by_card(r, 'opt-robust')['disposition'] == 'CONDITIONAL'


def test_trip_rule_limits_are_verified_separately_from_milp_structure(tmp_path):
    base = dict(integer_decisions=True, linearizable=True, transfer_calendar=True)
    project(tmp_path, [task('D','中转仓停运，整车发运', method_facts=dict(base,trip_rules=False))])
    row = review_project(tmp_path)['tasks'][0]
    assert by_card(row, 'disc-time-expanded-flow')['disposition'] == 'REJECTED'
    assert by_card(row, 'opt-milp')['disposition'] == 'REVIEW'
    project(tmp_path, [task('D','中转仓停运，整车发运', method_facts=dict(base,trip_rules=True))])
    row = review_project(tmp_path)['tasks'][0]
    assert by_card(row, 'disc-time-expanded-flow')['disposition'] == 'REVIEW'
    assert by_card(row, 'opt-lp')['role'] == 'relaxation'


def test_undated_practice_can_be_screened_without_assuming_official_rules(tmp_path):
    project(tmp_path, [task('T','图像分割')])
    write(tmp_path/'context.json',dict(year=None, mode='practice',contest='MCM',problem='C'))
    result = review_project(tmp_path)
    assert result['status']=='NEEDS_REVIEW' and result['year'] is None
    assert by_card(result['tasks'][0],'sig-otsu')
    write(tmp_path/'context.json',dict(year=None, mode='live',contest='MCM',problem='C'))
    with pytest.raises(ValueError):
        review_project(tmp_path)


def test_same_method_consistent_on_all_routes_and_documented_exclusions(tmp_path):
    project(tmp_path, [task('D','中转仓停运，按整车发运', method_facts={'integer_decisions':True}),
                       task('F','预测未来两周并说明区间，真实数字迟一周发布'),
                       task('R','比较尾部风险', method_facts={'scenario_probabilities':False})])
    d, f, r = review_project(tmp_path)['tasks']
    states = [c['disposition'] for route in d['routes'] for c in route['candidates']
              if c['card_id']=='opt-milp']
    assert states == ['CONDITIONAL', 'CONDITIONAL']
    assert {'forecast','availability','intervals'} <= {route['topic'] for route in f['routes']}
    assert by_card(r,'opt-scenario-cvar')['disposition']=='REJECTED'
    assert by_card(r,'opt-stochastic')['disposition']=='REJECTED'


def test_explicit_method_is_preserved_with_forecast_and_version_mismatch(tmp_path):
    project(tmp_path, [task('F','预测未来两周，对照 LSTM、ARIMA 和 Chronos-2',
                            method_facts={'labels':False})])
    row = review_project(tmp_path)['tasks'][0]
    assert 'ml-lstm' in row['mentions'] and 'ts-arima' in row['mentions']
    assert 'ts-sarima' not in row['mentions'] and 'ts-chronos3' not in row['mentions']
    assert by_card(row, 'ml-lstm')['disposition'] == 'REJECTED'
    assert row['gaps']
    assert 'ts-chronos3' not in [c['card_id'] for r in row['routes'] for c in r['candidates']]


def test_markdown_brief_preserves_scope_and_input_bytes(tmp_path):
    project(tmp_path, [task('S17','按合同逐项比较极端损失',method_facts={'scenario_probabilities':False}),
                       task('L3','写给经理的建议信',kind='communication',dependencies=['S17'])])
    source = tmp_path/'contracts/problem.json'
    original = source.read_bytes()
    proc = subprocess.run([sys.executable, '-B', str(LIBRARY/'scripts/match_tasks.py'),
                           '--root',str(tmp_path),'--brief'],text=True,capture_output=True,check=True)
    assert 'S17' in proc.stdout and 'L3' in proc.stdout
    assert hashlib.sha256(original).hexdigest() in proc.stdout and original == source.read_bytes()
    assert 'CVaR' in proc.stdout and '排除' in proc.stdout
