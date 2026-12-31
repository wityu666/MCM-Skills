"""Provisional optimization family for one resource allocation problem.

Read the objective, resource or accounting constraints, and decision domain
separately. The data and formulae still require manual binding. No table
cell grants a positive fact. Excludes structured contracts and unrelated jobs.
"""

import re


def rx(pattern):
    return re.compile(pattern, re.I)


_HEADER = rx(
    r"(?:^|\n)\s*(?:question|problem|part|task|section)\s+(?:[0-9]+|[A-Z])\b|"
    r"(?:^|\n)\s*(?:第[一二三四五六七八九十\d]+问|问题\s*[一二三四五六七八九十\d]+)|\f"
)
_QUOTES = rx(r'"[^"\n]{1,800}"|[“‘「『][^”’」』\n]{1,800}[”’」』]')
_STOP = rx(
    r"\b(?:do not|never|without|no need to|avoid|must not)\s+(?:use|solve|apply|fit|formulate|"
    r"assign|optimis\w*|optimiz\w*|calculat\w*)\b|"
    r"\b(?:forbidden|banned|prohibited|not permitted|out of scope|no new (?:model|optimization)|"
    r"previously solved|confirmed plan|already solved|given solution|existing allocation|"
    r"validate the (?:result|plan)|compare .{0,18}methods|fixed schedule)\b|"
    r"已有解|已确认方案|不用重算|给定方案|已知解|已有安排|维持原案|期限内最短|"
    r"\b(?:verify|review|check|inspect|evaluate|audit|rewrite|translate|summari[sz]e)\s+(?:this|the|our|their|a given)\s+"
    r"(?:proposed|reported|existing|printed|published|original|claim|plan|solution|answer|submission)\b|"
    r"禁止使用|不得使用|只需检查|无需建模|不要建模|无需计算|不得求解|不用计算|不要求求解|只核|只审|仅复核|未给历史"
)
_ALT = rx(
    r"\b(?:posterior|survival|confidence interval|bootstrapping|regression|estimator|probability of|"
    r"markov|event simulation|game theory|equilibrium|Nash|regret|pareto|hypothesis|"
    r"fit (?:a|the) (?:model|curve)|ranking|regret|correlation|p.value|shortest paths?|"
    r"periodic forecast|conditional variance|cooperative vehicles?|differential equation|"
    r"mutual information|simulate|simulation (?:study|model|experiment)|scenario probabilities|uncertainty set|"
    r"prediction interval|mean absolute|squared error|first passage|cumulative incidence)\b|"
    r"(?:competing|uncertain|stochastic|probabilistic|random) (?:demand|events?|arrival|cost|rate)|"
    r"(?:predict|forecast|estimate) (?:the )?(?:number|future|tomorrow|next|demand(?! (?:for |is |of ))|arrival|sales)|"
    r"expected (?:profit|cost|loss|value|shortage|return)|equally likely|shortage cost|unsold|leftovers? (?:are|cost|incur|have|can be) (?:discarded|sold|penalized|valued|charged)|"
    r"before (?:seeing|observing) demand|by (?:time|the deadline)|finite horizon|order once|mixed strategy|"
    r"scheduled (?:departures?|trips?)|capacity by time|supply by time|taking turns|simultaneous moves?|"
    r"uncertain(?:ty)?\b|recourse|non.anticipat|previously estimated|act before|robust (?:cost|plan|optimization)|"
    r"chance constraint|without replacement|queueing model|first reaches|switching rule|dual prices?|"
    r"后验|模拟|回归|置信|概率|随机性|分布|预测下|最短路径|误差|信号|因果|反事实|稳健|鲁棒|纳什|均衡|专用车道|微分方程"
)
_GOAL = rx(
    r"\b(?:minimi[sz]\w*|maximi[sz]\w*|optimi[sz]\w*|optimum|optimal|lowest (?:total )?(?:cost|price)|"
    r"highest (?:total )?(?:profit|return|gain|yield|revenue)|least (?:waste|cost)|"
    r"minimum (?:total |possible |number of |operat\w+ )?(?:number|cost\w*|expense|time|rent\w*|staff|work\w*|personnel)|"
    r"fewest|maximum (?:net |total |possible )?(?:number|profit|revenue|benefit|return|output|production))\b|"
    r"(?:总)?(?:成本|费用|净收益|利润|净值|人数|时间|数量|距离)(?:达到|为|尽量)?最[高低多少小大短]|最大化|最小化|最优(?:方案|分配|组合|安排)|节省最多"
)
_ASK = rx(
    r"\b(?:need(?:s)? to (?:find|identify|choose|decide|select|determine)|"
    r"how (?:many|much|can|to|should|could|would)|which (?:companies|products?|of|ones?|customers?|jobs?|items?)|"
    r"what (?:is|should|would|are)|determine|formulate|find|decide|design|establish|develop|choose|"
    r"objective|goal|plan(?:ning)?|arrange|must (?:choose|supply|process|decide|assign|meet|satisfy)|"
    r"model (?:for|that|to)|seek\w* to|aim\w* to|allocat\w*|schedul\w*|distribut\w*)\b|[?？]|"
    r"求解|请|安排|选择|确定|配置|如何|怎样|计划|决策|分配|制定|求出"
)
_FORM = rx(
    r"\b(?:(?:linear|integer|mathematical|mixed.integer|operations research) (?:program(?:ming)?|model)|"
    r"LP (?:problem|model|formulation)|ILP|MIP|MILP|linearly constrained|"
    r"formulate.{0,25}model|establish.{0,25}model)\b|(?:建立|建一个|构造).{0,14}模型|线性规划|整数规划|数学规划"
)
_LIMIT = rx(
    r"\b(?:at most|at least|no more than|no less than|exceed\w*|under (?:a |an |the )?(?:budget|limit)|"
    r"limited|limits?|maximum|minimum|available|availability|supplies|capacity|capacities|capable|"
    r"budget|bound(?:ed|s)?|requirements?|resources?|constraints?|demand\w*|needs? (?:at |a )?least|"
    r"subject to|require\w*|must|cannot|only|sufficient|up to|no fewer|no greater|support up to)\b|"
    r"≤|≥|<=|>=|至多|最多|至少|不超过|不得超过|上限|预算|可用|需求|库存|约束|限额|不得同时|占用|不能|为限|容量"
)
_RATE = rx(
    r"\b(?:per (?:unit|day|hour|shift|month|ton\w*|kilo\w*|kg|item|piece|week|pack|person)|"
    r"each|every|apiece|unit (?:cost|price|usage|profit)|costs?|fees?|prices?|profit\w*|"
    r"expenses?|revenue|pay|wages?|sales|yield|dollars?|materials?|batches?|production|outputs?|"
    r"work(?:ing)? hours?|staffing|allocation|hours?|capacity|expenditure|labor|labour|funds?|balance|"
    r"resource\w*|needs?|transportation|freight|budget|time windows?|durations?|available)\b|"
    r"单价|成本|每[吨件份台人日月批千个套次种年]|材料|原料|总量|利润|库存|需求|产量|售价|工时|时间窗|分配|收入|费用"
)
_INTEGER = rx(
    r"(?<!non-)(?<!non )(?<!no )(?<!not )\b(?:integers?|integral (?:values?|variables?|units?)|"
    r"binary|discrete (?:variables?|decisions?|units?)|whole (?:numbers?|units?|lots?|items?|(?:\w+ )?batches|projects?|people|pieces?)|"
    r"non.negative whole|indivisible|zero.one|all.or.nothing|either .{1,38} or|"
    r"ILP|MIP|MILP|0.1 decision|permutation|non.divisible|cannot be split)\b|"
    r"整数|二元|整批|不可拆分|互斥|启用成本|是否启用|只选|只能选|不可分割|不允许拆分"
)
_FRACTION = rx(
    r"\b(?:continuous(?:ly)? (?:decisions?|variables?|quantit(?:y|ies)|amounts?|values?|volumes?)|"
    r"(?:any |allow\w* |permitt\w* )?(?:fractional|divisible|non.integer) (?:values?|units?|amounts?|"
    r"variables?|allocations?|quantities|shares?|production|batches|pieces|levels|decisions)|"
    r"fractions? (?:of .{1,14} )?(?:are |is )?(?:allowed|possible|permitted|acceptable)|can be (?:split|divided)|"
    r"real.valued|real numbers?|continuous (?:linear|optimization)|continuous amounts?|"
    r"allow(?:s|ing)? fractions?|fractional (?:production|levels?)|no integrality|decimals? (?:are )?allowed)\b|"
    r"连续[量型变]|可分割|可以拆分|可任意分|允许小数|非整数|允许分数|可按比例"
)
_LOGIC = rx(
    r"\b(?:fixed (?:setup |opening |activation |operating |rental |transportation |start.up |shipping )?"
    r"(?:cost|charge|fee)|set.up fee|setup (?:cost|time)|activation costs?|preparation costs?|"
    r"open(?:ing)? (?:a |several |new |any )?(?:chain |distribution |service )?(?:facilit\w*|branches|stores?|warehouses?|hubs?|sites?)|"
    r"(?:if|when) (?:they |we |he |she |you )?(?:purchase|buy|choose|hire|select|open|activate|invest in|manufacture)|"
    r"if .{1,35}(?:selected|chosen|activated|open|purchased|used|built|assigned|produced)|"
    r"at most one|mutually exclusive|at least (?:one|two|three|[1-9]) (?:of|types?|different|distinct|varieties)|"
    r"(?:more|fewer) than (?:one|two|three|[1-9]) (?:types?|kinds?|different|distinct)|"
    r"cannot (?:both|be selected|choose|purchase|select|hire|take)|only one (?:type|of)|"
    r"chosen from|select(?:ing)? (?:between|at|which|from)|one (?:among|of the following)|"
    r"whether to|one.to.one|choose (?:at|one|between|which)|once selected|if and only if)\b|"
    r"固定(?:费用|成本|启动)|开机|开设|启用|互斥|同时选择|不得同|至多选|至多一种|至少两种|要么|必须配套|只能分配给|只能使用一次"
)
_COUNTABLE = rx(
    r"\b(?:trucks?|vans?|trips?|vehicles?|buses|cars?|routes? (?:per|to)|"
    r"employees?|workers?|drivers?|nurses?|waiters?|guards?|salespeople|people|trainees?|technicians?|"
    r"recruits?|jobs?|shifts?|teams?|crews?|facilities|staff members?|workforce|hires?|layoffs?|"
    r"candidates?|courses?|tour(?:s|ing)?|machines? (?:to|assigned|used)|"
    r"clothing items?|animals?|families|children|pieces?|spares?|finished (?:units?|goods)|"
    r"completed (?:products?|units?)|raw (?:steel )?(?:bars?|pipes?)|cutting (?:patterns?|plan)|"
    r"number of (?:chain )?(?:units|containers|stores|shops|devices|people|items|workers|machines|persons|orders|batches)|"
    r"assign\w* (?:each|one)|(?:every|each) (?:customer|worker|task|machine|truck|project|package|box|team|job)|"
    r"visiting order|job assignment|travel\w+ salesman|job.shop|one (?:item|location|customer|employee) at a time)\b|"
    r"辆|整车|车次|人次|人数|台数|工人|员工|司机|班次|套数|件数|车间作业|车辆|排班|选址|不可重复|排列顺序|必须访问"
)
_DIVISIBLE = rx(
    r"\b(?:kilo(?:gram)?s?|kg|grams?|tonnes?|tons?|lit(?:er|re)s?|met(?:er|re)s?|"
    r"hectares?|acres?|barrels?|liquid|volumes?|pounds?|pounds of|dollars? (?:to|in)|"
    r"invest(?:ing|ments?|ed)?|capital|funds?|cash|bought and sold|(?:buy|purchas\w*) and sell|"
    r"units? of measure|in thousands|thousand (?:units|boxes)|per thousand|production hours|"
    r"electricity|power|megawatts?|kilowatts?|blending|allocat\w* .{0,15}hours)\b|"
    r"面积|吨|升|公斤|千克|克|金额|投资额|资金|平米|体积|液体|分配.{0,9}工时|电量"
)
_PARTS = rx(
    r"\b(?:manufactur\w*|produce\w*|manufactured|individual|assembly|component|products?|"
    r"stock|inventory|factory|retailer|unit|pack\w*|items?|processing|production|goods|orders?)\b|"
    r"生产|原料|加工|产品|制造|货物|零件|件|采购|运输"
)
_NETWORK = rx(
    r"\b(?:supply|supplies|demand|demands|origins?|production points?|sources?|yards?|warehouses?)\b|供给|需求|货源|仓库"
)
_SHIP = rx(r"\b(?:transport\w*|shipp\w*|ship|deliver\w*|freight|distribut\w*)\b|运送|运输|运费|调拨")
_DISCRETE_REQUEST = rx(
    r"\b(?:number of|how many|choose|assign\w*|dispatch\w*|hired?|purchas\w*|"
    r"rent|orders?|trip|shifts?|start(?:ing)? (?:their|at)|staffing|crews?|recruit\w*|workers?|"
    r"individually|count|personnel|one at a time|route|each job|must be (?:scheduled|assigned)|"
    r"visit|visiting|job.shop|select\w*|fewer|fewest|manufactur\w*|produced|production plan)\b|"
    r"多少|数量|安排|分配|几个|若干|车辆|班次|整数|选址|选择|最多|最少|购买"
)
_DEPENDENT = rx(
    r"\b(?:mixing tank|pooling problem|intermediate pool|homogeneous blend|common tank)\b|同一混合池|中间混合罐"
)
_BLEND = rx(
    r"\b(?:quality|concentration|sulfur|composition|percentage|fraction|mixed|proportion|purity)\b|质量比例|浓度|混合比例|纯度"
)
_EXPLICIT_LP = rx(r"\b(?:linear program\w*|LP (?:model|formulation|problem)|pure LP)\b|线性规划")
_NONLINEAR = rx(
    r"\b(?:non.linear|nonlinear|quadratic|bilinear|exponential cost|nonconvex|product of (?:two )?(?:unknowns?|variables?))\b|非线性|二次规划|双线性|未知量相乘"
)
_LIMITED = rx(
    r"\b(?:cannot be fractional|no fractional (?:values?|units?)|must be counted|only whole|must be whole|in whole|without fractions|must be an integer|integers? only)\b|只能取整|不得取小数"
)
_NO_REORDER = rx(
    r"\b(?:as a (?:comparison|benchmark|relaxation)|only to (?:check|audit)|for comparison only|"
    r"linear relaxation|continuous relaxation|solve the relaxation|round the solution|relax integrality|"
    r"do not assume|ignore the (?:integer|integrality)|quoted|sample wording|illustrative example|"
    r"you may (?:only )?use the (?:following|above) data to (?:calculate|estimate|forecast))\b|"
    r"仅用作|仅作对照|仅用来|作为松弛|只求松弛|忽略整数|先前的结论|不要假设|不要推断"
)
_SUBPROBLEM = rx(
    r"\b(?:second (?:task|problem|question)|also (?:forecast|estimate|derive|write|draft|simulate)|"
    r"then (?:predict|forecast|write|draft|calculate|estimate)|write (?:a |an |the )?(?:memo|letter|report))\b|"
    r"另一个问题|同时预测|再拟合|再估计|随后写|另写|撰写一|然后估计"
)
_DIGIT = rx(
    r"(?<![a-z])(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|一|两|三|四|五|六|七|八|九|十)(?![a-z])"
)
_STRUCTURED = rx(
    r"\|[^\n|]{1,120}\||\\(?:begin\{tabular\}|hline|begin\{array\})|\b(?:table below|table shows|following table|as shown in|given below)\b|如表|见表|下表"
)
_DOMAIN_LOCK = rx(
    r"\b(?:fractional parts?|non-integer|no integer variables?|no binary choices|integers? (?:are )?not required|"
    r"can be fractional|need not be (?:an )?integer\w*|not required to be (?:an )?integer)\b|无须取整|不需取整|无需取整|可取小数|允许分割"
)
_CONTRACTS = {
    "opt-lp": ("linearizable", "continuous_only"),
    "opt-milp": ("linearizable", "integer_decisions"),
    "disc-mincost-flow": ("static_flow", "divisible_flow"),
    "disc-matching": ("bipartite_pairs",),
    "opt-nlp": (),
    "opt-miqp": ("integer_decisions", "quadratic_form"),
    "opt-stochastic": ("scenario_probabilities",),
    "opt-multiobjective": ("preferences",),
}
_CHECKS = {
    "opt-lp": "先列各项的物理单位和决策域。用半单位试解检查可分性，核每单位消耗与总量的线性关系。",
    "opt-milp": "试把一项数量取成半单位，或把两项互斥决策各选一半。核启用逻辑、有限上界和整数可行解。",
    "disc-mincost-flow": "每个供应端与需求端独立列平衡式。若有整车、开通费或跨期库存，再查整数规划或时序网络。",
    "disc-matching": "查一对一资格和是否允许未用节点。每个对象最多使用一次，若一个对象可做多份要改流量或排班模型。",
    "opt-nlp": "先检验两项未知量是否在一条式子中相乘。固定其中一项时才可按条件线性模型检查。",
}
_PROTECTED = {
    "opt-recourse-menu",
    "opt-stochastic",
    "opt-robust",
    "opt-scenario-cvar",
    "disc-matching",
    "disc-mst",
    "disc-dijkstra",
    "disc-knapsack",
    "disc-dp",
    "disc-ordered-schedule",
    "opt-reservation-menu",
    "opt-protected-slots",
    "opt-sphere-cover",
    "game-stackelberg",
    "sim-mdp",
    "sim-corridor-flow",
    "opt-minimax-regret",
    "opt-multiobjective",
    "opt-qp",
    "mech-contact-envelope",
    "ctrl-lqr-discrete",
    "opt-packing-witness",
    "sim-finite-source",
}


