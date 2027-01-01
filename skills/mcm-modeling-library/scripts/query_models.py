#!/usr/bin/env python3
"""Search supplied model knowledge; never open original private materials."""
import argparse
from functools import lru_cache
import json
import math
import re
from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location

# Also support direct loading by file path from a separate project. Never
# import an unrelated "relations" package from the caller's search path.
_spec = spec_from_file_location("mcm_relations",Path(__file__).resolve().with_name("relations.py"))
_rules = module_from_spec(_spec)
_spec.loader.exec_module(_rules)
relations = _rules.relations
pinned = _rules.pinned

HINTS={'optimization':['优化','规划','约束','容量','资源','目标函数','整数',
                       'optimization','constraint','capacity','resource','allocation','integer','binary'],
       'discrete':['图论','有向图','无向图','最短路','路径','网络流','背包','动态规划','组合',
                   'graph','path','network flow','knapsack','dynamic programming','combinatorial'],
       'evaluation':['评价','排名','排序','权重','指标','evaluation','ranking','weight','criterion'],
       'statistics':['回归','检验','置信','关联','分布','统计','效应',
                     'regression','hypothesis test','confidence','association','distribution','statistics'],
       'time-series':['时间序列','时序','季节','预测未来','波动',
                      'time series','forecast','forecasting','seasonal','volatility'],
       'machine-learning':['分类','聚类','学习','神经网络','特征','识别',
                           'classification','clustering','machine learning','neural network','feature'],
       'mechanisms':['微分','守恒','机理','热方程','生态','动力',
                     'differential','conservation','mechanism','heat equation','ecology','dynamics'],
       'simulation':['仿真','模拟','排队','随机过程','蒙特卡洛','马尔可夫',
                     'simulation','queue','stochastic process','monte carlo','markov'],
       'inverse':['反演','隐变量','校准','逆问题','病态','可识别',
                  'inverse','calibration','ill posed','identifiability'],
       'numerical':['插值','求根','积分','数值','线性代数',
                    'interpolation','root finding','integration','numerical','linear algebra'],
       'signals-images':['信号','图像','频谱','滤波','几何','小波',
                         'signal','image','spectrum','filter','geometry','wavelet'],
       'games':['博弈','联盟','策略','合作','竞争','game','coalition','strategy','cooperation','competition'],
       'control':['控制','反馈','卡尔曼','稳定','状态估计','control','feedback','kalman','stability','state estimation']}

# The catalog prose is mostly Chinese. These are lexical translations, not
# suitability rules: retain the same candidate-only boundary as other matches.
QUERY_TRANSLATIONS={
    'forecast':('预测',), 'forecasting':('预测',),
    'time series':('时序','时间序列'), 'seasonal':('季节',),
    'integer':('整数',), 'binary':('二元','0-1'),
    'resource':('资源',), 'allocation':('分配',),
    'capacity':('容量',), 'constraint':('约束',),
    'optimization':('优化',), 'regression':('回归',),
    'classification':('分类',), 'clustering':('聚类',),
    'svm':('支持向量',), 'support vector machine':('支持向量',), '支持向量机':('支持向量',),
    'calibration':('校准',), 'identifiability':('可识别',),
    'conservation':('守恒',), 'simulation':('仿真','模拟'),
    'ranking':('排名','排序'), 'interpolation':('插值',),
    'wavelet':('小波',), 'feedback':('反馈',)}


def normalize(text):return re.sub(r'[^a-z0-9\u4e00-\u9fff]+','',text.lower())


def _compile(phrase):
    if re.fullmatch(r'[a-zA-Z0-9\s_-]+',phrase):
        words=re.findall(r'[a-z0-9]+',phrase.lower())
        if not words:return ''
        pattern=r'(?<![a-z0-9])'+r'[\s_,\-–—]+'.join(map(re.escape,words))+r'(?![a-z0-9])'
        return re.compile(pattern)
    return normalize(phrase)


_lexicon = lru_cache(maxsize=8192)(_compile)


@lru_cache(maxsize=1024)
def _rule(pattern):
    """Cache only rule definitions. Never retain the user's question."""
    return re.compile(pattern, re.I)


class _Text(str):
    """Ephemeral views kept only by this call, never in the lexicon."""
    def __new__(cls, value):
        if isinstance(value,cls):
            return value
        obj=super().__new__(cls,value)
        obj.fold=value.lower()
        obj.compact=normalize(value)
        return obj


def contains_phrase(text,phrase):
    """Use ASCII token boundaries; preserve Chinese substring lookup."""
    return _matches(text,_lexicon(phrase))


def _matches(text,pattern):
    if isinstance(pattern,str):
        return bool(pattern) and pattern in (text.compact if isinstance(text,_Text) else normalize(text))
    return pattern.search(text.fold if isinstance(text,_Text) else text.lower()) is not None


@lru_cache(maxsize=1)
def route_index():
    path = Path(__file__).resolve().parents[1] / 'assets/task-routes.json'
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object,
                      parse_constant=reject_constant)


def _unrelated_rim(query):
    """A measured rim thickness does not imply a two-dimensional heat field."""
    return bool(
        re.search(r"random (?:slope|intercept)|deviations?|regress|jointly normal|per.subject|"
                  r"随机截距|个体斜率|组内偏差|回归",query,re.I)
        and re.search(r"rim (?:diameter|thickness|colour|color|width)|边缘(?:厚度|颜色|宽度)",query,re.I)
        and not re.search(r"temperature (?:field|distribution|profile|at)|heat (?:equation|flux)|"
                          r"insulated|conductivity|finite elements?|heat transfer|how long to heat|"
                          r"温度场|温度分布|温差|热流|热导率|热传导|有限元|热扩散",query,re.I)
    )


def _ambiguous_physics(topic, query):
    if topic=="surface-recession":
        if (re.search(r"outlet histor\w*|net change in stored water|outflow hydrograph|出流过程|蓄水量变化",query,re.I)
                and re.search(r"end.of.interval|end.of.step|末流量|时段末出流",query,re.I)
                and not re.search(r"how far .{0,32}lining|failure time|time to fail|remaining thickness|计算.{0,8}(?:退蚀|磨损)",query,re.I)):
            return True
    if topic=="normal-impact":
        # A collision in a separate experiment cannot supply contact
        # parameters for a question about work along a fixed route.
        if (re.search(r"\b(?:a |the )?separate (?:run|trial|experiment)\b|另一次试验|另一次实验",query,re.I)
                and re.search(r"drive work|traction work|牵引做功|驱动功",query,re.I)
                and re.search(r"same speed profile|same route|相同速度|同一轨迹",query,re.I)
                and not re.search(r"(?:find|how much|compute|calculate|report|求|计算).{0,45}(?:impact|impulse|rebound|post.impact|collision|冲量|回弹|撞击)",query,re.I)):
            return True
        if (re.search(r"\bseparate (?:swing |motion )?trial\b",query,re.I)
                and re.search(r"camera measurement|observed (?:speed|velocity)|camera measured",query,re.I)
                and re.search(r"numerical integration|time.step refinement|first.order equations",query,re.I)
                and not re.search(r"(?:find|estimate|calculate|give).{0,20}(?:impulse|energy loss|restitution)",query,re.I)):
            return True
        # A measured post-impact state can initialize a different motion
        # without requiring the impulse to be calculated a second time.
        if (re.search(r"encoder|sensor|instrument|实测|传感器|编码器",query,re.I)
                and re.search(r"(?:outgoing|after impact|post.impact).{0,15}(?:speed|velocity)|碰后.{0,8}速度",query,re.I)
                and re.search(r"evolution equations?|turning angle|event condition|演化方程|转折角|停止事件",query,re.I)
                and not re.search(r"(?:find|give|compute|求|推导|计算).{0,20}(?:impulse|collision energy|冲量|损失能量)",query,re.I)):
            return True
        # A contact event can be the upper integration limit of a
        # pre-contact work calculation, with the impact itself excluded.
        if (re.search(r"traction work|work of traction|mechanical work|aerodynamic work|牵引功|驱动做功|净做功|机械功|驱动轮",query,re.I)
                and re.search(r"(?:before|excluding|prior to)[, ]+(?:the )?(?:impact|collision|contact)|"
                              r"只算碰前|只比较.{0,16}跑完直道|只看碰.{0,6}之前|只比较撞.{0,6}之前|只看.{0,6}(?:直廊|直道|路段)|不含(?:碰撞|接触)|碰撞前的.{0,8}功",query,re.I)
                and not re.search(r"(?:find|give|determine|求|计算).{0,20}"
                                  r"(?:impulse|after impact|post.impact|rebound|角速度|冲量|反弹)",query,re.I)):
            return True
        # A separate oscillator can have its own measured equations.
        # A normal impact described as uncoupled context is not a data gap for that task.
        if (re.search(r"固有(?:角)?频率|normal modes?|natural frequenc",query,re.I)
                and re.search(r"振型|mode shapes?",query,re.I)
                and re.search(r"不耦合|无耦合|not coupled|uncoupled|independent of the impact",query,re.I)
                and not re.search(r"(?:求|计算|另算).{0,8}(?:冲量|碰后速度)|find.{0,16}(?:impulse|post.impact)",query,re.I)):
            return True
        # Electrical power transfer and financial impact are not a collision.
        return (bool(re.search(r"\b(?:voltage|resistance|transmission lines?|power grid)\b|输电|架线",query,re.I))
                and not re.search(r"\b(?:collision|contact point|impulse|rebound|inertia|ball|bat|impact point|restitution)\b|碰撞|冲量|击球|恢复系数",query,re.I))
    if topic=="connected-water":
        if (re.search(r"estimate (?:bed |the )?elevation|height at the probe|估算测点高程",query,re.I)
                and re.search(r"four (?:surrounding|weights|corner)|linearly along each|四点加权",query,re.I)
                and not re.search(r"flooded area|flood volume|volume of water|淹没面积|蓄水体积",query,re.I)):
            return True
        # Several measurements can accompany an unrelated outer-boundary
        # query. Require a specific geometric target with no water output.
        end = query[-150:]
        if (re.search(r"convex (?:hull|enclosure)|(?:taut|tight).{0,18}(?:rope|string)|"
                      r"(?:拉紧|绷紧).{0,35}(?:绳|圈|周长|围成)|凸包",end,re.I)
                and re.search(r"area|perimeter|length|周长|多长|面积",end,re.I)
                and not re.search(r"flooded|flood volume|volume of water|"
                    r"(?:积水|水面|新增|漫过|淹没).{0,10}(?:面积|体积|水量)|多少立方米",end,re.I)):
            return True
    if topic=="connected-water" and re.search(r"四角|four corners|interpolat|双线性|内插",query,re.I):
        if (re.search(r"估算.{0,12}高程|某点.{0,8}高程|内插.{0,8}高程|elevation at|interpolat.{0,11}height",query,re.I)
                and not re.search(r"(?:水深|淹没|淹水|积水|连通|水面).{0,8}(?:面积|体积|距离)|flooded area|inundated|flood volume",query,re.I)):
            return True
    if topic=="plane-heat":
        if (re.search(r"recover the starting temperature|before (?:cooling|heating|diffusion) (?:starts?|begins?)|冷却之前|加热前",query,re.I)
                and re.search(r"spatial weights|barycentric|插值权重|面积坐标",query,re.I)
                and not re.search(r"time evolution|after (?:one|two) steps|calculate the heat|时刻之后",query,re.I)):
            return True
        if (re.search(r"(?:reconstruct|recover|interpolat\w*|estimate).{0,43}(?:initial|starting|time.zero)|"
                      r"(?:还原|插值|求|估计).{0,15}(?:起始|初始|初始时刻)",query,re.I)
                and re.search(r"(?:spatial|barycentric) weights|vertex observations|插值权重|面积坐标",query,re.I)
                and not re.search(r"(?:after|at time)\s+[1-9]|求解.{0,10}温度场|向前推进",query,re.I)):
            return True
        # Temperature can be just a measured scalar. Four corner values
        # define a lookup, but give no thermal boundary-value problem.
        if (re.search(r"four (?:nearest )?(?:corners?|vertices)|四个顶点|四角|四个格点|周围四点",query,re.I)
                and re.search(r"bilinear|interpolat|straight.line|linear along|constant slope|双线性|插值|线性折算|直线变化",query,re.I)
                and not re.search(r"heat (?:transfer|flux|equation)|diffusion|diffusivity|boundary (?:data|conditions?)|"
                                  r"热扩散|导热|传热|初值|边界条件|热通量",query,re.I)):
            return True
        return (bool(re.search(r"\bheat exchangers?\b", query,re.I))
                and not re.search(r"\b(?:thermal (?:field|diffusion|conductivity)|conduction|temperature (?:profile|field|distribution)|plate|mesh|boundary condition|heat (?:flux|equation|transfer))\b|温度场|热传导|导热系数|温度分布",query,re.I))
    return False


def knowledge_gaps(query):
    query=_Text(query)
    return [rule['note'] for rule in route_index().get('gaps', [])
            if not (rule["route"] == "plane-heat" and _unrelated_rim(query))
            and not _ambiguous_physics(rule["route"],query)
            and any(contains_phrase(query, t) for t in rule['signals'])
            and any(contains_phrase(query, t) for t in rule['context_any'])]


def narrow_context(hits):
    """Filter ambiguous phrases, retaining explicit multi-output requests."""
    topics = {r['id'] for r, _ in hits}
    weak_tradeoffs = {'costs and benefits', 'benefits and costs', 'cost and benefit',
                      'risks and benefits', 'benefit and risk', '风险和收益'}
    result = []
    for rule, found in hits:
        topic = rule['id']
        if topic == 'multicriteria' and topics.intersection({'population-response','ecological-coupling'}):
            if found and set(found) <= weak_tradeoffs:
                continue
        if topic == 'share-association' and topics.intersection({'population-response','ecological-coupling'}):
            # A growth rate can have units of inverse time. A share needs a denominator.
            if found and 'rate' in found and not any(
                    t in rule['signals'] and t != 'rate' for t in found):
                continue
        result.append((rule, found))
    return result



_DECLINED_COPY = re.compile(
    r"\b(?:(?:do not|must not|never|don't|no need to)\s+(?:write|draft|prepare|produce|compose|submit|include|add)\s+(?:an? |the )?"
    r"|(?:write|draft|produce|prepare|submit)\s+no\s+)(?:additional |separate |new |formal |short |long |one.page )?"
    r"(?:memo(?:randum)?|press release|newsletter|letter|report|summary|poster|caption|footnotes?|email)\b"
    r"|(?:勿|(?<!分)别|无需|不用|不要|不必|不需要|不要求|禁止|不得)(?:再|单独|另外|另)?(?:写|写作|提交|附上|起草|撰写|准备|新增)?"
    r"(?:一份|一篇|一封|一段|一个|额外的|单独的)?(?:备忘录|信件|信函|建议书|公开信|摘要|宣传稿|新闻稿|画报|海报|脚注|图注|简报|报告)",
    re.I,
)

def copy_scope(text):
    """Filter an explicit document exclusion for role detection only."""
    return _DECLINED_COPY.sub(" ", text)


