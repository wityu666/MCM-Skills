"""Small, offline mathematical ranker for requests with weak direct evidence.

Scores come from aggregated, regularized associations of common text features
with tasks. They are not probabilities or a license to relax an assumption.
Read the request or an explicitly logged suffix to check an output. No ID or
retrieved answer contributes to a score.
"""

from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from math import exp, fsum, isfinite, sqrt
from pathlib import Path
import re

ENABLED = True
PARAMS = Path(__file__).resolve().parents[1] / "assets" / "transfer-weights.json"
_NUMERIC = re.compile(r"\b[a-zA-Z]\d+|[₀-₉\d]+(?:\.\d+)?|[a-zA-Z]+_\d+")
_TOKEN = re.compile(r"[a-z]{2,}|[\u3400-\u9fff]|[#=∑√×≤≥±^%⇒²~→∫]")
_CHINESE = re.compile(r"[\u3400-\u9fff]{2,3}")
_SURFACE = re.compile(r"(?:[a-z]{2,}(?: [a-z]{2,})?|[\u3400-\u9fff]{1,3}|[#=∑√×≤≥±^%⇒²~→∫])")
_SUFFIXES = [re.compile(r"([a-z]{4,})" + s + r"$") for s in ("ing", "ed", "s")]
_ASK = re.compile(
    r"\?|？|给我|保存的记录|请|求|怎样|怎么|需要|如何|哪些|选出|估计|安排|分配|分析|计算|决定|制定|设计|几何|多少|给出|反推|还原|识别|推断|重建|找出|选择|拟合|仿真|建模|测算|判定|确定|预测|推导|绘制|模拟|帮我|帮忙|能否|希望|算一下|算一遍|"
    r"\b(?:determine|derive|find|fit|report|show|propose|quantify|explain|help|want|calculate|need|"
    r"minimi[sz]e|maximi[sz]e|reduce|increase|give|measure|compare|obtain|estimate|choose|solve|"
    r"select|model|recover|forecast (?:the |a )?(?:next|following|future)|predict|reconstruct|partition|rank|allocate|infer|compute|design|produce|recommend|simulate|approximate|identify|assign|"
    r"work out|formulate|list|divide|interpret|merge|construct|distinguish|evaluate|trace|average|route|build|close|roll)\b|列出|同时算|逐步算|推算|最小化|算前|算两|帮算|给第.{0,15}报",
    re.I,
)
_DENIAL = re.compile(
    r"不使用|不得用|不可使用|不用.{0,8}模型|不要采用|请勿使用|不能采用|不准|不考虑|只复核|只审核|"
    r"没有数据|不建模|数据不足|禁止使用|未提供|资料不足|仅复核|只改|只写|不要求|"
    r"\b(?:do not (?:use|apply|fit|choose|employ|construct|calculate|forecast|predict|estimate|model)|"
    r"without (?:using|applying|fitting)|not allowed|forbidden|do not have|no (?:data|history)|"
    r"(?:only|just) (?:audit|check|review|translate|write|rewrite))\b",
    re.I,
)


def _stem(word):
    for pat in _SUFFIXES:
        word = pat.sub(r"\1", word)
    return word


def features(text):
    """Return distinct terms with one auditable source location each."""
    entries = []
    last = 0
    for match in _NUMERIC.finditer(text):
        for part in _TOKEN.finditer(text, last, match.start()):
            entries.append((_stem(part[0]), part.start(), part.end()))
        entries.append(("#", match.start(), match.end()))
        last = match.end()
    entries.extend((_stem(part[0]), part.start(), part.end()) for part in _TOKEN.finditer(text, last))
    found = {}
    for j, (term, start, stop) in enumerate(entries):
        found.setdefault(term, (start, stop))
        for n in (2, 3):
            if j + 1 < n:
                continue
            parts = entries[j - n + 1 : j + 1]
            start0 = parts[0][1]
            if stop - start0 > 45 or re.search(r"[.。!！?？\n;；]", text[start0:stop]):
                continue
            key = "".join(t[0] for t in parts)
            if _CHINESE.fullmatch(key):
                found.setdefault(key, (start0, stop))
            elif n == 2 and all(t[0].isascii() and t[0].isalpha() for t in parts):
                found.setdefault(" ".join(t[0] for t in parts), (start0, stop))
    return found


