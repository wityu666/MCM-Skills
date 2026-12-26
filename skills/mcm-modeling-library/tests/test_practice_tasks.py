"""General task-level decisions independent of a competition year or label."""
from pathlib import Path
import json
import subprocess
import sys
import pytest

LIB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIB/'scripts'))
from match_tasks import task_routes, review_project
from query_models import route_index, match_routes, search

CARDS = json.loads((LIB/'assets/catalog.json').read_text())['cards']
INDEX = {c['id']: c for c in CARDS}


def task(req, **options):
    data = dict(id='x', kind='model', request=req, dependencies=[],
                acceptance=['recompute'], deliverables=['result'])
    return {**data, **options}


def screen(req, **options):
    return task_routes(task(req, **options), INDEX, CARDS)


def options_of(row, method):
    return [c for r in row['routes'] for c in r['candidates'] if c['card_id']==method]


@pytest.mark.parametrize('query,expected',[
    ('Compare outflows and energy balances across two tanks', 'balance'),
    ('给出水量平衡和初始体积', 'balance'),
    ('At what time does the storage drop below the critical level?', 'first-passage'),
    ('Identify the position of a drifting object under uncertain currents', 'tracking'),
    ('How do vehicle interactions affect delay under light traffic?', 'traffic'),
    ('估计未知地点的搜寻计划在位置更新后的价值', 'search-update'),
    ('Design a packing plan with cargo dimensions', 'geometric-packing'),
    ('Assess user demand and waiting time at a service queue', 'queues'),
    ('Determine whether a winning run is significant by chance', 'conditional-randomness'),
    ('Predict swings in a score over the next five turns', 'event-warning'),
    ('量化逐分走势，比较近期表现和发球优势', 'relative-state'),
    ('How well does it generalize to new sites?', 'validation-transfer'),
    ('What uncertainties are associated with your forecast?', 'intervals'),
    ('Do letter attributes affect the percentage of repeat customers?', 'share-association'),
    ('Predict category percentages and check rounding', 'composition'),
    ('Describe interesting features of the data set', 'descriptive-audit'),
    ('Choose the best college coaches using comparable criteria', 'preference-choice'),
    ('尽量减少船队同时占用同一场地的冲突', 'occupancy'),
    ('按未获奖的历史对象，预测下期首次获奖数量', 'first-occurrence'),
    ('Fit an operating policy for customers in a waiting line', 'operations-rule'),
    ('Describe changes in daily attendance and daily totals', 'future-reports'),
    ('Determine the event frequency in future years', 'event-frequency'),
    ('Compare alternatives subject to conflicting objectives', 'multicriteria'),
    ('各城市随时间的变化趋势', 'panel-change'),
    ('Rural households and their changes in composition over time', 'population'),
    ('Determine how regional profiles compare using common variables', 'profiles'),
    ('Estimate equipment quantities to meet forecast demand', 'discrete-capacity'),
    ('Changing the mix under a fixed budget, preserving the same budget', 'composition-shift'),
    ('What is the causal contribution of a policy?', 'intervention'),
    ('Give the number and locations of depots to open', 'siting'),
    ('设备寿命和成本随用量的变化', 'renewal'),
    ('A sequence of future power output under fatigue and limited time', 'state-budget'),
    ('报告数据集中其他有趣现象', 'descriptive-audit'),
    ('Design a schedule of departures with occupancy conflicts', 'occupancy'),
    ('证明确实存在唯一解', 'unique-assignment'),
])
def test_method_family_discovery(query,expected):
    assert expected in [r['id'] for r,_ in match_routes(query)]


def test_output_type_is_not_a_grant_of_permission():
    r = screen('Prepare projections', output_types=['numerical_forecast','uncertainty_band'],
               method_facts=dict(pretrained_allowed=False,exchangeable=False))
    assert not r['routes'][0]['matched'] and r['routes'][0]['output_types']==['numerical_forecast']
    assert options_of(r,'ts-chronos3')[0]['disposition']=='REJECTED'
    assert options_of(r,'stat-conformal-box')[0]['disposition']=='REJECTED'


