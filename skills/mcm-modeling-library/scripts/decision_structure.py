"""Locate one discrete decision in a data-rich planning brief.

Only a mathematical formulation and a falsifying test are proposed. No
reference answers, output schemas or input file names are used as votes.
The same operation can have other formulations. All new candidates are
conditional, even when they replace a broader planning suggestion.
"""

from hashlib import sha256
from pathlib import Path
import re

SOURCE = Path(__file__).resolve()
DIGEST = sha256(SOURCE.read_bytes()).hexdigest()
ENABLED = True

# The local objective is separate from the decision and relation clauses.
_GOAL = re.compile(
    r"\b(?:maximi[zs]\w*|minimi[zs]\w*|largest|biggest|smallest|least|lowest|highest|shortest|"
    r"fewest|fewer|maximum|minimum|higher|bigger|smaller|greatest total|total (?:variety|diversity)|broadest|earliest|lower|how (?:small|short|little|few|low)|keep .{0,24}down|as (?:many|few|much|little|short|small|low|high|large|early|quickly|fast)|"
    r"better|best|optimal|goals?|objectives?|aim\w*|reduce|as possible|"
    r"sooner|cheaper|less total|preferable|compar\w* (?:two |different )?(?:choices|plans|options)|"
    r"the most\b|(?:the|a) (?:larger|smaller) (?:the|total)|most (?:different|unique|distinct)|"
    r"(?:plan\w*|choices?|results?|decisions?) (?:are |is )?(?:judged|measured|ranked)|"
    r"how quickly|quickly|wraps? up|as big as|fewer than|最大化|最小化|greatest|save (?:on|as)|"
    r"the most (?:value|valuable|benefit|total|reward|points?|profit|money)|"
    r"(?:objective|scoring|score|criterion|metric|target) (?:is|was) .{0,30}total|"
    r"as (?:valuable|large|useful|short|profitable|fast) as possible|done first|"
    r"total .{0,25}as (?:short|small|low) as|use .{0,20}as possible|"
    r"keeps? .{0,35}(?:low|small|short|down)|trims? .{0,12}total|widest|how big|as few|way to judge|how early|minimal|"
    r"what matters most|(?:the|a) (?:clearer|good|ideal|winning|perfect) (?:plan|solution|choice)|"
    r"overall (?:perceived )?(?:effectiveness|value|score|cost) (?:equals|is)|"
    r"compare (?:two )?(?:runs|plans|solutions)|scored by|the way to (?:rate|judge)|quality|prefer\w*|cheapest|improv\w*|as (?:little|much) as)\b|"
    r"最少|最多|最大|最小|最低|最高|最便宜|尽量|目标|最短|尽可能|最优",
    re.I,
)
_DECISION = re.compile(
    r"\b(?:select\w*|choos\w*|chose\w*|pick\w*|decid\w*|decision|ordering|assign\w*|each|place|"
    r"order\w*|allocat\w*|schedule\w*|plan\w*|install\w*|which|arrang\w*|determine|every|"
    r"split|partitio\w*|open|place\w*|locate|arrange|order|line up|route\w*|dispatch|choose|distribut\w*|put|pack\w*|visit\w*)\b|"
    r"选择|挑选|确定|安排|是否|分配|指定|选出|每个|每件|顺序|启用|分派|站点|布局|选取",
    re.I,
)
_REFUSAL = re.compile(
    r"\b(?:no (?:new|further) (?:model|calculations?|solution|plan)|do not (?:use|solve|optimi[sz]e|"
    r"recompute|propose|assign|select|calculate|recommend|model)|without (?:solving|optimizing|recalculating)|"
    r"only (?:review|verify|check|audit|translate|reformat|rewrite|explain|summari[sz]e|edit)|"
    r"reword|translate|proofread|transcribe|cite (?:this|the) (?:work|article)|quote (?:the|this)|correct the wording|"
    r"existing (?:plan|allocation|solution|schedule|answer)|already (?:solved|chosen|decided)|"
    r"(?:verify|evaluate|inspect|check|audit|review) (?:the |this |our )?(?:given|submitted|reported|"
    r"proposed|previous|attached) (?:proof|solution|plan|assignment|order|schedule|answer|value)|"
    r"provided solution|verify whether|why does|where does|is (?:this|the) .{0,18}(?:feasible|valid)|"
    r"(?:write|prepare|draft|produce|create) (?:our |the |an? )?(?:short |public |one.page )?"
    r"(?:memo|letter|report|article|summary|brief|caption|email)|"
    r"for (?:illustration|comparison) only|no need to (?:solve|find|optimi[sz]e)|"
    r"only continuous|continuous relaxation|ignore .{0,12}integer|linear relaxation|"
    r"chance constraints?|variance bound|time series|fit (?:a|the) (?:distribution|regression)|"
    r"random demand|expected regret|stochastic|uncertain scenarios?|scenarios with probabilities|worst.case uncertainty)\b|"
    r"只复核|只润色|仅整理|不要建模|不得使用|无需计算|禁用|请翻译|改写|已有方案|连续松弛|只检查|"
    r"不要求求解|已定方案|给定方案|估计参数|概率分布|随机需求|情景概率|机会约束|不确定集合|鲁棒优化",
    re.I,
)
_RECORD = re.compile(
    r"\b(?:[A-Z]{1,3}\d+|[A-Z]|\d+)\b|[0-9]{1,9}(?:\.[0-9]+)?|"
    r"对象|候选|单元|顶点|路线|编号|工序|物品|工时"
)
# Preserve evidence that a table of *records* exists without voting on
# its keys or strings. A quoted word in running prose is never a record.
_ROW_VALUE = re.compile(r'(?m)^[ \t]*(?:"[^"\n]{1,80}"\s*:\s*)?"([A-Za-z]{0,4}\d{1,6}|[A-Z])"\s*,?[ \t]*$')
_QUOTED = re.compile(r'"[^"\n]{1,1800}"|[“‘「『][^”’」』\n]{1,1800}[”’」』]')
_SPLIT = re.compile(
    r"\f|(?:^|\n)\s*(?:problem|section|subtask|question|part|requirement|task)\s+(?:\d+|[A-Z])\s*[:.)]|"
    r"(?:^|\n)\s*(?:第.{1,4}问|问题[一二三四五六七八九十\d]+)|"
    r"(?:^|\n)\s*(?:\d+[.)、]|[A-Z][.）])\s*(?:determine|find|give|decide|derive|calculate|求|问|计算|证明)\b",
    re.I,
)
_NEGATIVE = re.compile(
    r"(?:\b(?:no|without|never|not using|ignore|excluding|instead of)\s+|"
    r"无需|不按|不考虑|忽略|不要|禁止|不必|不再|不用)$",
    re.I,
)


def _rule(name, method, formulation, verify, *groups):
    return name, method, formulation, verify, tuple(re.compile(x, re.I) for x in groups)


