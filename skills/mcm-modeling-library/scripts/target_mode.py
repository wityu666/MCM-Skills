"""Read the target as requested, independently of any method IDs or model scores."""

import re
from task_scope import history_only

PROMPTS = {
    'none': '当期关系或复核。先确定对象、单位和范围，不由关键词另起预报。',
    'retrospective': '限于过去的观测窗。回放时还原每个时点真正可见的数据与分母。',
    'conditional': '按给定运行情景或分布重算。没有分支概率只给分支值、界或转折点。',
    'mechanism': '用初态、方程和边界逐段推进。传递末态，核单位、守恒、步长与首达。',
    'time_series': '沿同一时间轴外推。核发布时点、滚动起点、步长分组和独立留出。',
    'new_case': '面向未见对象。整组隔离同源记录，另查覆盖、分层误差和部署漂移。',
    'unsupported': '先分离缺证据的外推，保留能回答的部分，给反例、界或最小补采。',
}


def target_mode(request, decision, status, topics, *, relations=frozenset()):
    """Return a provisional scope, not an authorization to make a forecast.

    Scope can be uncertain when a prompt combines targets. Include both the
    trigger and the reason for priority so that the reader can split them.
    """
    text = ' '.join(request.split())

    def find(pattern):
        return re.search(pattern, text, re.I)

    def tag(mode, rule, hit=None):
        return mode, dict(check=PROMPTS[mode], rule=rule, anchor=hit[0] if hit else None)

    if decision in {'REUSE', 'COMMUNICATION'}:
        return tag('none', 'existing_material')
    if status == 'INSUFFICIENT':
        return tag('unsupported', 'evidence_gap')
    if status == 'BRANCHES':
        return tag('conditional', 'branches')
    if history_only(text) and find(r"existing predictions?|archived|existing forecasts?|earlier forecasts?|已发预测|原预测|过去预报"):
        return tag("retrospective","existing_prediction_audit")
    if 'held-probabilities' in topics and not find(
        r'\b(?:next|future|ahead|predict|generate|tomorrow)\b|下一|未来|外推|明天'):
        return tag('retrospective','matched_probability_audit')
    if 'storage-routing' in topics and not find(r'do not use .{0,16}storage|不用.{0,7}蓄量|不采用.{0,7}调蓄') and not find(
        r'\b(?:last year|observed losses|measurement error|recorded peaks)\b|实测误差|已记录峰值'):
        return tag('mechanism','implicit_storage_balance')
    if "mech-contact-envelope" in relations or "sim-corridor-flow" in relations:
        return tag("mechanism", "bounded_physical_response")
    if "ts-cointegration" in relations and find(
        r"before.{0,34}forecast|test|reference values|critical values|long.run (?:link|relation)|statistical evidence|检验|长期关系|单位根|临界值"
    ) and not find(r"next (?:month|period)|forecast both|下一期|预测未来"):
        return tag("retrospective", "estimated_equilibrium_test")
    if "ts-garch" in relations and find(
        r"variance forecasts?|forecast.{0,15}variance|predict.{0,15}volatility|波动率预测|方差预测|预测方差|未来.{0,6}方差"
    ) and not history_only(text):
        return tag("time_series", "variance_instead_of_level")
    if "ts-vecm" in relations and find(r"forecast|predict|预报|预测") and not history_only(text):
        return tag("time_series", "error_correction_forecast")
    if relations & {"inverse-rank-support", "inverse-share-bounds", "inverse-vote-replay"} and find(
        r"eliminat|jury|audience|rank sum|名次|观众|评委|淘汰"
    ):
        return tag("retrospective", "observable_ballot_constraints")
    if relations & {"opt-robust", "opt-stochastic", "opt-minimax-regret", "opt-scenario-cvar", "opt-recourse-menu"}:
        return tag("conditional", "uncertainty_and_recourse")
    if "ml-hmm" in relations and find(
        r"most (?:likely|probable).{0,22}(?:path|sequence)|using all|最可能.{0,8}(?:路径|序列)|全部观测"
    ) and not find(r"forecast|tomorrow|next unobserved|预测未来|预报"):
        return tag("retrospective", "decoded_history")
    if "stat-mixed-effects" in relations and find(
        r"predict for|new (?:participant|unit|group|site|subject|entity|individual)|only (?:one|two|a few) (?:records?|measurements?)|新(?:个体|群体|对象|地区|样本|人)|新来者"
    ) and not find(r"tomorrow|next (?:month|week|day|hour)|未来|预测下"):
        return tag("new_case", "partial_pooling_new_unit")
    if 'sim-markov' in relations and find(r'以后|之后|几晚|晚后|步后|天后|未来|往后|次日|下一步|第.{0,5}(?:期|天|步)|\b(?:after|steps? later|tomorrow|next (?:day|period))\b'):
        return tag('conditional', 'specified_transition')
    if 'sim-mdp' in relations and find(
        r'\b(?:probabilities|transitions?|discount|future rewards?)\b|转移概率|折现|贴现|未来回报'
    ):
        return tag('conditional','given_policy_transitions')
    if 'mech-heat-diffusion-cn' in relations and find(
        r'时间步|断电|秒后|冷却|温度随时间|\b(?:time step|cooling|after|evolution|time course)\b'
    ):
        return tag('mechanism','given_heat_dynamics')
    if 'ctrl-arx-identification' in relations and not history_only(text) and find(
        r"预报|预测|下一|未来|\b(?:predict\w*|forecast\w*|next|future)\b"
    ):
        return tag("time_series", "lagged_input_output")
    if 'ts-paired-lags' in relations and find(
        r'回算|历史|哪[些个].{0,12}(?:时点|日|小时)|打分|平均绝对误差|共同样本|已发生|'
        r'\b(?:scoring|scored|which dates|which days|compare errors|common targets|observed errors|historical)\b'):
        return tag('retrospective','paired_recorded_issues')
    if relations & {'mech-heat-diffusion-cn','mech-linear-compartments','sim-cellular'} and find(
        r'第.{0,6}步|之后|分钟后|小时后|末态|末时刻|几步|轮后|下一个时刻|推进|向前|'
        r'\b(?:after|advance|next step|following state|using the rule|time steps?|at the end)\b'):
        return tag('mechanism','specified_dynamics')
    if 'opt-reservation-menu' in relations and find(
        r'到场|缺席|预约|预订|订位|出席|超员|\b(?:arrivals?|bookings?|tickets?|no.shows?|attendance)\b'):
        return tag('conditional','attendance_scenarios')
    if relations & {'stat-risk-set','stat-competing-incidence'} and find(
        r'随访|观察日|终止日|在险|停止跟踪|跟踪到|截止日|未失效|末次|'
        r'\b(?:follow.up|tracking|censor\w*|last seen|still under observation)\b') and not find(
        r'未来|明年|新一批|未见|\b(?:next month|new cohort|untested|future)\b'):
        return tag('retrospective','observed_event_times')
    if 'sim-fluid-wait' in relations and find(r'\b(?:recorded|observed|measured)\b|已测|实测|记录'):
        return tag('retrospective', 'observed_rate_path')
    if 'ml-shap' in relations and not find(r'next year|tomorrow|未来|明天|下一年'):
        return tag('none', 'fixed_prediction_attribution')
    if 'sim-brownian' in relations and find(r'chance|probability|概率|可能性'):
        return tag('conditional', 'specified_random_law')
    if 'mech-ode-ivp' in relations and find(r'ground|falls?|speed on|release height|落地|落下'):
        return tag('mechanism', 'mechanical_response')
    if relations & {'ts-ets','ts-arima'} and not history_only(text) and find(
        r'(?:for|next) (?:weeks?|days?|months?|years?)\s+\d|后.{0,10}预计|未来.{0,8}预测'):
        return tag('time_series', 'updated_innovation')
    if relations & {'ts-var','ts-garch','ts-sarima','ts-ets','ts-arima','ts-arma','ts-vecm'} and not history_only(text) and find(
        r'\b(?:forecast\w*|future|tomorrow|predict\w*|ahead)\b|预报|预测|外推|明天|下一'
    ):
        return tag('time_series', 'series_path')
    if relations & {'stat-choice-logit','stat-bradley-terry','stat-pls','ml-probability-calibration','ml-collaborative-filtering'} and find(
        r'新(?:样本|菜单|候选|名单|一批|批次|对象|上架)|未见|下一次|未参与|留出批次|later ratings?|unrated|not rated|\b(?:new|unseen|next|untested|held.out|future)\b'
    ):
        return tag('new_case', 'new_observational_unit')
    if relations & {'stat-episode-recall','stat-capacity-cutoff','stat-share-account'} and not find(
        r'未来|外推|明年|tomorrow|\bforecast(?:ing)? next\b'
    ):
        return tag('retrospective','observed_outcomes')
    if relations & {'ts-calendar-paths','ts-path-forecast'} and not history_only(text) and find(
        r'未来|预测|预报|明天|后续时点|外推|\b(?:predict\w*|forecast\w*|ahead|next|tomorrow|future)\b'
    ) and not find(
        r'现有预测|历史预测|已发预测|旧预测|回放|复算|验证原表|\b(?:archived|already issued|past forecasts?|replay)\b'
    ):
        return tag('time_series', 'ordered_path')
    if relations & {'num-quadrature','num-finite-difference','num-piecewise-linear','num-spline'} and find(
        r'测得|读数|记录|实测|取样|\b(?:observed|samples?|readings?|measured|recorded)\b'
    ) and not find(r'预测|未来|前瞻|外推|\b(?:future|forecast|predict|extrapolate|tomorrow)\w*\b'):
        return tag('retrospective','given_grid')
    if 'ts-seasonal-naive' in relations and not history_only(text):
        return tag('time_series', 'repeated_phase')
    if 'mech-logistic-growth' in relations and find(r'when|until|growth over|多久|何时|多少天|达到|到达时间'):
        return tag('mechanism', 'continuous_threshold')
    if topics & {'normal-modes', 'mixture-game', 'brokerage', 'fixed-layout'} and not find(
        r'未来|外推|轨迹|\b(?:forecast|trajectory|extrapolate)\w*\b'
    ):
        return tag('none', 'static_property')
    if 'nearest-responses' in topics:
        return tag('new_case', 'held_unit')
    if 'recursive-mean' in topics and not history_only(text):
        return tag('time_series', 'recursive_history')
    if 'switching-state' in topics or (
        'interface-reflection' in topics and find(r'脉冲|闪光|回波能量|入射能量|flash|pulse|incident energy')
    ):
        return tag('mechanism', 'prescribed_input_response')
    if 'robust' in topics and find(r'概率未知|预算|不确定|budget|every possible|all realizations'):
        return tag('conditional', 'uncertainty_set')
    if topics & {'basket-support', 'panel-change', 'probability-bins'} and not find(
        r'未来|明年|预测|预报|明天|今后|下一期|\b(?:forecast\w*|predic\w*|extrapolate|next year|tomorrow|future)\b'
    ):
        return tag('retrospective', 'observed_sample')
    if 'unknown-combination' in topics and find(
        r'更换后|替换后|改变其中|单独干预|(?:predict|after).{0,40}(?:replac\w*|intervention|changing only)'
    ):
        return tag('unsupported', 'separate_components_needed')
    if "mech-ode-ivp" in relations and "normal-impact" in topics and find(
        r"after (?:impact|separation|contact)|post.impact|after the (?:impact|collision)|分离后|碰撞后|撞后|碰后"
    ):
        return tag("mechanism", "specified_state_after_contact")
    if 'normal-impact' in topics and not find(
        r'碰撞后.{0,8}(?:轨迹|飞行|位移)|trajectory after|post.impact flight'
    ):
        return tag('none', 'instantaneous_event')
    if topics & {
        'pair-skill',
        'varying-coefficients',
        'joint-calibration',
        'conditional-choice',
        'counts',
        'classification',
        'ratings',
        'readable-tree',
        'deployment-outcome',
        'group-effects',
    }:
        fresh = find(
            r'新(?:人|组别|班级|名单|组合|个体|对象|批次|候选|样本|学员|页面)|未见|未出现|从没.{0,6}(?:过手|出现|见过)|'
            r'\b(?:unseen|new|next|future)\s+(?:[a-z-]+ )?(?:case|unit|group|observation|item|workshop|display|piece|client|person|menu|sample|site|cohort|proposal|parcel|user|pair|product)s?\b'
        )
        if fresh:
            return tag('new_case', 'new_sample', fresh)
    if topics & {'long-equilibrium', 'coupled-history', 'scale-dynamics'}:
        future = find(r'预报|外推|预测|未来|\b(?:predict|forecast|extrapolate)\w*\b')
        if future and not history_only(text):
            return tag('time_series', 'learned_dynamics', future)
    if topics & {'scheduled-flow', 'delivery-network', 'connected-water'}:
        return tag('conditional', 'given_operating_conditions')
    if topics & {'surface-recession', 'ecological-coupling', 'space-time-spread', 'plane-heat'}:
        initial = find(
            r'初温|初值|当前|状态|初始|每轮|下一|升至|'
            r'\b(?:initial|starts?|patterns?|evolution|next|first time|per.capita)\b'
        )
        if initial:
            return tag('mechanism', 'state_law', initial)
    if 'population' in topics and find(r'连续瞬时|每分钟|每小时|initial mass|instantaneous rates?'):
        return tag('mechanism', 'transfer_rate')
    if topics & {
        'rank-exit',
        'latent-process',
        'filter',
        'tracking',
        'episode-audit',
        'competing-outcomes',
        'censored-duration',
    }:
        past = find(
            r'往届|回看|复盘|已结束|记录|截至|观察结束|采样|观测|测量|old recording|recorded data|past observations|given sequence|entire recording|follow.up|recorded|readings?'
        )
        if past and not find(r'明年|未来|下一期|预测下|forecast|next season|next observation'):
            return tag('retrospective', 'observed_records', past)
    if (
        'share-accounting' in topics
        and find(r'去年|往年|两个年度|两年间|previous years?|between two years')
        and not find(r'明年|预测|未来|forecast|next year')
    ):
        return tag('retrospective', 'observed_decomposition')
    if 'paired-lag' in topics and find(r'只在|无需报|已公布|only compare|previously released|score only'):
        return tag('retrospective', 'historical_pairs')

    replay = find(
        r'回放|重放|复盘|重建历史|旧预报|事后|往年.{0,9}误差|历史.{0,10}(?:窗|数据内|区间|回测|误差)|'
        r'过去.{0,14}(?:实际|发生|估计|差异)|已有.{0,6}(?:预测值|预测记录)|只在.{0,12}期内|'
        r'\b(?:in hindsight|replay\w*|backtest\w*|retrospect\w*|already (?:made|observed)|'
        r'past forecasts?|recorded period|observed (?:period|window|interval)|within the sample)\b'
    )
    forward = find(
        r'预测|预报|外推|下(?:一|个)?[日季月周期年轮次]|明[天早日年]|未来|超出观测|'
        r'\b(?:predict\w*|forecast\w*|extrapolat\w*|tomorrow|future|(?:next|coming) (?:\w+ )?(?:day|month|year|period|week|hour|value)s?)\b'
    )
    evaluation = find(
        r'只.{0,6}(?:比较|算|评|限)|事后|不.{0,5}(?:预测|预报|外推)|'
        r'\b(?:only|score|evaluate|compare|assess|error|accuracy|no (?:new|future))\b'
    )
    explicit_future = find(
        r'另.{0,8}(?:外推|给出下|预报)|明[天日年]|下(?:一|个)?[月季周日年]|'
        r'\b(?:tomorrow|then (?:predict|forecast)|next (?:year|month|week|day))\b'
    )
    if history_only(text) or (replay and (not forward or (evaluation and not explicit_future))):
        return tag('retrospective', 'observed_window', replay)
    unit = find(
        r'新(?:对象|用户|顾客|成员|设备|地区|患者|门店|站点|样本|个体|申请|候选|地点|产品|场地|人群)|'
        r'未见|从未.{0,6}(?:出现|参加|接触)|样本外个体|新一批|另一家|'
        r'\b(?:unseen|new (?:case|entr[yia]|applicant|user|product|customer|district|subject|machine|'
        r'member|item|patient|person|sample|site|cohort|batch|group|unit|store|location|client|candidate)s?|'
        r'held.out (?:group|unit|site)s?|previously unobserved)\b'
    )
    if unit and (
        forward
        or topics
        & {
            'deployment-outcome',
            'pair-skill',
            'readable-tree',
            'paired-deployment',
            'classification',
            'censored-duration',
            'intervals',
        }
        or find(r'分类|覆盖|判别|推荐|置信|估计|打分|\b(?:classify|estimate|coverage|recommend|score)\b')
    ):
        return tag('new_case', 'different_units', unit)

    scenarios = find(
        r'情景|场景|各状态|各工况|稳态概率|长期比例|已知.{0,8}分布|随机.{0,6}(?:到达|需求|试验|变化)|'
        r'\b(?:scenarios?|regimes?|steady.state probabilities|probability distribution|'
        r'random (?:events?|arrivals?|demand)|each possible outcome|under each|worst.case regret)\b'
    )
    if scenarios or topics & {
        'fixed-regret',
        'finite-transition',
        'conditional-trials',
        'conditional-choice',
        'recourse-actions',
        'weather-weights',
        'mixture-game',
        'conditional-randomness',
        'inventory-choice',
        'finite-repairs',
        'scenario-comparison',
        'multi-period-peak',
    }:
        return tag('conditional', 'state_or_distribution', scenarios)
    if topics & {'queues', 'operations-rule', 'receiving-capacity'} and find(
        r'稳态|长期|拒绝率|阻塞|等待|队列|缓冲|steady.state|blocking|long.run|arrivals?|waiting'
    ):
        return tag('conditional', 'given_service_process')
    law = find(
        r'初始|初态|初温|初值|演化|逐步推进|流入|增长率正比|每隔.{0,8}减少|释放后|冷却到|时刻首次|'
        r'\b(?:starts? (?:at|with|from)|initial(?:ly)?|evolves?|first passage|propagate|'
        r'at time zero|after release|rate proportional|recurrence|motion of)\b'
    )
    motion = topics & {
        'first-passage',
        'draining',
        'thermal',
        'battery',
        'forced-motion',
        'continuous-growth',
        'growth-pulses',
        'relative-state',
        'population-response',
        'continuous-queue',
        'ecological-coupling',
        'resource-balance',
        'surface-recession',
        'receiving-capacity',
        'space-time-spread',
        'ode',
        'population',
        'transport',
        'balance',
        'route-work',
    }
    if motion and (
        law
        or forward
        or find(
            r'多久|达到|轨迹|何时|每秒|多长时间|变化过程|切换后|起始电量|'
            r'\b(?:trajectory|how long|when|reaches?|until|time to|before it stops|after shutoff)\b'
        )
    ):
        return tag('mechanism', 'state_evolution', law)
    if forward and topics & {
        'forecast',
        'seasonal',
        'paired-lag',
        'paired-trend',
        'hourly-paths',
        'period-volume',
        'coupled-history',
        'differenced-history',
        'scale-dynamics',
        'future-reports',
        'long-equilibrium',
        'random-increments',
        'system-identification',
    }:
        return tag('time_series', 'future_on_same_axis', forward)
    if replay or (
        topics
        & {
            'observed-integral',
            'observed-derivative',
            'episode-audit',
            'observed-crossing',
            'observed-onset',
            'sample-replay',
            'paired-deployment',
            'paired-lag',
            'paired-trend',
        }
        and not explicit_future
    ):
        return tag('retrospective', 'recorded_history', replay)
    if forward and find(
        r'逐[年月日时周]|历[年月]|按月|时间序列|历史记录|'
        r'\b(?:series|hourly|annual|monthly|weekly|daily|time.stamped)\b'
    ):
        return tag('time_series', 'measured_series', forward)
    if law and find(
        r'每[时秒分]|变化率|方程|守恒|后.{0,6}(?:时刻|位置|浓度|温度)|'
        r'\b(?:per second|equation|derivative|rate of change|per minute|dynamics)\b'
    ):
        return tag('mechanism', 'given_law', law)
    if topics & {'risk', 'queues', 'monte-carlo', 'random-increments', 'sequential-policy'} and find(
        r'概率|风险|期望|随机|\b(?:probabilit\w*|chance|risk|expected|random)\b'
    ):
        return tag('conditional', 'outcomes')
    return tag('none', 'no_clear_projection')