@pytest.mark.parametrize('value',[['unknown'],['first_occurrence']*2, 'time_slots', [None], [{}], None])
def test_invalid_labels_are_not_ignored(value):
    with pytest.raises(ValueError):
        screen('Plan',output_types=value)


def test_sparse_output_and_facts_are_independent():
    r = screen('When does it change?',output_types=['future_event'],method_facts={'event_clock':False})
    assert not r['routes'][0]['matched']
    assert r['routes'][0]['topic']=='event-warning'
    assert all(x['disposition']=='REJECTED' for x in r['routes'][0]['candidates'])
    r = screen('Classify the probability of a reversal',method_facts=dict(
        binary_outcome=True,labels=True,event_clock=False))
    assert len(options_of(r,'stat-logit'))==2
    assert all(x['disposition']=='REJECTED' for x in options_of(r,'stat-logit'))


def test_sensitivity_reuses_only_plausible_direct_candidates(tmp_path):
    (tmp_path/'contracts').mkdir()
    (tmp_path/'context.json').write_text(json.dumps(
        dict(year=2010,mode='practice',contest='MCM',problem='A')))
    tasks=[task('Assess the effect of a 5% change', id='S',kind='analysis',dependencies=['F']),
           task('heat balance',id='F',method_facts=dict(linear_transfer=False)),
           task('Separate parameter perturbations',id='X',kind='analysis'),
           task('Use your model to consider a change',id='L',kind='communication',dependencies=['F'])]
    (tmp_path/'contracts/problem.json').write_text(json.dumps(
         dict(schema_version=1,status='DRAFT',tasks=tasks)))
    s,f,x,letter=review_project(tmp_path)['tasks']
    assert s['routes'][0]['upstream_task']=='F'
    assert s['declared_facts']=={} and not options_of(s,'mech-linear-compartments')
    assert options_of(f,'mech-linear-compartments')[0]['disposition']=='REJECTED'
    assert not any(v.get('upstream_task') for v in x['routes'])
    assert not letter['routes']


def test_forecast_versus_event_and_spelling_versus_letter():
    r=screen('预测未来短期反转，提前发出预警',method_facts={'ordered_history':True})
    assert r['routes'][0]['topic']=='event-warning'
    assert not options_of(r,'ts-arima')
    r=screen('Does a letter affect the percentage of wins?',kind=None)
    assert r['routes'] and not r['communication_output']
    r=screen('Write a letter to the board about daily forecasts',kind=None)
    assert r['communication_output'] and not r['routes'] and r['gaps']
    r=screen('Describe a data set and its interesting features',kind='analysis')
    assert not options_of(r,'sig-chan-vese')
    assert search(CARDS,'level-set segmentation')[0]['id']=='sig-chan-vese'


def test_amplifying_serial_warning_is_distinct_from_first_occurrence():
    r=screen('Probability of the first win for a team',output_types=['future_event'],
             method_facts={'at_risk':False,'binary_outcome':True,'labels':True})
    assert r['routes'][0]['topic']=='first-occurrence'
    assert 'event-warning' not in {t['topic'] for t in r['routes']}
    assert all(m['disposition']=='REJECTED' for m in r['routes'][0]['candidates'])
    assert any('风险集' in v for v in r['gaps'])


def test_no_causal_interpretation_from_a_group_contrast():
    r=screen('How much do you estimate that impact of hiring is?',
             output_types=['intervention_effect'],method_facts={'identification':False,'panel':True})
    assert not any(v['topic']=='sample-total' for v in r['routes'])
    assert any('因果贡献' in s for s in r['gaps'])
    assert options_of(r,'stat-panel-fixed-effects')[0]['role']=='diagnostic'


@pytest.mark.parametrize('q',[
    'Signal reflection through a new dielectric', 'Power transfer during impact at a geometric boundary',
    'How is heat concentrated around corners?', 'What are the coastal impacts of ice melting?'])
def test_missing_specialized_mechanisms_are_visible(q):
    r=screen(q)
    assert r['gaps'] and not any(s['topic']=='lexical' for s in r['routes'])


def test_network_and_road_traffic_are_not_interchangeable():
    assert 'traffic' not in [r['id'] for r,_ in match_routes('Profile internet traffic and delay')]
    assert not match_routes('compare a fleet of unknown size')
    assert not options_of(screen('Describe the rest of this data set'),'sig-chan-vese')


