"""Joint structural checks for numerical planning briefs, in English or Chinese.

A hit locates a comparison and its mandatory checks. No parameter, sign,
independence assumption or permission can be inferred from a method name.
"""

import re
from itertools import islice


def _pattern(raw):
    return re.compile(raw, re.IGNORECASE)


_INTENT = _pattern(
    r"\b(?:objective|goal|optimi[zs]\w*|minimi[zs]\w*|maximi[zs]\w*|best (?:possible |feasible )?(?:plan|design|schedule|mix)|"
    r"lowest\b.{0,45}(?:cost|expense|spend)|cost.effective|shortest\b.{0,40}(?:time|schedule|duration)|"
    r"recommend\w*|determine|which .{0,25} to (?:open|build|use|activate)|decide|choose|select\w*|plan (?:for|to|that)|"
    r"we (?:need|want|aim|seek)|achieve|our task|need to (?:deliver|balance|identify)|reduce .{0,25}costs?)\b|"
    r"最低|最少|最短|最优|最大化|最小化|最小|规划|请选择|如何分配|如何安排|排班方案|选择哪些"
)
_BOUND = _pattern(
    r"\b(?:subject to|at (?:most|least)|available|limited|total|capacit\w*|supply|supplies|demand|"
    r"constraint\w*|maximum|minimum|budget|limit\w*|cannot|only|exactly|must|requirements?|duration\w*|"
    r"balance|no more than|not exceed|how many|quantity|up to|bound\w*)\b|"
    r"守恒|时长|工时|不得|不能|不超过|预算|限额|需求|上限|限制|容量|约束|产能|各需|每台|仅能|最多|必须"
)
_BLOCKED = _pattern(
    r"\b(?:audit only|no need (?:to |for )?(?:solve|optimi\w*|new)|do not (?:find|recommend|select|solve|plan (?:a|the|any|new)|change (?:a|the|any|our|this) (?:plan|allocation|schedule|mix)|use (?:this|that|an? |any |the )?(?:planner|method|algorithm|model|solver|lp|milp|miqp|programming|linear|integer))|"
    r"(?:just|only|solely) (?:verify|assess|check|compare|explain|summari[sz]e)|(?:confirm|verify|validate|check|critique) (?:the |this |our )?"
    r"(?:previous|published|candidate|existing|approved|final|supplied|submitted) (?:solution|schedule|plan|answer)(?! .{0,24}\bwith\b)|"
    r"for (?:illustration|comparison|reference) only|reuse (?:the|our)|without (?:building|designing|solving|computing|fitting)|"
    r"proposed solution|fitted model|benchmark only|use only|second question|decision already made|counterexample|"
    r"probability of (?:failure|waiting|delay)|stochastic process|confidence interval|hypothesis|"
    r"causal effect|estimated coefficient|regression|simulation study|sensitivity analysis only|"
    r"predict (?:the |future )?(?:number|demand|load)|monte carlo|fitting|parametric estimation|historical fit|"
    r"markov|prove that|closed.form|relaxation only|linearization only|no (?:new|further) (?:analysis|model|calculation))\b|"
    r"只核|复核原|沿用|仅检查|无需计算|翻译|只检查|不允许用|禁止|不可采用|已有结果|不要求优化|核对已有|"
    r"求概率|假设检验|只做灵敏度|拟合数据|回归分析|模拟试验|无需重新|大纲"
)
_FORMULA_RESTRICTION = _pattern(
    r"\b(?:quadratic (?:capacity|constraint\w*)|nonlinear constraints?|product of (?:two )?variables|"
    r"chance constraints?|variance bound|robust (?:optimization|formulation)|(?<!rather than the )(?<!rather than only the )worst.case|interval uncertainty|"
    r"minimum variance|nonconvex (?:constraint|region)|exponential cost|losses? (?:must|shall) (?:be deducted|not exceed))\b|"
    r"二次约束|非线性约束|乘积约束|最坏情形|机会约束|鲁棒优化|损耗不能超过"
)
_DOC_ACTION = _pattern(
    r"\b(?:write|prepare|attach|make|publish|provide|create|compose|deliver|draft|submit|edit|proofread|translate|format|rewrite|"
    r"revise|issue|summarize|turn .{0,16}into)\b[^.!?\n]{0,50}\b(?:letter|memo(?:randum)?|essay|report|"
    r"article|briefing|caption|statement|announcement|email|flyer|speech|note for|poster|newsletter|slides?)\b|"
    r"\b(?:one|two|1|2).page (?:brief|memo|summary|letter|report)|(?:撰写|写出|整理成|草拟|附上|起草|改成).{0,20}(?:摘要|信|报告|简报|备忘录|说明)"
)
_ENVELOPE = _pattern(
    r"(?im)^\s*(?:subject|memo|brief|note|briefing|from|to|message|memorandum)\s*(?::|–|—|-)|"
    r"\b(?:this|above|enclosed|current|following|the attached) (?:memo|note|email|brief|message|briefing)\b|"
    r"本(?:备忘录|邮件|简报|信件)|下列(?:备忘录|邮件|来信)"
)


