"""Check stand-alone text, role splits and deployment decisions on held-out forms."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

LIB = Path(__file__).parents[1]
sys.path.insert(0, str(LIB / 'scripts'))
from intake import standalone, read_file
from task_scope import inventory


def item(s, **fields):
    return standalone(dict(text=s, **fields))['tasks'][0]


def top(a):
    return [r['card_id'] for r in a['comparison_order'][:3]]


def test_read_examples_round_trip():
    results = standalone(read_file(LIB / 'assets/intake-example.json'))
    a, b = results['tasks']
    assert a['forecast_review'] == 'BRANCHES' and a['forecast_assessment']['source'] == 'analyst'
    assert b['forecast_review'] == 'NOT_REQUESTED' and not top(b)
    assert 'pilot' in a['forecast_assessment']['conditions'][0]
    assert a['source']['clauses'][0]['page'] == 1


@pytest.mark.parametrize(
    'row',
    [
        {},
        None,
        dict(id=3, text='find it'),
        dict(contest='ICM', text='a'),
        [dict(problem='D', text='a')],
        dict(problem='ICM', questions=[]),
        dict(text='x', request='y'),
        dict(tasks=None),
        dict(id='t', text=' '),
        [dict(id='a', text='a'), dict(id='a', text='other')],
        dict(text='a', dependencies=['x']),
        dict(text='x', freeze_id='existing'),
        [dict(text='x', method_facts={'period': float('nan')})],
    ],
)
def test_reject_ambiguous_or_incomplete(row):
    with pytest.raises(ValueError):
        standalone(row)


@pytest.mark.parametrize(
    'text',
    [
        'Rewrite the approved summary using the existing estimates.',
        'Compress the abstract. Keep the supplied confidence interval.',
        '将已有的建议改写成一页简报，不计算新数值。',
        '为已经选定的路线写一段给旅客的说明，原数字不变。',
    ],
)
def test_writing_without_nested_model(text):
    r = item(text)
    assert r['work_review'] == 'COMMUNICATION' and not top(r)


def test_no_file_execution_or_oracle():
    q = 'Only one day of sales is available. Can we forecast next year?'
    a = item(q)
    assert a['forecast_review'] == 'INSUFFICIENT' and not top(a)
    t = item(
        'We have no dates or history. Estimate the median of measured values today and assess feasibility of a forecast next year.'
    )
    assert t['forecast_review'] == 'INSUFFICIENT' and 'stat-empirical-summary' in top(t)
    p = item(
        'Estimate output next month.',
        forecast_evidence=dict(
            kind='forecast', support='supported', target='demand', basis='mature labels', issue='day 0'
        ),
        method_facts={'forecast_clock': False},
    )
    assert p['forecast_review'] == 'INSUFFICIENT' and not any(x.startswith('ts-') for x in top(p))


@pytest.mark.parametrize(
    'payload',
    [
        None,
        '',
        [],
        dict(kind='other'),
        dict(kind='forecast', support='supported'),
        dict(kind='observation', target='drift'),
        dict(kind='forecast', issue='now', target='q', basis='ok', support='insufficient'),
        dict(
            kind='forecast',
            issue='now',
            target='q',
            basis='ok',
            support='branches',
            branches=[dict(name='a', basis='complete')] * 2,
        ),
    ],
)
def test_bad_declarations(payload):
    with pytest.raises(ValueError):
        item('Estimate next year.', forecast_evidence=payload)


def test_force_separate_answers_and_rejection():
    z = item(
        'Forecast the next weekly total',
        forecast_evidence=dict(
            kind='forecast',
            support='insufficient',
            target='sales',
            basis='No customers sampled',
            issue='Before launch',
            missing='History',
            obtain='Watch the first week',
            can_answer='Capacity',
        ),
    )
    assert z['work_review'] == 'INSUFFICIENT' and not top(z)
    assert 'Capacity' in str(z['gaps'])
    z = item(
        'Both daily schedules have measurements from 5 previous years. Tomorrow the supervisor has not picked the schedule.'
    )
    assert z['forecast_review'] == 'BRANCHES'
    assert 'no' not in z['forecast_assessment']['anchors']


@pytest.mark.parametrize(
    'question,expect',
    [
        (
            'Allocate each volunteer to at most one shift, given eligible assignments and preferences.',
            'opt-milp',
        ),
        (
            'A fleet must deliver to customers. Decide the route for each van and the depot return time.',
            'opt-milp',
        ),
        ('四个工件要先后加工，机台不可同时占用，怎样最早完成？', 'opt-milp'),
        ('Each road can be used up to its capacity. How many units can flow through the links?', 'disc-flow'),
        ('Each indivisible item has a weight and value. Maximize total value within budget.', 'disc-knapsack'),
        ('If the water depth controls the outlet flow rate in a tank, when is it half empty?', 'mech-ode-ivp'),
        (
            '估计某种不可见的热传递系数，只有试验时的两个传感器实测读数，需要反推参数。',
            'inverse-nonlinear-calibration',
        ),
        (
            'Which streets are unsampled on a spatial map? Estimate sound levels from coordinates of nearby readings.',
            'num-grid-interpolation',
        ),
        ('使用空调的时间没有标签，请按人群使用习惯分成几类。', 'ml-kmeans'),
        ('Each batch is labeled by the factory. Predict which new items are defective.', 'stat-logit'),
        (
            'We randomly assigned two versions. Estimate the difference in success rate.',
            'stat-hypothesis-tests',
        ),
        (
            'A repair yard has unsold goods and missed sales. Decide tomorrow’s order quantity given historical demand.',
            'opt-single-period',
        ),
        ('每层抽取相同数量的记录。估计全校学生的总体比例和区间。', 'stat-stratified-share'),
        (
            'The policy was rolled out in stages. Estimate the change relative to untreated sites.',
            'stat-panel-fixed-effects',
        ),
        (
            'Membership ends permanently. Anyone who leaves can never complete their first task. Estimate incidence by duration of membership.',
            'stat-competing-incidence',
        ),
        ('均匀薄片表面交换和内部扩散同时存在，给出中心与表面误差可接受的厚度范围。', 'mech-heat-diffusion-cn'),
        (
            'Estimate the contributions of tracer sources from total flow and concentration.',
            'num-linear-systems',
        ),
        (
            'The coupled rotating phases have angular speeds and sine coupling. Does a fixed phase lag survive a nudge?',
            'mech-ode-ivp',
        ),
        (
            'Weekly demand for rented units depends on when each item comes back. How many requests are turned away?',
            'sim-events',
        ),
        (
            'For each branch the totals and sample sizes are known. Estimate the share of all units in the population.',
            'stat-stratified-share',
        ),
        (
            'How many chairs are needed so a shortage on any single day has probability below our tolerance?',
            'opt-stochastic',
        ),
    ],
)
def test_structural_roles(question, expect):
    assert expect in top(item(question))


def test_single_sheet_many_lines_and_continuation():
    a = inventory(
        'Choose the contractor.\nReport the ordering.\nOne launch duty\nrequires two operators.\n每天一个值。\n求中位数。'
    )
    assert [s['lines'] for s in a['clauses']] == [[1, 1], [2, 2], [3, 4], [5, 5], [6, 6]]
    assert 'request' in a['clauses'][-1]['flags']


def test_cli_external_json_structure_and_duplicate_guard(tmp_path):
    obj = dict(
        title='Exercise',
        problem_id='d',
        problem_text='Background',
        questions=[dict(id='a', text='Estimate future monthly demand for 15 sites.')],
    )
    f = tmp_path / 'case.json'
    f.write_text(json.dumps(obj))
    cmd = [sys.executable, '-B', str(LIB / 'scripts/intake.py'), '--file', str(f)]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=tmp_path, check=True)
    assert json.loads(r.stdout)['tasks'][0]['request'] == obj['questions'][0]['text']
    f.write_text('{"text":"duplicate","text":"additional"}')
    assert subprocess.run(cmd, capture_output=True).returncode == 2
    assert list(tmp_path.iterdir()) == [f]


@pytest.mark.parametrize(
    'obj',
    [
        dict(text='estimate', id='A', problem_id='B'),
        dict(text='estimate', excluded_method=['ts-ets']),
        dict(text='estimate', forecast_evidnce=dict(kind='observation')),
        dict(questions=[dict(text='estimate')], method_facts={'forecast_clock': False}),
        dict(questions=[dict(text='estimate')], year=float('inf')),
        dict(text='estimate', forecast_evidence={'kind': 'design'}, output_types=['numerical_forecast']),
        dict(
            text='Do not forecast next year.',
            forecast_evidence=dict(
                kind='forecast', support='supported', issue='today', basis='Two records', target='future load'
            ),
        ),
    ],
)
def test_do_not_silently_drop_declared_limits(obj):
    with pytest.raises(ValueError):
        standalone(obj)


@pytest.mark.parametrize(
    'text',
    [
        '数据只有一天。请用昨天热量记录，散热焦耳已知3小时，不要预测明天。',
        'We have 3 months of logged heat loss. Do not forecast the next day.',
        'Describe only the past. Do not predict next week. Only one day is available.',
    ],
)
def test_negation_survives_issue_time(text):
    row = item(text)
    assert row['forecast_review'] == 'NOT_REQUESTED'
    assert not any(v.startswith('ts-') for v in top(row))


@pytest.mark.parametrize(
    'text,target',
    [
        ('今年估计中位数。明年能否预测？', 'stat-empirical-summary'),
        (
            'Estimate the current spatial map using nearby sites, and forecast next week.',
            'num-grid-interpolation',
        ),
        ('Calculate the sample median of observed values, then forecast next year.', 'stat-empirical-summary'),
        ('Estimate the median demand next year.', None),
    ],
)
def test_forecast_gap_cannot_remove_supported_targets(text, target):
    r = item(
        text,
        forecast_evidence=dict(
            kind='forecast',
            support='insufficient',
            target='demand',
            issue='now',
            basis='a single period',
            missing='dated records',
            can_answer='capacity',
            obtain='record arrivals before rejection',
        ),
    )
    assert r['forecast_review'] == 'INSUFFICIENT'
    assert not any(x.startswith('ts-') for x in top(r))
    if target:
        assert target in top(r) and r['split_review']
    else:
        assert not top(r)


def test_read_json_lines_and_text(tmp_path):
    f = tmp_path / 'questions.jsonl'
    f.write_text('\ufeff{"id":"q","text":"How many?"}\n\n{"id":"p","text":"This one."}\n', encoding='utf-8')
    assert [r['task_id'] for r in standalone(read_file(f))['tasks']] == ['q', 'p']
    f = tmp_path / 'question.txt'
    f.write_text('只核对上表正式结果。', encoding='utf-8')
    assert standalone(read_file(f))['tasks'][0]['work_review'] == 'REUSE'
