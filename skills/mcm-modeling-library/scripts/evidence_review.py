"""Explicit and textual evidence for one forecast target.

A typed review is evidence supplied by the analyst, never inferred from the
letter, file name, or the availability of a method. Plain-text warnings must
be reconciled by a human or model with the original source and data.
"""

import re
from task_scope import history_only


def _text(x):
    return isinstance(x, str) and bool(x.strip())


def _explicit(data):
    if not isinstance(data, dict):
        raise ValueError('forecast_evidence must be an object')
    allowed = {'kind', 'support', 'target', 'issue', 'basis', 'branches', 'missing', 'obtain', 'can_answer'}
    if data.keys() - allowed:
        raise ValueError('Unknown field in forecast_evidence')
    kind = data.get('kind')
    if kind in ('observation', 'communication', 'design'):
        if data.keys() != {'kind'}:
            raise ValueError('Keep predicted and non-predicted targets separate')
        return 'NOT_REQUESTED'
    if kind != 'forecast' or not all(_text(data.get(k)) for k in ('target', 'issue', 'basis')):
        raise ValueError('Specify the forecast target, issue time, and supporting evidence')
    label = data.get('support')
    fields = data.keys() - {'kind', 'support', 'target', 'issue', 'basis'}
    if label == 'supported' and not fields:
        return 'ELIGIBLE'
    if label == 'branches' and fields == {'branches'}:
        groups = data['branches']
        if (
            not isinstance(groups, list)
            or len(groups) < 2
            or any(
                not isinstance(g, dict) or set(g) != {'name', 'basis'} or not all(_text(x) for x in g.values())
                for g in groups
            )
            or len({g['name'].strip().casefold() for g in groups}) != len(groups)
        ):
            raise ValueError('Provide distinct decision branches, each with evidence')
        return 'BRANCHES'
    if (
        label == 'insufficient'
        and fields == {'missing', 'obtain', 'can_answer'}
        and all(_text(data[k]) for k in fields)
    ):
        return 'INSUFFICIENT'
    raise ValueError('Declare support with the matching evidence fields')


