"""Turn a mathematical output into a source-bound check, without voting for a card.

A long statement can ask for a time of first contact, exposure integrated
over a time span, then an evaluation of an alert policy. A bare noun in
the title must never choose all three. The checks below require separate
affirmative clues *inside the requested clause*, except for a recorded
continuation of that same request. They supply neither facts nor labels.
"""
from hashlib import sha256
from pathlib import Path
import re

from document_scope import _visible, _GLOSSARY
from math_evidence import _witness

DIGEST = sha256(Path(__file__).read_bytes()).hexdigest()
GUIDES = (
    (
        "continuation_risk",
        (r"continue\w*|persist\w*|延续|持续",r"patterns?|conditions?|trends?|规律|趋势|条件",r"concerns?|risks?|担忧|风险|注意什么"),
        "明确趋势延续情景中的可观测风险和行动对象",
        "列维持、减弱和反转的相同输入。把每种关注点写成带单位和分母的事件，并规定最早能验证的时点。",
        "比较总量增加但占比下降的情形。若结论改变，先明确决策真正关心哪个量。",(),
    ),
    (
        "action_plan",
        (r"identify|design|propose|recommend|提出|建议|设计",r"strategy|program|policy|行动|策略|方案|政策",r"possible|feasible|counter\w*|mitigat\w*|reduce|可行|缓解|应对|减轻"),
        "一项可执行且有对象、预算和停止条件的干预方案",
        "先明确谁在何时接受哪项服务，对谁分配名额。保留同预算现状名单，并单独约定效果指标与跟随时间。",
        "即使平均风险预测更准，也要另查有限名额下的总收益、第一次命中数和名单稳定性。",
        ("stat-capacity-cutoff","stat-benefit-account"),
    ),
    (
        "joint_event",
        (r"too close|unsafe distance|separation lost|keep apart|距离过小|太近|失去间隔|间隔不足",
         r"when|first|moment|enter|何时|什么时候|首次", r"objects?|vehicles?|paths?|trajector\w*|targets?|两者|两车|两架|轨迹|目标"),
        "两条运动轨迹首次同时满足全部事件条件的时刻与持续时间",
        "按观测时窗分段，在每段求各个带单位不等式的解集，再取时间交集。说明相切、等号和共同可见区间。",
        "构造各自最近却不同时发生的极小例。受限条件下的可达集合不能直接解释成概率。",
        ("mech-ode-ivp","num-bisection"),
    ),
    (
        "service_pressure",
        (r"workload|work load|attention|监视任务|核查负荷|工作量|工作负担",r"complex\w*|demand|measure|occupancy|负荷|复杂|衡量|度量"),
        "单位时段的服务需求、可用资源和未完成工作",
        "分开计持续占用与瞬时任务。按时序推进队列，每段扣除可用人时，余量下限为零。",
        "令总量不变而到达成团，比较峰值和结束积压。另核初始队列与跨窗延续。",
        ("sim-events","sim-fluid-wait"),
    ),
    (
        "concurrent_load",
        (r"simultaneous\w*|concurrent\w*|同时|并发",r"number|count|数量|多少",r"instant|time|period|duration|时刻|时间|期间"),
        "瞬时在场数、成对暴露量及统计窗口",
        "用进出事件恢复在场数。候选配对数用 n(n−1)/2，分窗时按实际持续时间积分。",
        "同样的平均在场数可以产生不同的配对积分。只对重叠的可见时窗寻找真实事件。",
        ("sim-events","num-quadrature"),
    ),
    (
        "distinct_episodes",
        (r"number|how many|frequency|数量|多少|频率",r"conflict\w*|encounter\w*|alerts?|冲突|碰面|预警",r"period\w*|time|window|interval|时段|时间|区间"),
        "窗口内去重后的事件数及新增工作",
        "以主体组合和连续时段定义一次事件，分别统计发生次数、持续秒数、重复显示次数和响应负担。",
        "让一个事件跨过窗口边界，核对开端归属与分段时间之和。改动一项动作后重查其余所有配对。",
        ("stat-episode-recall","sim-events"),
    ),
    (
        "system_change",
        (r"alert\w*|alarm\w*|warnings?|提示|报警|预警",r"tool\w*|software|automation|自动化|系统|工具",r"reduc\w*|increase|improve|节省|降低|减少|增加"),
        "同一批事件上的净工作量变化和最晚可用响应时间",
        "在完全一致的输入上分别计算被替代的工作、新增验证成本、误报和迟报，求净收益为零的采用门槛。",
        "只改变复核时长与数据提前量。若一项改善换来更多迟报，要把取舍单列，不能只报平均节约。",
        ("sim-events","stat-episode-recall","stat-benefit-account"),
    ),
    (
        "display_limit",
        (r"number|maximum|how many|上限|人数",r"post(?:ed)?|sign|display|挂牌|张贴|标牌|告示",r"decid\w*|determin\w*|model|估算|确定|建立"),
        "在既定条件下能够公开承诺的整数上限",
        "先区分任意选择均成立、提前分配一组选择成立、平均情况下成立。再对每个受限资源求界，保留最紧约束。",
        "给出边界人数的一种可行方案，再给多一人时的失败组合或上界证书。不得用模型假设替代管理部门的核定。",
        ("disc-flow","opt-milp","sim-events"),
    ),
    (
        "parallel_constraints",
        (r"criteria|restrictions?|constraints?|条件|标准|约束",r"other than|besides|除.{0,8}(?:以外|之外)|另有",r"number|size|capacity|总量|人数|容量"),
        "不同服务和空间条件各自允许的上限",
        "每一项必要条件分别写不等式，必须同时满足时求交集。限定相同人数口径、使用方式和统计时段。",
        "让一个约束单独失效。若其他项的高分能补回来，原来的加权总分就不能代表可行性。",
        ("opt-milp","sim-station-chain"),
    ),
    (
        "internal_routes",
        (r"furniture|obstacles?|rows|aisles?|家具|障碍|座位|过道",r"differences?|layout|movable|安排|不同|变动|布局",r"room|pool|hall|area|房间|大厅|场地|空间"),
        "不同布置下的位置集合、可行路径与内部排队时间",
        "把空间可通行性、内部放行和末端服务拆开。先校核图纸尺寸、实际位置总数与绕行，再计算流量和时间。",
        "固定末端能力，改变近端拥堵、整组等待、熟悉路线偏好与额外通行需求，报告最早失败的位置。",
        ("disc-dijkstra","sim-events","disc-flow"),
    ),
    (
        "site_application",
        (r"apply|test|应用|用于",r"model|method|rule|模型|规则|方法",r"facilit\w*|sites?|locations?|institution|地点|设施|校内|场所"),
        "指定实例的测量、代入结果和可比场景",
        "把每项输入标为实测、档案、反推或假设，列时间、单位、版本和误差。档案演算不能写成已经到场测量。",
        "对不能现场核实的参数反求临界值，指出最值得补的一项测量。",(),
    ),
    (
        "posted_comparison",
        (r"compare|difference|对照|比较|差异",r"results?|prediction|结果|测算|估值",r"posted|stated|official|挂牌|公示|标称"),
        "模型结果和有出处的外部数值之差",
        "核同一地点、用途、时段、对象和计数边界。先解释不可比处，再报告条件一致时的差值。",
        "检查公示包括哪些人或项目，重数图中单位。找不到公示时留缺，不能用模拟数自证。",(),
    ),
    (
        "panel_change",
        (r"reported|recorded|observed|报告|上报|记录",r"spread|change|growth|increase|扩散|变化|增长",r"between|across|regions?|各地|跨|多个|之间",r"time|years?|period|时间|各期|逐年"),
        "各地记录量、份额和报告范围随时间的变化",
        "先对照附件与题面名册，再以相同对象分解地区内部变化、权重变化、进入退出和分母缺口。另核高值地区集中度。",
        "删最大地区、固定交集并重算。相邻时滞只提供描述性证据，记录发生的地点与事件来源分开报告。",
        ("stat-share-account","stat-panel-fixed-effects"),
    ),
    (
        "onset_location",
        (r"where|location\w*|regions?|起点|哪里|地区|地点",r"started|first (?:seen|appeared|reported)|originated|开始|首现|最早",r"possible|may|might|identify|估计|辨识|可能|推测"),
        "可能起点、首次可见和首次持续达到条件的地点与时间",
        "定义可观察名册和起报条件，列首期已出现、末期无法确认、间断观测以及同年并列。连续出现要等确认期结束。",
        "改变起报门槛与需要持续的期数。无法观察更早时期时，保留左删失和多种来源解释。",
        ("stat-risk-set","stat-empirical-summary"),
    ),
    (
        "issue_rule",
        (r"threshold\w*|trigger\w*|阈值|门槛",r"levels?|counts?|incidents?|reports?|记录|量级|次数|水平",r"occur|arise|cross|reach|发生|达到|超过"),
        "从记录触发复查的门槛及可观察分母",
        "区分业务定义、可校准的报警规则和预测概率阈值。检查同一比例下大小样本的报告数量。",
        "分别提高计数和占比条件。给出最接近边界的案例、复核负担和漏报变化。",
        ("stat-capacity-cutoff","stat-episode-recall"),
    ),
    (
        "future_where_when",
        (r"where|location|哪(?:里|个|些)|地区",r"when|date|time|何时|哪年|哪一期",r"predict\w*|forecast\w*|future|预测|预计|未来"),
        "按起点、对象和提前期发出的事件表",
        "先锁定可见时刻和全部可发对象。分别估计数量、比例和越线事件，给出已在阈值以上与首次越线两张表。",
        "与沿用现状、近期数量和长期均值作同窗比较。分层报告漏报方向、覆盖和区间宽度。",
        ("stat-logit","stat-cohort-scores","ts-naive"),
    ),
    (
        "additional_predictors",
        (r"associated|association|relationship|关联|关系|相关",r"data|indicators?|variables?|指标|数据|变量",r"trend\w*|socio.economic|panel|趋势|地区|调查"),
        "同一对象内部变化与不同对象间关联，以及附加变量的独立价值",
        "保留调查版本、滞后和误差栏。先按同一年的对象比较，再吸收地区和时点效应。加入变量前后使用同一名册。",
        "整组留出、时段外回放并检查系数变号。观测关联不得解释成个体效应或干预效果。",
        ("stat-panel-fixed-effects","stat-cohort-scores"),
    ),
    (
        "nested_extension",
        (r"modify|extend|update|修改|扩展|改进",r"model|forecast|模型|预报",r"include|add|factors?|features?|增加|纳入|引入|特征"),
        "原模型与增补模型在同一名册和时间上的差值",
        "锁定未加变量的模型、版本和对象范围。新变量只有在同一发布时点已知时才能进入。",
        "同时列同窗误差、丢失覆盖的对象、最终期和留一组结果。新增变量失败时保留原基准。",
        ("stat-panel-fixed-effects","stat-cohort-scores"),
    ),
    (
        "strategy_test",
        (r"test|compare|assess|evaluate|检验|对比|评价|评估",r"effective\w*|benefit\w*|效果|收益",r"strateg\w*|polic\w*|plan|策略|方案|政策"),
        "与现状等资源时的收益、成本与观测变化",
        "先锁资格、名单、预算和结果时点，只给干预假设下的情景效果。单列更积极观测可能新增的记录。",
        "删除一个完整年度或地区，复查是否仍改善。只在可识别设计下报告因果效应。",
        ("stat-benefit-account","inverse-identifiability"),
    ),
    (
        "switch_condition",
        (r"parameter\w*|参数",r"bounds?|range|limits?|界限|范围|上限",r"success|failure|decision|失败|可行|成功|决策"),
        "刚好满足目标的参数边界与不可达情形",
        "先用同一目标函数反解临界参数。若所需概率大于一、分母为零或可行集合为空，明确标为不可达。",
        "在边界左右各取一个值实际重算，再检查两项最不确定的参数同时变化时边界是否仍成立。",
        ("num-bisection","opt-robust"),
    ),
)

