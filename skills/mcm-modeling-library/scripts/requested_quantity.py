"""Separate the requested quantity from other equally real facts in the same question.

A rule requires disjoint evidence for a requested operation AND its inputs.
Only an unresolved, affirmative, single-scope question may be reconsidered.
The decision is always conditional and leaves assumptions and alternatives visible.
"""

from functools import lru_cache

from quantity_families import DIRECT_ONLY, SPECIFIC, signatures
import hashlib
from pathlib import Path
import re

ENABLED = True
DIGEST = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

# First field is the target operation. Other fields are its mathematical context.
# Require a local verb or interrogative for short generic output names.
_PROFILES = r"""
# Require the requested output and independent, nonoverlapping operands.
mech-lotka-volterra / 正数的平衡点|正平衡点|共存平衡|coexistence equilibrium / 每对|乘积|per pair|product / 减少|下降|loss|decrease / 大鱼|捕食者|消费者|predator / 小鱼|猎物|资源种|prey / 相互作用|混养|interaction|mixed population
mech-seir / 连续变化式|四组方程|四个微分方程|compartment equations / 等候|待审|滞后|waiting|pending / 退出|移除|exit|removed / 均匀接触|随机接触|uniform mixing|random contacts / 指数分布|exponential / 占比|份额|fraction\w*|shares?
sim-agent / 身份|逐个体|个人身份|individual identities|each agent / 同时|同步|simultaneous\w* / 优先|priority|优先级 / 重试|再次尝试|retry|try again / 先还后借|先归还|先释放|returns? before|release before / 更新规则|更新顺序|update rule
mech-discharge-cutoff / 亮灯秒数|实际续航|持续秒数|operating time|time until shutdown / 端电压|terminal voltage / 耗尽|电量用完|depletion|empty / 保护线|欠压|cutoff|threshold / 关灯|停机|关机|switch off|shut down / 放电|安时|discharge
# Supplied counts and their denominators have independent roles.
sim-finite-source / (?:只算|只考虑|只分析).{0,14}(?:客户|机器|机构|实验室|用户|设备)(?:这|的)?时段|only .{0,20}(?:closed|internal) shift / 空闲|idle / 办完|完成后|结束后|after service|after completion / 再发|再提交|再次到达|another request|submit again / 稳态分布|平均时长|steady.state|mean time
ml-wavelet-network / 训练梯度|尺度导数|gradient\w*|training derivatives? / 尺度|scal\w*|dilation / 平移|translation|shift / 隐单元|隐层|hidden unit|neuron / cos\(|余弦|cosine / exp\(|指数|gaussian / 损失|loss
ml-bayesian-network / 仍独立|条件独立|remain independent|still independent|explaining away / 事前独立|原先独立|marginally independent|independent (?:prior|before) / 条件概率|given|conditional probabilit\w* / 二值|二元|binary / 看到|已知|observed|given / 概率.{0,6}更新|posterior|conditional on
sim-mdp / (?:best|optimal) state.dependent|最优.{0,8}状态.{0,6}决策 / discounted|折现|贴现 / probabilit\w*|transition|转移 / forever|indefinite|infinite|无限期 / value|total|累计|总收益 / state|状态
ctrl-local-menu / choosing separately|choose independently|separate choices|分别选择|逐个选择 / fixed state sequence|states? (?:are )?fixed|状态序列固定|给定状态 / independent\w* of|unaffected by|不依赖|不受影响 / no shared|without a shared|无共享|没有共享 / maximi\w*|minimi\w*|最大|最小
opt-milp / 线性约束|linear constraints? / binary|on.off|零一|启用变量 / once if|fixed cost|call.out|启动费|固定费用 / cannot both|互斥|不能同时 / minimi\w*|最低|最小
disc-dp / best net score|maximum cumulative score|最佳净收益|最大累计 / adjacent|consecutive|相邻 / changes?|switch|transition cost|handover|切换|交接 / as (?:a |the )?state|state variable|作为状态|当作状态 / stages?|periods?|阶段|各步
opt-abc / renew|abandon|re.?initiali\w*|重新初始化|放弃 / rival|other position|neighbou?r|邻居|另一位置 / difference|差值|差向量 / unassigned|onlooker|跟随|观察蜂 / failures?|no improvement|不改进|失败 / merit|fitness|适应度
eval-indicator-transforms / 同向|方向一致|benefit oriented|same direction / 两端|最大最小|extrem\w*|minimum / 线性|linear\w* / 目标点|理想值|ideal point|target value / 满分|full credit|score of one / 偏差|deviation|distance
opt-local-methods / 拟合点|插值点|trial point|interpolat\w* / 抛物线|parabol\w* / 局部寻优|局部最小|local (?:optimum|minimi\w*) / 区间|bracket|interval / 靠近|太靠|接近端点|close to|near (?:the )?end / 保护|保底|safeguard\w*
ml-preprocessing-validation / outrank\w*|fraction of pairs|胜过|排序胜率 / ties?|相同分数|打平 / half|一半|半分 / cross.class|nondefective|negative|异类|负例 / scores?|分数|得分 / chosen|randomly|随机
inverse-identifiability / trade off|two distinct fits|可行参数区间|不同参数组合 / fitted values?|equal predictions?|拟合值|预测值 / without changing|unchanged|identical|相同|保持不变 / feasible|distinct|admissible|可行|不同 / parameters?|参数
disc-community / split|partition|分群|划分 / internal edges|组内边|社群内连边 / expected|期望 / degree|degrees|节点度|度序列 / excess|超过|超出 / network|network sketch|图|网络
ml-cnn / feature map|trainable scalars?|特征图|可训练参数 / slides?|kernel|sliding|卷积核|滑动 / stride|步长 / weights?|权重 / bias|偏置 / padding|valid positions?|填充|有效位置
opt-protected-slots / largest guaranteed|guarantees? the largest|guaranteed number|最大保底|最多能保证 / exactly|恰好|正好 / after|before|预先|事后 / closures?|closes?|may (?:die|fail)|failure|关闭|失效 / no (?:swaps?|replacements?)|nothing can be swapped|backup disabled|不能替换|不可更换|停用替补 / eligible|distinct|different|合格|各不相同
opt-qp / 新增开销|新增成本|变动费用|incremental (?:cost|expense) / ²|平方|quadratic|squared / 连续|可取实数|可分|continuous|divisible / 启动费已付|已经启动|都已预热|already open|fixed charges paid / 最低|最少|minimi\w*|cheapest
disc-knapsack / 最高总分|最高分|maximum score|maximum reward / 剩余预算|剩余容量|remaining budget|remaining capacity / 每台|每个|each / 最多.{0,5}一次|至多一次|at most once / 不生产|仅展示|只考虑|display only|no production
ml-knn / closest|nearest|最近 / distance|距离 / (?:equal|same) weight|等权|相同权重 / local|局部 / two|three|four|指定个数|两个|三个 / readings?|neighbou?rs?|settings?|观测|读数|样本
ml-fuzzy-cmeans / shares?|membership\w*|隶属度|各自占比 / squared shares|squared memberships?|隶属度平方|权重平方 / squared .{0,16}distances?|距离平方 / cent(?:er|re)s?|中心 / summing to one|sum to 1|和为一|和为1 / move|pass|update|更新
ml-preprocessing-validation / 内层调参|inner tuning|inner folds / 外层留出|outer held.out|outer folds / 填补|插补|imput\w* / 编码|变换|encod\w*|transform\w* / 误差|权重|error|loss
opt-independent-check / 逐点遍历|逐一枚举|exhaust\w*|enumerate every / 有限范围|整数范围|finite (?:range|grid)|bounded integers / 可行组合数|可行解数量|number of feasible|count the feasible / 最高值|最低值|最优值|optimal value|maximum value / 不调用优化器|不用求解器|without a solver|no solver
eval-rank-sum-ratio / 名次之和|秩和|sum of ranks / 理论最大|maximum possible|theoretical maximum / 同档|并列|同名次|ties? / 平均名次|平均秩|average rank\w* / 比例|比值|ratio|fraction
# Separate the transformation to compute from other supplied transformations.
# Every line starts with the requested quantity and still needs independent inputs.
sig-wavelet-dwt / reconstruct\w*|recover\w*|energy (?:was )?(?:lost|retained)|重建|还原|损失.{0,8}能量 / consecutive|pairs?|pairwise|相邻|成对 / sums?|add\w*|求和|和量 / minus|differen\w*|相减|差值|差分 / discard\w*|zero\w*|retain\w*|保留|去掉|置零
sig-linear-filter / displayed? peak|dashboard readings|smoothed (?:values?|outputs?)|lag of the peak|第.{0,5}个显示|平滑后|输出峰值 / current (?:sample|reading|value)|当前.{0,5}(?:采样|读数|值) / preceding|previous|one before|前后|前一|上次 / half|quarter|times|weights?|一半|四分|权重 / raw|record|sequence|signal|样本|序列|原始
sig-dft-fft / dominant (?:frequency|oscillation)|positive frequenc\w*|peak amplitude|主频|哪一频率|频率分量|谱峰 / raw|samples?|readings?|observations?|信号|读数|采样 / Hz\b|per second|sampling (?:interval|rate)|赫兹|每秒|间隔 / peak|oscillat\w*|periodic|repeat\w*|振幅|幅值|周期|重复 / mean|constant (?:level|offset)|remove|subtract|直流|去均值|均值
sig-otsu / 界值|阈值|cut.point|best threshold / 两组|两类|分成|two (?:classes|groups)|split / 样本占比|比例|权重|share\w*|fractions?|proportions? / 均值差|均值之差|difference (?:of|between) .{0,7}means / 平方|平方差|squared|square / 非空|non.empty|positive size|每组至少
sig-gaussian-smoothing / corrected (?:reading|value)|smoothed (?:pixel|value)|weight of|校正.{0,8}(?:读数|像素)|平滑值 / pixels?|readings?|samples?|像素|采样 / weights?|average|权重|平均 / exp\(|指数|指数权 / spacings?|distance|neighbou?rs?|相邻|距离
ctrl-pid / what command|control action|controller output|control signal|求.{0,8}(?:指令|控制量)|调节量 / errors?|偏差|误差 / sum of|accumulated|integral|累加|累计|求和 / change in|difference|last reading|增量|本次与上次|相邻差 / current|present|当前|本次
ctrl-lqr-discrete / constant fraction|feedback (?:law|coefficient|gain)|control gain|first command|反馈系数|反馈增益|最优控制 / forever|infinite|indefinite|无穷|无限 / squared|quadratic|平方 / action|command|effort|input|control|控制|输入 / squared|quadratic|平方 / each tick|every tick|each step|next state|每步|每一拍|下一步|每次
opt-miqp / 分配|各装|费用.{0,10}最低|最便宜|cheapest|how much|allocation|allocate / 开机|启用|启动|投用|activate|open\w*|turn on / 闲置|不开|不用时|不启用|only (?:when|if)|fixed (?:charge|fee|cost)|once per / 平方|二次|squared|quadratic / 费用|收|金额|票价|成本|cost|charge|fee / 可按|拆分|小数|可分|吨数|连续|divisible|continuous|fractions?
opt-minimax-regret / 多损失|额外损失|最大遗憾|worst (?:extra|excess)|largest (?:extra|excess)|regret / 事后|知道.{0,8}才|hindsight|perfect information|had known / 最低|最小|最优|minimum|best / 方案|策略|options?|strateg\w* / 最多|最坏|最差|最高|worst|largest / 选出|定下|选定|choose|commit
opt-calibrated-box / largest possible|worst.case|worst .{0,18}cost|最大可能|最坏情况 / combination\w*|independent ranges?|joint bounds?|任意组合|同时取|矩形 / between|interval|at least|介于|下界|最低 / between|at most|interval|最高|上界 / cost|bill|total|price|exposure|总价|费用|成本
disc-knapsack / 装哪些|装车|挑哪|带走|选哪|最高.{0,4}(?:分|收益)|take along|which (?:items|pieces) / 重量|千克|质量|weigh\w* / 载重|限重|容量|capacity|weight limit / 不能拆|不可分|整件|不能分|whole|indivisible / 分钟|得分|增分|时长|价值|收益|score|points?|profits? / 合计|相加|最长|最多|最高|maximum|total
disc-mst / 最少.{0,6}(?:铺|连|修)|哪些.{0,7}(?:路段|连接|道路)|minimum .{0,14}(?:network|total length) / 双向|无向|undirected|bidirectional / 连在一起|接通|连成|互通|connect\w* / 铺一次|共用|只建一次|一次计费|each .{0,19}once|shared / 成本相同|千米|总成本|总长|公里|cost|length
disc-dijkstra / 用时最少|用时最短|最快|最短耗时|minimum travel time|fastest path / 入口|出发|起点|source|origin|entrance / 出口|目的地|终点|destination|exit / 单向|双向|有向|无向|one.way|undirected|directed / 分钟|行走时间|行程时间|minutes?|travel time / 独自|一个人|一名|一辆|single (?:person|vehicle|travell?er)
disc-matching / 最省|最低费用|配给谁|怎样分派|cheapest pairing|minimum fee / 每人|每位|each (?:worker|member|person) / 只接一|恰接一|只分一|只做一|one .{0,12}each|one per / 都有人|各一|全部任务|every (?:task|job)|must all / 报价|费用|耗材费|费用表|costs?|fees?
disc-time-expanded-flow / 最多.{0,12}(?:到|运|送)|最多几|maximum .{0,16}(?:arrive|deliver) / 第.{0,9}(?:天|日|时)|day \d|hour \d / 中转|转运|transship\w*|transfer / 过夜|留存|存放|hold\w*|store|overnight / 发车|能发|运力|限额|capacity|depart\w* / 结束前|截至|之前|按时|by (?:day|hour)|deadline
num-grid-interpolation / 求坐标|四个.{0,12}(?:权|占)|权重|interpolat\w*|value at / 四个角|四角|four corners? / 平行|方向|parallel|axes / 均匀变化|线性|linearly|affine / 温度|测量|读数|高度|temperature|height|readings?
inverse-nonlinear-calibration / \bfit\b|best.fit\w*|估计|标定|拟合 / unknown|common parameter|single .{0,14}by|待定|未知|同一参数 / squar\w*|平方 / errors?|discrepanc\w*|residual\w*|误差|偏差 / runs?|readings?|measur\w*|observ\w*|试验|读数|观测 / product|multiply|squared?|power|乘积|相乘|平方|幂
inverse-tikhonov / 最小|minimum|minimi[sz]\w* / 旧记录|原估计|参考值|prior estimate|reference values? / 读数|测量|观测|measurement|reading / 偏差|残差|discrepancy|residual / 平方|squared?|quadratic / 偏差平方|平方差|squared (?:deviation|difference)|quadratic penalty
inverse-identifiability / ever distinguish|which individual values|tell .{0,18}apart|分别辨认|能否区分|单独确定 / unknown|未定|未知 / gains?|parameters?|coefficients?|增益|系数|参数 / sum of|[a-z]\s*\+\s*[a-z]|总和|之和 / readings?|measurements?|observations?|commands?|读数|测量|观测|指令
inverse-vote-replay / would go|would (?:leave|lose)|would be (?:removed|eliminated)|改按.{0,8}(?:出局|淘汰)|改用.{0,8}(?:谁|排名) / complete|all .{0,12}votes|完整|所有选票 / share\w*|percent\w*|比例|占比 / ranks?|positions?|ordinal|名次|排名 / votes?|ballots?|audience|观众|投票 / instead|replay|averaged|改用|改按|替代
sim-markov / 长期.{0,8}(?:占比|比例|概率)|稳定.{0,8}占比|long.run (?:fraction|share|proportion) / 转|转移|change|transition / 只受|只看|仅依赖|取决|depends? only|only .{0,12}(?:current|present) / 概率|probabilit\w* / 持续|长期|永久|persist\w*|indefinite
ml-hmm / 中间概率|更新前|看到.{0,14}(?:概率|之前)|filtered (?:probability|state)|after observing / 独立|independent / 只能看|只能观测|读数|emission|sensor|only observe / 下一|次日|转移|transition|next / 给定|条件|given|conditional / 概率|probabilit\w*
ml-knn / 取.{0,9}(?:条|个|名)|应取|哪几条|which .{0,10}(?:records|neighbou?rs?) / 接近|离得近|近邻|nearest|closest / 差的绝对值|距离|绝对差|distance / 等权|均值|平均|equal weight|average / 新.{0,4}(?:人|对象|顾客|样本)|unseen|new (?:case|person|sample) / 概率|可能性|probabilit\w*
stat-risk-set / 仍.{0,13}(?:概率|比例)|继续.{0,10}(?:比例|概率)|survival (?:probability|fraction)|probability of remaining / 终止|退出|失效|event|exit / 失联|失访|失去跟踪|删失|censor\w*|lost to follow / 无关|独立|independent / 连乘|都视为|都永久|两种.{0,7}都算|product of|either .{0,13}counts / 开始时|在险|跟踪且|at risk|risk set
stat-correlation / 结果的正负|相关程度|乘积之和|correlation|corresponding products / 两个变量|配对|离差|paired|both variables / 平均值|均值|mean / 长度|范数|norm|length / 除以|之积|divid\w*|product
stat-panel-fixed-effects / fitted .{0,15}change|common (?:slope|change|response)|公共斜率|共同变化 / separate .{0,14}(?:baseline|level|intercept)|各自.{0,7}(?:基线|截距) / each|every|individual|各组|每个 / squared|平方 / discrepancies|discrepancy|errors?|loss|偏差|损失 / hours?|differences?|hours|时间|差值
stat-ks-test / largest absolute (?:gap|difference)|maximum .{0,10}difference|最大绝对差 / observed (?:fraction|proportion|cumulative)|经验分布|观察比例 / advertised|specified|theoretical|reference|给定|事先|理论 / jump\w*|two sides|both sides|跳跃|两侧 / distribution|distributed|uniformly|分布|均匀
stat-bootstrap / standard (?:error|deviation)|variance|标准误|标准差|方差 / with replacement|有放回 / draw\w*|resampl\w*|抽样|重抽 / averages?|means?|quantile\w*|均值|平均|分位 / repeated|ordered|studies|samples?|独立|多次
stat-mixed-effects / correlation|variance of|相关|方差 / random (?:offset|intercept|slope)|随机偏移|随机截距 / shar\w*|common|共同|共享 / variance|方差 / independent|independence|独立 / same|each|different|同一个|每组
stat-poisson / fit .{0,16}rate|expected count|probability of no|估计.{0,6}速率|期望次数|零次概率 / independent\w*|独立 / constant.rate|constant rate|恒定速率|强度不变 / variance equal|mean equals|方差等于|均值等于 / expected count|mean count|期望计数|均值 / hour\w*|minutes?|duration|exposure|小时|时长|分钟
stat-report-odds / 概率多大|误报概率|误判比例|chance .{0,13}false|probability .{0,15}incorrect / 已.{0,8}(?:圈出|报告|标记|报警)|given .{0,15}flagged|positive report / 不同|异源|false|different / 随机|random / 核实|核查|判明|verified|ground truth
sim-mm1 / waiting|time (?:in|at)|how many minutes|等多久|平均等待|停留时间 / single|only one|一位|一个 / unlimit\w*|infinite|unbounded|无限|足够大 / memoryless|exponential|无记忆|指数 / service|clerk|server|服务 / average|steady|stable|稳态|平均
sim-finite-source / fraction of time|long run|utili[zs]\w*|how many .{0,10}(?:waiting|average)|忙碌比例|平均排队 / each .{0,25}(?:fail|independent)|每台.{0,8}独立 / until (?:fixed|repaired)|not .{0,16}until|修好前 / exponential|memoryless|指数|无记忆 / repair|technician|维修 / owns|fixed (?:pool|number)|有限|总共
ts-ets / displayed levels?|updated level|that forecast|更新.{0,8}水平|指数平滑 / initial\w*|prior level|初始 / current|old level|previous|原水平|上期 / halfway|fraction|proportion|percent|一半|比例 / observed|newly|observation|观测|实际 / next|forecast|预测
ts-moving-average / tomorrow|next .{0,16}forecast|预测.{0,8}(?:明天|明日)|下期预测 / recent|completed|最近|已完成 / average|arithmetic mean|平均值|算术均值 / days?|nights?|hours?|weeks?|periods?|shifts?|小时|周|天|轮 / most recent|latest|last|最近|末|刚结束
ts-var / both forecasts|deviation\w* (?:one|two|next)|各自.{0,8}预测|偏差预测 / present|current|当前|当日 / deviation\w*|偏差 / expected (?:first|second)|conditional mean|条件均值 / first|second|次日|联合|两类 / innovation\w*|error\w*|扰动|新息
mech-discrete-logistic / fraction after|new fraction|positive (?:constant|fixed)|正不动点|迭代.{0,9}占比 / fraction|proportion|coverage|占比|比例 / times|product|乘以|乘积 / unoccupied|remaining|unfilled|未占|余下|剩余 / each .{0,10}(?:period|season|cycle)|每一代|每轮|每年
eval-rank-sum-ratio / ratings? result|unique winner|rank.sum|综合等级|并列第一 / lowest|smallest|末位|最小 / (?:middle|next|highest) (?:value|score)|中间值|最高值 / divide|fraction|除以 / total|sum|总和|合计 / columns?|indicators?|指标|列
sig-convex-hull / 凸包|周长|绳子|围成.{0,8}面积|perimeter|enclosed area / 拉紧|绷紧|包住|围住|taut|stretched tight / 点|坐标|位置|coordinates?|points? / 长度|多长|多少米|多大面积|length|area / 全部|所有|都包|all|every
# The response is a formula, a statistic, an action or a verification criterion.
ctrl-pid / follow|update|drive|tune|offset|maintain|跟随|跟踪|调节|消除|调整|更新 / error|deviation|tracking|误差|偏差 / integral|accumulat|running sum|累积|积分|累计 / derivative|rate term|slope|differen\w* term|微分|变化率|误差差分 / saturat|anti.windu|bounded|clipp|limit|controller|限幅|饱和|控制器
ctrl-arx-identification / identify|estimat|fit|response law|辨识|估计|拟合 / input|open.loop|voltage|command|setting|输入|电压|指令|开环 / current (?:value|output|reading)|previous|lagged|past output|上个时刻|上一|当前读数|过去输出|滞后 / next (?:output|sample|reading|value)|one.step|next tick|next state|下一拍|下一时刻|下一次读数|下步|下一点 / transitions?|residual|squared|measurements?|records?|samples?|转移|误差平方|样本|采样|记录
ctrl-lqr-discrete / (?:feedback|optimal|control) (?:gain|law|matrix|input)|closed.loop|command depend|input depend|feedback rule|反馈增益|闭环|状态反馈|反馈矩阵 / infinite|indefinite|forever|无限|无穷 / quadratic|squared|\^2|²|平方|二次 / action|input|command|control|voltage|操纵量|输入|指令|控制量|电压 / cost|penalty|total|discount|sum|损失|代价|成本|总.{0,4}分
ts-paired-lags / mean absolute error|absolute percentage error|compare .{0,20}errors?|MAE|MAPE|WAPE|绝对误差|误差率 / lag|previous|yesterday|days? back|ago|复制|昨天|昨日|上周|前一天|t\s*[−-]\s*\d|滞后 / released|publish|available|as.of|known at|发布|知晓|可见|到达日|公布 / both|common|intersection|paired|same (?:dates|days|targets)|两者|两法|共同|同一批|同时可|交集 / outcomes?|dates?|days?|periods?|targets?|真值|目标日|日期|日子|实际
ts-moving-average / (?:predict|forecast|projection|estimate)|预报|预测|预估|明天|下周 / equal (?:weight|share)|arithmetic mean|running average|simple mean|average of|等权|算术平均|简单平均|滚动平均 / latest|most recent|last|preceding|最近|前.{0,4}天|上.{0,4}期 / hours?|months?|days?|weeks?|periods?|小时|月|日|天|周|期
sig-chan-vese / contour|evolv|boundar|segment|inside and outside|轮廓|分割|边界 / means?|intensit|constant|均值|平均|灰度 / length|perimeter|curve|长度|周长|弧长 / inside|interior|outside|exterior|内外|内部|外部 / deviations?|squared|error|loss|variance|平方|误差|拟合
sig-linear-filter / gain|impulse response|filter outputs?|amplitude response|frequency response|滤波输出|幅值比|增益|频响 / current|present|latest|实时|当前|本次 / previous|preceding|delayed|past|last sample|前一|上期|滞后|延迟 / weight|coefficients?|weighted|response|half|权重|加权|一半|系数 / samples?|readings?|signal|sensor|采样|样本|序列|信号
sig-wavelet-dwt / bands?|energy|rebuild|reconstruct|detail|频带|能量|重建|细节 / adjacent|neighbou?ring|consecutive|pairwise|相邻|成对 / difference|subtract|differences|差值|相减|作差|减去 / sums?|add|addition|相加|求和|平均 / stages?|coarse|levels?|recur|resolution|多层|逐级|层|下一级|分辨率
num-finite-difference / how fast|instantaneous change|slope|rate of change|有多快|多快|变化速度|瞬时变化率|变化率|导数 / either side|nearest|neighbou?rs|left and right|both sides|左右各|两侧|前后各|最近的 / step|spac\w*|interval|refin|步长|间隔|间距|加密 / records?|observations?|readings?|samples?|table|列出|记录|采样|数据|读数|测量
num-grid-interpolation / how to estimate|fill|missing value|lookup|补多少|插值|行列权重|内插|估多少 / coordinate|axis|axes|坐标|方向 / fixed|hold|constant|固定|不变 / linear|affine|straight|线性|直线 / rows?|columns?|tabulated|rectangle|单元|矩形|表格|做行|列
num-piecewise-linear / interpolate|between readings|intermediate value|lookup|查表|中间值|插值|线性内插 / adjacent|two nearest|nearest two|neighbou?ring|相邻|邻近|紧邻|夹住 / segment|join|straight|connect|linear|连线|折线|直线|线性|只连 / table|records?|readings?|points?|knots?|标定|数据点|记录|量程|刻度
num-laplace / [xyz]\([sp]\)|transform domain|frequency.domain solution|变换域|s域|象函数 / time.domain|inverse|causal|delayed|time (?:solution|expression|response)|时域|反演|逆变换|因果|延迟 / initial|zero state|t\s*=\s*0|初始|初值|初态 / derivative|differential|velocity|[xyz][′″'"]|微分|导数|速度|加速度
num-newton-interpolation / append|additional|adding|incremental|add .{0,12}point|追加|增添|陆续|新增|逐个加 / product|factor|divided difference|乘积|乘积项|因子|差商 / coefficients?|keep .{0,10}unchanged|preserve|系数|不改|保持原 / polynomial|interpolant|exact fit|多项式|插值|精确过
inverse-tsvd / drop|discard|truncate|keep only|recover|舍弃|丢弃|截去|截断|保留 / singular|奇异 / modes?|values?|directions?|vectors?|方向|向量|模式|分量 / invert|solve|matrix|gain|reconstruct|信号|矩阵|反演|还原|恢复
inverse-identifiability / identifiab|separate .{0,18}from|distinguish|uniquely|是否唯一|唯一确定|分清|能否区分|单独确定 / same (?:experiment|measurement|value|data|input|setting|observation)|repeat|unchanged|identical|重复|同一|相同|多次 / parameter|coefficient|constant|tradeoff|unknown|参数|系数|未知量|常数 / replicat|accuracy|exact|noise|precision|实验|重复|精度|准确|无噪声
disc-floyd / all.pairs|matrix of .{0,12}(?:cost|distances?)|each .{0,14}to (?:every|each)|every .{0,16}to every|各对|任意两点|所有点对|全对 / shortest|lowest cost|minimum (?:cost|length)|最短|最少费用|最小开销 / intermediate|through|via|中间点|中继|经由|转接|中转 / paths?|links?|lengths?|roads?|distances?|图|路径|路段|距离|连线
disc-dp / (?:minimum|optimal) remaining|backwards?|policy table|cost.to.go|剩余成本|倒推|逆推|最省的后续 / stock|inventory|on.hand|reserve|结余|余量|库存|储量 / daily|morning|week|each day|each period|按天|每天|逐期|每期|各期|每日 / demand|replenish|order|arrival|需求|订货|到货|补货 / initial|finish|terminal|final|empty|初始|期末|清空|最终
disc-mincost-flow / invoice|least expensive|lowest (?:charge|cost)|cheapest|minimi\w* .{0,12}cost|(?:费用|总.{0,4}费|成本).{0,5}(?:最低|最小|最少) / arc|links?|arrows?|route|paths?|edges?|→|方向|单向|线路|各段|道路 / charge per|cost per|price per|unit cost|每吨运费|单位运费|每件费用|每.{1,3}成本 / limit|capacity|capacit|maximum|上限|每天能过|最多|容量|运力|限额 / exactly|order|demand|promised|require|需求|恰好|必须送|确定的量|指定数量
eval-pca / (?:smallest|number of|minimum).{0,20}(?:axes|dimensions?|components?)|coordinates?|最少.{0,7}(?:维|成分)|降维|主轴 / variance|variation|方差|变异 / orthogonal|uncorrelated|正交|不相关 / standardi[sz]|cent(?:er|re)|covariance|correlation|标准化|中心化|协方差|相关矩阵 / retain|explain|account|preserv|保留|保住|解释
eval-fuzzy-relation-closure / all pairs|any number|ordered pairs?|transitive|有序.{0,5}对|任意次数?|所有.{0,5}对|传递闭包 / weakest|minimum|min of|smallest|最弱|最小值|最低值|取小 / best|max of|highest|greatest|maximum|最好|最大|取大|最高 / links?|paths?|degree|confidence|relation|程度|关系|接力|路径|链路|可信度
ml-gaussian-process / uncertainty|posterior|predictive|predict|预测|后验|不确定 / jointly gaussian|finite set|gaussian field|covariance function|kernel function|联合高斯|有限维|协方差函数|高斯过程 / covariance|kernel|covariogram|协方差|核函数 / latent|response|function|surface|curve|潜在|响应|曲线|曲面|函数 / noise|measurements?|readings?|误差|噪声|观测
ml-kmeans / (?:total|sum of).{0,20}squared distance|within.group|cluster assignments?|inertia|组内平方和|平方距离|分组|簇内 / nearer|closest|closer|nearest|最近|更近|最小距离 / means?|average|centroid|均值|中心|平均 / assign|repeat|until|iteration|分配|交替|收敛|迭代
stat-anova / overall test|all (?:the )?same|equality .{0,12}means|between .{0,18}within|总体检验|组间.{0,10}组内|均值相同 / groups?|treatments?|methods?|samples?|组|方法|样本 / independent|randomly assigned|独立|随机分配 / common variance|equal variance|homoscedastic|同方差|方差相同|等方差 / means?|均值|平均值
stat-mixed-effects / predict|fit|estimate|blup|方差分量|预测|估计|拟合 / intercept|截距 / slopes?|斜率 / covariance|correlat|joint|bivariate|协方差|相关|联合 / vary|different|random|drawn|groups?|subset|normal distribution|不同|随机|各组
sim-finite-source / average|long run|how many|busy|utili[sz]ation|throughput|queue length|平均|利用率|完成几|忙碌|排队长度 / each .{0,12}(?:work|operat|call)|before needing|source|machine|unit|设备|每.{1,5}等|机器|每台 / cannot .{0,15}again|only .{0,14}after|while waiting|out of use|must wait|一单.{0,12}后|完成.{0,10}才|修好.{0,10}再|等.{0,8}后|故障.{0,6}停 / exponential|memoryless|指数分布|指数时长 / technician|repair|servers?|service|adjustment|维修|修理|服务|排队|等候
game-nash / stable|no incentive|deviat|best.respon|equilibrium|unilateral|均衡|稳定|单方改变|最优回应 / simultaneously|before .{0,18}sees|sealed|without knowing|同时|不知道对方|密封|不能观察 / choices?|actions?|strategies|策略|选择|行动 / payoffs?|margins?|profits?|gains?|revenues?|得分|利润|收益|报酬
# Constraints, projection targets and tests that do not request a point forecast.
sim-finite-source / average|utilization|throughput|busy|平均|长期|都忙|有几个|完成几 / source|each|wait|依次使用|每位|每个|内部|周转|总共 / not .{0,12}again|only after|before .{0,14}again|wait until|才再次|才隔|不会再|等.{0,9}后|每次只|完成后|回来 / exponential|memoryless|指数分布|独立指数|无记忆 / service|repair|workers?|technician|排队|等候|辅导|队伍|处理|服务|求助
sim-finite-capacity / blocking|reject|lost|loss|admission|turned away|退回|拒绝|损失率|拒入|被拒|流失 / full|only .{0,10}places|capacity|只能放|满了|满员|容量|最多容 / service|servers?|queue|wait\w*|counter|并行|服务|等候|排队 / exponential|poisson|memoryless|独立指数|泊松|指数分布|无记忆 / outside|external|arrivals?|input|外单|外部|随机送来|到达
disc-time-expanded-flow / by .{0,16}(?:deadline|end|close)|before .{0,9}(?:deadline|closing)|截止|最晚|关门前|期限内 / arrivals?|travel (?:time|hours?)|durations?|transit|到达|时延|在途|历时|路上|耗时 / every hour|each hour|each .{0,10}(?:slot|day|hour)|every .{0,10}hour|per .{0,10}(?:slot|hour)|每时段|每小时|各小时|每班|每期 / capacity|limit|can carry|at most|容量|最多|运力|限额 / transfer|routes?|links?|transport|dispatch|转运|连线|运输|线路|中转
disc-dp / best sequence|optimal strategy|most profit|best schedule|total return|各阶段|最优.{0,6}序列|最大总收益 / once|twice|at most|at least|每次|必须.{0,4}一次|至多|至少 / initial|previous|next|between|change|switch|初始|切换|上次 / break|stage|week|period|per day|time step|阶段|时段|轮次|逐日 / cost|charge|penalty|earns?|payoff|profit|收益|扣分|奖励|代价
disc-dijkstra / minimum .{0,9}(?:length|distance)|shortest|least travel|最短|最少走|至少.{0,3}米|距离最小 / (?:from|out of) (?:the|node|vertex|point|one)|origin|entrance|入口|起点|出发|从.{0,5}站|从.{0,6}点 / to each|all other|every other|all remaining|各点|其他|其余|所有.{0,5}距离|分别 / roads?|metres?|links?|edges?|双向|单向|道路|通道|路径|连线|边长
disc-community / group\w*|clusters?|communities|circles|划分|社群|群组|分组 / \blinks?|\bedges?|\bnetwork|\bgraph\b|collaboration|undirected|邻接|网络|连边|合作|节点 / expected|random|permut|rewir|rematch|null model|随机|期望|基准图 / degree|strength|proportion|weight|counts?|度数|加权度|次数|权重
disc-knapsack / select|pick|subset|choose|take which|怎么选|挑选|选哪|挑哪 / whole|boxed|one of each|only one|indivisib|unsplit|唯一|各一个|不可分|一件|完整 / budget|shelf|room|space|time limit|weight limit|capacity|空间|货架|预算|限重|容量|额度 / largest|biggest|maximi|total (?:profit|value|return|reward)|最大|最多|最高 / values?|sales|earnings|profits?|benefits?|returns?|收益|收入|总分|销售
opt-milp / (?:which|choose|decide).{0,28}open|whether to activate|启用哪些|决定.{0,10}开|开哪些 / cost|charge|price|fee|费用|价格|开支 / divisible|continuous|hours?|quantities|amounts?|小数|分配量|连续 / at most|capacity|limit|at least|up to|至少|上限|最多|不超过 / contracts?|sites?|units?|binary|activate|opening|开关|开通|启用|开机|合同
opt-milp / cheapest|minimi\w* .{0,16}cost|minimum cost|最少花费|费用最低|最省|总价最小 / packs?|whole|indivisible|lots?|batches|整包|整件|批次|整数 / must|constraint|at least|minimum order|if we|一旦|必须|至少|若.{0,5}则 / total|no more than|storage|up to|at most|capacity|总共|最多|仓储|容量 / costs?|supplies|units?|price|单价|费用|所需
opt-minimax-regret / (?:largest|biggest|greatest|maximum|worst).{0,28}(?:gap|difference|shortfall|regret|loss)|最大.{0,9}(?:差距|遗憾|后悔|落差|损失)|最坏.{0,7}差 / best .{0,10}(?:available|choice|possible|payoff|option|action)|in hindsight|perfect knowledge|best in|最优|最佳|事后|后见 / which|select|choose|commit|decision|选哪|决定|选择|确定 / each|every|scenario|state|condition|各情景|每种|各状态|每个
num-linear-systems / recover|solve|determine|infer|estimate|求解|反求|解出|恢复 / matrix|rows?|columns?|linear equations?|矩阵|列向量|各行|方程组 / squared|sum of squares|least.squares|residual|最小二乘|残差|平方和 / unique|rank|unexplained|inconsistent|exactly solved|相容|秩|唯一|无解 / readings?|measurements?|right.hand|linear|读数|右端|观测|测量
num-newton-root / current guess|each guess|next guess|iterate|iterat\w* step|下一轮|迭代|下一个猜测|逐次更新 / derivative|tangent|slope|导数|切线|斜率 / starts?|starting|initial|first guess|初值|开始|初始|起点 / tolerance|residual|below|within|error|stop\w*|阈值|误差|容差|停机|停止|收敛
num-eigen / preserve.{0,10}shape|mode shapes?|retain .{0,7}shape|始终保持|保持形状|形状不变|特征方向 / factor|multipl\w*|amplif|decay|衰减|倍数|每步比例 / linear|matrix|vectors?|coupl\w*|矩阵|向量|耦合|乘上 / initial|next|iterate|repeated|起始|初始|每帧|迭代|每次
num-grid-interpolation / estimate|fill in|missing|interpolat|应补|补多少|插值|给出 / two directions|each axis|both axes|两个方向|双向|两方向|横纵 / proportional|distance|intermediate|按距离|比例|过渡 / rows?|columns?|tables?|grid|两行|几行|两列|表里|对照表|格网 / adjacent|neighbou?r|nearby|相邻|最近|周围
num-piecewise-linear / (?:what|which|find|estimate|give|lookup).{0,22}(?:value|height|readings?|marks?|temperature)|查表|插值|高度是多少 / straight|linear|line segment|直线|折线|线性 / consecutive|successive|adjacent|neighbou?r|每段|相邻|最近 / outside|range|domain|beyond|extrapolate|范围外|超出|区间外|量程
ts-adf-ljungbox / joint (?:check|test)|portmanteau|white noise|联合检验|白噪声 / residuals?|innovations?|误差项|残差 / autocorrelat|correlations?|自相关|相关性 / lagged changes|unit root|trend|integration order|drift|单位根|趋势|差分 / lags?|degrees of freedom|reference distribution|滞后|自由度|临界值
ts-sarima / forecast|predict|rolling|project|预报|预测|滚动 / seasonal|cycle|season|yearly|季节|周期 / lagged|previous|lags|滞后|前期 / errors?|innovations?|residuals?|误差|新息|残差 / week|daily|months?|quarters?|weekly|按周|周|月|天|季
ts-cointegration / test|critical value|evidence|threshold|检验|判断依据|检验门槛 / equilibrium|long.run|long.term|长期|均衡 / stable|stationary|稳定|平稳 / residual|deviation|combination|difference|偏离|差值|误差|关系|残差 / changes|difference|increments|变化量|差分|变化|涨跌
ts-vecm / predict|forecast|two.step|预报|预测|递推式 / correction|deviation|imbalance|偏差|偏离|误差修正|均衡误差 / long.run|long.term|equilibrium|长期|协整|均衡 / changes|differences|increments|差分|变化|增量|涨跌 / both|two series|bivariate|two variables|两边|两列|各自|两个变量
ml-probability-calibration / convert|turn|transform|probabilit|映射|概率|校准|转换 / scores?|scoring|分数|打分|得分|评分 / held.out|batch|unseen|test data|labels?|样本|批|留出|标签 / order\w*|increas\w*|monoton\w*|reliab\w*|不颠倒|保序|可信|单调|递增|非降
ml-dbscan / cluster|group\w*|分组|分群|聚类|划分 / core|density|dense|neighbou?r|radius|密度|密集|够密|邻域|半径 / isolated|border|outlier|noise|杂点|孤立|边界|边缘|离群 / point|coordinates?|locations?|点|坐标|位置 / minimum|at least|contains?|within|至少|包含|不小于|含自身
stat-ks-test / largest difference|supremum|maximum deviation|最远|最大距离|最大差|偏得最 / cumulative|proportion|cdf|累计|累积|经验分布 / pre.specified|prior|uniform distribution|theoretical|均匀|事先|预先|目标分布|理论分布 / continuous|independent|sample|独立|连续|随机样本 / test|significance|critical|level|水平|判断|检验
stat-pls / predict|supervis|prediction|预测|降维 / components?|summaries|projection|directions?|scores?|成分|投影|方向|压缩|潜变量 / outcomes?|response|targets?|响应|结果|目标|因变量 / co.vary|covariance|cross.covariance|协方差|共同变化|协同变化 / correlated|linear|channels?|features?|线性|光谱|多列|特征
ctrl-pid / tun\w*|controls?|tracking|controller|调节|整定|控制 / error|reference|target|跟踪|误差|目标 / accumulat|integral|running sum|summed|累积|累计|积分 / derivative|rate of change|slope|微分|变化率 / clipp|saturat|limit|winding|noise|饱和|限幅|噪声
ctrl-lqr-discrete / fixed .{0,7}(?:feedback|gain)|反馈系数|固定增益|闭环反馈 / long.term|infinite|forever|长期|无限|无穷 / squared|quadratic|²|平方|二次 / voltage|input|control|输入|电压|控制量 / sum|total|cost|penalty|累加|累计|总损失|代价
# Baseline reuse, separated stages and output-level discriminators.
ts-ets / update|forecast|predict|state update|更新|预报|预测 / level|base value|水平|基值 / trend|slope|daily increment|趋势|增量|斜率 / season|weekly|weekday|periodic|季节|星期|周期 / error|innovation|difference|correction|差额|修正|误差|实际减|新息
ts-seasonal-naive / (?:repeat|copy|reuse).{0,23}(?:last|week|year|month|season)|照搬|原样重复|直接重复|照抄|复制 / same .{0,9}(?:weekday|month|season|hour)|day of the week|同星期|同一月份|上一个周期|上周同 / baseline|forecast|compar|future|following|next|基准|预测|对照|之后|未来|从.{0,8}开始 / days?|weeks?|years?|hours?|天|日|周|年|小时
ts-paired-lags / MAE|WAPE|absolute error|误差率|平均绝对误差 / previous|yesterday|days? ago|lagged|昨天|前一天|上周|过去|前.{0,4}天 / known|published|available|released|delay|发布|延迟|公布|能看到|可用 / both|common|matched|intersection|两种都|共同|都能报|同一批|交集 / outcomes?|realized|actuals?|observed|真值|实际|销量|收盘|缺报
stat-episode-recall / recall|hit rate|two denominators|命中率|覆盖率|命中比例|两种.{0,5}比例 / event|peaks?|onset|episode|事件|峰值|全部峰|首场|首次出现 / earliest|first|only one|deduplicat|no double|第一个|只认|不重复|最多计|同一场 / possible|opportunit|eligible|allowed|有机会|可能预告|可发时|允许时 / alarms?|warnings?|alerts?|signals?|提示|报警|预告|预警
stat-spatial-lag / feedback|spillover|spatial multiplier|indirect effect|同时关系|间接作用|相互反馈|传到邻区|溢出 / adjacent|adjacency|neighbou?r|contiguous|接壤|邻近|邻区|相邻 / average|weighted|row.normal|均值|等权|平均|加权 / self|diagonal|own region|row sums?|自身|归一|标准化|对角
stat-risk-set / fail\w*.free|not yet failed|survival|无故障|仍未|还没|没有发生|仍然正常 / follow.up|censor|last seen|followed until|结束跟踪|随访结束|跟踪结束|失访|删失|观察终止 / independen|unrelated|独立|无关 / first|duration|times?|months?|age|首次|时间|月龄|每次|个月
sig-hilbert-analytic / phase|instantaneous frequency|相位|瞬时频率|局部频率|转速频率 / quadrature|quarter cycle|analytic signal|complex (?:path|trajectory)|解析信号|相差.{0,6}周期|复轨迹|正交分量 / envelope|amplitude|包络|幅值 / narrow.?band|one component|mono.component|窄带|单分量
sim-mm1 / long.run|steady.state|mean wait|mean time|waiting time|平均时间|长期|平均等待|稳态 / single|one (?:server|attendant|counter|clerk|desk)|一台|单台|一个窗口|一名 / exponential|memoryless|指数|无记忆 / no limit|room for everyone|unlimited|infinite|unbounded|无限|不限|都能等 / constant rate|renewal stream|interarrival|poisson|arrival rate|间隔|到达率|泊松|恒定强度
sim-finite-capacity / turn\w* away|refused|turned back|loss|cannot enter|进不来|进不了|拒入|退回|挡在|拒绝|无法进入 / system .{0,10}holds|including service|spaces?|一共|容纳|只能放|含正在 / arrive|incoming|external|outside|客流|外面|来客|到达|订单 / independent|memoryless|exponential|poisson|独立|无记忆|指数|泊松 / full|no space|walk away|sends? back|returns?|满了|直接走|离开|满员
sim-finite-source / fraction|utili[sz]ation|rate|arrival|average|steady|equilibrium|平均|利用率|到达率 / cannot .{0,19}(?:another|again)|before .{0,12}again|must finish|only when free|有限来源|未完成.{0,10}不能|完成.{0,7}才|忙时不 / works?|request|operates?|working|machine|devices?|维修|工作|运行|服务 / memoryless|exponential|无记忆|指数 / service|repair|customer|operator|server|attendant|等待|处理|服务|维修
sim-importance / sampling (?:error|variance)|unbiased|variance reduction|likelihood ratio|抽样方差|抽样误差|无偏|似然比 / instead|change|another law|proposal|draw from|改用|另一分布|换成|偏移 / (?:ordinary|rare|almost never|extreme|unlikely|tails?)|很少|稀有|几乎不|小概率|尾部 / draws?|simulat|sampling|独立样本|模拟|抽样|抽取|采样 / probability|probabilit|P\(|estimat|期望|概率|估计
sim-merge-queue / throughput|backlog|remaining|completed|left over|积压|余量|完成量|队列 / entrance|merge|split|junction|入口|汇流|分流|支线 / ratio|proportion|fixed fraction|比例|占比|固定分配 / storage|spaces?|buffer|store|容量|存储|最多存|留在|缓冲 / limit|cannot accept|blocking|restrict|bounded|上限|接不下|受阻|最多
disc-delivery-cut / impossible|fraction|limiting|greatest common|shortfall|infeasible|最大损耗|不可行|最高比例|承受|临界 / (?:reject|lost|damaged|loss|discard)|拒收|损耗|损失|破损 / supply|supplies|suppliers?|depots?|sources|供给|供应|仓库|产地 / direct|no (?:transfer|relay)|直送|不经中转|直达 / require|needs?|demand|usable|需求|到货|合格
disc-knapsack / subset|which .{0,10}(?:select|take)|choose|最优子集|挑选|哪几件 / one.off|at most once|each once|indivisible|unsplit|unique|最多一次|一件|不可分|不能拆 / minutes?|hours?|capacity|budget|length limit|space|分钟|小时|预算|容量|时间上限 / score|profit|gain|value|reward|得分|收益|评价值|价值 / highest|best|maximi|largest|最多|最高|最大
num-newton-interpolation / new (?:sample|point|reading)|appen\w*|add (?:a |one )?(?:sample|point)|add.{0,24}point|extend|新点|样本加入|增加一点|追加 / coefficients?|weights?|old term|已有系数|旧系数|原系数|原来的项|原有系数 / product|basis|times|factor|divided|乘积|因子|差商|基函数 / keep|without chang|remain|preserv|unchanged|不变|不改|保留|沿用
num-lagrange / evaluat|interpolat|predict|recover|what value|计算|插值|求值 / polynomial|quadratic|cubic|interpolant|多项式|二次|三次 / basis|weight|factor|term|函数基|基函数|权重|因子 / (?:equal to|value|equals?|takes) (?:one|1)|为一|等于一|等于1|取1 / zero|equals? 0|为零|等于零|等于0|取0
num-piecewise-linear / interpolat|what .{0,13}(?:value|flow|height|level|pressure|rate)|应显示|插值|显示值 / either side|two nearest|between|neighbou?r|两侧|相邻|之间 / linear|straight|constant rate of change|等速|直线|线性|恒定变化 / extrapolat|outside|range|out of bounds|外推|超出|量程 / readings?|samples?|times?|points?|时刻|秒|读数|节点
num-grid-interpolation / how much|find|estimate|predict|补多少|估多少|是多少|多少 / direction|both|coordinate|分别|沿|任一|固定 / straight|linear|直线|线性|一次 / (?:along|each|two .{0,12}axes)|两方向|两个方向|分别按|转速|压力|坐标|温度 / (?:grid|axis|setting|angle|temperature)|转速|温区|表内|工况|横坐标|纵坐标|湿度|流速
num-linear-systems / solve|estimate|recover|determine|估计|求解|恢复 / nominal outputs?|columns?|matrix|linear equations?|线性方程|矩阵|列向量 / squared|least.squares|residuals?|平方|残差|最小二乘 / error|noise|uncertainty|discrepanc|噪声|误差|精度 / condition\w*|unique|rank|dependen\w*|full column|条件数|唯一|秩
opt-lp / minimize cost|minimum cost|lowest cost|cheapest|least.cost|最便宜|最省钱|费用最低|成本最小 / real mass|divisib\w*|continuous\w*|any fraction|decimal|小数|连续|任意比例|可分割 / per (?:kg|ton|unit|kilogram|litre|hour)|unit price|每.{1,4}(?:价格|成本|费用|元)|单价 / mixture|fraction|average|quality|concentration|blend|配比|混纺|含量|加权|混合 / at most|at least|no more|range|through|总量|至多|至少|最多|范围
opt-milp / cheapest|least.cost|minimum (?:total )?cost|minimi\w* .{0,10}cost|最便宜|总费用最低|最省钱 / sealed|integer|whole|packs?|batch size|成箱|整件|整包|批量|整数 / fixed|single|activation|one.time|flat|start.up|固定|一次性|启用 / fee|charge|costs?|开支|开机费|运费|费用 / \bif\b|only when|trigger|regardless|触发|一旦|只要|无论
opt-miqp / (?:which|whether|should).{0,36}(?:open|book|activate|turn on)|minimi\w*.{0,15}(?:cost|invoice|bill)|开哪|开几个|选择.{0,8}启用 / ²|squared|square coefficient|square of|quadratic|平方|二次 / starting|activate|booking charge|setup fee|fixed fee|opening|启用费|启动费|开机费|opening fee / continuous\w*|divisible|split|divid\w*|可分|小数|连续 / capacities|capacity|supply|up to|limit|最多|上限|产能
opt-robust / guarantee\w*|feasib\w*|fits?|constraint|requirement|保证|可行|约束 / every (?:allowed|possible|admissible)|all .{0,18}(?:realizations?|uncertainties|scenarios)|任意允许|所有情景|所有可能 / uncertainty|combination|set of|不确定|组合|集合 / profit|cost|objective|return|commitment|收益|利润|最小成本|目标 / no probabilit\w*|unknown .{0,7}probabilit|not random|没有概率|无概率|频率未知
mech-discrete-logistic / stability|stable|steady|fixed point|come back|回到|收敛|平衡|不动点|稳定 / updat\w*|once per|per frame|every week|replaces?|next tick|下一期|下一帧|更新|每周 / fraction|share|proportion|比例|占比|份额 / 1\s*[−-]\s*x|unlit|unoccupied|remaining fraction|剩余|未占|未亮|未覆盖
mech-ode-ivp / first .{0,20}(?:stop|reversal|turn|extremum|cross|peak)|首个|首次|第一次 / angular acceleration|rate of change|differential equation|evolv\w*|[θφxyz]″|加速度|微分方程|角加速度 / initial|starts? at|starting|begins|t\s*=\s*0|初态|初值|开始 / trajectories|trajectory|step|numerically|tolerances?|integration|步长|收敛|容差|积分|轨迹
ctrl-state-space / exact (?:map|sample|step|transition)|discrete (?:law|update)|精确递推|单步关系|精确离散 / held|constant|fixed .{0,8}interval|每拍|周期内不变|恒定 / drive|voltage|command|input|输入|电压|驱动 / reveal|observe|recover|infer|reconstruct|可恢复|还原|可观测 / initial|start|first|初值|初始|初态
# Cross-checks for response mapping, inverse penalties and graph objectives.
inverse-tikhonov / recover|reconstruct|invert|fit|estimate|restore|反求|反演|重建|估计|恢复 / penalties|penalty|trade.off|tradeoff|prior distribution|regulari[zs]|shrink|惩罚|正则|权衡|惩戒 / smooth|adjacent|neighbou?rs|departure|differences|reference|差分|平滑|相邻|参考|偏离 / matrix|observations?|measurements?|readings?|blur|design|数据|测量|读数|观测|矩阵 / squared|square|quadratic|sum of squares|平方|二次
inverse-nonlinear-calibration / tune|estimate|fit|identify|calibrat\w*|调参|标定|估计|拟合 / exponential|exp\(|power law|sin\(|cos\(|nonlinear|指数|正弦|幂次|非线性 / unknown|constants?|parameters?|coefficients?|between|范围|界内|上下界|未知|参数 / error|noise|measured|measurements?|readings?|observations?|误差|观测|读数|实测|噪声 / held.out|last|reserve|test|independent|uncertainty|check|validate|留出|最后|验证|独立|误差
sim-markov / long.run|in the limit|stationary share|steady.state|长期比例|稳态概率|长期占比|长期分布 / next (?:step|week|day|round|month|period)|transition|下周|下期|下一步|明天|转移 / states?|only .{0,32}(?:matters|counts)|given (?:the )?current|memoryless|状态|只取决|只和.{0,6}有关 / probability|chance|likely|概率|可能性 / starts?|starting|initial|begins|current|起始|初始|当前
disc-matching / total (?:score|cost|value)|accuracy|总分|总费用|总收益|匹配价值 / different|distinct|one.each|各配|各分|一对一|每人.{0,8}一 / cannot|not allowed|forbidden|prohibited|禁配|不可搭|不可分给|禁止配|禁用 / weights?|cost|scores?|suitab|适配|匹配分|得分|评价分 / (?:how|which|choose|assign|match)|怎样|怎么|如何|分给谁|最优
disc-mincost-flow / fewest .{0,18}(?:dollars|cents|pounds)|least.cost|lowest (?:fee|cost)|minimize .{0,12}cost|最低.{0,5}(?:费用|成本|运费)|总运费 / exactly|fixed .{0,12}amount|requires?|must .{0,18}deliver|要发出|指定|需求|各.{0,5}收|发出|分别要收 / one.way|directed|transship|intermediate|转接|中转|转运|可直送|单向 / limit|capacit|上限|容量|运力 / fee|charge|dollars? per|per (?:item|unit|case|ton|tray)|cents per|每.{1,5}费用|单价|收费|单位成本
disc-flow / how many .{0,20}(?:reach|arrive|send)|greatest amount|maximum .{0,12}flow|最多.{0,9}(?:送达|运到|到达)|最高通过量 / one.way|directed|intermediate|transit|arcs?|connections?|连接|中转|有向|单向 / capacity|capacities|limits?|upper bound|上限|容量|最多 / covered|ignored|not .{0,8}cost|free|unlimited|忽略费用|费用另计|费用不限|不计费用
disc-dijkstra / minimum distance|shortest|least distance|最少要走|最短距离|最小路程|最短路线 / paths?|roads?|links?|lines?|lengths?|路段|线路|长度|道路|路线 / distances?|units?|meters?|metres?|公里|单位米|距离|千米 / remaining|all other|each|every|其余|各点|各站 / first step|direction|recover|next hop|predecessor|回溯|走法|下一步|第一步|回查|方案
disc-knapsack / which|choose|best subset|pick|怎么选|挑哪|选哪|选择|选取 / once|one per|at most one|indivisible|一次|整件|各一|各至多 / capacity|time|space|hours?|minutes?|预算|时长|分钟|限额 / benefits?|visitors?|profits?|viewers?|reward|分数|收益|总观众|报酬|总价值 / total|sum|independent|complete|as a whole|盒|完整|总计|观众数|互不重叠|总和
opt-miqp / pick .{0,12}(?:site|units?|machines?|facilities)|which .{0,16}(?:activate|on|open)|lowest total bill|决定开|开哪|哪些.{0,8}启用|最低.{0,5}成本 / ²|squared|quadratic|平方|二次 / turn on|setup cost|activation|booking|each site|fixed (?:fee|charge)|启用后|启动费|不用就|开启|开机|固定费用 / (?:fractions?|divisib|continuous|splittable)|可分|小数|连续|不取整|别取整 / limits?|capacity|up to|capacities|最大|至多|上限|最多
sig-hilbert-analytic / instantaneous frequency|unwrapped phase|瞬时频率|连续相位 / phase|angular velocity|相位|角速度 / amplitude|envelope|包络|振幅 / narrow.?band|one component|monocompon|窄带|单分量 / unreliable|low amplitude|near zero|低于|接近零|留空|首尾|不确定
sig-morphology / remove|eliminate|restore|recover|去除|去掉|消除|恢复 / pixels?|mask|binary|foreground|像素|掩膜|二值|黑白 / structuring|square|disk|kernel|element|block|方块|圆盘|结构元|模板 / isolated|cannot contain|specks?|outside|boundary|opening|噪点|黑点|边缘|轮廓|图外|容不下
num-newton-root / local slope|exact slope|derivative|tangent|局部斜率|切线|导数 / starting at|first guess|initial|iteration|初始|起点|初值|起算 / residual|absolute error|tolerance|target value|残差|容忍|容差|误差 / steps?|guesses|updates?|iterations?|迭代|步内|步数|次数
num-lagrange / (?:generate|evaluate|find|compute|build).{0,20}(?:expression|value|polynomial|formula)|求.{0,6}(?:值|多项式)|计算|给出插值 / single polynomial|one polynomial|一条多项式|同一多项式 / degree|次数|三次|二次 / reproduce\w* exactly|interpolat\w*|exact fit|through all|通过全部|精确通过|恰好经过 / readings?|points?|settings?|measurements?|bench|读数|各点|已知|给定
num-spline / coefficients?|interpolat|smooth (?:curve|height|path)|系数|插值|平滑曲线 / derivative|curvature|slope|导数|斜率|曲率 / join|match|continuous|connect|连续|相接|匹配 / intervals?|segments?|pieces|pieces?|分段|每段|区间 / cubic|degree.{0,15}three|third degree|三次|三阶
ctrl-state-space / recursive|recurrence|sampled model|discrete update|递推式|离散模型|采样点用|单步更新 / rate of change|derivative|dynamics|变化率|微分方程|导数 / time step|samples?|minutes?|ticks?|采样|每秒|分钟|每隔|更新周期 / held|constant|piecewise|保持|不变|恒定 / sensors?|measure|readings?|readout|只读|测量|读数|探头
ctrl-arx-identification / difference equation|identif\w*|fit\w*|one.step|辨识|拟合|差分方程|单步 / delay|lag|previous|past|延迟|滞后|过去 / input|voltages?|commands?|control|电压|输入|指令 / open.loop|training|selection|test errors?|validation|开环|选参|验证|测试 / samples?|speeds?|outputs?|observations?|synchroni[zs]ed|采样|同步|输出|速度
ml-naive-bayes / assign|posterior|classify|which label|后验|分类|判定 / vocabulary|words?|tokens?|词汇|单词|词表 / labels?|classes|categories|类别|分类|标签 / independent|independently|独立|条件独立 / counts?|frequenc|概率|计数|词频|次数
ml-probability-calibration / correct\w* scores?|calibrat|convert|real freq\w*|修正|校准|对应关系|可靠性 / labels?|verified|class|correct|incorrect|返工|真值|人工核实|是否发生|标签 / untouched|batch|validation|held.out|两批|第二批|留出|验证 / frequency|reliability|probability|频率|概率|可信度 / ratings?|scores?|model|分数|打分|得分|评分
stat-mixed-effects / population trend|average trend|overall trend|model|fit|总体趋势|总体均值|估计|拟合 / deviations?|departures?|effects|差异|偏差|效应 / slopes?|rates?|斜率|速率 / related|correlat|covariance|joint|bivariate|相关|协方差|联合 / intercepts?|baseline|starting level|initial level|截距|起始水平|基线
mech-discharge-cutoff / first .{0,26}(?:cut|shutdown|empty|trip)|time to empty|shuts? off|最早|何时|多久|什么时候 / voltage|terminal|开路电压|端电压|电压 / resist\w*|polarization|ohm|内阻|极化|电阻 / current|draws?|ampere|电流|放电|负载 / shutdown|turn off|cut.off|empty|threshold|关机|熄屏|电量用完|耗尽|欠压 / time|seconds?|minutes?|小时|分钟|秒|时段
# Recheck the requested object when measurement, generation and policy terms coexist.
num-linear-systems / solve|recover|determine|求解|求一组|倒推 / equations?|columns?|matrix|linear|satisfy|列|通道|矩阵|方程 / exact|squared|residual|least squares|精确|误差|残差|偏差 / rounding|sensitivity|condition|rank|duplicat|independent|squared error|舍入|敏感|病态|重复|线性相关|平方和
num-quadrature / integral|integrate|area under|积分|累计量|总量 / points?|sample|function values|样点|采样|给定时刻|函数值 / refine|finer|halv|加密|减半|细分 / error|accuracy|tolerance|精度|收敛|误差
num-grid-interpolation / infer|interpolat|inside|estimate|折算|内插|插值|得多少 / four corners|surrounding four|four grid|周围四点|四角 / each coordinate|along both|bilinear|two axes|coordinate direction|两轴|两坐标|两个方向 / straight|linear|线性|直线
num-piecewise-linear / interpolate|what goes|estimate|recover|补多少|插值 / each gap|each interval|between .{0,15}points|两点之间|相邻时刻|每段 / constant (?:speed|rate)|straight line|linear change|匀速|直线|线性 / frames?|readings?|measured|coordinates?|data|样点|帧|读数|记录|坐标
num-newton-root / slope|tangent|derivative|切线|斜率|导数 / revise|correction|iterate|update|next estimate|修正|迭代|修改|更新 / starting|initial|guess|初猜|起点|初值 / residual|error|less than|accuracy|tolerance|小数点|误差|精度|停止
num-eigen / scale factor|grow by|magnification|eigenvalue|放大|缩小|倍率|多少倍 / direction|axis|vectors?|方向|向量 / matrix|multiply|left product|矩阵|左乘|右乘 / no rotation|unchanged|invariant|no turn|不转向|方向不变|不变|不会转向
opt-multiobjective / keep|discard|retain|dominat|noninferior|保留|取舍|支配 / both|all objectives|each criterion|两个目标|各指标|各方面|两项 / at least as|no worse|no other|不差|不低于|没有另 / strictly better|strictly higher|improve|更好|严格优|严格高|至少一项好 / choices?|designs?|solutions?|options?|方案|候选|设计
disc-knapsack / which|pick|select|演哪些|选哪|放哪些 / one time|once|at most one|限一次|至多一次|只能一次 / duration|minutes?|capacity|budget|hours?|秒|分钟|小时|限重 / highest|largest|total|sum|最高|最多|最大 / points?|scores?|profit|value|收益|总分|得分|价格|分数
disc-floyd / shortest|least travel|fastest|quickest|最快|最短|最省脚程|最少时间 / every.{0,10}every|all.pairs|between any two|任意两|各对|每.{0,8}到每|每两 / distance|roads?|costs?|paths?|edge|长度|分钟|路段|步道|连廊 / matrix|table|intermediate|grid of|表|矩阵|中间|路过
disc-mincost-flow / cheap|minimum|least.cost|最省钱|最小费用|最低费用|最便宜 / transship|intermediate|transfers?|通道|转运|中转 / no storage|no losses|conserv|balance|不存|不积压|守恒|无损|不损耗 / specific|exactly|required|agreed|恰好|约定|需求|交付量|指定 / fees?|price|freight|charge|成本|费用|单价|运费
opt-milp / which .{0,22}(?:open|book|use|hire)|choose .{0,15}(?:lines|shops|contracts)|开哪|启用哪 / at most|capacity|limit|up to|最多|容量|上限 / fractional|continuous|divisib|split|可拆|连续|小数 / one.time|per .{0,10}used|fixed|for each.{0,14}used|opening|固定|一次|启用 / fees?|costs?|charges?|price|bill|费用|花费|付费|单价
opt-miqp / decide|determine|choose .{0,18}units|确定.{0,15}哪|请哪几|开几家 / fixed|start.up|启用|开机|启动 / quadratic|squared|二次|平方|² / cost|fee|charge|固定费|费用|成本 / divisible|fraction\w*|continuous|可分|小数|连续
opt-stochastic / expected (?:cost|profit)|average .{0,10}(?:cost|bill)|平均费用|平均成本|期望收益|预期成本 / before|reserve|first stage|提前|事先|先定|预订|预购 / after|later|then purchase|recourse|届时|再买|补买|之后|后续 / probabilit|chance|scenario|概率|机会|情景 / up to|capacity|maxim|limit|上限|最多|容量
sim-mdp / policy|actions?|which .{0,12}(?:state|decision)|策略|哪种状态|何时值得|怎么选 / state|transition|depends on|转移|状态 / discount|present value|折现|折扣|贴现 / chance|probabili|随机|概率 / decision|choose|option|control|action|选择|做法|可选|能选|行动|控制
sim-mm1 / mean wait|time in line|expected .{0,14}number|queue length|期望等待|平均排队|平均人数 / single|one .{0,10}(?:counter|clerk|server|desk|attendant)|单台|一名|一个窗口 / exponential|memoryless|泊松|指数|无记忆 / everyone|no capacity|unlimited|infinite|can hold all|无限|不限|全部等|都能等 / arrival|arrives?|interarrival|arrive|来客|到达|间隔
sim-station-chain / average total time|time on site|total (?:mean )?wait|total delay|平均总时间|总逗留时间|总等待时间 / then|sequence|in order|multiple stages|in series|依次|顺序|串联|之后 / desks?|stops?|stages?|counters?|stations?|环节|站点|工序|柜台 / independent|poisson|独立|泊松 / exponential|memoryless|指数|无记忆 / line|queue|wait|排队|等候
sim-finite-source / distribution|busy|number|average|分布|长期|平均 / (?:can't|cannot|unable to|must not).{0,18}(?:another|again)|until .{0,30}(?:back|done|finished)|不能再|才回来|后再 / independent|each|独立|每个 / exponential|memoryless|指数|无记忆 / waiting|in service|repair|queue|job|等待|系统中|修复
mech-battery-soc-rc-thermal / temperature|thermal|heat|温度|热容|温升 / plot|path|profile|trace|画出|轨迹|曲线|按负载|随时间 / charge|soc|discharge|电量|放电 / volt|端电压|电压|开路 / resistor|polarization|ohm|Ω|极化|内阻|电阻
mech-ode-ivp / first .{0,18}(?:cross|pass|zero)|首次|第一次 / [a-zθωφ]\s*['′]\s*=|derivative|微分方程|运动方程 / initial|starts?|released|开始|初始|释放|初值 / velocity|speed|position|位移|位置|速度 / crossing|zero|event|threshold|过零|时刻|阈值
mech-logistic-growth / how long|first reaches|time to|几个月|何时|多长时间|多久 / instantaneous|continuously|continuous|连续时间|连续|单位时间 / rate|proportional|速率|成正比 / remaining fraction|unfilled|nonmembers|未入会比例|尚未加入|未占.{0,5}比例|剩余比例 / size|members|users|population|人数|会员|用户|成员
stat-poisson / rate ratio|rate per|事件率|请求率|率的倍数|次数的倍数|发生率|相对风险 / counts?|number of|次数|计数 / exposure|per hour|different durations?|duration|per unit|开放时间|时长|暴露量|每小时 / mean|expectation|均值|期望 / variance|方差 / equal|same|equals?|等于|相同|一致
stat-discrete-time-survival / probability of .{0,20}(?:leaving|cancelling)|chance of leaving|hazard|chance of .{0,10}exit|流失概率|退出概率|解约率|离开概率 / monthly|month|weekly|periods?|intervals?|月|每周|区间 / still|at risk|remaining|尚在|仍在|还在 / history|features?|tenure|visits?|协变量|变化|访问|历史 / retention|survival|cumulative|留存|保留|生存
stat-risk-set / still .{0,20}(?:active|trial|operating|working)|remain\w* .{0,14}trial|仍在.{0,9}比例|仍未退出|在用期的比例 / first|starts?|day zero|首次|初次|开始 / logs? stopped|checks?|censor|记录截止|资料截止|截止|截尾|删失 / independent|unrelated|独立|无关 / any exit|either kind|first exit|both .{0,10}end|都结束|一律退出|任一.{0,8}结束
stat-wls / slope|linear .{0,16}(?:rule|trend)|straight line|直线|斜率|截距 / variance|precision|方差|精度 / weight|half|halving|inverse|权重|倒数 / intercept|fit|estimat|拟合|估计
ts-seasonal-naive / repeat|copy|reus\w*|most recent\w*|照抄|沿用|重复|照搬 / same weekday|corresponding weekday|same season|同一星期|上周同|对应周几 / observed|available|finished|last|过去|观测|上周|历史 / fallback|plan\w*|numbers?|next|forecast|未来|下一|填表|对照
ts-naive / forecast|enter|future|fallback|predict|预报|填写|未来|对照|预测 / latest|most recent|last known|最新|上次|最后一次 / persists|without updating|no changes|hold .{0,10}fixed|不变|保持|持续 / next|upcoming|tomorrow|next period|明天|下一|之后|接下来
ts-calendar-paths / compare|score|validate|choose|select|backtest|评估|比较|才换|误差|回测 / hourly|hour|小时|整点 / full day|day ahead|all at once|entire day|一天|一次报|整天|同时发 / history|past|earlier|past .{0,6}weeks|weeks|历史|过去|连续|周 / forecast|prediction|copy|daily|predict|明天|预报|预测|昨天|前一天
ts-moving-average / forecast|predict|tomorrow|预测|预报|明天 / weights?|weighted|权重|加权 / sum of|divid\w*|averag|总和|归一|之和|平均 / oldest|newest|recent|latest|last .{0,15}days?|最近|过去|依次|从旧到新
ts-var / forecast|predict|joint .{0,12}dynamic|预测|联合动.{0,3}学 / aligned|synchronized|对齐|同步 / each series|each variable|all (?:three|series)|each .{0,14}others?|各序列|相互|各列 / previous|last|lags?|滞后|过去 / intercept|linear|coefficients?|截距|线性|参数 / stationary|stable|平稳|稳定
sig-convex-hull / convex (?:boundary|outline|enclosing)|convex hull|凸包|凸轮廓|最小凸 / points?|locations?|coordinates?|坐标|点集|位置 / corner|vertex|vertices|ordered|顶点|角点 / area|enclose|contains?|面积|包含|围成
# Target-oriented checks beyond a salient baseline.
disc-matching / pair them|matching|pairings?|assignments?|如何搭配|怎么配|怎样配|匹配 / each .{0,35}(?:its own|another|one (?:of|distinct)|a separate)|每.{0,14}各|分别.{0,8}(?:独立|不同) / exactly one|at most one|each .{0,25}once|恰好一|只能一|至多一 / highest|minimum|total|sum|总和|总分|最高|最低 / suitability|cost|benefit|score|适配|开支|得分
stat-bradley-terry / odds|win probability|preference odds|胜.{0,7}概率|赔率|获选概率 / pairs?|versus|one against|一对|比试|两两 / relative strength|positive strength|strengths?|ability|偏好强度|相对强度|实力 / ratio|proportional|log.odds|比值|成比例|之比 / ratings?|wins?|votes?|counts?|choose one|票数|获选|胜场|选一个
disc-time-expanded-flow / deadline|before the end|latest|期限|最晚|截止|之前送达 / departures?|departure time|each hour|逐小时|每个整点|每小时|时段 / in transit|duration|travel|arrival|在途|路上|耗时|到达|走.{0,5}小时 / transfer|via|routes?|roads?|中转|转运|码头|堆场 / capacities|upper bound|limit|运力|容量|上限
disc-mst / total.{0,14}(?:cost|length)|total weight|minimum cost|合计尽量少|总费用最少|总长度最短|总成本最低 / undirected|two.way|bidirectional|双向|无向 / all sites|every site|reach all|each other|互相连通|任一.{0,8}其余|所有.{0,10}(?:能到达|互通|连通) / links?|roads?|network|positions?|线路|连接|开通|接驳|道路
opt-scenario-cvar / average .{0,14}worst|mean loss|tail (?:cost|mean)|平均尾部|最坏.{0,9}平均|尾部损失 / probability mass|worst.{0,12}%|quantile|概率质量|分位|最坏.{0,8}百分 / fraction|part of|ties?|partial|exactly|部分|拆分|并列 / probabilities|demand|scenarios?|方案|概率|情景|随机需求
opt-reservation-menu / sales cap|sell up to|booking limit|number of passes|sell how many|超售|预售上限|卖多少|售票上限 / no.shows?|turns? up|arriv\w*|show.up|出席|未到|到场 / capacity|seats?|places|slots?|名额|座位|容量 / probability|independent|probabilities|机会|概率|独立 / proceeds|refund|revenue|expected|costs?|总收益|净收益|费用|退款|利润
sim-agent / spread .{0,16}(?:peak|outcome|number)|distribution .{0,22}peak|峰值分布|多次.{0,12}仿真 / individually|separately|each visitor|per person|逐人|个体|分别跟踪 / friends?|friendship|neighbou?rs?|peers|influence|社交|朋友|同伴|邻居|跟随 / update|synchronous|decide|choices?|同步|更新|决策|选择
sim-station-chain / mean waiting|time in system|total time|average delay|总时间|总等待|等候 / station|stage|steps?|工序|阶段|各站 / exponential|memoryless|指数|无记忆 / per hour|arrival|enter|泊松|到达|每小时 / common line|each step|unlimited space|in series|in order|依次|排队|无限排队|串联
sim-finite-capacity / refused|rejected|blocking|turned away|拒单|拒收|拒绝|挡在门外|拒入 / finite|places|slots|filled|full|系统总共|容量|满员|位子|排队位 / exponential|poisson|memoryless|指数|无记忆|泊松 / each machine|service|serve|servers?|机器|服务|每台 / per hour|open system|arrivals?|independent|到达|外部|小时|独立
sim-mm1 / mean .{0,18}wait|delay|time in system|纯等|平均.{0,6}等|一共多久|共多久 / single|one server|一个.{0,12}窗口|一位|单服务台|单台 / exponential|Poisson|memoryless|无记忆|指数|泊松 / unbounded|unlimited|room for all|一直排|无限|无上限|不限制 / each hour|arrivals?|interarrival|到达|小时|间隔
num-grid-interpolation / which fraction|what.{0,20}(?:display|reading)|estimate|插值|内插|求值 / four corners|four adjacent|周围四个|四角|四顶点 / fixed|unchanged|constant|保持|固定 / linear|slope|straight|直线|斜率|线性 / axis|axes|directions?|坐标|方向
num-piecewise-linear / local slope|at .{0,5}intermediate|lookup|interpolate|局部斜率|查表|分段直线 / bracketing|either side|neighbou?r|左右|相邻 / two readings|two samples|two points|两次记录|两点 / constant|straight|linear|不变|等速|恒定 / reject|outside|extrapolat|拒绝|超出范围|不外推
num-quadrature / net work|total work|energy|area under|积分|净做功|总能量|做功 / curve|power|readings?|功率|曲线|采样 / halv|sampling|refine|更细|加密|减半 / error|convergence|difference|估计差|误差|收敛 / time|seconds?|duration|时刻|秒|时间
ctrl-arx-identification / gains?|fit|estim\w*|估系数|估计.{0,7}系数|估参数 / input|command|drive|驱动|输入|指令 / open.loop|开环 / next|previous|lag|下拍|下一拍|本拍|上拍 / test|validate|验证|误差|测试
ctrl-pid / gains?|compute|settings?|commands?|controller|tune|整定|调节|控制量 / current.{0,10}error|speed error|position error|误差|偏差 / integral|running total|accumulated|running sum|总和|累计|累积|积分 / saturated|clipped|limit|clamp|saturat|饱和|限幅 / update|adjust|anti.wind|running away|clip|winding|更新|防止|抑制|累加
ts-var / joint.{0,25}forecast|joint dynamics|joint prediction|联合点预测|联合预测|共同预测 / vector|matrix|矩阵|向量 / covariance|correlated|协方差|相关 / stable|stationary|stability|平稳|稳定 / lag|previous|innovations?|intercept|上周|滞后|创新|新息|截距
ts-vecm / forecast both|adjustments?|price changes?|responds?|调整|纠偏|修正|同时预报 / stable.{0,14}(?:spread|relationship)|long.run (?:gap|spread)|长期偏离|价差平稳|长期均衡 / differences|change|差分|变化 / gap|deviation|disequilibrium|spread|偏差|误差|价差 / two|both|series|各自|两条|两列
ts-arima / forecast .{0,8}(?:levels?|values?)|level forecast|水平预测|预测水平 / differences|monthly change|change equals|差分|变化量|月度变化 / innovations?|shocks?|residuals?|冲击|新息|创新项|残差 / previous|prior|preceding|last|上一期|先前|前期|滞后 / variance|uncertainty|error|方差|不确定性|预测误差
ts-seasonal-naive / repeats?|copies|copy|reuse|照搬|照抄|沿用 / weekday|day of .{0,5}week|same season|星期|同一月份 / latest observed|last observed|previous|recent|上次|上周|最近一次 / forecast|fallback|predict|预报|预测|填数|基线
ts-moving-average / forecast|predic|预报|预测 / recent|latest|最近|过去 / weights?|weighting|各占|加权|权数|权重 / newest|oldest|由近到远|从旧到新|从早到晚|越来越重 / days?|weeks?|sessions?|节|天|周|次
sig-linear-filter / amplitude|group delay|frequency gain|通带延迟|幅度倍数|幅值响应 / current|today|当下|本次|当前 / previous|past|preceding|滞后|前一|前两 / weight|half|quarter|一半|四分之一|权重 / output|display|samples?|输出|显示|采样
mech-linear-compartments / amount|mass|grams|concentration|balance|reconcile|克数|质量|平衡|浓度 / stirred|mixed|uniformly|混匀|混合 / basins?|vessels?|tanks?|boxes|容器|缸|池|水箱 / continuous|per minute|constant|每分钟|恒定|连续 / filter|flow|discharge|stream|消耗|流出|过滤|流量|汇
mech-ode-ivp / crossing|passes?|passage|zero|reversal|过零|首次|经过 / from rest|starts?|initial|静止|初始|释放 / acceleration|rates?|velocity|[θxyv]″|[xyv]'|微分方程|加速度 / toleranc|integrat|trajectory|integration|trace|收敛|容差|步长|轨迹 / when|first|time|timestamp|第一次|首次|时间
game-replicator / limiting|evolution|equilibrium|initial slope|limit|长期占比|比例演化|极限|初始斜率 / share|frequency|fraction|比例|频率|份额 / payoff|advantage|benefit|收益|优势|回报 / population mean|mean payoff|current average|平均收益|群体平均 / change|rate|derivative|速率|变化|导数
stat-risk-set / still|surviv\w*|仍留|仍在|没有退出|生存|未退出 / censor\w*|follow.up|截止|随访|截尾 / independent|独立 / same endpoint|single event|同一个终点|同一终点|一律算作 / observations?|records?|event day|记录|每个退出|几台|观察
opt-recourse-menu / which .{0,22}each state|choose .{0,14}action|contingen\w*|each scenario|各情景|每种情况下 / once|after|upon learning|upon seeing|再选择|观察后|揭晓后 / first|before|pre.book|先|事先|提前 / payoff|net|returns|costs?|profits?|收益|收入|开支 / probabilit|chance|likely|概率|机会
# Structure and feasible set
opt-miqp / which .{0,24}(?:open|switch on|turn on)|(?:open|activate) which|minimum (?:total )?cost|开哪|哪些.{0,8}启用|哪些.{0,8}开|最低.{0,5}(?:成本|费用) / squared|square term|quadratic|²|\^2|二次|平方 / opening fee|on.cost|fixed (?:fee|charge)|activation|start.up|启用|启动费|开机|开通费|开关|开站|启动一次 / continuous|fractional|split|divid|throughput|volume|小数|任意分|可分|连续|分割 / capacity|capacit|maximum|upper bound|最多|上限|容量|产能
opt-lp / (?:least|minimum|cheapest|lowest).{0,20}(?:allocation|cost|bill|mix|plan|allocation)|最(?:省钱|省|便宜|低成本) / continuous|divisible|fractional|可分割|可任意|小数|连续 / (?:only|just).{0,20}(?:unit|per[- ]|linear|variable cost)|只付.{0,10}单价|仅.{0,9}线性|单价|每.{1,4}价格 / total|quota|capacity|order|demand|配比|区间|需求|上限|总量
opt-qp / (?:minimum|least|lowest) (?:total )?(?:cost|loss)|最低费用|成本最低|费用最低|最小代价 / squared|quadratic|二次|平方|² / all .{0,24}(?:already open|remain active)|no (?:fixed|opening)|无需开关|开关固定|均已启用|全部.{0,8}开|已经.{0,12}开|所有.{0,8}运行 / continuous|divisible|quantity|capacit|容量|连续|流量|小数
opt-recourse-menu / value of (?:perfect|advance|earlier)|contingen\w*|worth|benefit of knowing|adapt (?:it|to)|recourse|事后.{0,12}(?:调整|改选|补救)|临时方案|应变|应对|消息.{0,6}值|情报.{0,8}值 / before|in advance|now|first stage|预先|先定|事先|提前|先选 / after|once|revealed|observed|afterwards|第二阶段|得知|揭晓|看清|知道.{0,9}后|再决定 / payoff|net|returns|proceeds|profits?|receipts|costs?|收益|净值|收入|回报|损失|成本 / chance|probabilit|likelihood|probable|概率|可能性
opt-calibrated-box / worst.{0,18}(?:cost|bill|expense|charge|price)|maxim\w* possible cost|最大开支|最坏.{0,7}(?:费用|支出|报价)|最高账单 / unit price|per unit|price range|unit cost|单价|单位成本|每件价格 / (?:from|between) .{0,20}(?:and|to) |range|interval|bound|上下界|间取|区间 / all combinations|every combination|independent|any combination|端点独立|任意组合|所有组合|各自独立 / menu|option|bundle|choice|plan|choose|方案|可选|选哪
disc-matching / (?:best|choose|find|select|which|optimal) .{0,28}(?:matches|pairings?|pairs|partners)|配对|匹配|搭档 / each|either side|双方|两侧|两边|每个 / (?:at most|only|no more than) one|one.?to.?one|不超过一|至多一|最多.{0,3}一|一对一 / eligible|compatib|candidate|feasible|allowed|permitted|可行|可配|资格|允许 / sum|value|cost|score|weight|总分|总收益|总价|成本|数量|得分
disc-knapsack / (?:choose|select|which|take).{0,32}(?:complete|whole|subset|items?|projects?)|选择.{0,10}(?:整|项目)|挑选|选哪些 / each .{0,12}(?:at most )?once|indivisible|cannot (?:split|divide)|all.or.nothing|整件|不能分|每.{1,6}最多一|不可拆 / (?:minutes?|units?) in total|budget|capacity|time limit|weight limit|total (?:weight|time)|预算|上限|限重|总时长 / (?:maximum|largest|best|highest|sum|total).{0,25}(?:benefit|value|payoff|yield|return|score)|总收益|总价值|分数最高|总分|总效益
disc-dp / (?:optimal|best|complete|full) (?:path|schedule|plan|sequence)|(?:schedule|choices?).{0,16}(?:best|most)|完整序列|怎么.{0,9}选|各期.{0,10}决策|最优策略|最优路径 / previous|consecutive|converts?|switch\w*|carri\w* over|next period|前后|换.{0,5}费|切换|上期|承接|相邻|转移 / budget|inventory|balance|capacity|remaining|预算|余量|资源|余额|状态|存量 / each|stages?|time slots|rounds?|periods?|每.{0,6}可|各轮|阶段|逐期|每期 / largest|most|maximi|least|cheapest|best|最优|最大|最多|最低|最少
disc-dp / (?:which|best|optimal).{0,28}(?:schedules?|decisions?|sequences?|policy)|最优.{0,12}(?:策略|调度|安排)|每期怎么 / inventory|stock|reserves?|balance|remaining units|结余|剩余|仓储|库存|存量 / expires?|carry|save|deplet|replenish|left over|到期|结转|耗尽|留用|补充 / periods?|windows?|time slots|stages?|rounds?|阶段|时段|窗口|各期|每期
disc-ordered-schedule / first .{0,18}(?:cannot|late)|longest prefix|how many|last .{0,14}(?:finish|complete)|最远|最多|完成到|最迟 / fixed.{0,12}(?:order|sequence)|cannot skip|in order|顺位|顺序固定|不能跳|不可跳|不许跳 / separation|headway|gap|间隔|相隔|最少隔|最小差 / type|class|mode|类型|型号|车型|类别 / deadline|finish|end of|window|completion|下班|完成|截止|结束|最后期限
disc-mincost-flow / (?:minimum|least|lowest|cheapest|minimi).{0,25}(?:cost|routing|delivery|flow|bill|charges)|(?:总|运输|线路|单位).{0,9}(?:费|成本|开支).{0,9}(?:少|低|小)|费用最小 / links?|edges?|network|arcs?|roads?|transship|directed|线路|单向|中转|转接|通路|有向|输送|网络 / per (?:crate|unit|ton|box|item)|unit (?:cost|rate)|each .{0,8}costs?|每.{1,5}(?:收费|费|成本|电费)|单位费用|单位成本 / capacit|can carry|flow limit|per hour|最多|容量|运力|上限|每小时 / deliver|require|demand|fixed (?:amount|volume)|exactly|fulfil|运到|交付|履约|供需|需求|必须运|指定流量
disc-flow / how much|greatest .{0,10}throughput|maximum .{0,16}(?:flow|throughput)|最大流量|最多.{0,8}(?:送|运|通过) / capacit|upper limit|最多|上限|容量|限流 / network|arcs?|nodes?|links?|graph|网络|有向|通道|节点 / from|to the|source|terminal|起点|汇点|入口|出口|终点
ctrl-local-menu / (?:best|highest|optimi|maximi|select|choose).{0,36}(?:each|separate|individu)|每.{0,6}(?:单独|分别|独立).{0,8}(?:选|最|定) / independent|separable|no coupl|互不影响|相互独立|彼此独立|互相独立|没有关联 / menu|presets?|options?|settings?|modes?|offers?|档位|备选|候选|选项|模式 / feasible|limits?|legal|allowed|可行|限额|上限|允许
# Response, uncertainty, inverse and numerics
stat-logit / log.{0,12}(?:odds|ratio)|对数(?:几率|优势|胜算)|(?:概率|可能性).{0,8}(?:比值|之比).{0,5}对数 / probabilities|probability|chances|likelihood|概率|可能性 / linear|additive|线性|相加 / binary|yes.no|success|failure|whether|event|是否|有无|出现|发生|二元
stat-ks-test / vertical (?:distance|gap)|supremum|maximum (?:absolute )?(?:gap|distance)|竖直.{0,4}(?:间距|距离|差距)|最大.{0,6}(?:纵向|纵距|差距|偏离) / cumulative|empirical (?:cdf|distribution)|distribution function|累计比例|累计频率|经验分布|分布函数|累积比例 / samples?|groups?|independent|two (?:sets|studios|batches)|独立|两批|两组|各组 / distributions?|same law|significan|p.value|分布|显著|一致|同源
stat-vif / slope variance|coefficient variance|variance inflation|variance of .{0,16}(?:coefficient|slope)|系数方差|斜率方差|方差膨胀 / columns?|predictors?|regressors?|explanatory|features?|自变量|列|特征|协变量 / explain|linear|dependent|dependence|regress|解释|线性|相关|依赖 / larger|ratio|inflate|multipli|times|how much|多少倍|几倍|膨胀|增幅
ml-hmm / (?:most likely|infer|decode|probability of|recover).{0,36}(?:sequence|states?|path|modes?|regime)|最可能.{0,8}(?:序列|路径|状态)|解码|状态概率 / hidden|latent|not observed|never .{0,16}directly|unobserved|cannot .{0,10}see|隐藏|隐状态|不可见|不能直接|看不到 / symbols?|emissions?|observations?|signals?|readouts?|符号|观测|发射|信号|读数 / transition|depends only|next (?:mode|state)|markov|转移|下一.{0,7}状态|只依赖
ml-shap / (?:attribut|explain|contribut).{0,20}(?:prediction|feature|score)|(?:variable|feature|field).{0,16}(?:contribut|add|marginal)|按.{0,3}(?:字段|特征|变量)|各.{0,6}(?:贡献|分到|归因) / model|predictor|predict\w*|trained|scorer|打分|训练|预测|模型 / permutations?|orders?|marginal|increment|次序|顺序|增量|边际 / reference|background|baseline|absent|masked|参考|基准|背景|未显示|遮蔽
ml-probability-calibration / (?:probabilit|convert|conversion|monotone|map .{0,12}score|calibrat)|校准|概率映射|单调转换|转为.{0,3}概率 / scores?|probabilities|predictions?|打分|得分|评分|分值|分数 / (?:labels?|outcomes?|frequenc|truth|duplicates?|fraction|cases?|rates?)|标签|真值|频率|占比|发生率|实际结果 / non.decreasing|nondecreasing|monotone|never decreasing|reliability|observed frequencies|increase with|不递减|非降|单调|可靠性图|分箱|校准曲线
stat-capacity-cutoff / (?:pick|find|choose|select|tune|optimal|best).{0,22}(?:cutoff|threshold)|选.{0,8}(?:阈值|门槛)|最优界值 / scores?|risks?|打分|评分|分数|风险值 / slots?|budget|at most|capac|quota|上限|名额|容量|限额 / labels?|cost|false (?:positives?|negatives?)|missed|标签|漏报|误报|代价|损失
stat-risk-set / still .{0,20}(?:not|without)|surviv|event.free|risk set|仍未|尚未|还没有|未发生|在险|生存概率 / censor|lost to|withdraw|follow.up ends|tracking ends|停跟|失访|删失|停止观察|终止跟踪 / independent|unrelated|contract|administrative|独立|无关|到期 / first|duration|times?|before each|age|首次|时间|跟踪|月龄|时长
stat-bootstrap / standard (?:error|deviation)|uncertainty|confidence interval|sampling distribution|标准误|置信区间|不确定性|抽样分布 / with replacement|resampl|有放回|重抽|放回抽 / group|cluster|whole|units?|blocks?|observations?|rows?|sample|分组|整组|整块|个体|独立|样本|记录 / estimat|mean|median|share|sum|statistic|average|估计|均值|中位数|统计量|比例
num-grid-interpolation / estimat|interpolat|operating points?|fill in|calculate|lookup|求值|插值|估算|估计|查询|补齐 / corners?|bilinear|four surrounding|neighbou?ring|四角|顶点|邻近|双线性 / rectangle|grid|axes|axis|rectangular|格点|格网|网格|矩形|坐标轴 / linear|inside|within|two directions|内部|范围内|线性|两个方向
num-finite-difference / local change|slope|derivative|rate of change|gradient|变化率|斜率|导数|梯度 / sample|spacing|grid|readings?|measurements?|samples?|采样|间隔|等距|网格|测量|读数 / either side|both sides|centered|centred|central|both neighbours|两侧|左右|中心|前后两点 / finer|shrinks?|refine|halve|convergence|steps?|accuracy|spacing|加密|减半|误差|步长|精度|收敛
inverse-nonlinear-calibration / fit|estimat|infer|calibrat|recover|反求|拟合|估计|校准|标定 / measurements?|readings?|samples?|observations?|measured|实测|观测|读数|数据点 / standard errors?|precision|uncertainties|weights?|error bars?|误差|精度|权重|噪声 / limits?|bounds?|lower and upper|admissible|约束|上下界|范围|有界|边界 / sin\W|cos\W|exponential|nonlinear|power law|saturation|指数|非线性|三角函数|幂律|饱和
# Physical state and temporal outputs
mech-logistic-growth / when|how (?:long|many)|time to|first (?:reaches|crossing)|time until|多久|何时|多少时|首次达到|第几 / continuous|per capita|instantaneous|连续|每名|每位|每只|每个 / rate|per (?:hour|day|month|year)|速度|速率|增长率|每月|每年 / remaining fraction|unused (?:part|fraction|share)|space left|unoccupied|未占|剩余比例|空余|尚空|缺口比例|剩余空间 / limit|maximum|capacity|cap\b|最多|上限|饱和|容量
mech-heat-diffusion-cn / (?:seconds?|minutes?|hours?) (?:later|after)|transient|evolu\w*|temperature at time|(?:秒|分钟|小时)后|温度随时间|瞬态|非稳态|时间加密 / rod|bar|slab|thin plate|细杆|杆长|薄片|长棒|导热杆 / diffusivity|heat diffusion|扩散率|热扩散|导温系数 / profile|initial|starting|t\s*=\s*0|初值|初始|刚开始|温度分布
mech-steady-bar / hottest|peak temperature|maximum temperature|heat loss|net heat|最热|最烫|最高温|净热|带走多少 / rod|bar|wire|slab|细杆|杆长|电阻丝|长棒|导热杆 / steady|equilibrium|long after|long.run|before .{0,14}(?:switch|off|shut)|稳定后|稳态|平衡|长期|足够久 / heat generation|watts|insulat|conductivity|conductance|发热|绝热|导热系数|温度|功率
mech-linear-compartments / concentrat|amount|mass|outflow|total loss|多少|质量|浓度|流走|总克数|含量|总量 / mixed|mixing|homogeneous|stirred|搅匀|混匀|均匀混合|充分混 / vessels?|tanks?|boxes|reservoirs?|compartments?|槽|缸|桶|容器|箱体 / constant|litres? per|min|fixed|保持|不变|定速|恒流 / circulat|transfer|flow|in series|leak|spill|串联|流入|流进|循环|溢流|排走|转移
mech-ode-ivp / (?:compute|find|estimate).{0,35}(?:first|time|turn|trajectory|position)|求.{0,10}(?:首次|时刻|轨迹|位移) / (?:obey|rate law|differential equation|second.order|derivative|[x-z]['′])|微分方程|运动方程|导数 / starts?|initial|enter\w* with|t\s*=\s*0|初始|初态|初速度 / time step|tolerance|integration|numerical|integrat|数值|步长|容差|精度|积分
ctrl-state-space / (?:derive|formulate|recover).{0,39}(?:update|equations?|transition|discrete)|离散化|单步更新|更新.{0,10}公式|可观测性|可恢复性 / input|force|actuator|voltage|command|驱动力|输入|外力|电压 / observed|reads?|measurement|sensor|output|光栅|测量|读数|传感|只读 / hold|held|constant|each step|sample|piecewise|interval|每隔|恒定|不变|采样|分段
mech-battery-soc-rc-thermal / heat|temperature|hot|power|热量|温度|发热|功耗 / resist\w*|ohm|Ω|电阻|内阻 / capacitor|polarization|capacitance|电容|极化 / current|ampere|draws? .{0,8}A\b|电流|安培|放电 / capacity|charge|open.circuit|库仑|容量|开路电压
sim-station-chain / wait\w*|queue|bottleneck|sojourn|delay|等待|排队|瓶颈|逗留|时延 / stations?|stages?|in order|steps?|工位|站点|各站|工序 / exponential|memoryless|指数|无记忆 / poisson|arrival rates?|arrival stream|泊松|到达率|客流 / tandem|successive|sequential|once|in .{0,12}order|in series|pooled|依次|串联|先后|串行|逐站
ts-vecm / adjust|error correction|restoring|speed of return|纠偏|误差修正|调整|回归速度 / long.run|long term|common trend|equilibrium|协整|长期|共同趋势|均衡 / differences|changes|increments|差分|增量|变化量 / both|two series|bivariate|each series|两个序列|两条序列|两列|共同|各自
ts-arma / (?:forecast|predict).{0,38}(?:mean|values?|level|deviation|series)|预测.{0,12}(?:本身|均值|水平|数值) / stationary|定常|平稳 / previous|lagged|past|前一|滞后|上期 / surprise|innovation|previous error|residual|新息|扰动|创新|残差
ts-garch / (?:forecast|expect\w*|predict|estimate).{0,28}(?:conditional variance|volatilit)|long.run variance|条件方差.{0,8}(?:预测|期望)|预测.{0,12}(?:方差|波动率) / squared|square of|平方|二次 / previous|lagged|past|前一期|上期|滞后 / innovation|residual|surprise|error|新息|扰动|创新|残差 / variance|volatility|方差|波动
# Independent formulations of requested transformations, signs and decisions.
# A response, a constraint and relevant measurements need separate spans.
num-lagrange / weights?|weighted sum|interpolat|加权和|权重|插值 / polynomial|quadratic|cubic|多项式|二次|三次 / basis|base function|基函数|基底 / (?:equals?|is|takes?|value|at) (?:one|1)|取\s*[1一]|等于\s*1|为\s*1 / zero|equals? 0|takes? 0|取\s*[0零]|为\s*0|等于\s*0
num-eigen / directions?|shapes?|modes?|dominant|特征方向|方向|哪.{0,4}更慢|形状 / matrix|matrices|linear map|矩阵|线性变换 / scal\w*|growth|decay|factor|缩放|伸缩|衰减|倍率|放大 / same direction|unchanged|keep .{0,12}shape|invariant|no turn|preserv|不改|不变|保持|不旋转
num-cosine-similarity / (?:more |most )?(?:similar|aligned|closer|nearest)|alignment|相似|更近|最接近|更接近|更像 / dot product|inner product|dot\b|点乘|内积|点积 / lengths?|norms?|modul\w*|长度|模长|范数 / normali[zs]|divide|unit vector|除以|归一|单位向量
num-linear-systems / least.squares?|minimum .{0,18}squared|residual sum|误差平方和|残差平方和|最小二乘 / equations?|simultaneous|unknowns?|weigh\w*|sums?|方程|未知数|合计|加.{0,5}是|合称|合测|总价 / equally|same precision|unweighted|equal (?:precision|weights?)|同精度|权重相同|等权|精度相同 / solv|solution|unique|recover|求解|唯一|反求|各自|单件|各个
num-finite-difference / how fast|instantaneous|rate of change|derivative|local slope|变化率|导数|变化有多快 / either side|each side|neighbou?r|preceding and following|前后|两侧|左右 / readings?|samples?|records?|measurements?|记录|观测|读数|测量 / rate|changing|changes?|variation|speed|变化|改变|速率|斜率 / at|seconds?|minutes?|hours?|time|第|秒|分|时刻
num-quadrature / cumulative|how much|total|amount|distance traveled|总共|总量|累计|通过多少|总路程 / straight|interpolat|linear|trapezoid|line segments?|直线|线性|梯形|折线 / per (?:second|hour|minute)|[/](?:min|sec|s|h)\b|flow rate|speed|每分钟|每小时|流量|速率 / readings?|samples?|spaced|log|table|记录|读数|取样|采样|测得 / interval|apart|seconds?|minutes?|hours?|time|间隔|分钟|小时|秒
disc-graph-composition / vertices|nodes?|layers?|arcs?|节点|新图|顶点|跨层边 / (?:switch|transfer|change|convert).{0,13}(?:modes?|at|only|lines?)|change.?over|换乘|切换|转乘|换线 / same|shared|common|overlap|同一|共用|相同|重叠 / directed|bidirectional|links?|edges?|stations?|单向|双向|连边|通路|站点 / (?:cost|fee|penalty|minutes?|seconds?|time)|费用|罚时|分钟|耗时|代价
disc-mincost-flow / cheapest|minimi[sz]\w* .{0,15}(?:cost|bill)|least cost|费用最少|最便宜|最低成本|总费用最小 / per unit|cost per|(?:cents?|dollars?|price) per|unit price|每件|单位费用|单价|单位成本 / capacity|limits?|maximum|上限|限额|容量|运力 / split|exactly|supply|demand|balance|分流|分开运|必须运|需求|守恒 / from .{0,20} to |directed|one.way|arcs?|edges?|→|单向|有向|各边|出发
disc-network-metrics / pairs?|intermediary|how many.*through|中介|必经|必须经过|有多少对 / among|between|of .* other|之间|相互 / shortest|fewest|minimum (?:links?|hops?)|最少|最短 / possible|possible pairs|fraction|density|占全部|几成|可能.{0,5}对|密度 / neighbou?rs?|friends?|undirected|contacts?|朋友|双向|相识|熟人|邻居
stat-wls / slopes?|intercepts?|line fit|拟合|截距|斜率 / variance|precision|reliabilit|方差|精度|可靠程度 / straight|linear|直线|线性 / independent|separate|uncorrelated|独立|不相关 / weights?|emphasis|influence|precise|reliable|精度高|权重|加权|影响|起作用
stat-logit / coefficients?|parameters?|predict\w*|estimate|fit|参数|系数|概率多少|拟合|估计 / log(?:arithm)?|对数 / odds|ratio|divided by|概率比|之比|比值 / straight|linear|intercept|直线|线性|截距 / probabilit|success|yes|failure|概率|需不需|发生率
ml-naive-bayes / how likely|posterior|probability .{0,26}(?:given|if)|后验|可能性|是哪类|属于.{0,12}概率 / given .{0,25}(?:status|class|categor|outcome|type)|conditioned on|conditional on|给定.{0,6}(?:分类|类别|身份|状态)|在各类内 / independen|独立 / for .{0,50}(?:for|otherwise|else)|chance|probabili|比例|概率|分别 / if|observed|evidence|having|features?|若|已知|观察|特征
ml-knn / estimat|predict|label|forecast|how many|估计|预测|估算|判成|多少 / nearest|closest|smallest distance|最近|距离最小 / equal say|equally|same weight|average|equal weight|majority|等权|平均|权重相同|多数 / distances?|features?|coordinates?|observations?|距离|特征|坐标|样本 / new|proposed|unseen|query|unknown|新点|待查|新来|待估|新增
stat-report-odds / false (?:reports?|alarms?)|actually .{0,15}(?:different|negative)|误报|其实.{0,9}不同|实际.{0,7}(?:无关|不同)|反过来 / same|related|genuine|同源|同一|相同|同件 / unrelated|unmatched|different|distinct|无关|异源|不同 / report|flag|label|判成|标记|标为|误标 / (?:match|coincid|similar|agreement)|一致|吻合|重合|相同特征
opt-miqp / activat\w*|which .{0,22}(?:start|open)|minimi\w* .{0,15}(?:cost|bill)|最省|开法|哪些.{0,8}开|最划算 / starting|fixed (?:fee|cost)|open\w* .{0,15}cost|switch|start.up|启用|固定费|开关|启动 / partial|divisible|continuous|fractions?|小数|可分|连续 / (?:[a-z0-9)]\s*(?:²|\^\s*2))|quadratic|squared|二次|平方项 / capacities|capacity|at most|limit|上限|最多|容量|不能超过 / costs?|fees?|charge|单价|费用|运行费|元|成本
game-nash-bargaining / allocation|bargain|divide|maximi[sz]|solution|分法|分配|分摊|最大 / product|multipl\w*|乘积|相乘 / gain|improvement|in excess|surplus|多得|多拿|增益|增量|多分 / disagreement|alone|outside option|fallback|不合作|谈不拢|各自|单独 / fair|equal|same|symmetric|identical|same weight|平等|地位相同|对称|等权
inverse-identifiability / compatible|determined|identify|recover both|unique|辨别|所有可能|相容|唯一|可辨识 / measurements?|observations?|readings?|data|测量|观测|读数|测得 / unknown|both|unobserved|separately|未知|待定|分别 / adding|extra|additional|another|repeated|多测|增加|另加|新增|额外|重复 / pairs?|combinations?|separate|uniquely|resolve|成对|组合|参数对|分别|区分
inverse-nonlinear-calibration / best fit|fit .{0,14}parameters?|estimat|calibrat|最贴合|拟合|标定|反求|估计 / parameters?|coefficients?|unknown|参数|常数|系数|待定 / observations?|readings?|measurements?|观测|读数|测量 / standard deviation|variance|errors?|precision|误差|标准差|方差|精度 / quadratic|nonlinear|exponential|power law|[a-z)]\s*(?:²|\^\s*2)|二次|指数|非线性 / bounded|[≤≥]|bounds?|起点|范围|区间
ctrl-arx-identification / fit|identify|estimat|拟合|估计|辨识 / command|voltage|input|setting|指令|输入|电压 / (?:current|present|preceding|previous) [a-z]+|本次|当期|这一刻|上一次|当前 / next [a-z]+|following [a-z]+|下次|下一|后一 / linear combination|weighted sum|linear function|线性组合|线性函数|加权和 / readings?|samples?|measured|measurements?|读数|采样|测量
ctrl-local-menu / per.row|pick .{0,15}each|best .{0,10}each|逐.{1,6}选|分别选|每.{0,5}怎么选 / independent|unaffected|no impact|no effect|互不影响|没有影响|不影响 / allowed|available|permitted|feasible|允许|可行|可用 / score|payoff|revenue|benefit|得分|收益|利润 / ties?|unavailable|no feasible|infeasible|同分|并列|无可行|排不出
sim-markov / long run|limiting|eventual|stationary|长期|趋向|极限|稳态 / today|current|present|last state|当前|当天|今天 / tomorrow|next|following|次日|明天|下一 / chance|probability|fraction|%|概率|成|比例 / depends? only|only on|no earlier|memoryless|只和|只跟|只与|仅依赖|只依赖
sim-mdp / actions?|policy|what should|decisions?|how to act|策略|行动|决策|该怎么做|怎么选 / states?|状态 / discount\w*|present value|折现|贴现|折算 / probability|probabilities|chance|概率|机会 / reward|value|return|benefit|收益|净得|价值|回报
sim-station-chain / mean time|mean delay|total time|average time|bottleneck|mean sojourn|平均耗时|总时间|平均时间|瓶颈 / steps?|stages?|stations?|processes|阶段|工序|环节|站点 / arrivals?|entry|到达|来客 / exponential|memoryless|指数|无记忆 / then|tandem|in series|in sequence|through both|依次|串联|接着 / unlimited|unbounded|infinite|unrestricted|不限|无限|没有上限
mech-linear-compartments / long run|amount|how (?:much|many)|what .{0,16}after|长期|剩余多少|有多少|多少量 / continuous|连续 / per hour|per minute|each hour|each minute|每分钟|每小时 / stock|content|amount|balance|mass|存量|含量|总量|质量 / moves? to|goes .{0,12}way|transfer|flows? to|交换|转入|转移|流向 / %|fraction|percent|proportional|比例|百分|正比
mech-discrete-logistic / nonzero .{0,20}(?:steady|equilibrium)|steady share|fixed point|positive equilibrium|非零.{0,6}(?:平衡|稳态|不动点)|不动点 / fraction|proportion|share|比例|份额|占比 / round|step|iteration|generation|每轮|每代|每步|迭代 / times|multiplied|product|乘以|乘积 / disturbance|perturbation|stability|change die|扰动|稳定
mech-discharge-cutoff / first|earliest|cut.?off|switch.off|shut.?down|how long|何时|最早|首次|熄灭|关机|续航 / voltage|terminal|电压|端电压 / charge|capacity|remaining|电芯|电量|剩余 / below|reaches?|under|threshold|≤|不高于|低于|小于|耗尽|用尽 / currents?|discharge|ampere|放电|电流|安培 / polar\w*|capacit\w*|resistance|电阻|极化|电容
ts-paired-lags / absolute (?:error|miss)|MAE|WAPE|绝对误差|误差率 / posted|made public|available|releas\w*|publication|公布|可用|可见|发布|迟报 / both|common|intersection|paired|same .{0,12}(?:dates?|days?)|两种|共同|相同|同一批|交集 / yesterday|lag\w*|previous|days? ago|yesterday.s|昨天|昨日|前天|前一天|滞后 / average|mean|sum|total|measure|平均|总和|比较|累计
ts-seasonal-naive / repeat|copy|reus(?:e|ing)|replay|重复|照搬|复用|复制|沿用 / week|period|cycle|season|周期|星期|每周|上周 / order|weekday|phase|starting|first day|sequence|顺序|同相位|周几|从头|同一时段 / next|future|forecast|predict|下一|未来|随后|预测|后续 / last|most recent|previous|complete|最新|刚过去|最近|上一轮|上一个
ts-ets / updates?|projection|forecast|next|for (?:days|weeks|months)|更新|预报|预测|未来|下一 / level|base|水平|基值 / increment|trend|slope|增量|趋势|斜率 / repeating|cycle|season|offset|周期|季节|偏移 / miss\b|error|innovation|deviation|residual|误差|新息|偏差|残差 / fractions?|gain|coefficient|update|比例|系数|修正
ts-arima / estimates?|forecasts?|prediction|predict|预计|预测|估计 / differences?|increases?|changes?|increments?|in excess|差分|增加量|变化量|增量|多出 / previous|preceding|prior|lagged|上一次|前一次|过去|上一期|前一天 / disturbance|noise|shock|innovation|residual|扰动|噪声|冲击|新息|残差 / zero mean|independent|white noise|mean zero|均值为\s*0|零均值|独立|白噪声
"""