def intent_signals(text):
    """Language cues to a role and information boundary. No positive fact is granted.

    For a mixed prompt these flags pertain to the referenced output only.
    Downstream modeling must still check units, clock and actual observations.
    """
    q=' '.join(copy_scope(text).split())
    def hit(pattern):return bool(_rule(pattern).search(q))
    reuse=hit(r'\b(?:previous|preceding|earlier|already|given|existing|fixed|supplied|'
              r'provided|chosen|same order|do not recalculate|without recalculating)\b'
              r'|前问|前一问|上问|上一问|第一问|沿用|原有|已有|已知|已给|已经|先前|上表|原表|现有|已选|上述')
    fresh=hit(r'\b(?:and|then|also|now)\s+(?:recalculate|refit|estimate|forecast|solve|select|'
              r'optimi[sz]e|model|calculate|predict|decide|simulate|allocate|fit)\b'
              r'|(?:然后|重新|还要|再|并|同时|另行)(?:决定|选取|预测|求解|优化|估计|建模|拟合|计算|分配|设定)')
    carry=hit(r'\b(?:copy|transcribe|paste|populate|fill in|enter the|reformat|plot the|draw the|'
              r'annotate|marking|tabulate|apply the supplied|convert the|map the chosen)\b'
              r'|(?:^|[.?!]\s+)(?:please\s+)?multiply\b|\bmultiply the (?:given|approved|existing|reported)\b'
              r'|照抄|誊写|抄入|按原顺序|原样|转填|填到|填入|填表|对照表|乘以|逐日乘|单位换算|只需汇总|只画|标在|标出位置|直接代入')
    deliver=hit(r'\b(?:draft|rewrite|compress|proofread|write|prepare|shorten|translate|summari[sz]e|edit|caption|'
                r'explain to)\b.{0,90}\b(?:letter|press|article|memo|abstract|brief|caption[s]?|footnotes?|accessible|'
                r'alt text|poster|slides|summary|paragraph|headings?|recommendations?|audience|'
                r'report(?!\s+(?:the |a )?(?:next |resulting |joint |predicted |estimated )*(?:forecasts?|predictions?|estimates?|values?|coefficients?|errors?|residuals?)\b)|executive)\b'
                r'|(?:改写|压缩|翻译|润色|编写|撰写|写成|缩写|拟写|起草|重写|草拟|浓缩|写一|补一|为.{0,10}写)'
                r'.{0,46}(?:摘要|说明|脚注|图注|标题|建议|简报|备忘录|信件|通告|新闻|简介|短文|海报|汇报|报告)'
                r'|(?:已有|现有|给定|这段|这份|这张).{0,28}(?:摘要|图表|正文|论文|结果).{0,18}(?:改写|压缩|翻译|润色|缩写|简化|写成)')
    future=hit(r'\b(?:predic\w*|forecasts?|projected|ahead|tomorrow|coming (?:\w+ )?(?:days?|weeks?|months?|years?)|next (?:\w+ )?(?:weeks?|days?|years?|'
               r'hours?|months?|quarters?|seasons?|saturday|monday|periods?|editions?)|future|outlook)\b'
               r'|预测|预报|未来|下个?月|明[天年日]|下一|今后|次日|下周|下季|接下来.{0,8}(?:周|月|日|全年|年|季度)|提前.{0,7}(?:期|天|分钟|小时|月)')
    missing=hit(r'\b(?:no|without|lack(?:s|ing)?)\s+(?:any\s+)?(?:time stamps?|dates?|time series|history|historical'
                r'(?: observations| data| values| record[s]?)?|past (?:data|records|observations)|measurements?)\b'
                r'|\b(?:only|just)\b.{0,42}\b(?:a single day|a single observation|one measurement|'
                r'one total|one day|a snapshot|names only|one (?:record|yearly total|time point)|a list of \w+ names)\b'
                r'|(?:仅有|只有|仅给|只给|仅凭|单凭|只有一|只剩|仅知|仅提供|现仅有)(?!去掉|剔除|删除|拿掉|在|超过|低于|当)[^。；，！？]{0,24}'
                r'(?:当日|当天|今天|同一时刻|一个数|一张表|一天(?!出现|发生|停用|闭店|异常)|一条记录|一份快照|名单|名称|总数|一次观测|一个时点|一个时期|一条观测|单日记录)'
                r'|(?:无|没有|缺少|缺乏|未给|无法获得).{0,6}(?:历史记录|时间戳|时间序列|日期|历史数据|逐期观测|历年数据)')
    # A single additional day supplied alongside a history is not by itself
    # a reason to reject that history. Surface ambiguous scope explicitly.
    regular=hit(r'\b(?:monthly|daily|hourly|annual|yearly|quarterly|weekly|every (?:\w+\s+)?(?:minutes?|hours?|days?))\b'
                r'|小时|逐日|逐月|逐年|每月|每天|每年|每周|每个季度|每日|每隔|分钟|月度|年度|季度')
    dated=hit(r'\b(?:years|months|weeks|days|historical observations|timestamped|time series|'
              r'past data|past records|history of|training period|earlier years|final month)\b'
              r'|(?:\d+|[两二三四五六七八九十])(?:个)?(?:年|周|个月|天)(?:的|连续|每|逐|来)|'
              r'过去|逐日记录|历史数据|历史记录|连续\s*\d+\s*(?:个)?(?:周|日|天|月|年|小时)|连续观测|多个月|历年观测|多年|数年|全年|全季度|近一[年月周]')
    explicit=hit(r'\b(?:assess feasibility|only assess|is it possible|can we (?:give|forecast|predict)|'
                 r'can (?:we|this|the file) .{0,20}validate|identify the missing|what else is needed)\b'
                 r'|能否|可否|是否可行|是否支持|还缺什么|能不能|能否验证|能否支持|只判断|只回答')
    other=hit(r'分位数|中位数|未测|未监测|没测|当日对比|今日统计|截面统计|描述.{0,10}现状|'
              r'\b(?:unmeasured|unsampled|quartiles|median|spatial interpolation|estimate.{0,18}today)\b')
    static_request=hit(r'\b(?:estimate|report|compute|calculate|compare|map|assign|allocate|solve)\b.{0,60}'
                       r'\b(?:today|currently|current|sample median|observed|existing|confirmed|present)\b'
                       r'|(?:估计|计算|求出|列出|比较|求解|安排|给出|分配).{0,28}(?:当日|今日|已测|已知|已确认|当前|现在|样本)'
                       r'|(?:今日|当日|现在|当前|已有|今年|样本).{0,16}(?:估计|计算|中位数|分位数|差异|分配)')
    static_request=static_request or hit(r'分层|不放回|各层|抽样误差|极端补全|抽样比例|分层率|缺失界|比例的界限'
        r'|\b(?:stratified|sampling error|survey weights|estimate the current|respondents|sample proportion|within each group|target mix|'
        r'bound the difference|standardized rates|standardised rates|missing outcomes|group composition)\b')
    other=other or static_request
    if hit(r'\b(?:one.off survey|cross.section only|only one survey|one export|one snapshot|no repeat ordering|single cross.section)\b'
           r'|(?:只有|仅有|仅凭|仅做|只有今年|仅今年).{0,8}(?:一次调查|一次抽查|一个截面|当前快照|同一时期)'):
        missing=True
        future=future or hit(r'\bgrowth (?:curve|rate|trend)\b|下个|增长曲线|变化趋势')
    if future and hit(r'\b(?:no (?:later|subsequent|repeat) (?:readings?|observations?|years?)|only (?:a|one) cross.section)\b'
                      r'|没有后续年份|只观察到一期|一次横截面|只有截面'):
        missing=True
    if hit(r"(?:连续|过去|历经)\s*(?:\d+|[一二三四五六七八九十]+)\s*(?:个)?(?:季度|季|月份|月)") and hit(
            r"预报|预测|更新|新息|季节项"):
        regular = dated = True
    # A dated event is not evidence of a usable time series. Explicit
    # nontransportability takes priority even if periods occur elsewhere.
    future=future or hit(r'\bnext (?:tuesday|wednesday|thursday|friday|sunday)\b|下届|下学期|下一批')
    no_support=hit(r'\b(?:undated|no reliable ordering|no sampling history|no evidence (?:links?|connects?)|'
        r'no basis for (?:linking|comparing)|nothing (?:relates|links|connects)|no population (?:data|frame))\b'
        r'|无先后(?:顺序|次序)|不知先后|无从排序|没有抽样资料|缺乏可比|无可比(?:的)?(?:记录|样本)')
    if no_support:
        other=other or hit(r'积分|分位|比例|缺失|分层|上下限|最窄|现有|损失|已知分布|'
                           r'\b(?:integrate|quadrature|percentile|empirical|median|instead|separately|'
                           r'order|unsold|surplus|shortfall|missed sale|cost of)\b')
    # "Next five years" and "monthly forecasts" describe the requested
    # output clock. They do not supply observations before the origin.
    unobserved=hit(
        r'\b(?:no|without any|we lack)\s+(?:historical (?:data|measurements|values|observations|records)|'
        r'past (?:data|measurements|values|observations|records)|ordered history|time series)\b'
        r'(?!\s+(?:for|on|in|from|before|after|until|during|since)\b)|'
        r'(?:(?:无|缺少|未提供|没有|不具备)(?:任何|可用的?)?(?:历史数据|历史观测|时间序列|历史记录|历年记录|过去的观测))'
    )
    # A wholly unobserved series cannot be inferred from requested cadence.
    # Restrict this to an unqualified absence of input, not missing future observations.
    # A future run with no observations is a normal forecast condition.
    # Mask only a qualified future absence, only after finding a measured
    # ordered prefix. Never mask an absence of *historical* evidence.
    missing_scope=q
    if regular and re.search(
            r"(?:依次为|读数为|销量为|观测值为|分别是|分别为|记录为)\s*[\[(（]?\s*[-+]?\d+(?:\.\d+)?"
            r"(?:\s*[,，、]\s*[-+]?\d+(?:\.\d+)?){2,}",q):
        missing_scope=re.sub(
            r"(?:后续|未来|接下来的?|以后)(?:[一二三四五六七八九十\d]+(?:个)?(?:天|日|期|季度|月|周|小时))?"
            r"(?:还|尚|暂)?(?:没有|无|未有)(?:任何|可用的?)?(?:实测值?|观测数据|观测|数据)(?=[。；，！？]|$)",
            " ",q)
    unobserved = unobserved or bool(re.search(
        r"(?:^|[.!?;]\s*|\b(?:we |i |they |you )?(?:have|has) |\bthere (?:are|is) )"
        r"(?:no|zero) (?:usable |past |training )?(?:observations?|data|measurements?|history|readings?)"
        r"(?: (?:at all|available|yet|whatsoever))?\s*(?:[;.!?]|$)|"
        r"(?:没有|缺乏|无|未给出|未提供)(?:任何|可用的?)?(?:数据|观测(?:数据|值)?|量测记录|实测值?)\s*(?:[。；，！？]|$)",
        missing_scope,re.I))
    future = future or (hit(r"\b(?:next|future|coming) (?:\w+ )?(?:entries|steps|errors|shifts|values|slots|levels)\b")
                        and hit(r"carry .{0,36}forward|held forecast|conditional mean|predicted|forecast|lagged"))
    future = future or (
        hit(r"\b(?:corresponding|same) weekday|同星期几|同日历周|同月同期") and
        hit(r"\b(?:reuse|reusing|most recently observed|fallback|copy|last observed|repeat|carry forward)|照搬|对照|复制|基线") and
        hit(r"\b(?:next|coming|future|fallback|planning sheet|project|predict)|下周|后续|之后|未来|接下来|逐日")
    )
    future = future or (hit(r'照搬|复制|逐期重复|原样重复|repeat|reuse|copy') and
                        hit(r'上周同|同星期|同一月份|same .{0,12}(?:weekday|month|period)') and
                        hit(r'对照|不更新|基准|下周|未来|forecast|baseline|future|next'))
    future = future or hit(r'\b(?:variance|volatility)\b.{0,32}\b(?:of|for) (?:the )?next\b|下期.{0,8}(?:方差|波动率)')
    blocked=future and (no_support or unobserved or (missing and (explicit or not (regular and dated))))
    # Questions about evidence, mechanisms and choices can have dates but
    # no demand prediction, or a forecast only for their second part.
    refusal=hit(r'\b(?:no confirmed|no trial isolated|never recorded|no observations? of|'
                r'no comparable|no initial condition|no record of|unknown starting|no untreated)\b'
                r'|只保留.{0,12}(?:成交|卖掉|售出|成功|录取|获奖)|无日期|没有.{0,8}(?:上架时间|登记、|时间标记)'
                r'|无法关联|只有一张.{0,12}(?:照片|快照)|无法分离|未曾测量')
    if refusal and hit(r'\b(?:passengers?|lost in|first day|volume that will|point forecast|paying|demand)\b'
                       r'|能否|支撑|上线|预估|预测|下周|估计.{0,10}年|后续|支不支持'):
        blocked=True
        future=True
        other=other or hit(r'已确认|已安排|排出|单列|另外.{0,12}估计|分开核计|'
                           r'\b(?:combined loss|repeatability|randomly assigned|also requests|'
                           r'also asks|first estimate|separately estimate)\b')
    audit=hit(r'\b(?:check (?:this|that|the) (?:calculation|sum|conversion|substitution)|'
              r'verify (?:this|that|the) (?:arithmetic|sum|denominator|substitution)|'
              r'corrected line|without (?:proposing|doing) (?:a |any )?new|'
              r'no new analysis|already been accepted|only check|verify the supplied|signed packing|'
              r'check the arithmetic|audit only|keep the supplied|without fitting a new model|just correct|'
              r'check a signed|check the signed|without any additional modelling)\b'
              r'|(?:只|仅)(?:要|需)?(?:核对|复核|验算|审查|检查|审核|查验|验收)|原值不动|核验现有|只纠正|维持原案')
    if hit(r'改写成|给.{0,8}写一段|给.{0,12}写一封|不超过.{0,9}句的说明|用.{0,12}转述|'
           r'\b(?:replace the sentence|revise the wording|write a note|draft a notice|'
           r'summarize the approved|explain in plain language)\b'):
        deliver=True
    audit_only=hit(r'^\s*(?:please\s+)?(?:referee|audit|check|verify|review|reproduce)\b'
                   r'[^.?!]{0,100}\b(?:only|just|no new|without (?:building|fitting|designing|creating|adding))\b|'
                   r'^\s*(?:请)?(?:只|仅)(?:要|需)?(?:校对|校核|核查|复查|复核|审阅|验算|审计|核对|检验原|判断原)'
                   r'|\b(?:just|only)\s+(?:check|review|audit|verify|recompute|inspect)\b'
                   r'|\b(?:do not|without)\s+(?:refitting|retraining|re-fitting|fitting (?:a )?new|building (?:a )?new|developing (?:a )?new)\b'
                   r'|无需重拟合|不另建模|只检查|仅审查|不重新求解|只做核验|不需要新模型'
                   r'|无需另建|不做新分析|不要重新优化|不必重新建模|不做新计算|仅验算|只做算术|不另估计'
                   r'|\b(?:audit|verify|check|inspect|recalculate|review)\s+(?:the |this |these )?(?:reported|printed|published|quoted|claimed|existing|given|supplied|previous|team.s|our)\b')
    audit_only=audit_only or hit(
        r'\b(?:check|verify|recompute|inspect|audit|review)\s+(?:only|just)\b'
        r'|\b(?:second pair of eyes|check the arithmetic|check (?:whether|if) (?:the|this) (?:row|total|record|calculation|table|figure))\b'
        r'|只按[^。；]{0,32}(?:核对|复核|核验|验算)|(?:原表|草稿|原判据|报告|现稿).{0,50}(?:写错|算错|有误|这一步|复核这一|核对这一)'
        r'|(?:判断|核对|检查|查一下).{0,20}(?:算式|抄错|文字有没有|有没有写错|单位换算|算术错误)')
    audit_only=audit_only or (hit(
        r'校对|审稿|批注|核查|验算|核对|复核|校核|圈出|标明.{0,6}(?:错|问题)|'
        r'\b(?:audit|check|checking|review|proofread|verify|inspect)\b') and hit(
        r'原件|校样|验收意见|验收单|现成的|原始单据|已发布|已完成|同事|审稿批注|核对这句|既有.{0,6}报告|别替|不要补做|'
        r'\b(?:colleague.s|completed|finished|submitted|draft|reported|the bill|signed (?:record|map|table)|quoted claim)\b'))
    audit_only=audit_only or (hit(r'打[勾钩]|标错|指出对错|判[对正]误|写出更正|判为正确|'
                                  r'\b(?:mark|flag|label|tick|identify)\b.{0,52}\b(?:correct|wrong|incorrect|error)\b')
                              and hit(r'数字|账单|记录|算式|单据|表中|报表|图表|分母|'
                                      r'\b(?:claim|table|bill|sheet|figures?|record|calculation|values?)\b'))
    writing_limit=hit(r'^\s*(?:请)?(?:只|仅)(?:需|要)?(?:写|提交|交付|给.{0,12}写|起草|提供)'
                      r'[^。！？]{0,60}(?:短文|说明|图注|摘要|简报|信|通告|标题|海报|通知)'
                      r'|^\s*(?:please\s+)?(?:write|draft|deliver|supply|prepare|provide|i need|we want|we need)\s+(?:only|just)\b'
                      r'[^.?!]{0,95}\b(?:notice|memo|memorandum|paragraph|caption|article|report|letter|summary|release|abstract|reply|brief|note|message|email|flyer)\b')
    writing_limit=writing_limit or hit(
        r'\b(?:summari[sz]e|draft|write|turn|translate|rephrase|prepare|compose|rewrite|produce|convert|redraft|word)\b.{0,82}'
        r'\b(?:reply|email|note|footnotes?|message|letter|caption|notice|summary|memo|paragraph|announcement|briefing|leaflet|sentences?|public statement|press release|headline|handout|public bulletin|flyer|poster|plain language)\b'
        r'|(?:改写|概括|转述|撰写|起草|拟一|写一|写成|翻译|编写|拟写).{0,42}(?:信件|回信|说明|摘要|通知|短信|短笺|脚注|图注|短文|通告|海报|公告|简报|提示|文案|备忘录|邮件|指南)')
    writing_limit=writing_limit or hit(
        r'(?:整理成|转成|写成|代拟|只写|撰写|写论文|润色|翻成|改写|编写).{0,48}(?:文字|一段|短句|句话|一条|读者|说明段|符号说明|告示|模型假设|论文|读者|通俗表述|建议书|来信|附录|局限性)'
        r'|(?:不再做|不需要|无需|不展开).{0,15}(?:计算|分析|求解|推导|拟合).{0,18}(?:只写|只需说明|只整理)'
        r'|\b(?:write|condense|turn|format|rewrite|draft|translate|prepare|summari[sz]e)\b.{0,64}'
        r'\b(?:assumptions|limitations|definitions|letter|notation|blurb|text for|plain english|signage|short copy)\b')
    # Confirmed text can contain quantities, mathematical terms and future dates.
    # Check the requested edit separately from the quoted subject.
    writing_limit = writing_limit or hit(
        r'\b(?:polish|tighten|edit|shorten|condense|reword|revise|paraphrase|rewrite)\b.{0,78}'
        r'\b(?:wording|confirmed|signed.off|approved|notice|note|message|summary|statement|announcement|copy)\b|'
        r'(?:压缩成|改成|改写为|整理为|转化成|拟成|改为|提炼为|润色成).{0,38}'
        r'(?:一句|一条|提示|通知|导语|摘要|海报|告示|短信|短文|文字|简报|公告|标题)')
    check_record=hit(r'复算|验算|核对|核查|查错|检查.{0,6}(?:原有|已有)|校对|指出.{0,6}错|'
                     r'\b(?:recalculate|check|verify|audit|arithmetic|recompute|cross.check)\b')
    fixed_record=hit(r'已排好|已经排好|已写好|已经写好|不重排|只指出|违规处|现表|原稿|勘误|已完成|既定|已填|已给出|不动|已确认|原表|原单|不要改变|不要重新|保持原|表中写|表头|现有数字|原单|原结论|无需再|'
                     r'\b(?:accepted|signed.off|figure[s]? only|arithmetic only|entries only|unchanged|'
                     r'confirmed|provided calculation|already fixed|correct as printed|given totals?)\b')
    audit_only = audit_only or (check_record and fixed_record)
    writing_limit = writing_limit or hit(r'(?:为|给|替).{1,18}写.{0,26}(?:说明|通知|导语|短文|介绍|消息|标语|公告|信|摘要)')
    if writing_limit:
        deliver=True
    elif hit(r'写成?一(?:行|句|条|段).{0,16}(?:脚注|话|提示|说明|宣传语|注释|标语)|'
             r'贴一句.{0,12}提示|撰写.{0,12}(?:脚注|图说)|\b(?:one.line|one.sentence)\b.{0,32}(?:note|caption|reminder)'):
        writing_limit=deliver=True
    no_model=hit(r'不(?:需要|要求|要|用|得|必|再|需).{0,16}(?:重新建模|再建模|建立新模型|重新拟合|新增分析)'
                 r'|\b(?:without (?:a |any )?new (?:analysis|model)|do not (?:fit|model|redesign|recalculate))\b')
    if deliver and hit(r'核准|已确认|已表决|已经表决|纪要|签字|既定|审定|首段|给.{0,9}写一段|'
                       r'\b(?:signed|approved|without doing|without any new|already chosen)\b'):
        reuse=True
    # A fresh computation may precede the writing request. A reference to
    # earlier work is not itself a command to compute it a second time.
    fresh=fresh or hit(r'(?:^|[.!?]\s+)(?:calculate|forecast|estimate|compute|build|fit|predict|allocate|select)\s+'
                       r'(?!results?\b|errors?\b|intervals?\b)|(?:^|[。！？])(?:请)?(?:算出|计算|建模|求解|预测|估计|拟合|优化)')
    positive_request=hit(r'\b(?:also|separately|then|independently|and)\s+(?:build|predict|calculate|fit|estimate|forecast|optimi[sz]e)\b'
                         r'|(?:还需|另请|并且|并|再|还要|另行|同时|随后|另外|另)(?:据此)?(?:预测|估计|估算|拟合|算出|建立|求解|设计|计算|优化|分配|安排)')
    # A teacher may first ask to check the old work and then require a
    # new forecast. Keep both, including when the second task is a sentence.
    if (audit_only or audit) and hit(
            r'(?:^|[.?!][ ]+)(?:please )?(?:predict|forecast|estimate|optimi[sz]e|fit|design|build a model)\b|'
            r'(?:^|[。！？；])(?:请)?(?:预测|估计|估算|拟合|求解|优化|另建|设计)'):
        positive_request=fresh=True
    # "不再计算" and "不要再估计" do not request a second computation.
    if positive_request and re.search(r'(?:不|无须|无需|不要|不用|不得)再(?:计算|预测|求解|估计|估算|拟合|分配|安排)',q):
        remaining=re.sub(r'(?:不|无须|无需|不要|不用|不得)再(?:计算|预测|求解|估计|估算|拟合|分配|安排)','',q)
        positive_request=bool(re.search(r'(?:另|再|还需|并且|还要|同时|另外)(?:拟合|估计|估算|预测|算出|计算|设计|优化|求解|分配|安排)|'
                                    r'(?:^|[。！？])(?:请)?(?:估计|预测|算出|计算|设计|求解)',remaining))
    if audit_only and hit(r'\bwithout fitting (?:an? |the )?(?:parametric )?(?:distribution|lifetime|survival)|无需拟合.{0,10}分布') and not check_record:
        audit_only=False
    if deliver and positive_request:
        fresh=True
    if audit_only and not positive_request and hit(r'批注|校对|核查|圈出|\b(?:audit|check|checking|verify)\b'):
        # An audit note reports a verification. A mere request to typeset
        # already audited findings still belongs to writing.
        if not hit(r'已核实|核准|已审核|审定|\b(?:approved|already verified|already audited)\b'):
            writing_limit=False
    # A verb in a quoted artifact ("a draft caption says ...") does not
    # turn an instruction to check it into a request for a new artifact.
    discrepancy = hit(r'\b(?:check|compare|verify|audit|reconcile|inspect)\b|核对|复核|检查|比对') and hit(
        r'\b(?:discrepan\w*|mismatch\w*|missing or repeated|duplicat\w*|inconsisten\w*|'
        r'wrong denominator|same denominator|transcription error)\b|是否一致|错项|抄错|纠正|多记|漏记|重复记录|核错'
    ) and hit(r'\b(?:sheet|file|printed|roster|published|archive\w*|signed|approved|ledger|copy|lists?)\b|'
              r'记录|表格|已锁定|原表|归档|字典|现有')
    if discrepancy and not positive_request and not hit(
        r'\b(?:construct|fit|build|predict|derive|design|estimate|forecast|reassign|reallocate)\b'
        r'|重做|重新分配|重新排序|新建|估计|预测|拟合|建模|优化配置'
    ):
        audit_only=True
        writing_limit=deliver=False
    # Inspect the requested operation on an existing artefact. Words from a
    # printed calculation can describe a model even when no fit is requested.
    verification=hit(
        r'\b(?:audit|recheck|check|cross.check|verify|inspect|recompute|recalculate|test whether|'
        r'confirm whether|decide whether|is this|is that|identify|point out|find any|flag|spot)\b'
        r'|核实|复核|核对|核算|复算|校验|验算|校对|纠错|检查|核验|核查|审查|审核|查明|查找|对照|找出.{0,8}(?:错误|违规|不符|遗漏)')
    artifact=hit(
        r'\b(?:proposed|printed|published|reported|draft|provisional|signed|approved|'
        r'version|recorded|stated|claim|they wrote|summary|in the report|worksheet|spreadsheet|'
        r'tally|someone|assertion|proof|already|calculation|invoice|receipt|completed|ledger|'
        r'schedule|says|claims?|says that|conclusion|poster|diagram|caption|label|copy|tabulation)\b'
        r'|原表|附表|原有|原来|现有|原稿|原方案|原结论|已知结果|填好|给定方案|给定的方案|既有|原计划|已排|排定|'
        r'原始记录|汇总|记录单|计算单|报表|报告中|报告里|文中|声称|写成|写道|写着|草案|草稿|原文|原图|图注|初稿|方案表|账单|发票|收据')
    discrepancy_scope=hit(
        r'\b(?:correct|valid|matches?|agree|consistent|consistent with|arithmetic|as printed|only|'
        r'missing entries|violations?|violates?|contradiction|mistakes?|inaccurac\w*|accurate|counted twice|'
        r'totals?|feasibility|mismatch\w*|unchanged|as given|as supplied|do not change|without changing|'
        r'no new|without altering|don.t alter|leave .{0,16} as is)\b|'
        r'有无|对不对|对错|是否有误|是否正确|是否符合|复算|成立吗|一致|吻合|错误|误差出在|算对|违背|违反|违规|'
        r'不符|勘误|仅列|只列|哪些地方|原样|不改|保持不变|不要重|无需重|不需要另|不另|仅查|不要提出')
    new_goal=positive_request or hit(
        r'(?:^|[.?!]\s+)(?:please )?(?:design|compute|fit|find the (?:maximum|best|optimal)|'
        r'predict|forecast|model|solve|minimi[sz]e|maximi[sz]e|estimat[e]|choos[e]|simulat[e])\b|'
        r'(?:^|[。！？；])(?:请)?(?:估计|推导|求出|求解|设计|算出|提出|建立|预测|建模|模拟|优化)|'
        r'(?<!不)(?<!勿)(?<!不要)(?<!无需)(?:重新拟合|重新分配|重新设计|另给|另建|重新估计)|'
        r'选.{0,10}(?:最大|最小|最低|最高|最省)|\b(?:pick|solve for|choose the best|derive the|identify the best|fit the)\b')
    if verification and artifact and discrepancy_scope and not new_goal and not writing_limit and not blocked:
        audit_only=discrepancy=True
        deliver=False
    if not new_goal and not discrepancy and not audit_only and not blocked and hit(
            r'\b(?:turn|summari[sz]e|rewrite|draft|shorten|paraphrase|write|reword|prepare|translate|'
            r'compress|recast|edit|condense)\b|'
            r'转告|转述|写成|拟一|草拟|改写|告知|撰写|起草|提炼|改成|整理为|整理成|转为|压缩|转换成|翻译') and hit(
            r'\b(?:public|residents|readers|clients|passengers|visitors|schoolchildren|families|audience|'
            r'layperson|laypeople|plain language|non.technical|display|brochure|sentences?|noticeboard|'
            r'board members|email|speech|handout|instructions|poster|bulletin|release|short text|notice)\b|'
            r'公众|居民|读者|参观者|游客|家长|乘客|听众|非专业|新闻|普通人|同学|句话|一句|一行|一条|一段|'
            r'短句|简讯|简明|指南|通知|提示|标牌|图注|不超过.{0,8}字') and hit(
            r'\b(?:approved|adopted|agreed|confirmed|as supplied|verbatim|already approved|preserve|retain|unchanged|'
            r'without adding|do not add|no new|do not change|keep (?:the |every |all )?(?:figures|values|numbers|facts|wording)|only the|provided text|settled)\b|'
            r'已确认|已批准|已核准|已定|已决定|不改变|保留|不要增加|保持原|数字不变|不添加|不新增|不加入|照原|不作改动'):
        deliver=writing_limit=True
    # A printed phrase "was written as ..." need not be an instruction
    # to write. Conversely, "do not verify" is not a request to verify.
    record_question=hit(
        r'(?:核一下|核实一下|对一下|核对|复核|核算|查验|查一下|只需确认|帮忙确认|请判断|只判断|只需判断|只要判断|判定这|'
        r'核查|检查|是否符合|验一下|查一查).{0,44}(?:正确|有误|合规|一致|是否|符合|违反|满足|对得上|吻合|算错)|'
        r'\b(?:does|do|is|are|can|could)\b.{0,52}\b(?:match|agree|correct|hold|valid|satisfy|'
        r'add up|consistent|compliant|feasible as)\b')
    fixed_value=hit(
        r'备注|原表|原稿|清单|已经|已填|已签|写着|给出的结论|原约定|原始记录|这句话|这项结论|原计划|已勾|签好的|原方案|报表|'
        r'\b(?:existing|already|printed|entered|claim|reported|provided|signed|invoice|draft|'
        r'quote|sheet|statement|ledger|memo|approved|as written|as given|submission)\b')
    restate=hit(r'(?:请|替|帮|把|将|只需|仅需|仅要|只要|只写|为)[^。！？；]{0,22}(?:转述|写成|拟成|改写|代拟|表述为|压缩成|写一|起草|说成|'
        r'给.{1,10}看|提醒|告示|通知|便签|一句话)|'
        r'\b(?:draft|write|reword|explain to|translate|turn|compress|condense|restate|rephrase|prepare)\b'
        r'.{0,72}\b(?:an? |the |plain |short |simple |one.)?(?:notice|caption|reminder|sentence|'
        r'line|message|memo|sign|email|paragraph|note|bulletin|reply|handout|report|alert)\w*\b')
    omit_review=hit(
        r'(?:不用|无需|不要|不许|不必|毋须|无须|不再).{0,14}(?:校验|核算|检查|核对|重算|验证|复核|验算|计算)|'
        r'\b(?:without|do not|no need to|don.t|no)\b.{0,22}\b(?:recomput\w*|calculat\w*|check\w*|verif\w*|analysis|'
        r'new figures|further work)\b')
    if not new_goal and not blocked:
        if hit(r'(?:把|将|替|帮|给|请)[^。！？]{0,40}(?:改成|变成|整理成|转成|浓缩为|转为|概括成|转述成|改写为|改作|写成)'
               r'[^。！？]{0,36}(?:提醒|公告|通知|说明|简介|简报|告示|留言|标题|文字|短句|图注|一句|两句|三句|小段)') and hit(
               r'已确认|已经核准|已核准|已定稿|数字不变|保持不变|原样|已通过|不做新|不要增加|不要改动'):
            writing_limit=deliver=True
        if hit(r'\b(?:which|flag|identify|check for|list|mark)\b.{0,74}\b(?:violat\w*|mistake\w*|discrepanc\w*|breach\w*|inconsistenc\w*)\b') and fixed_value and hit(
                r'\b(?:without changing|without altering|without reassigning|without rescheduling|do not change|as written|unchanged|without reordering|leave .{0,18} in place)\b'):
            audit_only=discrepancy=True
            writing_limit=deliver=False
        if restate and omit_review and not record_question:
            writing_limit=deliver=True
            audit_only=discrepancy=False
        elif fixed_value and record_question and (not restate or hit(r'只判断|只需判断|仅判断|只核对|仅核对|仅验算')):
            audit_only=discrepancy=True
            writing_limit=deliver=False
    work=('writing' if writing_limit and ((no_model and not positive_request) or not (positive_request or
          re.search(r'^\s*(?:compute|calculate|predict|forecast|estimate|fit|solve|optimi[sz]e|design|simulate)\b|'
                    r'^\s*(?:请)?(?:计算|预测|拟合|估计|求解|证明|先算|先建立|优化)',q,re.I))) else
          'reuse' if audit_only and not positive_request and not re.search(
              r'^(?:please\s+)?(?:predict|design|model|build|estimate|optimi[sz]e)\b|^(?:请)?(?:预测|建模|设计|求解|优化)',q,re.I) else
          'writing' if deliver and not fresh and (reuse or hit(r'\b(?:captions?|proofread|abstract|'
          r'accessible|rewrite|translate|shorten)\b|改写|压缩|无障碍|图注|润色|译成|摘要')) else
          'reuse' if carry and reuse and not fresh and hit(
              r'\b(?:only|already|do not|existing order|same order|without|unchanged|fixed)\b'
              r'|已审核|只需|仅需|只要|原样|不变|无需|不要重|不得改|原顺序|不重新|直接代入') else
          'reuse' if audit and not fresh and not blocked else
          'insufficient' if blocked and not other else 'review')
    # Separate the operation being requested from words quoted from an old
    # document. Printed predictions, thresholds and schedules can all be
    # checked without estimating new values. Conversely an approved dataset
    # is not an approved decision or a fitted probability map.
    inspect_values=hit(
        r'\b(?:verify|audit|inspect|recompute|re-?calculate|check|recheck|cross.check|reconcile|flag|'
        r'correct any)\b.{0,64}\b(?:claim|percentage|proportion|total|sum|entries|accuracy|rate|denominator|'
        r'calculation|figures?|figures reported|claims|assignments?|arithmetic|numbers?|conflicts?|sources?)\b|'
        r'(?:复核|核对|逐行检查|逐项检查|核算|验算|重算|复算|校核|核验).{0,40}(?:表|单|原文|行|列|数字|比例|分母|分配|安排|方案|选择|计算|'
        r'错误|冲突|违规|是否|一致|相符|漏|原数|原值|合计|单位|件数|人数|口径|笔记|图表|图例)')
    keep_fixed=hit(
        r'\b(?:published|as stated|stated|existing|recorded|provided|supplied|printed|claims?|'
        r'approved|as reported|entry|entries|worksheet|old|without fitting|do not alter|unchanged)\b|'
        r'原表|表尾|原记录|原单|原方案|旧规则|上次|已有|原始|旧表|原数据|原报告|原稿|只复核|只核对|'
        r'已给|已有结果|原样|已执行|已完成|原有|原来|已排|排好|既定|这张表|这份表|本表|旧材料|现有表|现有方案|原有方案')
    continuing=hit(
        r'\b(?:and|then|next|afterwards?|also|in addition|separately|subsequently)\s+(?:please\s+)?(?:fit|solve|choose|select|'
        r'optimi[sz]e|reassign|design|develop|derive|compute|calculate|find (?:the|a) (?:cheaper|better|best|'
        r'minimum|maximum|least|most|lowest|highest|shorter|shortest|optimal|new)|predict|forecast|estimate|suggest a new)\b|'
        r'(?:然后|随后|接着|另外|另行|同时|并且|之后|还要|再请|还请|另请|并)(?:再|请|重新)?(?:拟合|推导|预测|估计|求解|优化|建模|设计|计算|算出|排出|提出新)')
    requested_decision=hit(
        r'\b(?:select|choose|pick|seek)\b.{0,80}\b(?:least|lowest|highest|maximi[sz]|minimi[sz]|most profitable|'
        r'best|cheapest|optimal|feasible)\b|\b(?:what|which).{0,55}\b(?:commit to|should .{0,28}announce)\b|'
        r'\b(?:learn|fit|estimate|construct)\b.{0,58}\b(?:calibration|conversion|mapping|curve|probabilities)\b|'
        r'(?:选择|选出|挑选|确定).{0,18}(?:最优|最小|最低|最大|最高)|'
        r'(?:用|由|根据).{0,18}(?:分数|打分|得分).{0,14}(?:换算|转化|转成|映射|校准).{0,14}概率')
    requested_copy=hit(
        r'改写|翻译|润色|转述|草拟|撰写|(?:请|要求|重新|并|只|仅).{0,22}写成|拟写|拟一|写[一二两三四五六七八九十\d]+[句行段条]|'
        r'\b(?:rewrite|translate|word a|rephrase|draft a|prepare a|compose|write a|write two|write one)\b')
    if not blocked and not continuing and not positive_request and not new_goal and (
            inspect_values and keep_fixed and not requested_decision and not requested_copy and not omit_review):
        work='reuse'
        deliver=writing_limit=False
        discrepancy=audit_only=True
        fresh=False
    if (not blocked and requested_copy and not (new_goal or continuing or positive_request)
            and hit(r'已审核|已审定|已核准|已核对|已确定|已确认|已批准|已定稿|已签字|不加新|不得增加|不增加|'
                    r'\b(?:approved|unchanged|confirmed|signed.off|verified|already accepted)\b')
            and hit(r'摘要|海报|图注|通知|提示|声明|简介|短文|简报|文案|标题|读者|几句|[一二两三四五六七八九十\d]+句|'
                    r'\b(?:notice|announcement|caption|public|plain language|poster|sentences?|report|email|blurb)\b')):
        work='writing'
        deliver=writing_limit=True
        discrepancy=audit_only=False
    if (not blocked and (inspect_values or verification) and not continuing and not requested_copy and not requested_decision
            and hit(r'只(?:要|需)?(?:复核|核查|核对|验算|检查|校核)|仅(?:需)?(?:复核|核查|核对|验算|检查|校核)')
            and hit(r'(?:不要|不得|别|勿|不必|不需要|无需)(?:重新|重排|另拟|另算|修改|更改|换|改)|只审旧|只审这批')
            and not hit(r'另(?:请|求|行求|行估计|请估计)|且(?:拟合|设计|优化|计算|求解)|并(?:给出新|重新|求解)')):
        work='reuse'
        deliver=writing_limit=fresh=False
        discrepancy=audit_only=True
    if (continuing and (inspect_values or verification) and work=='reuse' and not blocked
            and not hit(r'\b(?:do not|never|avoid|without|no need to)\b[^.?!;]{0,50}\b(?:and|then|also)\s+'
                        r'(?:compute|calculate|fit|predict|forecast|solve|choose|design|select)\b|'
                        r'(?:不必|不要|不得|禁止|无需|不用)[^。！？；，]{0,24}(?:并|随后|然后)(?:计算|求解|预测|拟合)')):
        work='review'
        discrepancy=audit_only=False
        fresh=True
    if (not blocked and not requested_copy and work in ('writing','reuse') and requested_decision
            and not hit(r'\b(?:just|only)\s+(?:check|verify|audit|rewrite)|'
                        r'\b(?:must not|do not|no need to|without|never)\s+(?:re)?(?:choose|select|fit|pick|model|design|'
                        r'optimis|optimiz|change|predict|estimat)|只核对|仅核对|只复核|只验算|不要重选|不重新|禁止重新|不做新')):
        work='review'
        deliver=writing_limit=audit_only=discrepancy=False
        fresh=True

    # Existing text, a frozen fitted model, and an unfitted new mapping are
    # three different starting points. Verify the requested operation itself.
    if not blocked and not positive_request and not continuing and not new_goal:
        if hit(r'(?:请|帮我|麻烦|只需|仅需|只|仅|请替我).{0,18}(?:校对|核算|核对|校核|复查|验算|复核)') and hit(
                r'图纸|清单|单位|数值|账簿|原稿|表头|各项|行号|原数|计算过程|计算单|是否.{0,16}(?:相同|对上|吻合|一致)') and not hit(
                r'另(?:求|算)|拟合新|求最优|新方案|另给|新预测|重算全|重新规划|写一|转述|改写|翻译|撰写'):
            work='reuse'
            discrepancy=audit_only=True
            fresh=deliver=writing_limit=False
        elif hit(r'(?:写成|代拟|起草|转成|改写|转述|撰写|写.{0,5}[句行段条封])[^。！？]{0,40}(?:文案|备忘|公告|展签|说明|通知|邮件|引言|导言|标题|信函|文字|摘要|手册|标牌|告示|短文|便条)') and hit(
                r'原话|不再|不增加|不修改|原有|已定|已通过|已确认|已经确认|保留|此前确认|已经决定|已审核|已审批|已经核准|已有'):
            work='writing'
            deliver=writing_limit=True
            fresh=discrepancy=audit_only=False
    # A numeric compression or reconstruction target need not be a request
    # to shorten prose. A held-out check does not imply a pre-existing fit.
    if not blocked and work in ('writing','reuse') and not hit(
            r'只核对|仅验证|只验算|只复核|只写|无需新分析|不要重|已经拟合|只转述|'
            r'\b(?:only check|verify only|just check|do not estimate|do not fit|without fitting|without refitting|'
            r'rewrite|proofread|write a memo|draft a|an existing estimate|as printed|no new model)\b'):
        if ((hit(r'降维|压缩|还原|映射') and hit(r'向量|矩阵|变量|系数|方向|投影|信号|主成分')
                and hit(r'正交|垂直|方差|协方差|特征值|重构|均方误差') and not hit(r'改写|简报|字数|短文|汉字|英文摘要|写一'))
        or (hit(r'\b(?:learn|fit|predict|estimate)\b.{0,74}\b(?:ratings?|scores?|prediction|preferences?|future outcomes?)\b')
                and hit(r'\b(?:unseen|latent|sparse|new (?:items?|units?|cases?)|missing|not rated|later ratings?)\b')
                and not hit(r'\b(?:edit|rephrase|only audit|check a|already fitted|precomputed|as supplied)\b'))):
            work='review'
            fresh=True
            deliver=writing_limit=discrepancy=audit_only=False
    if not blocked and not (new_goal or positive_request or continuing or requested_decision):
        confirmed=hit(
            r'\b(?:already|signed|approved|verified|agreed|agrees?|confirmed|accepted|given|prepared|'
            r'fixed figures|no new|no calculations?|unchanged|retain|preserve|as is|no additional|only the supplied)\b|'
            r'已确认|已经确认|已核定|已决定|已通过|已核准|已审定|不再|不增加|不重算|不引入|不得补|已知结论|原样保留|保留原')
        write_to=hit(
            r'\b(?:write|rewrite|give only|provide only|restate|prepare|(?<!a )(?<!the )draft|summari[sz]e|turn|convert|translate|'
            r'condense|shorten|recast)\b[^.!?]{0,93}\b(?:public|notice|message|note|update|letter|email|handout|'
            r'caption|client|audience|sentences?|paragraph|layperson|announcement|poster|press release|summary|'
            r'committee|explanation|readers?|managers?|visitors?)\b|'
            r'(?:请|帮忙|仅需|只需|只要|为|给|把|将)[^。！？，]{0,34}(?:写成|写.{0,4}[句行条段封]|概括成|转告|转述|改成|改写|转成|整理成|'
            r'压缩成|起草|翻成|转为|编辑为)[^。！？]{0,45}(?:提示|公告|告示|通知|短信|文案|邮件|新闻稿|简报|短文|说明|简介|信函|宣传|备忘|摘要|海报|展签|给.{0,10}看)')
        if (confirmed and write_to and work not in ('reuse','insufficient') and not hit(
                r'\b(?:do not|never|without|skip)\s+(?:writing|rewriting|write|draft|preparing)|'
                r'\b(?:derive|fit|compute|calculate|design|obtain|find|develop|produce)\s+(?:the |an? )?(?:formula|coefficients?|model|'
                r'equation|forecasts?|probabilit\w*)\b|'
                r'不(?:要|必|得|用|再|需).{0,4}(?:写成|改写|写一|撰写|起草)')):
            work='writing'
            deliver=writing_limit=True
            fresh=discrepancy=audit_only=False
        elif (hit(r'\b(?:audit|verify|recount|cross.check|inspect|recalculate|confirm|check|recheck)\b')
              and hit(r'\b(?:claimed|given|printed|reported|approved|recorded|already|as stated|existing|'
                      r'precomputed|submitted|adopted|proposed|table shows|sheet says|schedule says|announced)\b')
              and hit(r'\b(?:totals?|percentage|arithmetic|units?|sum|consistency|discrepanc\w+|whether it adds up|'
                      r'errors? in|violations?|wrong|correctly|mismatch\w*|typo|transcription|contradiction)\b')
              and not hit(r'\b(?:predict|estimate|optimi[zs]e|develop|propose|implement|choose|select|'
                          r'fit|model a|how many more|new strategy|construct|design|draft|write)\b')):
            work='reuse'
            discrepancy=audit_only=True
            deliver=writing_limit=False

    work, deliver, fresh, audit_only, discrepancy = _rules.resolve_delivery(
        q, hit, work, deliver, fresh, audit_only, discrepancy, blocked, continuing,
        new_goal, omit_review, positive_request, requested_copy, requested_decision)
    return dict(work=work,requested_forecast=future,explicit_gap=blocked,
                time_series_cue=future and regular and dated and not blocked,
                separate_static_output=blocked and other,current_task=static_request,writing=deliver,
                additional_work=fresh and work not in ('writing','reuse'),audit_only=audit_only,
                discrepancy_check=discrepancy and work=='reuse' and not deliver)


