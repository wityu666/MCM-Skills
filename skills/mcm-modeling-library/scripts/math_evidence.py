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
    "stat-competing-incidence": r"no other (?:event|outcome).{0,12}(?:prevent|preclud)|there (?:are|is) no competing|without competing events|不存在竞争|无竞争事件|没有其他事件",
    "disc-mincost-flow": r"开机费|只有开机|启用费|固定启动|固定启用|开通费用|fixed (?:opening|activation|setup) (?:charge|cost|fee)|startup fee|fixed.charge",
    "stat-risk-set": r"continuous (?:expansion|growth) rate|(?:扩展|增长|新增)速率.{0,22}(?:未占|尚未覆盖|饱和)",
    "num-piecewise-linear": r"penaliz|penalis|smoothness penalt|squared differences|正则|惩罚|差的平方和|差值平方",
    "stat-all-distinct": r"不重复抽|抽.{0,12}不重复|不放回|无放回|without replacement|all different costs|no two adjacent|distinct (?:treatments?|costs?)",
    "sim-station-chain": r"turned away|turns away|leaves? immediately|(?:finite|limited) (?:capacity|waiting room|queue)|满员离开|拒绝进入|无处等待|有限排队空间",
    "ts-calendar-paths": r"误差控制|每小时.{0,6}(?:以内|容差)|within (?:one|a) unit per hour",
    "disc-time-expanded-flow": r"cannot save (?:unused|idle) capacity|fluid queue|连续排队|不能储存剩余产能",
    "ctrl-kalman-linear": r"sequence of (?:hidden |operating )?(?:states|modes)|状态序列|完整工况|整条最可能",
    "ml-gaussian-mixture": r"random (?:intercept|slope)|partial pooling|random effects|mixed.effects|随机截距|随机斜率",
    "inverse-nonlinear-calibration": r"even without noise|even if .{0,10}noiseless|cannot distinguish|没有噪声|能否.{0,12}唯一确定|灵敏度列",
    "sim-monte-carlo": r"不放回|不重复|无放回|without replacement|分层|类内等概率|不(?:会|许)?重复抽",
    "disc-floyd": r"brokerage|betweenness|paid (?:for )?once|all pairs of sensors are linked|次数占比|中介中心性|只付一次",
    "disc-bellman-ford": r"非负权|无负边|没有负边|non[- ]?negative|no negative (?:edge|weight)",
    "disc-dijkstra": r"(?<!non)(?<!non-)(?<!non )negative (?:edge|weight)|(?<!非)(?<!无)负权边",
    "disc-knapsack": r"(?<!不)可拆分|允许拆开|可取部分|fractional (?:item|knapsack)|splittable|allow.{0,16}fractions? of",
    "mech-logistic-growth": r"捕食|每代更新|predat|discrete generations?|holding tank|service capacity|tank large enough|排队积压",
    "mech-steady-bar": r"transient|time step|瞬态|非稳态|时间步",
    "opt-scenario-cvar": r"without probabilities|no (?:joint |scenario )?probabilities|不设概率|未知概率|概率未知|无概率|不给概率|不.{0,9}报概率|不愿.{0,8}概率|不使用概率",
    "ts-seasonal-naive": r"没有周期|无周期|无季节性|no (?:cycle|seasonality|repeating pattern)",
    "sim-mm1": r"(?:two|multiple|several|many) (?:clerks?|servers?|agents?)|多个窗口|两名|多服务台|finite capacity|capacity limit|容量有限",
    "ctrl-lqr-discrete": r"(?<!in)finite[ -]horizon(?! is infinite)|time.varying feedback|有限时域|限定期数",
    "stat-bradley-terry": r"allow(?:s)? ties|including draws|允许平局",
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
SPECIFIC = _load(_EXACT)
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


def observe(request, *, rules=RULES):
    """Evidence by card. Excerpts refer to the exact unnormalized input."""
    found = {}
    prev = 0
    for stop, origin in [*(m.span() for m in _SEP.finditer(request)), (len(request), len(request))]:
        text = request[prev:stop]
        if text.strip():
            for cid, facts, patterns in rules:
                if cid in VETO and VETO[cid].search(text):
                    continue
                proof = _witness(text, patterns, prev)
                if proof and (cid not in found or len(proof) > len(found[cid][1])):
                    found[cid] = (facts, proof)
        prev = origin
    return found