def _span(key, m):
    return dict(key=key, start=m.start(), end=m.end(), text=m[0])


# A long note may end with a request to confirm assumptions while its
# first paragraph asks for a new allocation. Read all three fields. The
# data roster must repeatedly express bounded activities and per-unit rates.
_CONTEXT = rx(
    r"\b(?:mix|portfolio|allocat\w*|levels? of|split the|resource usage|capacity|sourcing plan|"
    r"production plan|purchases?|budget|quantities (?:of|for)|scale (?:up|of|each)|activity levels)\b|"
    r"如何分配|分配量|产量|组合|产能|预算|调度计划"
)
_PAYOFF = rx(
    r"\b(?:maximi[sz]\w*|minimi[sz]\w*|lowest (?:\w+[\s‑-]){0,5}(?:cost|expense|spend|amount)|"
    r"(?:spend|cost|expenses?) (?:as low as possible|to a minimum)|"
    r"highest (?:\w+ ){0,4}(?:value|income|return|profit|contribution)|"
    r"(?:as (?:much|little)|as (?:high|low)) .{0,30}as (?:possible|feasible))\b|"
    r"最低成本|利润最高|费用最小|最大化|最小化|成本最低"
)
_BOUND = rx(
    r"\b(?:at (?:most|least|or below|or above)|up to|between|bounds?|"
    r"(?:not|cannot|never) exceed|must (?:reach|stay|meet)|"
    r"cap(?:s|ped)?|capacity|ceilings?|budget|limits?|availability|minimums?|allowances?|"
    r"available|no (?:more|less|greater) than|no higher than|from (?:0|zero) to|"
    r"requirements?|constraints?|limited to|[0-9.]+ (?:units? )?(?:maximum|max))\b|"
    r"上限|下限|不能超过|至少|至多|不少于|预算|总额|约束|容量|不超过|至多有"
)
_MARGINAL = rx(
    r"\b(?:per(?:\s+|[‐‑-])\w+|each|every|unit (?:cost|value)|adds?|provides?|"
    r"consumes?|costs?|requires?|contributes?|generates?|yields?|uses?|delivers?|"
    r"reduc\w*|increase\w*|decrease\w*)\b|每(?:组|个|次|单位|小时|吨|件|台)|每增加|每减少|单价|单位成本"
)
_GOODS = rx(
    r"\b(?:unit\w*|costs?|profits?|return|gains?|contribut\w*|expense\w*|amount|price|"
    r"hours?|resources?|thresholds?|production|spend(?:ing)?|batches|output|targets?|impact|value)\b|"
    r"费用|单元|单位|贡献|效益|效用|产量|满足需求|总成本|利润|资源"
)
_FRESH = rx(
    r"\b(?:recommen\w*|decid\w*|select\w*|choose|how (?:many|much|far|should|can|to)|find|determine|"
    r"plan(?:ning)?|allocat\w*|goal|objective|request|solution|optim\w*|best mix|develop|design|our aim|the aim is|need your help|"
    r"want to|need to|identify|produce a|our aim|aim\w* (?:to|of)|seek\w*)\b|"
    r"制定|求出|计算|怎样|如何|计划|分配|规划|优化|选择|最大化|最小化"
)
_FROZEN = rx(
    r"\b(?:already (?:solved|approved|validated|finalized|agreed|implemented)|"
    r"(?:only|just|solely|strictly) (?:asked to |need (?:you )?to )?(?:confirm|check|validate|review|inspect|"
    r"summar\w*|audit|translat\w*|edit|rewrite|format|verify|present)|"
    r"check (?:the )?(?:existing|reported|proposed|arithmetic)|"
    r"review only|do not solve|do not formulate|for (?:context|illustration) only|no (?:re.?optimization|new (?:plan|allocation|model|calculation))|"
    r"(?:do not|avoid|no need to|don.t|must not|never|without) (?:re.?solv\w*|calculat\w*|"
    r"re.?optimi\w*|alter\w*|chang\w* (?:any|the|our|this|existing|current) (?:plan|result|assignment|choices?|numbers?)|re.?comput\w*|re.?fit\w*|produc\w* a|propos\w*|build\w*|"
    r"apply\w*|choos\w*|find\w*|recommend\w*|us\w* (?:any |the )?(?:method|model|lp|milp|integer|linear))|"
    r"(?:original|existing|finalized|approved|previously computed|previously chosen|supplied|given|"
    r"reported|signed|fixed|locked|selected|unchanged) (?:solution|plan|decision|allocation|schedule|choice|mix)|"
    r"already (?:picked|decided|selected)|(?<!we will )review the (?:calculation|result|solution|plan|allocation)(?! with )|"
    r"(?:write|translate|draft|prepare|compose|edit|proofread|rewrite|rephrase|format|condense|produce|improve)"
    r"\b[^.!?\n]{0,65}\b(?:letter|memo|notice|message|material|press release|report|caption|summary|briefing|"
    r"explanation|wording|letter|email|paragraph|prose|minutes|flyer|poster|script|subtitle|title)|"
    r"(?:inspect|audit|review|check|verify) (?:whether|if) (?:our|the|this|their) (?:result|submission|calculation|"
    r"claim|published|reported|employee.s|proposed|analysis|answer|decision)|audit(?:ing)? (?:the|this)|"
    r"plagiar\w*|pre.?approved|counterexample|independently verify|without (?:a )?new calculation)\b|"
    r"仅(?:复核|改写|翻译|检查)|只(?:把|改|复核|润色|核查|翻译)|只(?:需|要)(?:校对|核对|改写|复核|检查|翻译)|不(?:再|用|要|需|得|必)(?:重算|建模|优化|重新)|"
    r"禁用|不得用|禁止|原方案|现成方案|已确定|已定稿|已完成|已审批|已审定|已核定|沿用|写成.{0,10}(?:摘要|说明|图注)"
)
_WHOLE = rx(
    r"\bwhole(?:[ ‐‑-]+(?:\w+[ ‐‑-]+)?(?:units?|batches|batch|blocks?|packages?|numbers?|lots?|orders?|counts?|"
    r"people|workers?|trips?|machines?|crews?|teams?|hires?|sets?|bundles?|contracts?|days?|hours?|"
    r"sessions?|events?|items?|tickets?|deployments?|shifts?|pieces?|runs?|modules?|kits?|tasks?|groups?|"
    r"placements?|packs?|projects?|campaigns?|releases?|classes|cars?|vehicles?|steps?|activations?|"
    r"services?|sacks?|drums?|increments?|devices?|containers?|slots?))\b|"
    r"\b(?:full|whole)[ ‐‑-]+(?:\w+[ ‐‑-]+)?(?:units?|increments?|multiples?) only\b|"
    r"\b(?:no (?:partial|fractional) (?:units?|orders?|lots?|runs?|hires?|batches|allocations?)|"
    r"must (?:be|take) (?:an? )?(?:whole|integer)|cannot be (?:divided|split into fractions))\b|"
    r"整数(?:批|次|件|套|辆)|整批(?:购买|下单|生产)|不可分割|必须取整|只能整"
)
_NEGATIVE = rx(
    r"(?:non[ -]?|need not be |not required to be |no |not |no need (?:for |to be )|without |"
    r"(?:do|does) not (?:need|have) to be |(?:don.t|doesn.t) (?:need|have) to be |"
    r"need not (?:be|use) |not restricted to |(?:is|are) not limited to |"
    r"rather than (?:only )?|instead of (?:only )?|非|不是|不用|允许非|无需|不需|不要求|不限于)$"
)
_ONLY_AMOUNTS = rx(
    r"\b(?:as (?:large|small) as(?=\s*\d)|fractional(?:ly)?|divisible|continuously|scal(?:ing|able)|"
    r"scale (?:anywhere|up|each|from|down)|part(?:ial|ially) (?:allocations?|units?|funding|lots?|batches)|"
    r"any (?:amount|level|quantity)|allow(?:ed)? partial|partial units?|decimals?|"
    r"from zero (?:to|up to)|between (?:0|zero) and|from 0 (?:to|up to))\b|"
    r"允许小数|支持拆分|非整批|可连续|允许分割|任意比例|任意数量"
)
_HARD = rx(
    r"\b(?:binary (?:decision|choice|selection|indicator|variable)\w*|integer (?:counts?|units?|decision|choice|variable\w*)|"
    r"must be (?:an? )?integers?|integrality (?:requirement|constraint)|discrete (?:number|choice|decision|variable)s?|"
    r"cannot (?:both|select both)|mutually exclusive|one or (?:the )?other|if .{0,28} then .{0,26}must|"
    r"one.time (?:setup|fixed)|fixed (?:setup|opening|start.up|activation) (?:fee|charge|cost)s?|"
    r"fixed (?:fee|charge)s? (?:if|when|for|to))\b|必须取整|互斥|启用(?:时|费用|成本)|二元变量|整数决策"
)


