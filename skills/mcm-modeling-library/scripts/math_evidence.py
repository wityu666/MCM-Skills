"""Ground a potential primary method in independent pieces of the actual request.

Each entry describes a conjunction of mathematical cues. Each clause
represents part of the mathematics (observed object, operator, constraint
or target). All clauses must have distinct, non-overlapping witnesses in a
small span. No inferred fact is promoted to a confirmed input.
"""

import re
from collections import Counter, defaultdict
from functools import lru_cache
from math import log
from pathlib import Path
import hashlib
import json

# card | extra required facts | evidence group 1 | evidence group 2 | ...
# ' / ' separates groups and '|' separates alternatives inside a group.
# The parser never constructs expressions from user text.
SOURCE = Path(__file__).resolve().parents[1] / "assets" / "method-relations.txt"
_RULE_BYTES = SOURCE.read_bytes()
RULE_DIGEST = hashlib.sha256(_RULE_BYTES).hexdigest()
_RULES = _RULE_BYTES.decode("utf-8")
# Disambiguation applies to this recognition layer only. A separate
# deliverable or a user's required method still needs its own review.
_VETO = {
    "opt-miqp": r"continuous (?:QP|relaxation)|relax integrality|ignore (?:the )?(?:binary|integer|integrality)|all (?:already |remain )?(?:open|running)|no (?:new )?(?:fixed charge|binary|integer)|quadratic constraints?|仅求松弛|只求连续|开关已定|全部已开启|无需整数|二次约束",
    "eval-indicator-transforms": r"do not (?:re.?scale|normalize|normalise|transform)|no (?:re.?scaling|normalization)|不可归一|禁止缩放|不(?:要|得|许)重新归一",
    "stat-competing-incidence": r"no other (?:event|outcome).{0,12}(?:prevent|preclud)|there (?:are|is) no competing|without competing events|不存在竞争|无竞争事件|没有其他事件",
    "disc-mincost-flow": r"开机费|只有开机|启用费|固定启动|固定启用|开通费用|fixed (?:opening|activation|setup) (?:charge|cost|fee)|startup fee|(?<!no )(?<!without )fixed.charge",
    "stat-risk-set": r"(?:互斥|竞争).{0,15}(?:原因|故障|结局)|competing (?:events?|causes?|outcomes?)|continuous (?:expansion|growth) rate|(?:扩展|增长|新增)速率.{0,22}(?:未占|尚未覆盖|饱和)",
    "num-piecewise-linear": r"penaliz|penalis|smoothness penalt|squared differences|正则|惩罚|差的平方和|差值平方",
    "stat-all-distinct": r"不重复抽|抽.{0,12}不重复|不放回|无放回|without replacement|all different costs|no two adjacent|distinct (?:treatments?|costs?)",
    "sim-station-chain": r"(?<!nobody is )(?<!no one is )(?<!none are )(?<!never )(?<!not )turned away|turns away|leaves? immediately|\b(?:finite|limited) (?:capacity|waiting room|queue)|满员离开|(?<!不会)拒绝进入|无处等待|有限排队空间",
    "ts-calendar-paths": r"误差控制|每小时.{0,6}(?:以内|容差)|within (?:one|a) unit per hour",
    "disc-time-expanded-flow": r"cannot save (?:unused|idle) capacity|fluid queue|连续排队|不能储存剩余产能",
    "ctrl-kalman-linear": r"(?:noiseless|noise.free|exact) (?:measurements?|position readings?|readings?|observations?)|(?:观测|读数|测量)(?:完全)?无误差|无噪声(?:读数|测量|观测)|sequence of (?:hidden |operating )?(?:states|modes)|状态序列|完整工况|整条最可能",
    "ml-gaussian-mixture": r"random (?:intercept|slope)|partial pooling|random effects|mixed.effects|随机截距|随机斜率",
    "inverse-nonlinear-calibration": r"even without noise|even if .{0,10}noiseless|cannot distinguish|没有噪声|能否.{0,12}唯一确定|灵敏度列",
    "sim-monte-carlo": r"不放回|不重复|无放回|without replacement|分层|类内等概率|不(?:会|许)?重复抽",
    "disc-floyd": r"brokerage|betweenness|paid (?:for )?once|all pairs of sensors are linked|次数占比|中介中心性|只付一次",
    "disc-bellman-ford": r"非负权|无负边|没有负边|non[- ]?negative|no negative (?:edge|weight)",
    "disc-dijkstra": r"(?<!non)(?<!non-)(?<!non )negative (?:edge|weight)|(?<!非)(?<!无)负权边",
    "disc-knapsack": r"(?<!不)可拆分|允许拆开|可取部分|fractional (?:item|knapsack)|splittable|allow.{0,16}fractions? of",
    "mech-logistic-growth": r"(?<!无)(?<!没有)(?<!忽略)(?<!不含)(?<!不考虑)捕食|每代更新|(?<!no )(?<!without )(?<!ignoring )(?<!neglecting )(?<!absence of )predat|discrete generations?|holding tank|service capacity|tank large enough|排队积压",
    "mech-steady-bar": r"transient|time step|瞬态|非稳态|时间步",
    "opt-scenario-cvar": r"without probabilities|no (?:joint |scenario )?probabilities|不设概率|未知概率|概率未知|无概率|不给概率|不.{0,9}报概率|不愿.{0,8}概率|不使用概率",
    "ts-seasonal-naive": r"没有周期|无周期|无季节性|no (?:cycle|seasonality|repeating pattern)",
    "sim-mm1": (
        r"\b(?:two|three|four|multiple|several|many|parallel|[2-9]\d*)\s+"
        r"(?:(?:identical|parallel|busy|independent|service|rental|available|staffed|repair|checkout) ){0,3}"
        r"(?:clerks?|counters?|servers?|agents?|booths?|tellers?|cashiers?|desks?)\b|"
        r"(?:两|三|四|[2-9])(?:个|台|处|名|位)?(?:相同|并行|独立|同速|并列){0,2}(?:柜台|服务台|服务员|收银员|窗口)|"
        r"(?<!in)finite (?:capacity|queue|waiting room|system size)|capacity limit|limited (?:room|space|capacity)|"
        r"waiting (?:places|seats|slots)|turned away|turns? away|arrivals? (?:are )?(?:blocked|refused|rejected|lost)|"
        r"(?:at most|maximum of|only space for).{0,22}(?:may wait|can wait|in the system|waiting)|"
        r"多个窗口|两名服务|两位服务|多个服务|多服务台|有限(?:等候|容量|排队空间)|容量有限|"
        r"最多.{0,9}(?:人等候|排队|容纳|人等待|人留在)|满员|劝返|拒绝进入|满时离开|满则拒收"
    ),
    "ctrl-lqr-discrete": r"(?<!in)finite[ -]horizon(?! is infinite)|time.varying feedback|有限时域|限定期数",
    "stat-bradley-terry": r"allow(?:s)? ties|including draws|允许平局",
    "stat-wls": r"(?<!un)equal (?:precision|variance|influence|weights?)|same precision|same variance|common variance|homoscedastic|等权|(?<!异)同方差|方差相同|精度相同",
    "stat-bootstrap": r"不放回|无放回|without replacement",
    "game-stackelberg": r"cannot (?:see|observe) (?:the )?(?:other|actual|opponent)|"
                        r"(?:choose|move|act) simultaneously|同时(?:出手|选择|行动)|无法观察对方",
    "sig-box-counting": r"flow rate|mass per second|流率|流速|质量流量",
    "ctrl-arx-identification": r"non.linear|nonlinear|非线性|neural|神经网络",
}


# Short English tokens require a word boundary where they are easily
# confused with nouns inside another word. Longer stems cover inflections.
def _compile(p):
    parts = []
    for s in p.split("|") if "(" not in p else [p]:
        if re.fullmatch("[a-zA-Z]{1,4}", s):
            s = r"(?<![a-zA-Z])" + s + r"(?![a-zA-Z])"
        parts.append(s)
    # Match inflected stems, but never read "ratio" from inside "operation".
    return re.compile(r"(?:(?<![a-zA-Z])(?=[a-zA-Z])|(?=[^a-zA-Z]))(?:" + "|".join(parts) + r")", re.I)


def _load(source):
    result = []
    for line in source.splitlines():
        if not line or line.startswith("#"):
            continue
        header, *groups = line.split(" / ")
        name, *facts = header.split()
        if not 2 <= len(groups) <= 8 or not all(groups) or any(p.search("") for p in map(_compile, groups)):
            raise ValueError("Each mathematical relation needs two to eight cues: " + name)
        result.append((name, tuple(facts), tuple(map(_compile, groups))))
    return tuple(result)


_EXACT, _SEP_LINE, _ADDITIONAL = _RULES.partition("# [alternative-wording]")
if not _SEP_LINE:
    raise ValueError("Missing boundary between specific and broader cues")
_PLAIN, _OPS_LINE, _OPS = _EXACT.partition("# [explicit-operations]")
if not _OPS_LINE:
    raise ValueError("Missing operation section")
STANDARD = _load(_PLAIN)
_GENERAL, _CUT, _OBJECTIVES = _OPS.partition("# [target-first]")
TARGETS = _load(_OBJECTIVES)
if not _CUT or not TARGETS:
    raise ValueError("Missing target-led relations")
OPERATIONS = _load(_GENERAL) + TARGETS
if not OPERATIONS or any(len(g) < 3 for _, _, g in OPERATIONS):
    raise ValueError("Operation evidence must have at least three independent groups")
SPECIFIC = STANDARD + OPERATIONS
_TARGET_ROWS = {id(entry) for entry in TARGETS}
_OPERATION_ROWS = {id(row): j for j, row in enumerate(OPERATIONS, 1)}
BROAD = _load(_ADDITIONAL)
RULES = SPECIFIC + BROAD
VETO = {k: re.compile(v, re.I) for k, v in _VETO.items()}
# A helper and a hosted model must not become a new primary just because
# their mathematical properties are mentioned in a question.
AUXILIARY = {
    "ml-boosting-components",
    "ml-preprocessing-validation",
    "ml-tabpfn4",
    "ts-chronos3",
    "opt-independent-check",
    "sim-calendar-replay",
    "mech-normal-impact",
    "mech-connected-inundation",
    "mech-heat-triangle",
    "mech-specular-reflection",
    "mech-shear-erosion",
}
# A short cue may be absent from broad routes. Use the direct target's
# prerequisites, and never silently relax a current route's conditions.
EXTRA = {
    "sig-ica": ("named_sources",),
    "ml-association-apriori": ("transaction_units",),
    "stat-pls": ("common_covariance",),
    "stat-panel-fixed-effects": ("grouping",),
    "sim-mdp": ("scenario_probabilities",),
    "disc-flow": ("divisible_or_integral",),
    "disc-knapsack": ("one_resource",),
    "stat-capacity-cutoff": ("complete_binary",),
    "ctrl-arx-identification": ("measured_delay",),
    "stat-choice-logit": ("labels",),
    "ts-paired-lags": ("forecast_clock",),
    "sim-finite-capacity": ("markov_queue",),
    "mech-logistic-growth": ("carrying_law",),
    # A generic reading of a task must not restore a more specific
    # procedure after a user has explicitly rejected its assumptions.
    "num-spline": ("observation_grid", "spline_boundary"),
    "sim-mm1": ("single_server", "markov_queue"),
    "opt-miqp": ("integer_decisions", "quadratic_form"),
    "num-piecewise-linear": ("observation_grid",),
    "disc-bellman-ford": ("signed_reach",),
    "disc-matching": ("bipartite_pairs",),
    "stat-bradley-terry": ("repeated_pairs",),
    "ts-arima": ("stationary_changes",),
    "ts-arma": ("regular_clock",),
    "ts-vecm": ("series_relation",),
    "ml-hierarchical-clustering": ("feature_matrix",),
    "ml-kmeans": ("feature_matrix",),
    "ml-dbscan": ("feature_matrix",),
}
# Match a finite neighbourhood in the original wording. Separately numbered
# questions and paragraphs cannot contribute complementary halves of a rule.
_SEP = re.compile(r"\f|\n\s*\n|(?:^|\n)\s*(?:\d+[.)、](?!\d)|[A-Z][.)]|第[一二三四五六七八九十\d]+问)")
_NEGATED = re.compile(
    r"(?:no|never|without|avoid|ignore|excluding|not using|do not use|not a|do not need)\s+(?:any |an? |the )?$|"
    r"(?:不采用|不能采用|不使用|不做|禁用|不考虑|忽略|不需要|未给出|不要求|不允许|禁止使用)$",
    re.I,
)


def _witness(text, patterns, start):
    """Smallest span containing disjoint evidence for every relation group.

    At a new left endpoint, keep for each group subset only the completed
    assignment that started latest. It dominates all earlier ones for every
    future extension. Process each interval once per subset, never enumerating
    the Cartesian product of phrases or limiting the scan to early hits.
    """
    from heapq import heappush, heappop

    hits = []
    for position, pat in enumerate(patterns):
        before = len(hits)
        for hit in pat.finditer(text):
            if not _NEGATED.search(text[max(0, hit.start() - 30) : hit.start()]):
                hits.append((hit.start(), hit.end(), 1 << position))
        if len(hits) == before:
            return None
    full = (1 << len(patterns)) - 1
    ready = {0: ()}
    waiting = []
    best = None
    for i, j, bit in sorted(hits):
        while waiting and waiting[0][0] <= i:
            _, mask, picked = heappop(waiting)
            old = ready.get(mask)
            if old is None or picked[0][0] > old[0][0]:
                ready[mask] = picked
        for mask, chosen in ready.items():
            if mask & bit:
                continue
            first = chosen[0][0] if chosen else i
            span = j - first
            if span > 525:
                continue
            picked = chosen + ((i, j),)
            mask |= bit
            if mask == full:
                entry = (span, picked)
                if best is None or entry < best:
                    best = entry
            else:
                heappush(waiting, (j, mask, picked))
    if best is None:
        return None
    return [dict(text=text[i:j], start=start + i, end=start + j) for i, j in best[1]]


def observe(request, *, rules=RULES, provenance=None):
    """Evidence by card. Excerpts refer to the exact unnormalized input."""
    found = {}
    # Record the actual winning row. A later, longer alternative for the
    # same card must also replace the previous evidence reference.
    operations = _OPERATION_ROWS if provenance is not None else {}
    prev = 0
    for stop, origin in [*(m.span() for m in _SEP.finditer(request)), (len(request), len(request))]:
        text = request[prev:stop]
        if text.strip():
            for entry in rules:
                cid, facts, patterns = entry
                if cid in VETO and VETO[cid].search(text):
                    continue
                proof = _witness(text, patterns, prev)
                if proof and (cid not in found or len(proof) > len(found[cid][1])
                              or (id(entry) in _TARGET_ROWS and len(proof) == len(found[cid][1])
                                  and set(facts).issuperset(found[cid][0]))):
                    found[cid] = (facts, proof)
                    if provenance is not None:
                        provenance.pop(cid, None)
                        if id(entry) in operations:
                            provenance[cid] = {
                                "operation_row": operations[id(entry)],
                                "output_first": id(entry) in _TARGET_ROWS,
                                "rule_sha256": RULE_DIGEST,
                                "confirmed_groups": len(proof),
                                "required_groups": len(patterns),
                            }
        prev = origin
    return found


