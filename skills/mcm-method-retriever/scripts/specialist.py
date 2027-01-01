"""Independent equation-based comparison for underrepresented, explicitly defined operations.

Only in plain short queries. The instrument is an optional second pass and
keeps the screening order intact. A single complete mathematical signature
may propose an alternative for comparison. No label, corpus ID, exam order,
search query, reader output or glossary can nominate an operation.
"""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve()
sys.path.insert(0,str(HERE.parent))
import target_review as first_read
from target_review import LIB, TASKS, CHECK_ONLY, joinable, mixed_scope, _QUOTES, _witness
from intake import standalone, read_file
from query_models import version_conflict
from math_evidence import VETO
from task_scope import history_only

DIGEST=sha256(HERE.read_bytes()).hexdigest()
# Require explicit mathematical operands: never accept a word family as
# a classifier. Capture the raw word spans rather than rewriting the query.
RELATIONS=r"""
ml-rnn / h\s*(?:ₜ₋₁|[({\[]\s*[tikn]\s*[−–-]\s*1|_\{?[tikn][−–-]1)|previous hidden|preceding state|last hidden|上一步.{0,6}状态|前一.{0,8}状态|上一.{0,6}隐 / tanh|relu|positive part|rectifi\w*|max\s*\(\s*0|激活|正部|双曲|负.{0,3}置零 / inputs?|steps?|tick\w*|samples?|shared|sequences?|initial|state|初值|输入|每拍|每步|片段|共用|共享|初始|输出 / h\s*(?:₀|ₜ|[({\[]0|_0)|output|readout|update|gradient\w*|state|hidden|读出|递推|状态|输出|梯度|导数
ml-rnn / h\W*(?:new|next|t|ₜ|[({\[]t)|hidden|running state|内部量|初始状态|末状态|隐状态|隐藏|状态更新 / feedback|ungated|hidden|recurrent|previous|re.?set|carry|same .{0,10}update|先乘|递推|清零|重置|递归|末态|传给|前一|上次 / state\w*|steps?|sequences?|traces?|streams?|time\W*steps?|批次|分段|步|拍|时刻|时间|序列 / tanh|relu|positive part|rectifi\w*|max\s*\(\s*0|激活|正部|双曲|负.{0,5}置零
ml-mlp-bp / hidden|hidden units?|隐单元|隐层|隐藏|隐含|中间单元|全连接 / sigmoid|logistic|tanh|activat\w*|relu|max\s*\(\s*0|positive part|exp\(|激活|整流|双曲|取正|正部 / derivativ\w*|gradient|backpropagat\w*|chain rule|descent|differentiat\w*|反传|反向|梯度|导数|求导|偏导|链式|下降 / squared error|loss|objective|readout|output|targets?|cross.entropy|真值|目标|输出|误差|交叉熵|损失|读出
ml-rbf-network / distance.based units?|距离激活 / fixed|bank|cent(?:res?|ers?)|固定|中心 / activations?|basis|激活 / readout|output|weights?|coefficients?|输出|权重 / linear|normal equations?|least squares|最小二乘|线性
ml-rbf-network / cent(?:re|er)\w*|unit.{0,26}location|中心|基函数 / gaussian|bell|exp\s*\(|radial|高斯|径向 / widths?|scales?|bandwidth|spread|radii|standard deviation|s²|s\^2|宽度|半径|尺度|标准差 / bias|output|weights?|offset|linear|coefficients?|intercept|readout|拟合|线性|输出|截距|权重|权值|系数|偏置|常数 / input|units?|basis|distance|cent(?:res?|ers?)|曲线|样本|隐单元|距离|中心|响应
ml-rvm / precisions?|inverse variance|精度|方差倒数 / gaussian|normal|高斯|正态 / basis|design|weights?|columns?|coefficients?|基函数|设计|基矩阵|基列|系数|权重|各权|列 / posterior|evidence|marginal|effective|后验|边际|证据|有效自由度|有效参数 / variance|noise|error|obser\w*|均值|观测|误差|方差|噪声
ml-lightgbm / tree\w*|boost\w*|leaves|leaf|树|叶 / bins?|binned|sparse|bucket\w*|histogram|exclusive|sparsity|compressed|bundl\w*|稀疏|分桶|互斥|非零|直方|分箱|每格|直方格|按桶|标记.{0,8}不同时|压缩 / gradient|residual\w*|sample\w*|improvement|gain|split|误差|分裂|残差|梯度|增益|收益 / train\w*|fit\w*|build|predict\w*|grow\w*|tree ensemble|compar\w*|预测|训练|验证|留出|方案|流程|评估|早停|拟合 / leaf|leaves|step|weight\w*|small\w*|larg\w*|learn\w*|sample\w*|叶|权|还原|保留|最大的|抽样|抽取
ts-gm21 / X\s*(?:″|''|′′)|second.order|second derivative|曲率|二阶 / cumulat\w*|accumulat\w*|running totals?|partial sums?|累[加积计]|总量 / end.?point\w*|terminal|boundar\w*|last|final|both ends|首末|首尾|端点|两端|末[个期尾项值端]|边值|X\s*\(\s*\d+\s*\) / first|X\s*\(\s*0\s*\)|raw|initial|differences?|increments?|given|第[一1]|首|原量|初值|差分|还原|增量
ts-gm21 / first differences?|原量.{0,10}减|相邻差|初阶差分|一阶差分|Δ\w* / cumulat\w*|accumulat\w*|running totals?|累[加积计] / midpoints?|mean|background|average|均值|平均|中点 / endpoint\w*|boundar\w*|both ends|last total|terminal|二阶|首末|首尾|边值|末端|两端 / design|equation|rank|regress|fit|matri\w*|方程|拟合|矩阵|识别|估计|秩
ts-gm1n / cumulat\w*|accumulat\w*|running (?:sum|total)\w*|sum each|累[加积计]|逐项相加 / drivers?|exogenous|external|inputs?|feed|supply|weather|fuel|demand driver|驱动|投入|投料|外部|辅料|输入|原料|外生|到访 / forecast|predict|projection|next|response|recur\w*|output|advance|next period|future|预测|递推|外推|产出|产量|输出|响应|下[一班期周月]|未来|求解|原序列|原量 / midpoint\w*|average\w*|adjacent|previous|consecutive|/2|half|两期|均值|相邻|平均|中点|本期与上期 / coefficient\w*|estimate|regress\w*|relation|fits?|solve|equation|[=＝]|估计|递推|拟合|系数|最小二乘|等于
ts-mgm-ago-white / (?:four|4)[ -](?:[\w-]+[- ]){0,2}(?:streams?|columns?|channels?|series|components?|variables?|dimensional|dimensions?|measurements?|signals?)|四(?:个(?:通道|序列|变量|分量)|维|通道|路|项|条|列|行)|4(?:个(?:通道|序列|变量)|维|路|行|项|列|条)|X[₄4] / cumulat\w*|accumulat\w*|running (?:column )?totals?|partial sums?|累[加积计]|逐列相加 / coupled|joint|matrix|sparse|system|fourth|each row|intercept\w*|row by row|equation\w*|first row|联立|联合|矩阵|稀疏|零结构|分量|逐行|各行|四行|按行|分行|方程|[a-z][₁₂₃₄]′|ax\s*\+ / raw|increments?|midpoint|averages?|exponential|first|differences?|[a-z][₁₂₃₄]′|增量|原量|均值|向量|指数|相邻|初始|首[个条期]
ml-boosting-components / relevance|discount|rank\w*|priority|retrieval|query|检索|排序|折损|折扣|相关度 / swap\w*|pair\w*|exchange|互换|交换|成对|偏好对 / gradient\w*|loss|curvature|second.order|梯度|导数|曲率|对数损失|一阶 / weight\w*|update\w*|gain|hessian|leaves|leaf|权|收益|更新|叶|二阶
ml-boosting-components / storage|merge|lossless|encoding|summary|compression|sketch|summar\w*|pack\w*|编码|合并|分箱|压缩|摘要|切分 / weights?|weighted|curvature|sparse|columns?|features?|non.?zero|权重|稀疏|非零|特征|累计|权值 / rank\w*|cumulative|quantile\w*|bin\w*|cut\w*|collision\w*|conflict\w*|overlap|non.?zero|exclusive|offset\w*|分位|中位|冲突|重叠|互斥|偏移|分箱|候选边界 / tree\w*|shard\w*|column\w*|summar\w*|cut\w*|buckets?|split|列|分片|机器|子表|树|结点|叶|档位|门槛|边界|切点
ml-boosting-components / stump\w*|tree\w*|树|树桩 / leaf|leaves|叶 / refit|re.?optimi[zs]e|re.?estimat\w*|joint\w*|existing|old weights|重新优化|重估|联合优化|锁定|固定旧|重拟合 / penalty|regular\w*|squared|loss|正则|损失|惩罚|残差平方
ml-tabpfn4 / pretrained|pre.trained|frozen|fixed weights|pinned checkpoint|预训练|固定权重|冻结 / labeled|labelled|features?|context|带标签|已标注|上下文|特征|参考行|示例 / rows?|table|tabular|新行|表格|样本表|训练表 / probability|probabilities|class\w*|predict\w*|quantile\w*|regress\w*|输出|预测|概率|分类|回归|分位
ts-chronos3 / pretrained|pre.trained|frozen|zero.shot|预训练|固定权重|冻结 / quantile\w*|percentile\w*|pinball|interval|分位|区间 / forecast\w*|predict\w*|预测|外推 / patch\w*|time.series|leads?|future|horizon|序列|时序|未来|切片|分块|步长
"""
_PREVIOUS=(
    r"(?:\b(?:previous|preceding|last) (?:hidden )?(?:state|output)|"
    r"h\s*(?:[ₜₖ]₋₁|[({\[]\s*[tikn]\s*[−–-]\s*1|_\{?[tikn][−–-]1)|"
    r"前[一时个].{0,5}隐|上一.{0,5}状态|状态.{0,6}跨|末状态|前一状态|反向时间)"
)
_FIXED_WORD=re.compile(
    r"\b(?:only|just) (?:review|inspect|check|rewrite|draft|verify|translate|format)|"
    r"\b(?:write|draft|prepare|turn|compose|polish).{0,35}\b(?:caption|paragraph|letter|"
    r"article|note|report|executive summary|memo|slide|description|poster)\b|"
    r"只(?:核查|复核|核对|查|写|翻译|改写|整理|逐项指出|检查|组织)|仅(?:核|查|整理|写)|"
    r"(?:整理|压缩|写|改|转写|编写|配)(?:成|为).{0,12}(?:报告|图注|文字|正文|说明|摘要|句|中文|英文)|"
    r"说明书|演示稿|核对日志|复核|校对|判断.{0,12}(?:主张|声明|说法|现有|结论)|忠实于|已有结论|"
    r"不(?:计算|许求解|进行拟合|重算|补算|重新建模)|禁止|不允许|不得|仅作|不用求|不再求",re.I)