def test_all_output_labels_resolve_and_leave_facts_unknown():
    opts=route_index()['outputs']
    rules={r['id'] for r in route_index()['routes']}
    for key, expected in opts.items():
        r=screen('题面目的',output_types=[key])
        assert r['declared_facts']=={}
        assert [c['topic'] for c in r['routes']]==expected and set(expected)<=rules
        assert all(row['output_types']==[key] for row in r['routes'])
    proc=subprocess.run([sys.executable,'-B',str(LIB/'scripts/match_tasks.py'),'--outputs'],
                        capture_output=True,text=True,check=True)
    assert json.loads(proc.stdout).keys()==opts.keys()


def test_routes_require_independent_evidence_for_card_permissions():
    r=screen('Give the number and locations of stations for simultaneous users',
             output_types=['finite_assignment','facility_sites'],method_facts={'network_sites':False})
    assert all(v['disposition']=='REJECTED' for v in options_of(r,'opt-milp'))
    r=screen('Estimate an event',output_types=['category_shares'],method_facts={'simplex':False})
    assert options_of(r,'stat-glm')[0]['disposition']=='REJECTED' and r['gaps']
    r=screen('A score distribution',kind='communication',output_types=['class_label'])
    assert r['communication_output'] and not r['routes'] and r['gaps']


def test_shortlist_preserves_multiple_outputs_and_blocked_physics():
    r=screen('Choose a plan', output_types=['finite_assignment','time_slots','multiple_objectives'])
    q=r['comparison_order']
    assert len({m['card_id'] for m in q})==len(q)
    assert q[0]['card_id']=='opt-milp' and q[0]['disposition']=='CONDITIONAL'
    assert q[1]['card_id']=='opt-multiobjective'
    assert not any(item['role'] in ('contrast','relaxation','diagnostic') for item in q)
    r=screen('Model heat in two dimensions with corners',output_types=['spatial_field'])
    assert r['knowledge_gaps'] and not r['comparison_order']
    r=screen('Check an inventory',output_types=['descriptive_evidence'],kind='analysis')
    assert not r['comparison_order']


def test_comparison_is_cautious_about_first_occurrences():
    r=screen('Estimate the odds of a first medal over the next edition',output_types=['future_event','count_rate'])
    assert r['routes'][0]['topic']=='first-occurrence'
    assert not any(s['topic']=='event-warning' for s in r['routes'])
    assert 'stat-logit' in [c['card_id'] for c in r['comparison_order']]
    r=screen('Forecast a first purchase among households', output_types=['first_occurrence','class_label'],
             method_facts={'at_risk':False,'labels':True,'binary_outcome':True})
    assert all(c['disposition']=='REJECTED' for c in options_of(r,'stat-logit'))


def test_first_occurrence_and_budget_facts_do_not_leak_between_queries():
    d=json.dumps(route_index(),ensure_ascii=False)
    r=screen('At the same budget, change the mix of services and explain performance',
             output_types=['fixed_budget_comparison'], method_facts={'conserved_total':False})
    assert r['routes'][0]['topic']=='composition-shift'
    assert all(c['disposition']=='REJECTED' for c in r['routes'][0]['candidates'])
    assert d==json.dumps(route_index(),ensure_ascii=False)


def test_operating_intervention_requires_timing_evidence():
    r=screen('Estimate the impact of an intervention on sales',output_types=['descriptive_evidence'])
    assert r['routes'][0]['topic']=='intervention'
    assert any('识别' in g for g in r['gaps'])
    r=screen('Vehicle traffic performance when increasing the share of buses',
             structure='研究车流中公交占比变化的影响，输入是占比，输出是通行能力。')
    assert r['routes'][0]['topic']=='traffic'
    assert not any(s['topic']=='share-association'for s in r['routes'])


def test_explicit_shortest_path_cannot_override_negative_edges():
    r=screen('Shortest path with negative edges',output_types=['paths'],
             method_facts={'nonnegative_edges':False})
    assert [a['topic'] for a in r['routes']]==['shortest-negative']
    assert options_of(r,'disc-dijkstra')[0]['disposition']=='REJECTED'