# A solver subproblem or a background mechanism can be a useful check
# without being the answer to the requested endpoint. Suppress only
# single-target conflicts. Mixed tasks require separate evidence.
def target_conflicts(request):
    if not request or _SEP.search(request.strip()) or re.search(
        r"separately|also (?:find|derive|calculate|solve|compare)|both steady and|"
        r"additionally|two tasks|另(?:求|算|计算|行)|同时(?:求|计算|比较)|分别求|再求", request, re.I
    ):
        return {}
    def has(p):
        return re.search(p, request, re.I) is not None
    blocked = {}
    if VETO["ctrl-lqr-discrete"].search(request) and not has(
        r"infinite[ -]horizon|indefinite|not (?:a )?finite[ -]horizon|无限时域|并非有限时域|非有限时域"
    ):
        blocked["ctrl-lqr-discrete"] = "定长终端问题须查终值代价与逐时反馈。不能直接套用无限时域的定常增益。"
    if has(r"\b(?:only (?:solve|calculate|compute|find|give) (?:the )?continuous relaxation|"
           r"continuous relaxation only)\b|仅求连续松弛|只求连续松弛"):
        for cid in ("opt-miqp", "opt-milp"):
            blocked[cid] = "本问只求连续松弛。保留原问题的约束与目标，实际整数方案不在本问交付范围。"
    if (
        has(r"\b(?:observations?|measurements?|readings?|sensors?)\b|观测|读数|传感器|测量")
        and has(r"\b(?:noise|noisy|errors?|uncertainty|variance|gaussian)\b|噪声|误差|不确定|方差|高斯")
        and has(
            r"after (?:each|every) (?:new )?(?:reading|observation|measurement)|"
            r"(?:using|given|conditioned on) (?:only )?(?:the |all )?(?:readings|measurements|observations)"
            r".{0,30}(?:so far|to date|to this point)|posterior (?:state|mean)|"
            r"每次(?:新)?(?:测量|观测|读数)后|根据.{0,12}(?:测量|观测|读数).{0,14}(?:更新|修正)|后验(?:状态|均值)"
        )
        and not has(r"first passage|barrier|crossing|unconditional|首达|穿越|无条件")
    ):
        blocked["sim-brownian"] = "要求给定历次观测后的估计。独立增量的无条件模拟没有测量更新。"
    if (
        has(r"unit[- ](?:norm|length|vector)|norm (?:of |equal to |is )?(?:1\b|one\b)|"
            r"单位(?:长度|向量|方向|范数)|(?:长度|范数)(?:为|等于|取|=)\s*(?:1(?![\d.])|一)")
        and has(r"project(?:ion)?|reconstruct|direction|eigenvector|投影|重建|方向|特征向量")
        and has(r"reconstruct|(?:retain|preserve|explai\w*|largest|maximi\w*).{0,18}varianc|重建|还原|保留.{0,14}(?:变异|方差)|协方差")
    ):
        blocked["opt-qp"] = "方向的单位范数等式是二次约束。先核重建、保留方差或协方差目标，不能直接当线性约束凸二次规划。"
    if (
        has(r"(?:constant|stationary|optimal|state)[- ]feedback (?:gain|law)|反馈增益|定常反馈|状态反馈律")
        and has(r"\b(?:infinite|indefinitely|forever)\b|无限时|无穷时|无限期")
        and not has(r"receding horizon|predictive control|滚动优化|滚动时域|预测控制")
    ):
        blocked["opt-qp"] = "无限时域要求反馈律和闭环稳定性，单次有限维二次优化不能据此给出所求律。"
    if (
        has(r"after (?:the )?(?:heating (?:stops|ends)|power.off|shutdown|switch.off|shut.off)|"
            r"(?:switched|turned|shut) off|断电后|停热后|关断后|停止加热后|切断.{0,6}后|热源关闭后")
        and has(r"\b(?:seconds?|minutes?|hours?)\b|(?:\d|[一二两三四五六七八九十百])\s*(?:s\b|min\b|秒|分钟|小时)|降至|冷却|cooling")
        and has(r"thermal|diffusiv|temperatur|heat|导热|温度|热扩散")
        and not has(r"(?:new|final) (?:equilibrium|steady)|最终平衡|新的?稳态|达到稳态后")
    ):
        blocked["mech-steady-bar"] = "关停后有限时刻需要初值和热扩散率，原热源的稳态解仅能描述关停前的条件。"
    if (
        has(r"(?:may|can|allowed to) (?:be )?(?:reused?|repeat|serve again|work (?:on )?multiple)|"
            r"without (?:a )?reuse limit|允许复用|可以重复选|可重复(?:使用|选择|上场|排班)|可连(?:续)?上多|可多次(?:选用|安排)")
        and has(r"no (?:shared|total|switching|overall|changeover)|no limit on (?:total|reuse)|"
                r"(?:没有|无|不限).{0,4}(?:总工时|共享|总量|次数|切换|换班|跨期)")
        and not has(r"at most once|only once|without replacement|只能一次|只能选一次|不可重复|不得重复|至多.{0,5}一次")
    ):
        blocked["disc-matching"] = "允许跨期复用，单次一对一指派会删掉可行安排。另查总量、期际转移和切换代价。"
    if (
        has(r"\bno (?:clear |repeating )?(?:seasonal (?:cycle|component|pattern)|seasonality)\b|"
            r"\bno (?:gaps?|trend) or seasonal cycle\b|(?:没有|无|不含)(?:任何|明显)?季节(?:性|周期|项)")
        and has(r"\b(?:forecast|predict|estimate|fit)\b|预测|预报|拟合")
        and not has(r"(?:compare|benchmark|baseline|sensitivity|test against)|基准|对比|比较|对照")
    ):
        reason = "明确无季节项。先核均值方程与创新项，不能由数据频率推断季节性。"
        blocked.update({"ts-seasonal-naive": reason, "ts-sarima": reason, "ts-calendar-paths": reason})
    if (has(r"same (?:bin|container)|cannot (?:share|coexist)|不能同箱|禁止同组|不能同时入选")
            and has(r"fixed (?:cost|charge)|activation|启用|开箱|固定(?:成本|费|分)")
            and not has(r"relax|omit the|ignor|松弛|忽略|放宽")):
        blocked["disc-knapsack"] = "存在互斥和启用条件。单个可加资源的递推只能另作放松对照。"
    return blocked


def operation_denials(request, facts):
    """Only apply a rejected premise to the operation for which it was required.

    Example: a false observation grid vetoes quadrature of measured rates.
    It is irrelevant to integrating a specified analytic function. Never
    inherit evidence from another question or infer a positive fact.
    """
    false = {k for k, v in facts.items() if v is False}
    if not false or not isinstance(request, str):
        return {}
    failed = defaultdict(set)
    for rule in OPERATIONS:
        cid, prerequisites, _ = rule
        items = false.intersection(prerequisites)
        if items and observe(request, rules=(rule,)):
            failed[cid].update(items)
    return {key: sorted(failed[key]) for key in sorted(failed)}


# Do not treat the occurrence of a word in one example as a model decision.
# Independently index the inputs, output and mathematical parts of each card.
# The example is one more source of wording. No model weights are required.
class _EvidenceIndex:
    def __init__(self, catalog, examples):
        from related_questions import terms

        records = json.loads(catalog)["cards"]
        cards = {v["id"]: v for v in records}
        phrases = (
            json.loads(examples)["examples"]
            if examples is not None
            else [dict(id=key, zh="", en="") for key in cards]
        )
        ex = {v["id"]: v for v in phrases}
        if len(cards) != len(records) or set(cards) != set(ex) or len(ex) != len(phrases) or not cards:
            raise ValueError("Incomplete or duplicate bilingual relationship entry")
        inv = defaultdict(list)
        sizes = Counter()
        for name, card in cards.items():
            inputs = terms(" ".join(card["minimum_data"] + card["assumptions"]))
            goal = terms(card["name"] + " " + card["purpose"] + " " + " ".join(card["aliases"]))
            wording = terms(ex[name]["en"] + " " + ex[name]["zh"])
            for token in sorted(inputs | goal | wording):
                scale = 1.0 if token in goal else 0.83 if token in wording else 0.43
                inv[token].append((name, scale))
                sizes[name] += scale
        self.inv = {
            k: [
                (a, b * (0.6 + log((len(cards) + 1) / (len(v) + 1))) ** 1.45 / (sizes[a] ** 0.28))
                for a, b in v
            ]
            for k, v in inv.items()
        }
        self.hash = hashlib.sha256(catalog + (examples or b"")).hexdigest()

    def match(self, text):
        from related_questions import terms

        s = Counter()
        words = defaultdict(set)
        for a in sorted(terms(text)):
            for k, weight in self.inv.get(a, ()):
                s[k] += weight
                words[k].add(a)
        return {k: (j, s[k], len(words[k])) for j, k in enumerate(sorted(s, key=lambda x: (-s[x], x)), 1)}


@lru_cache(maxsize=1)
def _bundle():
    d = Path(__file__).resolve().parents[1] / "assets"
    return _EvidenceIndex((d / "catalog.json").read_bytes(), (d / "question-examples.json").read_bytes())


# Exclude vague language, false positives and method classes which must
# first pass specialized fact checks. No value is read from the prompt ID.
_WEAK = re.compile(
    r"^(?:each|every|one|more|time|then|step|after|per |other|costs?|total|orders?|average|mean|"
    r"predict|model|design|estimate|forecast|next|series|future|past|actions?|results?|data|"
    r"through|maximum|minimum|stops?|value|state|proportions?|amounts?|variance|errors?|"
    r"weeks?|days?|periods?|hours?|daily|later|least|case|price|solution|matrix|readings?|independent|"
    r"the|control|rate|changes?|column|sums?|random|group|probabilit|weight|class|unknown|loss|"
    r"每个|一次|单位|目标|求解|最少|最低|最高|固定|时间|全部|总和|平均|收益|最多|金额|数据|得分|选择|"
    r"判断|实际|计算|结果|其他|概率|已知|未来|一次|需要|最大|最小|上限|系数|比较|比例|区间|误差|行|列|总数|"
    r"变化|不同|可选|需求|约束|权重|价格|分数|独立|成本|费用|样本|各自|每周|抽样|随机|估计|预测|次数|正态|模型)$",
    re.I,
)


def _partial(row, request, complete, cards):
    """Allow a conditional alternative only with two operation/constraint clues
    plus separately computed index support. Report matched and required counts.
    """
    if (
        bool(complete)
        or len(request) < 32
        or (len(row["comparison_order"]) > 1 and len(request) < 80)
        or not re.search(
            r"\d|求|建立|推导|拟合|模型|测得|设计|计算|估计|优化|选择|说明|决定|预测|检验|"
            r"\b(?:estimate|fit|derive|determine|predict|compute|model|choose|build|find|maximi[sz]e|minimi[sz]e)\b",
            request,
            re.I,
        )
    ):
        return {}
    if _SEP.search(request.strip("\n")) or row["excluded_methods"] or len(request) > 1250:
        return {}
    # No backfilling a scope-limited or explicitly rejected decision.
    if any(r["disposition"] == "REJECTED" for t in row["routes"] for r in t["candidates"]):
        return {}
    idx = _bundle()
    lexical = idx.match(request)
    spans_by_term = defaultdict(set)
    provisional = []
    for cid, extra, pats in STANDARD:
        if (
            cid not in lexical
            or cid not in cards
            or cid in AUXILIARY
            or cid in complete
            or len(pats) < 3
            or cid in VETO
            and VETO[cid].search(request)
        ):
            continue
        position, _, shared = lexical[cid]
        if position > 12 or shared < 2:
            continue
        matched = []
        missing = []
        for j, pat in enumerate(pats):
            picked = None
            for m in pat.finditer(request):
                if _NEGATED.search(request[max(0, m.start() - 30) : m.start()]):
                    continue
                if any(not (m.end() <= a["start"] or m.start() >= a["end"]) for a in matched):
                    continue
                a = dict(start=m.start(), end=m.end(), text=m[0])
                if picked is None or _WEAK.fullmatch(picked["text"]) and not _WEAK.fullmatch(m[0]):
                    picked = a
            if picked is None:
                missing.append(j)
            else:
                matched.append(picked)
                spans_by_term[picked["text"].lower()].add(cid)
        if len(matched) < 2 or not missing or len(missing) > 1:
            continue
        if max(u["end"] for u in matched) - min(u["start"] for u in matched) > 525:
            continue
        if not any(len(a["text"]) >= 2 and not _WEAK.fullmatch(a["text"]) for a in matched):
            continue
        provisional.append((cid, extra, position, shared, matched, len(pats)))
    picks = {}
    for cid, extra, pos, n, proof, ng in provisional:
        rare = sum(
            min(1.0, len(a["text"]) / (4 if a["text"].isascii() else 2))
            / len(spans_by_term[a["text"].lower()]) ** 0.5
            for a in proof
            if not _WEAK.fullmatch(a["text"])
        )
        if rare < 0.65 or (pos > 6 and (rare < 1.6 or len(proof) < 3)) or (pos > 3 and n < 3):
            continue
        confidence = (rare + 0.55 * len(proof)) * (0.55 + 2.0 / (pos + 1))
        if confidence < 1.70:
            continue
        info = dict(
            confirmed_groups=len(proof),
            required_groups=ng,
            field_rank=pos,
            shared_terms=n,
            scope="conditional alternative only",
            source_sha256=idx.hash,
        )
        if cid not in picks or picks[cid][0] < confidence:
            picks[cid] = (confidence, extra, sorted(proof, key=lambda x: x["start"]), info)
    return picks


def _as_text(value):
    if isinstance(value, list):
        return "。".join(str(z) for z in value)
    return str(value)