_AUDIT_SCOPE = rx(
    r"\b(?:the )?(?:only (?:goal|task|deliverable|request|job) is to (?:check|review|verify|audit)|"
    r"(?:check|review|verify|inspect|audit)\b[^.!?\n]{0,55}\bonly[.?!]|"
    r"(?:only|just|solely) (?:check|review|verify|inspect|audit) (?:the |this |our )?"
    r"(?:plan|supplied|submission|figures|proposed|reported|previous|fixed|approved)|"
    r"do not (?:solve|optimize|optimise) (?:it|this|anything)(?: again)?[.!?])|"
    r"(?:只|仅)(?:需|要)?(?:核查|核对|复核|检查|审查)(?:现有|这个|已给|原|计划|给定|既有|结果|上面)"
)
_STRICT = rx(
    r"\b(?:no (?:partial|fractional|split) (?:amounts?|quantities|allocations?|batches|orders|units?|choices?)|"
    r"(?:partial|fractional) (?:amounts?|quantities|allocations?|batches|orders|units?|choices?)"
    r" (?:are |is )?(?:not (?:allowed|possible|permitted|acceptable)|forbidden|prohibited)|"
    r"fractions? (?:are )?not (?:allowed|permitted)|cannot (?:be (?:a )?fractional|be split)|"
    r"(?:whole|integer)(?:[ ‐‑-](?:numbers?|units?|batches|values?|decisions?))? only)\b|"
    r"不(?:允许|得|能)(?:有|取|为|使用)?(?:分数|小数|拆分|分割|部分)|禁止(?:分割|拆分|小数)"
)
_RELAXED = rx(
    r"\b(?:(?:need not|(?:do|does) not (?:have|need) to|not required to|needn.t|don.t have to) be "
    r"(?:an? )?(?:whole|integers?)|no (?:whole|integer)(?:[ ‐‑-](?:numbers?|units?|batches|values?|decisions?))? "
    r"(?:requirement|required|restriction)|(?:whole|integer) (?:numbers?|units?|batches|values?|decisions?) "
    r"(?:are |is )?not (?:necessary|required)|no integrality requirement)\b|"
    r"不(?:必|要求|用|需|需要)(?:是|为)?(?:整数|整批|取整)|无需(?:整批|取整)"
)
_DISTINCT = rx(
    r"\b(?:maximize .{0,50} (?:and|while) minimi[zs]|minimize .{0,50} (?:and|while) maximi[zs]|"
    r"dual objectives?|two (?:competing )?objectives?|multi.?objective|efficient frontier|trade.off curve|"
    r"nonlinear|non.linear|diminishing returns|different prices? (?:apply|at)|quantity discounts?|"
    r"discount tiers?|piecewise|travel time between|time.expanded|arrival rates?|distribution of demand|"
    r"expected (?:queue|delay|wait)|waiting time|(?:hard|customer|service|arrival) time windows?|network of (?:nodes|arcs)|"
    r"decision tree|negotiat\w*|expected utility|binding precedence)\b|"
    r"多目标|到达率|平均等候|等待时间|竞争对手|相互博弈|非线性|分段费用|边际收益递减"
)