def review_evidence(task, intent, topics, facts, default):
    text = ' '.join(task.get('request', '').split()) if _text(task.get('request')) else ''

    def cue(pattern):
        return re.search(pattern, text, re.I)

    data = task.get('forecast_evidence')
    explicit = _explicit(data) if 'forecast_evidence' in task else None
    result = dict(status=default, source='screen', declared=data, conditions=[], anchors=[])
    if history_only(text):
        if explicit and explicit != 'NOT_REQUESTED':
            raise ValueError('A forecast declaration conflicts with a history-only request. Split the targets.')
        return dict(result, status='NOT_REQUESTED', source='statement_limit')
    if explicit == 'NOT_REQUESTED' and set(task.get('output_types', [])) & {
        'numerical_forecast',
        'hourly_load',
        'matched_lags',
        'rolling_comparison',
        'joint_forecast',
        'integrated_forecast',
    }:
        raise ValueError('Reconcile the numeric forecast output with the non-forecast declaration')
    reasons = result['conditions']
    anchors = result['anchors']
    if (
        'probability-bins' in topics
        and intent['work'] not in ('reuse', 'writing')
        and cue(
            r'对应关系.{0,8}(?:丢失|缺失)|未保留.{0,16}(?:对应|标签|组别)|nobody kept|cannot link|cross.tabulation is missing'
        )
        and cue(
            r'专属|新对象|分组概率|新群体|specific chance|individual probability|next .{0,24}(?:case|group|item)'
        )
    ):
        return dict(
            result,
            status='INSUFFICIENT',
            source='statement_cues',
            conditions=[
                '合计数能校准各箱的经验率。组别与结局的对应丢失，不能当作组内预测。按容量将成功者尽量分给两组分别求界，并补独立分组真值。'
            ],
        )
    denied = [
        f
        for topic, f in (
            ('paired-trend', 'uniform_steps'),
            ('paired-lag', 'lag_clock'),
            ('recursive-mean', 'regular_clock'),
            ('weather-weights', 'fixed_support'),
        )
        if topic in topics and facts.get(f) is False
    ]
    if denied and explicit in ('BRANCHES', 'ELIGIBLE'):
        return dict(
            result,
            status='INSUFFICIENT',
            conditions=[
                '声明的预报依据与已否决的前提冲突。先核 ' + ', '.join(denied) + '，保留其他可独立求解的目标。'
            ],
        )
    issue = cue(
        r'未来|次日|明[日天年]|下[期周季月年]|下个[月季度]|中午|今后|日落|届时|提前报|'
        r'(?:发布|注册|销售|上线).{0,16}(?:小时|天)内|'
        r'\b(?:tomorrow|future|next (?:\w+ )?(?:week|month|quarter|year|day|season)|'
        r'at noon|at launch|will be lost|first listed|should last through|point forecast|by 20\d\d)\b'
    )
    undecided = cue(
        r'尚未(?:选|定|决定|确定|公布)|还没(?:有)?(?:在|选|定|决定|确定)|待定|未确定|未定|'
        r'才会[^。！？]{0,18}(?:决定|选)|两种(?:操作|选择|安排|方案)[^。！？]{0,25}(?:待定|尚|还没)|'
        r'\b(?:undecided|not (?:yet )?(?:selected|chosen|decided|picked|been made|determined)|'
        r'no (?:likelihood|probabilities|weights?)|has yet to (?:choose|decide)|awaiting (?:approval|a decision))\b'
    )
    branch = cue(
        r'\beither\b|\bboth\b|\btwo (?:possible|choices?|options?|alternatives?|schedules?|scenarios?)\b'
        r'|两[个种套档类]|方案[甲乙]|分别.{0,12}(?:给出|计算|估计)|若.{0,12}则'
    )
    structural_gap = cue(
        r'只保留.{0,12}(?:成交|卖掉|售出|成功|录取|获奖)|没有.{0,10}(?:上架时间|未售|登记、|时间标记|对应关系|初始状态)|'
        r'无日期|缺少初始|只留有一张|仅有一张|不清楚.{0,8}(?:现状|时点)|'
        r'\b(?:no trial isolated|never recorded|no confirmed|no comparable|only successful|only completed|'
        r'without (?:any )?(?:initial state|baseline|follow-up)|no record of|no plans for|lack a denominator)\b'
    )
    thermal = cue(
        r'焦耳|热损失|散热|交换系数|比热|\b(?:heat loss|heat needed|thermal capacity|specific heat)\b'
    )
    measured = cue(
        r'已测|已知|历史|过去|记录|日志|记下|有.{0,8}(?:资料|观测)|\b(?:observed|actual|measured|measurements?|confirmed|'
        r'history|records?|available|recorded|archive|logged|supplied|known|followed|time-stamped)\b'
    )
    numerical = cue(
        r'\d+(?:[.,]\d+)*\s*(?:天|小时|周|期|年|月|℃|分钟|秒|个|场|件|%|°|[a-z]+)|'
        r'[一二两三四五六七八九十半]年|years? of |daily records|full year|past .*months'
    )
    for t in (issue, undecided, branch, structural_gap, measured):
        if t and t[0] not in anchors:
            anchors.append(t[0])
    if (
        not explicit
        and default == 'NOT_REQUESTED'
        and not issue
        and not topics & {'paired-trend', 'weather-weights'}
    ):
        return result
    if task.get('kind') == 'communication' or intent['work'] in ('writing', 'reuse'):
        if explicit and explicit != 'NOT_REQUESTED':
            raise ValueError('Separate a new forecast from a reuse or communication request')
        return dict(result, status='NOT_REQUESTED')
    if explicit == 'NOT_REQUESTED':
        return dict(result, status=explicit, source='analyst')
    if explicit == 'INSUFFICIENT':
        return dict(
            result,
            status=explicit,
            source='analyst',
            conditions=[
                '缺口　' + data['missing'],
                '可先回答　' + data['can_answer'],
                '需要取得　' + data['obtain'],
            ],
        )
    if not explicit and default != 'INSUFFICIENT' and not intent['explicit_gap']:
        if (
            'unknown-combination' in topics
            and cue(
                r'\b(?:separately|unique\w*|tell apart|pin down|different pairs)\b|无法分开|能否分开|唯一辨识'
            )
            and cue(r'\b(?:predict\w*|forecast\w*|after replacing)\b|换掉|更换后|干预后|外推')
        ):
            return dict(
                result,
                status='CHECK_TARGET',
                source='statement_cues',
                conditions=[
                    '先拟合可识别的参数组合。构造两组参数核实是否产生相同观测，若干预后结果不同，则不能给唯一点值，需单独标定一个分量。'
                ],
            )
        if (
            'finite-bounds' in topics
            and issue
            and cue(r'一定|必然|保证|能支持|can we guarantee|will certainly')
        ):
            return dict(
                result,
                status='INSUFFICIENT',
                conditions=[
                    '本批未决记录给上下界，未来观测可落在阈值任一侧。补同类日期的全体分母、已核标签、覆盖与环境，不能从过去的限量记录保证未来必然达标或超线。'
                ],
            )
        if (
            'weather-weights' in topics
            and cue(r'没有.{0,9}概率|概率未知|no estimate|unknown probability|no probabilities')
            and cue(r'历史|需求|观测|等可能|equally plausible|comparable|observations|demand')
        ):
            return dict(
                result,
                status='BRANCHES',
                source='statement_cues',
                conditions=[
                    '按已知组内样本估条件需求，不把相等的抽样配额当混合权重。逐组先截到可服务量，再求相对收益。概率未知时给出临界权重及等号情形。'
                ],
            )
        if (
            'paired-trend' in topics
            and facts.get('uniform_steps') is not False
            and cue(r'连续|之前|当时|已知|consecutive|already available|rolling origin|past readings')
            and cue(r'\d+|week to week|recent changes|原值|实测')
        ):
            return dict(
                result,
                status='ELIGIBLE',
                source='statement_cues',
                conditions=[
                    '有顺序数据及给定的一步规则时可滚动回放。每期只用已发布前缀，误差按共同目标计算。用于选规则的时段不能当成独立终评。'
                ],
            )
    if 'paired-deployment' in topics and cue(
        r'(?:未给|缺少|无|没有|缺失).{0,25}(?:训练文件|模型参数|预测函数|可执行模型|模型文件|上线输入|现场输入)'
        r'|\b(?:no|without|missing)\b.{0,28}\b(?:training records|model weights|fitted models?|model files?|input data|deployment features)\b'
    ):
        return dict(
            result,
            status='INSUFFICIENT',
            conditions=[
                '能按目标对象及记录数分别复算配对误差。误差摘要无法还原某次预报值。补已拟合方案或可重训数据、当时可见特征和处理参数。'
            ],
        )
    if (
        topics & {'competing-outcomes', 'censored-duration'}
        and cue(
            r'没有后续|超出随访|随访结束后|观察期后|无后续|no (?:later|further) (?:observations?|follow.up)|beyond (?:the )?follow.up'
        )
        and cue(r'point (?:prediction|forecast)|\bextrapolat\w*\b|预报|外推|预测')
    ):
        return dict(
            result,
            status='INSUFFICIENT',
            conditions=[
                '可核随访内的风险集与累计量。后期如仍有未决且无人随访，列余量两端，须补长期追踪或验证过的后段风险规律。'
            ],
        )
    if (
        'controlled-mix' in topics
        and cue(r'自选|自愿|自己选|自主选择|\b(?:voluntarily|self.select\w*)\b')
        and cue(r'因果|推广效果|\b(?:causal|effect of switching|lift)\b')
    ):
        return dict(
            result,
            status='INSUFFICIENT',
            conditions=[
                '原始差和固定构成差仍可计算。自选分组缺少外生变化依据，不能据此预报未来的因果增益。建议在可比对象内随机分配并保留全程结果。'
            ],
        )
    if (
        'paired-lag' in topics
        and not explicit
        and not intent['explicit_gap']
        and facts.get('forecast_clock') is not False
        and facts.get('ordered_history') is not False
        and facts.get('lag_clock') is not False
    ):
        if cue(
            r'若发生|是否发生|概率未知|才会宣布|尚未决定|届时才|if it occurs|will be announced|probability (?:is )?unknown'
        ) and cue(r'另加|额外|减少|另减|增加|\b(?:add|extra|reduc\w+)\b'):
            return dict(
                result,
                status='BRANCHES',
                source='statement_cues',
                conditions=[
                    '按指定滞后复算共同日期。把未定事件拆成不发生和发生后另加给定改变量两条，核最早公布时刻。无权重不合并。'
                ],
            )
        if measured and numerical:
            return dict(
                result,
                status='ELIGIBLE',
                source='statement_cues',
                conditions=['指定滞后和记录可支持一步回放，逐日核已发布供体。只在共同日期计分，真实零保留。'],
            )
    if explicit or default != 'NOT_REQUESTED' or issue:
        if (
            intent['explicit_gap']
            or default == 'INSUFFICIENT'
            or (structural_gap and issue)
            or facts.get('forecast_clock') is False
            or facts.get('ordered_history') is False
        ):
            if explicit:
                reasons.append('题面缺口或否决条件与声明冲突。先澄清预测所指对象，不提升证据等级。')
            if cue(r'只保留|上架|未售|only successful|only completed'):
                reasons.append(
                    '只见成功者缺全体分母。起点和关联键缺失会破坏时限标签。须补所有进入对象、发布快照、对应键和完整随访。事后结算字段禁入特征。'
                )
            elif cue(r'never recorded|推广|other sites|其他地区|其他单位'):
                reasons.append(
                    '局部比较不能推出外部总量。补目标总体的访问规模、重复事件强度、构成、实施状态及可比性。'
                )
            elif cue(r'only total|combined loss|seepage|合计损失|合并|无法分开'):
                reasons.append(
                    '先逐次估计可观测总量的斜率和重复性。若分量只以和出现，须增加隔离试验，不能推出移除一项后的唯一预报。'
                )
            elif cue(r'班表|运能|seating|capacity|临时|可用时段|voyage'):
                reasons.append(
                    '容量或已约工作量只给供给上限。先核已确认任务，另补新增需求的登记、规模、调查或可比历史。'
                )
            else:
                reasons.append(
                    '单次截面不能识别变化率。补带时标的可比观测、当前状态与适用环境，或独立标定的演化规律。'
                )
            return dict(result, status='INSUFFICIENT')
        if explicit == 'BRANCHES':
            return dict(
                result,
                status=explicit,
                source='analyst',
                conditions=[a['name'] + '　' + a['basis'] for a in data['branches']]
                + ['逐支报告。没有发生权重不合成单值。'],
            )
        if explicit == 'ELIGIBLE':
            if undecided and branch:
                return dict(
                    result, status='CHECK_TARGET', conditions=['存在未定操作的表述，核明是否影响目标再给数值。']
                )
            return dict(result, status=explicit, source='analyst', conditions=[data['basis']])
        if undecided and branch and measured and issue:
            clause = next(
                (v for v in re.split(r'(?<=[。？！.!?])\s*', text) if undecided[0] in v), undecided[0]
            )
            reasons.append('未定操作　' + clause[:240])
            reasons.append(
                '按每种明确操作分别建立路径并核其历史可比性或已知驱动。无权重不给单一数，不能将条件差自动解释成干预效果。'
            )
            return dict(result, status='BRANCHES')
        if issue and measured and numerical and not undecided and not structural_gap:
            if (thermal and cue(r'分钟|小时|initial|starts at|每.{0,6}度')) or (
                topics
                & {
                    'loan-turnover',
                    'multi-period-peak',
                    'period-volume',
                    'deployment-outcome',
                    'censored-duration',
                    'operations-rule',
                    'conditional-trials',
                }
                and cue(
                    r'记录|逐日|核实|actual|time-stamped|had been|observed|followed|earlier|available|tests ran|same rules|no-shows'
                )
            ):
                reasons.append(
                    '按题设提供的状态和驱动，或可比的结果记录，可建立估计。先核时间、暴露和分母，另留独立时段或对象检验。'
                )
                return dict(result, status='ELIGIBLE', source='statement_cues')
    return result