def _physical_scope(row, request, cards):
    """Only screen one explicitly specified idealized kernel. Keep every warning."""
    if (
        not isinstance(request, str)
        or row["work_review"] != "MANUAL_REVIEW"
        or row["output_types"]
        or row["split_review"]
        or row["communication_output"]
        or row["forecast_review"] == "INSUFFICIENT"
        or not row["physical_baselines"]
    ):
        return row
    if len(row["physical_baselines"]) == len(row["knowledge_gaps"]) == 1:
        m = row["physical_baselines"][0]
    else:
        # Multiple observed processes may occur in the same device. Only
        # report a local relation for an unambiguous single queried output.
        # No other warnings, facts or deduced conditions are removed.
        if (row.get("declared_facts") or row["excluded_methods"] or row["dependencies"]
                or row.get("target_conflicts") or row.get("operation_conflicts")
                or row["kind"] != "unspecified" or _SEP.search(request)
                or re.search(r"not allowed|do not|don't|must not|without using|不得|禁用|不要|不允许",request,re.I)
                or re.search(r"[\"“”]",request)
                or len(re.findall(r"[?？]",request)) > 1):
            return row
        issued = re.split(r"(?<!\d)\.\s+|[。!！]\s*", request.split("?")[0].split("？")[0])[-1]
        if not issued.strip() and not re.search(r"[?？]",request):
            issued=re.split(r"(?<!\d)\.\s+|[。!！]\s*",request.strip().rstrip(".。！!"))[-1]
        ask = re.search(r"what|how|when|which|find|calculate|derive|请给|请由|请列|算出|能从|求|估计|多少|何时|如何|这次|画出|圈出|逐段列出|给出|合计|新增|哪(?:处|些)",issued,re.I)
        if not ask:
            return row
        target = issued[ask.start():]
        roles = {
            "mech-normal-impact": r"angular (?:speed|velocity)|impulse|on impact|collision energy|冲量|碰后|角速度",
            "mech-specular-reflection": r"specular|coherent|reflected (?:power|intensity)|镜向|相干|反射功率|入射光功率|折射率.{0,18}起伏",
            "mech-shear-erosion": r"wear through|worn through|erosion|thickness|wear distance|磨穿|余厚|退蚀|厚度",
            "mech-connected-inundation": r"flooded area|water volume|previously dry land|sea (?:actually )?reach|reached by (?:the )?sea|淹没|进水|水量|积水|新增水域|水面面积|蓄水体积",
        }
        fitted = [c for c in row["physical_baselines"] if c["card_id"] in roles
                  and re.search(roles[c["card_id"]], target, re.I)]
        if (len(fitted) != 1 or not {c["card_id"] for c in row["physical_baselines"]}.issubset(roles)
                or re.search(r"separately|both stages|as well as|also (?:give|find|calculate)|同时求|分别求|还应|另算",request,re.I)):
            return row
        m = fitted[0]
    cid = m["card_id"]
    if (
        m["role"] != "candidate"
        or m["disposition"] != "CONDITIONAL"
        or m["failed"]
        or cid in row["excluded_methods"]
    ):
        return row
    # A stated barrier treatment for no-data cells is part of a flood
    # model. It cannot excuse an unknown datum, forcing or boundary.
    scoped = request
    if cid == "mech-connected-inundation":
        scoped = re.sub(
            r"\b(?:unknown|missing|no.data) (?:cells?|pixels?) (?:are |must be )?(?:blocked|barriers?|impassable)\b|"
            r"(?:缺测|未知|缺失)(?:网格|格子|像元|格)(?:作为|视为|设为|按|当作)(?:阻隔|障碍|屏障|不可通行)",
            "", request, flags=re.I)
    # A detector gain is not needed for a theoretical reflected-to-
    # incident ratio, provided both material indices and incidence are given.
    if (cid=="mech-specular-reflection" and re.search(
            r"fraction of incident power|反射功率比例|占入射功率",request,re.I)):
        scoped=re.sub(r"detector gain is unknown|接收器增益未知","",scoped,flags=re.I)
    if re.search(
        r"未知|缺少|未给|无法获得|未测|unspecified|not given|is missing|unknown|unmeasured|not available|real.world|实地预测",
        scoped,
        re.I,
    ):
        return row
    local=()
    if cid=="mech-normal-impact":
        local=(r"hinge\w*|pivot\w*|fixed axis|铰接|铰轴|转轴",r"inertia|惯量",
               r"rebound|restitution|恢复系数|反弹",r"moment arm|lever arm|力臂",
               r"angular (?:velocity|speed)|kinetic energy|碰后角速度|所得动能",
               r"strikes?|impact|collision|撞击|碰撞",r"normal|squarely|perpendicular|法向|垂直")
    if cid=="mech-normal-impact" and re.search(r"freely (?:sliding|moving)|unconstrained|自由滑动|自由运动|自由平移",request,re.I) and not re.search(
            r"fixed axis|hinged|pinned|rotation|pivot|固定轴|铰接|转轴",request,re.I):
        local=(r"freely|free body|unconstrained|自由滑动|自由运动|自由平移", r"at rest|stationary|静止",
               r"resti\w*|rebound|恢复系数",r"central\w*|head.on|straight line|法向|正碰|正对质心",
               r"mass|kg|质量",r"m/s|velocity|speed|速度",r"kinetic energy|impulse|momentum|动能|冲量|动量")
    if cid=="mech-connected-inundation":
        local=(r"高程|elevations?|bed survey",r"潮位|潮面|水位|公用水面|水面高程|water level|water stands|still water|tide",r"每格|米见方|按整格|格心间距|per cell|each cell|each square|m by [0-9.]+ m cells",
               r"公共边|共边|上下左右|four.neigh\w*|shared (?:edge|side)|cannot cross a corner",r"低于|不高于|齐平.{0,6}不进水|strictly below|strictly above the bed|at or below",
               r"本来|原本|初始|水源|海格|已有海面|外海入口|原来就是海|唯一海口|initially|opens to the sea|open sea|source",r"漫过|淹没|淹水|水量|容积|水面面积|蓄水体积|flooded area|plan area|water volume|previously dry land|volume over (?:those|the) cells|cells can the sea")
        if (re.search(r"elevation grid|格网高程|高程网格", request, re.I)
                and re.search(r"open sea|海面入口", request, re.I)
                and re.search(r"shared (?:sides?|edges?)|共边", request, re.I)
                and not re.search(r"same datum|同一基准|strictly|at or below|低于|齐平", request, re.I)):
            local=(*local[:4],r"\[\[|m²|square metres|平方米",*local[5:])
            row["gaps"].append("只有在高程和水面共用基准时才能计算。单独核对等高格能否传水。")
        if (re.search(r"\bsame datum\b",request,re.I) and
                re.search(r"\b(?:still water|water level)\b",request,re.I) and
                not re.search(r"strictly (?:above|below)|include equal|at or below|at or above|including ties",request,re.I)):
            # A common elevation datum does not specify how tied cells
            # transmit water. Keep the missing equality rule visible.
            local=(*local[:4],r"same datum",*local[5:])
            row["gaps"].append("未给等高格的通行规则。共同高程基准只解决量纲，须并列严格与含等号两种连通结果。")
    if cid=="mech-shear-erosion":
        local=(r"剪应力|剪切应力|切应力|shear stress|bed stress|applied shear|per pascal",r"超过|阈值|excess|above",
               r"每分钟|每秒|mm/s|per (?:minute|second|hour)",r"退蚀|磨损|磨掉|削去|变薄|wear\w*|worn|loses|recedes|recession",
               r"厚|毫米|thickness|millimet|mm\b",r"逐段|分段|各时段|依次|stages?|intervals?|per Pa|for [0-9.]+ min|for (?:an |two )?hours?",
               r"磨穿|露出|wear through|worn through|first gone|exposure of the substrate|first used up|remaining (?:thickness|depth)|余厚")
    if cid=="mech-specular-reflection":
        local=(r"镜向|相干|specular|coherent",r"反射|入射光|reflect\w*",r"无损|忽略吸收|无耗|无吸收|lossless|no absorption",
               r"功率|power",r"折射率|refractive|indices",r"垂直射入|垂直照射|正入射|normal incidence|straight onto",
               r"倍|波长|单色光|factor|multiplier|wavelength",r"起伏|粗糙|rough\w*")
    extra=() if not local else ((cid,(),tuple(_compile(k) for k in local)),)
    entry = observe(request, rules=SPECIFIC).get(cid) or observe(request, rules=BROAD+extra).get(cid)
    if not entry:
        return row
    _, proof = entry
    # Keep origin, scope and unresolved inputs separate. No fact is set.
    c = cards[cid]
    core = c["mathematics"]["core"]
    row["math_evidence"] = [
        dict(
            card_id=cid,
            fragments=proof,
            conditions=[],
            relation=core[0] if isinstance(core, list) else core,
            countercheck=c["verification"][0]["method"],
            limited_to="idealized_local_relation",
            unconfirmed=list(m["missing"]),
        )
    ]
    row["comparison_order"] = [dict(m, limited_to="idealized_local_relation")]
    row["work_review"] = "CANDIDATES"
    row["gaps"].append(
        "可对题设给定的局部定律作条件推导。实物参数和适用假设仍须逐条核对，不能据此宣告整题可解。"
    )
    return row


# A relation about a conditional calculation still requires its essential
# objects. These are vetoes on *weak* candidate proposals only. The test
# never certifies the assumptions or converts the row to a proven model.
CORE_REFERENTS = {
    "mech-route-work": r"work\b|total energy|power|joule|traction|work against|mechanical energy|牵引|机械功|做功|焦耳|能耗|耗能|总功|功率|能量",
    "num-quadrature": r"work against|total work|joules?|做功|总功|volume|integrat|displacement|distance traveled|amount|area|energy|net flow|charge|流量|流率|功率|累计|总量|位移|体积|路程|积分|能量|面积|里程",
    "num-finite-difference": r"deriv|velocity|directional change|instantaneous|slope|gradient|speed|acceleration|导数|每秒|变化率|加速度|瞬时|速度|斜率|梯度",
    "ctrl-state-space": r"update|propagat|input|observability|sampled system|state vector|sensor.{0,16}equation|recursive|驱动|状态|系统矩阵|转移矩阵|采样周期|递推|可观|输出方程|更新",
    "ctrl-arx-identification": r"lag|delay|past inputs?|previous input|former|滞后|延迟|过去.{0,10}输入|历史输入|上期",
    "ts-seasonal-naive": r"season|periodic|repeat|phase|weekday|same (?:hour|day|month|week)|cycle|周期|季节|相位|星期|重复|去年|同期|上周|去年同月|同一时刻|对应场次|同一场次|循环沿用",
    "ts-calendar-paths": r"hours?|hourly|weekday|day of (?:the )?week|weekend|小时|每周|工作日|周末|计时",
    "sim-events": r"arriv|queue|departs?|service|waiting|customer|completion time|event list|顾客|到达|服务|排队|离开|等候|事件表|完成时间",
    "sim-finite-source": r"machines?|sources?|population|fixed pool|devices?|operating|equipment|机台|设备|报修|有限源|机器|故障",
    "sim-station-chain": r"tandem|in series|servers?|queue|desk|counter|stages?|service|bottleneck|排队|瓶颈|服务|窗口|柜台|工序|串联",
    "disc-knapsack": r"indivisible|cannot be split|whole|capacity|space|spare lift|mass|weigh|volume|budget|time limit|limiting|either take|载重|不可拆|整件|容量|预算|上限|限额|工时|总长|总时长|体积|重量",
    "disc-matching": r"one.{0,11}each|one.to.one|exactly one|at most one|no.{0,18}twice|one per|distinct|qualified|eligible|assign|matching|pairing|一对一|各.{0,6}一|每.{0,7}一|名额|匹配|配对|指派|安排|分配",
    "disc-dijkstra": r"non.negative|positive|非负|正权|长度为正|正长度|没有负",
    "disc-mst": r"link all|without cycles|tree|connected|connect all|reach one another|every.{0,17}can be reached|连通|全连|铺设|全部相连|互通|生成树",
    "disc-mincost-flow": r"transship|shipm|transport|freight|per unit|per ton|route cost|via|intermediate|flows?|运输|运费|转运|中转|发运|每单位|费用流|单位成本|每吨|转接|转发|转走|中间.{0,8}不损耗|每.{1,5}元|→",
    "disc-ordered-schedule": r"ordered|sequence|successive|predecessor|gap|consecutive|separation|相邻|顺序|顺位|间隔|到达顺序|先后",
    "game-shapley": r"group|members?|coalition|permutation|joint|ordering|enter|contribut|join|cooperat|联盟|合作|合办|联合|签入|加入|新增贡献|贡献|合用",
    "game-weighted-voting": r"vot|ballot|majority|quota|coalition|票|表决|联盟|多数|议案",
    "stat-all-distinct": r"all different|all unique|any pair|two.{0,18}same|coincid|birthday|collision|duplicate|no two|same code|at least two|相同编号|同色|两两|成对重复|至少一对|号码相同|重号|重复出现|碰撞",
    "stat-stratified-share": r"strat|sampled separately|drawn separately|in each group|by group|each group.{0,6}sampling fraction|within each .{0,15}without replacement|抽样层|各层|分层|组内抽|各组.{0,12}抽|各自.{0,10}抽|分别.{0,7}抽",
    "stat-wls": r"precision|variance|uncertaint|reliability|standard error|standard deviation|weighted|方差|精度|标准差|权重|标准误|加权",
    "stat-spatial-lag": r"spatial|neighbou?r|adjacen|network weight|空间|邻接|邻居|相邻地区|邻近地区",
    "ml-shap": r"individual prediction|attribut|explain why|contribut|how much each|归因|各自贡献|变量贡献|预测值.{0,10}分解",
    "eval-grey-relation": r"smallest gap|largest gap|largest (?:absolute )?miss|global extremes|全表最小偏差|全局最小差|极差.{0,8}参考|reference sequence|reference series|distinguishing|relational degree|resolution coefficient|in relation to|参考序列|母序列|关联系数|分辨系数|相同尺度",
    "sig-box-counting": r"occup|logarithm|box.size|scale of grid|fractal|covering|网格尺度|覆盖|轮廓|分形|盒子",
}
_CORE = {cid: re.compile(pattern, re.I) for cid, pattern in CORE_REFERENTS.items()}


def _eligible_evidence(cid, text):
    if cid in _CORE and not _CORE[cid].search(text):
        return False
    if cid.startswith("num-") and cid in {"num-finite-difference", "num-quadrature"}:
        if re.search(
            r"heat equation|heat diffusion|unknown (?:parameter|coefficients)|"
            r"导热方程|热扩散|二阶偏导|热传导|参数辨识|空间曲率|对位置的二阶导|空间二阶导数",
            text,
            re.I,
        ):
            return False
    if cid == "disc-knapsack" and not re.search(
        r"indivisible|items?|subset|take|pack|select|pieces?|choose|choose which|whether to buy|"
        r"挑选|子集|选取|选中|挑哪|取舍|放入|整件|背包|每个项目|只能选|选哪些",
        text,
        re.I,
    ):
        return False
    if cid == "disc-mincost-flow" and not re.search(
        r"route|road|arcs?|transport|ship\w*|from.{0,22}to|via|deliver\w*|supply.{0,35}demand|"
        r"线路|路径|弧|运输|分配|送达|配送|跨区|发运|中转|货物|供需|运输网络|供给|转发|转接|→",
        text,
        re.I,
    ):
        return False
    if cid == "stat-hypothesis-tests" and re.search(
        r"normality|distribution functions?|分布函数", text, re.I
    ):
        return False
    if cid == "sim-finite-source" and re.search(
        r"external arrivals?|unlimited|outside pool|infinite population|无限|不限数量|外来流", text, re.I
    ):
        return False
    if cid == "stat-risk-set" and re.search(r"prevent|competing|互斥|竞争|永久|无法再", text, re.I) and not re.search(
            r"(?:合并|不区分).{0,10}(?:退出|停机|失效)|都算作(?:事件|终止|退出|失效)|(?:退出|离站|离开|停用).{0,5}(?:合起来|合并|都视为结束|均算终止)|任何原因停机|all.cause survival|from any cause",text,re.I):
        return False
    if cid == "sim-mdp" and re.search(
        r"fixed policy|fixed rule|unchanged policy|给定策略|策略不变|固定策略|不再决策", text, re.I
    ):
        return False
    return True


# Secondary screen for a question expressed with unfamiliar terminology.
# Evidence comes exclusively from the supplied mathematical relations and
# original input spans. Retrieval examples do not vote on this decision.
_CONTEXT_GENERIC = re.compile(
    r"^(?:different|other|available|same|known|even|maximum|minimum|most|both|when|fixed|least|first|last|choice|set|"
    r"there|results?|best|across|simple|through|may|per|inside|either|period|percent|cases?|within|of|out|near|"
    r"other|next|nothing|whole|amount|interval|assume|earliest|number of|value|given|possible|times|today|average|"
    r"一般|首先|同时|最小|最大|最好|最后|当前|实际|剩下|共同|各自|相同|不同|期间|来自|采用|过去|最近|得到|给出|保持|全部|其余|某个|某一|每次|可以|可能|每组|信息|每期|开始|应当)$",
    re.I,
)