_METHOD_BAN=re.compile(
    r"\b(?:do not|don't|must not|never|avoid|not allowed to|without)\s+(?:use|fit|train|apply|run|"
    r"solve|forecast|infer|derive|estimate|model|calculate|compute|predict|using|fitting|training)\b|"
    r"禁用|不采用|不使用|不选用|不应使用|不可用|请勿|不准|别用|不能用|不要(?:使用|预测|计算|估计|求|做|拟合)|"
    r"无数据|样本不足|缺少.{0,10}(?:输入|数据|观测)|没有给出数据|no data|missing input|not enough data",re.I)
_BOUNDARY=re.compile(
    r"(?i)(?:^|[\n。；!?]\s*)(?:part|task|problem|question)\s*[a-z0-9][.:\)]|"
    r"^\s*(?:第.{1,4}[问题]|[a-z0-9][.)]\s+)|\n\s*\n|[\f\v]|"
    r"请另|另外.{0,8}(?:求|计算|预测)|另一个问题|another (?:question|task)|\balso (?:fit|estimate|solve|forecast)\b")
_VETO={
    "ml-rbf-network":r"divide .{0,43}by .{0,27}(?:sum|total)|summed (?:weights|responses)|"
       r"normaliz\w* (?:weighted |kernel )?average|every training (?:row|point) (?:is|becomes)|"
       r"(?<!不)(?<!能)(?<!要)除以.{0,13}(?:和|总)|权重归一|归一化加权平均|概率密度|分类投票",
    "ml-rnn":r"forget gate|input gate|reveal gate|retain gate|cell state|state transition matrix|output lags?|emission|feed.?forward|"
       r"遗忘门|输入门|细胞|状态转移概率|发射概率|历史输出作为|历史输出和外部|输出回到输入",
    "ml-mlp-bp":r"hold .{0,20}hidden weights? fixed|random hidden|frozen hidden|fixed hidden|"
       r"froze (?:them|the hidden)|sampled units|hidden units? .{0,12}(?:at random|randomly)|固定响应中心|距离平方|中心.{0,12}宽度|随机隐|隐单元.{0,10}(?:冻结|锁住)|随机抽好|冻结隐|径向|小波|wavelet|radial|cos\(|"
       r"recurrent|cell state|forget gate|遗忘门|循环反馈|自回归|"+_PREVIOUS,
    "ts-gm1n":r"无(?:外部|外生|其他|任何)?驱动|单一序列|没有(?:其他|外部|外生)?输入|only one .{0,20}(?:output|series)|single series|no (?:\w+ ){0,2}(?:inputs?|drivers?)|"
       r"no external|without .{0,18}(?:driver|input)|no exogenous|univariate|单变量|无外部|没有驱动|不含驱动|二阶|[xX]″|second.order|四路|四维|四列|four (?:series|streams|channels)",
    "ml-lightgbm":r"without (?:binning|sampling)|unbinned|no (?:column|row) sampling|不抽样|不分桶|随机森林|random forest|fixed tree structure|only .{0,13}(?:summary|component)",
    "ml-rvm":r"all weights have the same precision|common prior precision|卡尔曼|状态转移|kalman|dynamical system|共同精度|共用精度",
    "ts-mgm-ago-white":r"single.output|single response|one response|单响应|唯一输出|只预测第一",
}
_BARRIER={"dependencies","output_types","declared_facts","excluded_methods","knowledge_gaps","split_review",
          "operation_conflicts","structure","physical_baselines","communication_output","deliverables",
          "source_anchor","acceptance","decision_structure","resource_review"}