def incoming(text):
    return bool(_ENVELOPE.search(text) and not _DOC_ACTION.search(text))


def _rule(cid, name, check, *groups):
    return cid, name, check, tuple(map(_pattern, groups))


# A stochastic or multi-criteria model can also have integer decisions.
# Identify information and objective structure before a numerical solver.
_RULES = (
    _rule(
        "opt-milp",
        "parallel_options",
        "为每组的可行档位设置互斥开关。分别核全部资源。只有独立串联成功且每档概率为正，才将乘积取对数并预先列表。零概率、相关失效和非线性联动须另处置。",
        r"\b(?:reliabilit\w*|system success|joint success)\b|可靠度|可靠性|同时成功|整体成功",
        r"\b(?:product of|multipl\w*|all .{0,16}function|series system)\b|相乘|连乘|乘积|串联",
        r"\b(?:spares?|redundan\w*|backup units?|integer levels?|options per)\b|备用件|备件|冗余|选一档",
        r"\b(?:weight|volume|mass|space)\b|体积|重量|空间",
        r"\b(?:prices?|costs?|budget)\b|造价|成本|预算",
    ),
    _rule(
        "opt-multiobjective",
        "weighted_idle",
        "先分目标与硬性限额。利润与按成本计的闲置损失同时要求优化时，明确优先顺序及权重尺度。计件与可分产量各核一次。",
        r"\b(?:profit|earnings?|revenue)\b|利润|收入",
        r"\b(?:idle time|unused capacity|slack hours?|unused hours?)\b|闲置时间|空闲工时|闲置产能",
        r"\b(?:weights?|weighted|penalties|priority|proportional)\b|权重|加权|比例|优先级",
        r"\b(?:minimi[sz]\w*|as little as possible|reduc\w*)\b|最低|最少|最小|尽量少",
        r"\b(?:maximi[sz]\w*|as much as possible|highest|largest profit)\b|最高|最大|最多|尽量多",
    ),
    _rule(
        "opt-stochastic",
        "before_and_after",
        "将不可追回的首期量写成所有情景共享的一份。后期量只能依赖已观察的信息。核联合情景、概率和无法补足的罚值。",
        r"uncertain|scenario\w*|random demand|probabilities|需求随机|需求不确定|情景|不同场景",
        r"before\b.{0,50}(?:learn|known|demand|observe|uncertain|realiz|reveal)|first.stage|initial (?:commit|shipment|quantity|allocation)|"
        r"up.front|in advance|base (?:shipments?|orders?|volume)|committ?ed? (?:early|before|shipment)|事前|预置|预先|提前确定|揭晓前|第一阶段",
        r"after\b.{0,45}(?:demand|reveal|realiz|learn|known|observe)|recourse|second.stage|emergency|additional shipments?|expedit\w*|"
        r"top.up|supplement\w*|adjustment\w*|追补|补救|紧急采购|补运|第二阶段|揭晓后",
        r"expected\b.{0,26}(?:cost|return|profit|loss)|probabilit\w*|average cost|expected total|期望|平均费用|概率",
    ),
    _rule(
        "opt-multiobjective",
        "conflicting_objectives",
        "把两个目标各自单独优化，记录两个端点和量纲。偏好给定时保留权重与归一化来源，费用或排放是硬上限时重新判断。",
        r"\bcosts?\b|freight spend|financial|monetary|成本|费用|支出",
        r"carbon|emissions?|footprint|environmental impact|pollution|排放|环境负荷|碳足迹|碳强度",
        r"importance|weights?\b.{0,25}(?:cost|emission|expense|objective|priority)|weighted sum|relative (?:emphasis|priority|weights?)|two objectives?|multi.objective|同时最小|权重|兼顾|权衡|双目标",
        r"balanc\w*|both|weighted|aggregate|combined|prioriti\w*|two criteria|objective|平衡|综合|目标函数|目标权衡|偏好",
    ),
    _rule(
        "opt-miqp",
        "on_off_curvature",
        "写出开关、流量上界和平方费用系数。固定开关复算连续解，核实约束是否仿射。只有一条总量等式且费用可分时才能用并联小例。",
        r"quadratic (?:loss|cost|penalt|expense|objective)|square(?:d|.law| of (?:the )?(?:flow|power|output|current|amount|quantity))|"
        r"二次(?:成本|费用|惩罚|项|目标|损耗)|平方(?:费用|惩罚|损耗)|随.{0,12}平方|成本.{0,14}平方",
        r"binary (?:switch|choice|variable|indicator|decision)|fixed (?:fee|cost|charge|outlay)|whether to (?:build|open|activate)|"
        r"(?:line|site|factory|location|depot|facility) to open|new lines?|line (?:build|construct)|"
        r"(?:build|install|construct)(?:ing)? (?:new |a |any |each )?(?:transmission )?(?:line|link|connect)|"
        r"(?:lines?|links?) (?:we (?:choose|decide) )?to build|(?:which|choose) (?:links|lines|connections|corridors)|"
        r"candidate (?:corridor|line|arc|link)|开关|固定费|建造费|是否(?:启用|建设|开设)|二元决策|选建",
        r"flow|network|activat\w*|facilit\w*|production|output|amounts?|continuous|levels?|volumes?|capacity|流量|网络|生产线|连续|产量|容量",
        r"construction|fixed charge|cost|expense|profit|penalt\w*|objective|费用|成本|开支|收益|目标",
    ),
    _rule(
        "opt-milp",
        "precedence_and_machine",
        "对每道工序列开工时间与加工时长。列同一工件的先后关系和同台设备的互斥顺序，用实际上下界限制大 M，手排小例核完工时间。",
        r"\b(?:machine\w*|workstations?|work centers?|processing units?|specialized stations?)\b|机器|机床|设备|工位",
        r"\b(?:job\w*|work orders?|parts?|batches|products?)\b|工件|作业|工单",
        r"preced\w*|predecessor|sequence\w*|order of|before\b.{0,50}(?:start|begin)|only after|ordered steps|prescribed order|工序顺序|工序先后|前序|顺序|前驱|依次",
        r"cannot overlap|no overlap|not overlap|overlap|one\b.{0,55}(?:time|at once)|simultaneously|machine availab\w*|single operation|one.operation|cannot process|"
        r"any given time|一次只能|不能同时|不可重叠|不能重叠|互斥|每次只|一次仅|同时只",
    ),
    _rule(
        "opt-milp",
        "mode_and_precedence",
        "每个活动恰选一种执行模式，按选择联动工期和资源。列前置时间、逐期共享资源与累计预算。检查总完工时刻和紧前反例。",
        r"activities|project|tasks?|milestones?|项目|活动|项目任务",
        r"(?:execution|operating|different|alternative|multiple|available|each|select|one|feasible|possible) (?:execution )?modes?|"
        r"multi.mode|ways? (?:of|to)|execution options?|options? (?:for|per) each|执行方式|多种方式|模式|可选工期",
        r"preced\w*|predecessor|successor|finish.start|dependenc\w*|time lags?|紧前|先后|前序|前置|时间差|依赖",
        r"deadline|budget|resources?|labor|resource|cost cap|capacity|预算|资源|截止|限期|工时|总成本",
    ),
    _rule(
        "opt-milp",
        "route_and_clock",
        "车辆、访问顺序和到点时间必须联动。核每个客户只服务一次、车容量、等待与回库时刻，再查孤立子环。",
        r"\b(?:vehicles?|trucks?|fleet|vans?)\b|车辆|车队|货车",
        r"\b(?:visits?|customers?|stops?|service at)\b|配送点|客户|访问|门店",
        r"(?:arrival|service|customer|delivery|time) windows?|earliest (?:start|time)|latest (?:start|time)|time.window\w*|最早到达|时间窗|最迟服务",
        r"\b(?:routes?|rout(?:ing|ed)|sequence|return to|depot|round.trip|tours?|visit.{0,20}once)\b|路径|回库|车场|回到|路线|顺序|巡回",
    ),
    _rule(
        "opt-milp",
        "fleet_and_load",
        "车次为整数，各种货量按体积共用车辆。逐路核车容量、总车数或可用日历，未送达量另计，不能按货种重复使用同一辆车。",
        r"\b(?:vehicles?|trucks?|vans?|fleet)\b|车队|车辆|货车|车次",
        r"commodit\w*|suppl(?:y|ies)|products?|shipments?|cargo|goods|物资|物品|货物|货量|商品",
        r"payload|volume|load\w*|cargo space|vehicle capac\w*|capacity per|体积|载重|车容量|装载",
        r"(?:number|count) of (?:trucks|vehicles)|fleet size|assign (?:vehicles?|trucks?)|vehicles? (?:used|deployed|available|per)|vehicle (?:deploy|cost)|per.vehicle|"
        r"(?:integer|discrete) (?:vehicles?|trucks?|fleet)|total (?:trucks|vehicles|fleet)|整车|每辆|可用车辆|总车数|辆车|车辆总数",
    ),
    _rule(
        "opt-milp",
        "facility_switch",
        "逐站定义启用开关和服务量，未开站的发货量强制为零。比较全开放松弛与受预算限制的实际可行解，核接收端需求。",
        r"warehouses?|facilit\w*|depots?|distribution cent\w*|sites?|hubs?|仓库|站点|设施|配送中心|候选点",
        r"open(?:ing|ed)?|activat\w*|select(?:ed|ion)? (?:sites|locations)|operate which|establish|建造|开设|启用|选址|开放",
        r"fixed|capital budget|one.time|only (?:if|from)|which .{0,35} to (?:open|activate)|site costs?|investment|固定|建设成本|投资|开设费|启动费|未启用",
        r"ship\w*|deliver\w*|demand|transport\w*|fulfill\w*|customers?|serve|供应|运输|发货|服务|需求|客户",
    ),
    _rule(
        "opt-milp",
        "integer_staff_load",
        "按员工类型和岗位列整数人数与资格。若到达率已知，利用率上限乘服务能力可直接列线性不等式。随机等候时间约束须另建队列模型。",
        r"staff(?:ing)?|workers?|employees?|personnel|teams?|员工|职员|人员|服务员",
        r"stations?|counters?|skills?|qualifie\w*|qualifications?|roles?|岗位|柜台|服务台|工位|资格",
        r"utili[sz]ation (?:cap|target|policy|limit|rate)|busy.time|utili[sz]ation\b.{0,35}(?:target|below|not|limit|fraction|under|cap)|利用率(?:上限|不超过|限制|目标)|忙碌率",
        r"throughput|arrival rates?|service rate|workload|到达率|服务能力|处理能力|负荷",
    ),
    _rule(
        "opt-lp",
        "divisible_shipping",
        "核每个来源的发出上限和每个去向的需求平衡。核运价按单位计，运输量可分，无整车、统一启动、时窗或跨期补货约束。",
        r"\bsources?\b|origins?|suppliers?|plants?|warehouses?|发货点|供应点|供给点|供货地|产地",
        r"destinations?|customers?|demand points?|receiv\w* (?:sites|points)|retailers?|门店|销地|需求点|收货点|客户",
        r"unit (?:shipping|freight|transport\w*) (?:charge|cost|rate)|costs? (?:per|matrix)|"
        r"freight (?:cost|rate|spend)|shipping costs?|transportation costs?|cost of (?:ship|transport)|运费|单位成本|运输费用",
        r"suppl\w*|available|capacity|inventory|stock|supply limits?|供给量|可用|供应量|库存|容量",
        r"demand|requirements?|needs?|fulfil\w*|需求|需要|所需量",
    ),
)

