"""Match combinations of operations, quantities and constraints, never contest IDs.

Each expression inside one tuple is necessary. Capture the actual substrings
for inspection. No such match establishes a fact, fitted parameter, or permission.
"""

import re

# Each row describes a task's mathematical signature. Different rows may
# lead to the same topic. Keep negative and competing interpretations in tests.
SIGNATURES = (
    ('surface-recession',r'lining|coating|涂层|衬层',r'bed stress|wall stress|shear load|剪应力|切应力',
     r'above|threshold|excess|临界|超过',r'wears?|gone|thickness|substrate|变薄|削去|磨掉',r'mm/s|per minute|每分钟|每秒'),
    ('connected-water',r'公共边|共边',r'高程|标高',r'水面|水位|潮位',
        r'海口|水源|外海',r'新增|进水|淹水|漫过',r'有效格|格子|网格|见方'),
    ('connected-water',r'bed survey|elevation map|terrain grid',
        r'square\w*|cell\w*',r'open sea|water source',r'volume|area',
        r'shared edges?|common edges?|four.neigh\w*',r'water|tide'),
    ('connected-water',r'\b(?:cells?|pixels?|grid)\b',r'\belevations?\b',
        r'opens? to the sea|connected to (?:open )?water|sea level|tidal boundary',
        r'\b(?:reach|water volume|plan area|inundat\w*)\b',r'corner|shared edges?|four.neigh\w*'),
    ('normal-impact',r'freely (?:sliding|moving)|unconstrained|自由滑动|自由运动',
        r'restitution|恢复系数',r'(?:at )?rest\b|stationary|静止',r'centrally|head.on|straight line|正碰|一维',
        r'collision|impact|struck|碰撞|撞击',r'kinetic energy|impulse|momentum|动能|冲量|动量'),
    ('surface-recession',r'bed stress|boundary stress|底床应力|床面切应力',
        r'layer|surface|涂层|层厚',r'threshold|above|超过|阈值',r'millimet|毫米|mm\b',r'per hour|per second|每秒|每小时'),
    ('normal-impact',r'铰轴|固定轴|铰链|fixed axis|hinged|pivot',
        r'惯量|moment of inertia',r'法线|法向|垂直力臂|normal impact|perpendicular',
        r'撞|碰撞|碰前|冲量|impact|collision',r'分离速度|恢复系数|分开时|relative velocity|restitution'),
    ('surface-recession',r'shear stress|wall stress|excess stress|切应力|切向应力|壁面应力|剪切应力',
        r'coating|layer|surface|thickness|涂层|表面|厚度|试片',r'pascal|Pa\b|帕|应力',
        r'above|threshold|excess|critical|临界|阈值|超过',r'per second|per hour|per minute|速率|每秒|每分'),
    ('surface-recession', r'剪应力|切应力|切向应力|剪切应力|shear stress|excess shear',
     r'厚度|掉厚|变薄|磨损|退蚀|侵蚀|厚的|thickness|thin(?:s|ning)|wear|erod|recedes?',
     r'才开始|阈值|超过|每多|临界|above|beyond|threshold|critical',
     r'每分钟|每秒|每帕|成正比|速率|per second|per minute|proportional|rate'),
    ('plane-heat',r'外缘|边界|外边|周边|周围|rim|edge|boundary|perimeter',
     r'三角网|三角元|三角形单元|三角剖分|triang|two.dimensional mesh',
     r'温度|加热|受热|换热|热风|导热|thermal|heat|temperature'),
    ('surface-recession',r'剪应力|切应力|切向应力|剪切应力|shear stress|excess shear',
        r'厚|表面|衬层|侵蚀|磨损|磨掉|磨蚀|erosion|wear|thickness|lining',
        r'不高于|临界|阈值|超过|高于|超过|threshold|above|exceeds?|critical stress',
        r'每分钟|每小时|速率|成正比|正比|rate|per minute|per hour|proportional'),
    ('normal-impact',r'惯量|inertia',r'铰轴|铰链|固定轴|自由平移|axis|pivot|hinged',
        r'法向|frictionless|normal',r'相对.{0,5}速|恢复系数|restitution|separation speed'),
    ('surface-recession',r'侵蚀|衬层|衬片|涂层|冲刷|磨损|erosion|lining',
        r'剪切应力|切向应力|切应力|shear stress',r'厚度|thickness|毫米|wear',
        r'临界|不超过|超过|threshold|exceeds?'),
    ('connected-water', r'cells?|pixels?|grid|网格|单元格|方格',
        r'waterline|water level|tide|水位|潮位|水面',
        r'shared sides?|common edge|edge.adjacent|four.neigh|相邻|共边|四邻',
        r'below|lower|at or below|低于|不高于', r'area|volume|depth|面积|水深|体积'),
    ('surface-recession',r'surface stress|applied stress|表面应力|施加应力',
        r'thick|erosion|coating|film|厚|涂层|薄膜',r'threshold|above|exceed|临界|超过|阈值',
        r'wear|recede|erosion|磨耗|磨损|退蚀',r'per (?:second|minute|hour)|每分钟|每秒|每小时'),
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
        'connected-water',
        r'淹水面积|水淹面积|淹没面积|浸水面积',
        r'低于(?:潮面|水位|潮位)|潮面升|公共边|共边',
        r'高程|测高|地面高度|格心间距',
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
        r'连通|共边|相邻|隔开|进水|淹没|isolated|adjacent|reachable|connected|submerged|shared (?:edge|side)|edge.sharing|common side',
    ),
    (
        'surface-recession',
        r'shear|shearing|剪应力|切应力',
        r'thick|erosion|erod|recess|recedes?|thins|厚度|侵蚀|冲刷|后退',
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
            r'固定(?:竖直|水平|竖|横|转)?轴|固定支点|铰轴|铰链|转轴|铰接|绕.{0,5}支点|'
            r'\b(?:hinged|pivoted|fixed (?:pin|pivot|hinge)|pinned (?:at|to|rod|bar)|fixed (?:vertical |horizontal )?axis)\b',
            text,
            re.I,
        )
    )



