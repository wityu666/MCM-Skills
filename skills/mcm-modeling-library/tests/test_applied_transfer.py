"""Synthetic paraphrases and adversarial checks, independent of particular contest years."""

from pathlib import Path
import hashlib
import json
import sys

import pytest

LIB = Path(__file__).parents[1]
sys.path.insert(0, str(LIB / 'scripts'))
from query_models import forward_numeric
from match_tasks import task_routes, review_project
from task_scope import inventory, history_only

CARDS = json.loads((LIB / 'assets/catalog.json').read_text())['cards']
INDEX = {k['id']: k for k in CARDS}


def run(text, parents=(), **options):
    task = dict(
        id='q', request=text, acceptance=['check'], deliverables=['table'], kind='model', dependencies=[]
    )
    return task_routes({**task, **options}, INDEX, CARDS, parents)


def shortlist(row):
    return [c['card_id'] for c in row['comparison_order']]


@pytest.mark.parametrize(
    'prompt,answer',
    [
        ('Estimate the traction work on a road segment at a constant ground speed.', 'mech-route-work'),
        ('在横风下比较两种构型的爬坡牵引功，给定风速和速度轨迹。', 'mech-route-work'),
        ('Find the price above which one option is cheaper.', 'num-bisection'),
        ('求多大风速下登坡所需功率低于另一配置的功率。', 'mech-route-work'),
        ('Downstream storage can produce spillback at the merge. Model queue lengths.', 'sim-merge-queue'),
        ('改变入口排队空间后，下游回堵还会不会限制疏散？', 'sim-merge-queue'),
        ('Are vehicle types or departure restrictions a cause of delay on the network?', 'sim-merge-queue'),
        ('解释两个时期的分母权重和占比变化，比较分组贡献。', 'stat-share-account'),
        ('Explain the change in the weighted share between groups.', 'stat-share-account'),
        ('Predict the regional profile of consumption in 2037 from the historical panel.', 'ts-naive'),
        ('根据区域总量与年度结构，预测未来十年的用量。', 'ts-naive'),
        ('Use projected output to set targets for energy adoption.', 'opt-lp'),
        ('考虑通道能力和输送损耗，余量调剂能否达标？', 'disc-delivery-cut'),
        ('Which recipient has a deficit under the common delivery loss across links?', 'disc-delivery-cut'),
        ('Forecast hourly demand across the next four days.', 'ts-calendar-paths'),
        ('预测接下来一周的逐小时用量。', 'ts-calendar-paths'),
    ],
)
def test_direct_output_first(prompt, answer):
    assert shortlist(run(prompt))[0] == answer


@pytest.mark.parametrize(
    'q,avoid',
    [
        ('Predict which product wins next month.', 'ts-calendar-paths'),
        ('Estimate the temperature at which the first reported reading crosses a limit.', 'mech-route-work'),
        ('Design a web traffic study of congestion at a network router.', 'sim-merge-queue'),
        ('Compare the income share by group in survey microdata.', 'disc-delivery-cut'),
        ('Identify peaks from measured hourly loads. No forecasts are required.', 'ts-calendar-paths'),
        ('Forecast queue length but avoid ARIMA.', 'ts-arima'),
        ('The server has an electrical power supply rating.', 'mech-route-work'),
        ('Use a daily budget to cover cumulative costs.', 'ts-calendar-paths'),
        ('Identify which algorithm has the best target label accuracy.', 'opt-lp'),
        ('区分交通流中车型比例变化的影响，输出是通行能力。', 'stat-share-account'),
    ],
)
def test_no_domain_by_one_word(q, avoid):
    assert avoid not in shortlist(run(q))


@pytest.mark.parametrize(
    'key,card,output',
    [
        ('trace_known', 'mech-route-work', 'route_power'),
        ('traction_law', 'mech-route-work', 'work_difference'),
        ('movement_shares', 'sim-merge-queue', 'spillback_queue'),
        ('divisible_flow', 'disc-delivery-cut', 'delivery_feasibility'),
        ('slot_capacity', 'sim-merge-queue', 'service_deadline'),
        ('denominator_pair', 'stat-share-account', 'share_change'),
        ('one_hop', 'disc-delivery-cut', 'delivery_feasibility'),
        ('regular_clock', 'ts-path-forecast', 'numerical_forecast'),
        ('weekly_clock', 'ts-calendar-paths', 'hourly_load'),
        ('forecast_clock', 'ts-calendar-paths', 'hourly_load'),
    ],
)
def test_cannot_reenter_after_incompatible_data(key, card, output):
    z = run('Report the result.', output_types=[output], method_facts={key: False})
    assert card not in shortlist(z)
    assert any(
        x['card_id'] == card and x['disposition'] == 'REJECTED' for r in z['routes'] for x in r['candidates']
    )