# A different mathematical operator in a constraint invalidates a convenient shortcut.
_SPECIAL = {
    "route_and_clock": _pattern(
        r"\b(?:service|arrival|maintenance|route|delivery) (?:time )?windows? (?:expansion|hours?|capacity|allowance|funding)\b"
    ),
    "integer_staff_load": _pattern(
        r"expected (?:wait|delay)|waiting time (?:must|limit|constraint)|fractional staff|full.time equivalents?|average (?:queue|wait)|连续工时|等待时间不超过|平均等候|平均等待|可拆分工时"
    ),
    "divisible_shipping": _pattern(
        r"uncertain demand|two.stage|scenarios?|per vehicle|vehicles? (?:used|deployed)|routes? must|time windows?|fixed (?:charge|fee|cost)|whether to open|no fractional|whole (?:units|trips|trucks)|inventory carry|piecewise|discount|choose which|multiple objectives?|需求不确定|整车|整批|车辆启动|固定费|是否启用|多目标|分段费|不同情景"
    ),
    "parallel_options": _pattern(
        r"correlated|dependent failures?|common.cause|conditional dependence|joint failure law|continuous number|"
        r"失效有关|相关失效|共同原因|共因|非独立|连续冗余"
    ),
    "weighted_idle": _pattern(
        r"only objective|single objective|idle time (?:limit|cap)|profit target only|唯一目标|只考虑利润|闲置上限"
    ),
    "conflicting_objectives": _pattern(
        r"(?:emissions?|pollution) (?:is |are )?(?:capped|limited|fixed|only a constraint)|single objective|仅约束|唯一目标|排放不得超过"
    ),
    "on_off_curvature": _pattern(
        r"no (?:fixed |binary )?(?:fee|charge|variables?|costs?|switches|opening)|given set of (?:facilities|lines)|all (?:lines|links|plants) (?:already|remain)|无固定费|已全部启用|启用已确定"
    ),
}