def relation_checks(text, topics):
    """Produce auditable mathematical handoffs. Never fill in a missing measurement."""
    q = ' '.join(text.split())
    out = []

    def add(pattern, note):
        if re.search(pattern, q, re.I):
            out.append(note)

    for t, note in (
        (
            'nearest-responses',
            '先按训练样本的尺度计算距离，核是否包含距离并列者。列实际纳入的样本和响应，权重只用题定规则或训练内验证。',
        ),
        (
            'normal-modes',
            '把角频率的平方与特征值对应，周期用 2π 除以角频率，另核零模态。质量归一或广义特征方程不可混用。',
        ),
        (
            'recursive-mean',
            '固定起点多步预测时，未到的真值不可进入窗口。逐步标出哪些输入是实测，哪些是上一步预测。',
        ),
        (
            'mixture-game',
            '先确认一方收益是否确为另一方损失。先求纯策略保证，再由一方混合策略给出下界、对方给出同值上界。',
        ),
        (
            'fixed-layout',
            '固定位置时直接验算净距，排布优化需另立变量。接触允许时核等号和真穿透，不能只查外接框。',
        ),
        (
            'brokerage',
            '先去掉以目标点为端点的点对。各对的并列最短路等分贡献，明确归一分母、方向和断开时的处理。',
        ),
        (
            'basket-support',
            '先确定一个交易或一次机会的唯一键。分别计算联合比例、条件比例和后者与边际比例之比，交换方向重算。',
        ),
        (
            'scheduled-flow',
            '按出发与到达时刻连接节点，检查跨期在途量。沿时间轴从截止时点反推最晚发运，再作可行流和割的对照。',
        ),
        (
            'one-to-one',
            '每条边必须已获允许。先最大化匹配数，固定后再优化第二目标。把便宜边占用了另一方唯一选项作为贪心反例。',
        ),
        (
            'smooth-interpolant',
            '逐段写低次多项式，核节点、内点两侧的一阶和二阶导数、两端条件。只通过所有点不代表满足端点条件。',
        ),
        ('steady-source', '每段先积分热流，再确定温度。查接头和热流为零的内部驻点，左右向外流量相加核总发热。'),
        (
            'continuous-queue',
            '净流量累计减去此前最低累计值。清空后的闲置不能储存，严格阈值在相切点也应断开。未清空不能报全程平均等待。',
        ),
        (
            'review-cutoff',
            '按冻结阈值和等号规则执行。测试时超出容量必须按原数汇报，测试标签不能用于重新挑阈值。',
        ),
        (
            'controlled-mix',
            '列分层分母、已知成功数和缺失数。先算合并率，再对齐目标构成求层率加权和。差值下界由第二组全部未知失败且第一组未知全成功达到，上界相反。',
        ),
        (
            'paired-lag',
            '在完整时间网格按每个原点找指定滞后。缺测、尚未发布、实测零分开。用真实值和双方都已出数的交集计 MAE，绝对误差和除以实际绝对值和时另核分母。',
        ),
        (
            'paired-deployment',
            '先剔除预测时不可用的字段，旧对象时间前推和新对象全组留出要同时成立。按真实承诺等权，改变分母复算。选型后另封存未来对象和时间段。',
        ),
        (
            'recourse-actions',
            '所有情景固定同一首段动作。按可见状态分别枚举允许的补救，核实未退首段成本。逐情景重做首段选择得到知情上界。有概率时算信息价值，无概率时只给最坏损失或后悔。',
        ),
        (
            'growth-pulses',
            '明确连续演化和集中扣减的先后。先从演化律推一步映射，分析平衡点、单调性及吸引域。检查有限异常序列之后的长期不变区间。一个反例只能否定全称命题。',
        ),
        (
            'boundary-travel',
            '分区间写路程乘单价或路程除以地速，加上固定成本。凸性成立时比较驻点和两端，枚举所有区间。再用无约束值算放宽约束的价值。先定入口时不得事后重选。',
        ),
        (
            'equilibrium-geometry',
            '单位水平投影长度和单位弧长上的荷载不同。由静力平衡求曲线和端力，对弧长积分，给出净空和受力的交集，再按长度变化反求几何参数。',
        ),
        (
            'coverage-sites',
            '选定的设施在各状态下保持一致。相关故障按整组删除，再按指定对象的剩余覆盖数检查。给出可行方案以及更低成本不可行的证明。',
        ),
    ):
        if t in topics:
            out.append(note)
    if 'two-groups' in topics:
        out.append(
            '先核分配单位、响应类型与两组分母。按人计成功比例时，每人只计一次。换成次数总量还需重复次数与目标人群规模。'
        )
    if 'paired-performance' in topics:
        add(
            r'组内交换|符号翻转|成对|配对|relabell?ings|within.pair|swap independently|each pair',
            '保留每对差，按原随机化允许的符号交换重算统计量。双侧用绝对值且按题意包括等号。主结果保留所有对，删一对另报敏感性。',
        )
    if 'decision' in topics:
        add(
            r'名额|报价|拒绝|接受|offers?|accept|turned down|unused slots?',
            '状态包含剩余容量和已见报价，比较现在接受与保留名额的续期价值。逐层倒推，提前看完全部报价再选择的值只作信息上界。',
        )
    if 'robust' in topics:
        add(
            r'风速|风况|空速|顺风|逆风|airspeed|headwind|tailwind',
            '固定同一个相对空气速度，分别核顺逆风地速为正。分向求时长，功率乘时间后统一瓦时。取全情景约束交集，最坏能耗还须核驻点和端点。',
        )
    if 'balance' in topics or 'ode' in topics:
        add(
            r'温差|降温|温度|temperature|ambient|cooling',
            '若变化率正比于温差，先用两个读数和环境值标定指数尺度，再按切换时刻传递末温并逐段求首达。原温区读数不能验证其他工况也有同一系数。',
        )
    if 'operations-rule' in topics:
        add(
            r'办理|服务|排队|工位|arrival|service|work benches|no-show',
            '按场次和类别估到达偏差、缺席和服务时长 → 按实际服务台数及空闲时刻推进 → 统计指定时刻仅等待人数，服务中的另列 → 整场留出核超限概率。',
        )
        add(
            r'班次|队长|分批开场|索道|batch service|trip schedule',
            '选择同类开场和相近预约规模的日内到达曲线，初始化队长、分流与观测窗。每一班按载客上限放行，再比较峰值人数分布。',
        )
    if 'assignment-menu' in topics:
        add(
            r'最差|最坏|优先|lexicographic|worst rank|first maximize',
            '第一层最大化可分配人数。锁定该值再最小化最差志愿序号，固定前两层后最小化名次和。仅允许申报边、每人至多一次，逐组核容量。',
        )
    if 'resource-scheduling' in topics:
        out.append(
            '先按资格、可用时段、连续完成、工序次序和不重叠约束验证可行，再按目标优化。最少人数时用启用变量计费。另报不可行冲突。'
        )
    if 'equipment-routing' in topics:
        out.append(
            '先用有向时间验证取送及服务窗口，途中占用容量。核实是否要求回库、是否有最迟返回和重装耗时。按题定车程、里程或费用与并列规则比较可行站序。'
        )
    if 'multi-period-peak' in topics:
        out.append(
            '团体和日期联合重抽 → 取完整活动的逐日最大需求 → 依风险上限找最小整数配置 → 整场留出统计任一日超额，给尾部不确定性。'
        )
    if 'balance' in topics or 'ode' in topics:
        add(
            r'焦耳|比热|heater|burner|kiln|heat loss|散热|热量|升温',
            '以温差传热和输入功率写热容乘温度变化率。交换率除以热容得到同一时间单位的衰减常数。分段末温连续传递，关机后仍散热。中途独立读数留作核验。',
        )
        add(
            r'盐|浓度|solute|salinity|mixed tank',
            '同时更新水量和溶质质量，出流携带当时浓度，清水不贡献溶质。更新后取质量除以体积，核液面变化和零体积边界。',
        )
    if 'censored-duration' in topics:
        add(
            r'still intact|given survival|last through|条件生存|仍然正常|已经存活',
            '给定已存活至 t₁，后续存活率为 S(t₂)/S(t₁)。行政退出前计入在险集，核同工况和退出独立性，成组重抽给条件区间。',
        )
    if 'search-update' in topics:
        out.append(
            '每次未检出后，受检位置的先验乘漏检率再归一。保留位置、剩余次数、时间和回程能耗，按发现且能返回的概率递推。'
        )
    if 'bottleneck-flow' in topics:
        add(
            r'任意|停用|故障|中断|outage|failure',
            '事前建设方案在各情景相同。只施加题设允许的故障，按授权重新分流。每个状态给可行流和最紧割，按原题优先级逐层锁定目标。',
        )
    if 'through-thickness' in topics:
        out.append(
            '以半厚度 L 和表面传递系数 h、内部扩散率 D 的相容单位构造 hL/D。对比空间解与集总解在整个作业窗内的误差再确定可用厚度。'
        )
    if 'finite-survey' in topics:
        out.append(
            '整批记录、个体和地区是不同总体。按各层总数加权，方差由层内样本方差、平方权重、抽样比修正和样本量合成，按设计构造区间。'
        )
        add(
            r'挑选|最可疑|入样概率|selective|most suspicious|inclusion probabilities',
            '若实际选择不随机，先保留已核个体的结果，其余全部否或全部是给出无假设范围。抽样外推与基于外推的决策同时失效。',
        )
    if 'conditional-trials' in topics:
        out.append(
            '先按未定选项、预定暴露量和持续时长查共同支持。逐分支估退回或全程成功概率，按可见时钟验证，不将计划终止记成失败。'
        )
    if 'deployment-outcome' in topics:
        out.append(
            '起点前快照 → 全部未见主体的完整观察窗 → 时间向前且按主体隔离的留出 → 对题定概率附近的事件数、分母和区间做校准。'
        )
    if 'competing-outcomes' in topics:
        out.append(
            '按进入日统一时长，按原因分首次吸收和普通失访。逐组列题定期限的累积发生率和整人重抽区间，不推断转组因果。'
        )
    if 'period-volume' in topics:
        out.append(
            '按对象与整段加总。中位数为 0.5 分位，约一成超过对应 0.9 分位。按发报日历滚动校准，报告超限率和分位损失。'
        )
    return out