_BLOCK = re.compile(
    r"\b(?:do not|don't|never|cannot|must not|not allowed to|avoid|without)\s+(?:use|employ|"
    r"apply|choose|model|fitting|using|applying|calculate|estimate|optimi[zs]e|derive|solve|compare|recompute|fit)\b|"
    r"\b(?:no data|missing data|unknown target|historical description only|no new model)\b|"
    r"不要(?:建模|采用|应用|计算|估计|使用|选用|拟合|预测|重新|优化)|不(?:使用|采用|允许使用|做预测|做估计)|"
    r"无需(?:建模|推导|求解|计算|拟合|预测)|禁用|不能用|未提供|数据不足|不建模|没有数据|仅核对|仅润色",
    re.I,
)
_EXPLICIT = re.compile(
    r"(?:^|[.!?;,]\s*|\b(?:we|i|you|also|now|must|then|need to)\s+)(?:please\s+)?"
    r"(?:what|how|which|could|can|center|centre|divide|interpret|average|merge|estimate|explain|evaluate|check|choose|select|predict|forecast|"
    r"partition|construct|find|derive|test|learn|work forward|write (?:the|our) (?:mass|two mass|system of|balance|state)|report|design|determine|measure|pick|fill in|give|show|compare|list|enumerate|update|project|express|state|expand|"
    r"minimi[sz]e|maximi[sz]e|reconstruct|compute|calculate|fit|recover|route|rank|infer|need|needs|quantify|assess|use|deduce|produce|provide|approximate|formulate|suggest|build|locate|keep|tell|work out|prepare|label|track|plot|report|reconcile|tune|trace|do)\b|"
    r"(?:^|[。！？；，])(?:请|只需|希望|现在|若要|只管|给出|列出|同时算|求|想|能否|怎么|如何|问|选择|计算|估计|推导|算出|算一算|算两|算各|算该|算每|分别回放|分别算|按规则回放)|"
    r"\b(?:and|then|to) (?:find|estimate|determine|calculate|predict)\b|\n[ \t]*请|假如只让|需要|想知道|只想|如何|能否|要知道|给我每|给我一|估算|先选|估出|统计新增|最少要|每班|现场仪表|至少做几|\n(?:计算|求|列出|给出|估计|测算)|再给出|反推|找(?:到|出|一组)?最(?:合适|接近|优|贴合)|该选|求出|并求|写出联立|算出|帮我|推断|还原|用.{0,16}算|尽可能|并列出|帮忙|帮算|算一遍|请算|算前|给第.{0,20}报|逐套列出|同时算|算每|要多久|希望|比较|比平均|圈出来|比.{0,10}误差|替我|排个|请列|[?？]",
    re.I,
)
_QUOTE = re.compile(r'"[^"\n]{1,1500}"|[“‘「『][^”’」』\n]{1,1500}[”’」』]')
# A specific input term can name a distribution without requesting its fit.
_NUISANCE = {"stat-poisson", "stat-distribution-families", "stat-normal"}
_NEGATIVE = {
    "inverse-identifiability": r"independent (?:\w+ )?sources?|source separation|"
    r"independent components?|信号分离|独立.{0,6}(?:源信号|分量)",
    "sim-markov": r"hidden|unobserv|given (?:all|both|each of)|signals?|sensor|readings? (?:from|give)|"
    r"emission|probability calibration|shift rule|which action|intervention|discount|rewards?|indefinite|"
    r"只能观测|看不见|隐状态|观测后|序列|传感器|灯色|误差|折算|折现|最优|收益",
    "num-symbolic": r"弱形式|权函数|积分窗|噪声|不等间隔|不能.{0,16}求导|weak form|noisy|transfer the derivative",
    "sim-mdp": r"(?:every day|always|daily) without|always (?:take|use|run)|fixed policy|holding .{0,12}rule fixed|uses? .{1,32}throughout|under this fixed|策略(?:固定|不变)|始终采用|固定策略",
    "ml-rnn": r"gates and candidates|forget gate|input gate|output gate|memory cell|cell state|遗忘门|记忆单元",
    "sim-finite-capacity": r"一直有空位|可一直排|多长都能排|no limit to the (?:line|queue)|nobody leaves|unbounded (?:line|room)|unlimited waiting space|无限等候|无人数上限",
    "stat-anova": r"log (?:mean|rate)|rate ratio|incidence rate|exposure into|似然比|对数均值|暴露时长|共同斜率",
    "stat-hypothesis-tests": r"经验累计|经验分布函数|跳点左右|two.sided supremum|empirical cdf|empirical distribution function",
    "stat-competing-incidence": r"(?:两种|各类|所有).{0,6}退出(?:合并|都视为结束)|都视为退出|均视为同一事件|regardless of (?:the )?cause|all.cause survival",
    "ml-lightgbm": r"curvatures?|second derivative|second.order|Hessian|二阶导|曲率",
    "ml-svr": r"class probabilities|probability errors?|squared probability|概率误差|分类概率",
    "ml-svc": r"出发间隔|发车间隔|收尾|departure gaps?|take.off intervals?|simultaneous coverage|calibration (?:set|sample)|exchangeab\w*|联合覆盖|校准样本|可交换",
    "ml-gaussian-mixture": r"averag\w* .{0,44}(?:kernel|normal|gaussian) .{0,18}(?:bump|kernel)|each .{0,22}(?:density|kernel).{0,35}(?:average|class)|"
    r"每(?:个|条).{0,32}(?:密度|高斯).{0,16}(?:同类|每类|类内)",
    "ml-lvq": r"without using (?:the )?labels|忽略类别|不用标签|neighbou?rhood shrink|邻域收缩",
    "ml-knn": r"every .{0,26}(?:vote|weight).{0,20}exp\(|all .{0,16}gaussian|每个样本.{0,12}高斯",
    "stat-ridge": r"absolute (?:slope|coefficients?|weight)|sum of absolute coefficient|absolute value\w* of (?:the )?(?:slopes|coefficients)|反推|原始分量|原始向量|反演|observation operator|regularized inverse|\b(?:lasso|absolute value|combined penal\w*|total variation|smoothness)\b|绝对值|弹性网|相邻差|平滑项",
    "eval-pca": r"(?:maximi[sz]e|largest) .{0,20}covariance with|与.{0,16}协方差最大|最大化.{0,10}协方差",
    "stat-elasticnet": r"sum of absolute coefficient(?!s?.{0,52}(?:squared|squares))|系数绝对值之和.{0,5}无截距|仅.{0,8}绝对值|惩罚项取.{0,14}系数的绝对值之和(?:。|$)|only (?:an? )?absolute penalty|absolute (?:error|residual)|误差的绝对|残差绝对|绝对误差|absolute deviation (?:in|from)",
    "stat-lasso": r"absolute coefficients?.{0,48}sum of their squares|also (?:add|penalize)|both penalties|combined penal\w*|L2\b|同时惩罚|再加.{0,10}(?:平方|二次)",
    "eval-rank-sum-ratio": r"distance (?:to|from)|closeness|ideal|worst point|距.{0,6}理想|接近度|贴近度|欧氏|标准差",
    "eval-indicator-transforms": r"already normalized|normali[sz]ed scores|exchangeable|relative closeness|已经归一|已标准化|可交换",
    "ml-gaussian-process": r"(?:last|latest|lagged) (?:squared (?:error|residual)|conditional variance)|上期条件方差|滞后平方误差|state.transition|prediction step|process (?:noise|covariance)|at each tick|状态转移|过程噪声|预测步",
    "sim-monte-carlo": r"independent increments?|hitting time|continuous trajectories|random intercept|queue|独立增量|布朗|随机截距|到达率",
    "opt-lp": r"integer (?:decision|units?)|which .{0,18}to open|opening .{0,20}costs|二元|整件|必须整数",
    "opt-miqp": r"按普通价|按常规价|常规费用|standard tariff only|(?:fixed|flat) (?:costs?|charges?) (?:are )?sunk|locked on|already (?:open|active|running|on)|waiv\w* (?:the )?(?:fixed|opening)|ignore .{0,16}(?:charge|term)|all .{0,15}running|免.{0,4}(?:启动|固定)费|全部开启",
    "disc-time-expanded-flow": r"sustained (?:delivery )?(?:rate|flow)|steady.state throughput|长期稳定吞吐|持续.{0,8}运输率",
    "disc-flow": r"(?:total|lowest|minimum) cost|cheapest|by hour|by time|deadline|latest arrival|"
    r"最小费用|总运费|最便宜|截止|最晚到|最迟|时段上限",
    "ctrl-state-space": r"uncertainty as|covariance update|uncertainty estimate|estimat\w* (?:the )?(?:unobserved|hidden)|"
    r"怎样随.{0,8}更新|如何.{0,12}更新.{0,18}不确定|递推估计|更新协方差|更新后验",
    "inverse-tikhonov": r"inverse variance|variance weight|weight.{0,18}variance|measurement precision|"
    r"方差倒数|误差加权|无正则|不加惩罚|与方差成反比",
    "inverse-nonlinear-calibration": r"trade off without changing|two distinct fits|indistinguishable|pin down|equally good|same (?:output|law|trace)|"
    r"sensitivity directions|identifiab|non.unique|infinite solutions|不可辨|同一输出|等价参数|唯一确定|可辨识|无噪声.*能否",
    "disc-mincost-flow": r"deadline|arrive (?:before|by)|by hour|截止|最晚到|到期交货",
    "disc-knapsack": r"(?:0到1|零到一).{0,8}任意实数|装入任意比例|fractions? between|any fraction|must (?:assign|match)|mentor must|one.to.one|unlimited time|强制配对|必须配对|一对一|无时间限制",
    "stat-risk-set": r"(?<!no )competing|(?<!no )other cause|different (?:events|causes)|另一原因|多种事件|发生其一|互斥|(?<!无)竞争",
    "stat-bootstrap": r"without replacement|permutation test|不放回|置换检验",
    "disc-community": r"sampling|stratified|sampled|sampling error|without replacement|抽样|无放回|分层调查",
    "disc-dijkstra": r"negative (?:edges?|weights?|cost)|负边|负权|负成本|介数|中介中心|均分贡献|betweenness|brokerage",
    "disc-matching": r"independent choices|one by one in order|时长.{0,14}上限|分钟内完整",
    "ts-ets": r"seasonal (?:effects?|terms?) (?:are|have been) removed|no seasonality|无季节|去季节|季节性已剔除",
    "ts-arma": r"\bseasonal|year earlier|same month|lag.{0,8}\b12\b|same weekday|weekday.hour|cointegrat|differenc\w*|increments?|daily .{0,16}hour|multi\w* series|both|aligned|"
    r"several (?:variables|series)|each other|vector|correlated|matrix|system of|"
    r"forecast.{0,15}(?:variance|volatility)|"
    r"季节|差分|增量|联立|相互|误差修正|两列|向量|方差|forecast.{0,20}(?:variance|uncertainty)|predict.{0,15}volatility|预测.{0,12}(?:方差|波动率)",
    "ts-garch": r"changes back into levels|changes? to (?:the )?level|back to levels|forecast.{0,15}(?:series|level|deviation|mean|itself)|预测.{0,8}(?:序列本身|均值|水平)",
    "mech-ode-ivp": r"complex frequency|in the transform domain|causal time expression|复频域|拉普拉斯域|象函数|逆变换",
    "mech-discharge-cutoff": r"ignore .{0,16}cut.?off|cut.?off disabled|(?:even if|regardless of|despite).{0,75}cut.?off|"
    r"below .{0,33}cut.?off.{0,48}(?:continues?|keep|full program)|不触发关机|不考虑关机|无截止|忽略.{0,8}(?:截止|关机)",
    "mech-battery-soc-rc-thermal": r"cut.?off(?! (?:disabled|off|inactive|not used))|shut.?down(?! (?:disabled|off))|empty time|first (?:time|instant|hit|event).{0,44}(?:empty|below|cross|cut)|remaining (?:life|time)|"
    r"time to (?:empty|reach)|charge is exhausted|stops? (?:at|when|if|as soon)|goes dark|whichever comes first|cut out|first trip|identity of the trigger|"
    r"截止|欠压|续航|(?<!不触发)关机|耗尽|熄屏|电量用完|电量用尽|最早.{0,8}(?:熄|停|灭)|停止放电|何时.{0,12}(?:低于|降到)",
    "num-grid-interpolation": r"convex (?:hull|outline)|凸包|凸边界|boundary.value|diffusion|time step|random walk|heat equation|扩散率|时间步长|空间步长|已知温度剖面|热传导",
    "num-finite-difference": r"累计曲线|还原.{0,10}个月|temperature profile|diffusion|heat equation|steady heat|space.time grid|"
    r"热传导|温度场|温度分布|热方程|扩散|时间网格|空间曲率|对位置的二阶导|偏微分方程",
    "stat-logit": r"choice set|menus?|same page|which of the alternatives|exactly one of|one .{0,20}over another|"
    r"sum to one|count likelihood|log rate|rate ratio|operating hours|log link|"
    r"同页|候选项|购买其中一个|多项选择|各备选|页面内|每页|唯一点选|选择概率|被选.{0,22}属性差|发生率比|对数率",
    "ts-arima": r"lagged changes as predictors in each|equilibrium relation|equilibrium error|loading on|load on last|均衡偏离|(?<!non)(?<!no )(?<!non-)(?<!without )seasonal|(?:更新|调整).{0,16}水平|水平.{0,32}加.{0,12}误差.{0,21}(?:增量|趋势)|last year|annual cycle|cointegrat|stable (?:gap|relation)|both (?:indices|variables|series)|adjust.{0,25}gap|error.correction|long.run|长期关系|协整|误差修正|same (?:week|month|quarter|day).{0,18}(?:earlier|prior|last)|"
    r"from (?:12|four|twelve) (?:months|quarters) back|季节|同月|同期|上年同",
    "ts-paired-lags": r"\bmedian\b|same weekday.{0,35}(?:hour|day)|weekday.{0,15}hour|中位数|同星期.{0,6}小时",
    "mech-steady-bar": r"unsteady|timestep|after .{0,12}(?:shutdown|switch)|断电.{0,9}(?:后|秒)|秒后|分钟后|时间加密",
    "ml-shap": r"revenue.sharing|payoffs?|division of profit|利润分配|分摊费用",
    "opt-calibrated-box": r"correlat|coupled|budget of uncertainty|相关性|联动|联合约束",
    "sim-mm1": r"cannot .{0,20}another|finite source|blocked|turned away|loss system|多个服务台|拒入|满员|有限源|忙时不",
    "sim-finite-source": r"for the public session|for the external stream|对外开放时|unlimited population|unlimited source|external arrivals?|outside arrivals?.{0,157}(?:turned away|rejected|blocked)|infinite source|外部到达|无限源|直接离开|满就离开|不再回来|满.{0,6}拒绝|被挡在",
    "opt-milp": r"quadratic|second.degree|squared|square (?:of|coefficient)|²|二次|平方项",
    "num-linear-systems": r"残差平方和.{0,18}另加.{0,8}平方|ridge|penalt|penali[sz]|regulari[zs]|prior distribution|惩罚|正则|先验分布|相邻.{0,6}差平方和|平滑项|squared (?:difference|departure)|reference profile|shrinkage|roughness|regularization",
    "ts-cointegration": r"already (?:established|confirmed)|已.{0,5}确认.{0,12}(?:长期|协整)",
    "opt-qp": r"only (?:the )?(?:per[- ]|unit |linear |variable )|只收单价|仅支付线性|which .{0,14}(?:activate|enable|open)|including .{0,12}(?:fixed|opening) fee|开哪|哪些.{0,6}启用|连同.{0,5}开机",
    "ts-var": r"error.correction|cointegrat|respond.{0,33}(?:long.run|spread|gap|equilibrium)|误差修正|协整|长期偏差",
    "ts-calendar-paths": r"conditional variance|volatility|conditional scale|条件方差|条件标准差|波动程度|条件波动",
    "stat-capacity-cutoff": r"do not turn scores into decisions|do not (?:apply|choose) (?:a |the )?(?:cutoff|threshold)|不作分类决策|概率.{0,10}不下降|分数不下降|不降的概率|单调概率|nondecreasing .{0,20}probabilit|isotonic",
    # A coupled gradient-sampling and feature-bundling question can use
    # the integrated tree card. Keep the calculation guide for either part.
    "ml-boosting-components": r"never fire together|never occur together|one histogram column|bundle.{0,40}(?:exclusive|sparse)|exclusive.{0,36}(?:columns|features)|互斥特征|互斥.{0,14}(?:合并|分箱)",
    "stat-poisson": r"(?:mean|expectation)\s*(?:\+|plus)|gamma (?:draw|multipliers?|distribution)|random rate|伽马|随机强度|overdispers|variance.{0,15}(?:exceeds|greater|larger)|额外方差|离散程度|方差.{0,7}(?:大于|超过|加上)|均值的平方|过度离散",
    "num-newton-root": r"negative slope as (?:a |the )?direction|sufficient decrease|backtracking line search|最速下降|负梯度方向|random (?:effects?|intercept|slope)|fitted line|population trend|误差分布|二维正态|总体直线|随机斜率|随机截距|总体效应|个体差异|month effect|seasonal|forecast error|季节性|行情预测",
    "ts-naive": r"updated level|each .{0,18}moves halfway|level update|水平.{0,20}(?:更新|平滑)|level smoothing|update the level|相同活动日|最近一轮|各占.{0,16}成|\b(?:hourly|phase|rhythm|seasonal|cycle|weekly|benchmark\w*|accuracy|error|"
    r"multiple (?:origins|models)|moving average|average of)\b|周几|周一|季节|周期|均值|平均|误差|weekday order|same weekday|each phase|whole (?:cycle|week)|complete (?:cycle|week)|重复.{0,8}周期|上周同|同期重复",
    "ts-seasonal-naive": r"rolling.{0,32}(?:score|validat|origin)|backtest|median .{0,18}(?:weekday|weeks?)|"
    r"中位数|中间值|平均绝对误差|去掉.{0,10}天|逐日起点|滚动比较|median.{0,38}weekday|switch to|hours? .{0,20}ahead.{0,45}compar",
    "sig-linear-filter": r"one.sided amplitude|单边幅度谱|重建平方误差|主成分|投影方差|from the raw .{0,35}readings?.{0,20}frequenc|原始.{0,8}读数.{0,8}主频",
    "opt-single-period": r"worst \d+\s*%|tail cost|probability mass|尾部损失|最差.{0,5}百分|最坏.{0,6}%|only for .{0,24}forecast|只.{0,5}预测需求|只要.{0,4}预报",
    "ts-moving-average": r"照搬.{0,12}同一班次|每班.{0,16}循环|按跨日对照|按季节基准|按同一时段重复|weighted average of forecasts|calibration|校准|星期几中位数|指数平滑|"
    r"error variance|variance forecast|lagged error|zero.mean|innovations?|observed err|backtest|"
    r"剩余误差|方差|联立|波动|新息|扰动|等间隔的残差|最优订货|误差率|同一星期",
    "ts-gm11": r"(?:独立|白噪声|零均值).{0,12}新息|(?:差分|变化).{0,30}平稳.{0,45}新息|independent innovations?|lagged (?:shock|innovation)",
    "mech-discrete-logistic": r"instantaneous (?:rate|increase)|for overlapping generations|任意实数天数|按连续时间|问连续组",
    "ml-bayesian-network": r"二叉分叉|两叶|子节点.{0,15}(?:类别不同|不纯度)|decision tree|weighted child impurity",
    "eval-rank-sum-ratio": r"有多少种.{0,14}排名|观众全排名|可行票数|feasible (?:voter|fan|audience) rankings?|possible permutations",
    "stat-benefit-account": r"design(?:.based)? standard error|sampling fraction|抽样比例|抽样比|设计标准误",
    "stat-wls": r"一视同仁|相同权重|同等对待|等权|equal weights?|equally weighted|same influence|ignore (?:the )?variances",
    "ctrl-local-menu": r"total budget|switching (?:fees?|cost)|ramp rate|总预算|切换费|爬坡",
}