def audit_only(text):
    """A quoted brief can describe a calculation without requesting one."""
    if not isinstance(text, str) or not 90 <= len(text) <= 40000:
        return False
    q = _QUOTES.sub(lambda m: " " * len(m[0]), text)
    return bool(
        _AUDIT_SCOPE.search(q)
        and _PAYOFF.search(q)
        and _BOUND.search(q)
        and _CONTEXT.search(q)
        and len(_DIGIT.findall(q)) >= 3
        and not (
            _HEADER.search(q)
            or _SEPARATE.search(q)
            or _SUBPROBLEM.search(q)
            or re.search(
                r"(?:then|also|separately) (?:solve|optimi[sz]e|choose|propose)|还要|并求|再计算",
                q,
                re.I,
            )
        )
    )


def _positive(pat, q):
    return next(
        (
            m
            for m in pat.finditer(q)
            if not _NEGATIVE.search(q[max(0, m.start() - 46) : m.start()])
            and not re.match(
                r"\s+(?:are |is )?(?:not (?:required|necessary|allowed|permitted)|optional|only as a comparison|not (?:needed|mandatory))",
                q[m.end() : m.end() + 50],
                re.I,
            )
        ),
        None,
    )


def planning_task(text):
    """Check joint decision structure before using generic resource clues."""
    if not isinstance(text, str) or not 48 <= len(text) <= 40000 or _HEADER.search(text):
        return None
    q = _QUOTES.sub(lambda m: " " * len(m[0]), text)
    if any(
        pattern.search(q) for pattern in (_FROZEN, _AUDIT_SCOPE, _SUBPROBLEM, _NO_REORDER, _SEPARATE)
    ):
        return None
    from planning_structure import diagnose, outside_scope

    if outside_scope(q):
        return None
    return diagnose(q, len(_DIGIT.findall(q))) or block_plan(text)