_ACTION = re.compile(
    r"\b(?:when|how|where|what|which|whether|does|estimate|identify\w*|find|"
    r"compare|discuss|consider|determine|apply|compute|calculate|develop|build|is|are|"
    r"modify|extend|test|give|measure|evaluate|describe|assess)\b|"
    r"多少|何时|哪里|哪些|如何|是否|比较|讨论|考虑|评估|求|计算|估计|检验|修改|建立|给出|核查|应用|分析", re.I
)
_RULES = tuple((n, tuple(re.compile(p,re.I)for p in patterns), *rest) for n,patterns,*rest in GUIDES)
_BARRIER = re.compile(
    r"(?i)\b(?:no need to|do not|never|must not|not asked|only review|only write|"
    r"example only|glossary|only edit|just translate|sample text)\b|"
    r"无需|不要|不得|不许|只改|不使用|只核|例句|示例|仅翻译|原文照录"
)


def output_tests(plan, inventory, task, main, index, blocked):
    """Attach source checks to draft tasks without promoting or changing methods."""
    if (main["work_review"] not in {"CANDIDATES", "MIXED_REVIEW", "MANUAL_REVIEW"}
            or main["forecast_review"] == "INSUFFICIENT"
            or main["knowledge_gaps"] or task.get("kind") == "communication"
            or any(task.get(k) for k in ("output_types","method_facts","dependencies","structure",
                                        "forecast_evidence","source_anchor","acceptance","deliverables"))):
        return
    rejected = set(blocked)
    denied = {z["clause"] for z in plan["negative_actions"]}
    src = {u["id"]: u for u in inventory["clauses"]}
    for q in plan["tasks"]:
        r = q["method_review"]
        if (q["role"] not in {"analysis","forecast","decision"}
                or r["status"] in {"COMMUNICATION","INSUFFICIENT"}
                or (r["status"] == "REUSE" and not q.get("possible_upstream"))):
            continue
        ids = [q["clause"],*q.get("continuation_clauses",[])]
        if any(k in denied or _GLOSSARY.match(src[k]["text"]) for k in ids):
            continue
        # A numbered continuation is an alternative window on a
        # previously identified quantity. Do not turn an incidental time
        # phrase in an unrelated question into a model.
        if q.get("context_clauses") and re.match(r"(?i)^(?:during|over|at|在|改在)",q["source_excerpt"]):
            possible = [src[k]for k in q["context_clauses"]if k in src]
            follows = re.match(r"^\s*[(（]\d+[)）]",src[ids[0]]["text"])
            if (follows and possible and all(c["page"]==src[ids[0]]["page"] and c["id"]not in denied
                    and not _BARRIER.search(_visible(c["text"])) and not _GLOSSARY.match(c["text"])
                    for c in possible)):
                basis = [c for c in possible if re.search(r"(?i)simultaneous\w*|concurrent\w*|同时|并发",_visible(c["text"]))]
                local = _visible(q["source_excerpt"])
                if basis and not _BARRIER.search(local):
                    evt = re.search(r"(?i)interval|duration|window|period|time of day|时段|区间|时刻",local)
                    if evt:
                        by_time = bool(re.search(r"(?i)time of day|峰时|各时段|钟点",local))
                        r["output_tests"] = [dict(
                            test="time_of_day" if by_time else "window_integral",
                            requested="分时段的负荷分布" if by_time else "指定窗口的累计负荷和峰值",
                            relation=("同一钟点先按日分组，再报告均值与高分位。按完整日重抽样，保留工作日口径。"
                                      if by_time else "按实际时长积分，计入窗口开始时仍在场和仍待处理的对象。"),
                            countercheck="用同样的总访问量构造集中和均匀两种到达，逐段比较峰值与积压。",
                            source_clauses=ids, context_to_verify=[basis[-1]["id"]],
                            offset_basis="excerpt_and_continuations",
                            fragments=[dict(start=evt.start(),end=evt.end(),text=evt[0])],
                            inspect=[k for k in ("sim-events","stat-bootstrap" if by_time else "num-quadrature")
                                     if k in index and k not in rejected],
                            confirmed=False,basis="CHECK_ONLY",source_sha256=DIGEST,
                        )]
            continue
        pieces = [q["source_excerpt"],*[src[k]["text"] for k in ids[1:]]]
        original = " ".join(pieces)
        s = _visible(original)
        if not _ACTION.search(s) or _BARRIER.search(s):
            continue
        items=[]
        for name, groups, quantity, relation, test, cards in _RULES:
            check_setup = name == "continuation_risk"
            text = _visible(src[ids[0]]["text"]) if check_setup else s
            text0 = src[ids[0]]["text"] if check_setup else original
            if _BARRIER.search(text):
                continue
            proof=_witness(text,groups,0)
            if not proof or proof[-1]["end"]-proof[0]["start"]>525:
                continue
            if any(text0[e["start"]:e["end"]] != e["text"] for e in proof):
                continue
            items.append(dict(
                test=name, requested=quantity, relation=relation, countercheck=test,
                source_clauses=ids, offset_basis="whole_clause" if check_setup else "excerpt_and_continuations",
                fragments=proof, inspect=[k for k in cards if k in index and k not in rejected],
                confirmed=False, basis="CHECK_ONLY", source_sha256=DIGEST,
            ))
        if items:
            r["output_tests"] = items
