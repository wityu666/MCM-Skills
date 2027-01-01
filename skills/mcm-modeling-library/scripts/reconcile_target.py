"""Check the last request against a whole-text suggestion, using raw evidence.

A contrast is judged one request at a time. Neither nearby questions nor
their IDs, expected families or earlier answers enter this calculation.
When the same input supports two mathematically distinct outputs a large
score cannot, by itself, displace the actually requested operation.
"""

from functools import lru_cache
import re
from hashlib import sha256
from pathlib import Path

DIGEST = sha256(Path(__file__).read_bytes()).hexdigest()
# A negative instruction about one operation is not evidence for another.
_FENCE = re.compile(
    r"(?i)\b(?:also compute|another task|second problem|also solve|do not (?:estimate|apply|use|fit)|"
    r"must not|never use|without (?:estimating|fitting|choosing|changing)|"
    r"only (?:check|verify|rewrite|translate|audit)|no measurements?|no stored data)\b|"
    r"仅核|不得|不准|不采用|禁用|不必计算|只需检查|没有数据|不能使用|不允许|"
    r"分别建模|第二问|独立问题|另行求解|另外求|另算|同时另求"
)
_MATRIX = {
    "mech-logistic-growth": (
        r"population|growth|capacity|saturat|remaining (?:share|space)|fraction|proportion|种群|容量|承载|空余|未占|上限|增长|增加|新增|增速|比例",
    ),
    "opt-miqp": (
        r"\b(?:quadratic|squared|square of)\b|平方|二次|²",
        r"启用|开机|固定费|开线|开关|fixed|activation|opening|binary|setup|on.off|start.up|startup",
    ),
    "stat-lasso": (r"absolute|l1\b|绝对值|一范数",),
    "stat-elasticnet": (
        r"absolute|l1\b|绝对值|一范数",
        r"squared (?:slope|coefficient)|l2\b|系数.{0,5}平方|二范数",
    ),
    "ts-seasonal-naive": (
        r"cycle|repeat|same (?:week|hour|month|day|shift|period)|season|星期|重复|同一|周期|相同|最近一轮|对应场次",
    ),
    "ts-moving-average": (r"average|mean|weight|均值|平均|权重|等权|各占|[一二三四五六七八九]成",),
    "stat-panel-fixed-effects": (
        r"common|within|each .{0,16}level|individual (?:effect|intercept)|组内|每组|固定效应|共同.{0,6}斜率",
    ),
    "stat-cohort-scores": (
        r"probabilit|Brier|squared errors? for both|chance of yes|概率|均方|正负两类",
        r"forecast|held.out|test|validation|回放|留出|验证|预测",
    ),
    "stat-report-odds": (
        r"reported|given .{0,18}positive|alarm|alert|already|已经|报警|报告|已经收到|提醒|报成",
    ),
    "sim-mdp": (
        r"best state.dependent|which action|select|choos\w*|optimi[sz]|which policy|optimal|how should .{0,40}(?:each state|each step)|(?:cheapest|best|minimum.cost) (?:expected )?(?:action|policy)|最优|如何选择|选择策略|怎么做",
    ),
    "stat-wls": (r"weights?|variance|precision|uncertaint\w*|方差|权重|精度|不确定",),
    "stat-pls": (r"covariance|correlat\w* with|协方差|与.{0,12}相关|监督",),
    "stat-negative-binomial": (
        r"gamma|overdispers|variance.{0,24}(?:larger|greater|higher|plus|square)|伽马|过度离散|方差.{0,16}(?:平方|大于|高于)",
    ),
    "sim-finite-capacity": (
        r"(?:full|lost|turn\w* away|refus\w*|reject\w*|capacity|places occupied|expect to lose)|上限|满时|最多容纳|拒收",
    ),
    "opt-scenario-cvar": (
        r"tail|worst .{0,23}(?:fraction|mass|percent|fifth|tenth|third|quarter|%)|最坏.{0,9}(?:比例|%)|尾部|后半",
    ),
    "num-finite-difference": (
        r"rate of change|instantaneous|derivative|slope|gradient|acceleration|how fast|瞬时|斜率|变化率|导数|加速度|变化多快",
    ),
    "sim-station-chain": (
        r"stages?|tandem|parallel|in series|successive|each station|stations?|multiple|several|two (?:desks?|servers?|clerks?)|串联|依次|再过|工序|站点|多台|多个|并行|两台|两名",
    ),
    "ts-gm11": (r"accumulated|cumulative|running (?:total|sum)|background value|累加|累计|累积|背景值|背景量",),
    "stat-bootstrap": (r"replacement|resampl\w*|put.{0,6}back|有放回|重抽",),
}
_RIVALS = {
    "num-finite-difference": r"net displacement|integrated distance|total volume|cumulative flow|净位移|累计流量|路程积分",
    "sim-importance": r"ordinary sampling|without reweighting|不修正|不加权",
    "stat-capacity-cutoff": r"do not turn scores into decisions|outrank.{0,76}ties as half|confusion counts|recall at|precision and recall|不选阈值|混淆矩阵|逐条判断",
    "opt-miqp": r"already open|already running|no fixed charge|已全部开启|都已启动",
    "sig-dft-fft": r"instantaneous frequency|local phase|局部瞬时|瞬时频率",
    "stat-wls": r"equal weights?|unweighted|一视同仁|等权|不加权",
    "stat-risk-set": r"competing risk|other cause|竞争风险|另一原因|死因别",
    "sim-markov": r"best (?:policy|action)|optimal action|maximi[sz]e|最优策略|最优动作",
    "sim-mm1": r"\b(?:capacity|full state|turn\w* away|reject\w*)\b|有限源|满时|阻塞",
    "sim-finite-capacity": r"unlimited (?:line|waiting|queue)|no limit to the|nobody leaves|无人数上限|无限等候",
    "stat-poisson": r"gamma (?:multipli\w*|distribution|rate)|gamma.draw|random (?:multiplier|rate)|伽马|随机强度",
    "inverse-nonlinear-calibration": r"trade off without changing|two distinct fits|相同输出的不同参数",
    "stat-lasso": r"squared (?:slopes?|coefficients?)|(?:sum of )?squares of (?:the |their )?(?:coefficients?|slopes?)|系数(?:的)?平方(?:和|项)|二范数",
    "stat-ridge": r"absolute (?:coefficient|value)|绝对值之和|一范数",
    "disc-dijkstra": r"negative (?:weights?|cost)|负权|补贴",
    "ml-svc": r"interval coverage|prediction intervals?|simultaneous coverage|覆盖概率|预测区间",
    "ts-naive": r"weighted average|recursiv\w*|季节|加权|平均数|相同.{0,5}班次",
}
_GENERIC = re.compile(
    r"(?i)^(?:the|and|of|it|one|from|for|which|what|how|use|help|will|total|daily|when|"
    r"after|last|next|first|same|only|sum|each|row|day|time|year|per|rate|average|"
    r"mean|value|given|as|over|data|score|求解|给出|请问|怎么|如何|多少|请给|结果|数据|总数|一次|今天|选择|明天|最后|设定|时间|目标)$"
)