def structural_matches(text, *, confirmed_output=False):
    """Match independent object/relationship cues, never a contest year or question number."""
    q=' '.join(text.split())
    intent=intent_signals(q)
    if intent['work'] in ('writing','reuse','insufficient') and not (
            confirmed_output and intent['work']=='reuse' and not intent['explicit_gap']):return []
    result=relations(q)
    def cue(topic,*patterns):
        if topic in result:
            return
        matches=[]
        for p in patterns:
            hit=_rule(p).search(q)
            if not hit:
                return
            matches.append(hit[0])
        result[topic]=matches
    cue('integer-label-span',r'\b(?:channels?|frequencies|labels?)\b|频道|信道|频率|编号|标号',
        r'\b(?:sites?|transmitters?|vertices|vertex|edges?|lattice|neighbou?rs?)\b|顶点|邻居|站点|发射机|相邻',
        r'\b(?:differ|separation|apart|gaps?|spacing)\b|间隔|至少相差|差值|相隔',
        r'\b(?:at least|minimum|distance|within|span|integer)\b|至少|距离|最小|整数|跨度')
    cue('integer-label-span',r'irregular|non.uniform|differences?|distance|不规则|几何|间隔',
        r'interference|signal collisions|avoid .{0,15}overlap|干扰|冲突',
        r'transmitters?|stations?|antennas?|发射机|站点|基站|天线')
    cue('storage-routing',r'flooding|flood wave|hydrograph|洪水|洪峰|洪涝|洪灾',
        r'downstream|upstream|river|stream|creek|支流|干流|河段|上下游|下游',
        r'routing|flow|extend|reach|inflow|hydrograph|storage|传播|入流|上溯|回水|演进|水量')
    cue('storage-routing',r'\b(?:discharge|outflow|storage)\b|出流|蓄量|库容',
        r'\b(?:reaches|reservoirs?|rating table|in series|side storage)\b|侧向|侧区|串联|河段|水库',
        r'\b(?:hydrograph|time steps?|increments?|inflow|balance|monotone)\b|单调|入水|来流|流量过程|时间步|守恒')
    cue('held-probabilities',r'incremental|improv|compare|better|adds? value|改善|增益|是否更准|比较',
        r'\b(?:probabilit\w*|Brier|multiclass)\b|多类概率|概率预测|概率评分',
        r'held.?out|disjoint|holdout|unseen|grouped|留出|隔离|不重叠|未见')
    cue('response-calibration',r'\b(?:nonlinear|rational|power law|exponential)\b|非线性|幂律|指数曲线|有理式',
        r'calibrat|fit|estimat|recover|反求|标定|拟合|估计',
        r'parameters?|coefficients?|未知量|系数|参数',
        r'readings?|measurements?|observations?|data points|实测|测量|观测|读数')
    cue('episode-audit',r'预警|告警|报警|\b(?:alarms?|alerts?|warnings?)\b',
        r'命中|漏报|召回|提前报|报中|找回比例|\b(?:missed|hits?|recall|detected|warnable)\b',
        r'全部|完整|独立登记|实际事件|\b(?:entire|all|independent|eligible)\b')
    cue('episode-audit',r'预警|警告|警报|提醒|\b(?:alarms?|alerts?|warnings?)\b',
        r'下一|后一次|一场只|每次|首次|不重复|\b(?:next|at most once|once|first)\b',
        r'可报|机会|可发送|间隔|发报点|\b(?:opportunit\w*|schedule\w*|eligible|cooldown|minutes apart)\b',
        r'命中|漏报|找回|覆盖|比例|\b(?:missed|hits?|recall|caught|catch|fraction|share|covered)\b',
        r'发作|起点|事件|报警|发生|\b(?:onsets?|episodes?|events?|occurrences?)\b')
    cue('inventory-choice',r'少备|少订|缺货|不够用|\b(?:shortage|stockout|underage|understock\w*)\b',
        r'卖不掉|积压|剩余|滞销|多备|\b(?:surplus|leftover|unsold|overage|overstock\w*)\b',
        r'损失|费用|成本|利润|\b(?:charge|cost|loss|penalty|profit)\b')
    cue('recourse-actions',r'公布后|看到.{1,12}后|确定后|揭晓后|\b(?:announcement|after observing|becomes known)\b',
        r'挑|选择|补救|重排|决策|预订|\b(?:action|adjustment|recourse|booking)\b',
        r'平均花费|最小费用|信息价值|先知道|提前知道|\b(?:beforehand|profit|information|expected cost)\b')
    cue('ordered-feedback',r'反馈|反馈规则|调节量|\b(?:feedback|regulator)\b',
        r'推力|控制量|控制输入|执行器|线性递推|\b(?:input|actuator|effort|linear system)\b',
        r'平方|长期|累计偏差|累加|\b(?:infinite horizon|quadratic|long.run)\b')
    cue('frontier-switch',r'权重|偏好|\b(?:weight|weights|trade.off)\b',
        r'区间|并列|临界|排第一|\b(?:ranges?|intervals?|ties?|switch)\b',
        r'可行|备选|候选|各方案|路线|方案|\b(?:plans?|alternatives?|options?|choices?)\b')
    cue('risk',r'\b(?:worst|costliest|largest|upper tail|lower tail)\b|最坏|最高损失|最差',
        r'\b(?:probability mass|probability for|tail probability|percent of probability)\b|概率质量|尾部概率|尾部均值',
        r'\b(?:average|mean|expected|losses)\b|平均|期望损失')
    cue('pair-skill',r'对阵|交过手|碰面|两两对决|\b(?:head.to.head|meetings|pairwise|opponents?)\b',
        r'胜负|胜率|实力|输赢|\b(?:win|wins|strengths?|won|beats)\b',
        r'机会|实力|能力|概率|\b(?:strength|skill|probability|chance)\b')
    cue('coupled-history',r'联合|互相|共同预测|\b(?:joint|together|both|coupled)\b',
        r'多项序列|几条序列|两条序列|\b(?:series|measurements)\b',
        r'历史|滞后|过去值|\b(?:earlier|observations of both|prior measurements|past values|previous|lagged)\b')
    cue('ode',r'\b(?:erosion|loses thickness|surface recession|thickness loss)\b|侵蚀|磨蚀|厚度减少',
        r'\b(?:duration|threshold|stress|rate|until)\b|剪应力|速率|时长|持续时间')
    # Joint mathematical signatures take precedence over isolated nouns.
    # No label, date or numerical result is used as a dispatch key.
    cue('regularized-inverse',r'重建|反演|还原|\b(?:reconstruct|recover|inverse|restore)\b',
        r'平滑|相邻.{0,12}差|相邻.{0,12}变|差分惩罚|\b(?:smoothness|roughness|penali[sz]\w+|squared cost|regulari[sz]\w+)\b',
        r'线性|观测|测量|传感器|信号|\b(?:weighted sum|measurements?|readings?|linear|signals?|sensors?)\b')
    cue('observed-integral',r'流量|速度|功率|变化率|浓度|流速|\b(?:flow|rate|speed|velocity|power|concentration)\b',
        r'测量|读数|采样|记录|不等距|\b(?:readings?|samples?|sampled|record\w*|log|uneven times|irregular)\b',
        r'累计量|总量|体积|总功|净流|总路程|积分|\b(?:net volume|accumulated|integral|total energy|total distance|total volume|total amount)\b')
    cue('observed-derivative',r'相邻|离散|前后|采样|等距|\b(?:adjacent|samples?|neighboring|neighbouring|grid spacing)\b',
        r'读数|测量|数据|位移|变化|\b(?:readings?|positions?|observations?|displacement|measurements?)\b',
        r'加速度|导数|变化率|梯度|\b(?:derivative|slope|acceleration|gradient)\b')
    cue('inverse',r'系数|参数|常数|\b(?:coefficient|parameters?|constants?)\b',
        r'估计|定下来|拟合|反求|标定|\b(?:estimate|determine|fit|calibrate|recover)\b',
        r'记录|测量|误差|观测|\b(?:readings?|observations?|measurements?|data)\b')
    cue('unknown-combination',r'\b(?:separately|pin down|unique\w*|individually)\b|能否分开|分别确定|唯一确定',
        r'\b(?:coefficient|parameters?|capacity|constants?)\b|系数|参数|常数',
        r'\b(?:observ\w+|readings?|recorded|trace|measure\w*)\b|观测|读数|实测|记录')
    cue('system-identification',r'过去|前[几一二两三四五六\d]+次|最近|滞后|\b(?:previous|lagged|past|delayed)\b',
        r'输入|挡位|档位|控制量|激励|\b(?:inputs?|settings?|control signal|stimulus)\b',
        r'权重|加权和|系数|线性|参数|\b(?:coefficients?|linear|weights?|weighted sum)\b')
    cue('ode',r'\b(?:angular|rotation|torque|pivot|inertia|friction|resisting force|drag|deceleration)\b|阻力|阻尼|角速度|力矩|转动惯量',
        r'\b(?:when|stops?|speed|first pass|released|time to|how far)\b|多久|停止|时间|速度|首次')
    cue('ecological-coupling',r'\b(?:hunter\w*|predators?|consumer species|grazers?)\b|捕食者|天敌',
        r'\b(?:plant eaters|prey|encounters?|two populations|food)\b|猎物|食物|被捕食',
        r'\b(?:number|rates?|peak\w*|growth|product)\b|种群|增长|数量')
    cue('resource-balance',r'\b(?:coupled tanks?|mixed reservoirs?|tanks?.{0,25}tanks?)\b|两槽|两个.{0,9}(?:水箱|水池|槽)|两池',
        r'\b(?:flow|concentration|transfer)\b|互送|交换|浓度|搅匀')
    cue('continuous-growth',r'承载|上限|总面积|最大容量|饱和|\b(?:carrying capacity|capacity limit|saturation|levels? off)\b',
        r'增长率|净增长|增长速度|\b(?:population|growth rate|initial size)\b',
        r'初值|比例|连续|起始|\b(?:continu\w+|fraction|initial|when)\b')
    cue('thermal',r'板厚|薄板|薄片|厚度|热扩散|\b(?:slab|sheet|diffusion|thickness|rod)\b',
        r'隔热|比热|导热|温度|升温|\b(?:heat|temperature|insulated|thermal)\b',
        r'初始|起初|多久|随时间|\b(?:over time|initial|how long|when|minutes)\b')
    cue('allocation',r'配方|调配|混合|掺混|\b(?:blend\w*|mixture|mixing|ingredients?)\b',
        r'成本|单价|每吨|最低费用|\b(?:prices?|cheapest|costs?|least expensive)\b',
        r'配比|含量|重量|总重|上下限|\b(?:percentages?|fractional|limits?|proportion|amounts?)\b')
    cue('shortest',r'路段|走廊|双向|单向|道路|\b(?:roads?|one.way|links?|paths?|directed)\b',
        r'最快|最短|最低代价|最少时间|\b(?:quickest|least charge|minimum distance|fastest|lowest cost)\b')
    cue('shortest-negative',r'负值|负权|为负|可为负|\b(?:negative|rebates?)\b',
        r'路径|路段|环路|有向图|\b(?:one.way|directed|loop|path|road|edges?)\b',
        r'最小|最短|无限|最少|\b(?:minimum|shortest|least|without limit|unbounded|cheapest)\b')
    cue('network-tree',r'互通|连通|连接所有|全部相通|\b(?:connect\w*|linked|join)\b',
        r'造价|总长|铺设|建设费用|\b(?:total (?:cost|length)|least cable|minimum construction|build cost)\b',
        r'最低|最小|最少|节省|\b(?:minimi[sz]e|minimum|cheapest|least)\b')
    cue('bottleneck-flow',r'容量|流量|最多能|上限|\b(?:capacity|maximum|throughput|limits?)\b',
        r'不许积存|中转|不蓄|中间节点|入口.{0,12}出口|\b(?:source|sink|does not accumulate|no storage|intermediate nodes?)\b',
        r'送风|运输|送到|通过|输送|\b(?:flow|move|transport|send|deliver)\b')
    cue('assignment-menu',r'\b(?:allowed pairs?|each pair|eligible for|some pairs|qualified|can cover)\b|允许配对|每个岗位|每人只能',
        r'\b(?:every|each|just one|one per|distinct|at most one)\b|只能|至多一|恰好一|一一',
        r'\b(?:volunteers?|guides?|tasks?|workers?|students?|drivers?)\b|员工|人员|配对|分配')
    cue('operations-rule',r'先到先|逐个办理|先来先|按到达|\b(?:first come|first.in|in order of arrival)\b',
        r'工序|排队|服务|等候|\b(?:queue|server|waiting|service|completion)\b')
    cue('sequential-policy',r'折扣因子|折现率|折扣收益|长期折现|\b(?:discount factor|long.run discounted|discounted cost|discounted reward)\b',
        r'行动|状态|策略|维修|\b(?:probabilit\w*|transitions?|policy|rule|action)\b')
    cue('fixed-regret',r'事后|已知情况|知道后|先知道|\b(?:hindsight|known in advance|had we known|perfect foresight|in retrospect)\b',
        r'遗憾|差额|差距|后悔|\b(?:regret|gap|extra cost|shortfall|difference)\b',
        r'最小|最坏|最大|\b(?:smallest|worst|largest|minimi[sz]e)\b')
    cue('voting-power',r'通过议案|票数|投票|\b(?:votes?|voting|passes a motion|ballots?)\b',
        r'关键|顺序|累积|表决|\b(?:pivotal|orders?|running total|quota|decisive)\b',
        r'权重|概率|几次|多少次|\b(?:how often|probability|members?|power)\b')
    cue('allocation-game',r'子集|所有排列|加入顺序|\b(?:subset|coalitions?|joining orders|joined)\b',
        r'贡献|增益|分摊|分配|\b(?:additional|incremental|contribution|split|share|divide)\b',
        r'合作|收益|节省|\b(?:savings|surplus|together|profit|value)\b')
    cue('strategic-response',r'单独改|单方|单边变更|独自偏离|\b(?:unilateral|switch alone|own choice)\b',
        r'多赚|赚得|获益|收益|赚多少|\b(?:improve|benefit|payoff|profit)\b')
    cue('sequential-player',r'先.{0,7}承诺|先定|先报价|\b(?:first commits|moves first|commits before)\b',
        r'利润|收益|价格|供货|\b(?:prices?|profit|payoffs?|supply)\b',
        r'看到|看见|回应|随后|才定|\b(?:then|response|reacts?|observes?)\b')
    cue('bilateral-surplus',r'保底|谈不成|不合作|单干|\b(?:walk away|outside option|disagreement)\b',
        r'相乘|乘积|双方增益|\b(?:product|gains|surplus)\b')
    cue('ratings',r'用户|读者|观众|客户|\b(?:users?|readers?|customers?)\b',
        r'打分|评分|几星|星级|\b(?:ratings?|rated|stars?)\b',
        r'未看|空白|未读|空着|其他人|预测|\b(?:unseen|unrated|recommend|predict|sparse)\b')
    cue('mixed-sources',r'混合矩阵|混合信号|线性混合|多个源|\b(?:mixture|mixing|sources?)\b',
        r'非高斯|独立|统计无关|\b(?:independent|non.gaussian)\b',
        r'波形|信号|录音|话筒|\b(?:recordings?|waveforms?|microphones?|signals?)\b')
    cue('predictor-reduction',r'线性组合|正交|垂直|投影|\b(?:projection|linear combination|orthogonal)\b',
        r'样本差异|方差|相关尺寸|指标|降维|\b(?:variance|variation|correlated|features?)\b')
    cue('signal',r'\b(?:record|tones?|samples?|vibration\w*|recording)\b|振动|信号|采样',
        r'\b(?:hz|frequencies|frequency|tones?|spectrum)\b|频率|赫兹|频谱')
    cue('readable-tree',r'\b(?:branches|branch|if.then|splits?|rules?|sorting chart)\b|分支|判断流程|分叉|判别树',
        r'\b(?:threshold|cutoff|labeled|labelled|yes.or.no|single measurement)\b|阈值|门槛|单个特征|标签',
        r'\b(?:class\w*|depth|labeled|labelled|answer|learn|new batches)\b|分类|类别|深度|层数')
    cue('classification',r'\b(?:odds|declined|accepted|funded|success or failure|yes or no|marked|binary)\b|胜算|成败|二元|是否成功',
        r'\b(?:new|probabilit\w*|risk|predict|chance)\b|预测|概率|风险')
    cue('conditional-choice',r'恰好选一|只选一|只会选一|只能选一|\b(?:choose exactly one|one selection|single choice)\b',
        r'所有展示|每次|候选|选项|被选|\b(?:menu|options?|per group|candidates?|alternatives)\b',
        r'概率|机会|偏好|\b(?:probability|odds|preferences?)\b')
    cue('group-mean',r'因素|随机分配|处理组|\b(?:factorial|randomized|factor|treatments?|per combination)\b',
        r'交互|均值|平均差|\b(?:interact\w*|average|effect on the mean)\b')
    cue('counts',r'每.{0,6}小时|开放时长|人年|暴露量|\b(?:exposure|operating hours|per person|person.time)\b',
        r'次数|频次|发生率|维修率|\b(?:number of|events?|counts?|incidents?|failure rate)\b')
    cue('noisy-scale',r'\b(?:measurement|instrument|observation|timing)\b|仪器|测量|观测',
        r'\b(?:variance|precision)\b|方差|精度',
        r'\b(?:straight line|linear fit|slope|regress\w*)\b|直线|斜率|回归')
    cue('scale-dynamics',r'方差|波动大小|\b(?:variance|volatility)\b',
        r'误差平方|冲击平方|平方残差|上一期方差|\b(?:squared residuals?|squared errors?|past shocks?|previous variance)\b')
    cue('censored-duration',r'仍亮|仍在|未坏|未失效|仍没发生|\b(?:still running|not yet|still lit|still intact|still functioning|survived)\b',
        r'巡查结束|观察天数|随访|检查结束|\b(?:follow.up|last seen|censor\w*|end of observation)\b')
    cue('competing-outcomes',r'\b(?:either outcome ends|permanent exit|competing events?|removes? (?:the )?possibility)\b|结局互斥|先发生|其中一种就结束',
        r'随访|截止|失访|首次|\b(?:still open|follow.up|cutoff|censor\w*|first)\b')
    cue('finite-survey',r'分层|每层|各层|\b(?:each stratum|stratified)\b',
        r'抽样|抽了|随机|不放回|\b(?:random|without replacement|sampled)\b')
    cue('controlled-mix',r'同一构成|相同占比|各占|共同权重|\b(?:mix|composition|common weights?)\b',
        r'缺失|空缺|未填|空白|\b(?:blank|unresolved|missing outcomes?)\b',
        r'比例|差异|上下界|\b(?:rates?|bound|difference|fractions?)\b')
    cue('paired-lag',r'照抄|复制|直接用|重复|\b(?:repeat|copies|copy)\b',
        r'前[一二三四五六七\d]+[天日周月期]|上周|昨天|\b(?:previous day|yesterday|a week ago|last week)\b',
        r'预报|真值|误差|预测|\b(?:forecast|error|miss|prediction)\b')
    cue('seasonal',r'逐月|每月|年度|旺季|\b(?:monthly|quarterly|season)\b',
        r'年内|旺季|随新数据|起伏|\b(?:recurring|repeats|yearly pattern|seasonal)\b',
        r'未来|接下来|预测|趋势|\b(?:ahead|trend|predict|coming)\b')
    cue('coupled-history',r'两条|多条|多项|\b(?:two|multiple|several)\b',
        r'序列|时间序列|\b(?:series|time series)\b',
        r'滞后|各自过去|过去值|预测|\b(?:lagged|earlier|previous|forecast|predict|past)\b')
    cue('differenced-history',r'\b(?:day.to.day|week.to.week|stationary|differences?|stable mean|changes have)\b|差分|变化量平稳',
        r'\b(?:shocks?|innovations?|autocorrelation|past changes|moving average)\b|过去冲击|过去误差|差分后',
        r'\b(?:coming|forecast|extrapolat\w*|predict|future)\b|预测|未来')
    cue('joint-calibration',r'\b(?:exchangeability|exchangeable|calibration sample|calibration set)\b|可交换|校准集|校准样本',
        r'同时覆盖|覆盖整个|最大.{0,7}误差|\b(?:cover.{0,25}together|largest scaled|simultaneous coverage|joint coverage)\b')
    cue('random-increments',r'\b(?:gaussian|normal)\b|高斯|正态',r'\bincrements?\b|增量',
        r'独立|方差|\b(?:independent|variance)\b')
    cue('finite-repairs',r'故障率|报修|故障|\b(?:breakdowns?|failures?|machines?)\b',
        r'维修|修理|技师|\b(?:repairs?|repairers?|technicians?)\b',
        r'有限|停机|运行中|不再报|\b(?:finite|operating|working|only while running)\b')
    cue('queues',r'\b(?:room for|turned away|if full|finite waiting)\b|满员|满时拒绝|等待名额',
        r'\b(?:arrivals?|service|clerks?|servers?)\b|排队|到达|服务')
    cue('steady-source',r'稳态|稳定后|恒定端温|\b(?:steady.state|steady temperature|equilibrium profile)\b',
        r'热源|导热|棒|杆|导体|热流|\b(?:heater|conduction|heat flux|conductivity|heat flow|heated rod)\b',
        r'端|温度|加热|热量|\b(?:end|ends|temperature|watts?|flux)\b')
    cue('ode',r'温差|温度|趋近|冷却|\b(?:temperature|cool\w*|heating|ambient)\b',
        r'正比|变化速率|剩余差|成比例|\b(?:rate proportional|proportional to|approaches|remaining gap|half.life)\b')
    cue('continuous-queue',r'等待|队长|队伍|等候|排队|\b(?:queue|waiting line|waiting time|time spent waiting|line peak)\b',
        r'流率|连续流|每分钟.{0,12}到达|分段速率|\b(?:continuous flow|fluid|arrival rate|arrivals per|rate changes)\b')
    cue('controlled-mix',r'原始排名|总体.{0,6}率|合并.{0,5}率|构成不同|分层.{0,6}比较|\b(?:pooled|combined|overall|raw rate)\b',
        r'同一权重|相同构成|按照?.{1,14}占.{1,10}成|标准化|统一构成|\b(?:common weights|same mix|standardize|target population)\b')
    cue('finite-transition',r'每[天周期]|逐步|转移|每次|\b(?:daily|each day|moves|transitions?|at each step)\b',
        r'无车|位置不变|库存|另一站|移到|留在原|状态|\b(?:other station|stays put|state|location|remains there|empty station)\b',
        r'期望|流失|分布|概率|\b(?:probabilit\w+|expected number|distribution)\b')
    cue('decision',r'必须当场|是否接受|接受或拒绝|不可取消|先接|立即决定|\b(?:accept\w*|decline|turn(?:ed)? down|take now|cannot defer|reserve a slot)\b',
        r'报价|下一次|随后|名额|剩余容量|\b(?:offers?|unused slot|available slots|future orders|later offers|price appears|limited places)\b',
        r'收益|最优|利润|期望|\b(?:maximize|expected|best policy|worth|value|optimal)\b')
    cue('robust',r'风况|不确定|情景|两种情况|两种情形|\b(?:scenarios?|uncertain|both wind|every condition|both conditions)\b',
        r'事前|提前|事先|锁定|始终|较大.{0,8}尽量小|\b(?:same setting|one speed|fixed before|in advance|in both|worst)\b',
        r'取值|上限|损失|时间|耗电|功率|风险|\b(?:limit|loss|energy|maximum|time|feasible|capacity)\b')
    cue('paired-performance',r'组内交换|配对|成对|随机顺序|\b(?:pair together|swap independently|paired|each pair|within.pair)\b',
        r'随机|差值|平均差|显著|\b(?:mean difference|average saving|coin|random|permutation|sign test)\b')
    cue('priority-allocation',r'各得|分给|分配|分组|\b(?:split|districts?|groups?|allocate)\b',
        r'最少的|较低的|最差|最低|最小|\b(?:worst|least served|minimum achievement|maximin)\b',
        r'尽可能高|完成率|尽量大|公平|满意率|\b(?:as large|largest|fairness|target fraction|as high|maximize)\b')
    cue('coverage-sites',r'覆盖|触达|\b(?:covered|reached|covers|reaches|served)\b',
        r'至少|所有|每[个处条座]|任一|\b(?:every|each|all|at least one|any single)\b',
        r'最少|最低|预算|建站|部署|布设|\b(?:subset|cost|sites?|budget|install(?:ed)?|place)\b')
    cue('bottleneck-flow',r'容量|上限|限流|\b(?:capacity|capacities|flow limit)\b',
        r'管道|管网|配流|水源|运出|\b(?:pipes?|sources?|sink|flow network|terminals?)\b',
        r'输送|可送|水量|流量|能送|配流|\b(?:throughput|flow|can be sent|maximum)\b')
    cue('finite-survey',r'按档|各档|每个层|层内|组内|各组|各层|分层|\b(?:within each|every stratum|subgroups?)\b',
        r'随机抽|抽样|抽查|抽取|样本量|\b(?:randomly sampled|samples?|sampled)\b',
        r'估算|推断|覆盖率|估计|全批|总体|\b(?:estimate|population|fraction|total)\b')
    cue('competing-outcomes',r'永久|互斥|不可逆|\b(?:irreversible|mutually exclusive|cannot then|terminal)\b',
        r'在险|删失|随访|失访|首次发生|\b(?:at risk|follow.up|dropouts?|first event|censor\w*)\b')
    cue('controlled-mix',r'目标权重|标准化|同一人群|固定构成|\b(?:common mix|target (?:mix|weights)|standardized|standardised)\b',
        r'失访|未观测|结果缺失|缺失结果|\b(?:missing outcomes?|outcomes? (?:were |are )?lost|unobserved outcomes?)\b')
    cue('paired-lag',r'滞后|前[一二三四五六七\d]+[天日周月期]|上一[日周月期]|\b(?:lagged|lag of|yesterday|previous (?:day|period|week))\b',
        r'误差|预测规则|共同样本|可见历史|\b(?:error|forecast rules?|paired|score)\b',
        r'预测|预报|估计|报数|\b(?:forecasts?|predictions?|predict)\b')
    cue('paired-deployment',r'站点|医院|门店|客户|跨组|对象|不同用户|\b(?:stores?|new sites?|subjects?|clients?|hospitals?|unseen units?)\b',
        r'留出|泛化|外推|等权|\b(?:held out|holdout|leave out|equal weight|generalize)\b',
        r'验证|误差|预测|泄漏|\b(?:validate|errors?|prediction|leakage)\b')
    # A score calculation on supplied labels has no predictive learner.
    # Use the evaluation route with its stated comparison-design check.
    cue('paired-deployment',r'分数|评分|\bscores?\b',
        r'持平|平分|并列|\bties?\b',r'半分|一半|0\.5|half (?:a )?(?:point|credit)',
        r'正例|正类|瑕疵|阳性|\bpositives?\b',r'负例|阴性|负类|完好|\bnegatives?\b',
        r'平均得分|配对概率|mean score|probability of .{0,15}ranking')
    cue('paired-deployment', r'漏报|漏掉|漏检|漏圈|false negative|missed positives',
        r'误报|误判|误检|误圈|false positive|false alarm',
        r'倒数|调和平均|harmonic mean|reciprocal|f1(?:.score)?\b',
        r'分母|比例|查准率|precision|ratio\w*', r'综合分|得分|score|measure')
    cue('balance',r'热容|温差|换热|散热|传热|热流|\b(?:conduction|temperature difference|thermal capacity|heat flow)\b',
        r'环境|节点|冷却|升温|降温|温度|交换|\b(?:temperature|ambient|cooling|heating|degrees)\b')
    cue('balance',r'\b(?:well.mixed|mixed tank|inflow|outflow)\b|均匀混合|持续搅拌|流入|流出',
        r'\b(?:concentration|mixing|per (?:minute|hour)|liters?)\b|浓度|每分钟|每小时|升每')
    cue('recourse-actions',r'事前|一开始|先决定|提前|事先|先选|早上|早晨|\b(?:in advance|before|initial|at first)\b',
        r'转运|重新分配|再调整|重排|补救|后续调配|临时增补|\b(?:transfer|reallocate|recourse|reassign|rearrange|readjust)\b',
        r'情景|知道.{0,12}需求|需求.{0,12}概率|概率未知|信息价值|知情|\b(?:observ\w*|uncertainty|scenarios?|perfect information)\b')
    cue('observed-quantile',r'\b(?:median|quartiles?|interquartile range|percentiles?)\b|中位数|分位数',
        r'\b(?:today|current|measured|observed|sample|given values|per unit)\b|样本|当日|同日|已测|当前|今年|已有统计')
    cue('search-update',r'未找到|没有发现|未检出|漏检|搜寻|寻找|\b(?:unsuccessful|not found|miss a|can miss|failed attempt)\b',
        r'返回|剩余|再查|地点|顺序|搜索|\b(?:search|revisit|rooms?|prior|belie[fv]|next location)\b')
    cue('forced-motion',r'运动|速度|航行|移动|\b(?:flight|motion|velocity|friction|trajectory|winds?)\b',
        r'落地|落点|受力|着陆|运动方程|\b(?:landing|forces?|time aloft|lands?|launch)\b')
    cue('equipment-routing',r'\b(?:pickup|pick up|collect|delivery|handovers?|drop off)\b|取货|交货|取件|送件|配送|装卸',
        r'\b(?:depot|appointment windows|pickup until|trucks?|vans?|loads?|storerooms?)\b|仓库|回库|载重|容量|时窗')
    cue('assignment-menu',r'录取|学员|员工|工作坊|岗位|匹配|入选|分配志愿|\b(?:participants?|workers?|applicants?|students?|volunteers?)\b',
        r'愿意|志愿|最差|名额|资格|不能分去|每人至多|\b(?:eligible|preferences?|worst rank|quota|choices)\b')
    cue('resource-scheduling',r'工时|可到岗|可用时段|资格|工种|上岗|班表|\b(?:workers?|qualified staff|shifts?|workforce)\b',
        r'安排|排出|班表|连续完成|最少.{0,6}人|排班|\b(?:fewest staff|minimum staff|roster|staffing|schedule)\b')
    cue('bottleneck-flow',r'失效|停用|中断|关闭|断开|\b(?:outage|failure|closure|closed link)\b',
        r'桥|可通过|网络流|接收上限|路网|运输|外运|道路|\b(?:capacities|flow network|network|bridge|shipments?)\b')
    cue('balance',r'焦耳|热容|每分钟.{0,8}传入|水量|盐量|含盐量|混合|盐度|溶质|散热|\b(?:mixed tank|salinity|loss to the room|heat capacity)\b',
        r'温度|小时|升高|降低|流出|流入|流量|液面|盐度|\b(?:setting|duration|temperature|hours?|flow|initial)\b')
    cue('inverse',r'\b(?:combined loss|only total|total alone|only the sum|sum of the rates)\b|总损失|合计流量|只观察到总|只能测到总',
        r'\b(?:separate|isolate|seepage|exits|one source|evaporation|repeatability)\b|分离|分别|单独|两种|分摊')
    cue('operations-rule',r'排队|班次|队伍|队长|服务能力|等待时间|\b(?:waiting|wait in order|work benches|servers?|waiting time|standing in line)\b',
        r'服务|到站|接收|人数|上限|放行|到达|\b(?:service|arrivals?|no-shows?|arrival offsets|free bench|appointments?)\b')
    cue('censored-duration',r'\b(?:still intact|exit cycle|still being watched|administrative reasons|'
        r'remained under observation|administrative censoring|last through|last beyond)\b|行政删失|仍在跟踪|尚未失效',
        r'\b(?:age|days|cycles|years|failure|fraction|survival|failed|tore|until)\b|时长|寿命|年|循环|故障')
    cue('staggered-adoption',r'陆续|分批|依次实施|先后取消|错期|\b(?:different quarters|different times|phased in)\b',
        r'实施前|实施后|取消|未改|始终保留|未实施|\b(?:untreated|before adoption|after adoption|never adopted)\b')
    cue('two-groups',r'\b(?:randomly assigned|randomized|randomly directing|at random)\b|随机分派|随机分配|随机分组',
        r'\b(?:estimate|compared|chance|effect|proportion|change|difference|version)\b|差值|比例|效应|变化')
    cue('conditional-trials',r'退货|退回|熄灭|中断|\b(?:copies delivered|return rates?|units returned|returns and)\b',
        r'每次|持续时间|概率|时长|批次|\b(?:price|week|returns|volume|unsold)\b')
    cue('deployment-outcome',r'首次发布|发布时|上线时|\b(?:at launch|first listed|first listings?|at registration)\b',
        r'概率|成功|转化|\b(?:probability|likelihood|conversion|predict|risk)\b')
    cue('multi-period-peak',r'有任何一天|任一时刻|任何时段|任一日|\b(?:any one day|any single day|any day)\b',
        r'不足|短缺|不够|风险|超额|\b(?:insufficient|shortage|too few|run out)\b')
    cue('ode',r'力|速度|温度|流量|浓度|水位|电量|液面|变化率|水温|散热|加速|冷却|\b(?:forces?|temperature|velocity|heat loss|cooling|growth rate|discharge)\b',
        r'时刻|多久|几分钟|下降到|达到|降到|如何变化|随时间|随高度|初始值|初始状态|\b(?:how long|flight time|initial state|change over time|rate of change|cools? to)\b')
    cue('inverse',r'\b(?:unknown|infer|work backwards|recover|estimate the missing|calibrate|estimate the coefficient)\b|反推|辨认|估计未知|求出未知|反求|估算.{0,6}系数',
        r'\b(?:readings?|measurements?|trials?|observed)\b|实测|观测|试验|测量|传感器',
        r'\b(?:coefficient|parameter|conductivity|resistance|diffusivity|rate constant|physical|heat input)\b|系数|常数|参数|热阻|导热率|渗透率')
    cue('ecological-coupling',r'捕食|被捕食|以.{1,8}为食|天敌|食草|相互竞争|争夺资源|\b(?:prey|predators?|feeds on|compete for|competition for resources)\b',
        r'死亡|繁殖|种群|密度|出生|数量|增长率|物种|\b(?:density|abundance|breeding|reproduction|species|growth|populations?|death)\b')
    cue('local-stability',r'不再变化|保持恒定|平衡|平稳状态|稳态|\b(?:rest point|unchanged state|steady|equilibrium|constant levels?)\b',
        r'轻微干扰|微小扰动|恢复|回到|偏离|稳定性|\b(?:returns?|stable|perturbed|disturbance|small change)\b')
    cue('cluster',r'没有标签|没.{0,6}标签|无标签|未标注|形状|相似|习惯|典型|自然分群|不同模式|\b(?:unlabel[l]?ed|no labels|similar|patterns?|profiles?|typical|shape|habits?)\b',
        r'分成.{0,5}[类群组]|划分为.{0,6}[组类群]|分几类|分群|归成|自然分组|聚成|\b(?:group them|cluster|group by|divide into|group similar|groups? of similar|group the)\b')
    cue('classification',r'经标注|已标明|(?<![目指坐商])标为|贴有|已知结果|正负样本|良品|标记为|(?<![没未])有标签|\b(?:mark(?:ed)?|label(?:l)?ed|known outcomes?|positive cases|confirmed|training labels?)\b',
        r'判别|分辨|识别|误报|误判|是否|属于哪|预测|标出|找出|\b(?:flag|classify|predict|likely|mistaken|by mistake|false positives?|detect)\b')
    cue('preference-choice',r'相对重要|重要程度|给定权重|优先级|按权重|指标权重|不同偏好|\b(?:relative importance|weights provided|priorities|different weights|weighted score)\b',
        r'总排名|排序|选出|综合得分|排名|顺序|\b(?:ranking|rank|best alternative|score each|choose the best|order changes)\b')
    cue('operations-rule',r'服务台|增开|办理|窗口|柜台|排队|柜员|候诊|\b(?:counters?|servers?|clerks?|service desk|queue|booths?)\b',
        r'等候|等待|排队超过|排队时间|多开|增开|加开|顾客|服务率|\b(?:waiting|waits?|service time|open another|additional|extra|customers?)\b')
    cue('balance',r'\b(?:tank|reservoir|battery|stored|remaining|stock|heat content|mixture|volume|container|room)\b|水库|容器|电量|存量|水池|液体|剩余量|浓度|温度|水温',
        r'\b(?:enters|leaves|leaks?|fills?|inflow|outflow|flows? in|flows? out|lost per|loss rate|cools?|heats?|drain)\b|流[入出]|放水|排出|进入|消耗|散热|蒸发|放电|泄漏|输入速率')
    cue('shortest',r'\b(?:nodes?|stations?|roads?|intersections?|edges?|destinations?|path|cities|links)\b|站点|路口|路网|道路|边长|节点|路段',
        r'\b(?:shortest distance|quickest|least travel time|fastest route|minimum time route|cheapest path|shortest route)\b|最快到达|用时最短|最短时间|最短距离|路程最短|最省时|最短路线')
    cue('resource-network',r'\b(?:suppliers?|sources?|depots?|warehouses?|factories|plants?|oilfields?|stores?|farms?)\b|供应点|供货商|工厂|产地|库房|仓库|供给点',
        r'\b(?:ship|deliver|transport|suppl(?:y|ies)|send|transfers?|shipment)\b|送往|运往|每处运|运输|供应|送出|发往',
        r'\b(?:costs?|total expense|demands?|requirements?)\b|费用|成本|需求|需要量|运价|总开销')
    cue('counts',r'\b(?:how many times|number of|how often|count of|incidents? per|daily counts?)\b|发生几次|次数|每.{0,8}起数|计数|事件数|事故数',
        r'\b(?:visits?|arrivals?|events?|failures?|incidents?|complaints?|accidents?|injuries|breakdowns?)\b|事件|事故|到达|就诊|碰撞|故障|投诉|缺陷')
    cue('regression',r'\b(?:continuous|actual value|measured|known|response|output|amount|numeric value|prices?|yield|weight|volume)\b|连续值|产量|价格|浓度|时长|实际值|读数',
        r'\b(?:past|training|each record|examples|historical observations|measurements?|predictors?|given inputs?)\b|过去|样本|特征|训练|观测值|已知|历史记录',
        r'\b(?:predict|estimate|fit|explain variation)\b|估算|估计|预测|拟合')
    cue('tracking',r'\b(?:positions?|velocity|path|locations?|bearings?)\b|位置|坐标|速度|轨迹|方位角',
        r'\b(?:noisy|measurement noise|sensor readings?|measurements? every|tracking|observation error)\b|测量误差|含噪|噪声|测量值|观测误差',
        r'\b(?:track|estimate|update|infer|recover|where)\b|滤波|跟踪|还原|估计|实时更新')
    cue('signal',r'\b(?:samples?|recording|series|oscillations?|readings?|sampled)\b|采样|振动|波形|波动|传感器|序列',
        r'\b(?:dominant frequency|dominant period|periodicities|harmonics?|remove noise|dominant cycle|frequencies)\b|主要周期|主频|频率成分|去除噪声|噪声滤除|频率分量|周期长度')
    cue('scenario-comparison',r'\b(?:scenarios?|possible outcomes?|alternatives?|uncertain|plausible futures?)\b|情景|场景|多种情况|可能结果|多种方案',
        r'\b(?:worst case|worst-case|worst loss|before knowing|sensitivity to|cannot be assigned probabilities)\b|最坏|最坏情况|最差|最不利|概率未知|不知道概率')
    cue('observed-crossing',r'\b(?:first date|first year|first day|when did|earliest record|first recorded)\b|首次记录|首次出现|最早哪年|第一次超过|最早一天|开始于哪',
        r'\b(?:threshold|exceeded|reached|dropped|records|reported|data)\b|阈值|超过|达到|跌破|记录|观测')
    cue('association',r'\b(?:related to|relationships? between|what factors|variables associated with|characteristics associated)\b|哪些因素|什么因素|是否相关|关联程度|有无关系',
        r'\b(?:samples?|observations?|recorded|study|attribute|observed|controlling|survey|dataset|respondents?)\b|记录|数据|因素关系|控制其他|样本|观测')
    cue('robust',r'\b(?:uncertain|range of|vary within|fluctuate|all possible)\b|不确定|区间内|任意波动|任一组合|在范围内',
        r'\b(?:guarantee|feasible for all|worst case|always feasible|under every)\b|保证|均可行|都满足|最坏情况|仍能满足')
    cue('assignment-menu',r'\b(?:assign|match|pair|one per|each person|each worker|each student|each team|allocate each)\b|分配|指派|配对|各自只能|每人|每名',
        r'\b(?:preferences?|eligible|exactly one|only once|at most one|vacancies|qualification|slots?|minimum staffing|one shift)\b|至多一个|只能一个|仅一次|只能参加|每人一次|只能去|必须恰好|配额|名额')
    cue('coverage-sites',r'\b(?:locate|choose|open|place|select)\b|选出|选取|新建|增设|布局|布置|选址',
        r'\b(?:sites?|locations?|facilities|facilit[y]|stations?|depots?|shelters?)\b|站点|设施|地点|中心|门店|仓库|医院|候选地',
        r'\b(?:cover|covered|coverage|reach|distance|within|farthest|nearest|travel time)\b|覆盖|最远|最近|服务距离|可达')
    cue('classification',r'\b(?:passed or failed|class labels?|labeled|labelled|fraudulent|healthy or|two possible outcomes|marked as|classified as)\b|有无故障|好坏|合格与否|已知类别|(?<![没未])有标签|二元结果|正常或异常',
        r'\b(?:flag|which new|predict|classify|identify|accuracy|false alarm|false positive)\b|判断|分类|识别|预测|准确率|漏报|误报')
    cue('cluster',r'无标签|未标记|没有.{0,6}类别|并不知道类别|相似程度|没有预设|分组依据|\b(?:unlabelled|unlabeled|without labels|no predefined|similarities)\b',
        r'分组|分成|类别|划分|群体|分群|归类|\b(?:groups?|segments?|types?|clusters?|segment)\b')
    cue('preference-choice',r'\b(?:several criteria|importance|weighted|trade-offs?|competing objectives|multiple criteria|changing weights)\b|各指标|权重|重要性|多指标|多个标准',
        r'\b(?:rank|order|ranking|top choice|best option|compare options|best candidate)\b|优先次序|排序|选优|推荐|综合评比|打分')
    cue('resource-scheduling',r'\b(?:durations?|jobs?|projects?|activities|tasks?|operations?)\b|作业|任务|项目|工期|工序',
        r'\b(?:precedence|must finish before|cannot overlap|prerequisites?|depends on|not overlap|before starting)\b|前置|不得重叠|互斥|不能同时|完成后才能|工序先后',
        r'\b(?:schedule|earliest|completion|finish|makespan|critical path)\b|最早|排程|安排|完工|完成时间')
    cue('local-action',r'每次独立|每期独立|互不影响|\b(?:independent across|separate decisions|no effect on future)\b',
        r'动作|选择|档位|决定|\b(?:actions?|choices?|decisions?|options?)\b')
    if intent['time_series_cue'] and re.search(
            r'\b(?:estimate|predict|how many|project|forecast|likely|will need|how much|give the next)\b|估计|预测|预报|估算|多少|推算|预估|预计',q,re.I):
        cue('forecast',r'future|next|ahead|tomorrow|forecast|未来|明天|明年|下一|下月|次日|预测|预报')
    if 'forecast'in result:
        cue('intervals',r'uncertainty band|prediction range|quantile|upper and lower|上下范围|上下界|合理范围|区间|上限和下限')
    if 'regression'in result and (intent['time_series_cue'] or set(result)&{'classification','inverse','tracking'}):
        result.pop('regression')
    if 'coverage-sites' in result and re.search(r'\btwo[- ]way\b|双向接入|双向通信',q,re.I):
        result.pop('coverage-sites')
    if 'signal' in result and re.search(r'channel assignment|channel allocation|simultaneous users|'
            r'repeaters?|频段分配|频道分配|并发用户|中继台',q,re.I) and not re.search(
            r'sampled|analy[sz]e the spectrum|transform|采样|实测频谱|信号分解',q,re.I):
        result.pop('signal')
    return list(result.items())