def block_plan(text):
    """Find an additive multi-activity plan; a separate audit is never solved as a new problem."""
    if not isinstance(text, str) or len(text) > 40000 or len(text) < 290 or _HEADER.search(text):
        return None
    q = _QUOTES.sub(lambda m: " " * len(m[0]), text)
    if (
        _FROZEN.search(q)
        or _AUDIT_SCOPE.search(q)
        or _DISTINCT.search(q)
        or _SUBPROBLEM.search(q)
        or _ALT.search(q)
        or _NO_REORDER.search(q)
        or _NONLINEAR.search(q)
        or (
            _DEPENDENT.search(q)
            and re.search(
                r"concentration|sulfur|purity|mixture quality|成分浓度|混合比例|纯度", q, re.I
            )
        )
        or _SEPARATE.search(q)
    ):
        return None
    # Integer data and table labels are not evidence of indivisibility.
    nums = list(_DIGIT.finditer(q))
    cost = _PAYOFF.search(q)
    cases = list(_CONTEXT.finditer(q))
    unit = list(_MARGINAL.finditer(q))
    capacity = list(_BOUND.finditer(q))
    if (
        not cost
        or not cases
        or len(nums) < 8
        or len(unit) < 2
        or len(capacity) < 2
        or len(list(_GOODS.finditer(q))) < 3
        or not _FRESH.search(q)
    ):
        return None
    acts = (
        _STRICT.search(q)
        or _positive(_WHOLE, q)
        or _positive(_HARD, q)
        or re.search(
            r"\b(?:select at (?:least|most)|choose at (?:least|most)|at most one (?:of|choice)|must (?:also )?(?:hire|open|select)|cannot (?:also |simultaneously )?(?:purchase|activate|select)|at least one of|one among)\b|至少选|至多选",
            q,
            re.I,
        )
    )
    declared = _RELAXED.search(q) or _positive(_FRACTION, q) or _positive(_DOMAIN_LOCK, q)
    fractions = declared or _positive(_ONLY_AMOUNTS, q)
    if acts and fractions and fractions.start() >= acts.start() and fractions.end() <= acts.end():
        fractions = None
    evidence = []
    seen = []
    for key, pattern in [
        ("objective", _PAYOFF),
        ("decision", _FRESH),
        ("context", _CONTEXT),
        ("limit", _BOUND),
        ("unit", _MARGINAL),
        ("resource", _GOODS),
    ]:
        hit = next(
            (v for v in pattern.finditer(q) if all(v.start() >= b or v.end() <= a for a, b in seen)),
            None,
        )
        if hit:
            seen.append(hit.span())
            evidence.append(_span(key, hit))
    if len(evidence) < 5:
        return None
    # A long roster gives a resource interpretation, not a proof of
    # linearity. Without an explicit domain require multiple marginal
    # effects for at least two separately bounded activities.
    marked = sum(1 for m in re.finditer(r"(?m)^\s*(?:[-*•]|[0-9]+[.)]|[A-Z][.)])\s+\S", q))
    if not (
        acts or fractions or len(unit) >= 4 and len(nums) >= 12 and (marked >= 3 or len(capacity) >= 4)
    ):
        return None
    if not acts and (
        re.search(
            r"\b(?:jobs? (?:on|must|require)|staffing requirements|precedence|service time windows?|"
            r"(?:whether to|must|choose to) activate|fixed cost|at most one|choose one|number of (?:trips?|persons?|workers?|staff|vehicles?)|"
            r"assignment problem|route each|vehicles? (?:must|can)|warehouse locations?|order of (?:the )?tasks?)\b|"
            r"启动费用|单次购买|任一项|开几家|各有一辆|车辆路径|至多选择",
            q,
            re.I,
        )
    ):
        return None
    if re.search(r"\btime windows?\b", q, re.I) and re.search(
        r"\b(?:earliest|latest|driver|routes?|sequence|depart|visits?|deadline|delivery times?(?! windows?)|service starts?)\b",
        q,
        re.I,
    ):
        return None
    if not (marked >= 3 or len(nums) >= 20 and len(capacity) >= 4 or acts and fractions):
        return None
    domain = acts or fractions or unit[-1]
    if not any(domain.start() < b and a < domain.end() for a, b in seen):
        evidence.append(_span("domain", domain))
    cand = "opt-milp" if acts else "opt-lp"
    return dict(
        card_id=cand,
        reason=(
            "bounded_mix_integer"
            if acts
            else "bounded_mix_fractional" if fractions else "bounded_mix_review"
        ),
        domain=_span("domain", domain),
        fragments=sorted(evidence, key=lambda x: x["start"]),
        check=_CHECKS[cand],
        ambiguous=not acts
        and not declared
        and not (fractions and re.search("fraction|divisible|decimal|小数|分割", fractions[0], re.I)),
        explicit_lp=bool(_EXPLICIT_LP.search(q)),
        table=None,
        quantities=len(nums),
        rate_mentions=len(unit),
        constraint_mentions=len(capacity),
        basis="bounded_activity_list",
        precedence="provisional",
        check_signs=True,
        integrality_evidence=_span("whole_or_binary", acts) if acts else None,
        divisible_evidence=_span("measured", fractions) if fractions else None,
    )


_SEPARATE = rx(
    r"(?:^|\n)\s*(?:\d+[.)、]|[A-Z][.)])\s*(?:please )?(?:determine|find|calculate|minimi[zs]e|maximi[zs]e|"
    r"predict|review|evaluate|choose|decide|establish|formulate|给出|计算|选择|求解|确定|请)\b"
)