# Compact equations and independent counterchecks accompany every result.
# Several structures share an integer family but have incompatible domains.
_RULES = (
    _rule(
        "pair_route",
        "opt-miqp",
        "弧选择 xₑ∈{0,1}，最小化 Σ cₑxₑ + Σ wₑₖxₑxₖ。按有向端点写流平衡与去环条件。",
        "把一条路径中不相邻但会相互作用的两段分开，检查费用是否改变。核端点、连通、重复、负环与成对费用的计数。",
        r"arcs?|edges?|links?|segments?|steps?|blocks?|streets?|sections?|legs?|flights?|hops?|topics?|nodes?|路段|弧段|有向边",
        r"directed|one.way|path|from .{0,18}to|chain|route|straight sequence|有向|起点|路径|连通",
        r"interact\w*|together|joint|pair\w*|combined|combinations? of|相互作用|成对|同时选择|两段都",
        r"penalt\w*|costs?|delays?|time|charge|overhead|expense|price|费用|代价|额外|惩罚",
    ),
    _rule(
        "pair_assignment",
        "opt-miqp",
        "位置指派 xᵢₐ 满足行列各等于 1。按位置间成本和对象间流量最小化 Σ fᵢⱼdₐᵦ xᵢₐxⱼᵦ。",
        "交换两个位置后按有向项重新计价。确认是否已把对称两项各计一次，核对矩阵的对象顺序。",
        r"distances?|apart|separations?|travel|距离|相距",
        r"flow|frequenc\w*|times|often|operations|interact\w*|traffic|joint|exchang\w*|together|关系强度|频次|流量|往来",
        r"multipli\w*|multiply|product of|times the|pair\w*|multiplied|两两|相乘|乘积",
        r"position\w*|layout\w*|assign\w*|placement\w*|placed|mapping|each .{0,17}exactly one|one .{0,20}per|one.to.one|no repeats?|no empty|位置|指派|布局|一一对应",
    ),
    _rule(
        "pair_payoff",
        "opt-miqp",
        "选取 xᵢ∈{0,1}，目标为单项价值加被同时选中对的交互收益。每项资源各写一条容量式。",
        "列出只选甲、只选乙与二者都选的收益。共现奖励或惩罚不可被分摊后自动计入单项。",
        r"bonus\w*|synerg\w*|pairing|extra|amplif\w*|boost\w*|complement\w*|additional payoff|interact\w*|奖励|搭配|额外|协同",
        r"both|pair\w*|together|joint|simultaneous|each other|两件|同时|成对|一起",
        r"capacit\w*|limit|weight|budget|time slot|allotted|window|fit\w*|room|maximum|exceed\w*|under|重量|容量|预算|时长|限额",
        r"value|benefit|profit|gain|base|individual|total|brings?|pays?|收益|价值|得分|总分",
    ),
    _rule(
        "shared_partition",
        "opt-miqp",
        "二分变量 xᵢ∈{0,1}。越过两侧的边 (i,j) 贡献 wᵢⱼ(xᵢ+xⱼ−2xᵢxⱼ)，求和最大。",
        "两端同组时应贡献零。交换两边再算，按原边计一次，孤点或未给出的边不得凭空加分。",
        r"pair\w*|edges?|links?|connections?|connected|relationships?|relations?|lines?|关系|配对|连边|边数",
        r"opposite|separat\w*|apart|across|bridg\w*|running between|cross\w*|on different|from one .{0,12}to the other|different (?:groups?|sides?|teams?|sets?|rooms?)|split|separate|分开|切分|相反|跨组|不同组",
        r"\btwo\b|either|one .{0,24}other|one .{0,9}or|exactly one|both sides|两组|两侧|二分|两边",
        r"many|more|number|count|how well|maximi\w*|number of|most|越多|尽量多|计数|最大",
    ),
    _rule(
        "distance_sum",
        "opt-miqp",
        "定额 Σ xᵢ=k，以 Σᵢ<ⱼ dᵢⱼxᵢxⱼ 衡量集合多样性。选中的每对计一次。",
        "总距离与最小距离不同。给一组两点很近而第三点很远的反例，复核要求的究竟是哪种目标。",
        r"distances?|differenc\w*|how different|unlike|variety|dissimilar\w*|divers\w*|diverg\w*|差异|距离|多样",
        r"pair\w*|between .{0,18}and|mutual|两两|成对|每对",
        r"exactly|fixed.size|distinct|specified number|given number|subset of|恰选|正好|固定个数|选择.{0,5}个",
        r"sum\w*|total|add up|combined|合计|加总|总和",
    ),
    _rule(
        "strip_packing",
        "opt-milp",
        "每件给底角、宽高与允许方向，容器宽度固定。每对至少一条左右或上下分离关系成立，最小化最高上边。",
        "复算每个边界与相交面积，区分接触和重叠。另给面积下界并查长条朝向是否允许改变。",
        r"width|wide|宽度|定宽",
        r"height|tall|top edge|vertical|高度|最高边",
        r"overlap\w*|horizontal|rectangular panels?|rectangle|rectangular|corners?|strip|重叠|矩形|左下角|条带",
    ),
    _rule(
        "labeling",
        "disc-label-span",
        "每点需一个标号，冲突对至少相差一个整数。仅禁止同号时，可将用过的标号连续重排，转为最少颜色。",
        "逐对查同号冲突。多档最小间隔或固定编号会破坏重排，须核实际跨度与色数的区别。",
        r"adjacent|neighbou?r|intersect\w*|scheduled to meet|reference each other|teamed up|partners|teammates|interfer\w*|share a|touch\w*|interact\w*|visible|linked|tied to|border|connect\w*|共边|相邻|邻接|冲突",
        r"distinct|different|unique|palette|number of|不同|互异|种数",
        r"same|must differ|don.t match|colou?rs?|labels?|differen\w* (?:color|colour|code|frequenc)|channels?|badges?|(?:use|look|be|have) different|share (?:the|one)|色彩|同色|相同|同一|相差",
    ),
    _rule(
        "arrival_sum",
        "opt-milp",
        "二元弧变量和到达时间共同决定访问顺序。目标为所有指定点的到达时间之和。",
        "把首段延长一单位，所有受影响的后续到达都要增加。总长度相同的路径仍可能有不同的累计等待。",
        r"arriv\w*|latenc\w*|clock time|moments?|times when|how long .{0,25}reach|reached|time of each|wait(?:ed|ing)?(?: time)?|start times?|到达时刻|到达时间|等待时间",
        r"sum\w*|add(?:ing)? up|add (?:all )?.{0,20}together|combined|overall|total\w*|累计|求和|合计|总和",
        r"visit\w*|stops?|travell?\w*|route\w*|reach\w*|sequence|访问|停靠|走访|行程",
    ),
    _rule(
        "tour",
        "opt-milp",
        "用有向弧与访问指示量。逐点守恒、消除子环，核起终点和车辆。若有时间窗、取送、容量或收益门槛再逐项加条件。",
        "逐条恢复访问序列，列累计时刻、等待、服务、载量与未访问罚值。两条不相连小环也满足局部度数。",
        r"\broutes?\b|\btours?\b|round.trip|single run|drive home|come back|finish back|return home|circuit|\btrips?\b|loop|sequence|vehicles?|travell?\w*|trucks?|vans?|itinerary|driven|路径|路线|路线图|行程|回路|车辆",
        r"visit\w*|stop\w*|leave|come home|drop.off|customer\w*|pickup\w*|depot|delivery|return|start\w*|访问|送达|仓库|起点|回到|取货",
        r"distances?|travel\w*|mileage|miles?|length|cost|penalt\w*|once|single time|one time|return\w*|window\w*|driving time|time limit|里程|距离|费用|一次|时间窗",
    ),
    _rule(
        "tree_design",
        "opt-milp",
        "设启用点 y 和建边 x，非必选点另计。用割或流约束保证每组必连点互达，再核顶点定额和禁环条件。",
        "删除最便宜的一座中转点，按各组重查连通。全体必连、选 k 个点及只连指定子集具有不同下界。",
        r"connect\w*|reach\w*|link\w*|cycles?|\btrees?\b|network|continuous .{0,18}(?:line|route)|tied together|hook up|连通|相连|连接|树|网络",
        r"cost|length|price|distance|total|cheap|费用|总长|价格|距离|成本",
        r"groups?|terminal\w*|linked together|connected by|junctions?|acyclic|exactly|subset|via|option\w*|cluster\w*|intermediate|additional|other|cycles?|loops?|chosen|selected|disconnected|includ\w*|required|可选|分组|指定|无环|中转|连成|恰好",
        r"links?|roads?|network|spans?|bridges?|corridors?|streets?|segments?|paths?|pieces?|routes?|edges?|stations?|connections?|vertices|nodes?|pipes?|wires?|cabl\w*|runs between|连接|线段|路段|顶点|节点|边集",
    ),
    _rule(
        "resource_schedule",
        "opt-milp",
        "活动起点取离散时段，前置任务完成后才能开始。逐时段把同时运行的任务用量加总，与每类可用量比较。",
        "逐时核负荷与资源恢复，另以忽略容量的关键路径作下界。总工时足够不能保证峰值需求可满足。",
        r"resources?|teams?|capacity|equipment|supplies|manpower|limited|available|crews?|资源|人手|总量|上限|设备",
        r"preced\w*|prerequisite\w*|predecess\w*|chained|earlier|before|until|after|follow\w*|dependency|completed|前置|先后|完成后|依赖",
        r"durations?|time units?|running|start\w*|last .{0,22}(?:finish|complet)|开始|运行|工期|完工",
        r"consume\w*|use\w*|usage|require\w*|need\w*|demand|units? of|available|ties? up|occup\w*|限额|使用|用量|占用|需要",
    ),
    _rule(
        "tardiness",
        "opt-milp",
        "作业开始与顺序或分机二选一，完工 Cⱼ 后逾期 Tⱼ≥max(0,Cⱼ−dⱼ)。核最大逾期或按权重求和。",
        "提前完工不应用负逾期抵扣延迟。按释放时间、同机互斥和最终期限逐件重算。",
        r"\bdue\b|promis\w*|deadlines?|tard\w*|\blate\b|(?:expected|requested|appointment|target|quoted) (?:finish )?times?|delayed|serve time|requested|finishes? after|overdue|lateness|overruns?|交期|到期|截止|逾期|迟交",
        r"finis\w*|complet\w*|takes?|durat\w*|process\w*|machine\w*|prep time|one at a time|starts?|jobs?|order|工时|完成|加工|工序",
        r"urgency|important|importance|after|weight\w*|penalt\w*|late\w*|overrun\w*|delay\w*|cost|worst|延误|最迟|超期|代价|惩罚",
    ),
    _rule(
        "workshop",
        "opt-milp",
        "以作业和工序为索引，按设备分配和互斥先后建立开始时间，比较最终完工时刻。",
        "核固定工艺顺序、所有作业是否共用同一排列及是否允许自由次序。查工序完整性和资源占用重叠。",
        r"machin\w*|servers?|stations?|tanks?|agents?|booths?|technicians?|workshops?|shops?|equipment|benches|appliances?|bays?|lifts?|assets?|resources?|desks?|rooms?|instruments?|工位|机器|车间|设备",
        r"operat\w*|steps?|jobs?|stages?|processing|order|sequence|tasks?|services?|工序|步骤|作业|加工",
        r"finish\w*|complet\w*|time units?|fast|starts?|durations?|concurrent|overlap\w*|start times?|时长|耗时|完工|开始|重叠",
    ),
    _rule(
        "siting",
        "opt-milp",
        "用启用 yⱼ 及需求分配 xᵢⱼ，Σⱼxᵢⱼ=1，xᵢⱼ≤yⱼ。核开点费、容量与固定数量。区分总距离与最远距离。",
        "关闭一个候选点，重查所有顾客是否还能服务。对同一配置比较加权总程、最远距离和固定费。",
        r"open\w*|activat\w*|establish|sites?|facilit\w*|leas\w*|keep running|to operate|bring online|put up|turn on|staffed|rented|switch\w* on|locat\w*|depot|stocked|deploy\w*|rental|fees?|startup cost|启用|开设|选址|设施|站点",
        r"assign\w*|attach\w*|link each|go to|for each|to one|connect\w*|serv\w*|handle|closest|send|supply|route\w*|分配|服务|最近|供应",
        r"fees?|cost|distance|travel|charge|capacit\w*|price|furthest|farthest|开办费|成本|费用|距离|容量|最远",
    ),
    _rule(
        "assignment",
        "opt-milp",
        "对每个任务设互斥指派 x，逐方核次数与可用容量。三类对象同步配对时使用三下标，逐维约束边际计数。",
        "逐任务核唯一性，逐资源核耗用。若单位耗时随指派变化，标准一对一指派不足。",
        r"assign\w*|match\w*|send|pair\w*|mapping|one .{0,12}per|go on one|handed to|place .{0,18}into|指派|分派|分配|匹配",
        r"only one|single|exactly once|one .{0,15}each|exactly one|each .{0,18}one|no repeats?|once|every|不重复|每.+一次|恰好|唯一",
        r"cost|price|availability|capacity|time|hours?|spend|charge|fe[e]s?|sum|total|耗时|费用|成本|金额|容量",
    ),
    _rule(
        "permutation",
        "opt-milp",
        "每个对象占一个位置并恰好出现一次。比较成对的前后次序代价，或最小化所有前缀切口的最大跨边数。",
        "交换两个对象，核对变化的全部有序对。切口型目标逐位置计跨界边，不能用平均切口。 ",
        r"\bline\b|\border\w*|permutation|positions?|sequence|arrang\w*|single (?:rail|row)|lineup|顺序|排列|一排|排成|序列",
        r"left|right|before|earlier|cross\w*|later|break between|divid\w*|cut\w*|preced\w*|前面|之前|越过|两侧|左边|先后",
        r"pair\w*|link\w*|connections?|count|worth|score|across|matrix|ties|benefit|reward|largest|relation\w*|collaborat\w*|left side|相连|跨越|关系|收益|得分|奖励|矩阵",
    ),
    _rule(
        "load_packing",
        "opt-milp",
        "每件只能分给一个已启用容器，按容器分别计用量，或用整数切割模式满足需求。目标为最少启用数或最少母材。",
        "从原物料按件复装，分别核需求数量与总长、损耗及余料。合计重量下界不保证有装法。",
        r"capacit\w*|wide|limit|holds?|stock|length|lengths?|thickness|fit|room|容纳|容量|长度|限重|上限",
        r"\bbins?\b|stock|crates?|boxes|loads?|vials?|cuts?|pieces?|sizes?|weigh\w*|pack\w*|count|containers?|once|物品|装入|件|切割|材料|容器",
        r"identical|fewest|as few|number of|minimum|least number|how many|total .{0,14}used|exceed|同规格|最少|几个|总共用",
    ),
    _rule(
        "weighted_selection",
        "disc-knapsack",
        "每件 xᵢ∈{0,1}，单一容量下使独立价值和最大。逐件倒序更新剩余容量，检查不可拆分性。",
        "用一件价值很高却超重的物品核对不可拆分。若有成对收益、多资源或重复选取，改写模型。",
        r"capacity|budget|limit|holds?|\bfit\w*|exceed\w*|allowance|maximum volume|stays? within|overflow\w*|cap\b|容量|预算|限重|上限",
        r"weigh\w*|size|thickness|duration|costs?|length|space|price|volume|occup\w*|units?|bulk|耗时|费用|价值|重量|体积|占用",
        r"value|score|profit|benefit|points?|earn\w*|gain|total|sum of|maximize|得分|收益|价值|总分",
        r"once|whether|subset|which|included|distinct|whole|combination|each|子集|各一次|每件|不可拆|选哪些",
    ),
    _rule(
        "domination",
        "opt-milp",
        "为每个点设选择 xᵢ。要求 xᵢ+Σⱼ∈N(i)xⱼ≥1，最小化总启用数。",
        "加入孤点，它必须自己入选。只覆盖所有边无法保证每个孤点都被服务。",
        r"adjacen\w*|\bneighbou?r\w*|borders?|directly with|next to|beside|connected|touch\w*|directly linked|相邻|邻接|邻居|直接相连",
        r"itself|either|on site|\bit or\b|\bown\b|themselves|one step|direct neighbou?r|\bself\b|在本点|自身|自己|或者|要么",
        r"covered|all|every|coverage|support|each|每个|所有|覆盖|至少",
    ),
    _rule(
        "conflict_free",
        "opt-milp",
        "选择集合，冲突对 xᵢ+xⱼ≤1。按资源列集合时，每个元素出现次数至多为 1。求可同时选择的最大价值。",
        "检查两个高值选项能否同时选。某元素可以不被选择，改为恰好一次会改变最优值或使问题不可行。",
        r"conflict|interfer\w*|overlap|adjacent|incompatible|disjoint|directly next to|side by side|neighbou?rs?|"
        r"duplicat\w*|active|nobody|appears? on two|sessions?|chosen|rosters?|"
        r"each .{0,20}(?= can only appear)|on .{0,16}(?=more than one)|"
        r"members?|picked|item|候选组|同一对象|volunteer|participants?|person|ingredi\w*|shifts?|option\w*|double.book\w*|crosstalk|linked|use totally different|exclusiv\w*|avoid .{0,21}two|touch\w*|repeat\w*|same|reus\w*|more than one|share|twice|unique|互斥|共用|重叠|共享|冲突|相邻",
        r"at most once|cannot both|can't both|both cannot|(?:can.t|cannot) (?:be |run |.{1,16}be ).{0,18}(?:together|with|at the same)|no .{0,25}(?:in|on) two|never .{0,18}two|no .{0,12}both|never both|not both|no two|at most one|more than one|not .{0,20}together|"
        r"avoid\w* .{0,26}two|not to .{0,14}two|don.t share|don.t overlap|never .{0,24}same|must stay behind|without .{0,19}two|don.t allow two|no .{0,24}duplicated|"
        r"cannot be paired|can.t be paired|can.t be used twice|without .{0,26}on two|only (?:appear |go |be )?(?:on |in )?one|(?:assigned|booked) (?:in)?to two|off.limits .{0,12}both|no .{0,37}(?:in|on) two|once at most|no .{0,24}twice|only once|only one|can't be shared|exclusive use|without reus\w*|不能共享|只能一次|不能同时|不允许重叠|最多一次|至多一",
        r"as many|more|largest|number|most|maximi\w*|bigger|includ\w*|count|尽量多|最多|数量|最大",
    ),
    _rule(
        "link_cover",
        "opt-milp",
        "每条边至少一端入选，xᵢ+xⱼ≥1。只对给定边建约束，目标最小化所选顶点费用或数量。",
        "对照孤点与三角形。既未要求恰好一端入选，也未要求每个顶点有邻居入选。",
        r"pairs?|links?|edges?|segments?|adjacent|touch\w*|connections?|between|either end|watched end|endpoint|边|连接|相邻|端点",
        r"at least one|one of (?:the|its|them)|either end|one endpoint|at one end|至少一端|至少一个|任一端",
        r"selected|chosen|vertices|endpoints?|fewer|small\w*|fewest|as few|minimi\w*|least|minimum|入选|已选|最少|最低|最小",
    ),
    _rule(
        "complete_subgraph",
        "opt-milp",
        "每一条缺边都形成互斥约束 xᵢ+xⱼ≤1，最大化点数或点权。只对成对兼容的完整集合给证据。",
        "检查所有被选对象对。三个点有两条边虽连通，仍不是完整三点组。",
        r"each other|mutual|one another|clique|everyone else|every other|each pair|every pair|all pairs|相互|任意两|互相|每一对",
        r"link|join|follow|connect|cites?|known|pair\w*|between|relation|compatib|tie\w*|coauthor\w*|shared|shares?|相连|连接|认识|兼容|关系",
        r"largest|biggest|bigger|vertices|group|集合|as many|as big|more|maximi\w*|greater|size|number|how many|headcount|最大|尽可能多|人数|最多|规模",
    ),
    _rule(
        "partition",
        "opt-milp",
        "设 xⱼ 选定第 j 组，对每个元素 i 约束 Σ Aᵢⱼxⱼ=1，核费用和覆盖的可行性。",
        "同一元素被两组包含时只能选一组。检查恰好一次覆盖与至少一次覆盖的区别。",
        r"exactly one|exactly once|once and only once|one .{0,12}(?:only|alone)|a single .{0,12}and no|exactly a single|one chosen|single chosen|one assigned|one,? and only one|no .{0,22}twice|just one|no duplicates|恰好一次|恰有一个|恰好一个|仅一次",
        r"group\w*|sets?|options?|proposals?|zones?|kits?|batch\w*|preplanned|routes?|rooms?|packages?|bundles?|lists?|contracts?|covers?|boxes|squads?|集合|候选组|分组|覆盖",
        r"cost|price|\bfees?\b|total|sum|charge|费用|总价|成本|总数",
    ),
    _rule(
        "budget_coverage",
        "opt-milp",
        "选择数量受上限约束，覆盖变量 zᵢ≤Σ Aᵢⱼxⱼ。最大化被覆盖元素的总权重，每个元素至多计一次。",
        "算两个覆盖域的交集。简单相加会重复记分，覆盖总人数不得超过并集的基数。",
        r"at most|up to|no more than|limited number|fixed number|limit|can only|budget|cap on|the cap|a few|few slots|we.re allowed|最多|至多|预算|限制",
        r"distinct|different|union|unique|at least once|twice|double.count|counted once|唯一|不同|并集|去重",
        r"cover\w*|reach\w*|offer\w*|sets?|visits?|across|address\w*|fix\w*|contact\w*|combin\w*|includ\w*|覆盖|触达|包含|集合",
    ),
    _rule(
        "set_cover",
        "opt-milp",
        "用 0–1 关联矩阵 A 和选择 x，逐行约束 Σ Aᵢⱼxⱼ≥1。给出覆盖见证与费用下界。",
        "重叠覆盖可以重复满足约束。某行全零说明无解。区分选集合覆盖元素与选元素触及每个集合。",
        r"cover\w*|reach\w*|contains?|includes?|offered|options?|sets?|either|bundles?|appear on|at least one|覆盖|包含|集合|选项",
        r"any one|at least one|all|each|every|none|whole|全部|都要|至少一|所有|每个",
        r"fewest|as few|minimum|least|lowest|small\w*|fewer|tiny|shortest|cheapest|minimi\w*|最少|最小|最便宜",
    ),
)

