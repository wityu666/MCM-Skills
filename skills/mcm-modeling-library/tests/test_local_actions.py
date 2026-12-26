"""Independent-period controls, resource constraints and neighboring tasks."""
import json
from pathlib import Path
import sys
import pytest

LIB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIB/'scripts'))
from match_tasks import task_routes
from query_models import match_routes, search
CARDS = json.loads((LIB/'assets/catalog.json').read_text())['cards']
INDEX = {x['id']:x for x in CARDS}


def review(text, facts=None, outputs=None, **kwargs):
    item = dict(id='A', kind='model', request=text, deliverables=['decision'],
                dependencies=[], acceptance=['validate'], method_facts=facts or {},
                output_types=outputs or [])
    return task_routes({**item, **kwargs}, INDEX, CARDS)


def main(row):
    return {x['card_id']:x for x in row['comparison_order']}


def matches(row, name):
    return [m for r in row['routes'] for m in r['candidates'] if m['card_id']==name]


@pytest.mark.parametrize('text',[
    'Adjust the water-flow as wind conditions change.',
    'Adjust brightness from an ambient light measurement.',
    'Select a setting for the valve on every minute from the pressure sensor.',
    'Adjust the power based on the available temperature measurements.',
    'At each step choose the largest feasible setting from the list.',
    '随当前风速和风向调节开度。','依据观测逐步选择档位','用压力传感器确定阀门开度',
    '按风速风向求下一分钟控制档，权衡展示与外溢。','按当前照度调节亮度。'])
def test_offer_conditional_baseline_before_dp(text):
    r=review(text, outputs=['successive_actions','multiple_objectives'])
    assert r['comparison_order'][0]['card_id']=='ctrl-local-menu'
    assert main(r)['ctrl-local-menu']['disposition']=='CONDITIONAL'
    assert main(r)['disc-dp']['disposition']=='CONDITIONAL'
    assert all('REVIEW'!=x['disposition'] for x in matches(r,'disc-dp'))
    assert any('逐期可分' in g for g in r['gaps'])
    assert search(CARDS,text,limit=1)[0]['id']=='ctrl-local-menu'


FLAGS={'action_grid':True,'control_history':True,'stage_separable':True}


def test_finest_feasible_level_and_action_independence():
    x=review('Each day decide how much to produce', FLAGS)
    assert list(main(x))==['ctrl-local-menu']
    assert main(x)['ctrl-local-menu']['disposition']=='REVIEW'
    y=review('Decision', {**FLAGS,'action_grid':False},['local_action_menu'])
    assert not main(y)
    assert matches(y,'ctrl-local-menu')[0]['disposition']=='REJECTED'
    assert all(c['role']=='support_only' for c in matches(y,'disc-dp'))


@pytest.mark.parametrize('k',list(FLAGS))
def test_false_or_missing_never_promotes_menu(k):
    for v in (False,None):
        r=review('Control at each step',{**FLAGS,k:v},['local_action_menu'])
        if v is False:
            assert 'ctrl-local-menu' not in main(r)
        else:
            assert main(r)['ctrl-local-menu']['disposition']=='CONDITIONAL'


def test_rate_limited_or_budgeted_control_requires_state_and_transition():
    prompt='Adjust the valve using a pressure sensor. Use dynamic programming.'
    r=review(prompt,{**FLAGS,'stage_separable':False})
    assert 'ctrl-local-menu' not in main(r)
    assert main(r)['disc-dp']['disposition']=='CONDITIONAL'
    ok=review(prompt,{**FLAGS,'stage_separable':False,'nonanticipative_law':True})
    assert main(ok)['disc-dp']['disposition']=='REVIEW'
    bad=review(prompt,{**FLAGS,'stage_separable':False,'nonanticipative_law':False})
    assert not set(main(bad))&{'ctrl-local-menu','disc-dp','sim-mdp','opt-stochastic'}
    assert all(len(v['failed'])==1 for v in matches(bad,'disc-dp'))


def test_known_future_path_cannot_reenter_by_another_rule():
    for k in ('nonanticipative_law','control_history'):
        r=review('Choose a setting at each step. Dynamic programming.',{
            'stage_separable':False,'control_history':True,'nonanticipative_law':True,k:False})
        assert not set(main(r))&{'ctrl-local-menu','disc-dp','sim-mdp','opt-stochastic'}


def test_no_implicit_grid_on_generic_repeated_problem():
    q='Use dynamic programming for a replacement policy'
    row=review(q)
    assert 'ctrl-local-menu' not in main(row)
    assert main(row)['disc-dp']['disposition']=='CONDITIONAL'
    assert main(review(q,{'nonanticipative_law':True}))['disc-dp']['disposition']=='REVIEW'
    assert not set(main(review(q,{'nonanticipative_law':False})))&{'disc-dp','sim-mdp','opt-stochastic'}


@pytest.mark.parametrize('text',[
    'Measure light levels over an hour to estimate average speed.',
    'Estimate wind speed and direction.',
    'Adjust the design for the temperature sensor casing.',
    'Select a setting for a play about a community theatre.',
    '每分钟的风速读数是否足以推算风向？','比较班次和补充库存之间的关系。','划分两个难度档位。'])
def test_false_positives(text):
    assert 'local-action' not in {r['id']for r,_ in match_routes(text)}


def test_memo_and_clock():
    a=review('Adjust the power after each temperature measurement.',FLAGS)
    assert not review('Write a memo about setting the valve',FLAGS,['local_action_menu'],
                      kind='communication')['routes']
    x=review('Use your model to vary the assumptions.',kind='analysis',
             dependencies=['A'],id='B')
    assert 'ctrl-local-menu' not in main(x)
    z=task_routes(dict(id='Z',request='Use your model to vary the assumptions.',kind='analysis',
        dependencies=['A'],acceptance=['test'],deliverables=['gain']),INDEX,CARDS,[a])
    assert main(z)['ctrl-local-menu']['disposition']=='CONDITIONAL'
    assert len(main(z)['ctrl-local-menu']['missing'])==3