def _pick(text):
    """Collect at most one conditional optimization family with auditable spans."""
    if (
        not isinstance(text, str)
        or len(text) > 40000
        or _HEADER.search(text)
        or len(
            re.findall(
                r"(?:^|\n)\s*(?:[1-9]\d*[.)、]|[A-D][.)])\s*(?:estimate|determine|choose|find|decide|"
                r"calculate|select|design|minimize|maximize|请|求|计算|选择|决定|给出)",
                text,
                re.I,
            )
        )
        > 1
    ):
        return None
    q = _QUOTES.sub(lambda m: " " * len(m[0]), text)
    if (
        _STOP.search(q)
        or _ALT.search(q)
        or _SUBPROBLEM.search(q)
        or _NO_REORDER.search(q)
        or _FROZEN.search(q)
        or _AUDIT_SCOPE.search(q)
        or _SEPARATE.search(q)
    ):
        return None
    form = _FORM.search(q)
    goal = _GOAL.search(q) or re.search(
        r"\b(?:production|manufacturing|allocation) plan\b(?=.{0,50}(?:[.?]|$))|最优产量", q, re.I
    )
    ask = _ASK.search(q)
    limit = _LIMIT.search(q)
    staff_choice = rx(r"(?:how many|whether|should .{0,30}hire|需要多少|是否雇)").search(q)
    if (
        not (goal or form)
        and staff_choice
        and re.search(
            r"\b(?:staff|crew|hire|workforce|employ\w*|shifts?|labor)\b|人员|班次|雇用", q, re.I
        )
        and re.search(
            r"\b(?:salary|hourly|wages?|per hour|/hour|fees?|payment|costs?)\b|时薪|工资", q, re.I
        )
    ):
        form = staff_choice
    if not (goal or form) or not (
        ask or goal and re.search(r"\b(?:maximize|minimize|maximise|minimise)\b|最大化|最小化", q, re.I)
    ):
        return None
    # One request may include an inline data table. Separate, numbered
    # questions and broad topical words must never complete each other.
    nums = len(_DIGIT.findall(q))
    table = _STRUCTURED.search(q)
    if (
        nums < 3
        and not table
        and not (
            goal
            and re.search(r"minimum number|choose.{0,30}options|最少数量|数目最少", q, re.I)
            and nums
        )
    ):
        return None
    rate = _RATE.search(q) or re.search(
        r"\b(?:width|length|price|duration|initial|quantity|per hour|cut\w*|selections?|categories|cho(?:ose|sen)|courses?)\b|长度|宽度|时长",
        q,
        re.I,
    )
    if not (rate and limit or form and (limit or rate) or table and goal and rate):
        return None
    if (
        goal is None
        and not staff_choice
        and not re.search(r"\b(?:model|program\w*|formulate|objective)\b|建模|规划|模型", q, re.I)
    ):
        return None
    evidence = []
    seen = []

    def mark(key, m):
        if m and not any(m.start() < b and a < m.end() for a, b in seen):
            evidence.append(_span(key, m))
            seen.append(m.span())
            return True
        return False

    mark("objective", goal or form)
    mark("formulation", form)
    for key, expression in [("limit", _LIMIT), ("unit_cost_or_resource", _RATE), ("decision", _ASK)]:
        for m in expression.finditer(q):
            if mark(key, m):
                break
    if len(evidence) < 3:
        return None
    integer = _STRICT.search(q) or _positive(_INTEGER, q) or _positive(_LIMITED, q)
    fractional = _RELAXED.search(q) or _positive(_FRACTION, q) or _positive(_DOMAIN_LOCK, q)
    logic = next(
        (
            z
            for z in _LOGIC.finditer(q)
            if not re.search(
                r"(?:no|without|neither|excluding|ignore|not including)\s+(?:an? |any |the )?$|无|没有|不含",
                q[max(0, z.start() - 26) : z.start()],
                re.I,
            )
        ),
        None,
    )
    amount = _DIVISIBLE.search(q)
    items = _COUNTABLE.search(q)
    production = _PARTS.search(q)
    count_request = _DISCRETE_REQUEST.search(q)
    forced_lp = _EXPLICIT_LP.search(q)
    # Measured quantities and discrete resources often occur in the
    # same paragraph. Tie the declared domain to the decision, not a
    # fixed amount of labor or the noun "unit" in a table heading.
    integral_action = re.search(
        r"\b(?:per truck|each truck|truck trips?|number of (?:different |chain |completed |new |active |full.time )?"
        r"(?:staff|employees?|drivers?|stores?|centers?|sites?|people|salespeople|workers?|people|shops?|"
        r"units|items|products?|orders?|vehicles?|machines?|containers?|shifts?|courses?|waiters?|crew|nurses?|jobs?|trucks?)|"
        r"(?:each|one) (?:piece|individual|raw bar)|(?:whole|integer) .{0,10}batches|"
        r"orders? of (?:exactly |at least )?\d+|choose .{0,25}members|divide .{0,25}(?:items|pieces)|"
        r"(?:each|per) (?:batch|trip|furnace)|indivisible|hire (?:and |or )?(?:fire|lay off)|"
        r"fixed fee|flat fee|cars? (?:are )?(?:parked|assigned)|park(?:ing)? on (?:both|either)|unassigned|"
        r"total number of (?:people|students|courses|employees)|whole.{0,9}(?:items|orders))\b|每车|车次|最多.{0,4}批|整件|不可拆|启用费|单次启动",
        q,
        re.I,
    )
    measured_action = re.search(
        r"\b(?:how (?:many|much) .{0,20}(?:acres?|grams?|kg|hectares?|money|hours?|ton\w*|liters?|gallons?|funds?)|"
        r"how much (?:should|to|of|is|can)|(?:buy|purchase\w*) and (?:sell|sold)|"
        r"purchas\w+ and (?:sales?|selling)|(?:quantity|amount|volume) .{0,25}(?:invest|purchas|ship|allocat)|"
        r"(?:continuous|divisible|fractional) .{0,15}(?:decision|allocation|amount|production)|"
        r"purchase and sale|spliced|(?:financ\w*|investment) (?:plan|opportunit\w*|options?))\b|"
        r"多少(?:亩|升|千克|公斤|吨)|各投入多少资金|购买量与销售量",
        q,
        re.I,
    )
    units_only = re.search(
        r"\b(?:weight|kilograms?|kg|hectares?|liquids?|tons?|meters?|"
        r"metres?|barrels?|gallons?|litres?|liters?|overtime hours?|money|capital)\b|"
        r"原料量|吨|公斤|时长|总工时|流体|每升|每千克|资金量",
        q,
        re.I,
    )
    ambiguity = False
    candidates = []
    from planning_structure import outside_scope

    if outside_scope(q):
        return None
    if _DEPENDENT.search(q) and (integer or logic):
        return None
    if _DISTINCT.search(q) and not (_DEPENDENT.search(q) and _BLEND.search(q)):
        return None
    if (
        _DEPENDENT.search(q)
        and _BLEND.search(q)
        and not integer
        and not logic
        and re.search(
            r"\b(?:unknown|depends? on|variable|endogenous|nonlinear|bilinear|product of|decision variables?|(?:then|further) (?:the )?mixed|split (?:into|between))\b|未知|待求|变量|相乘",
            q,
            re.I,
        )
    ):
        candidates = [("opt-nlp", _DEPENDENT.search(q), "unknown_mixture_quality")]
    elif _NONLINEAR.search(q):
        return None
    elif integer or logic:
        candidates = [("opt-milp", integer or logic, "integer_or_activation")]
    elif re.search(
        r"\bjob assignment|one worker per|one to each|one.to.one|每人一项|一一指派", q, re.I
    ) and re.search(r"\b(?:each (?:worker|task)|at most one|distinct worker)\b|每人|至多一次", q, re.I):
        candidates = [("disc-matching", count_request or items, "exclusive_assignment")]
    elif fractional:
        candidates = [("opt-lp", fractional, "fractional_units")]
    elif items and re.search(
        r"\b(?:inherit\w*|two parts|distribution of (?:items|objects)|"
        r"whole orders|number of .{0,12}(?:workers|employees)|train(?:ing)? .{0,10}(?:employee|worker)|"
        r"layoffs?|trainees?|trainers?|every job|one.to.one|sales volume \((?:pieces?|items?)|"
        r"cargo trips?|set.up cost|each person|unassigned|number .{0,15}hired)\b|分成两组|每人仅|一次只能|在岗人数",
        q,
        re.I,
    ):
        candidates = [("opt-milp", items, "discrete_activity")]
        ambiguity = True
    elif integral_action and (count_request or items or form or _SHIP.search(q)):
        candidates = [("opt-milp", integral_action, "whole_or_indivisible_operation")]
        ambiguity = True
    elif measured_action:
        candidates = [("opt-lp", measured_action, "measured_decision")]
        ambiguity = True
    elif forced_lp and not (
        items
        and re.search(r"\b(?:employees|workers starting|shifts?|drivers|staff|assign\w*)\b", q, re.I)
    ):
        candidates = [("opt-lp", forced_lp, "linear_form_requested")]
    elif (
        items
        and count_request
        and not (
            units_only
            and re.search(
                r"\b(?:kilograms?|kg|met(?:er|re)s?|tons?|hectares?|barrels?|liters?|acres?)\b", q, re.I
            )
            and not re.search(
                r"\b(?:hire|number of .{0,22}(?:trips?|items?|staff|workers?|heads?|vehicles?)|"
                r"cost per (?:car|truck)|route|discrete|choose|specific|only one)\b",
                q,
                re.I,
            )
        )
    ):
        candidates = [("opt-milp", items, "count_or_assignment")]
        ambiguity = True
    elif re.search(
        r"\b(?:price|cost)\w*.{0,42}\b(?:above|exceeding|beyond|tier|discount)|"
        r"\b(?:tiered|incremental|declining) (?:cost|price)|阶梯价|分段费用",
        q,
        re.I,
    ):
        candidates = [("opt-milp", _RATE.search(q), "piecewise_cost_check")]
        ambiguity = True
    elif (
        production
        and re.search(
            r"\b(?:single unit|each unit of product|number of units|pieces? of (?:raw|each)|"
            r"each unit produced)\b",
            q,
            re.I,
        )
        and not re.search(
            r"per (?:kilo\w*|gram|liter|litre|tonne|ton|pound|thousand)|liquid|completely divisible|"
            r"(?:milk|fuel|grain|cash|money) (?:supply|flow|available)",
            q,
            re.I,
        )
    ):
        candidates = [("opt-milp", production, "unit_count_review")]
        ambiguity = True
    elif amount and not (amount[0].lower() == "production hours" and production and count_request):
        candidates = [("opt-lp", amount, "measured_amount")]
        ambiguity = True
    elif (
        _NETWORK.search(q)
        and _SHIP.search(q)
        and re.search(r"\b(?:demand|suppl\w*|shipped|tons?|tonnes?)\b|供应|吨|需求", q, re.I)
    ):
        candidates = [("disc-mincost-flow", _SHIP.search(q), "supply_and_demand")]
    elif production and (
        count_request
        or re.search(
            r"\b(?:units? (?:made|produced|manufactured)|"
            r"assembly|items?|pieces?|units? of (?:product|type)|# of|batches?)\b|件数|批数",
            q,
            re.I,
        )
    ):
        candidates = [("opt-milp", production, "possible_indivisibility")]
        ambiguity = True
    elif rate and (form or table or nums >= 5):
        candidates = [("opt-lp", rate, "check_divisibility")]
        ambiguity = True
    if not candidates:
        return None
    cid, unit, reason = candidates[0]
    if not unit:
        return None
    # Preserve a separate role for the same span if the unit is also a cost or limit.
    domain = _span("domain", unit)
    mark("domain", unit)
    return dict(
        card_id=cid,
        reason=reason,
        domain=domain,
        quantities=nums,
        table=_span("table", table) if table else None,
        fragments=sorted(evidence, key=lambda e: e["start"]),
        check=_CHECKS[cid],
        ambiguous=ambiguity,
        explicit_lp=bool(forced_lp),
        precedence="provisional",
    )