@lru_cache(maxsize=1)
def rules():
    result=[]
    for raw in RELATIONS.strip().splitlines():
        cid,*groups=raw.split(" / ")
        result.append((cid,tuple(re.compile(p,re.I) for p in groups)))
    return tuple(result)


@lru_cache(maxsize=1)
def catalog():
    return {c["id"]:c for c in json.loads((LIB/"assets/catalog.json").read_bytes())["cards"]}


def proposals(row):
    """Return original disjoint spans; do not infer version or extend a project contract."""
    s=row["request"]
    if (row.get("kind")!="unspecified" or row["work_review"] not in ("CANDIDATES","MANUAL_REVIEW")
            or row["forecast_review"]=="INSUFFICIENT" or not 26<=len(s)<=1300
            or any(row.get(k) for k in _BARRIER)
            or _BOUNDARY.search(s) or mixed_scope(s)):
        return {}
    words=_QUOTES.sub(lambda t:" "*len(t[0]),s)
    # A direction to condition only on a visible history rules out
    # look-ahead; it is not a prohibition on a particular forecast family.
    ban_text=re.sub(r"without using (?:the |any )?future (?:outputs?|values?|labels?)\b",
                    " ",words,flags=re.I)
    evaluation_only=bool(re.search(r"pre.?train\w*|frozen|checkpoint|预训练|已冻结",words,re.I)
                         and re.search(r"without fitting (?:on|its weights|weights|new weights)",words,re.I))
    if evaluation_only:
        ban_text=re.sub(r"without fitting (?=on|its weights|weights|new weights)"," ",ban_text,flags=re.I)
    if (not joinable(ban_text) or _FIXED_WORD.search(words) or _METHOD_BAN.search(ban_text)
            or not first_read._ASK.search(words)):
        return {}
    found={}
    denied=set(row.get("target_conflicts",{}))
    denied.update(c["card_id"]for r in row["routes"]for c in r["candidates"]if c["disposition"]=="REJECTED")
    multi=bool(re.search(
        r"four[ -](?:[\w-]+ ){0,3}(?:series|channels?|streams?|columns?|variables?|components?)|"
        r"四(?:维|路|列|行(?:可用|支撑|允许|仅|只|系数)|通道|条.{0,9}序列|个(?:通道|变量|序列))|x[₄4]′",words,re.I))
    radial=bool(re.search(r"hidden units?|distance.based|output (?:weight|bias)|basis|radial|"
                           r"activations?|readout|widths?|exp\(|隐单元|基函数|径向|隐藏响应|输出权重",words,re.I))
    # Count an explicit four-component state, not merely four time rows.
    if re.search(r"后四行|前四行|前四列|后四列",words):
        multi=multi and bool(re.search(r"四(?:维|路|分量|通道)|x[₄4]′|四条.{0,6}序列",words,re.I))
    for key,patterns in rules():
        if evaluation_only and key not in {"ml-tabpfn4","ts-chronos3"}:continue
        if (key=="ml-tabpfn4" and not re.search(
                r"pre.?train\w*|checkpoint|in.context|context rows|without task.specific training|"
                r"no parameter updates|预训练|权重|上下文|免训练",words,re.I)):
            continue
        if key=="ml-boosting-components" and re.search(
                r"baskets?|frequent item|conditional pattern|itemsets?|项集|购物篮|频繁模式",words,re.I):
            continue
        if key=="ml-mlp-bp" and re.search(
                r"exp\(.{0,26}(?:distance|²|s\^2)|gaussian (?:unit|basis)|高斯基|宽度可学",words,re.I
        ) and re.search(r"width|bandwidth|cent(?:res?|ers?)|距离|宽度|尺度|中心",words,re.I):
            continue
        test_words=words
        if key=="ml-rbf-network":
            test_words=re.sub(r"(?:不能|不会|不应|避免|为何不).{0,12}除以.{0,14}(?:和|总)"," ",words)
        if (key in denied or version_conflict(s,key) or key in VETO and VETO[key].search(words)
                or key in _VETO and re.search(_VETO[key],test_words,re.I)):
            continue
        if key=="ts-mgm-ago-white" and not multi:continue
        if key=="ts-gm1n" and (multi or re.search(r"无限.{0,12}反馈|反馈.{0,8}闭环|feedback law|cost.to.go|控制量.{0,22}平方|running cost",words,re.I)):continue
        if key=="ml-rnn" and not re.search(
                _PREVIOUS+r"|unstated initial|ungated|recurrent|carry over|state update|feedback|"
                r"state reset|reset the|重置|每步.{0,8}乘|状态更新|末态|初始状态",words,re.I):
            continue
        if key=="ml-rbf-network" and (
                not radial or re.search(r"sweep rate|chirp|pixels?|blur|gaussian (?:readout |observation )?noise|"
                                         r"标定噪声|像素|灰度|加权平滑|时频|滤波|邻域模糊",words,re.I)):
            continue
        pts=_witness(words,patterns,0)
        if not pts or pts[-1]["end"]-pts[0]["start"]>800:
            continue
        if (any(s[e["start"]:e["end"]]!=e["text"] for e in pts)
                or len(pts)<len(found.get(key,[]))):
            continue
        if key=='ml-lightgbm' and not re.search(
                r"histogram|binning|binned|buckets?|sparse|mutually exclusive|bundle|"
                r"互斥|稀疏|分箱|分桶|直方|档码|列压缩|按桶|叶式",words,re.I):
            continue
        found[key]=pts
    # Leave only a component hint if the scope explicitly ends at a
    # component. There is no default transfer to a particular tree package.
    if "ml-boosting-components"in found and "ml-lightgbm"in found:
        if re.search(r"only (?:the )?(?:storage|sampling|packing|split proposal)|"
                     r"just .{0,18}(?:stage|component)|只(?:设计|讨论|做|计算).{0,12}(?:压缩|编码|组件|存储|提议)",words,re.I):
            del found["ml-lightgbm"]
        elif re.search(r"train\w*|predict\w*|held.out|early stopping|训练|新样本|预测|多轮|下[一两]刀|早停",words,re.I):
            del found["ml-boosting-components"]
    return found