# A check of a demonstrated result has a supplied artifact. A validation
# requested alongside a newly computed solution is part of that solution.
_VERDICT = re.compile(
    r"\b(?:as (?:a |an |the )?(?:auditor|referee|reviewer)|(?:audit|review) only|"
    r"(?:only|just)\s+(?:audit|spot.check|check|review|verify|confirm)|verdict|proofread|"
    r"mislabel\w*|mislabell\w*|contradict\w*|denominator switch|unsupported (?:claim|statement|conclusion)|"
    r"(?:any|the) discrepancies|(?:is|are) (?:the|these|those|their|this) (?:claims?|figures?|words?) (?:valid|correct|justified)|"
    r"which (?:statements?|claims?|assertions?|ticks?) (?:stand|follow|fail|conflict|hold))\b|"
    r"只(?:要|需)?(?:核对|校对|审查|复核|验算|审这|查错)|只判(?:定|断)|只看.{0,12}证据|"
    r"这个解释成立|指出.{0,9}(?:漏洞|错误|证据缺口)|是否.{0,8}写错|审稿人|作为.{0,5}复核员|有无错误", re.I)
_AUDIT_ORDER = re.compile(
    r"(?:\b(?:check|verify|audit|inspect|proof|examine|review|identify|list|flag|trace (?:back|the|an?)|mark up|read through|correct|"
    r"find|point out|test|judge|resolve|assess|highlight|note|spot)\b[^.!?;]{0,74}\b(?:entries|labels?|passage|"
    r"notes?|units?|discrepanc\w*|errors?|wording|ticks?|claims?|incorrect|flags?|arithmetic|sign convention|"
    r"any conflict|inconsisten\w*|this (?:line|argument|guarantee|conclusion)|that guarantee|defensible|what.{0,8}wrong)\b|"
    r"\b(?:does|is|can|would|could|should|which|what)\b[^.!?]{0,67}\b(?:pass (?:review|that|this|the)|"
    r"claim\w* .{0,13}bound|hold up|backed up|ticks? stand|sign .{0,15}off|mislabel\w*|kinds? of errors?|"
    r"consistent with|conflict with|satisfy (?:that|this|the)|factually wrong)|"
    r"(?:帮忙|帮我|替我|请|只|仅|想|麻烦|可否|逐项|逐条|逐行).{0,12}(?:核一?下|审一?下|审这|核实|审计|校对|验一?下|"
    r"检查这|评一评|标出哪里|找错|指出哪|查一?下|挑错|审读|核对表|复查|检视)|"
    r"这(?:一|个|种|段|条|份|句).{0,17}(?:说得通|成立吗|严谨吗|是否正确|可信吗|是否有误|能通过|站得住|合理吗|支持吗)|"
    r"审核(?:一份|这|原|一下|现有)|验收(?:既有|现有|一份|这张)|打[勾钩](?:或|还是|和)打[叉×]|"
    r"指出.{0,14}(?:漏项|漏计|超出|证据缺口|缺什么|对错|有无用到|信息泄漏)|只看.{0,22}(?:漏计|漏掉|数错|重算)|"
    r"过得去吗|存在什么错误|哪(?:些|个|几).{0,10}(?:错了|不合规|不成立|写错|不合法|违规)|只审|仅审|只核这|退修意见|按图举证)",
    re.I)
_WRITE_ORDER = re.compile(
    r"\b(?:(?<!the )(?<!our )(?<!my )(?<!a )draft|create|produce|print|put|develop|give(?: me| us)?|make|rewrite|turn|convert|format|phrase|word|edit|"
    r"paraphrase|recast|present|craft|compress|reduce|translate|polish|compose|prepare|adapt|write|publish|want|need)\b"
    r"[^?!.\n]{0,88}\b(?:paragraph|takeaway|signage|plaque|sticker|lines? (?!of impact|of motion|of sight|of action)|lines?\b(?=[.!?]|$)|title|slide|cue cards?|information card|"
    r"notes?|headings?|sentence|description for|label|alert for|guide for|simple language|tagline|warning for|"
    r"announcement|placard|one.liner|front desk|talking points?|poster|handout|flyer|speech|reminder|"
    r"short text|leaflet|caption|blurb|notice|message|readers?|audio guide|schoolchildren|volunteers?|visitors?|"
    r"staff|parents?|phrases?|nontechnical|newsletter|script|plain English|excerpt for|voice.?over|minutes of|email)\b|"
    r"\b(?:note|summary|description|result|text|findings?|decision|plan|notes|statement)s? (?:turned|rephrased|"
    r"summarised|expressed|translated|condensed|rewritten|put) (?:as|for|into|in)\b|"
    r"(?:写下|请写|变成|帮忙写|帮我写|给我|替我写|给出简短|改成|写个|写句|写条|撰写|起草|翻译|写一|写成|压缩|压成|概括|"
    r"整理成|配个|给.{0,5}写|改为|转成|拟个|拟一|拟两|只要|需要|想要|提炼|改写)[^。！？；]{0,48}"
    r"(?:旁白|口播|提要|开场白|图下(?:注释|说明)|图旁注|注释|图题|导览|短笺|交接|展签|标题|通知|公告|书面说明|图注|脚注|表注|图说|配文|"
    r"角标|提示|一段话|便签|标语|广播稿|数据说明|说明文字|标牌|新闻稿|发言|摘要|邮件|通告|海报|短句|寄语|板书|"
    r"讲解词|解说词|导语|结语|开场词|海报|说明牌|文案|读者|句式|话术|小结)|"
    r"(?:图注|正文|表注|脚注|文字|导语|旁白|摘要|标题).{0,10}(?:怎么写|如何写|怎么改|换个|润色)|"
    r"换个句式|换种说法|改得.{0,7}自然|照此写|只改文字|改写成|给我[一二三两四五几].{0,10}(?:句|段|条|行).{0,8}字",
    re.I)