def locator(inventory, negatives):
    denied = {x["clause"] for x in negatives}
    options = []
    for i, c in enumerate(inventory["clauses"]):
        s = _QUOTES.sub(lambda m: " " * len(m[0]), c["text"])
        if c["id"] in denied or _STOP.search(s) or _SUBPROBLEM.search(s) or re.match(r"^\s*[|\\]", s):
            continue
        focus = _GOAL.search(s) or _FORM.search(s)
        if not focus:
            continue
        action = re.search(
            r"\b(?:how (?:many|much|can|should|to)|determine|find|formulate|establish|"
            r"choose|need\w* to decide|what is|develop|maximi[sz]e|minimi[sz]e|select|aim to|objective)\b|"
            r"如何|多少|请|求出|选择|确定|最大化|最小化|制定|求解|安排",
            s,
            re.I,
        )
        if not action:
            continue
        options.append(
            ((int("?" in s or "？" in s), int(_GOAL.search(s) is not None), i), c, action[0])
        )
    return max(options)[1:] if options else None


def _incidental(key, item, text):
    if key == "stat-distribution-families" and item.casefold() in {"gamma", "beta"}:
        return not re.search(
            r"(?:gamma|beta) (?:function|law|prior|distribution)|probability distribution|random variable|density function|variance|分布",
            text,
            re.I,
        )
    # Letters, words and acronyms can denote an activity, not a method.
    if key in ("stat-spatial-lag", "ctrl-pid") and item.casefold() in ("pi", "sar"):
        return not re.search(
            r"controller|proportional|gain tuning|spatial (?:lag|regression)|autocorrelation|radar|控制律|空间回归|调参",
            text,
            re.I,
        )
    if key == "sim-merge-queue" and item.casefold() == "receiving capacity":
        return not re.search(
            r"\b(?:merge|merging|queue|priority rule|arrival rate|spillback)\b|回堵|排队", text, re.I
        )
    return False


