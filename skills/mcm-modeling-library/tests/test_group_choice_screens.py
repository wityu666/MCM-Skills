"""Check scope of grouped decisions, latent rankings and forward comparison."""
from pathlib import Path
import sys,json,pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from match_tasks import task_routes
from query_models import match_routes,search
C=json.loads((ROOT/'assets/catalog.json').read_text())['cards']
INDEX={c['id']:c for c in C}


def analyze(text,**kw):
    task=dict(id='T',kind='analysis',request=text,deliverables=['output'],dependencies=[],acceptance=['trace'])
    return task_routes({**task,**kw},INDEX,C)


def cards(row):return [m['card_id'] for m in row['comparison_order']]


@pytest.mark.parametrize('text',['Predict a single elimination before each round',
    'Check single-elimination outcomes before using outcomes as input',
    'Which contestant will leave? Give the forecast probability.',
    '在每个候选集中预测谁会出局','给出每组恰好一个选中者的概率。'])
def test_choice_is_not_a_scalar_series(text):
    r=analyze(text)
    assert cards(r)[0]=='stat-choice-logit'
    assert 'ts-arima' not in cards(r)
    assert r['comparison_order'][0]['disposition']=='CONDITIONAL'
    x=analyze(text,method_facts={'single_choice':False})
    assert 'stat-choice-logit' not in cards(x)
    z=analyze(text,method_facts={'single_choice':True,'labels':True,'full_choice_sets':True})
    assert z['comparison_order'][0]['disposition']=='REVIEW'


@pytest.mark.parametrize('text',['Compare the two voting methods for each contestant',
    'Compare percentage and rank aggregation using identical vote vectors',
    'Evaluate alternatives to combine judge and fan rankings',
    '比较评委和观众的两种合并规则','用同一票向量比较选手淘汰顺序'])
def test_rule_replay_is_distinct_from_share_bounds(text):
    r=analyze(text)
    assert cards(r)[0]=='inverse-vote-replay'
    assert 'inverse-share-bounds' not in cards(r)
    assert 'inverse-vote-replay' not in cards(analyze(text,method_facts={'joint_shares':False}))


@pytest.mark.parametrize('text',['Who is in the bottom two based on vote ranks?',
    'How many possible orders put a contestant at the bottom two?',
    '能否用观众排名解释评委救援和本周淘汰结果'])
def test_rank_search_requires_a_single_focus_and_rule(text):
    r=analyze(text,method_facts={'additive_score':False})
    assert 'inverse-rank-support' in cards(r) and 'inverse-share-bounds' not in cards(r)
    assert 'inverse-rank-support' not in cards(analyze(text,method_facts={'focal_exit':False}))


@pytest.mark.parametrize('text',['Effects of professional dancers on scores across seasons',
    'Assess the effect of age, industry and professional partner on placements and inferred votes.',
    '搭档对不同选手特征和名次差异的影响','年龄与行业会怎样影响评分和观众投票'])
def test_confounding_and_limited_support(text):
    row=analyze(text)
    assert cards(row)[0]=='stat-mixed-effects'
    assert any('关联' in g for g in row['gaps'])


@pytest.mark.parametrize('text',['Rank the last two years of monthly output.',
    'Can we predict the number of votes in a national election?',
    'Compare employee turnover by office building and sector.',
    '过去两年有多少行业出现下滑，分别给出排名。','Split the region into three zones with equal area.'])
def test_false_positive_neighbors(text):
    ids={r['id']for r,h in match_routes(text)}
    assert ids.isdisjoint({'rank-exit','conditional-choice','same-ballots','participant-factors'})


def test_joint_outputs_respect_eligibility_and_communication():
    q='Compare the same ballots for judges and fans and the single elimination probability'
    outputs=['rule_replay','rank_exit_support','single_choice_probability']
    r=analyze(q,output_types=outputs)
    assert cards(r)[:3]==['inverse-vote-replay','inverse-rank-support','stat-choice-logit']
    assert not analyze(q,kind='communication')['routes']
    assert search(C,'条件选择',limit=1)[0]['id']=='stat-choice-logit'


@pytest.mark.parametrize('text',['Model reservations and revenue with a changing arrival rate.',
                              'How do no-shows affect ticket holders and available seats?',
                              '根据到场人数的共同冲击评估次日运力与购票需求。'])
def test_demand_is_not_a_route_assignment(text):
    r=analyze(text,output_types=['uncertain_cost'])
    assert cards(r)[0]=='opt-reservation-menu'
    assert 'disc-time-expanded-flow' not in cards(r)
    assert r['comparison_order'][0]['disposition']=='CONDITIONAL'


def test_alternative_operating_conditions_do_not_use_invented_frequencies():
    r=analyze('Compare the chosen rule under alternative conditions and a service safeguard.',
              method_facts={'scenario_probabilities':False})
    assert 'opt-stochastic' not in cards(r)
    assert any('情景' in str(v['baseline']) for v in r['routes'])
    assert 'opt-reservation-menu' not in cards(analyze('Annual attendance at a museum over two decades.'))