def _witnesses(q, groups):
    # Reuse no text span, even when a phrase supplies nested terms such as
    # "choose which" and "choose". Search alternatives with a finite budget.
    roles = [("relation", p) for p in groups] + [("objective", _INTENT), ("scope", _BOUND)]
    choices = []
    for role, p in roles:
        hits = list(
            islice(
                (
                    m
                    for m in p.finditer(q)
                    if not re.search(
                        r"(?:\b(?:no |without |do not |not |instead of |rather than |ignore (?:any )?|excluding )|"
                        r"没有|无需|不要求|不考虑|禁止|不能|忽略|不需要)$",
                        q[max(0, m.start() - 35) : m.start()],
                        re.I,
                    )
                ),
                16,
            )
        )
        if not hits:
            return []
        choices.append((role, hits))
    choices.sort(key=lambda pair: len(pair[1]))
    steps = 128

    def search(k, path):
        nonlocal steps
        if k == len(choices):
            return path
        role, matches = choices[k]
        for m in matches:
            if steps <= 0:
                return []
            steps -= 1
            if all(m.end() <= a["start"] or m.start() >= a["end"] for a in path):
                found = search(k + 1, path + [dict(key=role, start=m.start(), end=m.end(), text=m[0])])
                if found:
                    return found
        return []

    return search(0, [])