@lru_cache(maxsize=1)
def profiles():
    out = []
    for entry in _PROFILES.splitlines():
        if not entry or entry[0] == "#":
            continue
        cid, *groups = entry.split(" / ")
        patterns = [re.compile(x, re.I) for x in groups]
        if len(patterns) < 3 or any(x.search("") for x in patterns):
            raise ValueError("Invalid output-specific witnesses")
        out.append((cid, patterns))
    return out + list(signatures())


def _visible(text):
    """Hide quoted directions. A labelled input column or algebraic expression
    can supply premises only when the instruction itself remains outside.
    """

    def replace(m):
        item = m[0][1:-1]
        if (
            len(item) <= 65
            and not re.search(
                r"[。？?!；;：:]|(?<!\d)\.|\.(?!\d)|不得|不要|请|计算|审核|复核|核对|只需|求出|给出|找出|估计|命令|预测|"
                r"\b(?:use|find|predict|forecast|fit|let|do|review|verify|check|compute|show|write|ignore|read|rank|prefer|select|solve|calculate|report)\b",
                item,
                re.I,
            )
            and (
                (
                    _SAFE_COLUMNS.search(text[max(0, m.start() - 8) : m.start()])
                    and re.search(r"[，,、/]", item)
                )
                or (
                    re.search(
                        r"(?:求使|最小化|最大化|乘以\s*$)|(?:minimi[sz]e|maximi[sz]e)\s*$",
                        text[max(0, m.start() - 16) : m.start()],
                        re.I,
                    )
                    and re.search(r"\^|²|乘|平方|绝对值|之和|squared|product|sum", item, re.I)
                )
            )
        ):
            return " " + item + " "
        return " " * len(m[0])

    return _QUOTE.sub(replace, text)


