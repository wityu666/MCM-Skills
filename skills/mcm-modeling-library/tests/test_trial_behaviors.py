"""Check varied scope, bilingual relation signals, vetoes and draft obligations."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'scripts'))
from intake import standalone
from query_models import route_index, _rules
from task_scope import inventory
from workplan import draft


def read(text, **kw):
    return standalone(dict(text=text, **kw), breakdown=True, related=True)['tasks'][0]


def top(row):
    return [m['card_id'] for m in row['comparison_order'][:5]]


@pytest.mark.parametrize(
    'text,expected',
    [
        (
            'Estimate maintenance costs, then choose capacity and write a letter to the director.',
            ['analysis', 'decision', 'communication'],
        ),
        ('预测下周负荷，据此安排供电，并写一段说明给客户。', ['forecast', 'decision', 'communication']),
        ('Only verify the entries. Do not forecast beyond the sample.', ['review']),
        ('请先核对已有数据，另计算检修费用。', ['review', 'analysis']),
        ('Keep the bench fixed.\fTask 2. Estimate the slope. Then compare two fits.', ['analysis', 'analysis']),
        ('Compute the ratio. Write a memo using the results.', ['analysis', 'communication']),
    ],
)
def test_plan_covers_all_clauses_without_inventing_facts(text, expected):
    source = inventory(text)
    a = draft(source)
    assert [r['role'] for r in a['tasks']] == expected
    assert a['locator_sha256'] == source['locator_sha256']
    assert source == inventory(text)
    lines = {v['id']: v['text'] for v in source['clauses']}
    assert {r['clause'] for r in a['tasks'] + a['other_clauses']} == lines.keys()
    for t in a['tasks']:
        assert t['source_excerpt'] == lines[t['clause']][t['offset'] : t['stop']]
        assert not set(t['possible_upstream']) - {x['id'] for x in a['tasks'] if x['id'] < t['id']}


def test_draft_and_negative_preserve_original_statement(tmp_path):
    f = tmp_path / 'input.txt'
    data = 'Do not estimate new demand.\fCompare the two frozen plans. Write a short letter using the results.'
    f.write_text(data)
    out = subprocess.check_output(
        [sys.executable, '-B', str(BASE / 'scripts/task_scope.py'), str(f), '--breakdown']
    )
    q = json.loads(out)
    assert q['clauses'][1]['page'] == 2 and f.read_text() == data
    assert [r['verb'] for r in q['draft_work']['negative_actions']] == ['estimate']
    assert q['draft_work']['tasks'][-1]['possible_upstream'] == ['D001']


def test_handoff_uses_declared_quantities_and_keeps_disagreement():
    text = 'Forecast the production share from the older regional profiles and total output.'
    a = read(
        text,
        output_types=['numerical_forecast'],
        method_facts={'ordered_history': True, 'forecast_clock': True},
    )
    assert top(a)[0] == 'ts-naive'
    b = read(text, output_types=['numerical_forecast'], method_facts={'ordered_history': False})
    assert not [k for k in top(b) if k.startswith('ts-')]
    assert b['forecast_review'] == 'INSUFFICIENT'
    assert read('把已有的运行结果改写成给站长的说明，另计算新版本的成本。')['work_review'] == 'MIXED_REVIEW'


@pytest.mark.parametrize(
    'question,needed',
    [
        (
            'Compute natural frequencies of an undamped system from the mass and stiffness matrices.',
            'num-eigen',
        ),
        ('求假设无阻尼时，两块质量相连后的振型和固有角频率。', 'num-eigen'),
        (
            'The weight at an unseen site is the mean weight at the nearest training sites. Predict its weight.',
            'ml-knn',
        ),
        ('求训练样本中与新物品的距离最小的几件，再用等权平均估计结果。', 'ml-knn'),
        ('Calculate the minimum clearance between two rectangles with given centers.', 'opt-packing-witness'),
        ('查有向关系的最强路径。每条链取最弱的那一环。', 'eval-fuzzy-relation-closure'),
        ('For a graph with ties, determine betweenness by counting shortest paths.', 'disc-network-metrics'),
        ('求各分箱内样本的实测频率和概率校准误差。', 'ml-probability-calibration'),
        (
            'Use recursive moving averages to forecast the next values from the trailing window.',
            'ts-moving-average',
        ),
        ('用前一时段末值作为初始值，分段驱动的连续变化率给定，求达到目标的时刻。', 'mech-ode-ivp'),
        ('Find a one to one matching with maximum cardinality among eligible pairs.', 'disc-matching'),
        ('Find natural spline slopes at all knots.', 'num-spline'),
    ],
)
def test_actual_output_over_incidental_surroundings(question, needed):
    assert needed in top(read(question))


def test_earlier_law_and_fixed_axis_require_the_right_kinematics():
    q = 'Assess energy transfer in a normal collision with a hinged steel door.'
    u = read(q, method_facts={'pivot_impact': True, 'impact_inputs': True, 'free_impact': False})
    assert top(u) == ['mech-normal-impact'] and not u['knowledge_gaps']
    w = read(q, method_facts={'free_impact': True, 'impact_inputs': True})
    assert not top(w) and w['physical_baselines'][0]['disposition'] == 'REJECTED'
    with pytest.raises(ValueError):
        read(q, method_facts={'free_impact': True, 'pivot_impact': True})
    assert not top(read(q))


def test_inline_key_and_manual_check_do_not_resurrect_vetoes():
    a = read(
        'Predict values with a recursive moving average from recent history.',
        output_types=['iterated_average'],
        method_facts={'regular_clock': False},
    )
    assert a['forecast_review'] == 'INSUFFICIENT' and not top(a)
    assert read('请对已完成表格作数字校对，别重新安排。')['work_review'] == 'REUSE'
    assert read('写一行给公众的图注，保持原表口径。')['work_review'] == 'COMMUNICATION'
    plain = read('最短路径仅使用非负权边，从起点出发。')
    assert top(plain)[0] == 'disc-dijkstra'
    assert not any(t['topic'] in ('shortest-negative', 'signed-source') for t in plain['routes'])
    assert not any(
        i.startswith('sig-')
        for i in top(read('Assign spectrum channels to repeaters and tones for simultaneous users.'))
    )
    assert 'opt-single-period' not in top(
        read('Plan a fleet to improve demand coverage, even if some demand remains unmet.')
    )


def test_extractors_refer_to_known_routes():
    assert {topic for topic, *_ in _rules.SIGNATURES} <= {r['id'] for r in route_index()['routes']}
