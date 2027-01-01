"""Resolve soft topic ambiguity when a fixed alternative is the actual target.

The caller must retain hard vetoes on declared input, rejected methods, missing
data, release clocks and separate writing work. Each variant identifies both
an output and a restriction distinguishing the local baseline.
"""

from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import re

DIGEST = sha256(Path(__file__).read_bytes()).hexdigest()

_RULES = {
    "ml-xgboost": (
        r"分裂.{0,10}(?:净收益|增益)|(?:split|splitting) (?:gain|benefit)",
        r"当前预测|current prediction|逐轮加树|successive trees",
        r"一阶导|梯度|first.derivative|gradient",
        r"二阶导|二阶近似|second.derivative|second.order|hessian",
        r"叶子.{0,5}代价|叶值平方|leaf (?:cost|penalty)|penalty per leaf",
    ),
    "ml-knn": (
        r"local (?:model|baseline|benchmark)|局部基准",
        r"closest|nearest|距离最近",
        r"distance|距离",
        r"equal weights?|同权|等权",
        r"settings|readings|points|measurements|记录|观测|读数",
    ),
    "stat-standardized-bounds": (
        r"最低和最高|上下界|最小和最大|sharp bounds|minimum and maximum",
        r"失联|失访|未响应|未答|non.response|missing outcomes?",
        r"各自分母|完整分母|全体报名|full denominators?|original totals?",
        r"固定构成|共同构成|固定比例|统一权重|fixed composition|common weights?",
        r"各组|两组|分层|strata|groups?",
    ),
    "opt-calibrated-box": (
        r"最坏(?:支出|费用|成本)|(?:worst|highest).{0,16}(?:net expenditure|net cost)",
        r"只用.{0,14}(?:范围|区间|上下界)|using only .{0,23}(?:bounds|intervals|ranges)",
        r"独立变动|独立变化|任意组合|vary independently|any combination",
        r"角点|上界|下界|corners?|endpoints?",
        r"回售|卖回|出售|负数|resale|sell back|negative",
    ),
    "mech-steady-bar": (
        r"steady state|very long time|长期稳态|充分长时间",
        r"hottest|maximum temperature|最高温",
        r"(?:both|each) end\w*|两端|每端",
        r"heat|热量|热流",
        r"conductivity|导热系数",
    ),
    "mech-logistic-growth": (
        r"continuous\w*|连续(?:培养|生长|时间|繁殖|种群)",
        r"per animal|per.capita|单位.{0,8}量|人均|每只",
        r"(?:growth|net) rate|net growth|增加|增速|增长",
        r"空余|承载|上限|linearly|carrying capacity",
        r"first time|when|何时|多久|实际时间",
    ),
    "stat-ols": (
        r"(?:same|equal) (?:influence|weight)|unweighted|同等权重|等权|一视同仁",
        r"squared (?:vertical )?(?:errors?|residuals?)|残差平方|误差平方",
        r"intercept|straight line|linear regression|截距|直线|线性回归",
        r"coefficient\w*|slopes?|斜率|系数",
    ),
    "stat-lasso": (
        r"(?:sum|adds? up|penal\w*).{0,28}absolute|只惩罚.{0,8}绝对值|绝对值之和",
        r"slopes?|coefficients?|系数|斜率",
        r"squared (?:residuals?|errors?)|平方误差|残差平方",
        r"fitted coefficients?|remove|discard|稀疏|舍弃|去掉|删去|变量筛选",
    ),
    "ml-grnn": (
        r"every training|all (?:rows?|samples?|points?)|每个训练|全部训练",
        r"exp\(|gaussian|bell.shaped|高斯",
        r"distance|距离",
        r"weighted average|constant output|sum of weights|权重总和|常数输出",
    ),
    "ml-adaboost": (
        r"(?:re.?weight|more attention to mistakes)|样本加权|提高错分|重赋权",
        r"half (?:the )?log|对数.{0,12}一半",
        r"exponential|指数",
        r"(?:new|next|updated) (?:training |sample )?weights?|更新.{0,10}权重|下轮权重",
    ),
    "ts-seasonal-naive": (
        r"same (?:day of (?:the )?week|weekday|month|shift|slot)|对应时段|同期|同一星期几|同一场次",
        r"latest observed|most recent|last available|上周|上个月|最近一轮",
        r"inherits?|repeat|copy|reuse|沿用|照搬|重复|依次复制",
        r"coming|week ahead|next|forecast|预测|下周|明天",
    ),
    "ts-var": (
        r"只凭|只用|仅以|uses? (?:only|just)|using (?:only|just)|solely",
        r"略去水平|不带水平|排除水平|ignore (?:the )?levels?|without (?:the )?level terms?|(?<=just the )stationary(?= (?:changes|differences))",
        r"变化|增量|差分|changes?|differences?",
        r"联立|向量|both|joint|vector",
        r"递推|预测|recur\w*|forecast\w*",
    ),
    "num-bisection": (
        r"halv\w*|二分|减半",
        r"surviv\w*|retained|保留|剩余",
        r"midpoint|中点",
        r"endpoint\w*|opposite signs?|端点|异号",
        r"accuracy|worst.case|width|误差|精度|宽度",
    ),
    "opt-lp": (
        r"免(?:开机|启用|启动|固定)费|waive.{0,10}(?:start|fixed)|basic charges alone|only variable charges",
        r"免(?:磨损|二次|附加|额外)费|no wear|continuous quantities|only linear costs",
        r"基础|按吨|每吨|per (?:unit|ton)|marginal|linear cost",
        r"分配|分几|分摊|allocation|allocate|shipments?",
        r"最低|最少|lowest|minimi\w*|unused capacity",
    ),
    "stat-conformal-box": (
        r"(?:common|shared|single) (?:scale|radius|quantile)|共同半径|统一半径|统一倍数",
        r"calibration|校准",
        r"order statistic|extra rank|有限样本|顺序量",
        r"coverage|概率|覆盖",
        r"together|simultaneous|joint|同时|联合",
    ),
    "inverse-identifiability": (
        r"refit|re.?optimi\w*|重新拟合|重新估计",
        r"each fixed|each candidate|逐一固定|每个候选",
        r"near\w* flat|flat curve|minimum|平坦|接近最小|最小值",
        r"residual|likelihood|残差|似然",
        r"determined|uncertaint\w*|which values|all rates|能否辨识|范围|可接受",
    ),
    "sim-finite-source": (
        r"(?:只修|只为|仅限|只看).{0,12}(?:设备|仪器|机器|机组)|only (?:the )?(?:registered|internal|private)|private shift only",
        r"故障|失效|fails?|breaks? down",
        r"正常工作|运行时|在用|operating|healthy",
        r"恢复|修好|return\w*|repair\w*",
        r"停用|维修数|故障总|失效总|out of service|number down|failure intensity",
    ),
    "stat-poisson": (
        r"without .{0,17}(?:effects?|mixing|heterogeneity)|no .{0,12}(?:effects?|heterogeneity|random rate)|"
        r"关掉.{0,8}差异|差异.{0,6}关掉|无个体效应|忽略.{0,10}(?:差异|异质性|随机效应)|取消.{0,7}随机",
        r"constant rate|fixed rate|固定速率|恒定速率|强度恒定",
        r"count likelihood|count distribution|rates? and their ratio|计数回归|零次|次数概率",
    ),
    "sim-markov": (
        r"(?:servic\w*|repair\w*|maintenance) disabled|takes? no action|no (?:visits?|interventions?|repairs?|maintenance|action) at all|always use the same|under a fixed policy|不采取动作|固定策略|都不维护|始终不",
        r"distribution|probabilit\w*|state|likely|fraction|分布|状态",
        r"long.run|from now|steady.state|长期|稳态|概率分布",
    ),
    "ts-arma": (
        r"no differencing or seasonal|without differencing or seasonality|forecasts? of the .{0,16}itself|不需要差分和季节|无需差分也无季节",
        r"stationary|fitted coefficients?|平稳|模型系数",
        r"shock|innovation|surprise|新息|冲击",
        r"conditional mean|mean forecast|conditional expectation|条件均值|均值预测",
    ),
    "ts-naive": (
        r"only (?:the )?(?:latest|last) (?:published |available |released )?(?:value|level|reading)|carry .{0,34}(?:latest|last|current).{0,32}forward|hold .{0,23}(?:latest|last).{0,20}fixed|"
        r"(?:最后一次|最近一次|最新).{0,15}(?:沿用到|原样照搬|保持不变|一直用)|(?:均|都|只)沿用(?:最后一次|最近一次|最新)(?:实测|观测|记录)",
        r"no.change|unchanged|regardless of|no updates?|每天|直到再|不更新|原样|不变|一直延续|保持原值",
        r"next|forecast|ahead|未来|预报|下周|预测",
    ),
}
_DENIAL = re.compile(
    r"\b(?:do not|never|don't|must not|not allowed|without using|only check)\b|"
    r"不允许|只核|只查|不得|不许|不要采用|不能用|禁用|未提供",
    re.I,
)
_STOP = {
    "ml-xgboost": r"袋外预测|只算袋外|out.of.bag (?:prediction|error)|majority vote",
    "ml-knn": r"distance.weighted|inverse.distance|weighted by distance|按距离加权|反距离|推导后验",
    "stat-standardized-bounds": r"只用已知|点估计|给出单个|complete.cases? only|point estimate",
    "opt-calibrated-box": r"求.{0,8}覆盖率|校准区间|求.{0,8}分位数|estimate .{0,8}coverage|compute .{0,10}quantile",
    "mech-steady-bar": r"after .{0,8}steps?|first step|transient response|第.{0,4}步|暂态响应",
    "mech-logistic-growth": r"first generation|next generation|after.{0,12}generations?|下一代|每代更新|每日整代|两代后",
    "stat-ols": r"inverse.variance|twice .{0,16}variance|precision.weight|按方差|方差倒数",
    "stat-lasso": r"squared (?:slopes?|coefficients?)|squares? of (?:the |their )?(?:coefficients?|slopes?)|both penalties|ridge|elastic.?net|系数.{0,4}平方|两种惩罚",
    "ml-grnn": r"only .{0,10}nearest|nearest .{0,12}only|只取最近|选最近",
    "ml-adaboost": r"majority (?:vote|of)|out.of.bag|多数表决|袋外",
    "ts-seasonal-naive": r"(?:median|mean|average) .{0,20}(?:weekday|same day)|weekly median|backtest|比较误差|中位数|平均值",
    "ts-var": r"(?:include|add|retain).{0,20}(?:correction|deviation|gap)|(?:同时|另).{0,8}(?:加入|包含|保留).{0,10}(?:纠偏|长期偏离)",
    "num-bisection": r"(?:calculate|perform|use).{0,12}(?:newton|tangent step)|用牛顿|求切线",
    "opt-lp": r"must be (?:integers?|whole|binary)|choose (?:sites|which)|必须整数|只能整|决策开关|须选择",
    "stat-conformal-box": r"worst (?:case )?(?:cost|expense)|净支出|最低成本",
    "inverse-identifiability": r"fit.{0,18}once only|只拟合一次",
    "sim-finite-source": r"on the walk.in shift|for the public|只算外部|只算开放",
    "stat-poisson": r"(?:estimate|calculate|give|derive).{0,30}(?:overdispersion|mixed rate|unconditional variance)|"
    r"(?:求|估计|拟合).{0,14}(?:过度离散|无条件方差|随机强度)",
    "sim-markov": r"optimi[sz]e|(?:which|best|optimal) (?:policy|action)|最优策略|选择最优|怎么做",
    "ts-naive": r"what .{0,12}(?:trend|updated level|moving average)|(?:求|预测).{0,10}(?:新水平|加权平均|同星期几)",
    "ts-arma": r"prediction interval|forecast the variance|variance forecast|波动率预测|预测区间",
}