_SAFE_COLUMNS = re.compile(
    r"(?:按|依次是|表头为|字段为|分别为|列是|列名为|格式为|columns?|format)\s*$", re.I
)


def probe(text, witness, eligible):
    """Return one locally supported operation or abstain on conflicting requests."""
    s = _visible(text)
    # Excluding auxiliary information is not a prohibition on a method.
    scope = re.sub(
        r"\bwithout using (?:any |the )?(?:ratings?|labels?|class assignments?|scores?|tags?)\b",
        "",
        s,
        flags=re.I,
    )
    scope = re.sub(
        r"without using (?:the |any )?(?:final |reserved |future )?(?:test|held.out) (?:data|labels?|records?|samples?|cases?|jobs?|rows?)\b",
        "",
        scope,
        flags=re.I,
    )
    scope = re.sub(
        r"(?:仅留验|留验|留出|测试集|验证集)[，, ]{0,2}不能用于(?:更新|拟合|训练)(?=[。；，]|$)",
        "",
        scope,
    )
    scope = re.sub(
        r"(?:禁配|不允许的组合|禁边|禁用配对|禁用线路|禁掉的边)(?:不能用|不可用|不要使用)", "", scope
    )
    scope = re.sub(
        r"(?:未|尚未|来不及|还未)(?:发布|公布|到达)的?(?:数值|数据|读数|数|记录|结果)不能用|不能用未来的?(?:记录|数据|点|值|样本|读数)|do not use (?:future|later|subsequent) (?:values|observations|readings|outcomes)",
        "",
        scope,
        flags=re.I,
    )
    # Fixing the training sample is compatible with assigning one new
    # item to supplied centers. This does not authorize any parameter fit.
    scope = re.sub(r"不使用(?:其他|额外|新)样本更新(?:任何)?参数", "", scope)
    if re.search(r"negative frequencies|负频率", scope, re.I) and re.search(r"phase|相位", scope, re.I):
        scope = re.sub(r"\bwithout using (?:the |any )?(?:burst )?templates?(?=[,. ])", "", scope, flags=re.I)
    # A predictor-only collinearity check explicitly excludes the outcome.
    # No general "without using" exemption is made.
    if re.search(
        r"variance.{0,40}(?:slope|coefficient)|(?:slope|coefficient).{0,30}variance", s, re.I
    ) and re.search(r"regress (?:each|one) (?:input|predictor|column) on (?:the )?other", s, re.I):
        scope = re.sub(
            r"without using (?:the )?(?:response|outcome|dependent variable|target|[a-z]+)(?=\s*[.?]?$)",
            "",
            scope,
            flags=re.I,
        )
    # Not using probabilities is an information condition for worst-case
    # regret, not authorization to discard a prohibition on another method.
    scope = re.sub(
        r"不使用(?:情景|状态|天气|各方案|任何)?概率|without using (?:any |scenario )?probabilities",
        "",
        scope,
        flags=re.I,
    )
    # "Cannot fit" with a physical item as subject is a feasibility
    # question. Leave a prohibition on model fitting untouched.
    scope = re.sub(
        r"\b(?:explain|say|show) why (?:it|they|the (?:last )?(?:item|job|unit)) cannot fit(?=[.!?]| in (?:the )?(?:slot|horizon|box|window))",
        "",
        scope,
        flags=re.I,
    )
    if not _EXPLICIT.search(s) or _BLOCK.search(scope):
        return None
    markers = [m.start() for m in _EXPLICIT.finditer(s)]
    choices = {}
    for row, (cid, groups) in enumerate(profiles(), 1):
        if (
            cid == "opt-lp"
            and re.search(
                r"fixed .{0,12}(?:fee|cost|charge)|opening fee|squared|quadratic|setup fee|固定费|开机|启用|平方项",
                s,
                re.I,
            )
            and not (
                re.search(
                    r"\bonly (?:the )?(?:per[- ]|unit |variable |linear )|仅.{0,6}(?:线性|单价)|只付.{0,8}单价",
                    s,
                    re.I,
                )
                and re.search(
                    r"already open|waiv|no longer applies|all active|全部开启|全部启用|免收", s, re.I
                )
            )
        ):
            continue
        # A discarded optional term must not change the class of the
        # chosen objective. Require a positive linear contract as well.
        linear_contract = (
            cid == "opt-milp"
            and re.search(r"optional|可选|备选", s, re.I)
            and re.search(r"only (?:the )?(?:startup|opening|setup|fixed).{0,24}unit|只计.{0,12}(?:单价|线性)", s, re.I)
            and re.search(r"(?:all |keep.{0,16})costs? linear|linear costs? only|全部线性|只计线性", s, re.I)
            and not re.search(r"include.{0,25}(?:squared|quadratic)|计入.{0,12}(?:平方|二次)", s, re.I)
        )
        if not linear_contract and cid in _NEGATIVE and re.search(_NEGATIVE[cid], s, re.I):
            # A known cutoff changes a depletion time but has no bearing
            # on the explicitly requested initial derivative at switch-on.
            if cid != "mech-battery-soc-rc-thermal" or not re.search(
                r"initial (?:slope|heating rate)|(?:初始|刚接通|刚开机).{0,10}(?:斜率|变化率|速度|导数)|(?:休息|静置).{0,7}结束.{0,36}(?:极化电压|端电压)",
                s,
                re.I,
            ):
                continue
        target = groups[0]
        ops = list(target.finditer(s))
        if not ops or not eligible(cid, s):
            continue
        # Minimize distance from the requested operation, then match
        # context. The tightest cluster in the background often does not
        # contain the actual request. Preserve the correct source offsets.
        if any(not pat.search(s) for pat in groups[1:]):
            continue
        alternatives = sorted(ops, key=lambda v: (min(abs(v.start() - k) for k in markers), -v.start()))
        evidence = None
        from math_evidence import _NEGATED

        for op in alternatives[:8]:
            a, b = op.span()
            if _NEGATED.search(s[max(0, a - 36) : a]):
                continue
            before, after = max(0, b - 525), min(len(s), a + 525)
            # Claim the output span exactly once. Input groups may not overlap it.
            masked = s[before:a] + " " * (b - a) + s[b:after]
            other = witness(masked, groups[1:], before)
            if not other or any(q["start"] < b and a < q["end"] for q in other):
                continue
            candidate = sorted([*other, dict(start=a, end=b, text=text[a:b])], key=lambda q: q["start"])
            if candidate[-1]["end"] - candidate[0]["start"] <= 525 and all(
                text[q["start"] : q["end"]] == q["text"] for q in candidate
            ):
                evidence = candidate
                break
        if evidence is None:
            continue
        # The output should be close to a request marker. A mere explanatory
        # reference at the beginning of a long story has less priority.
        near = min(abs(a - k) for k in markers)
        if near > 190 and a < len(s) / 2:
            continue
        witness_area = len(evidence)
        priority = (int(near < 55 and a >= len(s) * 0.4), int(a > len(s) * 0.65), witness_area)
        candidate = dict(
            card_id=cid,
            fragments=evidence,
            target=[a, b],
            rule=row,
            priority=priority,
            strength="direct",
        )
        if cid not in choices or choices[cid]["priority"] < priority:
            choices[cid] = candidate
    if not choices:
        return None
    ordered = sorted(choices.values(), key=lambda u: u["priority"], reverse=True)
    if len(ordered) > 1 and ordered[0]["priority"] == ordered[1]["priority"]:
        return None
    win = ordered[0]
    win.pop("priority")
    return win