# Additional evidence can distinguish relations with shared nouns.
_BONUS = {
    "pair_route": r"\b(?:directed|one.way|edge pair|arcs?|path|route from|source|destination|segments?)\b|有向|弧段",
    "pair_payoff": r"bonus\w*|synerg\w*|extra (?:gain|value|reward)|base value|includ\w* together|额外收益|共同选择",
    "pair_assignment": r"multipl\w*|distances? .{0,20}flows?|flow .{0,10}matrix|乘以|相乘",
    "shared_partition": r"\bopposite\b|two (?:sides|groups|sets|teams)|split|different (?:side|group)|分成两|跨组",
    "distance_sum": r"\b(?:dissimilar\w*|divers\w*|pairwise distances?|sum of distances|differences? between)\b|多样|两两距离",
    "tree_design": r"acyclic|no cycle|connected|connectivity|connected .{0,16}group|connected network|usable links|连通|无环",
    "tour": r"return to|returning|trip\w*|tour\b|route\w*|circuit|visit\w*|pickup|loop\b|往返|车辆|回到|访问",
    "strip_packing": r"overlap|corner|rectang|strip|矩形|重叠",
    "workshop": r"\b(?:operations?|start times?|machines?|order of|stages?|finish times?|step [0-9]+)\b|开工时刻|工序|设备",
    "resource_schedule": r"resource|predecess\w*|dependenc\w*|prerequisite|耗用|前置|依赖|资源",
    "assignment": r"assign\w*|assignments?|assignment cost|指派|分配",
    "weighted_selection": r"value|benefit|profit|背包|利益|得分",
    "load_packing": r"bins?|packed|pack\w*|identical|number of .{0,18}used|how many .{0,12}need|切割|容器|装入",
    "permutation": r"permut\w*|positions?|earlier|before .{0,10}in|cross\w*|before .{0,12}after|次序|先后",
    "arrival_sum": r"arrival\w*|sum of (?:the )?(?:arrival|completion)|latenc\w*|到达时刻",
    "siting": r"open\w*|activat\w*|fixed (?:fee|cost)|selected sites?|deploy\w*|sites? to|启用|选址",
    "labeling": r"colou?r\w*|differ\w* (?:labels?|values?)|not share|distinct .{0,16}used|着色|同色|标号",
    "partition": r"exactly one|exactly once|one and only one|恰好一次",
    "complete_subgraph": r"every other|every pair|each other|one another|mutual|互相|任意两",
    "domination": r"itself|on site|next to|beside|adjacent to|one step|自身|邻接",
    "budget_coverage": r"at most|no more than|at least once|union|reach\w*|并集|至多",
    "link_cover": r"at least one|either end|至少一端",
    "set_cover": r"cover\w*|reache\w*|at least|any one|覆盖",
    "conflict_free": r"at most once|both|conflict|cannot|incompatible|no .{0,30}more than one|exclusive|not .{0,6}together|互斥|不能同时",
    "tardiness": r"deadline|tardiness|overdue|\blate\b|promis\w*|urgency|overrun|逾期|惩罚|延误",
}


_SPECIFIC = {
    "pair_route": r"interact\w*|whenever .{0,15}(?:two|both)|pairs? of (?:steps|arcs|edges|links|segments)|"
    r"pairs? of .{0,12}(?:bits?|topics?|hops?)|combinations? of hops?|pairwise penalt\w*|(?<!per )\bpair (?:fee|penalty)|combined penalty|combinations? of (?:arcs?|edges?|links?|steps?|streets?|flights?|legs?)|pairwise (?:extra|charge|cost)|joint .{0,16}(?:charge|fee|cost)|同时经过|成对费用",
    "pair_payoff": r"bonus\w*|combinations? .{0,24}extra|pairwise extras?|synerg\w*|extra .{0,18}(?:gain|payoff|value|reward|boost|impact)|amplif\w*|both .{0,23}extra|pairing benefit|complement\w*|额外|协同",
    "pair_assignment": r"multipli\w*|multiply|flow matrix|scale .{0,10}by how far|times .{0,22}distance|product of|times (?:the|how)|相乘|乘积|流量矩阵",
    "shared_partition": r"opposite|separat\w* .{0,24}(?:pairs?|across|different)|split .{0,40}(?:two|pairs?|across)|"
    r"on different|between the two|both sides|across the two|bridg\w* the two|as many .{0,37}(?:are separated|pairs)|cross the .{0,18}divide|either .{0,27}or .{0,30}and .{0,17}pairs|end up (?:separated|apart)|(?:either|the) .{0,20}or (?:the |on )?.{0,14}right|from one .{0,12}to the other|into two|different (?:sides?|groups?|teams?)|分成两|越过两|不同组|跨组",
    "distance_sum": r"dissimilar\w*|divers\w*|how different|variety|unlike|pairwise (?:distances?|difference|numbers?)|sum .{0,20}distances?|each pair .{0,20}distance|两两距离|多样",
    "resource_schedule": r"resources?\b|limited .{0,24}while|(?:units?|types?) of .{0,16}(?:suppl|capac|resource)|consum\w*|资源|逐时容量",
    "workshop": r"operations?|\bstages?\b|test order|cycle after|cycles? .{0,22}machine|order of visits|one .{0,18}at a time|\bsteps?\b|\btasks?\b|sequence and timing|(?:exactly )?once per|in (?:that|the same) sequence|job\w* .{0,16}(?:machin|station)|start times?|processing order|工序|步骤",
    "tardiness": r"overrun\w*|lateness|tard\w*|deadline|promis\w*|\blate\b|due (?:dates?|times?)|(?:biggest|worst) delay|most delayed|serve time|finished after|finishes after|超期|逾期|截止",
    "arrival_sum": r"arrival (?:time|moment)|sum\w* .{0,24}(?:moments?|times when)|how long .{0,25}reach|waited|wait until|clock times?|start times together|overall wait|time .{0,25}reached|total (?:wait|arrival)|latency|time of each|totaling .{0,14}times|到达时刻|累计等待",
    "tour": r"return\w* to|drive home|finish back|return home|come back|time window|visited|visits?|depot|loop|circuit|round.trip|pickup|single trip|deliver\w*|start\w* and end|访问|回路|车辆|取货",
    "tree_design": r"(?:stay|all|be|are|one) connected|connected .{0,18}(?:network|set|component)|acyclic|"
    r"avoid\w* cycles?|loop.free|cycle.free|internally (?:linked|connected|hooked)|can get from|"
    r"linked into|linked by|continuous .{0,11}(?:line|route)|connects? every|join every|join all|no (?:loops|cycles)|single connected|same network|continuous (?:path|network|system|lighting system)|hook up|tied together|connect each|able to reach|each .{0,15}reach|unconnected|network of|via .{0,22}(?:or|and)|"
    r"possible connections|connectivity|reachable|be reached|connecting|connections? for|disconnected|is connected|linked together|link up|connected into|连通|无环|连接网络",
    "siting": r"open\w*|activat\w*|fixed cost|set number|certain number|installation|installed|rental fees?|fees?|stocked|startup|fixed number|"
    r"selected sites|switch\w* on|leas\w*|limited number|active .{0,25}(?:location|station)|keep running|to operate|bring online|put up|turn on|rented|staffed|choose .{0,18}locations|install |deploy\w*|开设|选址|固定费用|选点|启用",
    "load_packing": r"as few|fewest|number .{0,22}used|patch lengths|uniform|identical|same.sized|same (?:type|weight)|least number|cut\w*|number of (?:bins|containers)|同规格|最少|切割",
    "conflict_free": r"both|at most once|not .{0,18}together|can't be shared|no .{0,28}more than one|reus\w*|no .{0,27}(?:in|on) two|cannot be used with|never .{0,18}two|interfer\w*|can.t .{0,14}together|"
    r"avoid\w* .{0,26}two|not to .{0,14}two|don.t share|don.t overlap|never .{0,24}same|no .{0,37}(?:in|on) two|no two|no .{0,20}duplicated|must stay behind|"
    r"only appear|without .{0,26}on two|can.t be paired|appears? on two|don.t allow two|without .{0,18}two|(?:booked|assigned) (?:in)?to two|exclusive|at most one|only once|more than one (?:of|[a-z]+)|互斥|不能同时|共享|共用|冲突",
    "partition": r"exactly once|once and only once|one .{0,12}(?:only|alone)|a single .{0,12}and no|exactly one|one chosen|one assigned|single chosen|exactly a single|one,? and only one|just one|no duplicates|covered twice|恰好一次|恰好一个",
    "link_cover": r"pairs?|links?|neighbou?r|edges?|segments?|either end|watched end|endpoints?|touch\w*|connections?|adjacent|between|边|端点|相邻",
    "permutation": r"earlier|preced\w*|cross\w*|every .{0,16}(?:cut|break|gap)|cuts\b|first .{0,12}before|before .{0,21}another|directed .{0,26}matrix|left .{0,16}right|先后|越过|跨界",
}
_PRIORITY = {
    "pair_route": 5,
    "pair_payoff": 6,
    "distance_sum": 5,
    "pair_assignment": 6,
    "arrival_sum": 4,
    "shared_partition": 4,
    "tardiness": 6,
    "strip_packing": 5,
    "workshop": 3,
    "resource_schedule": 5,
    "tree_design": 4,
    "assignment": -3,
    "siting": 3,
    "partition": -1,
    "conflict_free": 1,
    "permutation": 2,
    "load_packing": 2,
    "link_cover": 2,
    "domination": 3,
    "labeling": 4,
}