@lru_cache(maxsize=1)
def _compiled():
    return {k: tuple(re.compile(s, re.I) for s in groups) for k, groups in _RULES.items()}


def allows_separate_setup(card_id, text):
    """A request for one limiting regime can follow a different experiment."""
    if card_id not in {"mech-logistic-growth", "mech-steady-bar"}:
        return False
    if not fixed_contrast(card_id, text) or re.search(
        r"not permitted|do not|cannot|never|avoid|not allowed|不(?:允许|采用|使用)|禁止|不得|不要|不能用|不考虑.{0,6}连续",
        text, re.I,
    ):
        return False
    if card_id == "mech-steady-bar":
        return bool(
            re.search(r"separate (?:cooling|transient|heating) (?:test|trial)|另一.{0,5}(?:降温|暂态)试验",text,re.I)
            and re.search(r"(?:heater|source|power).{0,24}(?:very long time|steady state)|稳态最高温",text,re.I)
            and not re.search(r"also (?:advance|calculate)|for the transient|同时求|瞬态温度",text,re.I)
        )
    return bool(
        (
            re.search(r"separate .{0,30}(?:trial|case|experiment)",text,re.I)
            and re.search(r"for the isolated .{0,50}continuous",text,re.I)
            and not re.search(r"(?:find|derive|calculate).{0,45}(?:predator|interaction)",text,re.I)
        ) or (
            re.search(r"没有.{0,5}(?:和|或)捕食|无捕食",text)
            and re.search(r"(?:选|做|采用|考察|研究|分析|只看).{0,7}连续",text)
            and not re.search(r"求.{0,8}(?:整代|两种|离散)|每代更新|单位.{0,7}捕食率",text)
        )
    )