_FIXED_REVIEW=re.compile(
    r"\b(?:compare|contrast|check|verify) (?:the |our |this )?(?:caption|chart|description|table|claim|section|summary)"
    r".{0,30}(?:with|against).{0,30}(?:sheet|record|register|log|table|original|report)\b|"
    r"(?:判断|审核|逐条审|查核|看|检查|对照|审).{0,20}(?:忠实于|符合|一致|吻合).{0,10}(?:日志|记录|原表|说明|原文)|"
    r"(?:只|仅)(?:需|要)?(?:逐项|逐条)?指出.{0,10}(?:存档|原表|原始记录|记录|日志|旧表).{0,8}(?:矛盾|冲突|不符)|"
    r"(?:这份表|已有表|现有表|旧表|清单).{0,10}(?:查重|查重复|重复和漏项|漏填)|"
    r"\b(?:validate|review|audit|inspect) (?:our |the |this )?(?:evidence statement|recorded claim|existing summary)",
    re.I)
_FIXED_WRITE=re.compile(
    r"(?:既定|已核定|已确认|已定稿|现有|给定|已核实).{0,25}(?:整理|改写|组织|翻译|压缩|润色|写)"
    r".{0,15}(?:图注|文稿|段落|说明|报告|摘要|短文|两句话|句中文|句英文)|"
    r"(?:整理|改写|压缩|润色).{0,12}(?:图注|一段|段落|两句|摘要|说明|报告).{0,13}(?:既定|已核定|已确认|定稿|现有|给定)",
    re.I)