def conditional_projection(text, topics):
    """Distinguish propagation of stated states from statistical forecasting."""
    notes = []
    for t, reason in (
        ('growth-pulses', '按题设增长、跳变、扰动顺序和时限推演，再验证长期区间。'),
        ('boundary-travel', '根据路线、速度和可行区间分别计算时间，先决策后观察须用共同的入口。'),
        ('equilibrium-geometry', '由给定荷载、支撑和尺寸算平衡与变形，须注明材料及外载条件。'),
        ('continuous-queue', '按给定到达和服务曲线推队长，检查空队边界与连续超限时长。'),
        ('route-work', '给定轨迹与来流关系才可逐段比较。若条件变化，按新的驱动或功率限制重算。'),
    ):
        if t in topics:
            notes.append(reason)
    if topics & {
        'balance',
        'ode',
        'first-passage',
        'draining',
        'forced-motion',
        'continuous-growth',
        'thermal',
        'ecological-coupling',
        'battery',
        'resource-balance',
    } and re.search(
        r'温度|热容|能量|流量|流入|速度|浓度|压强|冷却|换热|电流|物体|初值|比热|增长率|\b(?:temperature|energy|tank|flow rate|force|velocity|concentration|cooling|motion|speed|initial counts|pressure|initial mass)\b',
        text,
        re.I,
    ):
        notes.append(
            '用初态、驱动和演化规律计算条件轨迹。切换时保留末态，检查最早越界与全程极值，并用独立读数或守恒核对。'
        )
    return dict(status='CHECK_CONDITIONS' if notes else 'NOT_FLAGGED', conditions=notes)