_FUNCTION_WORDS = frozenset(
    "the was this that for you by to from on it an and with or at as of we is have my will our such in be me your its".split()
)


def weighted_terms(text, version):
    """Weight complete words and short fragments while retaining original spans."""
    raw = features(re.sub(r"[A-Z]", lambda m: m[0].lower(), text))
    if version == 1:
        return {term: (*ij, 1.0) for term, ij in raw.items()}
    terms = {}
    for term, (start, end) in raw.items():
        if term in _FUNCTION_WORDS:
            continue
        if term.isascii() and term[0].isalpha():
            scale = 0.72 if " " in term else 1.28
            if len(term) >= 5 and " " not in term:
                for i in range(len(term) - 3):
                    terms.setdefault("~" + term[i : i + 4], (start, end, 0.35))
        elif len(term) == 1:
            scale = 0.5 if term.isalnum() else 0.65
        else:
            scale = 0.85 if len(term) == 3 else 1.25
        terms[term] = start, end, scale
    if version in (3, 4):
        # Token positions, not character offsets, prevent the number of
        # digits in a value from changing score weights.
        starts = sorted({a for a, _, _ in terms.values()})
        coefficient = 1.60 if version == 4 else 0.65
        scale = {a: 1 + coefficient * (j / max(len(starts) - 1, 1)) ** 2 for j, a in enumerate(starts)}
        return {k: (a, b, v * scale[a]) for k, (a, b, v) in terms.items()}
    return terms


def _object(pairs):
    item = dict(pairs)
    if len(item) != len(pairs):
        raise ValueError("Duplicate transfer weight")
    return item


def read_parameters(raw):
    cfg = json.loads(raw, object_pairs_hook=_object)
    if (
        not isinstance(cfg, dict)
        or set(cfg) != {"version", "methods", "terms", "bias", "labels"}
        or type(cfg["version"]) is not int
        or cfg["version"] not in (1, 2, 3, 4)
        or cfg["labels"] != ["review", "solve", "write"]
    ):
        raise ValueError("Unknown transfer table")
    methods = cfg["methods"]
    if (
        not isinstance(methods, list)
        or not methods
        or not all(isinstance(c, str) and re.fullmatch("[a-z0-9-]+", c) for c in methods)
        or len(set(methods)) != len(methods)
    ):
        raise ValueError("Invalid transfer methods")

    def check(v):
        return type(v) in (int, float) and abs(v) <= 100 and isfinite(v)

    def vector(v):
        return isinstance(v, list) and len(v) == 3 and all(check(t) for t in v)

    if not vector(cfg["bias"]) or not isinstance(cfg["terms"], dict) or not cfg["terms"]:
        raise ValueError("Invalid transfer coefficients")
    for word, item in cfg["terms"].items():
        if not (
            (
                _SURFACE.fullmatch(word)
                or (cfg["version"] in (2, 3, 4) and re.fullmatch(r"~[a-z]{4}", word))
            )
            and isinstance(item, list)
            and len(item) == 3
            and check(item[0])
            and item[0] >= 1
            and vector(item[1])
            and isinstance(item[2], list)
        ):
            raise ValueError("Invalid transfer feature")
        last = -1
        for pair in item[2]:
            if (
                not isinstance(pair, list)
                or len(pair) != 2
                or type(pair[0]) is not int
                or not last < pair[0] < len(methods)
                or not check(pair[1])
            ):
                raise ValueError("Invalid transfer index")
            last = pair[0]
    return cfg, sha256(raw).hexdigest()


@lru_cache(maxsize=1)
def parameters():
    return read_parameters(PARAMS.read_bytes())