_NO_FRESH=re.compile(
    r"不(?:补|重新|改|再|用|进行|要)|仅(?:用|按)|只(?:核|整理|组织|逐项|检查|按)|无须|无需|禁止|不必|"
    r"\b(?:without|only|do not|don't|no (?:further|new))\b",re.I)
_SECOND_JOB=re.compile(
    r"\b(?:and|then|first|also|next)\s+(?:fit|derive|give|report|estimate|compute|predict|solve|choose|draw|forecast|"
    r"optimi[zs]e|select|classify|determine|infer|recompute|find)\b|"
    r"(?:(?:^|[.?!;]\s+)(?:please )?(?:give|calculate|estimate|fit|forecast|solve|select|recompute|"
    r"draw|derive|decide|compute|find|design|predict)\b)|"
    r"再(?:计算|拟合|求解|预测|估计)|然后|另外|还要|另求|同时|并(?:估计|求|计算|预测|重新|拟合|重做)|"
    r"(?:^|[。！？；，])(?:请|另|帮我|并)?(?:求(?:出|解|最)?|估计|预测|计算|重算|推导|拟合|构建|建立|优化|选择|确定|设计|给出|输出(?:新|最优|每个))",
    re.I)


def fixed_work(row):
    """Detect a check of fixed content, never infer an answer from a document."""
    s=row["request"]
    if (row.get("kind") not in ("unspecified","communication_review")
            or row["work_review"] not in ("CANDIDATES","MANUAL_REVIEW","REUSE","COMMUNICATION")
            or row.get("forecast_review")=="INSUFFICIENT" or not 26<=len(s)<=1000
            or any(row.get(k) for k in _BARRIER-{"communication_output"})
            or _BOUNDARY.search(s) or mixed_scope(s)):
        return None
    raw=_QUOTES.sub(lambda t:" "*len(t[0]),s)
    # Remove explicit denials of extra work, not new instructions.
    active=re.sub(
        r"(?:禁止|不要|无须|无需|不必|不得|不再|不用|不许)(?:补算|重放|解方程|重算|核验|重新|分析|预测|计算|检查)"
        r"[^。！？；，\n]{0,32}(?=[。！？；，\n]|$)", " ",raw)
    if (_SECOND_JOB.search(active) or not _NO_FRESH.search(raw)
            or re.search(r"\b(?:do not|never|must not) (?:validate|compare|verify|check|draft|write|review)"
                         r"|不要(?:改写|审|复核|写|整理)|禁止(?:改写|整理|复核)|不(?:需|必)整理",raw,re.I)):
        return None
    verify,draft=_FIXED_REVIEW.search(active),_FIXED_WRITE.search(active)
    if bool(verify)==bool(draft):return None
    cue=verify or draft
    p=raw.find(cue[0])
    if s[p:p+len(cue[0])]!=cue[0]:return None
    return dict(work="REUSE"if verify else"COMMUNICATION",start=p,end=p+len(cue[0]),text=cue[0])


