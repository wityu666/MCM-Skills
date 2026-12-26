"""Symmetric examples and negative controls for context-dependent decisions."""
from pathlib import Path
import json
import sys
import pytest
LIB = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(LIB/'scripts'))
from match_tasks import task_routes
from query_models import match_routes, route_index

CARDS = json.loads((LIB/'assets/catalog.json').read_text())['cards']
INDEX = {c['id']:c for c in CARDS}


def route(request, *, upstream=(), **options):
    base=dict(id='test',kind='model',request=request,acceptance=['show evidence'],
              deliverables=['result'],dependencies=[])
    return task_routes({**base,**options}, INDEX, CARDS, upstream)


def topics(x):
    return [r['topic'] for r in x['routes']]


def primary(x):
    return [m['card_id']for m in x['comparison_order']]


@pytest.mark.parametrize('prompt,topic,card',[
    ('Which district first recorded a service failure?', 'observed-onset','stat-discrete-time-survival'),
    ('各县何时首次登记，最早出现在哪几个地区？','observed-onset','stat-discrete-time-survival'),
    ('When will monthly complaints exceed the threshold?', 'observed-crossing','stat-discrete-time-survival'),
    ('给出季度记录中各站点第一次超过阈值的时期','observed-crossing','stat-discrete-time-survival'),
    ('Assess local stability near a discrete fixed point', 'local-stability','num-eigen'),
    ('扰动后比较连续系统平衡点的稳定性','local-stability','num-eigen'),
    ('Compare the benefits and costs of a variable age structure under competition',
     'population-response','mech-ode-ivp'),
    ('种群数量变化有哪些利弊？','population-response','mech-ode-ivp'),
    ('Species interactions under a change in the growth rate','ecological-coupling','mech-ode-ivp')])
def test_contextual_intent(prompt,topic,card):
    r=route(prompt)
    assert topics(r)[0]==topic and primary(r)[0]==card
    assert not r['declared_facts']


@pytest.mark.parametrize('prompt,wrong',[
    ('Order trips of varying lengths under seasonal carrying capacity and occupancy constraints','population-response'),
    ('Allocate visitors at a park under changing carrying capacity','population-response'),
    ('Study the stability of a ranking across random weights','local-stability'),
    ('Estimate error in a static map and the stability of the labels','local-stability'),
    ('The stability of a compact vehicle on a straight road','local-stability'),
    ('Where is the origin destination matrix for shipping origins?','observed-onset'),
    ('Choose the location for a new depot','observed-onset'),
    ('Estimate the first medal probability for the next edition','observed-onset'),
    ('How long until the water crosses the threshold?','observed-crossing'),
    ('Compute first arrival time for continuous motion','observed-onset'),
    ('Identify the first recorded entry in the book of prizes','observed-onset'),
    ('A heat map of daily temperature','local-stability'),
    ('模型对排序结果的稳定性有何影响','local-stability'),
    ('分期运输怎样考虑库存和成本','observed-crossing'),
    ('Benefits and costs of three alternative policies','population-response'),
    ('The effect of species interactions on the growth rate','share-association')])
def test_negative_context(prompt,wrong):
    assert wrong not in [r['id'] for r,_ in match_routes(prompt)]


def test_no_first_detection_forecast_conflation():
    r=route('Earliest reports across counties and possible locations',
            output_types=['spatial_locations','first_occurrence'])
    assert topics(r)==['observed-onset']
    assert not any(c['disposition']=='REVIEW' for c in r['comparison_order'])
    assert any('真实起源'in g for g in r['gaps'])
    r=route('Earliest reports across counties and possible locations in the next year',
            output_types=['observed_onset','region_of_future_event'])
    assert {'event-location','observed-onset'}<=set(topics(r))


@pytest.mark.parametrize('fact',['reporting_scope','observation_window'])
def test_mismatched_scope_withholds_pooling(fact):
    for output in ['observed_onset','reported_threshold_time']:
        r=route('Give regional statistics',output_types=[output,'regional_differences','count_rate'],
                method_facts={fact:False,'count_outcome':True})
        assert not primary(r) and any('暂缓联合'in g for g in r['gaps'])