def match_routes(query, *, confirmed_output=False):
    """Find topics, not facts. A negation or mention is not a verified condition."""
    query=_Text(query)
    hits = []
    for rule in route_index()['routes']:
        if any(contains_phrase(query, term) for term in rule.get('unless', [])):
            continue
        found = [term for term in rule['signals'] if contains_phrase(query, term)]
        if found and _ambiguous_physics(rule["id"],query):
            continue
        # Net contribution per unit in an optimization is a payoff,
        # not a request to infer causal impact.
        if rule["id"] == "intervention" and set(found) == {"净贡献"} and re.search(
            r"每.{0,4}净贡献|生产|启用|单价|开版|供应量|费用|库存",query
        ) and not re.search(r"因果|对照组|干预|政策效应|识别效应|引起|归因",query):
            continue
        if (rule['id']=='validation-transfer'
                and re.search(r"generali[sz]e (?:to|for|across)|推广到|推广至",query,re.I)
                and re.search(r"weight|mass|dimension|length|height|diameter|curvature|重量|质量|长度|尺寸|高度|直径|曲率",query,re.I)
                and not re.search(r"data|validation|test set|cross.validation|sample|训练|检验集|验证|数据|样本",query,re.I)):
            continue
        if rule['id']=='integer' and found:
            positive = re.sub(
                r"\b(?:no|without|not|ignore|excluding)\s+(?:any )?(?:integer|binary) (?:decision )?(?:variable|requirement|choice|constraint)s?\b|"
                r"\b(?:need not be|needn't be|do not have to be|are not required to be) (?:an )?integers?\b|"
                r"\bintegers? (?:are )?not required\b|无需整数|不需整数|不要求整数|非整数", " ", query, flags=re.I)
            if positive != query:
                found = [w for w in found if contains_phrase(positive,w)]
        if rule['id']=='sample-replay' and '重复抽样' in found:
            # "不重复抽样" describes the sample design. A *separate*,
            # explicit resampling request (including a later clause) stays.
            if not re.search(r'重复抽样',re.sub(r'(?:不|不许|不得|禁止|无须|不能|避免|不可)重复抽样','',query.compact)):
                found.remove('重复抽样')
        if rule["id"] in {"ecological-coupling","space-time-spread"} and found:
            # Suppress a whole mechanism only when every matched trigger
            # is explicitly absent. Preserve a separate positive mention.
            visible = re.sub(
                r"\b(?:no|without|ignoring|excluding|neglecting|absence of)\s+(?:any\s+)?"
                r"(?:predators?|predation|migration|immigration|emigration|dispersal|competition)\b|"
                r"(?:不考虑|不含|不存在|排除|忽略|没有|无)(?:捕食者|捕食|迁入|迁出|迁徙|迁移|扩散)", "", query, flags=re.I)
            found = [w for w in found if contains_phrase(visible,w)]
        if rule['id']=='space-time-spread' and found and set(found)<={'扩散','spread','空间分布'} and re.search(
                r'热扩散|热导|温度场|导热|thermal diffusivity|heat conduction|heat equation',query,re.I
        ) and not re.search(r'栖息|野外|物种|spatial spread|spread across|habitat|species',query,re.I):
            continue
        # An intervention threshold for moving objects is a stopping
        # criterion. It does not supply an observed causal comparison.
        if (rule["id"]=="intervention" and found and set(found)<={"intervention","interventions","干预"}
                and re.search(r"too close|minimum separation|collision|overlap|间隔不足|靠得过近|碰撞", query,re.I)
                and re.search(r"when|at what point|earliest|何时|什么时候|最早",query,re.I)
                and not re.search(r"effect of|counterfactual|causal|treatment|impact of|effectiveness|效果|因果|政策影响|干预后",query,re.I)):
            continue
        # Known transitions with specified actions are not observational
        # estimates of treatment effects. Keep a true causal question.
        if (rule['id']=='intervention'and found and set(found)<={'intervention','interventions'}
            and re.search(r'\b(?:transition\w*|probabilities)\b',query,re.I)
            and re.search(r'\b(?:action|actions|fixed rule|policy|discount|strategy|choose)\b',query,re.I)
            and not re.search(r'caus|observational|effect of|treatment|impact|inference|estimate the effect',query,re.I)):
            continue
        if (rule['id']=='geometric-packing' and found
                and re.search(r'限重|重量上限|载重|weight (?:limit|constraint)|payload',query,re.I)
                and re.search(r'体积(?:足够|够|不受限|不限|不构成)|空间足够|space is sufficient|space (?:does not|doesn.t) bind|no volume limit',query,re.I)
                and not re.search(r'重叠|排布|摆放|形状|宽度|互斥|旋转|尺寸|overlap|orientation|dimensions?|rotat|placement',query,re.I)):
            continue
        if rule['id']=='geometric-packing' and found and set(found)<={'packing','装箱'}:
            if (re.search(r'\b(?:combined weight|weight (?:capacity|limit|allowance)|weighs?)\b|限重|重量上限',query,re.I)
                    and re.search(r'\b(?:choose|selection|selected|pick|subset|score|value)\b|选取|得分|收益',query,re.I)
                    and not re.search(r'\b(?:overlap|rotations?|dimensions?|orientations?|height|width|coordinates?|'
                                      r'between .{0,18}corners?)\b|尺寸|排布|重叠|坐标|摆放',query,re.I)):
                continue
            # Physical packing requires some notion of placement or shape.
            # A packing line and a vessel's capacity in boxes need neither.
            if (re.search(r'\bpacking (?:line|plant|process|machine|records?|date|staff|team|time)\b|[可能]装箱数|装箱数量',query,re.I)
                    and not re.search(r'\b(?:spatial|overlap|dimensions?|width|height|fit|rotation|'
                                      r'packing problem|orientation|packing layout)\b|位置|重叠|尺寸|排布|摆放|长宽|旋转',query,re.I)):
                continue
        if rule['id']=='occupancy' and found==['出发'] and not re.search(
                r'车程|时间表|出发时|搭乘|路段|各站|交通|行驶|出发点|车次|出发地|车辆|路程|行走',query):
            continue
        if rule['id']=='competing-outcomes' and found and set(found)<={'不能再','无法再','再也不能'}:
            if not re.search(r'入组|出组|永久|随访|退出|失访|终止|删失|退学|离开|返回|不再有资格|首次事件|再入|跟踪截止|观察截止',query):
                continue
        if rule['id']=='rank-exit' and found and all(t in ('last two','last place')for t in found):
            if not any(contains_phrase(query,t) for t in ('eliminated','elimination','judges save','contestant',
                    'contestants','fan votes','bottom two','rank sum','combined rank')):
                continue
        if rule['id']=='reservation-limit' and found and all(term in ('no shows','no show','多订') for term in found):
            if not any(contains_phrase(query, t) for t in ('capacity','reservation','reservations',
                    'show up','bookings','airline','seats','ticket','compensation','容量','限额','预约','座位','票')):
                continue
        if rule['id']=='traffic' and found and all(t in ('traffic','flow') for t in found):
            if any(contains_phrase(query,t) for t in ('online','website','telecom','routers','packets')):
                continue
        if rule['id']=='receiving-capacity' and found:
            # A lane-change, density, or driving rule alone does not ask
            # for a receiving queue. A concrete downstream limit still does.
            weak={'traffic flow','车流','拥堵','congestion'}
            if (set(found)<=weak and not any(contains_phrase(query,x)for x in (
                    'downstream','reduce the congestion','queues','bottleneck','merge','holding area',
                    'backups','lane reversal','network','缓冲','瓶颈','下游','排队空间','限时','拥堵转移','入口排队'))):
                continue
        if rule['id']=='competing-outcomes'and found==['left before']and not re.search(
                r'\b(?:participants?|members?|exits?|withdraw|joined|enrolled|subjects?|cohort)\b',query,re.I):
            continue
        if rule['id']=='resource-scheduling'and found==['先后顺序']and not re.search(
                r'工件|设备|机器|开工|加工|完工|作业',query):
            continue
        # Ambiguous signals need an independent contextual cue. Trigger words
        # are evidence of a topic, never of a card's mathematical assumptions.
        if found and 'context_any' in rule:
            context = [term for term in rule['context_any'] if contains_phrase(query, term)]
            # A short standalone lookup should find the ledger. Generic
            # mentions in a narrative still need a separate context.
            direct = (rule['id']=='calendar-action' and query.strip().lower() in {
                '手续费','历史回放','交易佣金','交易成本','交易日历','休市日',
                'transaction fee','transaction fees','transaction costs','trading schedule'})
            if not context and not direct:
                continue
            found += context
        if found:
            hits.append((rule, found))
    hits = narrow_context(hits)
    # Detect an explicit continuous comparison and independent, forward
    # numerical requests even when a long question is phrased without
    # 'break-even' or 'forecast'. Mentions alone do not confirm suitability.
    by_topic = {rule['id']:rule for rule in route_index()['routes']}
    def inject(topic,match):
        if match and not any(r['id']==topic for r,_ in hits):
            hits.append((by_topic[topic],[match[0]]))
    inject('parameter-crossing',re.search(
        r'\b(?:speed|load|price|rate|range|values?|temperature|slope|fee|capacity|volume)\s+'
        r'(?:at|above|below|beyond|under|over|for)\s+which\b[^.!?\n]{0,110}'
        r'\b(?:less than|greater than|lower than|higher than|cheaper|faster|preferable|equal|outperforms?)\b'
        r'|(?:多大|何种|临界|哪些|什么|多少)(?:的)?(?:风速|坡度|价格|温度|费率|载荷|负荷|参数|容量)'
        r'[^。！？\n]{0,38}(?:小于|低于|高于|超过|优于|更省|更低|划算|相同|相等)',query,re.I))
    inject('forecast',forward_numeric(query))
    # Two independent experiments can share a preamble. Select by the
    # requested physical quantity. Keep the conditional-law checks intact.
    if (re.search(r"elevation grid|bed survey|高程格网",query,re.I)
            and re.search(r"shared (?:sides?|edges?)|共边",query,re.I)
            and re.search(r"open sea|water level|still water|水位",query,re.I)):
        inject("connected-water",re.search(r"(?:cells|area).{0,25}sea (?:actually )?reach|previously dry land|water volume|进水格|受淹面积",query,re.I))
    if (re.search(r"(?:applied |excess |critical )?shear|剪应力|mm/s per pascal",query,re.I)
            and re.search(r"per (?:minute|second|hour)|mm/s|每(?:分钟|秒|小时)",query,re.I)
            and re.search(r"above|excess|超过",query,re.I)):
        inject("surface-recession",re.search(r"worn through|wear through|time to failure|磨穿|磨耗厚度",query,re.I))
    special=structural_matches(query,confirmed_output=confirmed_output)
    for topic,signals in special:
        if _ambiguous_physics(topic, query):
            continue
        if any(contains_phrase(query,t) for t in by_topic[topic].get('unless',[])):
            continue
        if not any(r['id']==topic for r,_ in hits):
            hits.append((by_topic[topic],signals))
    topics = {rule['id'] for rule, _ in hits}
    if 'conditional-choice' in topics and not any(contains_phrase(query,t) for t in
            ('time series','seasonal forecast','demand forecast','sales forecast','时间序列','销售预测','季节预测')):
        hits = [(r,h)for r,h in hits if r['id']!='forecast']
    if 'shortest-negative' in topics:
        hits = [(rule, found) for rule, found in hits if rule['id'] != 'shortest']
    if 'integer' in topics:
        hits = [(rule, found) for rule, found in hits if rule['id'] != 'allocation']
    if 'coupled-history' in topics and re.search(r'same (?:month|quarter).{0,24}year|同月|上年同期',query,re.I) and not re.search(
            r'joint|several series|other series|多个序列|相互影响|联合',query,re.I):
        hits=[(r,h)for r,h in hits if r['id']!='coupled-history']
    if 'first-occurrence' in topics and 'censored-duration' in topics and re.search(
        r'last day|tied|observed|tracking ended|without fail|随访|仍在|观察结束|删失', query, re.I):
        hits=[(r,h) for r,h in hits if r['id']!='first-occurrence']
    # In Chinese, the substring for vote counts also occurs in ticket sales.
    # Mask only the sales phrase. Retain explicit ballots and separate tasks.
    if 'votes' in topics and re.search(r'(?:售票|购票|退票|车票|门票|机票|卖票|出票|订票)数',query):
        rest=re.sub(r'(?:售票|购票|退票|车票|门票|机票|卖票|出票|订票)数','',query)
        if not re.search(r'得票|选票|投票|票数|表决|票权|评委|淘汰|\b(?:votes?|ballots?)\b',rest,re.I):
            hits=[(r,h)for r,h in hits if r['id']!='votes']
    if 'votes' in topics and re.search(r'赞成|通过门槛|否决|获通过|voting quota|weighted votes?',query,re.I) and not re.search(
            r'eliminat|judges?|viewer|出局|淘汰|评委|观众',query,re.I):
        hits=[(r,h)for r,h in hits if r['id']!='votes']
    if 'event-warning' in topics and not any(contains_phrase(query, t) for t in
            ('time series', 'seasonal', '时序', '时间序列', '季节性', '需求预测', 'daily demand')):
        hits = [(rule, found) for rule, found in hits if rule['id'] != 'forecast']
    # For a group contrast, a prospective target outranks it only when the
    # prompt actually asks for a forecast. Association is secondary to class.
    if 'group-effects' in topics and not any(contains_phrase(query, t) for t in
            ('预测', '预警', 'predict', 'forecast', 'early warning')):
        hits = [(rule, found) for rule, found in hits if rule['id'] != 'event-warning']
    if 'classification' in topics:
        hits.sort(key=lambda x: x[0]['id'] == 'association')
    if 'occupancy' in topics and 'seasonal' in topics and not any(
            contains_phrase(query, t) for t in ('季节性','seasonality','seasonal forecast','seasonal naive')):
        hits = [(rule, found) for rule, found in hits if rule['id'] != 'seasonal']
    if 'event-location' in topics and 'space-time-spread' in topics:
        hits.sort(key=lambda x: x[0]['id'] == 'space-time-spread')
    if 'search-update' in topics and 'siting' in topics and any(contains_phrase(query, t) for t in
            ('update', 'posterior', 'failed searches', 'missed detections', 'repeat search',
             '更新', '后验', '未发现', '复搜', '漏检')):
        # A location chosen before observing a failed search must be
        # distinguished from an updated search order after the observation.
        hits.sort(key=lambda x: x[0]['id'] != 'search-update')
    if 'first-passage' in topics:
        hits.sort(key=lambda x: x[0]['id'] in {'preference-choice','population'})
    if 'event-frequency' in topics:
        hits.sort(key=lambda x: x[0]['id'] == 'discrete-capacity')
    if 'budget-portfolio' in topics:
        hits.sort(key=lambda x: x[0]['id'] in {'ranking', 'preference-choice'})
    if topics.intersection({'classification', 'misclassification', 'composition', 'share-association',
                            'event-frequency', 'space-time-spread', 'panel-change', 'traffic'}):
        hits.sort(key=lambda x: x[0]['id'] in {'forecast', 'validation-transfer'})
    if 'misclassification' in topics and 'classification' in topics:
        hits = [(rule, found) for rule, found in hits if rule['id'] != 'classification']
    if 'traffic' in topics and 'share-association' in topics:
        # Varying the share as a controlled input is a different task from
        # treating the share itself as the response.
        if not any(contains_phrase(query,t) for t in ('affect the share','explain the share',
                'explain the proportion','influence the percentage','占比的影响','影响占比')):
            hits = [(rule, found) for rule, found in hits if rule['id']!='share-association']
    if forward_numeric(query) and not topics.intersection({'population','population-response',
            'ecological-coupling','tracking','classification','conditional-choice','event-warning'}):
        hits.sort(key=lambda p:p[0]['id'] not in ('hourly-paths','forecast'))
    intent=intent_signals(query)
    if intent['work'] in ('reuse','writing','insufficient') and not (
            confirmed_output and intent['work']=='reuse' and not intent['explicit_gap']):
        return []
    if intent['explicit_gap']:
        hits=[(r,h)for r,h in hits if r['id']not in ('forecast','hourly-paths','seasonal','availability','future-reports')]
    if special and not topics.intersection({'intervention','conditional-choice','rank-exit','first-occurrence','event-warning'}):
        primary=[k for k,_ in special]
        if 'inverse'in primary:primary.remove('inverse');primary.insert(0,'inverse')
        hits.sort(key=lambda x: primary.index(x[0]['id'])if x[0]['id']in primary else len(primary))
    specific={'forced-motion','draining','equipment-routing','coverage-sites','assignment-menu',
              'resource-scheduling','bottleneck-flow','item-selection','censored-duration',
              'inventory-choice','observed-quantile','spatial-interpolation','two-groups'}
    if topics.intersection(specific):
        hits.sort(key=lambda x:x[0]['id']not in specific)
    advanced={'finite-survey','competing-outcomes','co-occurrence','staggered-adoption',
              'profile-shape','through-thickness','source-separation','rotating-phase',
              'loan-turnover','multi-period-peak','period-volume','conditional-trials','deployment-outcome'}
    if topics.intersection(advanced):
        hits.sort(key=lambda x:x[0]['id']not in advanced)
    if 'finite-survey' in topics and not forward_numeric(query):
        hits=[(r,h)for r,h in hits if r['id']not in ('composition','share-association','forecast')]
    if 'recourse-actions' in topics:
        hits=[(r,h)for r,h in hits if r['id']!='inventory-choice']
    if 'controlled-mix' in topics:
        hits=[(r,h)for r,h in hits if r['id']!='event-warning' or re.search(
            r'\b(?:alert|alarm|early warning|warn)\b|预警|警报',query,re.I)]
        hits=[(r,h)for r,h in hits if r['id']!='renewal' or re.search(
            r'\b(?:fleet|installed stock|replacement|retirements?)\b|存量|替换|保有量',query,re.I)]
    if 'boundary-travel' in topics and not re.search(r'路网|图上的|边权|节点|\b(?:edges?|graph|vertices|nodes?)\b',query,re.I):
        hits=[(r,h)for r,h in hits if r['id']!='shortest']
    if 'paired-lag' in topics and not re.search(r'每万|每公里|事故|发生率|\b(?:incidents?|event rate)\b',query,re.I):
        hits=[(r,h)for r,h in hits if r['id']!='event-frequency']
    if 'steady-source' in topics and not re.search(r'瞬态|随时间|动态|\b(?:transient|over time|initial temperature)\b',query,re.I):
        hits=[(r,h)for r,h in hits if r['id']not in ('balance','thermal','ode','first-passage')]
    if 'observed-quantile' in topics and intent['explicit_gap'] and not re.search(
            r'更新率|补充率|更换率|替换|\b(?:repairs?|replacement|turnover|replenishment|retirement)\b',query,re.I):
        hits=[(r,h)for r,h in hits if r['id']!='renewal']
    if 'seasonal' in topics and re.search(r'\b(?:no|without)\s+(?:\w+\s+)?(?:seasonal(?:ity)?\b|(?:weekly|monthly|annual)\s+(?:pattern|effect|cycle)\b)'
                                          r'|无(?:季节性|周规律|年规律|周期性)',query,re.I):
        hits=[(r,h)for r,h in hits if r['id']!='seasonal']
    if topics&{'observed-integral','observed-derivative'} and not re.search(
            r'建立方程|演化规律|初值|外推|\b(?:differential equation|extrapolate|initial condition)\b',query,re.I):
        hits=[(r,h)for r,h in hits if r['id']not in ('ode','balance','first-passage')]
    if 'regularized-inverse' in topics and not re.search(r'降维|主成分|\b(?:principal components?|pca)\b',query,re.I):
        hits=[(r,h)for r,h in hits if r['id'] not in ('profiles','predictor-reduction')]
    if 'mixed-sources' in topics:
        hits=[(r,h)for r,h in hits if r['id']!='resource-scheduling' or re.search(
            r'加工|调度|排班|工序|\b(?:schedule|jobs|makespan)\b',query,re.I)]
    if 'scale-dynamics' in topics and not re.search(
            r'照抄|照搬|重复|复制|滞后规则|\b(?:repeat|copy|carry forward)\b',query,re.I):
        hits=[(r,h)for r,h in hits if r['id']!='paired-lag']
    if 'robust' in topics and 'battery'in topics and not re.search(
            r'端电压|电流|荷电状态|电芯|放电|\b(?:discharge|voltage|current draw|state of charge)\b',query,re.I):
        hits=[(r,h)for r,h in hits if r['id']!='battery']
    if 'weather-weights' in topics:
        hits=[(r,h)for r,h in hits if r['id']!='finite-survey']
    hits.sort(key=lambda x:x[0]['id']not in {'controlled-mix','paired-lag','recourse-actions','paired-deployment',
                                            'growth-pulses','equilibrium-geometry','boundary-travel',
                                            'steady-source','continuous-queue','review-cutoff','finite-transition',
                                            'finite-bounds','priority-allocation','weather-weights','paired-trend'})
    crossing={'regularized-inverse','observed-integral','observed-derivative','sequential-policy',
              'continuous-growth','readable-tree','differenced-history','joint-calibration',
              'random-increments','finite-repairs','scale-dynamics','unknown-combination','mixed-sources'}
    hits.sort(key=lambda x:x[0]['id']not in crossing)
    if 'two-groups'in topics and intent['explicit_gap']:
        hits=[(r,h)for r,h in hits if r['id']not in ('traffic','counts','forecast')]
    if 'search-update'in topics and 'battery'in topics and not any(contains_phrase(query,w)
            for w in ('discharge','voltage','state of charge','current profile','放电','电压','荷电状态')):
        hits=[(r,h)for r,h in hits if r['id']!='battery']
    if 'signed-source' in topics:
        hits=[(r,h)for r,h in hits if r['id'] not in ('shortest','shortest-negative')]
    if 'fixed-layout' in topics and not re.search(
            r'重新摆|重排|摆放尽量多|最大件数|\b(?:rearrange|pack as many|optimal layout|maximi[sz]e the number)\b',query,re.I):
        hits=[(r,h)for r,h in hits if r['id']!='geometric-packing']
    if 'steady-source'in topics:
        hits=[(r,h)for r,h in hits if r['id']!='profiles']
    if 'discrete-capacity' in topics and 'inventory-choice' in topics and not re.search(
            r'剩余损失|每份不足|过量|缺货成本|\b(?:underage|overage|stockout|unsold|salvage|shortage cost|waste)\b',query,re.I):
        hits=[(r,h)for r,h in hits if r['id']!='inventory-choice']
    if topics & {'cohort-distinct','positive-report'} and not re.search(
            r'训练|分类器|带标签|二分类|训练集|\b(?:train|labeled|labelled|classifier|classification model|predict class)\b',query,re.I):
        hits=[(r,h) for r,h in hits if r['id'] not in ('classification','misclassification')]
    if 'latent-process'in topics and not re.search(
            r'直接观测状态|状态已观测|\b(?:observed states|directly observed states)\b',query,re.I):
        hits=[(r,h) for r,h in hits if r['id']!='finite-transition']
    # A regression on a measured dimension is not a request to compute
    # a thermal field just because a position is called a rim or edge.
    if _unrelated_rim(query):
        hits=[(r,h) for r,h in hits if r["id"]!="plane-heat"
              or not all(w.casefold() in {"temperature","temperatures","rim","edge","corner","热","温度","边缘"} for w in h)]
    if re.search(r"\b(?:spread of|conditional|squared (?:residual|shock))\b|条件方差|残差平方", query, re.I) and re.search(
        r"variance|volatility|波动率|方差", query, re.I
    ) and not re.search(r"spatial|adjacent|across (?:cities|sites|countries)|地理|空间|地区间", query, re.I):
        hits=[(r,h) for r,h in hits if r["id"]!="space-time-spread" or "spread" not in h]
    if re.search(r"\b(?:no (?:other )?intervention|without (?:an? )?intervention)\b|没有干预|无其他干预", query, re.I):
        hits=[(r,h) for r,h in hits if r["id"]!="intervention" or set(h)-{"intervention","interventions","干预"}]
    return hits