def _required(cid, table, operations, extra):
    need = set(extra.get(cid, ()))
    for rule in table["routes"]:
        for item in rule["methods"]:
            if item["card"] == cid and item.get("role", "candidate") in {"candidate", "baseline"}:
                need.update(item["requires"])
                need.update(rule.get("additional_conditions", ()))
    for key, facts, _ in operations:
        if key == cid:
            need.update(facts)
    if cid.startswith("ts-"):
        need.update(("ordered_history", "forecast_clock"))
    return sorted(need)


def _unrestricted(row, submitted, text):
    if not isinstance(text, str) or not 26 <= len(text) <= 1300:
        return False
    if row["kind"] != "unspecified" or row["work_review"] not in {"CANDIDATES", "MANUAL_REVIEW"}:
        return False
    if row["forecast_review"] == "INSUFFICIENT" or any(
        row.get(k)
        for k in (
            "dependencies",
            "output_types",
            "structure",
            "declared_facts",
            "knowledge_gaps",
            "physical_baselines",
            "communication_output",
            "excluded_methods",
            "split_review",
            "operation_conflicts",
            "source_anchor",
            "acceptance",
            "deliverables",
        )
    ):
        return False
    nuisance = set(_NUISANCE)
    if re.search(
        r"没有其他.{0,7}(?:退出|原因|事件)|无竞争风险|no (?:other|competing) (?:events?|risks?)",
        text,
        re.I,
    ):
        nuisance.add("stat-competing-incidence")
    if re.search(r"\b[A-Z][a-z]{1,16}\s*\(\s*\d", text) and re.search(
        r"\b(?:designs?|options?|alternatives?)\b.{0,160}(?:score|attribute|criterion)", text, re.I
    ):
        for cid, token in row["mentions"].items():
            if isinstance(token, str) and re.search(r"\b" + re.escape(token) + r"\s*\(\s*\d", text, re.I):
                nuisance.add(cid)
    if re.search(
        r"(?:合并|不区分)(?:各类|两类|两种).{0,8}(?:退出|停用|失效)|同一(?:个)?(?:终点|事件)|两种.{0,6}(?:都算|一并算)|都视为结束|都永久结束|(?:退出|离站|停机|故障)(?:合并|均算终止)|均.{0,6}算作终止|either .{0,18}(?:event|exit) counts",
        text,
        re.I,
    ):
        nuisance.add("stat-competing-incidence")
    if (
        row["mentions"].get("stat-risk-set") == "time to failure"
        and re.search(r"technician|repair\w*", text, re.I)
        and re.search(r"busy|waiting|utili[zs]ation", text, re.I)
        and not re.search(r"censor\w*|survival function|hazard ratio", text, re.I)
    ):
        nuisance.add("stat-risk-set")
    # A weighted interpolant is not an explicit multi-objective instruction.
    if (
        row["mentions"].get("opt-multiobjective") == "加权和"
        and re.search(r"基函数|插值节点|插值基", text)
        and not re.search(r"多目标|最优|偏好|目标函数|优化|帕累托", text)
    ):
        nuisance.add("opt-multiobjective")
    # An abbreviated proper noun, a counted endpoint, and a supplied
    # elimination procedure are not instructions to train that method.
    visible = _visible(text)
    if (
        row["mentions"].get("ml-elm") == "elm"
        and re.search(
            r"\bElm (?:\[|\()\d|\b(?:at|with|bundle|plan|option|alternative|store|group|choice|team) Elm\b|\bclubs?.{0,45}\bElm\b.{0,35}\bshare\b",
            visible,
            re.I,
        )
        and not re.search(r"neurons?|random (?:layer|features?)|network", visible, re.I)
    ):
        nuisance.add("ml-elm")
    if (
        row["mentions"].get("opt-multiobjective") == "加权和"
        and re.search(r"符号|偏置|矩阵|神经|记忆", visible)
        and not re.search(r"多目标|目标函数|折中|权衡", visible)
    ):
        nuisance.add("opt-multiobjective")
    if row["mentions"].get("stat-risk-set") == "随访结束" and re.search(
        r"留队|仍在|尚未|失访|删失|继续|随访.{0,6}失联|失联", visible
    ):
        nuisance.add("stat-risk-set")
    if row["mentions"].get("stat-competing-incidence") == "永久退出" and re.search(
        r"变化率|微分|连续时间|流入率|连续的?份额方程|连续变化式|瞬时斜率", visible
    ):
        nuisance.add("stat-competing-incidence")
    if (
        row["mentions"].get("inverse-rank-support") == "bottom two"
        and re.search(r"votes?|percentages?|(?:audience|viewers?) (?:shares?|fractions?)", visible, re.I)
        and re.search(
            r"under (?:each|both) (?:rule|system|procedure)|under (?:the )?sum of .{0,16}ranks|either rule|add(?:ing)? .{0,10}ranks?|averaging .{0,28}share|whole order",
            visible,
            re.I,
        )
    ):
        nuisance.add("inverse-rank-support")
    if (
        row["mentions"].get("inverse-share-bounds") == "vote shares"
        and re.search(
            r"sum (?:the )?(?:two )?ranks|same entrants|under (?:one|each|both) (?:rule|system)",
            visible,
            re.I,
        )
        and not re.search(r"unknown|missing|hidden|recover the shares|what range", visible, re.I)
    ):
        nuisance.add("inverse-share-bounds")
    if (row["mentions"].get("mech-discharge-cutoff") == "电量耗尽"
            and re.search(r"关灯|关机|停止供电", visible)
            and re.search(r"亮灯秒数|实际续航|持续秒数|何时关", visible)):
        nuisance.add("mech-discharge-cutoff")
    if (
        row["mentions"].get("mech-discharge-cutoff") in {"电量耗尽", "电量用完", "欠压关机"}
        and re.search(r"(?:初始|刚(?:接通|开机|通电)).{0,14}(?:斜率|导数|速度|变化率)|(?:休息|静置).{0,7}结束.{0,36}(?:极化电压|端电压)", visible)
        and not re.search(r"何时|多久|多长时间|截止时间|运行时长|哪个先|最早.{0,8}(?:耗尽|欠压)", visible)
    ):
        nuisance.add("mech-discharge-cutoff")
    # Short graph labels and supplied interpolation conventions are
    # inputs, not instructions to use a cellular model or fit a curve.
    if (
        row["mentions"].get("sim-cellular") in {"CA", "ca"}
        and re.search(r"\b[A-Z]{2}\b[ ,]+(?:and )?[A-Z]{2}\b", visible)
        and re.search(r"\b(?:edges?|links?|hops?|paths?|partners?|networks?)\b", visible, re.I)
        and not re.search(r"cellular|cells?|automata?", visible, re.I)
    ):
        nuisance.add("sim-cellular")
    if (
        row["mentions"].get("num-piecewise-linear") == "linear interpolation"
        and re.search(r"percentile|quantile", visible, re.I)
        and re.search(r"rank|order statistics?|sorted|probability zero|probability one", visible, re.I)
        and not re.search(r"piecewise|fit a curve|segment slopes?", visible, re.I)
    ):
        nuisance.add("num-piecewise-linear")
    if (
        row["mentions"].get("stat-empirical-summary") == "中位数"
        and re.search(r"训练.{0,8}中位数|中位数填", visible)
        and re.search(r"验证.{0,40}(?:正例|负例)|配对比例|查准率|查全率|同分算半", visible)
    ):
        nuisance.add("stat-empirical-summary")
    if (
        row["mentions"].get("num-newton-root") == "secant"
        and re.search(r"secant (?:condition|equation)", visible, re.I)
        and re.search(r"curvature|gradient change|quasi.newton|rank.one", visible, re.I)
        and not re.search(r"zero of|find a root|root finding", visible, re.I)
    ):
        nuisance.add("num-newton-root")
    if (
        row["mentions"].get("inverse-rank-support") in {"末两名", "倒数两名"}
        and re.search(r"规则.{0,5}淘汰|各淘汰|出局", visible)
        and re.search(r"票份额|票数|得票", visible)
        and not re.search(r"可行区间|上下界|反推|未知|能否识别", visible)
    ):
        nuisance.add("inverse-rank-support")
    if (
        row["mentions"].get("eval-indicator-transforms") == "normalization"
        and re.search(
            r"output coefficients?|posterior|probabilit\w*|urgent|two classes|hidden units?|unit outputs?|radial basis|unscaled kernel",
            visible,
            re.I,
        )
        and not re.search(
            r"standardize the features|rescale the inputs|criterion|composite score", visible, re.I
        )
    ):
        nuisance.add("eval-indicator-transforms")
    if (
        row["mentions"].get("num-finite-difference") == "中心差分"
        and re.search(r"节点|网格|内点|两端", visible)
        and re.search(r"温度|扩散|热源", visible)
        and re.search(r"步末|新旧|步初|隐式|半步", visible)
    ):
        nuisance.add("num-finite-difference")
    if (
        row["mentions"].get("stat-risk-set") == "time to failure"
        and re.search(r"(?:outside|visitor|external|walk.in) (?:arrivals?|days?|jobs?)", visible, re.I)
        and re.search(r"turned away|balk|blocked|reject|occupancy", visible, re.I)
        and not re.search(r"censor|survival curve|hazard", visible, re.I)
    ):
        nuisance.add("stat-risk-set")
    if (
        row["mentions"].get("opt-abc") in {"ABC", "abc"}
        and re.search(r"\b(?:BAC|ACB|BCA|CAB|CBA|DEF)\b|[A-Z] through [A-Z]", visible)
        and re.search(r"swaps?|partners?|neighbours?|pairs?|order", visible, re.I)
        and not re.search(
            r"artificial bee|nectar|colony|employed bee|food source|onlookers?", visible, re.I
        )
    ):
        nuisance.add("opt-abc")
    # A string of item codes is not a request for a bee optimizer. A
    # fixed voting rule is distinct from inferring missing vote counts.
    if (row["mentions"].get("opt-abc") in {"ABC", "abc"}
            and re.search(r"前缀|项集|prefix|baskets?", visible, re.I)
            and re.search(r"频数|支持度|组合|frequen\w*|support", visible, re.I)
            and not re.search(r"蜂|蜜源|bees?|nectar|swarm|colony", visible, re.I)):
        nuisance.add("opt-abc")
    if (row["mentions"].get("stat-standardized-bounds") == "固定构成"
            and re.search(r"失联|失访|未响应|未答", visible)
            and re.search(r"最低和最高|上下界|最小和最大", visible)):
        nuisance.add("stat-standardized-bounds")
    if (re.search(r"固定.{0,12}(?:票|名次)|(?:votes?|shares?).{0,12}fixed", visible, re.I)
            and re.search(r"名次相加|相加.{0,15}名次|add .{0,16}ranks?|sum .{0,16}ranks?", visible, re.I)
            and re.search(r"谁出局|谁淘汰|淘汰谁|who (?:leaves|is eliminated)", visible, re.I)
            and not re.search(r"缺失|未知|反推|反演|界限|hidden|missing|bounds?|unknown|infer", visible, re.I)):
        if row["mentions"].get("inverse-rank-support") in {"bottom two", "末两名"}:
            nuisance.add("inverse-rank-support")
        if row["mentions"].get("inverse-share-bounds") == "vote shares":
            nuisance.add("inverse-share-bounds")
    # A training-only imputation statistic is an input to a validation
    # protocol. Retain an explicit request for the statistic itself.
    if (
        row["mentions"].get("stat-empirical-summary") in {"中位数", "median"}
        and re.search(r"填补|缺失|补值|imput|missing", visible, re.I)
        and re.search(r"验证|留出|封存|调参|held.out|hold.out|validation", visible, re.I)
        and re.search(r"查准|查全|召回率|precision|recall|false positives?", visible, re.I)
        and not re.search(r"(?:求|给出|计算).{0,6}中位数|(?:find|compute|give) (?:the )?median", visible, re.I)
    ):
        nuisance.add("stat-empirical-summary")
    if submitted or set(row["mentions"]) - nuisance:
        return False
    if any(r.get("upstream_task") for r in row["routes"]):
        return False
    if any(
        c["disposition"] == "REJECTED"
        and c["role"] != "contrast"
        and c["card_id"] not in {"sim-mm1", "sim-station-chain"}
        and c["card_id"] not in row.get("target_conflicts", {})
        for r in row["routes"]
        for c in r["candidates"]
    ):
        return False
    if any(c.get("limited_to") == "idealized_local_relation" for c in row["comparison_order"]):
        return False
    return True