def test_onset_assumptions_are_not_filled_in_by_mentions():
    r=route('Possible locations of the first reported event across sites',
            method_facts={'transition_evidence':False,'at_risk':False})
    assert not primary(r)
    r=route('First observed record across sites',
            method_facts=dict(transition_evidence=False,reporting_scope=True,
                              observation_window=True,ordered_history=True,at_risk=True,
                              event_clock=True,follow_up=True))
    assert primary(r)==['stat-discrete-time-survival']
    assert r['comparison_order'][0]['disposition']=='REVIEW'


def test_reported_threshold_vs_continuous_event():
    a=route('Predict threshold crossings in monthly counts by district',
            output_types=['threshold_time','region_of_future_event'])
    assert 'first-passage' not in topics(a)
    assert not {'num-bisection','mech-ode-ivp'} & set(primary(a))
    b=route('Check monthly records against continuous threshold crossings of water level',
            output_types=['threshold_time'],method_facts={'continuous_mechanism':True})
    assert topics(b)[0]=='first-passage'
    assert not any(cid.startswith('stat-')for cid in primary(b))


def test_stability_checks_and_explicit_nonmechanical_requests_remain_separate():
    a=route('Eigenvalues and asymptotic stability of a fixed point',
            method_facts=dict(local_operator=False))
    assert 'num-eigen' not in primary(a) and any('平衡点'in g for g in a['gaps'])
    b=route('Study stability of a discrete map',method_facts=dict(local_operator=True))
    assert primary(b)==['num-eigen']
    assert b['comparison_order'][0]['disposition']=='REVIEW'
    assert '边界' in b['routes'][0]['first_check'] and '离散' in b['routes'][0]['baseline']


def test_weak_cost_words_do_not_preempt_dynamics():
    prompt='Evaluate benefits and costs of different resources for species interactions.'
    a=route(prompt)
    assert 'multicriteria' not in topics(a)
    b=route(prompt,output_types=['multiple_objectives'])
    assert 'multicriteria' in topics(b)
    assert 'multicriteria' in topics(route(prompt+' Optimize multiple objectives.'))
    assert 'share-association' in topics(route('How does species composition affect the share of resources?'))


def test_terse_response_uses_direct_parent_only():
    par=route('Species interactions in an ecosystem',id='parent',method_facts={'identification':True})
    child='What are the costs and benefits to this population?'
    x=route(child,kind='analysis',dependencies=['parent'],upstream=[par])
    assert topics(x)==['population-response']
    assert x['routes'][0]['upstream_task']=='parent' and x['declared_facts']=={}
    assert {'mech-ode-ivp','sim-agent'}==set(primary(x))
    assert 'population-response' not in topics(route(child,kind='analysis'))
    assert not topics(route(child,kind='communication',upstream=[par]))
    par['comparison_order']=[]
    assert 'population-response' not in topics(route(child,kind='analysis',upstream=[par]))


def test_fresh_call_cannot_mutate_definitions():
    original=json.dumps(route_index(),sort_keys=True)
    route('First reported event at multiple sites',output_types=['first_occurrence'])
    route('Stable equilibrium of a feedback system',method_facts={'local_operator':False})
    assert json.dumps(route_index(),sort_keys=True)==original


def test_extra_topics_are_not_promoted_over_missing_evidence():
    a=route('Where was the first reported event? Compare spatial distribution across sites over time.',
            method_facts={'transition_evidence':False,'at_risk':False})
    assert not primary(a) and 'observed-onset' in topics(a)
    b=route('Study the stability of the ecosystem and changes in population size',
            method_facts={'local_operator':False})
    assert not primary(b)
    c=route('Assess ecosystem stability and population response over time',
            output_types=['equilibrium_stability','population_response'])
    assert 'num-eigen' in primary(c) and 'mech-ode-ivp' in primary(c)


def test_scope_mismatch_cannot_reenter_through_a_second_route():
    r=route('Compare changes across districts over time and model monthly counts',
            output_types=['count_rate','regional_differences'],
            method_facts={'count_outcome':True,'reporting_scope':False})
    assert not primary(r) and any('暂缓联合推断' in g for g in r['gaps'])
    ok=route('Estimate event counts',method_facts={'count_outcome':True})
    assert 'stat-poisson' in primary(ok)