def forward_numeric(text):
    """Conservative distinction between a numerical future and past profile."""
    return re.search(
        r'\b(?:predict|forecast|project|extrapolate)\s+(?!who\b|which\b|whether\b|if\b|what will happen\b)'
        r'(?=[^.;?!\n]{0,145}\b(?:20\d\d|21\d\d|next|future|ahead|horizon|by year|unchanged policy|policy changes)\b)'
        r'[^.;?!\n]{0,72}\b(?:amounts?|volume|levels?|prices?|demand|production|consumption|usage|'
        r'totals?|shares?|profiles?|sales|traffic|loads?|output|rates?|growth|revenue|counts?|capacity)\b'
        r'|(?:预测|推算|外推)(?=[^。！？\n]{0,65}(?:20\d\d|21\d\d|年后|下[周月年]|未来|明年|今后|明天|次日))'
        r'[^。！？\n]{0,55}(?:画像|总额|总量|产量|收入|消耗量|需求|销量|人次|客流|用量|占比|负荷|电价|价格)',text,re.I)


def route_priority(query):
    score = {'ts-naive': 172, 'ml-preprocessing-validation': 171,
             'stat-intervals': 170} if query.strip() == '预测' else {}
    for rule, hits in match_routes(query):
        # Full method names outrank topic discovery. Rank within each route by
        # specificity and role, not alphabetic order of every card in a family.
        specificity = min(8, max(len(normalize(term)) for term in hits))
        if rule['id']in {'controlled-mix','paired-lag','recourse-actions','paired-deployment',
                         'steady-source','continuous-queue','review-cutoff','finite-transition',
                         'finite-bounds','priority-allocation','weather-weights','paired-trend',
                         'growth-pulses','equilibrium-geometry','boundary-travel'}:
            specificity+=40
        if rule['id']in {'finite-survey','competing-outcomes','co-occurrence','staggered-adoption',
                         'profile-shape','through-thickness','source-separation','rotating-phase',
                         'loan-turnover','multi-period-peak','period-volume','conditional-trials','deployment-outcome'}:
            specificity+=33
        if rule['id'] in {'equipment-routing','draining','forced-motion','resource-scheduling',
                          'coverage-sites','assignment-menu','bottleneck-flow','item-selection',
                          'observed-quantile','spatial-interpolation','censored-duration','two-groups',
                          'inventory-choice','hourly-paths','goal-setting','delivery-network'}:
            specificity+=24
        if rule['id'] in {'integer', 'shortest-negative', 'seasonal', 'battery', 'votes',
                          'event-warning', 'composition', 'traffic', 'balance', 'misclassification',
                          'space-time-spread', 'geometric-packing', 'event-frequency', 'share-association',
                          'observed-onset', 'observed-crossing', 'local-stability', 'population-response',
                          'calendar-action', 'frontier-switch', 'fixed-regret',
                          'ordered-departures','episode-audit','reservation-limit','local-action',
                          'conditional-choice','rank-exit','participant-factors','same-ballots',
                          'parameter-crossing'}:
            specificity += 15
        if rule['id'] in {g['route'] for g in route_index()['gaps']}:
            specificity += 22
        for position, method in enumerate(rule['methods']):
            if method.get('role') in ('contrast','relaxation'):
                continue
            points = 170 + specificity + min(3, len(hits)) - 12 * position
            name = method['card']
            score[name] = max(score.get(name, 0), points)
    return score


