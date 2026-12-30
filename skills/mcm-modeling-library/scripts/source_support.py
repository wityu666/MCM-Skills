"""Read target and mechanism clues in unfamiliar wording, with source coordinates.

Only the relation table and mathematical fields are used. No question IDs,
example texts or distances to answered cases enter this comparison. The
weights are a heuristic, not a probability. Missing premises remain missing.
"""

from collections import defaultdict
from math import log1p, sqrt
import re

_ASK = re.compile(
    r"\b(?:give|report|calculate|estimate|what|when|which|where|whether|find|determine|derive|"
    r"how|prove|show|predict|choose|design|seek|want|need|list|compute|compare|goal|decide|fit|"
    r"recover|reconstruct|check|interpret|provide|requested|quantify|select|obtain|reveal)\b|"
    r"给出|要求|需要|怎样|能否|何时|如何|求|决定|挑选|输出|请|比较|最终|计算|推导|建立|希望|"
    r"写出|找出|估计|估算|验证|证明|选择|目标|想|谁|多少|判断|找到|最大化|最小化",
    re.I,
)
_COMMON = re.compile(
    r"^(?:places?|probabilit[y]?|data|given|levels?|absolute|all|each|which|values?|number|evaluate|every|"
    r"error|record|sample|measured|set|one|only|both|known|any|or|no|new|used|end|based|can|otherwise|"
    r"最|高|低|分|天|数|量|总|各|值|表|元|项|和|要|有|相同|机会|比较|怎样|方案|取值|适合|当前|位置|"
    r"至少|最多|每个|能否|几个|独立|已有|给定|最优|边界|平均|标准|允许|估计|未知|已知)$",
    re.I,
)


def _disjoint(groups, weight):
    """Conservative greedy subset, not a proof that all groups matched."""
    spans, tokens = [], set()
    for hits in sorted(groups, key=lambda x: (len(x), -max(weight[t[2]] for t in x))):
        choices = [
            h
            for h in hits
            if h[2] not in tokens and not any(h[0] < v[1] and v[0] < h[1] for v in spans)
        ]
        if not choices:
            continue
        t = max(choices, key=lambda x: (weight[x[2]], x[0]))
        spans.append(t)
        tokens.add(t[2])
    return spans


def _support(text, rules, veto, negation, eligible, weak, lookup):
    """Distinct spans across alternate descriptions of the same mathematics."""
    requests = [m.start() for m in _ASK.finditer(text)]
    if not requests:
        return []

    def nearby(pos):
        return any(0 <= pos - start <= (100 if text[start].isascii() else 46) for start in requests)

    mentions = defaultdict(set)
    groups = defaultdict(list)
    for index, (cid, required, tests) in enumerate(rules, 1):
        if not eligible(cid, text) or (cid in veto and veto[cid].search(text)):
            continue
        present = []
        for j, test in enumerate(tests):
            hits = []
            for m in test.finditer(text):
                if not negation.search(text[max(m.start() - 32, 0) : m.start()]):
                    hits.append((m.start(), m.end(), m[0].casefold(), index, j + 1))
            if hits:
                present.append(hits)
        if len(present) >= 2:
            for v in present:
                for t in v:
                    mentions[t[2]].add(cid)
            groups[cid].append((present, len(tests), required))

    def strength(token):
        if _COMMON.fullmatch(token) or any(z.fullmatch(token) for z in weak):
            return 0.0
        size = min(len(token) / (6.5 if token.isascii() else 2.6), 1.25)
        return size / sqrt(len(mentions[token]))

    w = {token: strength(token) for token in mentions}
    results = []
    for cid, parts in groups.items():
        tokens = set()
        needed = set()
        most = count = full = partial = 0
        best = 0
        for present, n, required in parts:
            matched = _disjoint(present, w)
            k = len(matched)
            if k < 2 or max(x[1] for x in matched) - min(x[0] for x in matched) > 525:
                continue
            needed.update(required)
            count += 1
            full += k == n
            partial += k == n - 1 and k >= 3
            most = max(k, most)
            best = max(best, sum(w[x[2]] for x in matched) * (0.65 + 0.35 * (k / n) ** 2))
            for bag in present:
                tokens.update(bag)
        if count < 1:
            continue
        ordered = sorted(tokens, key=lambda x: (-w[x[2]], x))
        spans = _disjoint([[h] for h in ordered], w)
        strong = [x for x in spans if w[x[2]] >= 0.4]
        if most < 2 or len(strong) < 2:
            continue
        distinct = len(strong)
        late = sum(w[x[2]] for x in spans if x[0] >= len(text) / 2)
        target = sum(w[x[2]] for x in spans if nearby(x[0]))
        specific = sum(w[x[2]] for x in spans if len(mentions[x[2]]) == 1)
        rank, _, overlap = lookup.get(cid, (None, 0, 0))
        # A few separate, specific operands in the same request and its
        # goal are more useful than many repetitions of a single noun.
        score = (
            0.55 * best
            + 0.30 * most
            + 0.25 * distinct
            + 0.29 * specific
            + 0.24 * late
            + 0.14 * target
            + 0.25 * log1p(partial)
            + (0.90 if full else 0)
            + 0.65 * log1p(full)
            + (0.55 / sqrt(rank) if rank and overlap >= 2 else 0)
        )
        results.append(
            dict(
                card_id=cid,
                value=round(score, 6),
                fields=rank,
                distinct=distinct,
                matches=count,
                exact=full,
                window=most,
                asked=bool(target),
                rules=sorted({x[3] for x in strong}),
                requirements=sorted(needed),
                fragments=[
                    dict(start=a, end=b, text=text[a:b], rule=i, group=j)
                    for a, b, _, i, j in sorted(strong)
                ],
            )
        )
    return sorted(results, key=lambda r: (-r["value"], r["card_id"]))


def check(text, rules, veto, negation, eligible, weak, lookup):
    """Return at most one separately supported *conditional* candidate."""
    cache = {}

    def allowed(cid, question):
        if cid not in cache:
            cache[cid] = eligible(cid, question)
        return cache[cid]

    options = _support(text, rules, veto, negation, allowed, weak, lookup)
    if not options:
        return None
    first = options[0]
    runner = options[1]["value"] if len(options) > 1 else 0.0
    gap = round(first["value"] - runner, 6)
    words = first["fragments"]
    if (
        first["value"] < 5.95
        or gap < 0.85
        or first["distinct"] < 4
        or len(first["rules"]) < 2
        or not first["asked"]
        or first["window"] < 3
        or words[-1]["end"] - words[0]["start"] > 525
    ):
        return None
    return dict(first, gap=gap)