def assess(text, *, model=None):
    """Estimate a work type and one provisional direction. Do not change any plan."""
    if not isinstance(text, str) or not text.strip() or len(text) > 2200:
        raise ValueError("Supply one nonempty, bounded-length question")
    cfg, digest = parameters() if model is None else model
    # Preserve offsets even for Unicode letters whose lowercase form expands.
    words = weighted_terms(text, cfg["version"])
    vocab = cfg["terms"]
    present = [k for k in sorted(words) if k in vocab]
    norm = sqrt(fsum((vocab[k][0] * words[k][2]) ** 2 for k in present))
    if not norm:
        return None
    scores = defaultdict(float)
    pieces = defaultdict(list)
    role = cfg["bias"].copy()
    for word in present:
        scale, w, pairs = vocab[word]
        v = scale * words[word][2] / norm
        for i in range(3):
            role[i] += v * w[i]
        for j, price in pairs:
            value = price * v
            scores[j] += value
            if value > 0:
                pieces[j].append((value, word))
    roles = sorted(range(3), key=lambda k: -role[k])
    r = roles[0]
    exps = [exp(a - role[r]) for a in role]
    out = dict(
        digest=digest,
        terms=len(present),
        suggested=cfg["labels"][r],
        strength=round(1 / fsum(exps), 7),
        role_gap=round((1 - exps[roles[1]]) / fsum(exps), 7),
    )
    if not scores:
        return dict(out, proposal=None)
    order = sorted(scores, key=lambda k: (-scores[k], k))
    first = order[0]
    other = scores[order[1]] if len(order) > 1 else 0.0
    evidence = []
    for value, word in sorted(pieces[first], key=lambda x: (-x[0], x[1])):
        a, b, _ = words[word]
        if (
            word.startswith("~")  # Related fragments of one word never count as separate witnesses.
            or value < 0.004
            or not (len(word.replace(" ", "")) >= 3 or _CHINESE.fullmatch(word))
            or any(a < q["end"] and q["start"] < b for q in evidence)
        ):
            continue
        evidence.append(dict(start=a, end=b, text=text[a:b], term=word, contribution=round(value, 6)))
        if len(evidence) == 7:
            break
    return dict(
        out,
        proposal=cfg["methods"][first],
        score=round(scores[first], 6),
        gap=round(scores[first] - max(0.0, other), 6),
        fragments=sorted(evidence, key=lambda t: t["start"]),
    )


def can_propose(text):
    """Terms alone never replace a new mathematical question."""
    from request_context import joinable

    return (
        36 <= len(text) <= 850
        and bool(_ASK.search(text))
        and not _DENIAL.search(text)
        and ("\n" not in text and "\r" not in text or joinable(text))
        and not re.search(r"\f|[;；]\s*(?:\d+[.)]|[A-Z][.)])|(?:^|[。.!?])\s*第[零一二三四五六七八九十百\d]{1,6}(?:小)?问", text)
    )