def _label_match(cid, text):
    return all(re.search(p, text, re.I) for p in _MATRIX.get(cid, ())) and (
        cid not in _RIVALS or not re.search(_RIVALS[cid], text, re.I)
    )


@lru_cache(maxsize=1)
def _groups():
    from math_evidence import RULES
    from requested_quantity import profiles

    groups = {}
    for c, _, terms in RULES:
        groups.setdefault(c, []).append(terms)
    for c, terms in profiles():
        groups.setdefault(c, []).append(terms)
    return groups


def _relation(cid, text):
    # No coincident terms; no text fragments created by case normalization.
    from math_evidence import _witness, _WEAK, _CONTEXT_GENERIC

    best = []
    for patterns in _groups().get(cid, ()):
        present = [g for g in patterns if g.search(text)]
        if len(present) <= max(len(best), 1):
            continue
        span = _witness(text, present, 0)
        if (
            span
            and span[-1]["end"] - span[0]["start"] <= 525
            and sum(
                not (
                    _WEAK.fullmatch(z["text"])
                    or _CONTEXT_GENERIC.fullmatch(z["text"])
                    or _GENERIC.fullmatch(z["text"])
                )
                for z in span
            )
            >= 2
        ):
            best = span
    return best


def _only_columns(text, quoted, visible):
    """Allow only declared fields, not instructions, as quoted inputs."""
    for match in quoted.finditer(text):
        value = match[0][1:-1]
        before = text[max(0, match.start()-12):match.start()]
        after = text[match.end():match.end()+22]
        if not re.fullmatch(r"[\u3400-\u9fffA-Za-z .%()（）²、，,/_-]{1,48}", value):
            return False
        if re.search(r"请|计算|估计|分析|重算|选择|只用|改用|不要|禁用|预测|[.?!]|use|only|estimate|rank|prefer|fit|ignore|solve|review|write|select|prompt",value,re.I):
            return False
        if not (
            re.search(r"(?:排列|分别为|为|是)\s*[甲乙丙丁戊己(（0-9]|按.{0,5}排列",after)
            or ("、" in value and re.search(r"(?:按|记录为|的|表头|字段名是)\s*$",before))
        ):
            return False
    return bool(visible(text).strip())