# Extra weights resolve collisions, never grant permission. Each clause
# contributes once. Positive predicates all need to hold and any negative
# predicate vetoes just that increment, not the entire alternative.
_REFINEMENT = {
    "tardiness": [
        (
            10,
            [
                r"due (?:date|time)|promis\w*|deadline|appointment times?|(?:expected|target) finish|quoted return time|交期|截止",
                r"minute\w* .{0,15}late|lateness|past (?:the|its)|penalt\w*|worst (?:delay|overrun)|overrun|tardin\w*|迟交|逾期",
            ],
            [],
        ),
        (
            7,
            [
                r"late (?:finish|completion)|finished? late|minutes? (?:late|past)|delayed|delay|late\b.{0,8}count zero|超期",
                r"order|start|finish|complete|jobs?|完成",
            ],
            [],
        ),
    ],
    "arrival_sum": [
        (
            -12,
            [r"time of each .{0,15}(?:link|road|segment)|no circular routes|所选路段"],
            [r"arrival|latency|到达"],
        ),
        (6, [r"arrival times?|time .{0,18}reached|total\w* .{0,15}times|time of each|到达时刻"], []),
        (6, [r"time of each|total\w* .{0,12}times|time each|sum of (?:the )?arrival"], []),
        (3, [r"arrival (?:times?|moments?)|sum of .{0,12}time|到达时刻"], []),
    ],
    "assignment": [
        (
            10,
            [
                r"\btensor\b|available .{0,24}days|per.assig\w*|time .{0,16}price tag|assigned .{0,16}takes? .{0,14}hours?|triple|三维|可用工时"
            ],
            [],
        ),
        (
            5,
            [
                r"capacity|allowance|each .{0,30}budget|available .{0,12}time|can handle|limited .{0,12}space|how much .{0,15}each|different amounts|工时"
            ],
            [],
        ),
        (
            9,
            [
                r"available hours|cap on .{0,14}hours|hours .{0,12}available|hours? .{0,14}can work|assign\w* .{0,20}(?:duration|time)|available minutes|seconds of .{0,15}to give|工时上限|可用工时"
            ],
            [],
        ),
        (
            6,
            [
                r"tensor|three.index|three sets|three lists|triples?|each pair of .{0,12}and|hours? (?:of .{0,20})?available|(?:assign|allocate).{0,28}each.{0,32}to|(?:each|one) .{0,18}(?:exactly one|only one).{0,22}and (?:a|one|exactly one)|三维|三元|工时"
            ],
            [],
        ),
    ],
    "budget_coverage": [
        (
            7,
            [
                r"(?:most|many|number of|broadest|largest) (?:different|distinct|unique)|limited number of|覆盖最多|不同.{0,6}数量"
            ],
            [],
        ),
        (
            6,
            [
                r"broadest|how many different|union of|at most .{0,18}(?:chosen|select)|number of distinct|counted once|different .{0,17}(?:reach|count)|并集|至多.{0,10}组"
            ],
            [],
        ),
    ],
    "complete_subgraph": [
        (6, [r"all .{0,30}one another|every other|every pair|pair .{0,12}must|两两|任意两"], []),
    ],
    "conflict_free": [
        (
            8,
            [
                r"cannot both|both cannot|can't both|at most one of|no two .{0,34}(?:joint|simultaneous|together)|不能同时|不能都"
            ],
            [],
        ),
        (
            7,
            [
                r"at most one|no .{0,16}(?:in|on) two|can't be .{0,12}together|incompatible pair|interfer\w* pair|never .{0,16}two|最多一次|互相排斥"
            ],
            [],
        ),
        (
            4,
            [r"no .{0,19}(?:more than one|two)|more than one of|only once|exclusive use|一次以上|不相交"],
            [],
        ),
    ],
    "distance_sum": [
        (5, [r"pairwise|dissimilar\w*|difference scores?|diversity|两两|多样"], []),
    ],
    "domination": [
        (-6, [r"at least one of|at least one .{0,18}(?:end|member)|either end|至少一端"], []),
        (
            6,
            [r"either .{0,36} (?:or|next)|its own site|adjacent site|nearby|covers? the other|自己或"],
            [],
        ),
        (6, [r"own site|either .{0,30}or is connected|adjacent site|下设|相邻点"], []),
        (
            4,
            [r"direct neighbou?r|beside|next to|adjacent to|one step|a neighbou?r|itself or|邻居|相邻点"],
            [],
        ),
    ],
    "labeling": [
        (6, [r"colou?rs?|palette|(?:must|should) .{0,14}(?:different|differ)|同色|着色|不同编号"], []),
    ],
    "link_cover": [
        (4, [r"for every two|pair .{0,12}has|at least one of|每条边|至少一端"], []),
    ],
    "load_packing": [
        (
            6,
            [
                r"boxes?|containers?|identical .{0,14}(?:bins?|capacity)|fit inside|capacities|packed once|without split|切割成|分箱"
            ],
            [r"every .{0,16}covered|set cover|覆盖任务"],
        ),
        (
            6,
            [
                r"cut .{0,18}(?:length|pieces?|parts?)|cuts? .{0,30}long|pattern\w*.{0,16}parts|cuts? per|cuts? from|母材|切割方案"
            ],
            [],
        ),
    ],
    "pair_payoff": [
        (
            8,
            [
                r"(?:extra|additional|bonus|joint|synergy|协同|额外).{0,30}(?:value|lift|gain|profit|reward|收益|价值)",
                r"together|both|pairs?|同时|成对",
            ],
            [],
        ),
    ],
    "pair_assignment": [
        (10, [r"times how far|frequency .{0,65}distance|multiply .{0,80}distance|距离.{0,8}相乘"], []),
    ],
    "pair_route": [
        (4, [r"interaction|pairwise|quadratic|arc pairs|pair cost|相互作用|二次项"], []),
    ],
    "partition": [
        (3, [r"one and only one|exactly once|nothing .{0,16}twice|每个.{0,6}恰好一次"], []),
        (
            5,
            [
                r"(?:covers?|contracts?|bundles?|groups?).{0,55}(?:costs?|fee)|candidate (?:bundles?|groups?|contracts?)|每组|每个集合"
            ],
            [],
        ),
    ],
    "permutation": [
        (
            10,
            [
                r"every (?:possible )?(?:break|gap|cut)|each (?:gap|break)|每个切口",
                r"single (?:row|line)|straight line|ordering|顺序",
            ],
            [],
        ),
        (
            7,
            [
                r"directed .{0,34}matrix|at each gap|any .{0,10}split|crossing\w*|every .{0,15}cut|排列|跨界"
            ],
            [],
        ),
        (
            8,
            [
                r"cross\w* .{0,20}(?:gap|splits?|cuts?|side|links?)|(?:gap|split|cut) .{0,30}(?:cross\w*|between)|single rail"
            ],
            [],
        ),
    ],
    "resource_schedule": [
        (
            10,
            [
                r"resources?|resource types?|consumes?|consumption|逐时用量",
                r"predecessor|prece\w*|after|finish\w* first|until|wait for|start .{0,18}(?:complete|finish)|前置|完成后",
            ],
            [],
        ),
    ],
    "shared_partition": [
        (
            9,
            [
                r"either .{0,20}or|two .{0,15}such|across the two|end up (?:apart|separated)|分成两组",
                r"pairs?|links?|组合|相邻",
            ],
            [r"ordering|order of|every .{0,14}gap"],
        ),
        (
            7,
            [
                r"opposite (?:sides?|groups?|sets?|teams?)|opposite .{0,22}\bcount|split .{0,26}(?:into two|as many)|two groups|分为两|二分"
            ],
            [],
        ),
    ],
    "siting": [
        (
            6,
            [
                r"switch\w* on|activa\w*|open |fixed number|set number|open\w* fee|open\w* cost|closest|furthest|nearest|farthest|each.{0,15}assigned|deploy\w* cost|opening charge|选点|开设"
            ],
            [],
        ),
        (
            6,
            [
                r"assigned .{0,10}(?:site|location|point)|candidate (?:sites|locations)|must .{0,12}open|to open|set number|installation cost|rental fees?|certain number|最远距离"
            ],
            [],
        ),
        (
            7,
            [
                r"cost to (?:open|deploy)|installation cost|stocked|rental fee|opening|startup|to pay for|fee .{0,20}(?:activate|turn)|(?:fixed|limited|set) number|farthest|furthest|longest trip|activation|开点|启用|开设|选址"
            ],
            [],
        ),
    ],
    "tour": [
        (
            5,
            [
                r"vehicles?|vans?|start\w* and end|return to|comes? back|every .{0,16}once|returning|circuit|trip|route to|driving|回到|每.{0,5}一次|车辆|出发"
            ],
            [],
        ),
        (
            -6,
            [
                r"cover\w* (?:at least|all|each)|union|set of routes|route contracts?|which routes|contracts?|connect\w* within|集合"
            ],
            [],
        ),
    ],
    "tree_design": [
        (
            8,
            [
                r"loop.free|unconnected|able to reach|(?:each|within) .{0,22}group|可达|无环",
                r"network|connect\w*|cabl\w*|pipes?|links?|连通",
            ],
            [],
        ),
        (
            7,
            [
                r"link up|no .{0,34}loops?|avoid .{0,22}cycle|connected into|linked together|\bgroup \d+\b|connect .{0,16}with|acyclic|connected grouping|连通|无环"
            ],
            [],
        ),
        (
            12,
            [
                r"reachable|disconnected|can .{0,10}be reached|all .{0,30}connected|keeps? .{0,16}connected|group .{0,25}linked|network of .{0,24}paths?|连成一片|连通"
            ],
            [],
        ),
        (
            5,
            [
                r"group \w+|forest|acyclic|connected network|connected set|no .{0,15}cycles?|having to connect|必连|连成|中继"
            ],
            [],
        ),
    ],
    "weighted_selection": [
        (
            8,
            [
                r"weigh\w*|volume|thickness|occupied|体积|质量|重量",
                r"value|benefit|profit|nutrition\w*|得分|价值",
            ],
            [r"synerg\w*|interaction|bonus|pairwise|extra .{0,20}(?:gain|value|benefit|pairs)|交互"],
        ),
        (5, [r"in or out|thickness|weigh\w* .{0,20}value|只选一次"], []),
        (
            5,
            [r"only once|subset|at most once|每件至多|只能一次"],
            [r"no two|cannot both|at most one of|incompatible|mutual|互斥|冲突"],
        ),
    ],
    "workshop": [
        (9, [r"\b(?:service )?bays?\b", r"order|steps?|sequence"], []),
        (
            5,
            [r"time units?|exact start|for .{0,16}(?:minutes|hours)|at a time|simultaneous|同时|加工"],
            [],
        ),
        (
            6,
            [
                r"(?:stage|step|task|operation) \d+.{0,25}(?:machine|station|time unit|for \d+)|one .{0,18}at a time|先后工序"
            ],
            [],
        ),
        (3, [r"steps?|operations?|machine\w*|stages?|工序|机器"], []),
    ],
}
_REFINEMENT = {
    name: [
        (amount, [re.compile(t, re.I) for t in terms], [re.compile(t, re.I) for t in unless])
        for amount, terms, unless in adjustments
    ]
    for name, adjustments in _REFINEMENT.items()
}


