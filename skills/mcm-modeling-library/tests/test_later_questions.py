"""Test paraphrases, held-out clauses and negative controls without year lookups."""
from pathlib import Path
import sys
import json
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from query_models import match_routes, knowledge_gaps, named_cards
from match_tasks import task_routes
CARDS=json.loads((ROOT/'assets/catalog.json').read_text())['cards']
INDEX={item['id']:item for item in CARDS}


def screen(text,**changes):
    task=dict(id='X',kind='analysis',request=text,dependencies=[],deliverables=['answer'],
              acceptance=['verify the units'])
    task.update(changes)
    return task_routes(task,INDEX,CARDS)


def primary(row):
    return [r['card_id'] for r in row['comparison_order']]


@pytest.mark.parametrize('text',[
    'A topographic map of the coast shows elevations above sea level.',
    'A station lies near the coast at sea level. Choose locations for facilities.',
    'Provide flight elevations from sea level to the mountain top near the coast.',
    '沿海测站以海平面作为高程基准，制定设施布设方案。'])
def test_geographic_context_is_not_a_mechanism_or_estimator(text):
    assert not knowledge_gaps(text)
    assert 'inverse-nonlinear-calibration' not in named_cards(CARDS,text)


@pytest.mark.parametrize('text',[
    'Assess shoreline loss following sea level rise.',
    'Forecast coastal flooding as sea levels rise in the next decade.',
    'How might melting ice affect coastal land area?',
    '在沿海地区估算海平面上升带来的受淹范围。'])
def test_real_coastal_impacts_still_require_physics(text):
    assert knowledge_gaps(text) and not primary(screen(text))


@pytest.mark.parametrize('query',['MAP estimate using a prior','MAP','给出 MAP 后验估计'])
def test_explicit_method_is_not_lost(query):
    assert 'inverse-nonlinear-calibration' in named_cards(CARDS,query)


@pytest.mark.parametrize('prompt',[
    'Find the best location or locations for portable charging banks.',
    'Optimize the locations of hovering relays on a topographic map.',
    'Choose a site for each vehicle depot.',
    '请给出中继设备的布设位置。'])
def test_controllable_sites_precede_generic_geography(prompt):
    row=screen(prompt,output_types=['spatial_locations','facility_sites'])
    assert row['routes'][0]['topic']=='siting'
    assert primary(row)[0]=='opt-milp'
    assert not any(x['topic']=='event-location' for x in row['routes'])
    assert not primary(screen(prompt,method_facts={'network_sites':False}))


def test_independent_future_geography_and_deployment_can_coexist():
    q=screen('Choose locations for service hubs and forecast incident locations',
             output_types=['region_of_future_event','facility_sites'])
    assert {'siting','event-location'}<=set(r['topic']for r in q['routes'])
    assert not any(r['id']=='siting'for r,_ in match_routes('Predict where the next event may happen.'))


@pytest.mark.parametrize('query',[
    'Prioritize service tickets to investigate first.',
    'Use estimated scores to decide the priority order for reported incidents.',
    'Rank reports for verification using existing scores.',
    '按可疑申报记录的风险分数确定优先核查顺序。'])
def test_decision_from_scores_is_not_a_new_classifier(query):
    q=screen(query,output_types=['preference_order'])
    assert primary(q)==['disc-knapsack','opt-milp']
    assert all(r['disposition']=='CONDITIONAL' for r in q['comparison_order'])
    assert any('预算'in s for s in q['gaps'])
    assert not primary(screen(query,method_facts={'comparable_scores':False}))
    assert not primary(screen(query,method_facts={'review_budget':False}))


@pytest.mark.parametrize('query',[
    'Did satisfaction show a rolling trend within products?',
    'Discuss time-based indicators of service quality within each data set.',
    'Check whether the reputation is increasing or decreasing.',
    '比较各门店在前后两个时段的顾客评价。'])
def test_within_unit_changes_require_matched_windows(query):
    r=screen(query, output_types=['monitoring_measures','descriptive_evidence'])
    assert primary(r)[0]=='ts-moving-average'
    assert not primary(screen(query,method_facts={'ordered_history':False}))
    r=screen(query,method_facts={'comparable_windows':False,'ordered_history':True,'panel':True})
    assert not primary(r)
    assert any('覆盖'in s for s in r['gaps'])


def test_time_and_ranking_do_not_overrule_an_explicit_second_goal():
    r=screen('Prioritize reports for inspection and classify the future outcome',
             output_types=['review_priority','class_label'])
    assert 'disc-knapsack' in primary(r) and 'stat-logit' in primary(r)
    t=screen('Describe monthly changes for groups and forecast sales',
             output_types=['within_unit_trend','numerical_forecast'])
    assert 'ts-naive' in primary(t) and 'ts-moving-average'in primary(t)
    assert 'disc-knapsack' not in primary(screen('Rank the best players by tournament score.'))


@pytest.mark.parametrize('prompt',[
    'Write a one-page memo on the effects of changing funding and operating costs.',
    'Summarize the previous forecasts in a memo for managers.',
    '撰写一页备忘录，说明不同情景下的成本和风险。'])
def test_writing_label_conflict_requests_review(prompt):
    q=screen(prompt)
    assert q['communication_output'] and q['kind']=='analysis' and not q['routes']
    assert any('analysis'in gap and 'mixed'in gap for gap in q['gaps'])
    r=screen(prompt,kind='mixed',output_types=['uncertain_cost'])
    assert r['communication_output'] and r['routes']
    c=screen(prompt,kind='communication')
    assert not c['routes'] and not c['gaps']


def test_explicit_gaps_remain_in_a_mixed_geography_prompt():
    text='Choose locations for stations and estimate coastal impacts of sea level rise.'
    assert screen(text)['knowledge_gaps'] and not primary(screen(text))


@pytest.mark.parametrize('request_text',[
    'Choose deployment locations and update the search area after missed detections.',
    'Plan a repeat search on a map. Select deployment sites using posterior detection probability.',
    '优化布点，按漏检概率更新下一轮搜寻计划。'])
def test_location_choice_does_not_hide_a_sequential_decision(request_text):
    r=screen(request_text)
    assert r['routes'][0]['topic']=='search-update'
    assert 'siting' in [v['topic'] for v in r['routes']]
    assert {'disc-dp','opt-milp'}<=set(primary(r)[:3])


def test_ordinary_placement_does_not_gain_a_search_task():
    r=screen('Select deployment sites with the greatest two-way network coverage.')
    assert [v['topic'] for v in r['routes']][0]=='siting'
    assert 'disc-dp' not in primary(r)