def _distinctive(row, request, cards, existing, topics, protected):
    """At most one open premise and at least three separate, located cues.

    The score compares support from the request's patterns, including rival
    cards. Individual matches to one and the same substring are not votes.
    All final accepted spans are checked by the exact interval solver.
    """
    if (
        not 32 <= len(request) <= 1050
        or protected
        or row["knowledge_gaps"]
        or row["output_types"]
        or row["physical_baselines"]
        or row["excluded_methods"]
        or row["split_review"]
        or row["kind"] == "mixed"
        or row["communication_output"]
        or row["forecast_review"] == "INSUFFICIENT"
        or _SEP.search(request.strip("\n"))
        or topics
        & {
            "episode-audit",
            "paired-lag",
            "ecological-coupling",
            "finite-survey",
            "space-time-spread",
            "coupled-history",
            "deployment-outcome",
            "first-occurrence",
            "regularized-inverse",
            "conditional-choice",
            "battery",
            "inverse-shares",
        }
        or any(r.get("upstream_task") for r in row["routes"])
        or any(y["disposition"] == "REJECTED" for t in row["routes"] for y in t["candidates"])
        or len(row.get("math_evidence", [])) >= 3
    ):
        return {}, {}
    # The lookup-only example index and neighboring question text are absent.
    lex = _fields_only().match(request)
    local = defaultdict(set)
    result = []
    for j, (cid, facts, patterns) in enumerate(RULES, 1):
        if cid not in cards or cid in AUXILIARY or cid in row.get("operation_conflicts", {}):
            continue
        if cid in VETO and VETO[cid].search(request):
            continue
        if len(patterns) < 3:
            continue
        found = []
        words = set()
        for p in patterns:
            hits = set()
            for a in p.finditer(request):
                if not _NEGATED.search(request[max(0, a.start() - 30) : a.start()]):
                    hits.add(a[0].casefold())
            found.append(bool(hits))
            words.update(hits)
        if sum(found) < 2:
            continue
        for term in words:
            local[term].add(cid)
        if sum(found) < 3 or len(found) - sum(found) > 1:
            continue
        if not all(found) and len(STANDARD) < j <= len(SPECIFIC):
            continue
        result.append((j, cid, facts, patterns, found))

    def weight(term):
        term = term.casefold()
        if _WEAK.fullmatch(term) or _CONTEXT_GENERIC.fullmatch(term):
            return 0.0
        size = 5 if term.isascii() else 2
        return min(len(term) / size, 1.0) / max(1, len(local[term])) ** 0.5

    aggregate = defaultdict(set)
    for term, keys in local.items():
        for cid in keys:
            aggregate[cid].add(term)
    best = {}
    for j, cid, facts, patterns, found in result:
        proof = _witness(request, [p for p, keep in zip(patterns, found) if keep], 0)
        if not proof or not _eligible_evidence(cid, request):
            continue
        termset = {p["text"].casefold() for p in proof}
        strong = sum(weight(t) >= 0.4 for t in termset)
        field_pos, _, shared = lex.get(cid, (None, 0.0, 0))
        field_ok = field_pos is not None and field_pos <= 6 and shared >= 2
        if len(termset) < 3 or (strong < 2 and not (strong and field_ok)):
            continue
        # The wider support is a tie-breaker, not a substitute for a cue.
        strength = sum(weight(t) for t in sorted(termset))
        breadth = sum(weight(t) for t in sorted(aggregate[cid] - termset))
        s = 0.62 * strength + 0.17 * min(4.0, breadth) + (0.40 if all(found) else 0.0)
        if field_pos is not None:
            s += 1.15 / (field_pos**0.50) * min(1, shared / 3)
        if s <= best.get(cid, (-1,))[0]:
            continue
        info = dict(
            scope="cross-checked cues",
            confirmed_groups=len(proof),
            required_groups=len(found),
            relation_row=j,
            field_rank=field_pos,
            shared_terms=shared,
            distinctive=strong,
            rule_sha256=RULE_DIGEST,
            source_sha256=_fields_only().hash,
            priority=round(s, 6),
        )
        if not all(found):
            info["missing_group"] = found.index(False) + 1
        best[cid] = (s, tuple(facts), proof, info)
    if not best:
        return {}, {}
    order = sorted(best, key=lambda k: (-best[k][0], k))
    first = order[0]
    winner = best[first]
    if first in existing:
        return {}, {}
    have_strong = any(
        q.get("support", {}).get("scope") == "conjunction" for q in row.get("math_evidence", [])
    )
    if winner[0] < (2.25 if have_strong else 1.60):
        return {}, {}
    runner = max((best[c][0] for c in existing if c in best), default=0.0)
    if existing and winner[0] - runner < (0.49 if have_strong else 0.20):
        return {}, {}
    # A complete rule can be stronger than a vague indexing cue. If a
    # prerequisite is missing, name its row and retain the uncertainty.
    picks = []
    for key in order[: 2 if not existing else 1]:
        v = best[key]
        if v[0] < max(1.60, winner[0] - 0.23):
            continue
        if v[3].get("missing_group") and (v[3]["distinctive"] < 2 and v[3]["shared_terms"] < 3):
            continue
        picks.append(key)
    return {k: best[k][1:3] for k in picks}, {k: best[k][3] for k in picks}


@lru_cache(maxsize=1)
def _fields_only():
    """Independent input fields, assumptions and purpose. No sample prompts."""
    raw = (SOURCE.parent / "catalog.json").read_bytes()
    return _EvidenceIndex(raw, None)



# These are comparisons of mathematical outputs. They are consulted only
# when the first method has a complete, affirmative relation in this item.
# A preference is not a veto. Preserve valid baseline and diagnostic roles.
_SUBTASKS = {
    "sim-station-chain": ("num-piecewise-linear",),
    "stat-conformal-box": ("sig-box-counting",),
    "ctrl-pid": ("num-quadrature",),
    "ctrl-lqr-discrete": ("opt-qp", "ctrl-state-space", "disc-dp", "num-eigen"),
    "stat-empirical-summary": ("stat-stratified-share", "num-piecewise-linear"),
    "inverse-identifiability": ("inverse-nonlinear-calibration", "stat-ols", "stat-wls", "mech-linear-compartments"),
    "inverse-rank-support": ("opt-minimax-regret",),
    "disc-time-expanded-flow": ("disc-mincost-flow", "opt-milp"),
    "disc-delivery-cut": ("opt-lp", "disc-flow", "sim-merge-queue"),
    "eval-dea": ("ml-shap",),
    "stat-logit": ("stat-all-distinct",),
    "opt-reservation-menu": ("opt-stochastic", "opt-milp", "ml-association-apriori", "disc-matching"),
    "opt-protected-slots": ("opt-milp", "opt-robust", "disc-knapsack"),
    "opt-recourse-menu": ("opt-stochastic", "game-stackelberg"),
    "stat-capacity-cutoff": ("stat-logit", "stat-episode-recall", "sim-finite-source"),
    "ml-shap": ("game-shapley",),
    "sig-chirplet": ("sig-dft-fft", "sig-hilbert-analytic"),
    "ts-cointegration": ("ts-arima", "stat-correlation"),
    "ts-calendar-paths": ("ts-seasonal-naive", "ts-moving-average", "stat-empirical-summary"),
    "opt-multiobjective": ("eval-indicator-transforms", "eval-topsis"),
    "ts-var": ("ts-arma", "ts-naive", "stat-anova"),
    "stat-negative-binomial": ("stat-poisson", "stat-distribution-families", "stat-glm", "stat-em"),
    "stat-poisson": ("stat-em", "stat-distribution-families", "inverse-nonlinear-calibration", "sig-box-counting"),
    "stat-discrete-time-survival": ("stat-logit", "stat-risk-set"),
    "stat-competing-incidence": ("stat-risk-set", "stat-bootstrap", "sim-markov", "sim-finite-source"),
    "game-zero-sum": ("opt-minimax-regret",),
    "stat-pls": ("stat-correlation", "eval-pca"),
    "stat-spatial-lag": ("stat-ols", "stat-ridge"),
    "opt-kkt": ("opt-qp", "opt-nlp"),
    "mech-logistic-growth": ("num-bisection",),
    "sim-events": ("disc-ordered-schedule", "game-weighted-voting", "sim-mm1"),
    "disc-mincost-flow": ("disc-flow",),
    "ml-dbscan": ("ml-kmeans", "disc-community"),
    "disc-dp": ("ctrl-local-menu",),
    "sim-merge-queue": ("sim-fluid-wait", "num-piecewise-linear", "sim-finite-capacity", "sim-station-chain", "num-quadrature"),
    "ml-naive-bayes": ("stat-logit",),
    "opt-qp": ("opt-lp",),
    "opt-miqp": ("opt-milp", "opt-qp", "opt-lp"),
    "opt-weight-regions": ("opt-lp", "opt-milp", "stat-correlation", "opt-multiobjective", "ml-probability-calibration"),
    "sig-otsu": ("opt-milp", "stat-empirical-summary"),
    "stat-bootstrap": ("sim-monte-carlo", "stat-empirical-summary"),
    "stat-episode-recall": ("stat-capacity-cutoff", "mech-ode-ivp"),
    "stat-choice-logit": ("stat-logit", "stat-bradley-terry"),
    "stat-wls": ("stat-ols",),
    "stat-mixed-effects": ("stat-ols", "stat-wls", "stat-anova", "sim-monte-carlo", "ml-association-apriori", "ts-ets"),
    "stat-panel-fixed-effects": ("stat-ols", "stat-wls"),
    "ml-probability-calibration": ("stat-logit", "stat-ols"),
    "ml-kmeans": ("disc-matching", "ml-knn", "stat-anova"),
    "ml-hmm": ("sim-markov", "ml-bayesian-network", "stat-em", "ml-gaussian-mixture", "ml-naive-bayes"),
    "ml-gaussian-mixture": ("stat-distribution-families", "stat-em", "stat-standardized-bounds"),
    "ml-bayesian-network": ("sim-markov", "ml-naive-bayes"),
    "ml-random-forest": ("ml-decision-tree", "stat-bootstrap"),
    "eval-topsis": ("eval-indicator-transforms", "num-piecewise-linear"),
    "eval-pca": ("num-eigen", "opt-qp", "opt-milp"),
    "sig-hilbert-analytic": ("sig-dft-fft", "num-finite-difference"),
    "sig-ica": ("eval-pca", "sig-dft-fft"),
    "inverse-nonlinear-calibration": ("stat-ols", "stat-wls", "opt-nlp", "ctrl-state-space", "sim-monte-carlo"),
    "inverse-tsvd": ("inverse-tikhonov", "num-linear-systems", "num-eigen", "stat-ols", "opt-qp"),
    "ctrl-arx-identification": ("ts-paired-lags", "ts-var", "stat-ols", "mech-ode-ivp"),
    "ctrl-kalman-linear": ("ctrl-state-space", "sim-brownian"),
    "ts-paired-lags": ("ts-naive", "ts-seasonal-naive", "ts-moving-average"),
    "ts-garch": ("ts-moving-average", "ts-naive", "ts-arma", "stat-ols", "ts-calendar-paths"),
    "ts-vecm": ("ts-var", "ts-cointegration", "ts-arima"),
    "sim-mdp": ("sim-markov", "disc-dp", "sim-monte-carlo", "ts-naive", "ts-path-forecast"),
    "sim-finite-capacity": ("mech-logistic-growth", "sim-mm1", "sim-station-chain"),
    "sim-finite-source": ("sim-finite-capacity", "sim-mm1", "stat-poisson", "sim-events", "mech-linear-compartments"),
    "sim-fluid-wait": ("num-quadrature", "num-piecewise-linear", "mech-ode-ivp", "sim-station-chain", "sim-finite-capacity"),
    "mech-weak-sindy": ("mech-ode-ivp", "num-quadrature", "num-finite-difference", "stat-lasso", "ctrl-state-space", "sig-linear-filter", "num-spline"),
    "mech-discharge-cutoff": ("mech-battery-soc-rc-thermal", "mech-ode-ivp", "mech-logistic-growth"),
    "mech-steady-bar": ("mech-ode-ivp", "mech-heat-diffusion-cn", "num-quadrature"),
    "mech-route-work": ("num-quadrature", "num-finite-difference"),
    "num-laplace": ("sig-linear-filter",),
    "num-grid-interpolation": ("num-piecewise-linear",),
    "num-quadrature": ("num-piecewise-linear",),
    "opt-milp": ("opt-lp", "disc-mincost-flow"),
    "opt-stochastic": ("disc-mincost-flow", "opt-lp", "ts-naive", "ts-path-forecast"),
    "opt-robust": ("opt-lp", "opt-milp", "disc-mincost-flow"),
    "opt-scenario-cvar": ("stat-empirical-summary", "opt-stochastic", "sim-monte-carlo"),
    "opt-minimax-regret": ("opt-robust", "opt-stochastic"),
    "disc-network-metrics": ("disc-mst", "disc-floyd", "disc-dijkstra"),
    "game-stackelberg": ("game-nash",),
}
_MULTI_TARGET = re.compile(
    r"separately|second (?:task|problem)|also (?:compute|solve|find|derive|fit|compare)|"
    r"two different (?:models|tasks)|independent tasks|另行|另求|另算|同时求|分别建模|单独计算", re.I
)


