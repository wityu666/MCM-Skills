"""Optional second reading of a short MCM question with rare mathematical operators.

Usage: python3 target_review.py --text "..." or --file questions.json
Find explicit input-operation relations overlooked by a general screen.
Does not change the stored classification, issue predictions, authorize
third-party weights, or turn a model family into a confirmed version.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

LIB=Path(__file__).resolve().parents[2]/"mcm-modeling-library"
sys.path.insert(0,str(LIB/"scripts"))
from intake import standalone, read_file
from math_evidence import _witness
from delivery_type import _QUOTES, mixed_scope
from request_context import joinable

DIGEST=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

# At least three disjoint, affirmative groups. Entries with the same ID
# describe alternative evidence. These checks never infer eligibility.
CUES=r"""
ml-rnn / hidden|memory|隐状态|隐藏状态|记忆|隐层|内部状态 / previous|last state|preceding|recurrent|上一步|上个|前一|上期|上一|递归|上次|前时刻 / tanh|hyperbolic|recurrent|activation|state update|双曲|激活|递推 / steps?|sequences?|through time|temporal|inputs?|observations?|序列|时间|步|每次|输入
ml-rnn / backpropagat\w*|derivative|gradient|sensitivity|反向传播|反传|梯度|求导 / shared|repeated|same weight|same coefficient|共享|同一|共用 / time|sequence|across steps|recur\w*|按序|时间|各步|每步|时刻 / state|hidden|tanh|记忆|状态|双曲
ml-rbf-network / cent(?:res?|ers?)|中心 / gaussian|exp\(|radial|squared distance|高斯|径向|距离平方 / width|scale|spread|bandwidth|宽度|宽|尺度|半径|方差 / output|linear|combination|sum|fit|weights?|拟合|线性|输出|系数|权重
ml-rbf-network / hidden units?|hidden layer|activations?|隐单元|隐层|隐藏层|激活 / distance|离.{0,12}越远|距离|半径 / cent(?:res?|ers?)|中心 / linear|least squares|weight|output|加权|线性|最小二乘|权重|输出
ml-rvm / prior|先验 / precision\w*|inverse variance|精度|方差倒数 / gaussian|normal|independent|高斯|正态|独立 / posterior|evidence|marginal likelihood|后验|边际似然|证据|更新
ml-rvm / basis|relevance|基函数|基向量|基底 / sparse|remove|prun\w*|eliminate|delete|retain|稀疏|删除|删掉|删减|剔除|筛除 / bayes\w*|posterior|precision|高斯|证据|贝叶斯|后验|精度 / hyperparameter|independent|weights?|regression|超参|独立|权重|权值|回归
ml-mlp-bp / hidden|intermediate layer|中间层|隐层|隐藏|隐含|隐单元 / gradient|partial derivative|backpropagat\w*|chain rule|反传|反向|链式|梯度|导数|求导 / loss|squared error|output error|target|目标|误差|损失|真值 / sigmoid|logistic|activation|relu|tanh|positive part|hyperbolic|激活|双曲|整流|正部
ml-mlp-bp / multilayer|feed.forward|fully connected|全连接|多层|前馈 / hidden|layers?|neurons?|units?|隐层|单元|神经元 / gradient|train|weights?|error|反传|训练|梯度|权重|误差 / output|continuous|classif\w*|loss|输出|损失|回归|分类
ml-boosting-components / within (?:each|the|a) (?:group|request|list|query)|same (?:list|query)|组内|同一查询|同一个查询|检索词|同一搜索 / rank\w*|order\w*|swap\w*|位置|排序|对换|交换 / relevance|gain|discount|importance|相关度|增益|折扣 / gradient|lambda|boost\w*|pairwise|提[升高]树|梯度|成对|伪残差
ml-boosting-components / sample|subsampl\w*|subsets?|抽取|抽样|抽中|抽到 / gradient\w*|梯度 / reweight|correct\w*|how much weight|multipl\w*|weight|权重|校正|乘数|放大|补偿|重加权 / small\w*|residual|remainder|remaining|low|小|剩余|余下|其余
ml-boosting-components / sparse|互斥|稀疏 / features?|column\w*|columns?|变量|特征|列 / bundle|bin offset|packed|offset|合并|合捆|冲突|偏移 / collisions?|overlap|nonzero|non.zero|bins?|non.zero|非零|桶|箱|互斥
ml-lightgbm / histogram|bin\w*|直方图|分箱|分桶 / leaf.wise|best.first|leaves|leaf|逐叶|叶子|叶节点|叶结点 / split\w*|grow\w*|expand|分裂|分割|生长|扩展 / tree\w*|boost\w*|residual|tree building|梯度|决策树|建树|提升|加树
ml-lightgbm / grow|train|build|fit|design|训练|拟合|设计|构建 / boost\w*|tree\w*|leaf.wise|提升|叶子|树 / gradient\w*|梯度 / sparse|histogram|bins?|bundle|互斥|稀疏|直方图|分箱|合并 / memory|efficient|sample|accelerat\w*|抽样|加速|内存|效率
ts-gm1n / accumulated|running (?:sums?|totals?)|cumulative|累加|积累|累计 / external|driver\w*|exogenous|input series|driving|驱动|外生|外部|输入序列|影响量 / response|target|output|dependent|the first (?:series|variable)|响应|被解释|输出|目标|第一列 / consecutive|midpoint|adjacent|average|neighbou?r|相邻|均值|平均|中点 / fit|project|forecast|future|regress|拟合|未来|预报|外推|预测|回归
ts-gm1n / accumulated|running (?:sums?|totals?)|cumulative|累加|累计 / driver\w*|exogenous|external|外部|驱动|外生 / path\w*|scenario\w*|assume|given|specified|情景|假定|设定|给定 / forecast\w*|future|project\w*|预测|外推|预报
ts-gm21 / accumulated|running (?:sum|total)|cumulative|累加|累计|积累 / second.order|second derivative|curvature|double prime|二阶|二次导|曲率|二阶导数 / boundary|both ends|terminal|end.points?|last total|末值|端点|边界|末端|两端|末期 / equation|restore\w*|reconstruct\w*|difference|解出|方程|还原|重建|差分
ts-mgm-ago-white / accumulated|running (?:sum|total)|cumulative|累加|累计|积累 / four (?:variables?|components?|series|indicators?|signals?|records?|channels?)|four.dimension\w*|四(?:个|项|路|组|维|列|条)|4(?:个|项|路|组|维|列|条) / joint|coupled|sparse|matrix|system|cross.effects?|互相|耦合|联立|联合|稀疏|矩阵|系统 / exponential|linear|midpoint|constant|equations?|指数|线性|中点|常数|方程
ml-tabpfn4 / pretrained|pre.trained|fixed.weights?|frozen|预训练|权重固定|冻结 / tabular|tables?|rows?|data frame|表格|行|表型 / context|labeled|labelled|without fitting|in.context|training examples?|上下文|已标注|带标签|示例|不更新 / classif\w*|regress\w*|probabilit\w*|held.out|验证|预测|分类|概率|回归
ts-chronos3 / pretrained|pre.trained|zero.shot|frozen|without retraining|预训练|零样本|免训练|不微调|冻结 / time.series|past|horizon|future|sequence|history|历史|时序|序列|未来|提前期 / quantile\w*|percentile\w*|pinball|interval|分位|区间 / patch\w*|forecast|predict|historical|预测|预报|切片|分块
"""
TASKS={
    "ml-rnn":"跨时刻共享隐藏状态。先手推连续两步，再对第二步损失沿时间展开求导。独立序列分开复位。",
    "ml-rbf-network":"核每一列中心、距离尺度及偏置。固定基后是线性输出，检查设计矩阵的秩。先确认是否按行归一。",
    "ml-rvm":"核逐列先验精度、噪声方差与后验精度的维度。用线性求解复核均值，病态时不得直接取倒数。",
    "ml-mlp-bp":"固定输入核前向映射，再把激活导数沿各分支相加。用中心差分核单个权重。",
    "ml-boosting-components":"只计算请求的采样、分箱或查询内排名步骤。核权重与分母，不能把训练组件当作完整方法。",
    "ml-lightgbm":"核直方图、叶式生长、可用内存和同一评估口径。逐叶检查净收益和最小叶样本。",
    "ts-gm1n":"只有一个待预测响应。列清外部驱动何时可知、是否累计，未来驱动未知时仅出情景。",
    "ts-gm21":"把两端边值代回二阶方程，核共振与唯一性。累加曲线的相邻差才是原量。",
    "ts-mgm-ago-white":"先核四个量是否共同演化及每行允许的非零支撑。按行估计后再联合推进，校验首值和逆累加。",
    "ml-tabpfn4":"这是表格上下文预测的比较方向。不能据描述确认厂商或版本。核标签、按主体切分、许可和部署方式。禁止默认上传。",
    "ts-chronos3":"这是冻结权重的时序分位预测比较方向。不能据描述确认版本。核历史可见时刻、预测时距、权重许可和区间覆盖。",
}
CHECK_ONLY={"ml-boosting-components","ml-tabpfn4","ts-chronos3"}
_COMPILED=[]
for line in CUES.splitlines():
    if line:
        code,*terms=line.split(" / ")
        _COMPILED.append((code,[re.compile(p,re.I)for p in terms]))
_STOP=re.compile(
    r"\b(?:do not|must not|cannot use|without using|no data|only (?:review|check|write)|"
    r"only translate|just (?:check|review|translate)|missing input|already calculated|not allowed|"
    r"rewrite|translate|reformat|proofread|audit|verify (?:the|our|this) (?:claim|table|result))\b|"
    r"不得|禁止|禁用|不要|不能用|不使用|只(?:做|需|要)?(?:复核|检查|核对|改写|翻译|审核)|核对原|复核|"
    r"不许|无需计算|重排|改写|润色|翻译|无数据|未提供|缺少输入|已有结论|逐字|原稿",re.I)
_VETO={
    "ml-mlp-bp":r"previous (?:hidden|state)|cell state|recurrent|temporal state|gate|previous step|basis function|radial|wavelet|递归|状态|上一时|前一时|门控|小波|径向",
    "ml-rnn":r"forget gate|cell state|input gate|maintain.*cell|遗忘门|输入门|细胞状态",
    "ml-rbf-network":r"normali[sz]e (?:each|the|these|every).{0,26}(?:response|activation|weights?|sum)|divide by (?:the )?sum|by the sum|除以.{0,13}(?:和|总)|权重归一|归一化加权平均",
    "ts-gm1n":r"second.order|二阶|四维联立|four coupled",
    "ml-lightgbm":r"random forest|independent trees|独立训练|袋外误差|随机森林",
    "ml-rvm":r"common prior precision|shared precision|single precision|共同精度|同一精度",
}
_ASK=re.compile(r"\?|？|请|求|给出|设计|写出|确定|计算|推导|估计|比较|预测|说明|拟合|提出|\b(?:compute|determine|show|calculate|"
                r"give|find|derive|compare|fit|design|estimate|produce|forecast|train|explain|evaluate|propose|write|construct)\b",re.I)


def review(row):
    """A check for a human reader. It cannot grant permission or change any rank."""
    s=row["request"]
    out=dict(task_id=row["task_id"],status="NO_SUGGESTION",work=row["work_review"],confirmed=False,
             original_order=[v["card_id"] for v in row["comparison_order"]],checks=[],source_sha256=DIGEST)
    if (row["work_review"] not in ("CANDIDATES","MANUAL_REVIEW")
        or row.get("kind")!="unspecified" or not 26<=len(s)<=1300
        or row.get("forecast_review")=="INSUFFICIENT" or row.get("communication_output")
        or any(row.get(key) for key in ("split_review","declared_facts","target_conflicts","operation_conflicts",
            "dependencies","output_types","deliverables","structure","source_anchor","acceptance","knowledge_gaps",
            "physical_baselines","excluded_methods"))
        or any(c["disposition"]=="REJECTED" and c["role"]!="contrast"
               for r in row["routes"] for c in r["candidates"])):
        out["status"]="KEEP_SCOPE"
        return out
    # Keep offsets in the exact source. No reading across a hard boundary.
    raw=_QUOTES.sub(lambda m:" "*len(m[0]),s)
    if not _ASK.search(raw) or _STOP.search(raw) or mixed_scope(s) or not joinable(s):
        out["status"]="KEEP_SCOPE"
        return out
    options={}
    for key,patterns in _COMPILED:
        if key in _VETO and re.search(_VETO[key],raw,re.I):
            continue
        proof=_witness(raw,patterns,0)
        if not proof or any(s[v["start"]:v["end"]]!=v["text"] for v in proof):
            continue
        if len(proof)>len(options.get(key,[])):
            options[key]=proof
    if options:
        out["status"]="CHECK_ONLY" if len(options)==1 else "REVIEW_AMBIGUITY"
        for key,fragments in sorted(options.items()):
            out["checks"].append(dict(card_id=key,fragments=fragments,relation=TASKS[key],
                scope="AUXILIARY_OR_ACCESS_REQUIRED" if key in CHECK_ONLY else "CHECK_RELATION"))
    return out


def preview(obj):
    # Do not remove structured constraints before taking the original screen.
    packet=standalone(obj,breakdown=True)
    rows=[review(t) for t in packet["tasks"]]
    return dict(status="READER_REVIEW_ONLY",source_sha256=DIGEST,tasks=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    src=parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--text")
    src.add_argument("--file",type=Path)
    args=parser.parse_args()
    print(json.dumps(preview(args.text if args.text is not None else read_file(args.file)),ensure_ascii=False,indent=2,allow_nan=False))