def _consensus(row, text, eligible):
    """An optional second reading, never a waiver of hard input requirements."""
    from transfer_rank import ENABLED, assess, can_propose, _BLOCKING

    if (
        not ENABLED
        or not can_propose(text)
        or set(row["mentions"]) - _NUISANCE
        or row.get("transfer_review")
        or _QUOTE.search(text)
        or _BLOCK.search(text)
        or any(r["topic"] in _BLOCKING for r in row["routes"])
        or any(c["disposition"] == "REJECTED" for r in row["routes"] for c in r["candidates"])
    ):
        return None
    a = assess(text)
    from reconcile_target import _label_match

    if a and a.get("proposal") and not _label_match(a["proposal"], text):
        return None
    if not a or not a.get("proposal") or a["suggested"] != "solve" or a["strength"] < 0.69:
        return None
    cid = a["proposal"]
    existing = row["comparison_order"]
    if existing and existing[0]["card_id"] == cid:
        return None
    if existing and len(existing) >= 9:
        return None
    if a["terms"] < 11 or len(a["fragments"]) < 4 or not eligible(cid, text):
        return None
    # Where a directly supported explanation exists, keep it unless the
    # challenger has both a broad margin and independent mathematical support.
    if a["score"] < 0.205 or a["gap"] < 0.103:
        return None
    if max(t["end"] for t in a["fragments"]) - min(t["start"] for t in a["fragments"]) > 525:
        return None
    if sum(t["contribution"] >= 0.012 for t in a["fragments"]) < 3:
        return None
    from math_evidence import RULES, _witness, _SUBTASKS, _WEAK, _CONTEXT_GENERIC

    if existing and cid in _SUBTASKS.get(existing[0]["card_id"], ()):
        return None
    strict = any(
        e.get("support", {}).get("scope") in {"conjunction", "independent spans", "cross-checked cues"}
        for e in row.get("math_evidence", [])
    )
    # Match several gates from the same method relation. Never count one
    # word four times, even if it has four high-scoring variants.
    from itertools import combinations

    pieces = []
    for other, _, group in RULES:
        if cid != other:
            continue
        active = [g for g in group if g.search(text)]
        size = min(4, len(active))
        hard = strict and (a["gap"] < 0.17 or a["score"] < 0.3)
        if size < (3 if hard else 2) or size <= len(pieces):
            continue
        for sel in combinations(active, size):
            trial = _witness(text, sel, 0)
            if (
                trial
                and sum(
                    not (_WEAK.fullmatch(q["text"]) or _CONTEXT_GENERIC.fullmatch(q["text"]))
                    for q in trial
                )
                >= 2
            ):
                pieces = trial
                break
    if not pieces:
        return None
    return dict(
        card_id=cid,
        fragments=pieces,
        strength="conditional",
        signals=a,
        target=None,
        priority=None,
        rule=None,
    )