def version_conflict(query, card_id):
    # A name shared by two generations does not make packages interchangeable.
    for card, base, supported in [('ts-chronos3', 'chronos', '3'), ('ml-tabpfn4', 'tabpfn', '4')]:
        if card_id == card:
            versions = re.findall(r'(?<![a-z0-9])' + base + r'[-_ ]*v?(\d+(?:\.\d+)?)', query.lower())
            return bool(versions) and not any(v in {supported, supported + '.0'} for v in versions)
    return False


COMMON_TERMS = frozenset("""
    a an and are as at be by can do does for from has have how if in into is it its
    may of on or our so that the their then this to use using what when whether which
    while will with without would you your model models modeling problem results
    compare find build develop determine give explain estimate analysis data
    set sets other additional observations better interesting part parts time some
    create any during these both different through across over
    take related indicate given source first second before effects need order
    show all should include such much place below modelled
""".split())


def explicit_name(text, term):
    # An arc table often writes ordered vertices as a pair of capitals.
    if (len(term)==2 and term.isupper() and re.search(r'管道|弧段|网络流|有向边|边表|连边|\b(?:arcs?|edges?|pipes?)\b',text,re.I)
            and re.search(r'(?<![A-Za-z])'+term+r'\s*[:(（]?\s*\d',text)
            and not re.search(r'(?:使用|采用|禁用|比较|拟合|\buse|\bapply|\bcompare)\s*'+term+r'(?![A-Za-z])',text,re.I)):
        return False
    # Ambiguous package APIs and names are commonly verbs or surnames.
    if term.lower()=='cart':
        return bool(re.search(r'(?<![A-Za-z0-9])CART(?![A-Za-z0-9])',text)
                    or text.strip().lower()=='cart' or re.search(r'\bcart\s+(?:model|algorithm|tree)\b',text,re.I))
    if term.lower() == 'map':
        return (bool(re.search(r'(?<![A-Za-z0-9])MAP(?![A-Za-z0-9])', text)) and
                (text.strip() == 'MAP' or any(contains_phrase(text, word) for word in
                 ('estimate', 'estimator', 'estimation', 'inference', 'posterior', 'prior',
                  'bayesian', 'likelihood', '估计', '后验', '先验', '贝叶斯', '似然'))))
    if term.lower() in {'opening', 'closing', 'solve', 'assignment', 'boost', 'ford', 'adam',
                        'weak', 'chan', 'terry', 'bradley', 'engle', 'granger', 'carlo', 'monte'}:
        if term.lower()=='adam' and re.search(r'\badam\s+(?:optimizer|optimisation|optimization)\b',text,re.I):
            return True
        if term.lower()=='assignment' and contains_phrase(text,'assignment problem'):
            return True
        if term.lower()=='solve' and re.search(r'\b(?:linalg\.)?solve\s*\(',text,re.I):
            return True
        if term.lower() != text.strip().lower():
            return False
    return contains_phrase(text, term)