_READER_LIMIT = re.compile(
    r"\b(?:keep|agreed|friendly|short|polite|only|retain|preserve|brief|signed|handbook|approved|in place|"
    r"appendix|script|panel|attached|following|leave out|as given|no (?:new|more|fresh)|use this|for (?:a |the )?"
    r"(?:driver|display|visitors?|public|desk|counter|brochure|panel|label|guide|poster|audience|ages|readers?|manager|client)|"
    r"[0-9]+ (?:words?|characters?|lines?)|one (?:line|sentence)|two (?:lines|sentences))\b|"
    r"(?:字|词|行|句|段|条)(?:之?内|以内|左右|够了|即可|就行)|汉字|语气|口语|简短|友好|简洁|通俗|只用|只写|给.{0,8}看|"
    r"沿用|照此|原样|现成|不超过|不再|不改|不加|不补|别补|别改|不重|不要|已经|定了|确认|批准|保留|定稿|那版|"
    r"写个|放在|贴在|贴门|公告|逐字|刚才|这回|原数字|原表|原数", re.I)
_FRESH_TARGET = re.compile(
    r"\b(?:what (?:are|is) the (?:odds|chance|probability|minimum|maximum|least|best|optimal|expected|average)|"
    r"how (?:much|many) (?:should|can|will|do)|what is the fastest|how to choose|"
    r"(?:give|find|develop|design|derive|specify|calculate|create|construct|obtain|return|build) (?:us |me )?"
    r"(?:an? |the )?(?:time.step |joint |complete |new |optimal |feasible |best |minimum |estimated |maximum |cost.minimizing )?"
    r"(?:simulator|simulation|model|plan with|estimates?|expected value|probabilit\w*|procedure|algorithm|rule|"
    r"order quantity|formula|trajectory|coverage|time of|forecast|prediction|policy|allocations?|coefficients?|"
    r"new schedule|update)|how (?:can|should|would|do) (?:I|we|you) (?:fit|allocate|choose|optim\w*|obtain|"
    r"compute|calculate|derive|budget|predict|forecast|compare|estimate|reconstruct|plan|model|schedule)|"
    r"(?:can|could) (?:I|you|we) (?:find|estimate|compute|calculate|derive|design|work out|choose))\b|"
    r"(?:请|需要|能否|给出|要求|怎样|如何|希望|想|能不能|给我|再|另|用|计算|做).{0,22}"
    r"(?:拟合|选不超|选.{0,8}(?:最优|最小|最大|最低|最高)|还原|筛项|求解|推演|最省|最优|选取|"
    r"预测未来|反推|新概率|学一条|总收益最高|代价最低|拟一条|推导公式|重估|建模|增益矩阵|蒙特卡洛|最坏损失)|"
    r"(?:求|给出|请算|找|算|列出|哪).{0,23}(?:最短|最低|最小|最多|最少|最大|最好|最高|最早|最晚|如何选|有多少|几种|总成本|总费用)|"
    r"怎样.{0,6}求|各有多少|何时达到|多少种完整|怎样排|怎样续排|选(?:总)?损失最小|选(?:取|择)?.{0,7}最优门槛|求一条|逐时预测|估计系数|最优性证明|如何建|"
    r"写成(?:微分|连续|差分|代数|动态|递推|线性|非线性)(?:方程|模型|系统)|"
    r"预测误差.{0,8}最小", re.I)