def _priorities(entries, request, partial, target_keys):
    """Prefer the requested transformation to a necessary internal step.

    Do not reward a repeated term, suppress a method, or create a choice.
    If the specific comparison is not supported, keep the old stable order.
    """
    if len(entries) < 2 or _SEP.search(request.strip()) or _MULTI_TARGET.search(request):
        return
    active = {c for _, c, _, _ in entries} - partial.keys()
    before = set()
    for key in active:
        if key == "mech-discharge-cutoff" and key not in target_keys and not re.search(
            r"stops? (?:at|when)|shuts? (?:off|down)|first goes|time to|until|how long|first.*(?:below|cross|shutdown)|何时|多久|停机时刻|首达", request, re.I
        ):
            continue
        if key == "ctrl-kalman-linear" and not re.search(
            r"posterior|uncertaint|varianc|noisy|noise\b|后验|方差|噪声|不确定", request, re.I
        ):
            continue
        before.update(_SUBTASKS.get(key, ()))
    if "ctrl-local-menu" in target_keys and not re.search(
        r"next (?:grade|state)|final (?:penalty|cost|bill)|terminal cost|终端代价|末期成本|状态转移", request, re.I
    ):
        before.discard("ctrl-local-menu")
        before.add("disc-dp")
    if "sim-events" in target_keys and re.search(
        r"replay|timeline|same time|same instant|same timestamp|event log|还原|逐事件|同时先|同刻|事件日志",request,re.I
    ):
        before.add("sim-finite-source")
    if "num-quadrature" in target_keys and re.search(
        r"refin|successive|half the (?:mesh|grid|step)|finer|收敛|加密|减半|步长|细化",request,re.I
    ):
        before.discard("num-quadrature")
        before.add("mech-route-work")
    if "stat-poisson" in target_keys and re.search(
        r"方差.{0,8}均值.{0,4}(?:接近|相等|相近)|equal mean and variance|variance (?:is )?close to .{0,10}mean",
        request,re.I
    ) and not re.search(r"overdisper|exceeds? the mean|额外离散|远大于|过度离散", request,re.I):
        before.discard("stat-poisson")
        before.add("stat-negative-binomial")
    if "disc-knapsack" in active and "disc-dp" in active and re.search(
        r"remaining (?:time|budget)|successive decisions?|online|逐次|到来|揭晓|每阶段|剩余机会|依次(?!为|是|排列|列出)",request,re.I
    ):
        before.add("disc-knapsack")
    if "sim-mdp" in active and "ctrl-local-menu" in active:
        before.add("ctrl-local-menu")
        before.discard("sim-mdp")
    if "stat-mixed-effects" in active and "stat-panel-fixed-effects" in active:
        if re.search(
            r"random (?:effects?|intercepts?|slopes?|deviations?)|partial pooling|shrink|borrow strength|"
            r"population distribution|randomly sampled|varying slopes|jointly (?:normal|gaussian)|"
            r"收缩|借力|随机(?:效应|截距|斜率)|个体差异|联合正态|各有偏离|偏离.{0,4}相关", request, re.I
        ):
            before.add("stat-panel-fixed-effects")
        else:
            before.add("stat-mixed-effects")
    if "inverse-rank-support" in active and "inverse-share-bounds" in active:
        if re.search(r"bounds?|interval|minimum share|maximum share|区间|份额.{0,8}(?:范围|上界|上下|下界)", request, re.I):
            before.add("inverse-rank-support")
        elif re.search(r"orders?|how many|rank sum|多少种|计数|排名和|名次和", request, re.I):
            before.add("inverse-share-bounds")
    if "ts-calendar-paths" in active and re.search(
        r"whole days?|complete (?:trajectory|window|day)|full (?:day|path)|midnight|整天|整日|完整日|整窗|一整天|午夜|零点", request, re.I
    ):
        before.add("ts-paired-lags")
    if "opt-lp" in target_keys and re.search(
        r"\b(?:quality|blend|ingredients?|mixture|proportions?|nutrients?)\b|配比|配方|混合|成分|成品|按重量|每千克", request, re.I
    ) and not re.search(r"\b(?:arcs?|transfers?|routes?|edges?|network|shipments?)\b|弧|中转|有向|网络", request, re.I):
        before.add("disc-mincost-flow")
    if "disc-flow" in active and re.search(
        r"steady|sustained|permanent|稳定|持续", request, re.I
    ) and not re.search(r"deadline|by (?:noon|closing)|截止|结束前|期限内", request, re.I):
        before.add("disc-time-expanded-flow")
    if "opt-single-period" in active and re.search(r"overage|leftover|unused|unsold|剩余|过量|残值", request, re.I) and not re.search(
        r"no.show|refund|overbook|缺席|超售|退款", request, re.I
    ):
        before.add("opt-reservation-menu")
    if "stat-pls" in target_keys and re.search(
        r"linear scores?|components?|latent projection|线性得分|潜变量|线性成分", request, re.I
    ) and not re.search(r"random intercept|random slope|repeated measures|随机截距|随机斜率|重复测量", request, re.I):
        before.add("stat-mixed-effects")
    if "opt-robust" in target_keys and re.search(
        r"upper deviations?|budget of uncertainty|at once|不确定预算|同时偏离|同时上浮", request, re.I
    ):
        before.add("disc-knapsack")
    if "opt-milp" in target_keys and re.search(
        r"incompatible|mutually exclusive|cannot (?:share|coexist)|互斥|不能同|不兼容|启用费", request, re.I
    ):
        before.add("disc-knapsack")
    if "ml-hmm" in active and "sim-mdp" in active:
        return
    entries.sort(key=lambda x: x[1] in before)


def _physical_after_state(row, request, cards, facts, table):
    """Separate an observed post-contact state from a contact submodel."""
    if (
        not isinstance(request, str) or row["kind"] != "unspecified" or row["output_types"]
        or row["split_review"] or row["communication_output"] or row["dependencies"]
        or row["work_review"] not in {"MANUAL_REVIEW", "CANDIDATES"}
        or row["forecast_review"] == "INSUFFICIENT"
        or len(row["physical_baselines"]) != 1
        or row["physical_baselines"][0]["card_id"] != "mech-normal-impact"
        or _MULTI_TARGET.search(request) or _SEP.search(request.strip())
    ):
        return False
    cid = "mech-ode-ivp"
    if (cid in row["excluded_methods"] or cid in row.get("target_conflicts", {})
        or cid in row.get("operation_conflicts", {}) or facts.get("initial_law") is False
        or any(a["card_id"] == cid and a["disposition"] == "REJECTED" for t in row["routes"] for a in t["candidates"])):
        return False
    mark = re.search(
        r"(?:measurement|reading|observed|recorded|measured|sensor)[^.?!]{0,62}(?:after (?:the )?(?:separation|collision|impact)|post.impact)|"
        r"(?:after (?:the )?(?:impact|contact|collision|separation)|post.impact)[^.?!]{0,52}(?:measured|recorded|reading|sensor|observed)|"
        r"(?:free motion|flight|motion) (?:after|following) (?:the )?(?:impact|separation|collision)\s*[.:]\s*(?:use|with|take) (?:the )?(?:measured|observed|recorded)|"
        r"(?:撞后|碰后|碰撞后|分离后).{0,20}(?:测得|实测|记录)|(?:测得|实测|记录).{0,18}(?:撞后|碰后|碰撞后|分离后)",
        request, re.I,
    )
    if not mark or re.search(
        r"(?:derive|calculate|estimate|find|determine|what is).{0,30}(?:impulse|coefficient of restitution|energy lost)|"
        r"(?:求|计算|估计).{0,12}(?:冲量|损失的能量|恢复系数)|missing|unmeasured|not given|未给|缺少|未知", request, re.I
    ):
        return False
    source = request[mark.start():]
    rule = observe(source, rules=TARGETS).get(cid)
    if not rule:
        return False
    _, fragments = rule
    for f in fragments:
        f["start"] += mark.start()
        f["end"] += mark.start()
    # Keep all original restrictions in the source route. Do not reuse a
    # provisional kernel as proof of an unmeasured initial condition.
    route = next((t for t in row["routes"] if t["topic"] == "ode"), None)
    if not route:
        return False
    item = next((a for a in route["candidates"] if a["card_id"] == cid and a["role"] == "candidate"
                 and a["disposition"] != "REJECTED"), None)
    if not item:
        return False
    if facts.get("initial_law") is not True:
        item["disposition"] = "CONDITIONAL"
        item["missing"] = list(dict.fromkeys([*item["missing"], table["facts"]["initial_law"]]))
    row["comparison_order"] = [dict(topic=route["topic"], **item)]
    card = cards[cid]
    core = card["mathematics"]["core"]
    row["math_evidence"] = [dict(
        card_id=cid, fragments=fragments, conditions=["initial_law"],
        support={"scope": "conjunction", "target": "measured_restart"},
        relation=core[0] if isinstance(core, list) else core,
        countercheck=card["verification"][0]["method"],
    )]
    row["work_review"] = "CANDIDATES"
    row["gaps"].append("初值取自接触后的独立观测。碰撞关系只核来源，后段事件须按后段动力学和步长复算。")
    return True


# A coherent but incomplete alternative must not sidestep explicit
# conditions or select a general calculation over its specific use.
def _source_alternative(row, request, cards, facts, table, make_card, history_only):
    if (
        not isinstance(request, str) or not 48 <= len(request) <= 1100
        or row["kind"] != "unspecified" or row["work_review"] not in {"CANDIDATES", "MANUAL_REVIEW"}
        or row["split_review"] or row["output_types"] or row["dependencies"]
        or row["communication_output"] or row["structure"] or row["declared_facts"] or facts
        or row["knowledge_gaps"] or row["physical_baselines"] or row["excluded_methods"]
        or row.get("target_conflicts") or row.get("operation_conflicts")
        or row["forecast_review"] == "INSUFFICIENT" or _SEP.search(request.strip())
        or _MULTI_TARGET.search(request) or row["mentions"]
        or any(t.get("upstream_task") for t in row["routes"])
        or any(c["disposition"] == "REJECTED" for t in row["routes"] for c in t["candidates"])
        or re.search(
            r"do not use|without using|must not use|avoid using|exclude the method|not permitted|"
            r"不采用|不使用|不得用|排除方法|禁止使用|不可使用|不能用|不允许用", request, re.I
        )
    ):
        return
    scoped = {
        "intervention", "staggered-adoption", "local-stability", "tracking-change", "calendar-action",
        "review-selection", "competing-outcomes", "observed-crossing", "observed-onset", "local-action",
        "geometric-packing", "rank-exit", "conditional-choice", "goal-setting", "fixed-layout",
        "brokerage", "joint-calibration", "fixed-regret", "regularized-inverse", "same-ballots", "votes",
        "space-time-spread", "first-occurrence", "deployment-outcome", "paired-lag", "episode-audit",
        "ecological-coupling", "finite-survey", "scheduled-flow", "battery", "inverse-shares",
    }
    if any(t["topic"] in scoped for t in row["routes"]):
        return
    from source_support import check

    order = row["comparison_order"]
    head = order[0]["card_id"] if order else None
    # Specific relations with all groups present are handled upstream.
    strong = {v["card_id"] for v in row.get("math_evidence", [])
              if v.get("support", {}).get("scope") == "conjunction"}
    if strong or len(order) > 7:
        return
    def eligible(cid, text):
        return cid in cards and cid not in AUXILIARY and _eligible_evidence(cid, text)
    choice = check(request, RULES, VETO, _NEGATED, eligible, (_WEAK, _CONTEXT_GENERIC),
                   _fields_only().match(request))
    if not choice:
        return
    cid = choice["card_id"]
    if cid == head or (head and cid in _SUBTASKS.get(head, ())):
        return
    if cards[cid]["family"] == "time-series" and (
        history_only(request) or row["forecast_review"] in {"INSUFFICIENT", "NOT_REQUESTED"}
    ):
        return
    if head and choice["gap"] < 1.5:
        return
    if head in {"disc-time-expanded-flow", "disc-delivery-cut", "sim-merge-queue",
                "stat-choice-logit", "ml-probability-calibration", "ts-calendar-paths",
                "ts-paired-lags", "stat-capacity-cutoff", "mech-discharge-cutoff"}:
        return
    # Never overwrite a declared role even if a card also has a direct use.
    matches = [c for t in row["routes"] for c in t["candidates"] if c["card_id"] == cid]
    current = next((c for c in order if c["card_id"] == cid), None)
    if matches and not current:
        return
    if current and (current["role"] != "candidate" or current.get("limited_to") == "idealized_local_relation"):
        return
    if not current and len(row.get("math_evidence", [])) >= 3:
        return
    question = cards[cid]
    requirements = set(choice["requirements"]) | set(EXTRA.get(cid, ()))
    for route in table["routes"]:
        for item in route["methods"]:
            if item["card"] == cid and item.get("role", "candidate") in {"candidate", "baseline"}:
                requirements.update(item["requires"])
                requirements.update(route.get("additional_conditions", []))
    if question["family"] == "time-series":
        requirements.update(["ordered_history", "forecast_clock"])
    required = sorted(requirements)
    proof = choice.pop("fragments")
    audit = dict(choice, rule_sha256=RULE_DIGEST, scope="independent spans", previous_first=head)
    if current:
        if choice["gap"] < 1.75:
            return
        row["comparison_order"] = [current] + [v for v in order if v["card_id"] != cid]
        row["span_review"] = dict(audit, fragments=proof, conditions=required)
    else:
        if head and len(order) >= 5:
            return
        item = make_card(question, required, facts, "candidate", table["facts"])
        if item["failed"] or item["role"] != "candidate":
            return
        item["disposition"] = "CONDITIONAL"
        item["limited_to"] = "separate_evidence"
        item["missing"].append("多个表述支持同一方向，仍须核对目标量、完整运算和未给定的条件。")
        item["missing"].extend(t for t in question["minimum_data"][:1] if t not in item["missing"])
        name = "relation-" + cid
        test = question["verification"][0]["method"]
        row["routes"].append(dict(
            topic=name, patterns=[], matched=[f["text"] for f in proof], output_types=[],
            upstream_task=None, baseline=question["baseline"], candidates=[item], first_check=test,
            fallback=_as_text(question["fallback"]),
        ))
        row["comparison_order"] = [dict(item, topic=name)] + order
        core = question["mathematics"]["core"]
        row.setdefault("math_evidence", []).insert(0, dict(
            card_id=cid, fragments=proof, conditions=required, support=audit,
            relation=core[0] if isinstance(core, list) else core, countercheck=test,
        ))
        row["span_review"] = dict(audit, fragments=proof, conditions=required)
        row["work_review"] = "CANDIDATES"
        row["gaps"] = [s for s in row["gaps"] if "未匹配到结构化路线" not in s and "未匹配到模型路线" not in s]
    row["gaps"].append("按原文中的独立片段提出一个待核方向。先试反例，不把支持强度解释为命中概率。")

def _learned_alternative(row, request, cards, facts, table, make_card, history_only):
    """Keep weak lexical matches conditional. Never fill N slots to a target depth."""
    if facts or _SEP.search(request.strip()) or _MULTI_TARGET.search(request):
        return
    import transfer_rank

    restricted = {item["route"] for item in table["gaps"]}
    def prerequisites(cid):
        needs=set(EXTRA.get(cid, ()))
        for rule in table["routes"]:
            for m in rule["methods"]:
                if m["card"]==cid and m.get("role","candidate") in {"baseline","candidate"}:
                    needs.update(m["requires"])
                    needs.update(rule.get("additional_conditions",()))
        for key, required, patterns in OPERATIONS:
            if key==cid:
                needs.update(required)
        if cards[cid]["family"]=="time-series":
            needs.update(("ordered_history","forecast_clock"))
        return needs

    def gated(cid, text):
        if cards[cid]["family"]=="time-series" and (history_only(text)
                or row["forecast_review"] in {"NOT_REQUESTED","INSUFFICIENT"}):
            return True
        if any(r["id"] in restricted and any(m["card"]==cid for m in r["methods"])
               for r in table["routes"]):
            return True
        if cid in _CORE and not _eligible_evidence(cid,text):
            return True
        return bool(row["comparison_order"] and cid in _SUBTASKS.get(row["comparison_order"][0]["card_id"],()))

    note=transfer_rank.proposal(request,row,cards,prerequisites,VETO,
                                AUXILIARY|{"sim-calendar-replay","opt-independent-check"},gated)
    if not note:
        return
    cid=note["proposal"]
    before=row["comparison_order"]
    card=cards[cid]
    existing=next((m for m in before if m["card_id"]==cid),None)
    need=note["required"]
    note["previous_first"]=before[0]["card_id"] if before else None
    if existing:
        proposed=dict(existing)
        proposed["missing"]=list(existing["missing"])
    else:
        proposed=make_card(card,need,facts,"candidate",table["facts"])
        if proposed["failed"] or proposed["role"]!="candidate":
            return
        proposed["topic"]="text-proposal-"+cid
    proposed["disposition"]="CONDITIONAL"
    # An incomplete mathematical relation remains incomplete even when
    # independent text features support moving it upward.
    prior_limit = (existing or {}).get("limited_to")
    proposed["limited_to"] = prior_limit or "language_association"
    if prior_limit:
        note["previous_limit"] = prior_limit
    missing=[table["facts"][q] for q in need]
    missing.extend(card["minimum_data"][:1])
    proposed["missing"].extend(s for s in missing if s not in proposed["missing"])
    warning="只由用词和任务共现提出，逐项核查是否确有这种数学关系。"
    if warning not in proposed["missing"]:
        proposed["missing"].append(warning)
    if existing:
        for route in row["routes"]:
            if route["topic"]==existing["topic"]:
                for item in route["candidates"]:
                    if item["card_id"]==cid:
                        item.update(disposition="CONDITIONAL", missing=list(proposed["missing"]),
                                    limited_to=proposed["limited_to"])
    else:
        option={k:v for k,v in proposed.items() if k!="topic"}
        row["routes"].append(dict(
            topic=proposed["topic"],patterns=[],matched=[q["text"]for q in note["fragments"]],
            upstream_task=None,output_types=[],baseline=card["baseline"],candidates=[option],
            first_check=card["verification"][0]["method"],fallback=_as_text(card["fallback"])))
    row["comparison_order"]=[proposed]+[q for q in before if q["card_id"]!=cid]
    row["transfer_review"]=note
    row["work_review"]="CANDIDATES"
    row["gaps"] = [s for s in row["gaps"] if "未匹配到结构化路线" not in s and "未匹配到模型路线" not in s]
    row["gaps"].append("此前的直接证据不足。保留初筛首选和本次语言线索，先独立推导目标关系再选用。")