# Do not treat the occurrence of a word in one example as a model decision.
# Independently index the inputs, output and mathematical parts of each card.
# The example is one more source of wording. No model weights are required.
class _EvidenceIndex:
    def __init__(self, catalog, examples):
        from related_questions import terms

        docs = [json.loads(q) for q in (catalog, examples)]
        cards = {v["id"]: v for v in docs[0]["cards"]}
        ex = {v["id"]: v for v in docs[1]["examples"]}
        if (
            len(cards) != len(docs[0]["cards"])
            or set(cards) != set(ex)
            or len(ex) != len(docs[1]["examples"])
            or not cards
        ):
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
        self.hash = hashlib.sha256(catalog + examples).hexdigest()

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
    for cid, extra, pats in SPECIFIC:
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
        or len(row["knowledge_gaps"]) != 1
        or row["forecast_review"] == "INSUFFICIENT"
        or len(row["physical_baselines"]) != 1
    ):
        return row
    m = row["physical_baselines"][0]
    cid = m["card_id"]
    if (
        m["role"] != "candidate"
        or m["disposition"] != "CONDITIONAL"
        or m["failed"]
        or cid in row["excluded_methods"]
    ):
        return row
    if re.search(
        r"未知|缺少|未给|无法获得|未测|unspecified|not given|is missing|unknown|unmeasured|not available|real.world|实地预测",
        request,
        re.I,
    ):
        return row
    entry = observe(request, rules=SPECIFIC).get(cid) or observe(request, rules=BROAD).get(cid)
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


def match_basis(row, request, cards, facts, table, make_card, history_only):
    """Retain specific answers first. A broader reading is a separate conditional check."""
    _match(row, request, cards, facts, table, make_card, history_only)
    if (
        row.get("work_review") not in {"CANDIDATES", "MANUAL_REVIEW"}
        or row.get("knowledge_gaps")
        or row.get("output_types")
        or row.get("excluded_methods")
        or row.get("split_review")
        or row.get("kind") == "mixed"
        or any(e.get("support", {}).get("scope") == "conjunction" for e in row.get("math_evidence", []))
        or not isinstance(request, str)
        or len(request) < 30
        or len(request) > 1200
        or _SEP.search(request.strip("\n"))
        or row["forecast_review"] == "INSUFFICIENT"
        or row["communication_output"]
        or row["physical_baselines"]
    ):
        return row
    _match(row, request, cards, facts, table, make_card, history_only, wide=True)
    return row


def _match(row, request, cards, facts, table, make_card, history_only, *, wide=False):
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
    if topics & {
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
    }:
        return row
    if any(r.get("upstream_task") for r in routes):
        return row
    existing = {r["card_id"]: r for r in row["comparison_order"]}
    seen = {
        c["card_id"] for r in routes if r["topic"] not in ("lexical", "mentioned") for c in r["candidates"]
    }
    rejected = {c["card_id"] for r in routes for c in r["candidates"] if c["disposition"] == "REJECTED"}
    if rejected and not existing:
        return row
    anchors = observe(request, rules=BROAD if wide else SPECIFIC)
    support = {}
    if wide:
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
        allowed = {"mech-logistic-growth", "stat-risk-set", "stat-competing-incidence"}
        anchors = {
            k: v for k, v in anchors.items() if k in allowed and k not in partial and k not in support
        }
    if "deployment-outcome" in topics:
        # Choice among alternatives is distinct from a future purchase label.
        specific = {"mech-logistic-growth", "stat-choice-logit"}
        anchors = {
            k: v for k, v in anchors.items() if k in specific and k not in partial and k not in support
        }
        if not anchors:
            return row
    if "space-time-spread" in topics:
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
    if "stat-choice-logit" in anchors and "stat-choice-logit" not in partial:
        anchors.pop("stat-bradley-terry", None)
    if (
        "mech-heat-diffusion-cn" in anchors
        and "mech-heat-diffusion-cn" not in partial
        and not re.search(r"frequenc|spectrum|harmonics|频域|频率|谐波|频谱", request, re.I)
    ):
        anchors.pop("sig-dft-fft", None)
    if "mech-discharge-cutoff" in anchors and re.search(
        r"fixed temperature|isothermal|恒温|等温|温度.{0,4}不变", request, re.I
    ):
        anchors.pop("mech-battery-soc-rc-thermal", None)
    if "stat-negative-binomial" in anchors and re.search(
        r"overdispers|exceeds? (?:the )?mean|larger than (?:the )?mean|greater than (?:the )?mean|"
        r"quadratic|过离散|方差.{0,20}(?:大于|高于|平方|²)|均值平方",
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
    if "opt-single-period" in anchors:
        anchors.pop("opt-scenario-cvar", None)
    if "stat-stratified-share" in anchors:
        anchors.pop("sim-monte-carlo", None)
    if "inverse-tikhonov" in anchors:
        anchors.pop("stat-ols", None)
    if "disc-delivery-cut" in anchors:
        anchors.pop("disc-flow", None)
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
            or cid in row["excluded_methods"]
            or cid not in cards
            or cid in AUXILIARY
            or cid in seen
            and cid not in existing
        ):
            continue
        c = cards[cid]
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
            cid not in support,
            len(proof),
            sum(min(10, len(e["text"])) for e in proof),
            cid in existing,
        )
        candidates.append((score, cid, proof, sorted(required)))
    if not candidates and not pending:
        return row
    candidates.sort(key=lambda x: (tuple(-n for n in x[0]), x[1]))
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
            if live["disposition"] == "REVIEW" and any(facts.get(key) is None for key in required):
                live = {**live, "disposition": "CONDITIONAL", "missing": list(live["missing"])}
                live["missing"].extend(table["facts"][k] for k in required if facts.get(k) is None)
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
        "ml-association-apriori": {"assignment-menu"},
        "stat-choice-logit": {"assignment-menu", "deployment-outcome"},
        "disc-ordered-schedule": {"ode", "traffic"},
        "sim-finite-capacity": {"balance"},
        "sim-fluid-wait": {"resource-network", "population"},
        "ts-garch": {"paired-lag"},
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
        removed = [
            x for x in row["comparison_order"] if x["topic"] in minor and x["card_id"] not in primary
        ]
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
                support=partial[cid][3] if cid in partial else {"scope": "conjunction"},
                relation=core[0] if isinstance(core, list) else core,
                countercheck=cards[cid]["verification"][0]["method"],
            )
        )
    row["work_review"] = "CANDIDATES"
    row["gaps"] = [s for s in row["gaps"] if "未匹配到结构化路线" not in s and "未匹配到模型路线" not in s]
    return row


