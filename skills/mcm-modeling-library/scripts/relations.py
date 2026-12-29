"""Match combinations of operations, quantities and constraints, never contest IDs.

Each expression inside one tuple is necessary. Capture the actual substrings
for inspection. No such match establishes a fact, fitted parameter, or permission.
"""

import re

# Each row describes a task's mathematical signature. Different rows may
# lead to the same topic. Keep negative and competing interpretations in tests.
SIGNATURES = (
    ('surface-recession',r'剪应力|切应力|切向应力|剪切应力|shear stress|excess shear',
        r'厚|表面|衬层|侵蚀|磨损|磨掉|磨蚀|erosion|wear|thickness|lining',
        r'不高于|临界|阈值|超过|高于|超过|threshold|above|exceeds?|critical stress',
        r'每分钟|每小时|速率|成正比|正比|rate|per minute|per hour|proportional'),
    ('normal-impact',r'惯量|inertia',r'铰轴|铰链|固定轴|自由平移|axis|pivot|hinged',
        r'法向|frictionless|normal',r'相对.{0,5}速|恢复系数|restitution|separation speed'),
    ('surface-recession',r'侵蚀|衬层|衬片|涂层|冲刷|磨损|erosion|lining',
        r'剪切应力|切向应力|切应力|shear stress',r'厚度|thickness|毫米|wear',
        r'临界|不超过|超过|threshold|exceeds?'),
    # Discrete objects, graphs, and consecutive choices.
    (
        'one-to-one',
        r'pairings?|eligible pairs|pairs?|一对一|两两配对|配对',
        r'at most once|only once|no .{1,28} twice|不可重复|不得重复|最多一[次件单]|各用一次',
        r'maximi[sz]e|as many|minimum|cheapest|least cost|最多|最少|最大|尽量多',
    ),
    (
        'sequential-player',
        r'commits?|moves? first|leader.s|先承诺|先行动|先定价|先手',
        r'sees|observes?|responds?|得知|观察|看到|随后|后手',
        r'best repl|best response|payoffs?|profits?|最优反应|最佳反应|收益|支付矩阵',
    ),
    (
        'widest-relation',
        r'weakest|minimum (?:link|edge|arc|strength)|瓶颈|最小边权|最弱|取最小',
        r'strongest|maximum among|largest of|最强|再取最大|取最大|最大瓶颈',
        r'chains?|paths?|reachab|directed|沿路|路径|有向|可达|关系链',
    ),
    (
        'affiliation-network',
        r'edge weight|weighted edges|边权|联系强度|连边|边的权',
        r'inside|internal|within|组内|内部|群内',
        r'random|degree|expected|随机|期望|度数',
    ),
    (
        'fixed-regret',
        r'事后|早知道|回头看|当时最|错过|in hindsight|best in each|had known|foregone',
        r'差[额值]|多花|多付|损失差|损失.*最低|gap|difference|extra|regret|excess',
        r'最差|最坏|最糟|最大|最不利|worst|largest|maximum',
    ),
    (
        'signed-source',
        r'负[数值边权]|为负|[→>].{0,9}[−-]\s*\d|negative (?:cost|weight|edge|length)',
        r'起点|出发|可达|任一顶点|源点|source|reachable|starting (?:node|point)',
        r'最低|最短|最小|下界|shortest|least|lower bound|minimum',
    ),
    (
        'scheduled-flow',
        r'中转|转运|转发|运输|发货|动身|发运|dispatch|transit|shipments?|transfers?',
        r'路上|到达|用时|到货|travel time|arriv\w*|travel takes|receive|delay',
        r'每天|每[日周月]|每期|分期|逐日|逐期|per (?:day|hour|week|period)|each (?:day|hour|period)|daily',
        r'上限|至多|最多|限期|截止|at most|capacity|no later|deadline',
    ),
    (
        'delivery-network',
        r'收货|实收|接收点|需求点|送达|destinations?|recipient|delivered|receivers?',
        r'相同.{0,4}损失|损失率|统一损耗|同一损耗|common loss|uniform loss|same fraction',
        r'直达|只能送|只送|不能中转|线路|通道|发出|发货|routes?|links?|direct|supply',
    ),
    (
        'finite-repairs',
        r'维修|修理|故障|repair|failures?',
        r'正常运行|运行中|工作中|不会再|坏了的|operating|working|still functioning',
        r'无记忆|指数分布|稳态|长期|memoryless|steady state|exponentially',
    ),
    (
        'frontier-switch',
        r'weight|weighted|\bw\b|权重|加权',
        r'benefit|objective|weighted score|criterion|criteria|收益|指标|得分|目标',
        r'1\s*[-−]\s*w|all ties|tied|changes? (?:of|in) winner|breakpoints?|并列|获胜区间|切换',
    ),
    (
        'voting-power',
        r'vote|voting|决议|票数|表决|票权',
        r'coalition|subsets?|order of entry|random order|联盟|子集|加入次序|随机顺序',
        r'pass(?:es)?|losing|winning|threshold|change the result|过线|通过|改变结果|胜负|门槛',
    ),
    (
        'recourse-actions',
        r'before (?:knowing|learning|observing|seeing)|事前|揭晓前|知道.{0,8}之前|未确定前',
        r'final (?:choice|actions?|plans?|layouts?)|after (?:seeing|learning|observing)|permitted .{0,20}in each|补救|事后|再从|再选|再决定',
        r'probabilit|payoff|profits?|earns?|costs?|收益|利润|损失|概率',
    ),
    (
        'inventory-choice',
        r'\b(?:unsold|unused|leftovers?|overstock|overage)\b|卖剩|多买|多余|用不完|剩余每',
        r'\b(?:missed sales?|shortages?|unmet|underage|lost sales?)\b|少买|少订|缺少一|少卖|缺货',
        r'one.use|one period|no (?:later sale|carry)|stock|demand|purchase|一次性|订货|采购|需求|当天',
    ),
    (
        'fixed-layout',
        r'clearance|separation|minimum gap|signed gap|净距|净空|间隙|边距',
        r'cent(?:er|re)s?|coordinates|vertices|中心|坐标|角点',
        r'axis.aligned|radius|radii|rectangle|dis[ck]s?|圆角|轴对齐|半径|矩形|圆盘',
    ),
    (
        'ordered-departures',
        r'按.{0,16}顺序|必须依次|先后次序|preserve.{0,12}order|in (?:a )?fixed order',
        r'跳过|跳掉|可以不选|可省略|允许略过|omit|skip|subset',
        r'相隔|间隔|下次.{0,12}至少|最少相差|apart|spacing|separation|minutes? between',
    ),
    (
        'mixture-game',
        r'同时|秘密选|看不到|同一时刻|quietly|simultaneous|at the same time|cannot see',
        r'保底|给甲|双方|输给|胜负|最坏收益|pays?|earns?|payoff|wins?|loses?',
        r'比例|随机|混合|最大化|期望|mix|randomi[sz]|how often|guarantee|minimax',
    ),
    (
        'brokerage',
        r'最短路|最少.{0,5}(?:步|段)|传递次数越少|同样短|shortest.path|geodesics?',
        r'中间人|中介|经过|途经|经手|between|through|brokerage|intermediate',
        r'平分|等分|平均分|等长|并列|split|tie|equally|unordered pairs',
    ),
    (
        'robust',
        r'概率未知|所有可能|不确定|不知.{0,10}概率|所有允许|every possible|under all|unknown probabilities|more likely',
        r'联合约束|总和|相加|之和|[a-z]\s*\+\s*[a-z]|together|jointly|sum of',
        r'预算|最坏|所有组合|最多|合规|budget|worst.case|feasible',
    ),
    (
        'finite-transition',
        r'每次|每一步|每拨|下一步|at each|every step|every turn|at every',
        r'机会|概率|几率|chance|probability',
        r'留在|转回|跳回|跳进|状态|原地|remain|stays?|switches?|returns?|moves? to',
    ),
    # Measurements, balance laws, numerical steps and inverse problems.
    (
        'interface-reflection',
        r'折射率|refractive ind|index of refraction',
        r'入射|光滑界面|表面|前界面|front surface|flat|squarely|normal incidence',
        r'反射|回波|reflected|reflection|bounces? (?:right |straight )?back',
    ),
    (
        'normal-modes',
        r'振型|平衡位置|振动|起伏|resonat|vibrat|oscillat',
        r'加速度|角频率|刚度矩阵|q″|mass.normalized|coupled|undamped|stiffness',
        r'固定.{0,5}相对|同一.{0,4}节拍|频率|模态|周期|ratio|frequenc|period|mode',
    ),
    (
        'route-work',
        r'拖行|拉力|牵引|阻力|towing|tow.tank|traction|resistance laws?',
        r'匀速|速度|每秒|米/秒|steady runs?|speed|m/s',
        r'焦耳|做功|总功|机械功|work|joules?',
    ),
    (
        'switching-state',
        r'初始|初值|起始|starts? (?:at|from)|initial',
        r'关灯|关机|关闭|开关|切换|停止供|switch\w* off|turn\w* off|switched|shut down',
        r'd\w+/dt|变化率|衰减|每分钟|每秒|per minute|per second|decay|rate of (?:loss|change)',
    ),
    (
        'steady-source',
        r'温度场|恒温|稳定温度|稳态|temperature profile|stationary temperature|steady',
        r'conductiv|conductance|cross.section|heating per|kA\b|热导|导热|热源|每米发热',
        r'ends?|junction|joint|interface|两端|端点|界面|接合',
    ),
    (
        'plane-heat',
        r'温度|导热|换热|temperatur|thermal|conduction',
        r'三角.{0,6}(?:片|网格|元|形)|triangle|triangulat|mesh',
        r'侧边|边缘|边界|热容|热通量|boundary|heat flux|heat capacity|edge exchange',
    ),
    (
        'normal-impact',
        r'冲量|碰撞|撞击|impact|impulse|collision|rebound ratio|normal hit|hit is normal',
        r'惯量|角速度|法向|离心距|偏心|inertia|moment arm|restitution|angular speed|normal collision',
    ),
    (
        'interface-reflection',
        r'index of refraction|refractive ind|nonmagnetic|折射率|非磁',
        r'coherent|perpendicular|polarization|相干|垂直偏振|入射面',
        r'reflect|wavelength|波长|反射',
    ),
    (
        'connected-water',
        r'高程|海拔|elevation|terrain height',
        r'水位|海水|洪水|潮位|sea level|tide|water level',
        r'连通|共边|相邻|隔开|进水|淹没|isolated|adjacent|reachable|connected|submerged',
    ),
    (
        'surface-recession',
        r'shear|shearing|剪应力|切应力',
        r'thick|erosion|erod|recess|thins|厚度|侵蚀|冲刷|后退',
        r'critical|exceeds?|above|below|threshold|临界|超出|超过|阈值',
    ),
    (
        'receiving-capacity',
        r'buffer|lobby|holding area|候场|缓冲区|等候区',
        r'arriv|inflow|进入|到达|到场',
        r'出口|接收|exits?|downstream|receiving',
        r'holds?.{0,14} back|blocks?|spillback|throttl|回堵|反堵|阻塞|限流',
    ),
    (
        'population',
        r'自身存量|本仓存量|本槽|当前存量|各槽|各室|fraction of (?:its |each )?(?:own )?(?:stock|content)|compartments?',
        r'每分钟|每小时|速率|转移率|流率|per minute|per hour|rate',
        r'送往|送入|流入|排到|转入|转移|transfers?|flows?|drains?|moves? to',
    ),
    (
        'ecological-coupling',
        r'per.capita|intrinsic growth|捕食|自然增长|人均增速',
        r'encounters?|predators?|prey|相遇|相互作用|猎物|捕食者',
        r'declin|loses?|decreas|自然衰减|死亡|减少|衰退|负增长',
    ),
    (
        'discovery',
        r'权函数|弱形式|测试函数|test functions?|weight functions?|weak form',
        r'求导转移|分部积分|两端为零|零边界|integrat.{0,12}by parts|ends? vanish|zero at both',
        r'挑少数|稀疏|候选项|筛项|字典项|sparse|few terms|dictionary|select terms',
    ),
    (
        'space-time-spread',
        r'邻居|邻格|相邻|adjacent|neighbou?rs?',
        r'旧状态|同步|同时更新|前一刻|更新前|同一时刻|reads?|simultaneous|synchronous|previous state',
        r'规则|更新|下一轮|下一代|每一步|update|next (?:pattern|generation|configuration)|goes (?:dark|on|off)',
    ),
    (
        'regularized-inverse',
        r'相邻|邻接|相邻差|adjacent|neighbou?ring',
        r'平方|差分|惩罚|粗糙度|正则|squared|roughness|penali[sz]|smoothness',
        r'反演|还原|重构|重建|前向矩阵|欠定|reconstruct|response matrix|inverse problem|fewer measurements',
    ),
    (
        'unknown-combination',
        r'参数|未知|两个系数|系数|unknowns?|parameters?',
        r'分开|单独|仅识别|各自|两组|separately|each one|distinct pairs|individually',
        r'读数|无噪声|没有噪声|灵敏度|同样观测|identical observations|same readings|sensitivity|noiseless|same signal',
    ),
    (
        'observed-integral',
        r'integrat\w*|area under|累计值|求积|积分|总能量',
        r'samples?|readings?|measurements?|recorded|实测|采样|离散点|测量值|读数',
        r'trapezoid|parabol|straight joins?|simpson|linear interpolat|折线|直线|梯形|抛物|分段线性',
    ),
    (
        'smooth-interpolant',
        r'cubic|三次',
        r'derivatives?|curvature|slope|导数|斜率|曲率',
        r'without jumps|smooth|continuous|piecewise|junction|between consecutive|拼接|光滑|连续|分段|逐段',
    ),
    (
        'parameter-crossing',
        r'严格递增|严格递减|单调连续|strictly (?:increas|decreas)|monotone',
        r'区间|两端|左右端点|bracket|interval|endpoints',
        r'符号|正负|中点|二分|一半|half|midpoint|signs?',
    ),
    # Statistical sampling, evaluation and forecasting.
    (
        'nearest-responses',
        r'近邻|邻居|最近.{0,6}样本|距离最小|最接近|closest|nearest|neighbors?|neighbours?',
        r'平均|等权|加权|多数|投票|average|equal weight|mean|vote',
        r'预测|估计|训练|新.{0,5}(?:厚度|宽度|数值|特征)|new \w+|predict|expected?|estimate|training',
    ),
    (
        'basket-support',
        r'记录|交易|场次|共现|同场|transactions?|baskets?|itemsets?|records?',
        r'两者.{0,8}(?:占|出现)|同场|联合比例|支持度|joint support|frequency of both|occur together|co.occurrence',
        r'置信度|也用|条件比例|几倍|提升度|confidence|lift|conditional frequency',
    ),
    (
        'recursive-mean',
        r'平均|均值|average|mean',
        r'最近|尾部|末尾|最后.{0,8}[次个项期]|last \w+|most recent|trailing',
        r'递归|递推|接在|预测值放|预测值加|no fresh|no new readings|append|recursive|guess at the end',
    ),
    (
        'panel-change',
        r'各.{0,6}原本|个体效应|各自起点|各自水平|独立截距|distinct intercept|fixed effects?|panel\b',
        r'第二轮|第二期|共同变化|共同影响|相同影响|时间效应|period effect|second.round|before.and.after|common shift',
        r'平方|额外|处理组|对照组|squared residual|indicator|coefficient|treatment',
    ),
    (
        'probability-bins',
        r'校准|分档|评分器|分箱|calibrat|scores?|probability labels?',
        r'样本数|实测频率|绝对差|预测与实测|actual\w*|absolute gap|empirical|observed frequenc',
        r'按档|档|分组|组内|各组|each group|bins?|groups?|weighted average',
    ),
    ('counts', r'variance|方差', r'count|次数|个数|计数', r'mean|μ|exposure|均值|暴露|离散'),
    ('observed-quantile', r'median|中位数', r'percentile|quantile|sorted|order statistic|分位|排序|次序统计'),
    (
        'episode-audit',
        r'提醒|发提示|预告|报警|预警|alerts?|warnings?',
        r'命中|有效|漏掉|覆盖|recall|hit|missed',
        r'分母|有机会|能提醒|最多.{0,4}一次|eligible|warnable|denominator|at most once',
    ),
    (
        'paired-lag',
        r'照抄|复制|沿用|滞后|repeat|use the value|copy|lagged',
        r'当时|日期|日末|已发布|公布|available|common (?:dates?|days?)|release',
        r'绝对误差|预测误差|偏差|absolute errors?|MAE\b|forecast errors?',
    ),
    (
        'rank-exit',
        r'名次|顺位|排序|ranks?|ranking',
        r'离场|淘汰|出局|退出|eliminat|exit|removed',
        r'相加|加总|名次和|合计|sum of|add|combined rank',
    ),
    (
        'varying-coefficients',
        r'斜率|作用也不同|影响不同|作用不同|变化率不同|slopes?|effect varies|varying effect',
        r'截距|平均偏差|平均水平|基线差|intercept|baselines?|mean bias',
        r'正态|允许相关|协方差|各组|correlat|covariance|gaussian|normal distribution|groups?',
    ),
    (
        'joint-calibration',
        r'校准|定标|calibrat',
        r'同时|联合|两个|多项|both|joint|simultaneous',
        r'最大|共同覆盖|覆盖|分位|按比例|largest|maximum|coverage|quantile|rank|after scaling',
    ),
    (
        'conditional-choice',
        r'恰.{0,4}一|只选一|选其一|exactly one|one out of|one option',
        r'可选项|候选集|备选|可选集合|available|on display|choice sets?',
        r'概率|胜算|几率|对数比|probabilit|odds|logit|likelihood',
    ),
    (
        'controlled-mix',
        r'缺失|未知结局|未知结果|未决|未核|missing|unresolved|unverified',
        r'均按|都按|统一构成|相同构成|相同权重|标准化|same mix|common mix|standardiz|standardis|fixed weights',
        r'范围|差值|差的|差异|界限|bounds?|range|difference|interval',
    ),
    (
        'latent-process',
        r'隐含|隐藏|看不见|不可见|未观察|nobody saw|unobserved|hidden|not observed',
        r'读数|序列|观察|reading|observation|symbols?|emission',
        r'转移|保持|最可能|后验|转变|stays?|most likely|posterior|transition',
    ),
    (
        'coupled-history',
        r'两列|两站|两条序列|多个序列|each series|each variable|both series|multivariate',
        r'方程|相互影响|联合预测|相关扰动|协方差|equations?|covariance|correlated shocks?',
        r'滞后|过去|前.{0,5}期|lags?|previous|past',
    ),
    (
        'long-equilibrium',
        r'各自.{0,8}趋势|单位根|非平稳|随机趋势|unit roots?|nonstationary|random trends?',
        r'稳定偏离|稳定价差|平稳组合|差.{0,6}平稳|长期均衡|stationary (?:spread|combination|residual)|equilibrium error',
        r'响应|拉回|纠正|变化|调整速度|changes?|feedback|adjustment|correct',
    ),
)


_COMPILED = tuple((name, tuple(re.compile(p, re.I) for p in patterns)) for name, *patterns in SIGNATURES)


def relations(text):
    """Return topic to quoted, local evidence. The request stays unmodified."""
    found = {}
    for topic, patterns in _COMPILED:
        hits = []
        for pattern in patterns:
            hit = pattern.search(text)
            if not hit:
                break
            hits.append(hit[0])
        else:
            found.setdefault(topic, hits)
    return found


def pinned(text):
    return bool(
        re.search(
            r'固定轴|固定支点|铰轴|铰链|转轴|铰接|绕.{0,5}支点|固定转轴|'
            r'\b(?:hinged|pivoted|fixed (?:pin|pivot)|pinned (?:at|to|rod|bar)|fixed axis)\b',
            text,
            re.I,
        )
    )