# Preference for explicit quantifiers and decision units over generic
# words such as "total", "all" or "few". Only adjust existing alternatives.
_SEMANTIC = {
    "assignment": [
        (
            19,
            r"(?:pairing|assignment|matching).{0,45}(?:charge|cost|expense|fee|spend|time)|"
            r"each .{0,20}(?:single|exactly one).{0,14}(?:station|machine|truck)|分配.{0,8}耗时",
            r"allowance|limited|capacity|budget|each|hours?|time|工时|上限",
            r"order .{0,16}(?:tour|visit)|return to|start time|班次|每个时段",
        ),
    ],
    "labeling": [
        (
            16,
            r"adjacent|sharing|share a|intersect|相邻",
            r"swatch\w*|colou?rs?|channel\w*|labels?|tags?|颜色|编号",
            r"two groups|cross\w* (?:the|all)|sum of|乘积",
        ),
        (
            12,
            r"one .{0,13}(?:swatch|colou?r|label|channel|tag)|同号",
            r"can.t .{0,17}same|no .{0,18}same|few\w*|different|不同|种数",
            r"two groups|two teams",
        ),
        (
            14,
            r"assign\w*|labell?\w*|gets? (?:one|a single)|编号",
            r"labels?|tags?|colou?rs?|channels?|同色|颜色",
            r"either .{0,20}or .{0,19}count|two (?:groups|teams|sides)",
        ),
    ],
    "complete_subgraph": [
        (
            13,
            r"every other|each pair|one another|clique|彼此",
            r"compatib\w*|gets? along|cleanly|pairs?|cites?|互相|相容",
            r"cost|distance|interact\w*|contradict\w*|extra|charge|bonus\w*|ordered|代价|费用",
        ),
    ],
    "pair_assignment": [
        (
            15,
            r"(?:times|scale\w*|multipl\w*).{0,24}(?:distance|far)|相乘",
            r"interaction|exchange|often|frequen\w*|flow\w*|交互",
            r"one.way .{0,12}route",
        ),
    ],
    "tree_design": [
        (
            14,
            r"group\w*|clusters?|all .{0,26}linked|no .{0,15}loops?|join all|join every|network|连成|全连通|指定",
            r"connect\w*|link\w*|junctions?|loop.free|intermediate|连通",
            r"returns? to|visits?|nearest|assign\w*|回到|访问|指派",
        ),
    ],
    "permutation": [
        (
            10,
            r"one before|pairwise|every (?:possible )?(?:cut|gap)|left to right|每一处切口",
            r"sequence|order\w*|row|line|list|次序",
            r"distance|due date|visits?|late|距离|截止",
        ),
    ],
    "partition": [
        (
            -20,
            r"adjacent|share a|opposite sides|split .{0,15}into two|分为两组|相邻",
            r"swatches?|signs?|colou?rs?|separat\w*|labels?|two groups|颜色|编号|两组",
            r"total cost .{0,20}groups",
        ),
        (
            16,
            r"preplanned|one .{0,16}only|exactly one chosen|可选组",
            r"every .{0,18}single|more than one|no .{0,15}in two|恰好一次",
            r"capacity .{0,25}assign\w*",
        ),
        (
            11,
            r"only|alone|exactly once|exactly one|恰好一次",
            r"proposals?|preplanned|bundles?|kits?|packag\w*|batch runs|one .{0,12}only|覆盖",
            r"start times?|finish time|machine\w*|each trip|travel distance|visits?|出发|完工|机器",
        ),
        (
            14,
            r"\b(?:exactly (?:once|one)|just one|one,? and only one|once and only once|single chosen|exactly a single|one assigned|one chosen)\b|恰好一",
            r"cover\w*|bundl\w*|capabilit\w*|includes?|suppl\w*|from just one|proposals?|groupings?|one chosen|exactly a single|one assigned|覆盖|包含|提案",
            r"assigned? (?:to|by)|one .{0,13}per|time units?|arrival times?|start time|visit\w*|vehicles?|depot|sequence|"
            r"pairwise|earlier|finish time|machine\w*|one before|several .{0,14}objectives|at least once|earlier|分配|开始|访问",
        ),
    ],
    "set_cover": [
        (
            -8,
            r"at most .{0,12}(?:chosen|pick)|only (?:appear|be used)|avoid .{0,18}two|"
            r"as many|biggest (?:number|count)|at most once|maximi[zs]\w*|最多一次|不得重复",
            r".",
            r"cover(?:ed)? by at least one",
        ),
    ],
    "distance_sum": [
        (
            13,
            r"how different|pairwise|every pair|all pairs|each pair|两两",
            r"(?:sum|total|add up|combined|加总|总和)",
            r"\b(?:assign\w*|delivery|travel|route|visit\w*|drive\w*)\b|指派|行程",
        ),
        (
            -15,
            r"\b(?:delivery|travel\w*|route|visit\w*|fleet|trips?)\b|指派|车辆",
            r".",
            r"diversity|dissimilarity|多样性",
        ),
    ],
    "arrival_sum": [
        (
            15,
            r"sum\w* .{0,24}(?:moments?|times when)|how long .{0,25}reach|累计等待",
            r"sequence|route|depot|visit|访问",
            r"time window|appointment window",
        ),
        (-18, r"operations?|machine\w*|processing .{0,12}steps|工序", r".", r"sum of (?:the )?arrival"),
        (
            12,
            r"clock times?|until .{0,14}arriv\w*|wait(?:ed|ing| time| until)|start times together|"
            r"sum .{0,20}(?:arrival|reach)|累计等待",
            r"add\w*|sum|total|overall|累计",
            r"appointment windows?|time windows?|deadline|before .{0,21}drop",
        ),
    ],
    "tardiness": [
        (
            14,
            r"\b(?:overruns?|delays?|delayed|overdue|tardy|tardiness|late|lateness|"
            r"(?:finish\w*|complet\w*) after|past .{0,12}due|逾期|延误)\b",
            r"weight|priority|penalt\w*|"
            r"worst|largest|maximum|importance|how many minutes|deadline|promised|due|zero|违约",
            r"delivery (?:time|window)|visit (?:all|each)",
        ),
    ],
    "conflict_free": [
        (
            9,
            r"only appear|no two|avoid .{0,10}both|cannot both|can.t both|without .{0,19}two|more than one|至多一次|不能同选",
            r"number|select\w*|chosen|pick\w*|as many|入选|选出",
            r"same colou?r|one label|labels?|each .{0,18}once|every .{0,18}once|capacity|最少颜色",
        ),
        (
            13,
            r"at most once|not to .{0,14}two|only appear|cannot (?:both|appear)|can't both|"
            r"no (?:one|two|.{0,26}(?:duplicated|twice|more than one))|never two|"
            r"nobody|without .{0,20}two|in more than one|no .{0,22}both|最多一次|互斥|禁止同时",
            r"as many|the most|maximum number|more .{0,15}(?:picked|panels|teams|selected)|largest|biggest|最多|尽量多",
            r"pairwise (?:distance|difference)|every (?:object|element) .{0,12}exactly|sum of .{0,12}value|总价值",
        ),
    ],
    "link_cover": [
        (
            13,
            r"each pair|every cable|touching relationship|every joint|each .{0,16}link|每条边",
            r"at least one|one of (?:its|the)|at one end|至少一端",
            r"pairwise distances|all pairs .{0,23}sum|距离总和",
        ),
        (
            11,
            r"(?:each|every) (?:.{1,12} )?(?:line|stretch|link|pair|junction|edge|connection|hallway|cable)\b|每条边|每对",
            r"at least one|one of .{0,9}(?:end|border)|either end|至少一个端点",
            r"each .{0,15}(?:itself|adjacent to a)|自身或",
        ),
    ],
    "domination": [
        (
            10,
            r"either|itself|themselves|自己|自身",
            r"neighbou?r\w*|adjacent|borders?|directly (?:with|connected)|connected by|相邻",
            r"every (?:link|edge|pair|junction)|either end|每条边",
        ),
    ],
    "siting": [
        (
            12,
            r"attach each|assign every|assign\w* .{0,14}(?:site|open)|指派",
            r"upkeep|lease\w*|open\w*|keep running|activate|启用",
            r"returns? to|each visit",
        ),
        (
            11,
            r"turn on|which .{0,17}(?:open|keep|to operate|to set up)|fee|rent\w*|fixed number|startup|选址|开设",
            r"assign\w*|each .{0,19}one|send each|for each|supply|only one|每个|覆盖",
            r"return\w* to|visits?|loop.free|network|round.trip|环路",
        ),
        (
            12,
            r"rent\w*|startup|opening|chosen (?:sites|locations|hubs)|switch\w* on|operat\w* cost|"
            r"number .{0,12}open|staffed|cost .{0,15}(?:install|open)|启用|开设",
            r"assign\w*|nearest|serv\w*|closest|connect\w* to|suppl\w*|分配|服务",
            r"return\w* to|cycle\w*|visits?|from .{0,12}to .{0,15}through|回到|访问",
        ),
    ],
    "budget_coverage": [
        (
            14,
            r"as many|most (?:distinct|unique|different)|count\w* .{0,25}once|"
            r"double.count|union|how many .{0,15}(?:distinct|unique|different)|并集|去重",
            r"cap (?:on|to)|slots|only .{0,10}few|a few|up to|limit\w*|at most|can afford|budget|至多|预算",
            r"exactly once|every .{0,18}at least one|全覆盖",
        ),
    ],
    "tour": [
        (
            8,
            r"revisits?|round.trip|returns? to|(?:start|begin)\w* and end\w*|pickup|loop|回到|取送",
            r"visit\w*|stop\w*|distances?|mileage|driving|delivery|里程|访问",
            r"sum of (?:the )?arrival|interact\w*|together .{0,8}extra|成对费用",
        ),
    ],
    "resource_schedule": [
        (
            10,
            r"consume\w*|resources?|available|limit\w*|equipment|人力|资源",
            r"chain\w*|depend\w*|predecess\w*|precedence|finish .{0,20}before|consum\w*|"
            r"while .{0,5}runs?|never exceeds|完成后|前置",
            r"any order|no fixed order|each .{0,21}(?:machine|station) once|自由顺序",
        ),
    ],
    "workshop": [
        (
            12,
            r"(?:station|room|machine|stage|step|booth|equipment|servers?)s?|工序|机器",
            r"(?:each|every) .{0,18}(?:once|single)|two .{0,16}at (?:the )?same time|one .{0,20}at (?:a time|once)|"
            r"order .{0,25}(?:start|timing|vary)|freedom in what order|工序顺序",
            r"distance|cost|weight\w*|deadline|迟交|截止",
        ),
    ],
    "pair_payoff": [
        (
            12,
            r"\bboth\b|\btogether\b|同时",
            r"bonuses|additional|amplif\w*|extra|boost|协同|额外",
            r"directed|one.way|paths?|有向",
        ),
    ],
    "pair_route": [
        (
            12,
            r"\bdirected|path|single .{0,10}chain|straight sequence|弧段|路径",
            r"interaction|extra|penalt\w*|combinations? of|相互作用|成对",
            r"number of distinct|两两距离",
        ),
    ],
    "load_packing": [
        (
            11,
            r"identical|uniform|same.sized|same weight|rolls?|slice|cut .{0,12}from|整卷|整箱",
            r"fewest|least|how many|as few|smallest|minimum|最少",
            r"identical (?:machine|stations?|servers?)|start times?|lateness|机床|工序",
        ),
        (
            12,
            r"identical|same.sized|same (?:weight|type)|number of .{0,15}used|同规格|相同容量",
            r"as few|minimum|least number|fewest|用量最少|最少",
            r"open\w* fee|set number of|固定数量",
        ),
    ],
}
_SEMANTIC = {
    k: tuple((n, *(re.compile(z, re.I) for z in rules)) for n, *rules in rows)
    for k, rows in _SEMANTIC.items()
}