def fixed_work_checks(text, work):
    """Keep mathematical checks when no new model is needed."""
    if work not in ('writing', 'reuse'):
        return []
    rules = [
        (
            r'志愿填写|自愿|回卡|交回|回复率|respondents|self.selected|voluntary|returned forms',
            '按回收数和全体数分开计算。自愿响应不能推出全体比例，未回收意见未知。用读者可参与的方式补收，不暗示表决已经生效。',
        ),
        (
            r'给定|估计|试算|模拟|模型|model|simulat\w*|expected|estimate|readings?',
            '保留原数据性质与比较条件，逐数核单位、位置、观测窗和限定词。局部或单日结果不能外推到整个系统。给现场核实与例外动作。',
        ),
        (
            r'优先|并列|约定规则|agreed rule|if tied|break ties|selected|tie.break',
            '先解释第一目标如何淘汰候选，再按原次序说明谁在第二目标胜出。不得把未采集的偏好倒填成当时的依据。',
        ),
        (
            r'资格|补培训|每岗|岗位|eligible|qualified|assignment',
            '检查每组岗位的不同合格人选并集。若人数少于岗位数，调换顺序仍无解。下界加实际可用的新增资格见证才说明最少补几项。',
        ),
        (
            r'唯一|可识别|精确观测|identifiab|uniquely|unknown parameters',
            '把参数组合代回所有观测。找两组同样符合读数却给出不同未来量的参数，再明确哪次额外测量可以区分。',
        ),
        (
            r'训练|测试集|泄漏|选参|training|test rows?|pilot|predictor|leakage',
            '复核逐个输入何时真正可得，居中窗口可能含本期和未来。按时间前推，预处理和选参只在开发段做，锁定后另取从未使用的未来时段，不能杜撰修正后误差。',
        ),
        (
            r'表决|选票|ballots?|pairwise|tally',
            '按既定规则逐轮复算转移、退出和剩余分母。另做逐对比较，保留并列规则，检查改变结果最少需要几张票。',
        ),
        (
            r'去重|修订号|联接|去掉重复|duplicate|revision|joined|local day',
            '核唯一键、修订顺序、时区半开区间和表连接后的行数。保留未结算量和未测值的范围，不把重复行当独立对象。',
        ),
    ]
    return [msg for p, msg in rules if re.search(p, text, re.I)]