# A word with several mathematical uses cannot settle this choice alone.
_REQUIRED = {
    "mech-logistic-growth": r"growth|capacity|saturat|increases?|population|remaining (?:share|space)|fraction|proportion|"
    r"种群|容量|承载|空余|未占|上限|增长|扩大|增加|新增|增速|比例",
    "opt-miqp": r"square|quadratic|times itself|平方|二次|²|\^2",
    "ml-collaborative-filtering": r"recommend (?!the best (?:indicator|measure))|rank the (?:unseen|unrated)|"
    r"unseen|unrated|not (?:yet )?(?:rated|seen)|missing (?:rating|entry|score)|"
    r"评分矩阵|推荐给|个性化推荐|缺失.{0,6}(?:评分|偏好)|未(?:评分|看过|评价|打分)",
    "stat-choice-logit": r"choice set|alternative|one of|menu|same (?:list|page)|候选|同页|名单|备选|选项|同一组",
    "disc-mst": r"connect (?:the )?all|minimum tree|network length|wiring|link all|"
    r"线路总|一条.*一次|连通|互相|共用|全部连接|都接通",
    "ml-dbscan": r"dense|density|isolat|core|noise|outlier|radius|neighbou?r|散点|孤点|半径|离群|密集|噪点|落单|够密|稀疏|孤立|杂点",
    "opt-minimax-regret": r"regret|perfect hindsight|knowing|chosen instead|miss out|forgone|best .{0,12}(?:case|state)|"
    r"后悔|后见|事先知道|预知|早知|选另一个|落后|最吃亏|事后|最优差|选错|最高分作参照|本来能.{0,10}最(?:好|优|高)|gap behind|best available|shortfall .{0,12}best|fall short",
    "ctrl-lqr-discrete": r"quadratic|square|cost matrix|cost matrices|二次|平方|²|\^2",
    "sim-mdp": r"probabili|random|uncertain|chance|discount|stochastic|概率|随机|折现|贴现|不确定",
    "mech-linear-compartments": r"transfer matrix|matrix exponential|eigen|closed.form|conserved total|"
    r"coupled differential balances|continuously proportional|精确传播|传递矩阵|解析解|解析式|矩阵指数|守恒总量|coupled mass|mass balances?|amount of dye|instantaneous transfer|各自质量|瞬时守恒",
    "stat-wls": r"precision|variances|inverse variance|different varianc|weights?|权重|精度|方差不同|异方差",
    "sim-finite-source": r"repair|machine|operat|device|adjust|technician|before .{0,16}again|有限源|故障|报修|设备|维修|才再次|求助|周转|同一时间只",
    "opt-milp": r"integral|binary|indivisible|integer|batch|one (?:unit|per|of)|yes.or.no|on.off|启用|不可分|批|整数|二元|选址|开关|开机费",
    "stat-competing-incidence": r"competing|other (?:cause|event|outcome)|one of (?:two|several)|竞争|互斥|两种|另一种|多种结局|先.{0,12}而非先|不再可能",
    "inverse-rank-support": r"ranking|ranks?|ordinal|名次|排名|顺序",
    "num-spline": r"spline|smooth|tangent|derivative|样条|导数|光滑|曲率",
    "ts-var": r"both series|several series|joint|two.equation|each equation|all (?:two|three|four)|each other|联合|多变量|多列|几列|各列|每一列|相互",
    "stat-negative-binomial": r"dispersion|greater|exceed|larger|heterogen|过度离散|高于|方差大|大于|超过|异质",
    "stat-mixed-effects": r"repeated|intercepts?|slopes?|mixed|random effect|normal .{0,25}offsets? of variance|baselines? (?:are )?(?:independent|random|drawn)|within.group covariance|重复|同一|斜率|随机效应|个体|截距|随机基准",
    "sim-corridor-flow": r"lanes?|traffic|roadway|car.following|vehicle flow|speed.density|车道|道路|公路|交通|车流|跟车",
}
_RIVAL_NEGATIVES = {
    "ml-collaborative-filtering": r"reputation|success or failure|successful or fail|predict (?:the )?sales|"
    r"sentiment|probability of (?:success|return|failure)|口碑|声誉|销量|成败|情绪",
    "disc-mst": r"shortest walk|shortest route|from one|到每个|最短路|每个.+最少",
    "ml-dbscan": r"image segmentation|connected pixels?|convex hull|二值图|像素分割|照片分割|凸包",
    "sim-mdp": r"deterministic|no randomness|无随机|确定性",
    "stat-choice-logit": r"accept or reject|only one offer|接受或拒绝|接受还是拒绝|是否接受",
    "stat-wls": r"about constant|equal variance|同方差|方差相同",
    "stat-negative-binomial": r"mean.{0,8}equal|方差.{0,6}(?:均值接近|均值相等)",
}
_BLOCKING = frozenset(
    {
        "intervention",
        "staggered-adoption",
        "calendar-action",
        "local-stability",
        "first-occurrence",
        "competing-outcomes",
        "local-action",
        "observed-onset",
        "observed-crossing",
        "conditional-choice",
        "geometric-packing",
        "deployment-outcome",
        "fixed-layout",
        "hourly-paths",
        "joint-calibration",
        "regularized-inverse",
        "episode-audit",
        "goal-setting",
        "fixed-regret",
        "rank-exit",
        "same-ballots",
        "corridor-stream",
        "contact-envelope",
        "sphere-coverage",
        "review-selection",
        "battery",
        "paired-lag",
    }
)