def alternatives():
    """Stable inspection order, independent of the classifier's proposal."""
    return tuple(_RULES)


def fixed_contrast(card_id, text):
    """Return only original spans. No inferred positive facts."""
    if card_id not in _RULES or not isinstance(text, str) or not 20 <= len(text) <= 1300:
        return []
    if (
        _DENIAL.search(text)
        or re.search(_STOP[card_id], text, re.I)
        or not re.search(r"[?？]|请|算|求|找出|估计|推导|给出|\b(?:give|estimate|find|derive|solve|obtain|identify|evaluate|determine|compare|fit|show|predict|compute|report|calculate|select|build|forecast|write|use)\b",text,re.I)
        or re.search(r'[“”"「」『』]|\n\s*\n|\f|第二问|分别求|also (?:compute|estimate|fit)', text, re.I)
    ):
        return []
    from math_evidence import _NEGATED

    chosen = []
    for pattern in _compiled()[card_id]:
        found = next(
            (
                m
                for m in reversed(list(pattern.finditer(text)))
                if not _NEGATED.search(text[max(0, m.start() - 30):m.start()])
                and all(m.start() >= e["end"] or m.end() <= e["start"] for e in chosen)
            ),
            None,
        )
        if found is None:
            return []
        chosen.append(dict(start=found.start(), end=found.end(), text=found[0]))
    chosen.sort(key=lambda z: z["start"])
    if (
        chosen[-1]["end"] >= 0.60 * len(text)
        and chosen[-1]["end"] - chosen[0]["start"] <= 525
        and any(e["start"] > 0.40 * len(text) for e in chosen)
    ):
        return chosen
    return []