def reconsider(text, row, current, eligible):
    """Abstain on conflicting evidence, missing inputs, constraints or weak support."""
    import transfer_rank as rank
    from requested_quantity import _BLOCK, _NEGATIVE, _QUOTE, _NUISANCE, _visible

    if (
        not rank.ENABLED
        or not rank.can_propose(text)
        or _BLOCK.search(text)
        or _FENCE.search(text)
        or (_QUOTE.search(text) and not _only_columns(text, _QUOTE, _visible))
        or row.get("resource_review")
        or row.get("decision_structure")
        or row.get("target_conflicts")
        or row.get("operation_conflicts")
        or set(row["mentions"]) - _NUISANCE
        or any(c["disposition"] == "REJECTED" for r in row["routes"] for c in r["candidates"])
    ):
        return None
    a = rank.assess(text)
    if not a or not a.get("proposal") or a["suggested"] != "solve" or a["strength"] < 0.70:
        return None
    cid = a["proposal"]
    prior = row["comparison_order"]
    if (current and cid == current["card_id"]) or (not current and prior and prior[0]["card_id"] == cid):
        return None
    if (
        a["terms"] < 10
        or len(a["fragments"]) < 4
        or a["score"] < 0.16
        or a["gap"] < 0.048
        or not eligible(cid, text)
        or cid in _NEGATIVE
        and re.search(_NEGATIVE[cid], text, re.I)
        or not _label_match(cid, text)
    ):
        return None
    fragments = [
        b for b in a["fragments"] if b["contribution"] >= 0.007 and not _GENERIC.fullmatch(b["text"])
    ]
    if len(fragments) < 2:
        return None
    # Require evidence from the operative end. When a full direct signature
    # points elsewhere, additionally require agreement from that end alone.
    focus = max(0, int(0.60 * len(text)), text.rfind("\n") + 1)
    active = [z for z in fragments if z["end"] > focus]
    if not active:
        return None
    right = active[-1]["end"]
    # A topic word near the beginning of a long problem need not veto
    # separate, well-localized evidence at its operative end.
    fragments = [z for z in fragments if right - z["start"] <= 525]
    if len(fragments) < 2:
        return None
    challenger = None
    direct = bool(current and current["strength"] == "direct")
    if direct or a["gap"] < 0.105 or a["score"] < 0.215:
        # The independently read suffix is only a cross-check on the
        # proposed direction, never a new source of facts. Slice at
        # a real boundary where available, avoiding a cut through a word.
        start = max(0, text.rfind("\n") + 1)
        if not start:
            options = [
                m.end()
                for m in re.finditer(r"(?:[。；，！？]|[.!?;]\s+)", text)
                if 0.38 * len(text) <= m.end() <= 0.71 * len(text)
            ]
            start = (
                min(options, key=lambda z: abs(z - 0.54 * len(text)))
                if options
                else int(0.50 * len(text))
            )
            if not options and 0 < start < len(text):
                while (start < len(text) and text[start - 1].isascii() and text[start - 1].isalpha()
                       and text[start].isascii() and text[start].isalpha()):
                    start += 1
        segment = text[start:]
        if not segment.strip():
            return None
        challenger = rank.assess(segment)
        if not challenger or challenger.get("proposal") != cid or challenger["gap"] < 0.028:
            return None
        if direct:
            if a["gap"] < 0.095 or a["score"] < 0.22:
                return None
            if (
                current.get("target")
                and current["target"][0] >= focus
                and a["gap"] < 0.14
                and challenger["gap"] < 0.10
            ):
                return None
    spans = _relation(cid, text)
    if len(spans) < (3 if direct or a["gap"] < 0.105 else 2):
        return None
    if prior and prior[0].get("limited_to") in ("idealized_local_relation", "downstream_balance"):
        return None
    return dict(
        card_id=cid,
        fragments=spans,
        strength="conditional",
        target=None,
        rule=None,
        signals=a,
        local_terms=fragments,
        focus_start=focus,
        end_start=start if challenger else None,
        displaced_direct=current.get("card_id") if current else None,
        end_checked=challenger is not None,
        end_margin=challenger.get("gap") if challenger else None,
    )