def _independent_cues(request, anchors, existing, topics):
    """Avoid a new primary based on generally applicable words alone."""
    # Broad patterns are useful only for an actual request. A description of
    # an example or a request for corrections is insufficient.
    if not re.search(
        r"[?？]|\b(?:what|how|which|when|predict|estimate|infer|determine|explain|give|compute|"
        r"fit|calculate|derive|identify|provide|choose|classify|design|formulate|select|assign|"
        r"find|report|draw|show|plan|rank|evaluate|construct|minimi[sz]e|maximi[sz]e|compare)\b|"
        r"求|如何|怎样|估计|推断|判断|给出|列出|指出|推导|计算|评估|设计|拟合|建立|估算|"
        r"预测|比较|找出|确定|选出|选择|决定|构造|说明|算出|分析|安排|划分|能否",
        request,
        re.I,
    ):
        return {}, {}
    lex = _bundle().match(request)
    support = {}
    anchors = {cid: d for cid, d in anchors.items() if cid not in existing}
    # Use a partial paraphrase only if the card fields provide a second
    # signal. A single decisive missing group stays explicit in the record.
    if not anchors:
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
        "num-piecewise-linear": r"linear|straight|constant rate|constant slope|线性|直线|斜率不变|匀速",
        "disc-time-expanded-flow": r"\b(?:transport\w*|move\w*|ship\w*|wait\w*|transit|link\w*|arcs?|network|throughput|routes?|node\w*|travel)\b|中转|运输|线路|流量|调拨|路段|转运|路网|节点|通过量",
        "ctrl-kalman-linear": r"gaussian|noise|varianc|uncertaint|disturbance|normal error|高斯|噪|方差|不确定|扰动",
        "sim-mdp": r"probabili|chance|transition|转移|概率|可能性",
        "disc-bellman-ford": r"negati|credit|rebate|subsid|refund|折扣|负|补贴|返现|返还",
        "disc-flow": r"capac|upper bound|limit|at most|up to|throughput|最多|容量|运力|上限|限额|至多",
        "opt-robust": r"unknown|uncertain|range of (?:possible|values)|admissible|any value|vary|varies|不确定|未知|波动|任意|浮动|扰动",
        "opt-minimax-regret": r"worst|largest|maximum|biggest|greatest|最坏|最大|最不利|最差",
        "game-stackelberg": r"observ|after|respond|sees?|follower|second (?:player|firm)|react|responds?|看到|跟随|后者|得知|观察|回应|反应|再决定|后选",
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
        if cid in support:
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