def propose(row, text, cards, facts, table, make_card, allocation=None):
    if (
        row["kind"] != "unspecified"
        or row["work_review"] not in {"MANUAL_REVIEW", "CANDIDATES"}
        or row["communication_output"]
        or row["forecast_review"] == "INSUFFICIENT"
        or facts
        or row["declared_facts"]
        or not isinstance(text, str)
        or row["output_types"]
        or row["dependencies"]
        or row["excluded_methods"]
        or row["knowledge_gaps"]
        or row["physical_baselines"]
        or row["split_review"]
        or row["structure"]
        or any(r.get("upstream_task") for r in row["routes"])
    ):
        return
    block = allocation or planning_task(text)
    specific = bool(block and block["basis"] == "planning_structure")
    if any(
        k
        not in {
            "opt-lp",
            "opt-milp",
            "opt-miqp",
            "opt-qp",
            "opt-nlp",
            "opt-stochastic",
            "opt-multiobjective",
        }
        and not (block and _incidental(k, item, text))
        for k, item in row["mentions"].items()
    ):
        return
    pick = block or _pick(text)
    if not pick:
        return
    cid = pick["card_id"]
    rejections = {
        v["card_id"] for r in row["routes"] for v in r["candidates"] if v["disposition"] == "REJECTED"
    }
    if cid in rejections or (not specific and rejections):
        return
    if any(
        k != cid and k not in {"opt-lp", "opt-milp"} and not _incidental(k, v, text)
        for k, v in row["mentions"].items()
    ):
        return
    current = row["comparison_order"]
    lead = current[0] if current else {}
    previous = lead.get("card_id")
    if (
        cid not in cards
        or cid in row.get("operation_conflicts", {})
        or cid in row.get("target_conflicts", {})
    ):
        return
    if (
        block
        and not specific
        and (
            previous
            in {
                "mech-contact-envelope",
                "opt-sphere-cover",
                "sim-corridor-flow",
                "opt-protected-slots",
                "opt-recourse-menu",
                "opt-scenario-cvar",
                "opt-robust",
                "opt-reservation-menu",
                "opt-minimax-regret",
                "opt-qp",
                "ctrl-lqr-discrete",
                "disc-ordered-schedule",
                "sim-mdp",
                "disc-mst",
                "disc-matching",
                "disc-dijkstra",
                "disc-dp",
                "opt-packing-witness",
                "opt-stochastic",
                "sim-finite-source",
            }
            or previous
            and (
                previous.startswith("ctrl-")
                or previous.startswith("inverse-")
                and re.search(r"identifia|parameter|uniquely|estimate the|反问题|识别|估计", text, re.I)
            )
        )
    ):
        return
    if (
        block
        and previous
        and previous.startswith("game-")
        and re.search(
            r"\b(?:compete|price response|payoff matrix|strategic|best responses?|responses? to (?:prices?|a rival|our action)|follower|competitor|opponent)\b|响应对方|竞价",
            text,
            re.I,
        )
    ):
        return
    if (
        block
        and previous == "disc-knapsack"
        and not specific
        and (
            not block.get("divisible_evidence")
            or re.search(
                r"knapsack|binary items?|take it or leave|each item at most once|背包|每件物品|最多选一次",
                text,
                re.I,
            )
        )
    ):
        return
    if (
        specific
        and previous
        and previous != cid
        and previous
        in {
            "mech-contact-envelope",
            "opt-sphere-cover",
            "sim-corridor-flow",
            "opt-scenario-cvar",
            "ctrl-lqr-discrete",
            "opt-protected-slots",
            "opt-packing-witness",
            "opt-minimax-regret",
        }
    ):
        return
    if (
        specific
        and previous == "opt-reservation-menu"
        and re.search(
            r"\b(?:reservations?|no.shows?|bookings?|cancellations?|overbooking|walk.ins?|booked)\b|预订|超售|爽约|预约",
            text,
            re.I,
        )
    ):
        return
    if previous and previous != cid and not block:
        if (
            previous in ("opt-lp", "opt-milp")
            and any(
                x.get("support", {}).get("scope") == "conjunction" and x["card_id"] == previous
                for x in row.get("math_evidence", [])
            )
            and pick["ambiguous"]
        ):
            return
        if previous == "opt-single-period" and not re.search(
            r"\b(?:splic\w+|cutting patterns?|production plan|activat\w*|fixed (?:cost|charg\w*|setup)|equipment)\b|下料|启用",
            text,
            re.I,
        ):
            return
        if previous == "disc-time-expanded-flow" and not pick["table"] and not pick["explicit_lp"]:
            return
        if (
            previous == "opt-milp"
            and cid == "opt-lp"
            and pick["ambiguous"]
            and pick["reason"] != "measured_decision"
            and not _FRACTION.search(text)
        ):
            return
        if (
            previous == "game-stackelberg"
            and pick["explicit_lp"]
            and not re.search(
                r"follower|leader.s|strategic|best (?:reply|response)|跟随|策略|最佳反应", text, re.I
            )
        ):
            exceptional = True
        else:
            exceptional = False
        if not exceptional and (
            previous in _PROTECTED or previous.startswith(("game-", "ctrl-", "inverse-"))
        ):
            # A generic family must never replace a supported specialized relation
            # just because a question is long or contains numerical limits.
            direct = [x for x in row.get("math_evidence", []) if x["card_id"] == previous]
            if direct or previous in _PROTECTED - {"opt-stochastic", "opt-multiobjective"}:
                return
        if previous not in {
            "opt-lp",
            "opt-milp",
            "disc-flow",
            "disc-mincost-flow",
            "disc-time-expanded-flow",
            "opt-multiobjective",
            "opt-single-period",
            "sim-fluid-wait",
            "mech-linear-compartments",
            "stat-panel-fixed-effects",
            "ml-decision-tree",
            "eval-dea",
            "game-stackelberg",
            "opt-stochastic",
            "ts-naive",
            "ts-seasonal-naive",
            "ts-path-forecast",
        }:
            return
        if (
            len(text) < 350
            and cid != "opt-nlp"
            and not pick["table"]
            and not pick["explicit_lp"]
            and not _INTEGER.search(text)
            and pick["reason"] != "fractional_units"
        ):
            return
        if (
            previous == "disc-mincost-flow"
            and cid not in ("opt-milp", "opt-nlp")
            and (pick["reason"] != "fractional_units" or _SHIP.search(text))
            and not re.search(
                r"\b(?:inventory|periods?|quarters?|opening stock|carry over|production costs?)\b|库存|逐期|结转",
                text,
                re.I,
            )
        ):
            return
    # Numeric background alone is not a reason to nominate a family.
    if (
        not specific
        and cid != "opt-nlp"
        and not pick["table"]
        and not pick["explicit_lp"]
        and not _INTEGER.search(text)
        and pick["reason"] != "fractional_units"
        and len(text) < 245
        and not re.search(r"\b(?:per unit|subject to|divisible)\b|每件|每吨|可分割|每单位", text, re.I)
    ):
        return
    req = list(_CONTRACTS[cid])
    note = pick["check"]
    if block:
        note += " 每项资源与收益分别核对正负号、用量上限和不等号方向。缺系数须核对原文是否明示其为零。"
    if pick["ambiguous"]:
        note += " 原文未充分限定变量域，另算连续放松或最小离散单位，看决策是否改变。"
    if cid == "opt-milp" and pick["explicit_lp"]:
        note += " 题面同时要求线性规划。保留线性表达，核实是否允许分数。若只求松弛则另列连续解。"
    cand = next((x for x in current if x["card_id"] == cid), None)
    refs = [c for group in row["routes"] for c in group["candidates"] if c["card_id"] == cid]
    if (
        any(x["role"] in ("relaxation", "contrast", "support_only", "diagnostic") for x in refs)
        and not cand
    ):
        return
    if not cand:
        method = make_card(cards[cid], req, facts, "candidate", table["facts"])
        if method["failed"] or method["role"] != "candidate":
            return
        method["disposition"] = "CONDITIONAL"
        method["limited_to"] = "resource_domain"
        method["missing"].append(note)
        topic = "resource-domain-" + cid
        row["routes"].append(
            dict(
                topic=topic,
                patterns=[],
                matched=[s["text"] for s in pick["fragments"]],
                output_types=[],
                upstream_task=None,
                baseline=cards[cid]["baseline"],
                candidates=[method],
                first_check=pick["check"],
                fallback=(
                    " ".join(cards[cid]["fallback"])
                    if isinstance(cards[cid]["fallback"], list)
                    else cards[cid]["fallback"]
                ),
            )
        )
        cand = dict(method, topic=topic)
    else:
        for item in [cand] + [r for r in refs if r["role"] == cand["role"]]:
            item["missing"] = list(item["missing"])
            for v in [table["facts"][q] for q in req] + [note]:
                if v not in item["missing"]:
                    item["missing"].append(v)
            item["disposition"] = "CONDITIONAL"
            item["limited_to"] = "resource_domain"
    row["resource_review"] = dict(pick, conditions=req, previous_first=previous)
    if row["resource_review"]["ambiguous"] and cid in ("opt-lp", "opt-milp"):
        row["resource_review"][
            "decision_domain_check"
        ] = "锁定整数指标与单位。仅在业务允许拆分时才能用连续解。列出连续放松界与整数可行值之间的差。"
    if row["forecast_mode"] in ("mechanism", "time_series") and not re.search(
        r"\b(?:predict|model the evolution|forecast the|dynamic equation)\b|预测未来|机理推演",
        text,
        re.I,
    ):
        row["resource_review"]["prior_mode"] = row["forecast_mode"]
        row["forecast_mode"] = "none"
        row["mode_basis"] = dict(
            rule="resource_decision",
            anchor=pick["domain"]["text"],
            check="先核计划量和已知系数。未来一期的决策不自动成为时间序列预报。",
        )
    row["comparison_order"] = [cand] + [v for v in current if v["card_id"] != cid]
    row["work_review"] = "CANDIDATES"
    row["gaps"] = [
        s for s in row["gaps"] if "未匹配到结构化路线" not in s and "未匹配到模型路线" not in s
    ]
    row["gaps"].append(note)