def named_cards(cards, text):
    """Preserve explicitly mentioned methods, even outside the route shortlist.

    A mention may be an exclusion or a comparator. No adoption is inferred.
    Short acronyms use ASCII boundaries, including when surrounded by Chinese.
    """
    text=_Text(text)
    found = {}
    aliases = {'ts-sarima':['SARIMA'], 'ts-gm11':['GM(1,1)'], 'ts-gm1n':['GM(1,N)'],
               'ts-gm21':['GM(2,1)'], 'ml-random-forest':['random forest','RF'],
               'opt-milp':['mixed integer linear programming'], 'opt-lp':['linear programming'],
               'stat-logit':['logistic regression'], 'ml-kmeans':['k-means'],
               'ml-gradient-boosting':['gradient boosting'], 'stat-ols':['OLS'],
               'stat-negative-binomial':['negative binomial'], 'ml-gaussian-process':['Gaussian process']}
    tokens = {}
    for card in cards:
        for term in re.findall(r'[A-Za-z][A-Za-z0-9]{2,}', card['name']):
            if term.isupper() or (term[0].isupper() and term.upper() != 'WEAK'):
                tokens.setdefault(term.lower(), set()).add(card['id'])
    unique={c['id']:[]for c in cards}
    for token,owners in tokens.items():
        if len(owners)==1:unique[next(iter(owners))].append(token)
    for card in cards:
        cid = card['id']
        if version_conflict(text, cid):
            continue
        name = card['name']
        terms = [cid, name, *card.get('aliases', []), *aliases.get(cid, [])]
        terms += unique[cid]
        for term in terms:
            if len(normalize(term)) < 3 and not (term.isupper() and len(term) == 2):
                continue
            if explicit_name(text, term):
                found[cid] = term
                break
    # A two-letter edge label in a list of (capacity, cost) pairs may
    # accidentally spell a solver alias. Check every occurrence first.
    if found.get('opt-sa') == 'SA' and not re.search(
            r'anneal|temperature|cooling|退火|降温|禁用|不用|do not use|avoid', text, re.I):
        edge_list=r'(?<![A-Za-z])([A-Z]{2})\s*[:=]?\s*[(（]\s*\d+(?:\.\d+)?\s*[,，]'
        arcs=re.findall(edge_list,text)
        if ('SA' in arcs and len(set(arcs)) >= 3 and
                not re.search(r'(?<![A-Za-z])SA(?![A-Za-z])',re.sub(edge_list,'',text))):
            found.pop('opt-sa')
    if (found.get('disc-dp') == 'DP' and re.search(r'\bdp[_-]?id\b',text,re.I)
            and re.search(r'\b(?:assigned|assign|each|paired|pair|one per)\b',text,re.I)
            and not re.search(r"dynamic programming|recurrence|(?:use|run|solve with|avoid|via|apply) (?:the )?DP\b|"
                              r"动态规划|用\s*DP|禁用|禁止使用|不得采用",text,re.I)):
        found.pop('disc-dp')
    if 'opt-milp' in found and found.get('opt-lp') == 'linear programming':
        found.pop('opt-lp')
    return found