def _objective_support(name, text):
    return sum(
        n
        for n, a, b, veto in _SEMANTIC.get(name, ())
        if a.search(text) and b.search(text) and not veto.search(text)
    )


def _refinement(name, text):
    return sum(
        amount
        for amount, terms, unless in _REFINEMENT.get(name, ())
        if all(p.search(text) for p in terms) and not any(p.search(text) for p in unless)
    )


def _assign(want, text):
    # Keep non-overlapping proof fragments for the mathematical relation,
    # the required decision and its objective. Bound work independently of text.
    from itertools import islice

    groups = [("target", _GOAL), ("action", _DECISION)] + [("relation", p) for p in want]
    seen = []
    for role, p in groups:
        options = list(
            islice(
                (
                    m
                    for m in p.finditer(text)
                    if not _NEGATIVE.search(text[max(0, m.start() - 28) : m.start()])
                ),
                12,
            )
        )
        if not options:
            return None
        seen.append((len(options), role, options))
    seen.sort(key=lambda v: v[0])
    budget = 192

    def walk(j, used):
        nonlocal budget
        if j == len(seen):
            return sorted(used, key=lambda r: r["start"])
        _, role, choices = seen[j]
        for m in choices:
            if budget <= 0:
                return None
            budget -= 1
            if any(t["start"] < m.end() and m.start() < t["end"] for t in used):
                continue
            item = dict(key=role, text=m[0], start=m.start(), end=m.end())
            hit = walk(j + 1, used + [item])
            if hit:
                return hit
        return None

    return walk(0, [])


# Distinguish a list of decisions over IDs from a request to review an
# existing report or to choose fractional levels in a continuous mix.
_ROSTER = re.compile(
    r"\b(?:selected indices|list of indices|identifiers?|numbered (?:items|groups|stations|nodes)|"
    r"item (?:IDs?|numbers?)|node (?:IDs?|numbers?)|each (?:item|job|node|vertex) (?:exactly )?once|"
    r"output (?:the |a )?(?:list|order|indices|sequence|assignment|permutation)|"
    r"return (?:a |the )?(?:list|set|array|tuple|sequence|indices|ordering|labels|permutation)|"
    r"which (?:nodes|edges|links|items|projects|sets|facilities|locations) (?:to |should )?|"
    r"(?:list|sequence|subset) of (?:indices|labels|nodes|edges|IDs|start times)|"
    r"binary (?:assignment|selection|indicators?|decisions?))\b|"
    r"编号|序号|给出.{0,12}(?:顺序|排程|名单)|输出.{0,12}(?:数组|集合|列表|分配表)|哪些.{0,9}(?:入选|选中|启用)",
    re.I,
)


_INCIDENCE = re.compile(
    r"(?im)^\s*(?:[-*•]\s*)?(?:[a-z-]+[ \t]+){0,5}(?:[A-Za-z]?[\d]{1,5}|[A-Z])"
    r"[ \t:,-]+(?:[a-z]+[ \t]+){0,10}(?:\d+|[A-Za-z]?\d+|[A-Z](?![a-z]))\b|"
    r"^\s*(?:\w{1,8})\s*[→:,，：]\s*\w{1,8}\b"
)
_COMBINE = re.compile(
    r"(?i)\b(?:exactly one|one and only one|cannot both|can't both|any two|adjacent|"
    r"every pair|each .{0,18}(?:once|exactly)|no two|before .{0,22}start|"
    r"number (?:of|to)|subset|one .{0,18} per|schedules?|routes?|connected|binary|"
    r"each .{0,14}at most|once|distinct|indivisible|subset|priorit\w*|stages?|slots?|before|assign\w*|pick\w*|which|order of|together|at most one|"
    r"at least one|fewest|as (?:many|few) .{0,23}as possible)\b|"
    r"每个|恰好一次|任意一对|不能同时|冲突边|完整集合|最少.{0,5}组|单件|依次|指派|成对收益|分别编号"
)
_LIMIT = re.compile(
    r"\b(?:only (?:edit|rewrite|format|audit|explain|verify|restate|copy|check|review|correct|inspect)|"
    r"please (?:edit|reformat|verify|audit|translate|review|proofread) (?:our|this|that|the following|my)|"
    r"keep .{0,28}(?:unchanged|original|fixed)|no need (?:to|for) (?:new |a )?(?:calculation|model|solve)|"
    r"do not (?:solve|optimi[sz]e|suggest|alter|reorder|replace)|no more (?:modeling|calculations?)|"
    r"(?:check|audit|verify|flag).{0,25}(?:mistakes?|the result|the solution|the plan(?! by adding)|the figures)|"
    r"copy .{0,12}verbatim|return the existing|frozen schedule|approved schedule|earlier solution)\b|"
    r"只需核对|核对原|校对|审核这|仅检查|只查|查错|不计算|已排好|已经定下|保持原|不要重做|只给文字",
    re.I,
)


# An output-only suffix must be recognizable from the user's instructions.
# JSON may instead be *input*. In doubtful cases preserve the entire request.
_OUTPUT_MARKER = re.compile(
    r"(?im)^[^\n]{0,200}\b(?:json(?:\s+(?:layout|format|sketch|list|form|snippet|response|skeleton|shape|"
    r"structure|example|template|block|object|array|output|schema|file))?|"
    r"(?:answer|response|output|submission) (?:format|schema)|return only (?:a list|the labels))\b[^\n]{0,240}$|"
    r"^[^\n]{0,30}(?:作答格式|输出格式|按以下格式|返回格式|答案格式)[^\n]{0,160}$"
)
_ANSWER = re.compile(
    r"\b(?:answer|results?|output|return|responses?|send|report back|hand (?:back|me)|"
    r"solution|submit|tell (?:me|us)|give (?:me|us)|example of .{0,17}format|back|reply|"
    r"easy to (?:parse|read|check)|show me|like this|formatting|your .{0,16}as json)\b|"
    r"作答格式|输出格式|按以下格式|返回格式|答案格式",
    re.I,
)
_RETAIN = re.compile(
    r"\b(?:additional constraints?|in the input below|here (?:is|are) the data|data (?:are|is) (?:below|given)|"
    r"new constraints?|must (?:also|not)|may not|without using|forbidden|prohibited|cannot use|"
    r"avoid using|do not (?!rename|relabel|invent|create (?:any )?new (?:labels|names|identifiers|ids)|"
    r"change them[.,]|change (?:the |any )?(?:names|identifiers|ids)|"
    r"introduce (?:any )?(?:new )?(?:identifiers|labels|names|ids))|"
    r"(?:no|without) (?:new )?(?:models?|calculation|solving|fractional|integer|linear|nonlinear|optimization)|"
    r"(?:audit|verify|explain|check|translate|summari[zs]e|justify|prove|rewrite|write|prepare|draft|"
    r"compute|calculate|solve|forecast|estimate|predict|optimi[zs]e|minimi[zs]e|maximi[zs]e|derive|evaluate) "
    r"(?:also|whether|how|why|an? |the |that|if|this|our|each|your|what|all|these)|"
    r"(?:separately|also|then|secondly|next|finally|further|please)[:, ]+\s*(?:provide|write|create|check|show|"
    r"audit|solve|test|estimate|model|derive|predict|verify|give|prove|inspect|prepare|explain|forecast)|"
    r"fractional|continuous (?:variables?|relaxation)|linear (?:program|model)|"
    r"disallow\w*|avoid|(?:milp|miqp|mip|knapsack|integer programming|graph colou?ring)|only (?:review|format|translate|edit|audit|inspect|check|reword|verify|summari[zs]e)|"
    r"explain|keep .{0,20}(?:fixed|unchanged)|new (?:budget|limit|capacity)|(?:cost|budget|capacity) (?:must|is|cannot)|"
    r"(?:constraints?|requirements?|task [0-9]+|question [0-9]+|second task|one more task|proof|memo|(?<!capital )(?<!single )letter)|"
    r"mixed.integer|integer program|regression|stochastic|subject to|in addition|at most \d|at least \d)\b|"
    r"此外|不得|不要|不能|不用|不许|避开|约束|仅核|另请|再计算|请核查|复核|请说明|证明|接着|复查|解释|不允许|禁止|只需|允许使用|改为",
    re.I,
)


def body_scope(request):
    """A lossless prefix view, only for explicit output layouts after a roster."""
    if not isinstance(request, str) or not 100 <= len(request) <= 80000 or "\n" not in request:
        return request
    for marker in _OUTPUT_MARKER.finditer(request):
        h = marker[0]
        if not _ANSWER.search(h) or re.search(
            r"\b(?:input|provided data|given (?:data|instance)|source data|dataset)\b|输入数据", h, re.I
        ):
            continue
        head = request[: marker.start()].rstrip()
        tail = request[marker.start() :]
        if (
            len(head) < 100
            or len(tail) > 3200
            or head.count("\n") < 2
            or not _GOAL.search(head)
            or not _DECISION.search(head)
            or len(_RECORD.findall(head)) < 5
            or _RETAIN.search(tail)
            or _SPLIT.search(tail)
            or _REFUSAL.search(tail)
            or _LIMIT.search(tail)
        ):
            continue
        if not re.search(
            r"[\[{]|作答格式|输出格式|返回格式|答案格式|return only|output format", tail, re.I
        ):
            continue
        return head
    return request


def _record_view(content):
    # Array rows may be compact on a single physical line. Their separators
    # help count records, but cannot add a match, parameter or new word.
    if "[" in content and "]" in content:
        return re.sub(r"(?<=[\]}])\s*,\s*(?=[\[{])", "\n", content)
    return content


def roster_role(text):
    """Read a standalone instruction attached to a problem or result table."""
    if (
        not isinstance(text, str)
        or not 100 <= len(text) <= 80000
        or text.count("\n") < 3
        or _SPLIT.search(text)
        or len(_RECORD.findall(text)) < 5
    ):
        return None
    rows = [v.strip() for v in text.splitlines() if v.strip()]
    if len(rows) < 4:
        return None
    control = re.compile(
        r"^(?:please\s+)?(?:(?:only|just)\s+)?(?:verify|inspect|review|audit|check|translate|"
        r"proofread|summari[zs]e|rewrite|reformat|draft|write|prepare)\b|"
        r"^(?:请)?(?:只|仅)?(?:需|要)?(?:核查|复核|审核|检查|翻译|起草|撰写|润色|改写|排版|校对|整理)",
        re.I,
    )
    for boundary, line in (("last", rows[-1]), ("first", rows[0])):
        if (
            len(line) > 380
            or not control.search(line)
            or re.search(
                r"\b(?:optimi[zs]e|minimi[zs]e|maximi[zs]e|solve|compute|estimate|forecast|build|fit|calculate|model|"
                r"select|choose|find|produce|add|propose|design|determine)\b|"
                r"另(?:求|算|需)|还要|之后|然后|并(?:算|求|计算|给出|建模)|再(?:推|算|求|拟合|预测)",
                re.sub(
                    r"(?:do not|don.t|without)\s+(?:re)?(?:solve|optimi[sz]e|compute|calculat\w*)",
                    "",
                    line,
                    flags=re.I,
                ),
                re.I,
            )
        ):
            continue
        narrow = bool(
            re.search(
                r"\b(?:only|just|do not solve|already (?:fixed|solved|complete)|no new|"
                r"unchanged|without solving|instead of solving|as given|no further)\b|"
                r"仅|只需|只要|只复核|不重|无须|无需|不要|原样|不允许",
                line,
                re.I,
            )
        )
        existing = bool(
            re.search(
                r"\b(?:this|given|approved|existing|previous|submitted|attached|our|provided) "
                r"(?:list|plan|table|result|answer|solution|forecast|assignment|order|schedule)\b|"
                r"已有|已给|原表|这份|现有|已定|给定",
                line,
                re.I,
            )
        )
        audit = bool(
            re.search(r"\b(?:verify|inspect|review|audit|check)\b|核查|复核|审核|检查", line, re.I)
        )
        copy = bool(
            re.search(r"\b(?:translate|proofread|rewrite|reformat)\b|翻译|润色|排版|改写|校对", line, re.I)
        )
        new_doc = bool(
            re.search(
                r"\b(?:memo|report|summary|letter|caption|press release|article|briefing)\b|备忘录|总结信|报告|来信|简报",
                line,
                re.I,
            )
        )
        if audit and (copy or new_doc):
            continue
        if narrow or existing or copy:
            role = "reuse" if audit else "writing"
        elif new_doc and boundary == "last" and _GOAL.search(rows[0]) and _DECISION.search(rows[0]):
            role = "mixed"
        else:
            continue
        # Another unquoted directive follows the table. Leave it for
        # independent review instead of suppressing it as an existing job.
        if boundary == "first" and re.match(
            r"(?i)^(?:then |also |now |next |please )?(?:solve|find|fit|"
            r"compute|calculate|choose|forecast|optimi[zs]e|design)\b|^(?:再|另|还|并|请)(?:求|算|拟合|预测|设计)",
            rows[-1],
        ):
            continue
        return dict(role=role, cue=line, basis="roster_instruction", boundary=boundary)
    return None