def _downstream_inventory(row, request, cards, facts, table, make_card):
    """An upstream rate law can feed a separate constrained stock or backlog.

    Only use this for an explicit nonnegative emptied store with a capped
    release. Never remove the warnings for the upstream physical law.
    """
    if (not isinstance(request, str) or not 45 <= len(request) <= 900
            or row["work_review"] not in ("MANUAL_REVIEW","CANDIDATES")
            or row["kind"] != "unspecified" or facts or row["structure"]
            or row["output_types"] or row["dependencies"] or row["declared_facts"]
            or row["communication_output"] or row["split_review"] or row["excluded_methods"]
            or row.get("target_conflicts") or row.get("operation_conflicts")
            or row["forecast_review"] == "INSUFFICIENT" or _SEP.search(request)
            or len(row["physical_baselines"])!=1
            or row["physical_baselines"][0]["card_id"]!="mech-shear-erosion"
            or row["physical_baselines"][0]["failed"]
            or re.search(r'not allowed|forbidden|do not|ignore|unknown|not given|["“”]|'
                         r'不得|禁用|缺少|不许|不要|禁止|未知|未给', request, re.I)):
        return False
    key="sim-fluid-wait"
    if key not in cards or any(c["card_id"]==key for r in row["routes"] for c in r["candidates"]):
        return False
    terms=[r"(?:peak|maximum) (?:stored |retained )?(?:volume|amount|inventory|backlog)|峰值蓄量|最大积压",
           r"(?:initially |an? )?empty (?:container|tank|sump|store|reservoir)|初始为空|开始无积压",
           r"(?:pump|drain|release|serv\w*)\b|排放|抽水|处理",
           r"(?:at most|up to|maximum rate|constant rate|limited to)|最多|上限|固定速率",
           r"whenever .{1,24}(?:available|present)|idling|runs dry|only when|空时|有料时|排空时",
           r"(?:how long|longest|duration)|多久|持续时间|多长",
           r"(?:above|over|exceeds?|threshold)\b|超过|高于|门槛"]
    spans=_witness(request,tuple(_compile(k) for k in terms),0)
    if not spans or not re.search(r"(?:litres?|liters?|cubic|volume|每.{0,5}升|立方)",request,re.I):
        return False
    card=cards[key]
    keep=make_card(card,["fluid_input"],facts,"candidate",table["facts"])
    if keep["failed"] or keep["role"]!="candidate":
        return False
    note="上游产出先按时间和单位转成到达率。验证初始空载、处理上限、停机及连续超限段，不能把产出总量直接视为积压。"
    keep["missing"].extend([card["minimum_data"][0],note])
    keep.update(disposition="CONDITIONAL",limited_to="downstream_balance")
    topic="downstream-balance"
    row["routes"].append(dict(topic=topic, patterns=[], upstream_task=None,output_types=[],
            matched=[v["text"]for v in spans],candidates=[keep],baseline=card["baseline"],
            first_check=card["verification"][0]["method"],fallback=_as_text(card["fallback"])))
    core=card["mathematics"]["core"]
    row["math_evidence"]=[dict(card_id=key,fragments=spans,conditions=["fluid_input"],
            relation=core[0] if isinstance(core,list)else core,
            countercheck=card["verification"][0]["method"],limited_to="downstream_balance")]
    row["gaps"].append(note)
    row["work_review"]="CANDIDATES"
    row["comparison_order"]=[dict(topic=topic,**keep)]
    return True


def match_basis(row, request, cards, facts, table, make_card, history_only):
    """Retain specific answers first. A broader reading is a separate conditional check."""
    if _downstream_inventory(row,request,cards,facts,table,make_card):
        return row
    if _physical_after_state(row, request, cards, facts, table):
        return row
    _match(row, request, cards, facts, table, make_card, history_only)
    # Preserve the original specialized priority on competing
    # interpretations before consulting another mathematical relation.
    if (
        isinstance(request, str)
        and 30 <= len(request) <= 1200
        and not row["knowledge_gaps"]
        and not row["physical_baselines"]
        and not row["output_types"]
        and not row["excluded_methods"]
        and not row["split_review"]
        and row["kind"] != "mixed"
        and not any(e.get("support", {}).get("scope") == "conjunction" for e in row.get("math_evidence", []))
        and not _SEP.search(request.strip("\n"))
        and row["work_review"] in {"MANUAL_REVIEW", "CANDIDATES"}
    ):
        _match(row, request, cards, facts, table, make_card, history_only, wide=True)
    # Never broaden a local physics problem, a negative decision or a
    # declared task. The optional comparison is made within eligible text.
    if (
        isinstance(request, str)
        and row.get("work_review") in {"CANDIDATES", "MANUAL_REVIEW"}
        and not row["knowledge_gaps"]
        and not row["physical_baselines"]
        and not row["output_types"]
        and not row["excluded_methods"]
        and not row.get("split_review")
        and not row.get("mentions")
        and not row["declared_facts"]
        and not row["dependencies"]
        and row["kind"] == "unspecified"
        and len(row["comparison_order"]) < 5
        and not any(v.get("limited_to") == "idealized_local_relation" for v in row["comparison_order"])
    ):
        _match(row, request, cards, facts, table, make_card, history_only, wide=True, discriminate=True)
    _source_alternative(row, request, cards, facts, table, make_card, history_only)
    _learned_alternative(row, request, cards, facts, table, make_card, history_only)
    return row