@pytest.mark.parametrize('prompt,kind,topic', [
    ('Compare patterns within user feedback scores','association_patterns','response-patterns'),
    ('Which metrics should we track after launch?', 'monitoring_measures','monitoring-measures'),
    ('Test comparative evidence for a given strategy','strategy_comparison','paired-performance')])
def test_patterns_decision_and_monitoring_are_not_identical(prompt,kind,topic):
    r=screen(prompt, output_types=[kind])
    assert r['routes'][0]['topic']==topic


def test_wet_granular_failure_model_is_not_just_a_shape():
    r=screen('Compare wet sand shapes under erosion',output_types=['shape_parameters'])
    assert r['knowledge_gaps'] and not r['comparison_order']
    r=screen('Select a device for a small company in the best case and worst case')
    assert not any(q['topic']=='preference-choice' for q in r['routes'])


def test_time_visibility_and_held_out_composition_are_not_inferred():
    r=screen('Select features to track a future outcome',output_types=['monitoring_measures'],
             method_facts={'labels':True,'outcome_time':False})
    assert options_of(r,'stat-elasticnet')[0]['disposition']=='REJECTED'
    r=screen('Estimate the composition of future proportions and include a prediction interval',
             output_types=['category_shares','uncertainty_band'],method_facts={'exchangeable':False})
    assert options_of(r,'stat-conformal-box')[0]['disposition']=='REJECTED'
    assert options_of(r,'stat-glm')[0]['role']=='diagnostic'


def test_conditional_composition_and_no_proxy_rebranding():
    r=screen('Predict category shares',output_types=['category_shares'],
             method_facts={'simplex':True,'labels':True})
    assert r['comparison_order'][0]['card_id']=='stat-ridge'
    r=screen('Predict category shares',output_types=['category_shares'],
             method_facts={'simplex':False,'labels':True})
    assert options_of(r,'stat-ridge')[0]['disposition']=='REJECTED'
    r=screen('Classify performance',method_facts={'labels':False})
    assert not r['comparison_order'] and any('代理分档' in text for text in r['gaps'])


def test_other_routes_do_not_rehabilitate_an_unidentified_intervention():
    r=screen('Intervention and association between groups',
             output_types=['between_group_effects','intervention_effect'],
             method_facts={'panel':True, 'grouping':True, 'identification':False})
    assert not any(x['card_id'] in ('stat-mixed-effects','stat-panel-fixed-effects','stat-ols')
                   for x in r['comparison_order'])
    assert {x['card_id'] for x in r['comparison_order']}=={'inverse-identifiability'}
    r=screen('Compare policies with uncertain intervention effects',output_types=['intervention_effect','multiple_objectives'],
             method_facts={'identification':False})
    assert any(c['card_id']=='opt-multiobjective' for c in r['comparison_order'])
    assert any('因果贡献' in v for v in r['gaps'])


def test_missing_upstream_physics_allows_only_conditional_propagation():
    q='At which SNR threshold will further signal reflections become unusable?'
    r=screen(q,kind='analysis',dependencies=['model'])
    assert r['knowledge_gaps'] and r['comparison_order']
    assert all(x['disposition']=='CONDITIONAL' and x['topic']=='cumulative-loss'
               for x in r['comparison_order'])
    r=screen(q,kind='analysis',dependencies=['model'],method_facts={'transfer_law':False})
    assert r['knowledge_gaps'] and not r['comparison_order']
    r=screen(q,kind='model')
    assert r['knowledge_gaps'] and not r['comparison_order']


def test_ordered_pair_data_are_not_inferred_from_group_id():
    r=screen('Compare the outcomes of different teams', method_facts={'pair_results':False,'grouping':True})
    assert options_of(r,'stat-bradley-terry')[0]['disposition']=='REJECTED'
    assert not any(t['card_id']=='stat-bradley-terry' for t in r['comparison_order'])


def test_hyphens_and_comma_separated_tradeoffs():
    assert screen('Report costs, risks, and benefits over time')['routes'][0]['topic']=='multicriteria'
    assert any(r['id']=='forecast'for r,_ in match_routes('time–series forecast'))