def refine(row, text, cards, facts, table, make_card, history_only):
    if not ENABLED:
        return
    # A ban on normalizing the output of a specified basis expansion
    # remains a veto on that transformation, not on the requested
    # unnormalized fit. Preserve the original excluded entry verbatim.
    plain_basis = (
        set(row.get("excluded_methods", {})) == {"eval-indicator-transforms"}
        and not facts
        and re.search(r"\bno normali[sz]ation of (?:the )?(?:hidden |unit )?outputs\b", text, re.I)
        and re.search(r"fixed hidden units|given basis|fixed cent(?:res|ers)", text, re.I)
        and not re.search(
            r"\b(?:do not use|no fitting|cannot|never|without fitting|only check|only audit)\b",
            text,
            re.I,
        )
    )
    authorized_view = row
    if plain_basis:
        authorized_view = dict(
            row,
            excluded_methods={},
            routes=[
                dict(
                    t,
                    candidates=[
                        v for v in t["candidates"] if v["card_id"] not in row["excluded_methods"]
                    ],
                )
                for t in row["routes"]
            ],
        )
    if not _unrestricted(authorized_view, facts, text):
        return
    from math_evidence import _SEP, _witness, AUXILIARY, VETO, EXTRA, OPERATIONS, _eligible_evidence
    from transfer_rank import _REQUIRED, _RIVAL_NEGATIVES

    from request_context import joinable

    if (
        _SEP.search(text)
        or "\f" in text
        or text != row["request"]
        or (("\n" in text or "\r" in text) and not joinable(text))
    ):
        return
    if re.search(
        r"\b(?:part|task|requirement|question)\s+(?:\d+|[a-z])\s*[:.)]|"
        r"第[一二三四五六七八九十百\d]{1,5}(?:小)?问|[;；]\s*(?:\d+[.)]|[A-Z][.)])",
        text,
        re.I,
    ):
        return
    restricted = {t["route"] for t in table["gaps"]}

    def eligible(cid, s, generic=False):
        if plain_basis and (generic or cid != "ml-rbf-network"):
            return False
        if (
            cid not in cards
            or cid in row.get("excluded_methods", {})
            or cid in row.get("target_conflicts", {})
        ):
            return False
        if row.get("target_conflicts") and generic:
            return False
        if cid in AUXILIARY or cards[cid]["kind"] not in ("model", "method"):
            if generic or cid not in DIRECT_ONLY:
                return False
        if any(
            c["card_id"] == cid and c["disposition"] == "REJECTED"
            for r in row["routes"]
            for c in r["candidates"]
        ):
            return False
        if cid in VETO and VETO[cid].search(s):
            # A different experiment can have its own time step or its own
            # interaction law. No waiver for hard input facts or user bans.
            from active_objective import allows_separate_setup
            if generic or not allows_separate_setup(cid, s):
                return False
        if (
            cid in _RIVAL_NEGATIVES
            and re.search(_RIVAL_NEGATIVES[cid], s, re.I)
            and (generic or cid != "ml-dbscan" or not re.search(r"coordinates?|坐标", s, re.I))
        ):
            return False
        if generic and (
            not _eligible_evidence(cid, s) or cid in _REQUIRED and not re.search(_REQUIRED[cid], s, re.I)
        ):
            return False
        if any(
            r["id"] in restricted and any(m["card"] == cid for m in r["methods"]) for r in table["routes"]
        ):
            return False
        if cards[cid]["family"] == "time-series" and (
            row["forecast_review"] == "INSUFFICIENT"
            or (
                (history_only(text) or row["forecast_review"] == "NOT_REQUESTED")
                and not (
                    not generic
                    and (
                        cid in {"ts-paired-lags", "ts-cointegration", "ts-adf-ljungbox"}
                        or (
                            cid == "ts-vecm"
                            and re.search(r"equilibrium (?:gap|error)|error.correction|偏离均衡|均衡误差|误差修正", s, re.I)
                            and re.search(r"rank|adjustment|response coefficient|秩|调整系数", s, re.I)
                        )
                        or (
                            cid in {"ts-var", "ts-vecm", "ts-naive", "ts-arma", "ts-seasonal-naive"}
                            and not history_only(text)
                            and re.search(
                                r"\b(?:next|forecast|forecasting|project|tomorrow)\b|后续|明天|明年|下周|下一|预报",
                                s,
                                re.I,
                            )
                        )
                        or (
                            cid == "ts-path-forecast"
                            and not history_only(text)
                            and re.search(r"forecast|future|proposal|预测|预报|候选路径", s, re.I)
                        )
                        or (
                            cid in {"ts-gm11", "ts-gm21", "ts-mgm-ago-white", "ts-gm1n"}
                            and not history_only(text)
                            and re.search(
                                r"estimat|forecast|predict|next|reconstruct|project|还原|估计|预测|外推|差回.{0,12}(?:周|期|月)|原序列",
                                s,
                                re.I,
                            )
                        )
                    )
                )
            )
        ):
            return False
        return True

    note = probe(text, _witness, eligible)
    from active_objective import alternatives, fixed_contrast

    # An explicitly fixed policy, excluded effect, or requested fallback
    # can be a different operation from the one mentioned in the setup.
    fixed = []
    for target_id in alternatives():
        fixed_spans = fixed_contrast(target_id, text)
        if fixed_spans and not _BLOCK.search(text) and eligible(target_id, text):
            fixed.append(
                dict(
                    card_id=target_id,
                    fragments=fixed_spans,
                    strength="direct",
                    target=[fixed_spans[-1]["start"], fixed_spans[-1]["end"]],
                    rule=None,
                    condition="fixed_comparison",
                )
            )
    if len(fixed) == 1:
        note = fixed[0]
    elif len(fixed) > 1:
        return
    # A full supplied operator can disagree with a broad proposal.
    # In this case, require agreement on the suffix before retaining it.
    if not fixed and (not row.get("transfer_review") or note):
        from reconcile_target import reconsider

        proposal = reconsider(text, row, note, lambda c, s: eligible(c, s, True))
        if proposal:
            note = proposal
    before = row["comparison_order"]
    head = before[0]["card_id"] if before else None
    if not note and not row.get("target_conflicts"):
        note = _consensus(row, text, lambda c, s: eligible(c, s, True))
    if not note or note["card_id"] == head:
        if note and note.get("displaced_direct"):
            row["operator_corroboration"] = note
        return
    cid = note["card_id"]
    existing = next((m for m in before if m["card_id"] == cid), None)
    linked = [m for r in row["routes"] for m in r["candidates"] if m["card_id"] == cid]
    # Do not restore a dropped decision, a relaxation or a diagnostic.
    # A catalog search hit carries no decision. An independent operation
    # must match in full to add a separate, auditable route for that card.
    catalog_only = (
        note["strength"] == "direct" and bool(linked) and all(m["role"] == "lookup_only" for m in linked)
    )
    eligible_baseline = (
        existing
        and existing["role"] == "baseline"
        and note["strength"] == "direct"
        and cid
        in {"ts-seasonal-naive", "ts-naive", "inverse-tikhonov", "sim-markov", "stat-empirical-summary"}
    )
    # The requested deliverable can itself be an evaluation measure. A
    # forecasting route may list the same operation only as a diagnostic.
    # Retain the diagnostic with its original role and add a separate item
    # only when the measurement is independently supported.
    direct_measure = (
        cid in SPECIFIC
        and note["strength"] == "direct"
        and all(m["role"] in ("lookup_only", "diagnostic") and not m["failed"] for m in linked)
    )
    if (linked and existing is None and not (catalog_only or direct_measure)) or (
        existing and existing["role"] != "candidate" and not eligible_baseline
    ):
        return
    if existing is None and len(before) > 12 and not direct_measure:
        return
    if row.get("transfer_review") and note["strength"] != "direct":
        return
    if row.get("resource_review") and note["strength"] != "direct":
        return
    required = _required(cid, table, OPERATIONS, EXTRA)
    if cid in SPECIFIC:
        required = sorted(
            set(required)
            | {key for m in linked for key, label in table["facts"].items() if label in m["missing"]}
        )
    card = cards[cid]
    item = make_card(card, required, facts, "candidate", table["facts"])
    if item["failed"] or item["role"] != "candidate":
        return
    warning = (
        "先核本问所求量、实际可用的输入及边界。"
        if note["strength"] == "direct"
        else "仅供辨别相近方法。用词与局部关系不能代替完整的建模条件。"
    )
    missing = [*item["missing"], *card["minimum_data"][:1], warning]
    if existing:
        updated = dict(existing)
        updated["missing"] = list(dict.fromkeys([*existing["missing"], *missing]))
        updated["disposition"] = "CONDITIONAL"
        for r in row["routes"]:
            if r["topic"] == existing["topic"]:
                for m in r["candidates"]:
                    if m["card_id"] == cid:
                        m.update(disposition="CONDITIONAL", missing=list(updated["missing"]))
    else:
        from math_evidence import _as_text

        topic = "quantity-" + cid
        item.update(
            disposition="CONDITIONAL",
            missing=list(dict.fromkeys(missing)),
            limited_to="quantity_comparison",
        )
        row["routes"].append(
            dict(
                topic=topic,
                patterns=[],
                upstream_task=None,
                output_types=[],
                matched=[m["text"] for m in note["fragments"]],
                candidates=[item],
                first_check=card["verification"][0]["method"],
                baseline=card["baseline"],
                fallback=_as_text(card["fallback"]),
            )
        )
        updated = dict(topic=topic, **item)
    from quantity_families import DIGEST as family_digest

    note.update(
        family_sha256=family_digest,
        previous_first=head,
        conditions=required,
        check=card["verification"][0]["method"],
        source_sha256=DIGEST,
    )
    row["operator_review"] = note
    row["comparison_order"] = [updated, *(c for c in before if c["card_id"] != cid)]
    row["work_review"] = "CANDIDATES"
    row["gaps"] = [
        s for s in row["gaps"] if "未匹配到结构化路线" not in s and "未匹配到模型路线" not in s
    ]
    row["gaps"].append(warning)
