"""Relations with confounding language. Examples deliberately have no project-specific IDs."""

import json
from pathlib import Path
import subprocess
import sys
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / 'scripts'))
from intake import standalone
from match_tasks import brief


def screen(q, **extra):
    return standalone(dict(text=q, **extra))['tasks'][0]


@pytest.mark.parametrize(
    'q,method',
    [
        (
            'Consider a suspended cable with uniform load per horizontal length. Derive the allowable lengths.',
            'num-quadrature',
        ),
        ('路线只能从两段界面过界，路程最短不一定最快，两块地速度不同。求过界点。', 'opt-nlp'),
        ('The annual harvest follows growth. How much stock can the forest support?', 'mech-logistic-growth'),
        ('利用相邻层温差和换热系数判断升温过程。目标为合格时间，需分辨哪种外壳先达标。', 'mech-ode-ivp'),
        (
            'Ice slabs share heat by conductance. Check the temperature difference under two settings.',
            'mech-ode-ivp',
        ),
        ('误差只在可比日期上算，比较滞后预测与昨日预测。', 'ts-paired-lags'),
        (
            'At each store the model has a different error. Compare the held out stores using equal weight.',
            'ml-preprocessing-validation',
        ),
        ('Every pupil must be reached, even during an outage. Find the cheapest subset of sites.', 'opt-milp'),
        (
            'Compare the standardized rates for two groups under the target mix and bound missing outcomes.',
            'stat-standardized-bounds',
        ),
        (
            'What value does perfect information have when an extra order gives a profit after demand is known?',
            'opt-recourse-menu',
        ),
        ('各层内做简单随机抽样，估算有瑕疵的全批总数。', 'stat-stratified-share'),
        ('管网容量有限，可以重新配流。完全停用任一管道时，最大输送量是多少？', 'disc-flow'),
        (
            'Irreversible loss and sale are terminal events. Other exits are censored. Estimate incidence.',
            'stat-competing-incidence',
        ),
    ],
)
def test_model_relationship(q, method):
    r = screen(q)
    assert method in [v['card_id'] for v in r['comparison_order'][:3]]


@pytest.mark.parametrize(
    'text,avoid',
    [
        ('从方程出发判断厚度，要同时满足导热和成本要求。', 'occupancy'),
        ('将样本按各层内随机抽取，估计总体比例。结论不能再推广到其他风险层。', 'competing-outcomes'),
        ('区分两种热流。目标为核对两个读数。冷却机理能否分辨？', 'classification'),
        (
            'Calculate standardized rates for the target mix. Are renewals different due to population composition?',
            'renewal',
        ),
        ('从角度和速度出发，比较过界的最快入口和最短行程。', 'shortest'),
    ],
)
def test_single_tokens_do_not_override_scope(text, avoid):
    assert avoid not in [r['topic'] for r in screen(text)['routes']]


def test_arc_abbreviation():
    r = screen('有向边 SA 8，AB 4，BT 8，容量见边表，求最大流。')
    assert 'opt-sa' not in r['mentions']
    assert 'opt-sa' in screen('用模拟退火求最优解。')['mentions']


@pytest.mark.parametrize(
    'q,state',
    [
        ('Please verify the calculation only. No new analysis.', 'REUSE'),
        ('Audit only the original formula. Is its optimum incorrect?', 'REUSE'),
        ('只核对表内合计，说明错误。', 'REUSE'),
        ('只写一段图注，根据已有试算说明效果，不要重新建模。', 'COMMUNICATION'),
        ('Deliver only the abstract and a caption from an approved simulation.', 'COMMUNICATION'),
    ],
)
def test_reuse_scope(q, state):
    r = screen(q)
    assert r['work_review'] == state and not r['comparison_order']


def test_separate_unobserved_cause_and_out_of_time_forecast():
    q = 'The customers were self-selected. Estimate standardized rates under a common mix with missing outcomes. What causal lift can we forecast next month?'
    r = screen(q)
    assert r['forecast_review'] == 'INSUFFICIENT' and any(
        t['card_id'] == 'stat-standardized-bounds' for t in r['comparison_order']
    )
    assert not any(t['card_id'].startswith('ts-') for t in r['comparison_order'])
    assert screen('估计当前样本中位数。只有一个时点，明年是否可预测？')['forecast_review'] == 'INSUFFICIENT'
    assert screen('全年每周有记录，只有一天出现故障。预测未来需求。')['forecast_review'] != 'INSUFFICIENT'


def test_review_scope_not_a_veto_on_new_work():
    assert screen('只核对第一段，同时计算最低收费。')['work_review'] != 'REUSE'
    assert screen('Audit the first item only and predict demand next month.')['work_review'] != 'REUSE'


def test_projection_and_descriptive_audit():
    r = screen('根据热容、温差和边界条件给出温度下降过程。')
    assert r['conditional_projection']['status'] == 'CHECK_CONDITIONS'
    assert r['forecast_review'] == 'NOT_REQUESTED'
    z = screen('Given the observed history, forecast future weekly demand.')
    assert z['conditional_projection']['status'] == 'NOT_FLAGGED'


def test_passage_and_linked_reviews(tmp_path):
    a = standalone(
        dict(
            problem_text='Same units throughout',
            questions=[
                dict(id='a', text='1. Compute the stock.\n2. Compare the alternatives.'),
                dict(id='b', text='Estimate future demand.', dependencies=['a']),
                dict(id='c', text='Explain the result in a memo.', dependencies=['b']),
            ],
        )
    )
    assert a['tasks'][0]['affected_if_changed'] == ['b', 'c']
    assert 'C002' in brief(a) and 'Same units throughout' in brief(a)
    p = subprocess.run(
        [
            sys.executable,
            '-B',
            str(HERE / 'scripts/intake.py'),
            '--file',
            str(HERE / 'assets/intake-example.json'),
            '--brief',
        ],
        cwd=tmp_path,
        check=True,
        text=True,
        capture_output=True,
    )
    assert '分支' in p.stdout and '复核' in p.stdout and '待确认 dependencies' not in p.stdout
    assert not list(tmp_path.iterdir())


def test_cycle_does_not_establish_a_causal_order():
    docs = [dict(id='a', text='noise', dependencies=['b']), dict(id='b', text='more', dependencies=['a'])]
    z = standalone(docs)
    assert z['coupled_tasks'] == [['a', 'b']] and all('循环' in str(v['gaps']) for v in z['tasks'])
    assert z['tasks'][0]['affected_if_changed'] == ['b']


@pytest.mark.parametrize(
    'k,label,blocked',
    [
        ('fixed_mix', 'standardized_bounds', 'stat-standardized-bounds'),
        ('lag_clock', 'matched_lags', 'ts-paired-lags'),
        ('force_balance', 'equilibrium_shape', 'num-quadrature'),
        ('travel_domains', 'boundary_time', 'opt-nlp'),
        ('pulse_law', 'post_event_stock', 'mech-logistic-growth'),
        ('recourse_menu', 'adaptive_payoff', 'opt-recourse-menu'),
        ('comparison_design', 'deployment_error', 'ml-preprocessing-validation'),
    ],
)
def test_important_false_conditions_cannot_be_ignored(k, label, blocked):
    row = screen('Find the best choice.', method_facts={k: False}, output_types=[label])
    assert blocked not in [t['card_id'] for t in row['comparison_order']]
    assert any(t['card_id'] == blocked and t['failed'] for v in row['routes'] for t in v['candidates'])