def outside_scope(q):
    return bool(_BLOCKED.search(q) or _DOC_ACTION.search(q) or _FORMULA_RESTRICTION.search(q))


def diagnose(q, count):
    """One objective plus independent witnesses. No process labels or metadata."""
    if outside_scope(q):
        return None
    if count < 3 or not _INTENT.search(q) or not _BOUND.search(q):
        return None
    for card, reason, check, groups in _RULES:
        except_if = _SPECIAL.get(reason)
        if except_if and except_if.search(q):
            continue
        if reason != "before_and_after" and re.search(r"\bsimulate\b|仿真|模拟", q, re.I):
            continue
        if reason == "route_and_clock" and not re.search(
            r"\b(?:earliest|latest|return to|service (?:duration|time|begins?|starts?)|exactly once|"
            r"each customer|visit each|routes? (?:that|must|for)|travel times?)\b|"
            r"到达|服务一次|恰好一次|每个客户|最早|最晚|访问|回库",
            q,
            re.I,
        ):
            continue
        hits = _witnesses(q, groups)
        if not hits:
            continue
        if reason not in (
            "before_and_after",
            "on_off_curvature",
            "conflicting_objectives",
        ) and re.search(
            r"quadratic|square.law|unknown concentration|non.linear|stochastic demand|demand uncertainty|"
            r"二次目标|二次成本|平方费用|非线性|不确定需求|分布鲁棒",
            q,
            re.I,
        ):
            continue
        domain = dict(next(v for v in hits if v["key"] == "relation"), key="domain")
        return dict(
            card_id=card,
            reason=reason,
            domain=domain,
            fragments=sorted(hits, key=lambda v: v["start"]),
            check=check,
            ambiguous=reason == "divisible_shipping",
            explicit_lp=False,
            table=None,
            quantities=count,
            basis="planning_structure",
            precedence="provisional",
            check_signs=True,
        )
    return None
