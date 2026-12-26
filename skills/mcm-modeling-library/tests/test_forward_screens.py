"""Behavior regressions for mechanisms and decision scopes. No year keys."""
import json,sys
from pathlib import Path
import pytest

LIB=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(LIB/'scripts'))
from query_models import search,route_index
from match_tasks import task_routes
CARDS=json.loads((LIB/'assets/catalog.json').read_text())['cards']
INDEX={q['id']:q for q in CARDS}


def task(text,**fields):
    return task_routes(dict(dict(id='D',kind='model',request=text,dependencies=[],
                                deliverables=['observable results'],acceptance=['check all constraints']),**fields),INDEX,CARDS)


def primary(row):
    return [c['card_id'] for c in row['comparison_order']]


def grab(row,card):
    return [c for r in row['routes']for c in r['candidates']if c['card_id']==card]


@pytest.mark.parametrize('item',route_index()['gaps'],ids=lambda r:r['route'])
def test_physical_example_requires_all_declared_inputs(item):
    route=next(r for r in route_index()['routes']if r['id']==item['route'])
    out=next(k for k,v in route_index()['outputs'].items()if v==[item['route']])
    method=route['methods'][0]
    unknown=task('Compute the response',output_types=[out])
    assert not primary(unknown) and unknown['knowledge_gaps']
    assert unknown['physical_baselines'][0]['disposition']=='CONDITIONAL'
    facts={k:True for k in method['requires']}
    r=task('Compute the response',output_types=[out],method_facts=facts)
    assert primary(r)==[method['card']] and not r['knowledge_gaps']
    assert any('仅覆盖' in note for note in r['gaps'])
    for k in facts:
        failed=task('Compute the response',output_types=[out],method_facts={**facts,k:False})
        assert not primary(failed) and failed['knowledge_gaps']
        assert failed['physical_baselines'][0]['disposition']=='REJECTED'


def test_adequate_one_block_does_not_cover_two_mechanisms():
    r=task('Estimate responses',output_types=['contact_transfer','edge_temperature'],
           method_facts={'thermal_inputs_2d':True,'planar_mesh':True})
    assert not primary(r)
    assert {m['disposition']for m in r['physical_baselines']}=={'REVIEW','CONDITIONAL'}


@pytest.mark.parametrize('text',['交易策略','交易手续费','手续费','历史回放','trading strategy',
    'daily trading strategies','compare transaction costs and portfolio switching'])
def test_specific_ledger_outranks_generic_game_hint(text):
    assert search(CARDS,text,limit=1)[0]['id']=='sim-calendar-replay'


@pytest.mark.parametrize('text',['A marketing strategy for local shops',
    'Plan opening hours when clients face a small processing charge','两家企业协商竞争策略',
    '银行柜台的排队时间和异地汇款手续费','Does the play have no shows on Sunday?'])
def test_no_implicit_trading_or_reservations(text):
    assert set(primary(task(text))).isdisjoint({'sim-calendar-replay','opt-reservation-menu'})


def test_hindsight_not_a_rule():
    q='A trading strategy on daily prices and when to buy. Use dynamic programming.'
    f={'ordered_history':True,'cost_calendar':True}
    r=task(q,method_facts=f)
    assert primary(r)[0]=='sim-calendar-replay' and 'disc-dp' not in primary(r)
    assert all(c['role']=='support_only'for c in grab(r,'disc-dp'))
    assert grab(r,'sim-calendar-replay')[0]['disposition']=='CONDITIONAL'
    x=task(q,method_facts={**f,'switching_account':False})
    assert 'sim-calendar-replay' not in primary(x)
    y=task(q,method_facts={**f,'switching_account':True,'nonanticipative_law':True})
    assert 'disc-dp' in primary(y) and y['comparison_order'][0]['disposition']=='REVIEW'
    z=task(q,method_facts={**f,'cost_calendar':False,'nonanticipative_law':True})
    assert not {'disc-dp','sim-events','sim-calendar-replay'}&set(primary(z))


@pytest.mark.parametrize('text',['Maximum number that fit inside a rectangular rack',
    'Fit into a container with given dimensions','等面积圆盘最多摆放几件，给出坐标'])
def test_area_relaxation_only(text):
    r=task(text,output_types=['packed_coordinates'])
    assert grab(r,'disc-knapsack') and 'disc-knapsack' not in primary(r)
    assert all(m['role']=='relaxation'for m in grab(r,'disc-knapsack'))
    assert grab(r,'opt-packing-witness')[0]['role']=='diagnostic'
    assert 'opt-packing-witness' not in primary(r)


@pytest.mark.parametrize('text',['Estimate the best mix of trips for varying nights and launch times.',
                                '按发车顺序限制相邻间隔，给出同向车次的模板'])
def test_order_does_not_imply_local_sufficiency(text):
    r=task(text,output_types=['time_slots'])
    assert primary(r)[0]=='disc-ordered-schedule'
    assert r['comparison_order'][0]['disposition']=='CONDITIONAL'
    x=task(text,method_facts={'ordered_motion':False,'shift_invariant':True})
    assert 'disc-ordered-schedule' not in primary(x)


def test_batched_service_is_not_implicitly_a_single_server():
    r=task('Delay by priority queue with batch service and standby waiting time',
           output_types=['time_slots','service_counterfactual'])
    assert primary(r)[0]=='sim-events' and 'sim-mm1' not in primary(r)


def test_communication_does_not_get_hypothetical_analysis():
    r=task('Describe the overbooking scheme and the trading strategy in an advertising sheet',
           kind='communication')
    assert not primary(r) and not r['routes']


@pytest.mark.parametrize('text',['How many extra bookings should a hotel accept?',
    'Estimate the effect of overbooking a training course','超售时能否允许志愿者改期',
    'Plan more reservations than available seats'])
def test_unspecified_demand_and_remedies(text):
    r=task(text,output_types=['uncertain_cost','finite_assignment'])
    assert primary(r)[0]=='opt-reservation-menu'
    assert len(r['comparison_order'][0]['missing'])==3
    y=task(text,method_facts={'scenario_probabilities':False})
    assert 'opt-reservation-menu' not in primary(y)


def test_weight_switch_and_episode_are_distinct_outputs():
    f=task('Vary the weights on two prepared scores.',output_types=['weight_intervals','multiple_objectives'])
    assert primary(f)[0]=='opt-weight-regions' and 'eval-topsis' not in primary(f)
    e=task('Report event-level recall with a fixed alert budget.',method_facts={'episode_list':False})
    assert 'stat-episode-recall' not in primary(e)
    assert grab(e,'stat-episode-recall')[0]['disposition']=='REJECTED'