def _match(row, request, cards, facts, table, make_card, history_only, *, wide=False, discriminate=False):
    """Add only supported direct alternatives, inside existing task vetoes.

    Existing candidate roles and decisions are preserved. Output schemas
    remain authoritative. For plain text we can add a missing structural
    candidate, subject to the same (or stricter) checks as an existing one.
    """
    if row["knowledge_gaps"]:
        return _physical_scope(row, request, cards)
    if (
        not isinstance(request, str)
        or not request
        or row["work_review"] not in {"CANDIDATES", "MANUAL_REVIEW"}
        or row["communication_output"]
        or row["knowledge_gaps"]
        or row["output_types"]
        or row["physical_baselines"]
        or row["kind"] == "mixed"
        or row["forecast_review"] == "INSUFFICIENT"
        or row["split_review"]
        and not row["comparison_order"]
    ):
        return row
    routes = row["routes"]
    topics = {r["topic"] for r in routes}
    # A task-specific restriction is stronger than inferred similarity.
    protected = topics & {
        "intervention",
        "staggered-adoption",
        "local-stability",
        "tracking-change",
        "calendar-action",
        "review-selection",
        "competing-outcomes",
        "observed-crossing",
        "observed-onset",
        "local-action",
        "geometric-packing",
        "rank-exit",
        "conditional-choice",
        "goal-setting",
        "fixed-layout",
        "brokerage",
        "joint-calibration",
        "fixed-regret",
        "regularized-inverse",
        "same-ballots",
        "votes",
    }
    # A fixed-choice menu can contain binary comparisons. Explicit pairwise
    # odds and a request to estimate relative strength are a distinct goal.
    # Retain scoped exits and every other specialised route.
    binary_choice = (
        bool(protected)
        and protected <= {"conditional-choice", "votes"}
        and not wide
        and re.search(r"(?<!log )odds|relative strength|head.to.head|胜算|对阵|相对实力", request, re.I)
        and not re.search(r"eliminat|exit rule|knockout|淘汰|出局|退赛", request, re.I)
    )
    # Background causes do not set the estimand. Accept a narrower request
    # only after a full statement of the operation, never by similarity.
    narrower_target = None
    if not wide and len(protected) == 1 and not row["split_review"] and not _SEP.search(request.strip()):
        exception = {
            "competing-outcomes": "stat-risk-set",
            "regularized-inverse": "inverse-tsvd",
            "geometric-packing": "opt-sphere-cover",
            "local-stability": "ctrl-lqr-discrete",
            "fixed-regret": "opt-scenario-cvar",
        }.get(next(iter(protected)))
        if exception and not _MULTI_TARGET.search(request) and exception in observe(request, rules=TARGETS):
            narrower_target = exception
    if (not wide and protected and not row["split_review"] and not _SEP.search(request.strip())
            and not _MULTI_TARGET.search(request)):
        requested = None
        if protected <= {"votes", "rank-exit", "same-ballots"}:
            if re.search(r"两套|两种规则|换成|改为|replay|replace|same (?:votes|shares|ballots)",request,re.I):
                requested = "inverse-vote-replay"
            elif re.search(r"upper|lower|how (?:small|large|high|low)|bounds?|endpoints?|范围|上下限|上界|下界",request,re.I):
                requested = "inverse-share-bounds"
        elif protected == {"tracking-change"} and re.search(
            r"\b(?:forecasts?|predict|extrapolate)\b|预测|外推|预报",request,re.I
        ) and not history_only(request):
            requested = "ts-vecm"
        elif protected == {"local-stability"} and re.search(
            r"payoffs?|fitness|replicat|population mean|群体.{0,6}收益|平均收益|适应度",request,re.I
        ):
            requested = "game-replicator"
        elif protected == {"fixed-regret"}:
            requested = "opt-minimax-regret"
        if requested and requested in observe(request, rules=SPECIFIC):
            narrower_target = requested
    if protected and not binary_choice and not narrower_target:
        return row
    if any(r.get("upstream_task") for r in routes):
        return row
    existing = {r["card_id"]: r for r in row["comparison_order"]}
    seen = {
        c["card_id"] for r in routes if r["topic"] not in ("lexical", "mentioned") for c in r["candidates"]
    }
    rejected = {c["card_id"] for r in routes for c in r["candidates"] if c["disposition"] == "REJECTED"}
    if (
        rejected
        and not existing
        and (
            wide
            or any(
                t["topic"] != "mentioned" and any(x["disposition"] == "REJECTED" for x in t["candidates"])
                for t in routes
            )
        )
    ):
        return row
    origin = {}
    anchors = {} if discriminate else observe(request, rules=BROAD if wide else SPECIFIC, provenance=origin)
    if narrower_target:
        anchors = {k: v for k, v in anchors.items() if k == narrower_target}
        if not anchors:
            return row
    if binary_choice:
        anchors = {k: v for k, v in anchors.items() if k == "stat-bradley-terry"}
        if not anchors:
            return row
    support = {}
    if discriminate:
        anchors, support = _distinctive(row, request, cards, existing, topics, protected)
        anchors, _ = _independent_cues(request, anchors, existing, topics, discriminate=True)
    elif wide:
        if rejected or topics & {"episode-audit", "paired-lag", "ecological-coupling", "finite-survey"}:
            return row
        anchors, support = _independent_cues(request, anchors, existing, topics)
    # Partial matches are a fallback when no full relation was found.
    partial = {} if wide else _partial(row, request, anchors, cards)
    for name, (_, conditions, proof, _) in partial.items():
        anchors[name] = (conditions, proof)
    if not anchors:
        return row
    if (
        "ts-ets" in anchors
        and "ts-ets" not in partial
        and re.search(r"seasonal.{0,32}(?:adjust|component|index)|季节项|季节.{0,8}更新", request, re.I)
    ):
        anchors.pop("ts-path-forecast", None)
    if "coupled-history" in topics:
        # An hourly sampling interval does not establish a weekly model.
        anchors.pop("ts-calendar-paths", None)
        anchors.pop("ts-path-forecast", None)
    if "counts" in topics and not re.search(
        r"year[s]? ahead|next (?:year|month|week)|time series|未来|序列|明年|下个月", request, re.I
    ):
        anchors.pop("ts-path-forecast", None)
    if "first-occurrence" in topics:
        allowed = {"mech-logistic-growth", "stat-risk-set", "stat-competing-incidence", "mech-sir", "mech-seir"}
        anchors = {k: v for k, v in anchors.items() if k in allowed and k not in partial and k not in support}
    if "deployment-outcome" in topics:
        # Choice among alternatives is distinct from a future purchase label.
        specific = {"mech-logistic-growth", "stat-choice-logit"}
        if not wide and re.search(
            r"monotone|nondecreas|probability map|calibrat|换算|单调|校准", request, re.I
        ):
            specific.add("ml-probability-calibration")
        anchors = {
            k: v for k, v in anchors.items() if k in specific and k not in partial and k not in support
        }
        if not anchors:
            return row
    if "space-time-spread" in topics and not (
        not wide and set(anchors) & {"mech-logistic-growth", "mech-lotka-volterra"}
        and re.search(r"ignoring migration|without migration|no migration|忽略迁移|不考虑迁移", request, re.I)
        and not re.search(r"migration (?:path|rate|flow)|migration from|迁移路径|迁移率", request, re.I)
    ):
        if (
            "sim-brownian" not in anchors
            or "sim-brownian" in support
            or facts.get("reporting_scope") is False
        ):
            return row
        anchors = {"sim-brownian": anchors["sim-brownian"]}
    # Comparisons depend on the requested endpoint and on observations
    # that the question actually makes available.
    if "opt-reservation-menu" in anchors and re.search(
        r"缺席|超员|爽约|超售|no.shows?|overbook|attendance probability|overcapacity", request, re.I
    ):
        anchors.pop("disc-matching", None)
    if (
        "stat-competing-incidence" in anchors
        and "stat-competing-incidence" not in partial
        and re.search(
            r"cannot later|can never|preclude|prevent|exclusiv|absorbing|互斥|永久|不能再|一旦|无法再",
            request,
            re.I,
        )
    ):
        anchors.pop("stat-risk-set", None)
    if (
        "stat-risk-set" in anchors
        and "stat-risk-set" not in partial
        and re.search(
            r"censor|lost to follow|end of observation|last seen|退出观察|失访|停止跟踪|末次|删失|结束跟踪",
            request,
            re.I,
        )
    ):
        anchors.pop("sim-markov", None)
    if "ts-calendar-paths" in anchors and "ts-paired-lags" in anchors and re.search(
        r"whole days?|complete (?:trajectory|window|day)|full (?:day|path)|midnight|整天|整日|整窗|午夜|零点", request, re.I
    ) and not re.search(r"one.step|paired dates?|common targets?|lag rules?|单步|共同日期|共同目标|配对日期", request, re.I):
        anchors.pop("ts-paired-lags", None)
    if "stat-poisson" in anchors and re.search(
        r"variance (?:matches|equals|is equal to) (?:the )?(?:conditional )?mean|方差.{0,5}(?:等于|相同).{0,4}均值", request,re.I
    ) and not re.search(r"gamma|overdispers|伽马|过度离散",request,re.I):
        anchors.pop("stat-negative-binomial", None)
    if "ts-garch" in anchors and re.search(
        r"forecast.{0,18}variance|variance forecasts?|conditional variance|squared residual|方差预测|预测方差|波动率|条件方差",
        request,re.I
    ):
        anchors.pop("sim-markov", None)
    if "stat-mixed-effects" in anchors and re.search(
        r"random slopes?|vary together|jointly normal|group.specific|random intercept|随机斜率|随机截距|联合正态", request, re.I
    ):
        if not re.search(r"\b(?:baskets?|purchases?|joint frequenc|itemsets?|transactions?)\b|购物篮|小票|同时购买", request, re.I):
            anchors.pop("ml-association-apriori", None)
    if "inverse-rank-support" in anchors and re.search(
        r"audience (?:orders?|ranks?)|jury ranks?|full rankings?|观众名次|评委名次|严格排序", request, re.I
    ) and not re.search(r"regret|hindsight|scenario cost|后悔|遗憾|事后最优", request, re.I):
        anchors.pop("opt-minimax-regret", None)
    if "stat-choice-logit" in anchors and "stat-choice-logit" not in partial:
        anchors.pop("stat-bradley-terry", None)
    if (
        "mech-heat-diffusion-cn" in anchors
        and "mech-heat-diffusion-cn" not in partial
        and not re.search(r"frequenc|spectrum|harmonics|频域|频率|谐波|频谱", request, re.I)
    ):
        anchors.pop("sig-dft-fft", None)
    if "mech-discharge-cutoff" in anchors and re.search(
        r"(?:regardless of|ignore|bypass|even if|despite).{0,46}(?:cut.?off|voltage (?:drops?|dips?|falls?))|"
        r"(?:忽略|不考虑|不启用|绕过).{0,12}(?:停机|截止|关机|电压下限)", request, re.I
    ) and not _MULTI_TARGET.search(request):
        anchors.pop("mech-discharge-cutoff", None)
    if "mech-discharge-cutoff" in anchors and re.search(
        r"fixed temperature|temperature is fixed|isothermal|恒温|等温|温度.{0,4}不变", request, re.I
    ):
        anchors.pop("mech-battery-soc-rc-thermal", None)
    if "stat-negative-binomial" in anchors and re.search(
        r"overdispers|exceeds? (?:the )?mean|larger than (?:the )?mean|greater than (?:the )?mean|"
        r"quadratic|gamma|伽马|伽玛|过离散|方差.{0,20}(?:大于|高于|平方|²)|均值平方",
        request,
        re.I,
    ):
        # A Poisson baseline may still appear on the count route.
        anchors.pop("stat-poisson", None)
    if "sim-brownian" in anchors and "sim-brownian" not in partial:
        anchors.pop("mech-ode-ivp", None)
    if "sim-fluid-wait" in anchors and "sim-fluid-wait" not in partial:
        anchors.pop("disc-time-expanded-flow", None)
        anchors.pop("mech-logistic-growth", None)
    if "opt-single-period" in anchors and not origin.get("opt-scenario-cvar", {}).get("output_first"):
        anchors.pop("opt-scenario-cvar", None)
    if "stat-stratified-share" in anchors:
        anchors.pop("sim-monte-carlo", None)
    if "inverse-tikhonov" in anchors:
        anchors.pop("stat-ols", None)
    if "disc-delivery-cut" in anchors:
        anchors.pop("disc-flow", None)
    # One reported innovation variance is not an evolving variance.
    # Make no inference when variance dynamics are explicitly requested.
    if (
        ("ts-arma" in anchors or "ts-sarima" in anchors)
        and not re.search(
            r"conditional variance|volatil|variance forecast|squared (?:error|shock|innovation)|"
            r"previous variance|variance equation|条件方差|波动率|波动方程|冲击平方|方差预测|误差平方",
            request, re.I,
        )
    ):
        anchors.pop("ts-garch", None)
    if "ts-vecm" in anchors and "ts-vecm" not in partial and re.search(
        r"latest gap|lagged gap|equilibrium error|上期差额|均衡误差|上一期偏离", request, re.I
    ):
        anchors.pop("ts-var", None)
        anchors.pop("ts-arima", None)
    # Prefer the model that can produce the whole target over a partial fit.
    if "stat-choice-logit" in anchors:
        anchors.pop("stat-logit", None)
        anchors.pop("game-shapley", None)
    if "mech-discharge-cutoff" in anchors:
        anchors.pop("mech-ode-ivp", None)
    if "stat-conformal-box" in anchors:
        anchors.pop("ml-probability-calibration", None)
    if "mech-logistic-growth" in anchors:
        anchors.pop("mech-linear-compartments", None)
    if "stat-mixed-effects" in anchors:
        anchors.pop("stat-anova", None)
    if (
        "ts-var" in anchors
        and "ts-var" not in partial
        and re.search(r"lagged?|autoregress|time lags?|滞后|前.{0,4}期|过去.{0,5}天", request, re.I)
        and not re.search(
            r"spatial weight|border|neighbou?r.{0,15}matrix|空间权|空间滞后|相邻矩阵|邻接矩阵", request, re.I
        )
    ):
        anchors.pop("stat-spatial-lag", None)
        if not re.search(
            r"non.stationary|unit root|cointegrat|wander|drift|非平稳|单位根|协整|随机游走|漂移",
            request,
            re.I,
        ):
            anchors.pop("ts-cointegration", None)
    if (
        "stat-elasticnet" in anchors
        and "stat-elasticnet" not in partial
        and not re.search(r"separate fits?|compare with|分别拟合|另拟|对比", request, re.I)
    ):
        anchors.pop("stat-ridge", None)
        anchors.pop("stat-lasso", None)
    if "stat-standardized-bounds" in anchors and not re.search(
        r"vot|ballot|coalition|表决|投票|票数|联盟", request, re.I
    ):
        anchors.pop("game-weighted-voting", None)
    if "ml-collaborative-filtering" in anchors and not re.search(
        r"coincid|collision|at least one pair|生日|碰撞|重号", request, re.I
    ):
        anchors.pop("stat-all-distinct", None)
    if "sig-linear-filter" in anchors and re.search(
        r"attenuat|stop.band|pass.band|gain|增益|衰减|压低|通带|阻带", request, re.I
    ):
        anchors.pop("sig-dft-fft", None)
    if (
        "stat-empirical-summary" in anchors
        and re.search(r"(?:quantile|percentile|median|分位|中位数)", request, re.I)
        and not re.search(r"integral|area under|integrat|积分|累计量|求积", request, re.I)
    ):
        anchors.pop("num-quadrature", None)
    if "ts-var" in anchors and re.search(r"joint|jointly|多变量|联合|相互", request, re.I):
        anchors.pop("ts-sarima", None)
    if "inverse-nonlinear-calibration" in anchors and re.search(
        r"initial guess|初始猜测|初始点|初值选择", request, re.I
    ):
        anchors.pop("ctrl-kalman-linear", None)
    if "game-zero-sum" in anchors:
        anchors.pop("ctrl-local-menu", None)
    if "eval-pca" in anchors:
        anchors.pop("stat-anova", None)
    if "ctrl-kalman-linear" in anchors:
        anchors.pop("ts-garch", None)
    # Outputs of a model can be stricter than the generic calculation used
    # inside it. Resolve only explicit, direct objectives, not a partial cue.
    if (
        "sig-hilbert-analytic" in anchors
        and "sig-hilbert-analytic" not in partial
        and re.search(r"phase|analytic signal|瞬时|解析信号|相位", request, re.I)
    ):
        if not re.search(
            r"also.{0,22}spectrum|whole.record spectrum|另求频谱|同时.{0,12}频谱", request, re.I
        ):
            anchors.pop("sig-dft-fft", None)
    if (
        "ts-vecm" in anchors
        and "ts-vecm" not in partial
        and re.search(r"adjust|correct|revert|调整|修正|拉回", request, re.I)
    ):
        anchors.pop("ts-cointegration", None)
        anchors.pop("ts-var", None)
    if (
        "ts-arima" in anchors
        and "ts-arima" not in partial
        and re.search(r"level forecast|forecast.{0,32}level|原序列|水平预测|还原", request, re.I)
        and not re.search(
            r"conditional variance|volatility|variance equation|动态方差|条件方差|波动率", request, re.I
        )
    ):
        anchors.pop("ts-garch", None)
    if (
        "num-finite-difference" in anchors
        and "num-finite-difference" not in partial
        and re.search(
            r"rate of change|derivative|speed at|instantaneous|每秒.{0,5}改变|加速度|求.{0,6}导数|瞬时",
            request,
            re.I,
        )
        and not re.search(
            r"integral|accumulated|total distance|积分|同时.{0,10}位移|总路程|累计", request, re.I
        )
    ):
        anchors.pop("num-quadrature", None)
    if (
        "mech-steady-bar" in anchors
        and "mech-steady-bar" not in partial
        and re.search(
            r"at equilibrium|steady state|no longer chang|不再变化|达到稳态|长期稳定", request, re.I
        )
        and not re.search(r"transient|time stepping|time step|瞬态|随时间的|时间步", request, re.I)
    ):
        anchors.pop("mech-heat-diffusion-cn", None)
    if (
        "stat-poisson" in anchors
        and re.search(
            r"variance (?:equals|is equal to) (?:the )?(?:conditional )?mean|方差等于(?:其)?(?:条件)?(?:均值|期望)",
            request,
            re.I,
        )
        and not re.search(r"overdispers|greater than|larger than|过离散|额外离散|大于均值", request, re.I)
    ):
        anchors.pop("stat-negative-binomial", None)
    if "stat-ols" in anchors and re.search(
        r"(?<!un)equal (?:precision|variance|influence|weights?)|same precision|same variance|common variance|等权|同方差|方差相同|精度相同",
        request,
        re.I,
    ):
        anchors.pop("stat-wls", None)
    if "ml-hmm" in anchors:
        anchors.pop("sim-markov", None)
        anchors.pop("ctrl-kalman-linear", None)
    if "ctrl-kalman-linear" in anchors and re.search(
        r"conditional mean|conditional variance|filter|state estimate|given the readings|条件均值|条件方差|滤波|逐次更新",
        request,
        re.I,
    ):
        anchors.pop("sim-brownian", None)
    if "sim-cellular" in anchors:
        anchors.pop("sig-box-counting", None)
    if "sim-mdp" in anchors:
        anchors.pop("sim-markov", None)
    for specific, generic in (
        ("long-equilibrium", "ts-cointegration"),
        ("latent-process", "sim-markov"),
        ("scheduled-flow", "disc-mincost-flow"),
        ("system-identification", "ctrl-local-menu"),
        ("basket-support", "sim-agent"),
        ("counts", "stat-share-account"),
    ):
        if specific in topics:
            if (generic == "ts-cointegration" and generic in anchors and generic not in partial and not wide
                    and re.search(r"test|reference values|critical values|residual|检验|临界值|残差",request,re.I)
                    and not re.search(r"predict (?:both|the next)|correction speed|forecast (?:both|the next)|纠偏速度|预测未来|误差修正", request,re.I)):
                anchors.pop("ts-arima",None)
                anchors.pop("stat-correlation",None)
                continue
            anchors.pop(generic, None)
    material = {}
    for r in table["routes"]:
        for m in r["methods"]:
            if m.get("role", "candidate") in ("candidate", "baseline"):
                material.setdefault(m["card"], []).append(
                    set(m["requires"]) | set(r.get("additional_conditions", []))
                )
    candidates = []
    pending = []
    for cid, (extra, proof) in anchors.items():
        if (
            cid in rejected
            or cid in row.get("operation_conflicts", {})
            or cid in row.get("target_conflicts", {})
            or cid in row["excluded_methods"]
            or cid not in cards
            or cid in AUXILIARY
            or cid in seen
            and cid not in existing
        ):
            continue
        c = cards[cid]
        if cid == "sim-mm1" and facts.get("finite_capacity") is True:
            continue
        if c["family"] == "time-series" and (
            ((cid in partial or cid in support) and row["forecast_review"] == "NOT_REQUESTED")
            or history_only(request)
            or facts.get("forecast_clock") is False
            or facts.get("ordered_history") is False
        ):
            continue
        if c["family"] in {"statistics", "machine-learning", "time-series"} and facts.get(
            "continuous_mechanism"
        ):
            continue
        if c["family"] == "machine-learning" and facts.get("labels") is False and "labels" in extra:
            continue
        if (
            cid == "opt-lp"
            and facts.get("integer_decisions")
            or cid in {"sim-mdp", "disc-dp", "opt-stochastic"}
            and (facts.get("stage_separable") or facts.get("nonanticipative_law") is False)
        ):
            continue
        inherited = material.get(cid, [])
        required = (
            (set.intersection(*inherited) if inherited else set()) | set(extra) | set(EXTRA.get(cid, ()))
        )
        if c["family"] == "time-series":
            required.add("ordered_history")
            if row["forecast_review"] != "NOT_REQUESTED":
                required.add("forecast_clock")
        if any(facts.get(k) is False for k in required):
            # Unrecognized scope cannot re-enable the same rejected relationship.
            continue
        if cid in partial:
            if cid not in existing:
                pending.append((partial[cid][0], cid, proof, sorted(required)))
            continue
        score = (
            support.get(cid, {}).get("priority", 0.0),
            cid not in support,
            len(proof),
            sum(min(10, len(e["text"])) for e in proof),
            cid in existing,
        )
        candidates.append((score, cid, proof, sorted(required)))
    if not candidates and not pending:
        return row
    candidates.sort(key=lambda x: (tuple(-n for n in x[0]), x[1]))
    # Measurement noise can be homoscedastic even when the intercept
    # and slope vary across subjects. Retain the pooled line as a check.
    if (
        not wide
        and "stat-mixed-effects" in anchors
        and "stat-mixed-effects" not in partial
        and re.search(
            r"random (?:intercepts?|slopes?)|subject.specific (?:slopes?|intercepts?)|"
            r"随机(?:斜率|截距)|(?:每|各).{0,10}(?:自己的|各自的|独立的).{0,12}(?:斜率|截距)",
            request, re.I,
        )
    ):
        candidates.sort(key=lambda entry: entry[1] in {"stat-ols", "stat-wls", "stat-panel-fixed-effects"})
    if not wide:
        direct = {k for k, meta in origin.items() if meta.get("output_first")}
        _priorities(candidates, request, partial, direct & {v[1] for v in candidates})
    # Insert at most two secondary hypotheses. Preserve an existing high
    # priority candidate, and never pad a shortlist to the evaluation depth.
    room = 2 if not candidates and not existing else 1
    pending.sort(key=lambda z: (-z[0], z[1]))
    candidates.extend(pending[:room])
    if wide:
        # A shadow hypothesis uses the very same eligibility checks above.
        # A longer excerpt cannot displace a specific or named first choice.
        return _append_conditional(row, candidates, cards, facts, table, make_card, support)
    amended = []
    for _, cid, proof, required in candidates:
        if len(amended) == 3:
            break
        if cid in existing:
            live = existing[cid]
            # Never silently upgrade REVIEW when a new discriminator is unknown.
            if any(facts.get(key) is None for key in required):
                live = {**live, "disposition": "CONDITIONAL", "missing": list(live["missing"])}
                live["missing"].extend(table["facts"][k] for k in required
                                       if facts.get(k) is None and table["facts"][k] not in live["missing"])
                for group in routes:
                    if group["topic"] == live["topic"]:
                        for m in group["candidates"]:
                            if m["card_id"] == cid:
                                m.update(disposition=live["disposition"], missing=list(live["missing"]))
        else:
            c = cards[cid]
            item = make_card(c, required, facts, "candidate", table["facts"])
            if item["disposition"] == "REJECTED" or item["role"] != "candidate":
                continue
            # The structural relation itself still needs a mathematical check.
            item["disposition"] = "CONDITIONAL"
            if cid in partial:
                item["missing"].append("原问只支持部分关系，采用前逐项核实限定与观测对象。")
                item["limited_to"] = "partial_relation"
            item["missing"].extend(x for x in c["minimum_data"][:1] if x not in item["missing"])
            live = dict(topic="relation-" + cid, **item)
            routes.append(
                dict(
                    topic=live["topic"],
                    patterns=[],
                    matched=[e["text"] for e in proof],
                    output_types=[],
                    upstream_task=None,
                    baseline=c["baseline"],
                    candidates=[item],
                    first_check=c["verification"][0]["method"],
                    fallback=_as_text(c["fallback"]),
                )
            )
        amended.append(dict(candidate=live, fragments=proof, conditions=required))
    if not amended:
        return row
    primary = {z["candidate"]["card_id"] for z in amended}
    before = row["comparison_order"]
    exact = [z["candidate"] for z in amended if z["candidate"]["card_id"] not in partial]
    latent = [z["candidate"] for z in amended if z["candidate"]["card_id"] in partial]
    prior = [a for a in before if a["card_id"] not in primary]
    slot = max(0, 3 - len(exact))
    row["comparison_order"] = exact + prior[:slot] + latent + prior[slot:]
    narrower = {
        "mech-heat-diffusion-cn": {"steady-source"},
        "inverse-tsvd": {"system-identification"},
        "stat-pls": {"system-identification"},
        "opt-recourse-menu": {"forecast"},
        "disc-network-metrics": {"bottleneck-flow", "capacity-assignment"},
        "num-quadrature": {"draining"},
        "disc-dp": {"occupancy"},
        "ml-association-apriori": {"assignment-menu"},
        "stat-choice-logit": {"assignment-menu", "deployment-outcome"},
        "disc-ordered-schedule": {"ode", "traffic"},
        "sim-finite-capacity": {"balance"},
        "sim-fluid-wait": {"resource-network", "population"},
        "ts-garch": {"paired-lag"},
        "opt-sphere-cover": {"event-location","resource-network"},
        "mech-contact-envelope": {"validation-transfer"},
        "sim-corridor-flow": {"share-association"},
        "disc-mst": {"composition-shift"},
        "ts-seasonal-naive": {"occupancy"},
        "game-shapley": {"equipment-routing"},
        "sig-ica": {"preference-choice"},
    }
    if not re.search(
        r"另行|同时(?:设计|求出)|分别求|单独计算|同时给出|additionally|also (?:derive|construct|find|estimate)|separately|second task|both steady and",
        request,
        re.I,
    ):
        minor = {t for cid in primary - partial.keys() for t in narrower.get(cid, ())}
        removed = [x for x in row["comparison_order"] if x["topic"] in minor and x["card_id"] not in primary]
        if removed:
            row["secondary_topics"] = sorted({x["topic"] for x in removed})
            row["comparison_order"] = [x for x in row["comparison_order"] if x not in removed]
            row["gaps"].append("背景词还触发了其他路线，已留在明细。若另有独立任务，拆开后单独检查。")
    row["math_evidence"] = []
    for z in amended:
        cid = z["candidate"]["card_id"]
        core = cards[cid]["mathematics"]["core"]
        row["math_evidence"].append(
            dict(
                card_id=cid,
                fragments=z["fragments"],
                conditions=z["conditions"],
                support=(
                    partial[cid][3] if cid in partial else {"scope": "conjunction", **origin.get(cid, {})}
                ),
                relation=core[0] if isinstance(core, list) else core,
                countercheck=cards[cid]["verification"][0]["method"],
            )
        )
    row["work_review"] = "CANDIDATES"
    row["gaps"] = [s for s in row["gaps"] if "未匹配到结构化路线" not in s and "未匹配到模型路线" not in s]
    return row