def discover(request):
    """Return a fresh, source-bound record for eligible single-decision prompts."""
    if not ENABLED or not isinstance(request, str):
        return None
    if roster_role(request):
        return None
    return _detect(body_scope(request))


def _detect(request):
    """Require a data roster, affirmative demand and distinct mathematical evidence."""
    if not 100 <= len(request) <= 80000 or "\n" not in request:
        # A single prose line with inline matrices may be a recurrence or
        # a bipartite matching. Keep the problem-specific routes in charge.
        return None
    if re.search(
        r"\b(?:do not|must not|cannot|never|avoid|without) (?:apply|employ|use|model|run|consider|rely on|use any|introduce)\b|"
        r"\bno (?:milp|miqp|integer (?:linear |quadratic )?programming|mip)\b|禁止采用|不准用|不得采用|不许用|不要用",
        request,
        re.I,
    ):
        return None
    if _SPLIT.search(request) or _REFUSAL.search(request) or _LIMIT.search(request):
        return None
    if re.search(
        r"\b(?:(?:model|method|solver|programming) (?:is )?(?:prohibited|forbidden)|avoid using|explain why|proof only|format only(?!,? not the (?:actual|real))|"
        r"only (?:recompute|repeat (?:the|this|our)|analy[sz]e|rephrase)|already (?:fixed|computed)|"
        r"do not (?:introduce (?!any new (?:ids|identifiers)|new (?:ids|identifiers))|choose|propose|calculate|reoptimi[zs]e)|"
        r"without (?:using|applying)|no new (?:decisions?|schedule|allocation|calculation))\b|"
        r"只核|只审|只需复查|只验|不得改变|无需求解|不要使用|不采用|不重排|复核原|已知解|只排版",
        request,
        re.I,
    ):
        return None
    if re.search(
        r"(?im)^(?:to\s*:|subject(?:/context)?\s*:|team,\s*$|dear\b|from\s*:|memo\s*:)|"
        r"\b(?:any (?:quantity|amount|level)|zero or more copies|unlimited copies|"
        r"continuous (?:levels?|decision|amounts?)|fractional (?:parts?|units?)|"
        r"how many (?:units|batches) of each|partial units|production mix)\b|"
        r"可取任意量|可重复购买|可多次选取|连续决策变量|可以拆分",
        request,
    ):
        # A production mix with variable intensity, a memo to a team, and an
        # unbounded multiplicity are outside the single-set classifier.
        return None
    masked = _QUOTED.sub(lambda m: " " * len(m[0]), request)
    content = masked
    roster = _record_view(content)
    ids = (
        {m[1] for m in _ROW_VALUE.finditer(request)} if re.search(r"(?m)^\s*[\[{]\s*$", request) else set()
    )
    # IDs attest only to the number of items. Do not let a schema or an
    # example response replace a visible objective, decision and relation.
    structured = len(ids) >= 4 and len(_ROW_VALUE.findall(request)) >= 5 and _COMBINE.search(content)
    if structured:
        roster += "\n" + "\n".join("  " + k + "," for k in sorted(ids))
    # The user may omit the output format entirely. Repeated rows and a
    # local combinatorial relation are an alternative way to identify a roster.
    has_ids = bool(_ROSTER.search(content))
    if not has_ids:
        rows = [
            line
            for line in roster.splitlines()
            if 3 <= len(line.strip()) <= 225
            and _RECORD.search(line)
            and not line.lstrip().startswith(("#", "//"))
        ]
        # Tables and edge lists often omit any mention of a return format.
        dense = (
            len(rows) >= 3
            and sum(bool(re.search(r"\b(?:\d+|[A-Z]\d*)\b|[0-9]+|→|[：|]", s)) for s in rows) >= 3
        )
        bounded = _COMBINE.search(content) or re.search(
            r"\b(?:[Ff]inish(?:es)?|[Aa]rrival|[Cc]omplete|[Tt]otal|[Cc]ost|[Ss]um|[Bb]oth|[Ss]core|"
            r"[Ll]east|[Mm]inimum|[Ll]argest|[Ee]very|[Ee]ach|[Mm]ost|[Nn]o one)\b|每项|任一|总共|总和",
            content,
        )
        if (
            not bounded
            or not _GOAL.search(content)
            or (len(_INCIDENCE.findall(roster)) < 3 and not dense and not structured)
            or re.search(
                r"(?im)^(?:subject\s*:|to\s*:|dear\b|memo\s*:|from\s*:)|"
                r"\b(?:continuous (?:variable|quantit|amount|levels?|volume|weight|company|allocation)\w*|linear programming|piecewise|proportions?|"
                r"divisible|fractional|capacity planning|how much of each|"
                r"per unit(?! of (?:delay|tardiness|lateness))|bounded variables?|how much to|split (?:quantity|amount) between|"
                r"unknown coefficients|per hour|uncertain scenarios?|expected value|assume .{0,12}random)\b|"
                r"分数|均值|比例|产能分配|连续变量|成本曲线|随机变量",
                content,
            )
        ):
            return None
    # A roster of independent records. Formatting, IDs and arbitrary long
    # narratives with only one number provide no mathematical support.
    obs = [r for r in roster.splitlines() if _RECORD.search(r) and len(r) <= 750]
    if (len(obs) < 3 and not (len(obs) == 2 and len(re.findall(r"\d+", content)) >= 7)) or (
        len(re.findall(r"\d+", content)) < 3
        and len(set(re.findall(r"\b[A-Z]\b", content))) < 4
        and not structured
    ):
        return None
    if re.search(
        r"\b(?:already (?:chosen|given|assigned)|current (?:allocation|plan|answer)|"
        r"allow\w* fractional|can be fractional|fractional variables|"
        r"decision variables? (?:are|is) continuous|continuous quantities|"
        r"explain the (?:rule|result)|review (?:my|our|their|an? existing|this)|only (?:show(?! up)|display|format)|"
        r"copy (?:the|this|these) (?:table|list|order)|check .{0,20}for errors|"
        r"do not (?:compute|create|change|alter|reassign|reorder|make)|no changes?|no reordering)\b|"
        r"只写|只改|核对已有|只允许连续量|可取小数|仅复述|不要重排|不要重算",
        content,
        re.I,
    ):
        return None
    if not (_GOAL.search(content) and _DECISION.search(content)):
        return None
    if re.search(
        r"\b(?:differentiate|derivative|marginal cost only|fixed groups|cost formula only|"
        r"ordered logit|nonlinear equation|known distribution|unsure whether|what went wrong|"
        r"as (?:a |an )?(?:example|counterexample)|independent sample|confidence interval|"
        r"fit (?:a|the) (?:line|model))\b|仅解释|只求上界|无需优化|作为示例|举个反例|仅作示例",
        content,
        re.I,
    ):
        return None
    if not has_ids and not re.search(
        r"\b(?:order(?:ing)?|select\w*|choos\w*|pick\w*|sequence|together|connections?|"
        r"combinations?|split|partition\w*|no two|adjacen\w*|numbered|exactly|once|at most one|at least one|"
        r"binary|decide which|connected|uninterrupted|steps?|durations?|start times?|stages?|overlap\w*|tags?|assigned?|assign\w*|each pair|each other|each one|"
        r"activat\w*|install\w*|separat\w*|links?|sites?|cover\w*|visit\w*|schedule\w*|"
        r"as many|fewest|arrang\w*|match\w*|identical|rectangular|share\w*|fixed.width|"
        r"connect\w*|loop|tour|routes?|round.trip|subset|sheet\w*|packing|cut\w*|fewer|single|reached)\b|"
        r"分配|排程|工序|选出|各自|不可拆|互斥|组合|序列|连通|网络|覆盖|排队|指派",
        content,
        re.I,
    ):
        return None
    if not has_ids and ("\\begin{" in content or re.search(r"\\\(|\\\)|\$\w+\$", content)):
        # Algebra-heavy requests need their own variable-domain interpretation.
        return None
    if len(content) > 4800:
        # A visible sentinel prevents a phrase across the gap from counting
        # as literal evidence. Spaces alone could fabricate such a phrase.
        content = content[:3200] + "\n" * (len(content) - 4800) + content[-1600:]
    choices = []
    for idx, (name, card, equation, check, pats) in enumerate(_RULES):
        proof = _assign(pats, content)
        if not proof or any(request[p["start"] : p["end"]] != p["text"] for p in proof):
            continue
        # Contrast goal clauses using prose only. Data column names may
        # describe offered inputs, not the quantity the client asks for.
        lead = content[:1000]
        paragraph = lead.split("\n", 1)[0]
        statement = paragraph if len(paragraph.strip()) >= 100 else lead
        if name in _SPECIFIC and not re.search(_SPECIFIC[name], content, re.I):
            continue
        if name == "permutation" and not re.search(
            r"\b(?:left|right|position\w*|sequence|ordering|"
            r"permutation|precedence|before|order of|every cut|all cuts|relative order|line up|every gap|single row|single .{0,10}line|single rail|lineup|order all|each gap|crossing|slice through|every split)\b|顺序|先后|排列|一排|次序",
            content,
            re.I,
        ):
            continue
        if name == "link_cover" and not re.search(
            r"\b(?:both ends?|edges?|stretches?|vertices|choose .{0,16}rooms?|junctions?|"
            r"either end|segments?|touch\w* relationship|pairs?|one .{0,10}end|endpoints?|links?|between two)\b|每条边|每一条边|端点",
            lead,
            re.I,
        ):
            continue
        if name == "complete_subgraph" and not re.search(
            r"\b(?:largest|biggest|larger|bigger|as many|maximi[sz]\w*|maximum|how many|"
            r"headcount|as large|how big|number of .{0,16}(?:select|chosen)|more .{0,15}the better|most)\b|最多|最大|尽可能多",
            lead,
            re.I,
        ):
            continue
        if name == "assignment" and not re.search(
            r"\b(?:assign\w*|match\w*|distributed|send|together|once|pairs?|pairing|place|exactly one|handed to)\b|指派|每个|分配",
            content,
            re.I,
        ):
            continue
        if (
            name == "siting"
            and re.search(
                r"\b(?:set|fixed|limited|maximum) number of (?:available |work |working )?(?:minutes|hours|days|slots)\b|工时上限",
                lead,
                re.I,
            )
            and not re.search(
                r"\b(?:open\w*|setup|installation|activate|startup|switch on)\b|启用|开设", lead, re.I
            )
        ):
            continue
        if (
            name == "permutation"
            and re.search(
                r"opposite (?:sides|teams|groups|sets|squads)|\bsplit .{0,21}into .{0,20}and |divide .{0,22}into two|分为两组",
                lead,
                re.I,
            )
            and not re.search(
                r"every .{0,14}(?:gap|split|cut|break)|every (?:gap|split|cut|break)|all cuts|每个切口",
                lead,
                re.I,
            )
        ):
            continue
        if name == "siting" and not re.search(
            r"\b(?:open\w*|installed|install\w*|facility|active|activat\w*|"
            r"depot\w*|site\w*|sites to|locations?|switch\w* on|selected stations?|startup|set number|"
            r"deploy\w*|staffed|leas\w*|limited number|keep running|to operate|bring online|put up|turn on|fixed number|rental fee|rent\w*|certain number|launch|stocked)\b|开设|启用|选址",
            content,
            re.I,
        ):
            continue
        if name == "load_packing" and not re.search(
            r"\bbins?\b|container\w*|pack\w*|specific lengths?|piece\w*|cutting|holds? (?:up to|at most)|"
            r"identical|same.sized|uniform|boxes|crates?|sizes?|cut\w*|length\w*|weigh\w*|容量|长度|物品|切割|箱子",
            content,
            re.I,
        ):
            continue
        if name == "complete_subgraph" and re.search(
            r"interfer\w*|incompatible|avoid\w* .{0,12}pair|no .{0,23}(?:in|on) two|"
            r"at most one|cannot .{0,14}together|direct conflicts|不能同选|禁止同时|互相干扰",
            content,
            re.I,
        ):
            continue
        if (
            name == "partition"
            and re.search(
                r"\b(?:finish times?|machine\w*|workstations?|duration|makespan|process\w* times?)\b|"
                r"机器|完工|工序|作业先后",
                lead,
                re.I,
            )
            and not re.search(
                r"set partition|subset of groups|bundles of .{0,15}jobs|候选作业组", lead, re.I
            )
        ):
            continue
        if name == "arrival_sum" and re.search(
            r"pick.?up.{0,30}(?:before|preced)|(?:service|appointment|required|scheduled|time|visiting) windows?|deadline|pick.?up .{0,20}drop.off|arrival time ranges?|取货|取送|时间窗",
            lead,
            re.I,
        ):
            continue
        if name == "budget_coverage" and not re.search(
            r"union|up to|at most|fixed number|only .{0,15}few|\blimit\w*|limit of|at least once|budget|count\w* .{0,18}once|the cap|cap on|a few|"
            r"number of .{0,12}(?:distinct|unique)|并集|最多|至多|预算",
            content,
            re.I,
        ):
            continue
        if name == "weighted_selection" and (
            re.search(
                r"\b(?:at least|exactly|at most) (?:\d+|two|three|four) (?:different|distinct|types?)|至少.{0,6}种",
                lead,
                re.I,
            )
            or (
                re.search(r"\bbudget\b|预算", lead, re.I)
                and re.search(
                    r"\b(?:weight (?:must|limit|capacity)|no heavier|maximum (?:volume|weight)|"
                    r"total weight .{0,24}(?:cannot|maximum|must|at most))\b|总重量.{0,12}上限|限重",
                    lead,
                    re.I,
                )
            )
        ):
            continue
        if name == "weighted_selection" and not re.search(
            r"once|distinct|subset|budget|capacity|weight limit|combined weight|allowance|maximum volume|occup\w*|overfl\w*|thickness|either in or out|独立|限重|预算|只选|子集",
            lead,
            re.I,
        ):
            continue
        if name == "pair_route" and not re.search(
            r"\b(?:path|segments?|one.way|arcs?|directed|single chain|single route|straight sequence|itinerary)\b|路径|有向|弧段",
            content,
            re.I,
        ):
            continue
        if (
            name == "siting"
            and re.search(r"\b(?:vehicles?|trucks?|vans?|fleet)\b", lead, re.I)
            and re.search(r"\b(?:routes?|visits?|deliver\w*|depot)\b", lead, re.I)
            and not re.search(
                r"\b(?:opening (?:fee|cost)|which (?:depots|warehouses|facilities) to open|install\w*)\b",
                lead,
                re.I,
            )
        ):
            continue
        if (
            name == "workshop"
            and re.search(
                r"(?i)\b(?:per unit|unit profit|number of units|production plan|how many .{0,16}produce)\b",
                lead,
            )
            and not re.search(
                r"\b(?:schedul\w*|start (?:time|date)|completion time|makespan)\b", lead, re.I
            )
        ):
            continue
        if name == "siting" and re.search(
            r"\b(?:fleet of routes|return to|comes? back|visit every|loop|trips from|circuit|one trip)\b",
            lead,
            re.I,
        ):
            continue
        if name == "tree_design" and re.search(
            r"\bvisit(?:ing|ed|s)?\b|travell?\w* through|flow .{0,12}capacity|访问|限流", lead, re.I
        ):
            continue
        if name == "domination" and not re.search(
            r"next to|beside|connected (?:to|by)|borders?|directly with|\bneighbou?r\w*|adjacent|one step|direct link|itself and|itself or|邻居|邻接|自身或",
            content,
            re.I,
        ):
            continue
        if (
            name == "assignment"
            and re.search(r"\b(?:operation|station|machine|equipment|shop)s?\b", lead, re.I)
            and re.search(
                r"start times?|one job at a time|at (?:the )?same time|non.overlap|不能同时|空闲时间",
                lead,
                re.I,
            )
        ):
            continue
        if name == "complete_subgraph" and re.search(
            r"sum of (?:all |the )?distances|assigned to|dissimilar\w*|diversity|pairwise difference|"
            r"reach\w* from|reachable|distance matrix|pair of locations|one .{0,12}per .{0,14}and one|"
            r"各自分配|差异总和|连通性",
            content,
            re.I,
        ):
            continue
        if name == "domination" and not re.search(
            r"adjacen\w*|neighbou?r\w*|borders?|directly with|connected by|beside|next to|neighbou?r with|edge|directly linked|共边|相邻|邻接",
            content,
            re.I,
        ):
            continue
        score = (
            len(pats)
            + _PRIORITY.get(name, 0)
            + _refinement(name, content)
            + _objective_support(name, statement)
        )
        if re.search(_BONUS.get(name, r"(?!)"), content, re.I):
            score += 4
        if re.search(_BONUS.get(name, r"(?!)"), lead, re.I):
            score += 2
        score += sum(bool(p.search(lead)) for p in pats) / len(pats)
        choices.append(
            (
                score,
                -idx,
                dict(
                    name=name,
                    card_id=card,
                    formulation=equation,
                    test=check,
                    fragments=proof,
                    source_sha256=DIGEST,
                ),
            )
        )
    if not choices:
        return None
    choices.sort(reverse=True)
    best = choices[0][2]
    if not has_ids:
        # Do not infer discreteness just from tables with resource bounds.
        essentials = {
            "load_packing": r"\b(?:pack\w*|bins?|crates?|boxes|cut\w*|identical|uniform|slic\w*|number of .{0,14}used)\b|装入|分箱|切割",
            "set_cover": r"\b(?:cover\w*|bundles?|enable\w*|at least one|reaches?|any one|every .{0,13}(?:included|reached)|all .{0,19}reach)\b|至少一个|覆盖",
            "budget_coverage": r"\b(?:union|reach\w*|cover\w*|distinct|unique|different .{0,22}as possible|"
            r"count .{0,14}once|limited number)\b|并集|触达|覆盖",
            "workshop": r"order of|\b(?:batch|timing|order|sequence|jobs?|tasks?|steps?|operations?|stages?|durations?|start times?|time units?|"
            r"at once|at a time|overlap\w*|schedu\w*)\b|工序|步骤|作业",
            "weighted_selection": r"subset|once|or out|in or out|weight limit|budget|choose which|knapsack|"
            r"items?|weight allowance|one.of.a.kind|no repeat|at most one|thickness|selected|duplicates?|whole|限重|预算|物品",
            "partition": r"assigned to one|cover\w*|exactly one|one .{0,12}(?:only|alone)|preplanned|one assigned|single chosen|just one|one chosen|every .{0,29}in (?:just |only )?one|one and only one|one .{0,14}only|"
            r"(?:sets?|groups?|bundles?) .{0,14}(?:contain|include|cover)|exactly once|恰好一次",
        }
        if best["name"] in essentials and not re.search(essentials[best["name"]], content, re.I):
            return None
    # Disclose other structures supported by the same text. Ties still need
    # a comparison of constraints and are never a probability of correctness.
    best["alternatives"] = [
        dict(name=v["name"], card_id=v["card_id"], test=v["test"], tied=(s == choices[0][0]))
        for s, _, v in choices[1:4]
    ]
    return best