def test_dependencies_supply_physics_but_not_its_facts():
    base = 'Compare traction work for a vehicle at fixed speed.'
    follow = 'Use the table for a specific route.'
    ok = run(base, method_facts=dict(traction_law=True, trace_known=True))
    fail = run(base, method_facts=dict(traction_law=False))
    assert 'mech-route-work' not in shortlist(run(follow))
    assert 'mech-route-work' not in shortlist(run(follow, [fail]))
    z = run(follow, [ok], output_types=['strategy_comparison'])
    assert z['comparison_order'][0]['card_id'] == 'mech-route-work'
    assert z['comparison_order'][0]['disposition'] == 'CONDITIONAL'
    assert z['routes'][0]['upstream_task'] == 'q'
    assert not run(follow, [ok], kind='communication')['routes']


def test_quantity_and_goals_are_different():
    r = run(
        'Predict consumption in 2039 and set targets for usage.',
        output_types=['numerical_forecast', 'policy_targets'],
    )
    assert r['split_review'] and {'opt-lp', 'ts-naive'} <= set(shortlist(r))
    assert not forward_numeric('Predict who will be the first in the next year.')
    assert not history_only('No forecast errors were reported. Predict revenue in 2039.')
    assert not history_only('Do not forecast rainfall. Forecast demand for next year.')
    assert history_only('Do not predict again. Summarize earlier work.')
    assert not shortlist(
        run('Prepare a letter explaining our energy profile and forecast.', kind='communication')
    )


def test_clause_conditions_and_fragments():
    x = 'The same design is always used. See Fig. 2.\nThe engine starts at 20 mph.\fPart II\nA. Check the U.S. market.\n水\nB. Data from 1980–2010.'
    a = inventory(x)
    assert any('data_check' in q['flags'] and '20 mph' in q['text'] for q in a['clauses'])
    assert 'fixed_condition' in a['clauses'][0]['flags']
    assert any('source_check' in t['flags'] for t in a['clauses'])
    assert any('U.S. market' in t['text'] for t in a['clauses'])
    assert len(a['extraction_checks']) == 1
    assert any(t['header'] == 'Part II' for t in a['section_hints'])
    assert 'time_span' in a['clauses'][-1]['flags']
    assert inventory(x)['locator_sha256'] == a['locator_sha256']


def test_review_flags_bound_across_versions(tmp_path):
    text = 'A. Check the supply gap at a receiving node.'
    loc = inventory(text)
    (tmp_path / 'doc.txt').write_text(text, encoding='utf-8')
    (tmp_path / 'context.json').write_text(
        json.dumps(dict(contest='MCM', year=2032, mode='practice', problem='B'))
    )
    (tmp_path / 'contracts').mkdir()
    t = dict(
        id='x',
        request=text,
        kind='model',
        acceptance=['audit'],
        deliverables=['gap'],
        dependencies=[],
        requirement_ids=['r'],
    )
    p = dict(
        status='DRAFT',
        schema_version=1,
        statement_files=[dict(path='doc.txt', sha256=hashlib.sha256(text.encode()).hexdigest())],
        tasks=[t],
        requirements=[dict(id='r', role='model', anchor='A', expected='supply', clause_ids=['C001'])],
        clause_source=dict(
            path='doc.txt', text_sha256=loc['text_sha256'], locator_sha256=loc['locator_sha256']
        ),
    )
    fixture = tmp_path / 'contracts/problem.json'
    fixture.write_text(json.dumps(p))
    assert review_project(tmp_path)['coverage']['assigned'] == 1
    p['clause_source']['locator_sha256'] = 'f' * 64
    fixture.write_text(json.dumps(p))
    with pytest.raises(ValueError):
        review_project(tmp_path)