def resolve_delivery(q, hit, work, deliver, fresh, audit_only, discrepancy,
                          blocked, continuing, new_goal, omit_review, positive_request,
                          requested_copy, requested_decision):
    """Read the action on existing work separately from a new computation.

    Inspection, rewriting and solving use different evidence. These cues
    never set a factual field, infer missing observations or authorize use.
    """
    # Last read: distinguish the requested operation on a *supplied*
    # artefact from an original result that still has to be selected.
    edit_object = hit(
        r'\b(?:title|subtitles?|headings?|introduction|opening line|blurbs?|captions?|'
        r'(?:English |short |parallel |entrance |warning |safety |public |printed |bilingual |directional |outdoor |door |street |visitor |road |direction |notice )signs?|signage|exhibit (?:card|text)|museum label|display labels?|label for|'
        r'placards?|infographics?|audio guide|script|minutes of|newsletter|headlines?|'
        r'public notice|FAQ|talking points|bullet points?|voice.over|slogans?|sentences?|'
        r'press release|announcement|explanatory note|footnote|alt.text)\b|'
        r'展签|展板|导语|图说|文案|引言|标题|讲解词|介绍词|导览词|标牌|标识牌|标签文字|'
        r'纪要|发言稿|主持词|推文|简讯|旁白|播报稿|提醒语|图例文字|通知|图注|摘要|短句|短评|标语|宣传语|便签')
    edit_verb = hit(
        r'\b(?:give|make|supply|produce|provide|write|turn|craft|compose|word|rephrase|create|compose|convert|'
        r'shorten|draft|summari[sz]e|put|present|caption|prepare|suggest|rewrite|adapt|redraft|translate)\b|'
        r'写|改成|转成|整理成|拟(?:定|一|两|个)|概括|起草|翻译|制作|提炼|编.{0,4}(?:句|段|条)|润色|拟稿')
    editorial_limit = hit(
        r'\b(?:neutral|nontechnical|plain|only|already|approved|agreed|unchanged|short|'
        r'single sentence|sentences? long|one.sentence|keep|under \w+ words|[0-9]+ words?|no (?:new|claims)|without adding)\b|'
        r'(?:字数|不超过|不补|不加|不增|不添|只用|原意|不改|保留|已定|已决|已获|同意|简短|面向|一句|一段|已确认|给定|照原|已审)')
    scope_check = (hit(
        r'\b(?:audit|check|verify|assess whether|identify|flag|point out|compare|does|is (?:it|this|the claim)|are (?:these|the figures))\b|'
        r'审一?下|审查|判读|勘误|校对|复核|核对|核实|核查|判断|对照|指出|标出|查看|看看|是否支持|有没有超')
        and hit(r'\b(?:stated|claim|printed|figure|caption|wording|conclusion|statement|published|quote|draft|'
                r'narrative|legend|annotation|text|summary|table|evidence|draft report|the report)\b|图例|图注|文字|结论|报告|表述|断言|正文|原稿|文稿|证据|措辞|原文|记录中')
        and hit(r'\b(?:supported|consistent|overstat\w*|contradict\w*|stronger|same (?:sample|population|period)|'
                r'justify|justified|match(?:es)?|inconsisten\w*|discrepanc\w*|agree|went beyond|follows from)\b|'
                r'支持|超出|扩大|超范围|同一批|同一组|相符|相同|相矛盾|矛盾|混用|一致|冲突|夸大|证据不足|范围差异|对得上|据此断言'))
    fresh_answer = hit(
        r'\b(?:what|which|how).{0,28}\b(?:cheapest|fastest|least.cost|most profitable|optimal|'
        r'shortest|longest|most efficient|minimum|maximum|should (?:we|they|I) (?:use|buy|run|allocate|choose))\b|'
        r'\b(?:produce|find|give|return|construct|compute|identify|supply|select|provide)\b.{0,42}\b'
        r'(?:shortlist|locations? that|allocation that|assignment that|order that|plan that|positions? that|coordinates? that|allocation to minimi[sz]e|optimal (?:plan|schedule|order|decision)|minimum cost|cheapest|best (?:alternative|assignment)|'
        r'feasible (?:flow|allocation|schedule)|maximal (?:subset|set)|non.dominated|witness for every)\b|'
        r'(?:求|算出|选择|选出|找出|给出|决定).{0,23}(?:费用最低|成本最低|最优解|最优分配|最小值|最短路|最大流|最便宜|最优方案|非支配解)')
    locked_only = hit(
        r'\b(?:only (?:verify|audit|check|rewrite)|do not (?:solve|find|reassign|reorder|optimi[zs]e|replan)|'
        r'without (?:optimising|optimizing|replanning|reassigning|solving)|as printed|keep the (?:plan|decision))\b|'
        r'只(?:需|要)?(?:核|查|审|校|写|改)|仅(?:需|限)?(?:复核|核对|校对|写|检查)|不(?:再|要|用|得).{0,5}(?:重排|优化|重做|重算|求解|计算|更改方案)')
    if not blocked and not (positive_request or continuing or new_goal or requested_decision):
        if scope_check and not fresh_answer and not (requested_copy and edit_object and edit_verb):
            work='reuse'
            discrepancy=audit_only=True
            deliver=writing_limit=fresh=False
        elif (edit_object and edit_verb and editorial_limit and not fresh_answer and not scope_check
              and not hit(r'\b(?:check|inspect|audit|verify|proofread|no need to write|do not write|without writing|'
                          r'how (?:many|much)|minutes? (?:later|per|apart|after)|(?:per|every) minute|add up|'
                          r'(?:need|want) (?:a )?(?:new )?(?:model|solution))\b|'
                          r'(?:不要|不用|无需|勿|不必|不得).{0,6}(?:写|改成|转述)|检查|复核|核查|核对|校对|审查|拟合|建模|求解|推导|求最')):
            work='writing'
            deliver=writing_limit=True
            discrepancy=audit_only=fresh=False
    if (work=='reuse' and fresh_answer and not blocked and not locked_only
            and not scope_check and not requested_copy and not hit(
                r'\b(?:already (?:calculated|proposed|chosen)|recheck|audit|verify|merely|only the arithmetic|'
                r'check (?:the|if|whether)|is (?:this|their|our) the|claimed to be)\b|'
                r'已求|已算|已给出|已选|复核|审查|核对|验算|核实')):
        work='review'
        fresh=True
        deliver=writing_limit=discrepancy=audit_only=False

    # Preserve a separately requested calculation before the writing
    # instruction. Do not create work from a negative or a quoted result.
    if deliver and not blocked and not locked_only and re.search(
            r'\b(?:derive|compute|calculate|fit|forecast(?!\s+(?:and|with|results?|in|is|has|for|from|was|had|error|interval|path|uncertainty))|predict|compare|estimate|optimise|optimize)\b'
            r'[^.!?]{1,100}(?:\band\b|\bthen\b|[.;])\s*(?:then\s+)?(?:write|draft|prepare|compose|summari[sz]e|translate)\b|'
            r'(?:求出|计算|拟合|估算|预测|建模|推导|估计|求解|比较)[^。！？]{1,45}(?:并|再|然后|另行|还要|随后|。)(?:用.{0,8})?(?:写|撰写|编写|起草|改写|翻译)', q, re.I
    ) and not hit(
            r'\b(?:without|do not|don.t|no need to|never)\b[^.;?!]{0,50}\b(?:derive|compute|calculate|fit|forecast|predict|compare|estimate)\b|'
            r'(?:不需|不用|无需|不要|不得|不再|不能|未作|没有).{0,7}(?:求出|计算|拟合|预测|估计|比较|推导)'):
        work='review'
        fresh=True
        discrepancy=audit_only=False

    # A document may describe a forecast without asking to forecast.
    # Require a new, affirmative operation around the verb itself.
    positive = re.sub(
        r"\b(?:please )?(?:do not|no need to|avoid|without|not to|don't|do not need to|no new)\b[^.;!?]{0,96}|"
        r"(?:不要|禁止|别再|不再|不必|不许|无需|不用|不让(?:你|我)|不需要|不允许|不得|不要再)[^。！？，；]{0,30}",
        " ", q, flags=re.I)
    primary = re.search(
        r"\b(?:learn|fit|train|infer|compute|estimate|choose|derive|optimise|optimize|calculate|predict|recover|"
        r"minimize|maximize|construct)\b(?=\s+(?!results?\b|estimates?\b))|"
        r"\b(?:find|give|select|design|produce)\b.{0,36}\b(?:cheapest|least|lowest|maximum|minimum|"
        r"most profitable|formula|best|optimal|highest|allocation|optimum)\b|"
        r"\b(?:forecasts?|project)\s+(?:the next|future|tomorrow)|"
        r"(?:请|再|然后|需要|并|另外|还要|要求|求解|先|重新|想|同时)(?:用.{0,24})?(?:估计|计算|拟合|设计|推导|优化|重排|"
        r"求解|预报|预测|查出最|算出|比较|选出|选择)|"
        r"(?:怎样|如何|求|找出).{0,20}(?:最佳|最优|最大|最省|最少|最低|最便宜|最短|最小)", positive, re.I)
    audit_action=hit(
        r"\b(?:trace|reconcile|flag|check|annotate|audit|recompute|review|verify|referee|discrepancy|inconsistenc\w*)\b|"
        r"复查|查验|审阅|质疑|审核|校对|复核|合规检查|只做事后|事后审计|核对|挑错|挑毛病|找错|指出.{0,8}(?:问题|错误)|查.{0,5}(?:量纲|单位|页码|冲突|遗漏|缺口)|列.{0,6}(?:冲突|违规|矛盾|问题)")
    audit_source=hit(
        r"\b(?:proposed|reported|printed|claimed|quoted|ledgers?|as written|workings|previous calculation|the old|their (?:calculation|conclusion|claim|report|draft)|the report|draft|submitted|published)\b|"
        r"已(?:经|完成|提交|执行|写|排|发布)|原有|现有|表中|原表|原单|原句|原行号|旧版|初稿|原稿|原计划|给定安排|声称|结论|断言|报告称")
    audit_focus=hit(
        r"\b(?:discrepanc\w*|mismatch|consistency|incorrect|twice|units?|consisten\w*|cross.check|violat\w*|"
        r"error in|support|only|denominator|double.count\w*|typos?|entry by entry)\b|"
        r"量纲|方向|初始行|是否合规|行号|错误|问题|重叠|冲突|合规|依据|超出|核实|逐行|逐项|逐条|核查|证据|论据|原文|限于")
    editing=hit(
        r"\b(?:render|make|turn|write|rewrite|craft|polish|draft|create|summari[sz]e|translate|word|adapt|edit|restate|"
        r"compress|convert|produce|compose|condense)\b[^.!?]{0,102}\b(?:prose|brief|plain language|opening|caption|"
        r"notice|abstract|summary|handout|label|signs?|signage|front desk|note|letters?|memo|sentence|"
        r"newsletter|explanation|headlines?|opening line|pitch|script|speech|release|bulletin|paragraph|update|poster|announcement|wording)\b|"
        r"(?:整理|变成|做成|缩写|改写|转述|写一|编成|改成|提炼|转成|起草|拟一|换成|翻成|撰写)[^。！？]{0,42}(?:短文|"
        r"开场|交接单|交接卡|提示|公告|信|海报|讲话|播报|通知|说明|纪要|口播|答复|声明|文案|展签|标题|标注|摘要|告示|简介)|只做文字整理")
    edit_source=hit(
        r"\b(?:approved|already|adopted|decided|published|confirmed|given (?:findings|results)|as is|signed|"
        r"keep(?:ing)?|retain|no new|unchanged|prose only|without adding|existing|no more than \d+ words)\b|"
        r"已(?:签|定|确认|决定|有|经|选|同意|知结论)|沿用|核准|批准|定稿|原顺序|原数|不改|不变|只用|不再|保留|现成|不重新")
    if not blocked and not primary and not (positive_request or continuing):
        if audit_action and audit_source and audit_focus and not (editing and edit_source) and not omit_review:
            work="reuse"
            discrepancy=audit_only=True
            fresh=deliver=writing_limit=False
        elif editing and edit_source and not (audit_action and audit_focus) and not requested_decision:
            work="writing"
            deliver=writing_limit=True
            fresh=audit_only=discrepancy=False
    # "Flag a destination for which..." is part of finding shortest paths,
    # and checking a *new* fitted mapping does not mean reusing a prior fit.
    if (not blocked and work=="reuse" and primary and not (audit_source and locked_only)
            and not hit(r"\b(?:approved|original|as given|old|unchanged|recorded|prior|existing) (?:result|schedule|decision|calculation|solution|assignment)\b")
            and re.search(
                r"\b(?:learn|estimate|train|fit)\b.{0,100}\b(?:mapping|probability|probabilities|parameters?|"
                r"function|coefficients?|calibration|predictor|monotone|conversion|threshold)\b|"
                r"\b(?:find|determine|compute)\s+(?:a |the )?(?:least|shortest|most|cheapest|lowest|optimal|"
                r"minimum|maximum|best|highest)\b|"
                r"(?:拟合|学习|估计).{0,22}(?:概率|映射|参数|系数|预测器|门槛)|"
                r"(?:选出|求解|计算|找出).{0,15}(?:最优|最短|最小|最大|最低|最便宜)", positive, re.I)):
        work="review"
        fresh=True
        deliver=writing_limit=audit_only=discrepancy=False
    # Interpreting a passage and checking a paper's evidence are distinct
    # operations. In particular "as a reviewer" is not a request to rewrite
    # a manuscript. Use an explicit review object and scope together.
    referee = hit(
        r'\b(?:as (?:an? |the )?(?:referee|peer reviewer|auditor|copy auditor|reviewer|technical reader)|'
        r'(?:examine|check|mark|note|flag|audit|question|identify|spot|inspect|assess|verify|review|list|point out|judge|'
        r'trace|comment on)\b[^.?!]{0,80}(?:statements?|unsupported|unjustified|validity|justified|justifies|'
        r'claims?|justification|inconsistenc\w*|violations?|discrepanc\w*|logical|assumptions?|units?|sampling|'
        r'leakage|denominator|defects?|misuse|wording|extrapolation|contradictions?|what is wrong))\b|'
        r'审稿|审查|只审|仅审|挑错|找茬|审一遍|作为评审|勘误|核实|校审|只核对|复核|审校|逐项核|查验|审核|'
        r'(?:检查|检视|审读|判断|标记|标出|指出|找出|列出|查找|质疑|核对|圈出|只看|只读).{0,27}'
        r'(?:风险|缺证据|问题|不支持|漏洞|冲突|相容|成立|合规|错误|不当|依据|违反|异议|原句|推理|推导|说法|断言|结论|原报告|口径|超出|假设|能否同时|互相矛盾)')
    limited = hit(
        r'\b(?:only|just|stop there|stop short|leave.{0,28}(?:alone|unchanged|as is)|do not|without (?:solving|changing|'
        r'redesigning|fitting|building|adding|proposing|revising)|no (?:new|changes|new data|refit|recomputation)|'
        r'already (?:fitted|finished|computed|approved)|cite (?:each|the) (?:line|original)|as (?:printed|reported))\b|'
        r'只(?:审|核|查|列|做|标|指出|需|要|给|找|检查|沿|看|判断|评|读|改|分析)|仅(?:复核|审|核|列|需|做|指出|限|判断)|'
        r'就到这里|即可|原句|原文|原表|原清单|不要|无需|保持.{0,9}不变|不用|不重|不改|不再|先别|先不|不补|不修|别替')
    claim = hit(
        r'\b(?:claims?|draft|paper|excerpt|statement|stated|caption|last shift|submitted|manuscript|authors?|'
        r'described|report|wrote|says?|quote|claimed|alleged|printed|wording|table shows|sentence|proof|argument)\b|'
        r'有人说|论文|作者|报告|原文|原稿|已有|声称|写道|记录|同学|这两句|稿件|文中|摘要|结论|论证|证据|推理|原图|上版|附件|原方案|结果表')
    # The model mentioned inside a quoted claim has already been fitted.
    # Do not turn "we selected the best" into a new selection request.
    outside = re.sub(r'[‘“『「][^’”』」\n]{1,700}[’”』」]|"[^"\n]{1,700}"', ' ', positive)
    outside_goal = re.search(
        r'\b(?:choose|select|predict|forecast|model|calculate|estimate|derive|compute|fit|design|solve|optimise|optimize|build)\b'
        r'(?=[ ]+(?:the |a |an |new |next |our |both |which |how |their ))|'
        r'(?:请|再|另|想|需要|要|并|如何|怎样)(?:算|找|求|列式|推导|拟合|设计|续排|配置|优化|估计|选择|分配|预测|安排)|'
        r'选.{0,12}(?:最低|最大|最少|最优|最高)|如何.{0,18}(?:最低|最高|最大|最小)', outside, re.I)
    original_fit = re.search(
        r'\b(?:fit|learn|estimate|train|solve|derive|design|build|compute|calculate|select|optimize|optimise)\s+(?:a |an |the |new |our |both |those |this )?'
        r'(?:mapping|new|parameters?|probability|probabilities|schedule|policy|coefficient\w*|allocation|model|system|'
        r'solution|curve|function|optimal|best|threshold|predictor|minimum|maximum)|'
        r'\b(?:find|determine|derive|calculate)\b[^.?!]{0,92}\b(?:rule|policy|cheapest|minimum|best|maximum|optimal|highest|'
        r'lowest|least.cost|most profitable|calibration|equation|cheaper|estimate)\b|'
        r'\b(?:give|report|estimate|find|derive|calculate|compute|assign|work out)\b[^.?!]{0,75}\b'
        r'(?:contributions?|increment|attribution|marginal effects?|underlying parameters?)\b|'
        r'(?:再|并|另请|还要|然后|需要|重新|请从头|另行)(?:建立|拟合|估计|填补|推导|求解|计算|分配|排班|建模|优化|估算|预测)', outside, re.I)
    if not blocked and referee and claim and limited and not (original_fit or outside_goal or continuing):
        if not (editing and edit_source and not hit(
                r"referee|auditor|unsupported|validity of|只审|原报告|相互冲突|审稿|论证|证据不足|逐项核")):
            work = "reuse"
            deliver=writing_limit=fresh=False
            discrepancy=audit_only=True
    if (work == "reuse" and original_fit and not (referee and limited) and not blocked
            and not hit(r'仅复核|没有额外的计算|只复核|只审核|不拟合|不重算|只校对|'
                        r'\b(?:just check|only verify|keep (?:the )?(?:existing )?decision|without refitting)\b')):
        work = "review"
        deliver=writing_limit=audit_only=discrepancy=False
        fresh=True
    if (not blocked and not (referee or original_fit) and (deliver or editing)
            and hit(r'只把|仅把|只写|只改写|只需改写|只整理|已验收|已经验收|已核准|沿用给定|不加数字|只用既有|只需写')
            and hit(r'不(?:再|必|用|要|需|得)(?:再|重新)?(?:验证|计算|求解|做|拟合|重算)|别再|不添加|不补|不加|不改|不引入|不另|不展开|只把|只需写')
            and not re.search(r'(?:^|[。！？；，])(?:请)?(?:先|再|另行|随后|然后|还要|并|另请)?(?:求出|拟合|设计|计算|预测|优化|估计|建立)', positive)):
        work="writing"
        deliver=writing_limit=True
        discrepancy=audit_only=fresh=False

    # Locate the request outside a cited passage. A number, method or
    # directive inside a quote is not a second instruction. Typed contracts
    # still take precedence over these advisory flags in match_tasks.
    assurance = re.search(
        r"\b(?:as (?:an? |the )?(?:reviewer|auditor|referee)|fact.check|audit|peer.review|proofread|mark|"
        r"inspect|point out|check|flag|underline|identify|circle|call out|examine|spot|interrogate|recheck|"
        r"comment on|review|which (?:claims?|statements?))\b[^.!?]{0,94}\b"
        r"(?:argument|overclaim\w*|not warranted|follow\w*|assertions?|problematic|issues?|unsupported|fail\w*|"
        r"errors?|consistent|mismatch|discrepanc\w*|claims?|correct\w*|justifi\w*|scope|overreach|gaps?|"
        r"contradict\w*|statement|evidence|holds?|validity|assumptions?|evidence|entries|signed|"
        r"disagre\w*|contradict\w*|arithmeti\w*|reasoning|inconsisten\w*|inferenc\w*|units?|adequacy)\b|"
        r"(?:只|仅|作为|请|帮我|负责|麻烦|帮忙|代为|是否|想知道)[^。！？；]{0,9}(?:审查|复核|核实|核校|量纲是否|查错|查缺|"
        r"核查|核对|检查|校验|审稿|校对|找错|勘误|有没有错|有没有问题|有无问题|对得上|能否成立|站得住)|"
        r"(?:标出|挑出|指出|列出|核对|找出|检查|圈出|指出|评述|点评|质疑|审一审|看看|判断)[^。；！？]{0,23}"
        r"(?:未经证明|错误|漏洞|量纲|矛盾|不成立|不合法|缺失依据|不合理|缺什么|超出|不严谨|证据|不妥|遗漏|冲突|错在|哪里错|哪里不对)",
        outside, re.I)
    # Finding fresh patterns with supporting evidence is not an audit
    # of an existing assertion. Product reviews can be data.
    if assurance and re.match(r"identify\b",assurance[0],re.I) and re.search(
        r"\b(?:analy[zs]e|explore|investigate)\b.{0,75}\b(?:data|samples?|records?)\b.{0,140}"
        r"\b(?:relationships?|patterns?|associations?|parameters?)\b",outside,re.I
    ) and not re.search(r"\b(?:claims?|unsupported|faults?|errors?|inconsistenc\w*)\b",outside,re.I):
        assurance=None
    reword = re.search(
        r"\b(?:turn|adapt|draft|write|summari[sz]e|put|edit|polish|explain|render|express|recast|reduce|condense|"
        r"translate|word|restate|shorten|rewrite|convert|call|produce|phrase|compose|reword|present|create|give)\b"
        r"[^.?!]{0,110}\b(?:blurb|text|one.liner|takeaway|message|slide|newsletter|handbook|for display|"
        r"public|concise|plain|board|memo|summary|letter|headlines?|notes?|non.technical|nontechnical|"
        r"paragraph|caption|notice|sentences?|flyer|teaser|signage|wording|press|confirmed (?:result|conclusion)|"
        r"approved (?:finding|result|conclusion)|readers?|audience|announcement|lay language|opening|remarks|"
        r"visitor|label|brief|title|script|audio|leaflet|pamphlet|exhibit|email|staff|words)\b|"
        r"(?:写出|给出一句|给出一段|写成|写一|写两|压成|缩成|缩写|拟一|起草|改写|润色|翻译|换.{0,6}说法|口语化|解释给|讲给|"
        r"整理为|撰写|转述|翻成|转换成|压缩|简化成|做成|编写|改成|改为|提炼|组织成|做一)[^。！？；]{0,55}"
        r"(?:句|字|短文|提醒|告示|信件|消息|通知|摘要|备忘|海报|便签|指南|提示|简介|介绍|导语|说明|简报|脚注|发言|图注|"
        r"展签|展板|讲话|通告|报道|电子邮件|读者|听众|观众|外行|家长|志愿者|同学|师生|公众|参观者|解说|标题|旁白|报告)",
        outside, re.I)
    fixed = hit(
        r"\b(?:signed|confirmed|established|approved|published|settled|unaltered|existing|frozen|agreed|"
        r"keep|retain|preserve|final (?:text|choice|plan|values)|without (?:recomputing|recalculating|reanalysing|"
        r"doing|introducing)|as written|already|accepted|unchanged|no (?:extra|additional|new)|using only|"
        r"as supplied|as given|word limit|no more than|at most \w+ words|provided (?:findings|results))\b|"
        r"已(?:有|确认|核准|经|定|宣布|公布|验收|批准|决定|选定|通过|审定|算好|采用)|原样|原话|给定事实|照原|保持原|"
        r"沿用|核定|定稿|既定|不重|不另|不再|不变|保留|只用|仅用|不得新增|不要新增|不要计算|不补做|不加|不增|只改写|照录|只整理")
    separate = re.search(
        r"(?:^|[?!;.]\s+|,\s*|\b(?:and|then|also|first|now|finally|next|separately)\s+)(?:please\s+)?"
        r"(?:compute|derive|calculate|find|determine|estimate|fit|predict|forecast|train|optimi[sz]e|"
        r"minimi[sz]e|maximi[sz]e|solve|plan|allocate|schedule|choose|select|simulate|"
        r"(?:design|build|develop|create|specify|propose) (?:a |the )?(?:new )?(?:model|allocation|schedule|plan|rule|solution|strategy))\b|"
        r"(?:^|[。！？；，]|并且|然后|同时|还要|再请|另行|另外|另请|另求|最后|随后|接着|还想|还请|据此|如何|怎样)"
        r"(?:还要|并|请|再|先|还需|重新|试|另外|另|请先)?(?:推导|拟合|求出|计算|估算|估计|预测|优化|设计|训练|求解|建模|"
        r"分配|拟订|求最|制定新|排班|安排|建立)|"
        r"(?:请给出|给出|寻找|找出|选出|求出|怎样|如何).{0,16}(?:最低|最高|最少|最多|最小|最佳|最优|最短|最大)",
        outside, re.I)
    if not blocked and not (original_fit or separate or continuing or positive_request or outside_goal):
        if assurance and (claim or fixed or limited) and not (reword and edit_source and not hit(r'审稿|只核|只审|referee|auditor|typo|unsupported')):
            if not re.search(
                r"\b(?:give|provide|find|determine|what is|what are|how can)\b.{0,45}"
                r"(?:optimal|minimum|maximum|best|estimate|highest|smallest|cheaper)|"
                r"哪(?:个|一|项).{0,10}最|请算|能否.{0,17}(?:构建|设计|实现|求解)", outside, re.I
            ):
                work, deliver, fresh, audit_only, discrepancy = "reuse", False, False, True, True
        elif reword and fixed and (work != 'reuse' or edit_source or hit(r'using only|prose|takeaway|only.{0,10}words|只写|只用')) and not (assurance or audit_action and (hit(r'\b(?:auditor|referee|peer review|only check)\b|只核|只复核|核对原文'))):
            work, deliver, fresh, audit_only, discrepancy = "writing", True, False, False, False

    # A final check of the requested product. Restrict the search to
    # material outside quotations and use distinct action and object clues.
    # “Please also compute ...” still has precedence over rewriting.
    review_focus = _AUDIT_ORDER.search(outside)
    editing_focus = _WRITE_ORDER.search(outside)
    client_text = _READER_LIMIT.search(outside)
    study = _FRESH_TARGET.search(re.sub(r'别(?:另|再)?(?:拟|算|估|做|加|增|重算).{0,22}', ' ', outside))
    fixed_action = re.search(
        r"\b(?:do not|don't|only|just|keep|locked|untouched|unchanged|out of scope|stop there|not to|"
        r"would you sign|can i keep|as (?:provided|stated|given)|already|submitted|checked off|"
        r"given|marked|earlier|proposed|draft|copied|printed|approved|attached|claimed|"
        r"version|reads|ticked|as is|previous|actually)\b|旧|原|已经|打勾|校样|只|仅|先别|别改|给定|不要|此处|现有|不改|不重|那版|稿|说|这句|这条|这一|这份",
        q, re.I)
    if not blocked and not continuing and not original_fit and not separate and not study:
        if review_focus and (fixed_action or _VERDICT.search(outside)) and not hit(r'核验样本|fit a new|learn a|训练集之外|能否.{0,10}估|请分别按|算一遍|time.step simulator') and not (
                editing_focus and client_text and not _VERDICT.search(outside)):
            work, deliver, fresh, audit_only, discrepancy = "reuse", False, False, True, True
        elif editing_focus and (client_text or edit_source or fixed) and not _VERDICT.search(outside):
            work, deliver, fresh, audit_only, discrepancy = "writing", True, False, False, False
    if (not blocked and work in ("writing", "reuse") and study and not _VERDICT.search(outside)
            and not ((editing_focus or reword) and (client_text or edit_source) and not separate and not positive_request and not re.search(r'procedure|time.step simulator|how fast|how long|算一遍|最优|筛项|预测未来', outside, re.I))):
        work, deliver, fresh, audit_only, discrepancy = "review", False, True, False, False

    if not blocked and not (study or original_fit or separate or continuing):
        if re.search(
            r"检查一下.{0,10}有没有|复查.{0,10}(?:是否|数值|这个值)|量纲.{0,6}对得上|核一下|"
            r"按.{0,8}(?:原图|原表|说明书).{0,8}查|(?:这个|该).{0,9}符合.{0,7}吗|"
            r"是否满足作者|(?:同学|队友|稿子).{0,34}(?:对不对|写成)|"
            r"^(?:麻烦|请|帮我)?(?:审一遍|审核|查一下)|这个推论|有没有逻辑缺口|"
            r"\b(?:audit that|verify (?:that|this) (?:entry|statement|claim)|check (?:the|that|this) (?:entry|row|timestamp|treatment|label)|"
            r"is (?:this|that|the printed|the reported|the published) (?:order|line|rate|value|formula|annotation|estimate|label) "
            r"(?:admissible|right|correct|justified|valid|feasible)|is the .{0,25}assumption.{0,32}supported)\b",
            outside,re.I
        ) and not (editing_focus and client_text):
            work, deliver, fresh, audit_only, discrepancy = "reuse",False,False,True,True
        elif re.search(
            r"(?:译成|改成(?:论文|文案|讲解|一段|一句|英文|中文)|润色|改写|改得|改一下|统一.{0,10}表头|压成一句|写一句|一段.{0,9}口播|按这个结论重写)|"
            r"\b(?:tighten the wording|write that transition|condense this|shorten the caption|make this sound|"
            r"compact prose|turn.{0,38}into.{0,27}(?:sentences?|plain language|label|bulletin))\b",
            outside,re.I
        ) and not (review_focus or _VERDICT.search(outside)) and hit(
            r"论文|正文|措辞|口语|这份|图题|表头|口播|已有|原句|给定|记录|既定|段|句|summary|short|words?|note|appendix|guidebook|transition|prose|condense"
        ):
            work, deliver, fresh, audit_only, discrepancy = "writing", True,False,False,False
    if work == "reuse" and not blocked and re.search(
        r"\b(?:map|form|find|identify|draw)\s+(?:all |the )?(?:groups?|clusters?|groups of|regions?|clusters? of)\b|"
        r"(?:生成|求出|画出|找出).{0,7}(?:分组|聚类|所有组别)",outside,re.I
    ) and not _VERDICT.search(outside):
        work, deliver, fresh, audit_only, discrepancy = "review",False,True,False,False
    if not blocked and not study and not continuing and re.search(
        r"\b(?:mark|label|flag|identify) (?:the |any )?(?:first |all )?(?:unsupported|inconsistent|incorrect) (?:line|claim|step|entry)s?\b|"
        r"(?:核一下|复核|核对一下|验算|只查).{0,14}(?:表中|表里|表格|这句|这条|这行|这个数)|"
        r"(?:这个|该|上述|报出的)(?:平均数|总数|分母|数值|比例|判断|结果|断言|读数|说法).{0,20}(?:符合|成立|对不对|合理|正确)",
        outside, re.I
    ):
        work, deliver, fresh, audit_only, discrepancy = "reuse",False,False,True,True
    return work, deliver, fresh, audit_only, discrepancy