def _independent_cues(request, anchors, existing, topics, *, discriminate=False):
    """Avoid a new primary based on generally applicable words alone."""
    # Broad patterns are useful only for an actual request. A description of
    # an example or a request for corrections is insufficient.
    if not re.search(
        r"[?？]|\b(?:what|how|which|when|predict|estimate|infer|determine|explain|give|compute|"
        r"fit|calculate|derive|identify|provide|choose|classify|design|formulate|select|assign|"
        r"find|return|supply|recover|reconstruct|report|draw|show|plan|rank|evaluate|construct|minimi[sz]e|maximi[sz]e|compare)\b|"
        r"求|如何|怎样|估计|推断|判断|给出|列出|指出|推导|计算|评估|设计|拟合|建立|估算|"
        r"预测|比较|找出|确定|选出|选择|决定|构造|说明|算出|分析|安排|划分|能否",
        request,
        re.I,
    ):
        return {}, {}
    lex = {} if discriminate else _bundle().match(request)
    support = {}
    anchors = {cid: d for cid, d in anchors.items() if cid not in existing}
    # Use a partial paraphrase only if the card fields provide a second
    # signal. A single decisive missing group stays explicit in the record.
    if not anchors and not discriminate:
        for d, (cid, extra, patterns) in enumerate(BROAD, 1):
            if cid not in lex or cid in existing or cid in AUXILIARY or len(patterns) < 4:
                continue
            rank, _, shared = lex[cid]
            if rank > (2 if existing else 4) or shared < 2:
                continue
            if cid in VETO and VETO[cid].search(request):
                continue
            absent = [j for j, p in enumerate(patterns) if not p.search(request)]
            if len(absent) != 1:
                continue
            proof = _witness(request, [p for j, p in enumerate(patterns) if j != absent[0]], 0)
            if not proof or cid in anchors and len(anchors[cid][1]) >= len(proof):
                continue
            anchors[cid] = (extra, proof)
            support[cid] = dict(
                scope="incomplete alternative wording",
                field_rank=rank,
                shared_terms=shared,
                confirmed_groups=len(proof),
                required_groups=len(patterns),
                missing_group=absent[0] + 1,
                alternate_row=d,
                source_sha256=_bundle().hash,
            )
    if re.search(
        r"no other (?:event|outcome)|no competing|without competing|不存在竞争|无竞争|没有其他事件",
        request,
        re.I,
    ):
        anchors.pop("stat-competing-incidence", None)
    if re.search(r"no (?:other )?uncertainty|given exactly|均为确定|没有不确定", request, re.I):
        anchors.pop("opt-robust", None)
    _essential = {
        "stat-risk-set": r"censor|follow.up|observation end|last seen|survival|lost to|study end|working at|right.censor|跟踪|随访|删失|失访|观察截止|寿命|停止观察|仍在观察|最后一次",
        "num-piecewise-linear": r"linear|straight|constant rate|constant slope|unchanging speed|constant velocity|线性|直线|斜率不变|匀速",
        "disc-time-expanded-flow": r"\b(?:transport\w*|move\w*|ship\w*|wait\w*|transit|link\w*|arcs?|network|throughput|routes?|node\w*|travel)\b|中转|运输|线路|流量|调拨|路段|转运|路网|节点|通过量",
        "ctrl-kalman-linear": r"gaussian|noise|varianc|uncertaint|disturbance|normal error|高斯|噪|方差|不确定|扰动",
        "sim-mdp": r"probabili|chance|transition|转移|概率|可能性",
        "disc-bellman-ford": r"negati|credit|rebate|subsid|refund|折扣|负|补贴|返现|返还",
        "disc-flow": r"capac|upper bound|limit|at most|up to|throughput|最多|容量|运力|上限|限额|至多",
        "opt-robust": r"unknown|uncertain|range of (?:possible|values)|admissible|any value|vary|varies|不确定|未知|波动|任意|浮动|扰动",
        "opt-minimax-regret": r"worst|largest|maximum|biggest|greatest|最坏|最大|最不利|最差",
        "game-stackelberg": r"observ|after|respond|sees?|follower|second (?:player|firm)|then (?:choos|pick|select)|react|responds?|看到|跟随|后者|得知|观察|回应|反应|再决定|后选",
        "stat-all-distinct": r"independen|replacement|all different|any two|duplicates?|coincid|collision|同号|相撞|重合|两两|两人|独立|重复出现|任意两",
        "sig-delaunay-voronoi": r"nearest|closest|equidistant|bisector|最近|等距|垂直平分",
        "mech-discharge-cutoff": r"cutoff|cut.off|threshold|shut|fall below|first.{0,24}reach|何时|低于|关机|切断|截止|阈值|首次",
        "stat-competing-incidence": r"compet|mutually|preclud|prevent|exclud|terminal|either|互斥|竞争|阻止|一旦|不能再|其他原因|多种结局|两种结局",
        "sim-finite-capacity": r"block\w*|full|refus|leaves?|turn\w* away|reject|immediate|满|不能进入|流失|拒绝|拒收",
        "mech-normal-impact": r"impact|strike|collis|blow|brief contact|碰撞|撞击|冲击|撞上|接触时间",
    }
    anchors = {
        cid: z
        for cid, z in anchors.items()
        if cid not in _essential or re.search(_essential[cid], request, re.I)
    }
    if "coupled-history" in topics:
        for cid in ("ts-garch", "ctrl-kalman-linear", "stat-panel-fixed-effects", "ts-moving-average"):
            anchors.pop(cid, None)
    if "finite-repairs" in topics or "reservation-limit" in topics:
        anchors.pop("stat-poisson", None)
    if re.search(r"抽样不重|样本不重|分层抽|(?:层|类|组|区)内不重复", request):
        anchors.pop("stat-all-distinct", None)
    if "battery" in topics:
        anchors.pop("mech-linear-compartments", None)
        anchors.pop("sim-markov", None)
    if "counts" in topics:
        anchors.pop("stat-wls", None)
    if re.search(r"不放回|无放回|without replacement", request, re.I):
        anchors.pop("stat-bootstrap", None)
    if "ctrl-kalman-linear" in existing and not re.search(
        r"increments?|barrier|first passage|crossing|增量|首达|越界", request, re.I
    ):
        anchors.pop("sim-brownian", None)
    if "receiving-capacity" in topics:
        anchors.pop("sim-fluid-wait", None)
    if ("stat-risk-set" in existing or "censored-duration" in topics) and not re.search(
        r"competi|either|mutually|two (?:causes|types|events)|互斥|竞争|两种原因|二者|两类事件",
        request,
        re.I,
    ):
        anchors.pop("stat-competing-incidence", None)
    if (
        re.search(r"neither|no (?:player|one)|unilateral|单方|任何一方|单独改变", request, re.I)
        and "game-nash" in anchors
    ):
        anchors.pop("game-stackelberg", None)
    if re.search(r"not (?:a |an )?random|no random|non.random|非随机|不是随机|不随机", request, re.I):
        anchors.pop("stat-stratified-share", None)
    viable = {}
    for cid, (extra, proof) in anchors.items():
        if cid in existing or len(proof) < 3:
            continue
        notable = {
            p["text"].casefold()
            for p in proof
            if len(p["text"]) >= (3 if p["text"].isascii() else 2) and not _WEAK.fullmatch(p["text"])
        }
        rank, _, shared = lex.get(cid, (len(lex) + 500, 0, 0))
        specific = (
            cid == "disc-mst"
            and cid not in support
            and re.search(
                r"paid (?:only )?once|one.time|connected network|be reached|reachable|连通|一次付|只付一次|连成一片",
                request,
                re.I,
            )
        )
        if discriminate:
            if len(notable) >= 2:
                viable[cid] = (extra, proof)
            continue
        if existing and (rank > 10 or shared < 2) and not specific:
            continue
        if len(notable) >= 2 and (specific or rank <= 16 or len(proof) >= 4 and len(notable) >= 3):
            viable[cid] = (extra, proof)
    return viable, support


def _append_conditional(row, candidates, cards, facts, table, make_card, support):
    """Keep a small set of additional checks. Respect stronger evidence."""
    before = row["comparison_order"]
    prior = list(row.get("math_evidence", []))
    allowance = min(3 - len(prior), 1 if before else 2)
    if allowance <= 0:
        return row
    added = []
    for _, cid, proof, required in candidates:
        if len(added) >= allowance:
            break
        c = cards[cid]
        x = make_card(c, required, facts, "candidate", table["facts"])
        if x["failed"] or x["disposition"] == "REJECTED" or x["role"] != "candidate":
            continue
        x["disposition"] = "CONDITIONAL"
        x["limited_to"] = "alternative_relation"
        if cid in support and support[cid]["scope"] == "cross-checked cues":
            x["limited_to"] = "evidence_check"
            x["missing"].append("候选仅用于比较。须另查未匹配的关系与必要输入。")
            if "missing_group" in support[cid]:
                x["missing"].append("关系表中有一个条件未能从原文定位。")
        elif cid in support:
            x["limited_to"] = "partial_relation"
            x["missing"].append("还有一组条件没有原文支持，先核对相应模型关系、题设和反例。")
        x["missing"].append("仅从题意的不同说法得到假设。核对所求量、输入与约束后再比较。")
        x["missing"].extend(s for s in c["minimum_data"][:1] if s not in x["missing"])
        alt = dict(topic="relation-" + cid, **x)
        added.append(alt)
        v = c["verification"][0]["method"]
        row["routes"].append(
            dict(
                topic=alt["topic"],
                patterns=[],
                matched=[p["text"] for p in proof],
                output_types=[],
                upstream_task=None,
                baseline=c["baseline"],
                candidates=[x],
                first_check=v,
                fallback=_as_text(c["fallback"]),
            )
        )
        core = c["mathematics"]["core"]
        row.setdefault("math_evidence", []).append(
            dict(
                card_id=cid,
                fragments=proof,
                conditions=required,
                support=support.get(cid, {"scope": "alternative wording", "confirmed_groups": len(proof)}),
                relation=core[0] if isinstance(core, list) else core,
                countercheck=v,
            )
        )
    if added:
        # A documented mechanism can outrank a background-only match.
        # This is restricted to two incompatible pairs. Do not promote
        # truncated matches, existing refusals or an explicit named method.
        pos = 3
        if before and not prior and not row.get("mentions") and len(added) == 1:
            cid = added[0]["card_id"]
            if cid not in support and (cid, before[0]["topic"]) in {
                ("disc-mst", "coverage-sites"),
                ("stat-risk-set", "renewal"),
            }:
                pos = 0
                question = (
                    "是否要求所有点连通、连接成本只付一次"
                    if cid == "disc-mst"
                    else "是否观察到确切的失效时刻，以及提前停止观察能否视为独立删失"
                )
                row["gaps"].append("先核对" + question + "。原有候选仍在下方。")
        row["comparison_order"] = before[:pos] + added + before[pos:]
        row["work_review"] = "CANDIDATES"
        row["gaps"] = [
            s for s in row["gaps"] if "未匹配到结构化路线" not in s and "未匹配到模型路线" not in s
        ]
    return row