def propose(row, proposal, cards, table, make_card):
    if (
        not proposal
        or row["work_review"] not in {"CANDIDATES", "MANUAL_REVIEW"}
        or row["forecast_review"] == "INSUFFICIENT"
        or row["kind"] != "unspecified"
        or any(
            row.get(k)
            for k in (
                "output_types",
                "communication_output",
                "split_review",
                "knowledge_gaps",
                "physical_baselines",
                "target_conflicts",
                "operation_conflicts",
                "structure",
                "declared_facts",
                "excluded_methods",
                "dependencies",
                "acceptance",
                "source_anchor",
                "deliverables",
                "mentions",
            )
        )
    ):
        return
    cid = proposal["card_id"]
    # A finite calculation by exhaustive enumeration can be requested as
    # an independent reference result. Keep the optimization as a contrast.
    op = row.get("operator_review", {})
    if op.get("card_id") == "opt-independent-check" and op.get("strength") == "direct":
        return
    if cid not in cards:
        return
    linked = [m for r in row["routes"] for m in r["candidates"] if m["card_id"] == cid]
    before = row["comparison_order"]
    current = next((x for x in before if x["card_id"] == cid), None)
    if (
        any(m["disposition"] == "REJECTED" for r in row["routes"] for m in r["candidates"])
        or any(t.get("upstream_task") for t in row["routes"])
        or (linked and not current and any(v["role"] != "lookup_only" for v in linked))
    ):
        return
    # A large planning brief may combine a timetable or a choice set
    # with an explicit mathematical scope that must not be overwritten.
    if (
        before
        and before[0]["card_id"] != cid
        and (
            before[0]["topic"]
            in {
                "calendar-action",
                "staggered-adoption",
                "intervention",
                "review-selection",
                "same-ballots",
                "frontier-switch",
                "analytic-inverse",
                "paired-lag",
                "hourly-paths",
            }
            or any(m.get("limited_to") == "idealized_local_relation" for m in before)
        )
    ):
        return
    decision = dict(proposal)
    need = {
        "opt-milp": ["integer_decisions", "linearizable"],
        "opt-miqp": ["integer_decisions", "quadratic_form"],
        "disc-label-span": ["link_separations", "span_objective"],
        "disc-knapsack": ["one_resource"],
    }[cid]
    notice = "尚须按对象、单位和计价方向重建约束，再用一个可复算的反例核查。"
    if current:
        if current["role"] != "candidate":
            return
        merged = list(dict.fromkeys([*current["missing"], *(table["facts"][k] for k in need), notice]))
        item = dict(current, missing=merged, disposition="CONDITIONAL")
        for r in row["routes"]:
            if r["topic"] == current["topic"]:
                for c in r["candidates"]:
                    if c["card_id"] == cid and c["role"] == "candidate":
                        c.update(missing=list(merged), disposition="CONDITIONAL")
    else:
        m = make_card(cards[cid], need, {}, "candidate", table["facts"])
        m["missing"].append(notice)
        m.update(limited_to="discrete_formulation", disposition="CONDITIONAL")
        topic = "discrete-" + decision["name"]
        item = dict(topic=topic, **m)
        row["routes"].append(
            dict(
                topic=topic,
                patterns=[],
                matched=[z["text"] for z in decision["fragments"]],
                output_types=[],
                upstream_task=None,
                candidates=[m],
                first_check=decision["test"],
                baseline=cards[cid]["baseline"],
                fallback=(
                    " ".join(cards[cid]["fallback"])
                    if isinstance(cards[cid]["fallback"], list)
                    else cards[cid]["fallback"]
                ),
            )
        )
    decision.update(conditions=need, previous_first=before[0]["card_id"] if before else None)
    row["decision_structure"] = decision
    row["comparison_order"] = [item, *(s for s in before if s["card_id"] != cid)]
    row["work_review"] = "CANDIDATES"
    row["gaps"] = [s for s in row["gaps"] if "未匹配到结构化路线" not in s and "未匹配到模型路线" not in s]
    row["gaps"].append(notice)