def validate_cards(cards):
    if not isinstance(cards,list):raise ValueError('Catalog cards must be an array')
    seen=set()
    for card in cards:
        if not isinstance(card,dict):raise ValueError('Each catalog card must be an object')
        if nonfinite(card):raise ValueError('Card contains nonfinite numbers')
        for key in ['id','name','purpose','family','kind','knowledge_level']:
            if not isinstance(card.get(key),str) or not card[key].strip():raise ValueError('Card needs a nonempty '+key)
        if card['id'] in seen:raise ValueError('Duplicate model id: '+card['id'])
        seen.add(card['id'])
        if card['family'] not in HINTS:raise ValueError('Unknown card family: '+card['family'])
        if card['kind'] not in ['model','method','solver','auxiliary']:raise ValueError('Unknown card kind')
        if card['knowledge_level'] not in ['INDEXED_ONLY','THEORY_GUIDE_REVIEWED','REFERENCE_IMPL_TESTED','REAL_CASE_REPRODUCED']:raise ValueError('Unknown knowledge level')
        for key in ['aliases','assumptions']:
            values=card.get(key,[])
            if not isinstance(values,list) or not all(isinstance(x,str) and x.strip() for x in values):raise ValueError(key+' must be an array of nonempty strings')


def nonfinite(value):
    if isinstance(value,float):return not math.isfinite(value)
    if isinstance(value,dict):return any(nonfinite(x) for x in value.values())
    if isinstance(value,(list,tuple)):return any(nonfinite(x) for x in value)
    return False


def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('Duplicate JSON key: '+key)
        result[key]=value
    return result


def reject_constant(value):raise ValueError('Nonfinite JSON number: '+value)


def search(cards,query='',family=None,identifier=None,limit=10):
    validate_cards(cards)
    if not isinstance(query,str):raise ValueError('Query must be a string')
    if family is not None and family not in HINTS:raise ValueError('Unknown selected family')
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError('limit must be 1..1000')
    if identifier is not None:
        if not isinstance(identifier,str) or not identifier.strip():raise ValueError('Model id must be a nonempty string')
        result=[c for c in cards if c['id']==identifier]
        if not result:raise ValueError('Unknown model id: '+identifier)
        if family and result[0]['family']!=family:raise ValueError('Model id conflicts with selected family')
        return result
    request=intent_signals(query)
    if request['work']in ('reuse','writing','insufficient'):
        return []
    query=_Text(query.strip()); nq=query.compact
    literal=_compile(query)
    terms={term for term in re.findall(r'[a-z][a-z0-9_-]*',query.lower())
           if len(term)>1 and term not in COMMON_TERMS}
    patterns=[_compile(term)for term in terms if explicit_name(query,term)]
    if query and query.lower() in COMMON_TERMS:
        return [c for c in cards if (not family or c['family']==family) and
                any(query.lower()==t.lower() for t in (c['id'],c['name'],*c.get('aliases',[])))][:limit]
    translated={word for phrase,words in QUERY_TRANSLATIONS.items()
                if contains_phrase(query,phrase) for word in words}
    ranked = route_priority(query) if query else {}
    if not ranked and knowledge_gaps(query) and not named_cards(cards, query):
        return []
    narrative = len(terms) >= 5 or len(normalize(query)) > 42
    scored=[]
    for card in cards:
        if family and card['family']!=family:continue
        if version_conflict(query, card['id']):continue
        names=[card['name'],card['id']]+card.get('aliases',[])
        score=0
        if not query:score=1
        else:
            for name in names:
                nn=normalize(name)
                if nq and nq==nn:score=max(score,500)
                elif nq and nn and _matches(name,literal):score=max(score,70)
                elif len(nn)>=2 and explicit_name(query,name):score=max(score,220)
            body=' '.join(names+[card['purpose'],' '.join(card.get('assumptions',[]))])
            if nq and query.lower() not in COMMON_TERMS and _matches(body,literal):score=max(score,35)
            score+=sum(8 for term in patterns if _matches(body,term))
            # Broad families only suggest a fallback for a query with no
            # identified route. Avoid filling a precise hit with alphabetic noise.
            if not ranked and not narrative:
                score+=sum(4 for hint in HINTS.get(card['family'],[]) if contains_phrase(query,hint))
            bonus=0
            for word in translated:
                # An explicit translated title outranks an incidental mention
                # in a different model's prose (e.g. RBF is not RBF-SVM).
                if any(contains_phrase(name,word) for name in names):bonus+=60
                elif contains_phrase(body,word):bonus+=8
            if narrative and not bonus and score < 16:
                score=0
            score+=min(80,bonus)
            score=max(score,ranked.get(card['id'],0))
        if request['explicit_gap'] and card['family']=='time-series':
            continue
        if score:scored.append((score,card))
    return [c for score,c in sorted(scored,key=lambda pair:(-pair[0],pair[1]['id']))[:limit]]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--catalog',type=Path,default=Path(__file__).resolve().parents[1]/'assets/catalog.json')
    p.add_argument('--query',default='');p.add_argument('--family',choices=list(HINTS));p.add_argument('--id');p.add_argument('--limit',type=int,default=10);p.add_argument('--full',action='store_true');a=p.parse_args()
    if not 1<=a.limit<=1000:p.error('limit must be 1..1000')
    try:
        payload=json.loads(a.catalog.read_text(),object_pairs_hook=unique_object,parse_constant=reject_constant)
        if not isinstance(payload,dict) or 'cards' not in payload:raise ValueError('Catalog must be an object with cards')
        cards=payload['cards'];result=search(cards,a.query,a.family,a.id,a.limit)
        if not a.full:result=[{k:c[k] for k in ['id','name','family','kind','knowledge_level','purpose']} for c in result]
        print(json.dumps({'status':'MATCHES' if result else 'NO_MATCH','results':result,
                          'gaps':knowledge_gaps(a.query) if a.query and not a.id else [],
                          'note':'Matches are candidate knowledge, not a suitability or correctness verdict.'},ensure_ascii=False,indent=2));return 0
    except (OSError,ValueError,KeyError,TypeError,RecursionError) as exc:
        print(json.dumps({'status':'ERROR','error':str(exc)},ensure_ascii=False));return 2


if __name__=='__main__':raise SystemExit(main())