def assess(row):
    """A separate first choice, conditional on literal premises still to verify."""
    base=[p["card_id"]for p in row["comparison_order"]]
    note=dict(task_id=row["task_id"],raw_order=base,work_review=row["work_review"],changed=False,
              disposition="UNCHANGED",conditional_first=None,review_only=[],confirmed=False,
              source_sha256=DIGEST)
    note["suggested_work"]=row["work_review"]
    note["comparison_first"]=base[0]if base else None
    cue=fixed_work(row)
    if cue:
        note.update(suggested_work=cue["work"],comparison_first=None,scope_evidence=cue,
            disposition="FIXED_MATERIAL",changed=bool(base or cue["work"]!=row["work_review"]))
        return note
    hits=proposals(row)
    if not hits:return note
    for key,spans in sorted(hits.items()):
        card=catalog()[key]
        info=dict(card_id=key,fragments=spans,relation=TASKS[key],requires=card["minimum_data"],
                  assumptions=card["assumptions"],check=card["verification"][0])
        note["review_only"].append(info)
    if len(hits)!=1:
        note["disposition"]="CHECK_AMBIGUITY"
        return note
    key=next(iter(hits))
    if key in CHECK_ONLY or catalog()[key]["kind"]not in ("method","model"):
        note["disposition"]="CHECK_COMPONENT_OR_LICENSE"
        return note
    if (key.startswith("ts-")and history_only(row["request"])) or any(
        e.get("limited_to")=="idealized_local_relation" for e in row["comparison_order"]):
        note["disposition"]="CHECK_SCOPE"
        return note
    if any(c["card_id"]==key and (c["role"] in ("support_only","diagnostic","contrast","relaxation")
       or c["failed"]) for r in row["routes"]for c in r["candidates"]):
        note["disposition"]="CHECK_SCOPE"
        return note
    note.update(disposition="CONDITIONAL",conditional_first=key,comparison_first=key,
                suggested_work="CANDIDATES",changed=base[:1]!=[key])
    return note


def preview(obj):
    packets=standalone(obj,breakdown=True)
    return dict(status="PROVISIONAL_ONLY",tasks=[assess(row) for row in packets["tasks"]],
                source_sha256=DIGEST,reader_sha256=first_read.DIGEST)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--file",type=Path)
    g.add_argument("--text")
    opts=p.parse_args()
    try:
        data=preview(opts.text if opts.text is not None else read_file(opts.file))
    except (ValueError,TypeError,KeyError,OSError,ArithmeticError) as e:
        print(json.dumps(dict(status="INVALID_INPUT",message=str(e)),ensure_ascii=False))
        return 2
    print(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False))
    return 0


if __name__=="__main__":sys.exit(main())