def proposal(text, row, cards, requirements, veto, excluded, gated):
    """Return an optional conditional comparison, always subordinate to explicit gates."""
    if (
        not ENABLED
        or not can_propose(text)
        or row.get("kind") != "unspecified"
        or row["work_review"] not in ("MANUAL_REVIEW", "CANDIDATES")
        or row["forecast_review"] == "INSUFFICIENT"
        or row["split_review"]
        or row["output_types"]
        or row["dependencies"]
        or row["communication_output"]
        or row["knowledge_gaps"]
        or row["physical_baselines"]
        or row["excluded_methods"]
        or row.get("operation_conflicts")
        or row.get("target_conflicts")
        or row["structure"]
        or row["declared_facts"]
        or row["mentions"]
        or any(x.get("upstream_task") or x["topic"] in _BLOCKING for x in row["routes"])
        or any(y["disposition"] == "REJECTED" for x in row["routes"] for y in x["candidates"])
        or any(
            e.get("support", {}).get("scope")
            in {"conjunction", "cross-checked cues", "independent spans"}
            for e in row.get("math_evidence", [])
        )
        or len(row["comparison_order"]) > 4
    ):
        return None
    a = assess(text)
    cfg_v2 = parameters()[0]["version"] >= 2
    if (
        not a
        or a["suggested"] != "solve"
        or a["strength"] < 0.58
        or a["terms"] < 9
        or not a["proposal"]
        or a["score"] < (0.12 if cfg_v2 else 0.15)
        # Never lower the floor for replacing another method. When the
        # original route is empty, a small gap may open a conditional
        # comparison only with three independent mathematical witnesses.
        or a["gap"] < (0.025 if cfg_v2 and not row["comparison_order"] else 0.030 if cfg_v2 else 0.065)
        or len(a["fragments"]) < 3
    ):
        return None
    cid = a["proposal"]
    if a["gap"] < 0.030:
        from reconcile_target import _relation, _label_match

        if len(_relation(cid, text)) < 3 or not _label_match(cid, text):
            return None
    if (
        cid not in cards
        or cid in excluded
        or cards[cid]["kind"] not in {"method", "model"}
        or cid in veto
        and veto[cid].search(text)
        or cid in _REQUIRED
        and not re.search(_REQUIRED[cid], text, re.I)
        or cid in _RIVAL_NEGATIVES
        and re.search(_RIVAL_NEGATIVES[cid], text, re.I)
        or gated(cid, text)
        or any(
            y["card_id"] == cid and y["role"] != "candidate"
            for x in row["routes"]
            for y in x["candidates"]
        )
    ):
        return None
    if any(y["card_id"] == cid for x in row["routes"] for y in x["candidates"]) and not any(
        y["card_id"] == cid for y in row["comparison_order"]
    ):
        return None
    for item in row["comparison_order"][:1]:
        if (
            cid == item["card_id"]
            or item.get("limited_to") == "idealized_local_relation"
            or a["gap"] < 0.070
            or a["score"] < 0.17
        ):
            return None
    bits = a["fragments"]
    if (
        bits[-1]["end"] - bits[0]["start"] > 525
        or sum(len(q["text"].strip()) >= 2 and q["contribution"] >= 0.012 for q in bits) < 2
    ):
        return None
    return dict(a, required=sorted(requirements(cid)))
