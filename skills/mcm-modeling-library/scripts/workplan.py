"""Suggest separable obligations while preserving each source clause and its scope.

A single clause can generate several work items. No implied dependency is
written into a contract. Each excerpt uses offsets in the displayed clause
text, not byte positions in a PDF.
"""

import re
from query_models import _DECLINED_COPY

ACTIONS = {
    "forecast": (
        r"\b(?:project|extrapolate|forecast|predict)\b(?!\s+(?:accuracy|error|quality|results?|"
        r"intervals?|from last year))|(?:外推|预测|预报)(?!误差|效果|结果|性能|准确)"
    ),
    "decision": (
        r"\b(?:decide|design|set|assign|allocate|distribute|schedule|recommend|choose|"
        r"select|prioriti[zs]e|optimi[zs]e|propose)\b|选出|选择|制定|决定|建议采用|配置|分配|调度|排班|安排|设定|给出建议"
    ),
    "analysis": (
        r"\b(?:calculate|compute|estimate|model|determine|derive|provide|identify|measure|recover|reconstruct|return|infer|obtain|count|fit|learn|expand|supply|"
        r"evaluate|compare|construct|explain|describe|summari[sz]e|analy[sz]e|find|"
        r"characteri[zs]e|develop(?: and analy[sz]e)?|demonstrate|prove|discuss|show|rank|flag|quantify|trace|"
        r"consider|make (?:an? |the )?model|under what conditions|when (?:will|would|does|is|are))\b|"
        r"在什么条件下|何时|考虑|在哪些条件下|算出|估算|推算|测算|确定|报出|给定后求|求得|还原|求出|找出|指出|更新|算清|"
        r"计算|求解|(?<![要需追征])求(?!职|救|助|购)|估计|建模|建立|评价|比较|验证|推导|论证|给出|列出|分析|解释|说明|判断|检验|评估|"
        r"画出|标注|汇报|折算|量化|提取|估出|推算|判明"
    ),
    "review": (
        r"\b(?:audit|verify|review|check|inspect|proofread|reproduce|recheck|recompute|recount|reconcile|cross.check)\b|"
        r"按原式|核对|核查|审核|检查|验算|复算|校对|复核|校核"
    ),
    "communication": (
        r"\b(?:draft|compose|write|prepare|produce|present|submit|give)\b"
        r"(?=[^.!?\n]{0,85}\b(?:brief(?:ing)?|letter|memo(?:randum)?|note|footnotes?|caption|conclusions?|notice|announcement|bulletin|update for|blurb|handout|"
        r"summary|paper|report|article|email|notice|message|public statement|slide|"
        r"paragraph|recommendations? to)\b)|"
        r"(?:撰写|写成|写出|起草|编写|写[一二两三四五六七八九十\d]+|整理成|转述|压缩成|提交|准备|给出|改写)(?=[^。！？]{0,38}"
        r"(?:说明|摘要|建议信|备忘录|信件|简报|通告|通知|提示|海报|备忘|文案|展签|脚注|图注|材料|短文|消息|稿|话|报告|论文|封.{0,12}信))"
    ),
}
CHECKS = {
    "forecast": "标发出时点、目标、跨度、可见输入和同尺度基准。",
    "decision": "列行动、硬约束、比较对象和失败时的替代方案。",
    "analysis": "指明可验算的结果、单位与适用范围，给一个第二种算法或反例。",
    "review": "按原定义复算，标出证据、冲突和最小更正。",
    "communication": "明确读者、篇幅、必须出现的数字、行动与局限，另交可独立阅读的成稿。",
    "unresolved": "回看题面与附件，确认本句是背景、约束还是独立交付。",
}
_CUE = [(k, re.compile(v, re.I)) for k, v in ACTIONS.items()]
_JOIN = re.compile(
    r"(?:^|[,，、;；:：]\s*|\b(?:then|and|also|finally|first|next|separately)\s+|"
    r"请|并(?:且|据此)?|之后|然后|再|并另|另行|另|最后|同时|随后|还要|以及|据此|先|还需|只需|只要|仅需|仅|只|另请|还请|重新|分别|帮忙|务必|就|直接|分别再|再用|按类别|按组别|按级别)$",
    re.I,
)
_NEG = re.compile(
    r"(?:\b(?:do not|should not|avoid|never|without|cannot|will not|no need to)\s+|"
    r"(?:禁止|不能|不再|无需|不要求|不必|不要|不做|不需|未要求|不得|(?<![分个类鉴判组区识级各特])别|勿|不许)(?:另|再|重新|进行)?)$",
    re.I,
)
_MARKER = re.compile(
    r"^(?:(?:task|part|question|problem|section|item)\s+)?(?:\(?[A-Z\d]{1,3}[.)、）]|"
    r"问题[一二三四五六七八九十\d]+[、.：:]?|[•●▪◦‣*–—-])\s*$",
    re.I,
)
_BOUND = re.compile(
    r"(?<!\w)(?:at most|at least|less than|more than|equal to|exactly|within|before|after|"
    r"per|excluding|including|not exceed|no more than)\b|[<>≤≥=]|至多|不少于|不多于|"
    r"恰好|只用|仅用|每个|至少|严格|必须|不得|超过|低于|高于|之前|之后|以内|以内含|"
    r"包括|含等号|不含|正好|排除|最大|最小",
    re.I,
)
_CALLBACK = re.compile(
    r"\b(?:using (?:this|that|the above)|based on|these results|your (?:model|"
    r"answer|results|forecasts)|earlier results|this (?:table|curve|forecast|is true|more|less|strategy|scenario)|"
    r"(?:is|does|would) (?:this|that|it)\b|the current practice|such a (?:plan|strategy)|"
    r"it to|with those|the table|the results|from part \w+)\b|"
    r"利用上述|上问|据此|前述|沿用|上表|上述|以此|以上结果|该结果|同一模型|上一步|该做法|这种做法|这一方案|该方案",
    re.I,
)


PASSIVE = [
    (kind, re.compile(pattern, re.I))
    for kind, pattern in (
        ("communication", r"\b(?:one|1)[- ]page (?:summary|abstract)\b|(?:一页|单页)摘要"),
        (
            "communication",
            r"\b(?:include|attach|enclose)\s+(?:an? |the )?(?:letter|memo(?:randum)?|brief)\b|"
            r"(?:附上|附带|附|另交)(?:一封)?(?:信件|信|备忘录|简报)",
        ),
        ("review", r"\b(?:must|should|shall) be based on\b|(?:必须|应当)基于"),
        (
            "decision",
            r"\b(?:must|should|shall)\s+(?:contain|include|specify|state)\b"
            r"(?=[^.;]{0,100}(?:prioriti|rank|allocation|amount|duration|time frame|schedule))|"
            r"(?:必须|应)(?:包含|给出|列出)(?=.{0,30}(?:排名|金额|清单|期限|时序))",
        ),
        (
            "analysis",
            r"\bestimated (?:return on investment|effect|cost|value)\b|"
            r"(?:(?:预估|估算)的?(?:投入回报|成本|效应))",
        ),
    )
]
_ELLIPSIS = re.compile(
    r"\b(?:(?:this|that|it) is true|these (?:ones|conditions)|such (?:a )?(?:plan|strategy)|"
    r"(?:does|can|would|is) (?:it|this|that)|this (?:strategy|method|approach)|"
    r"(?:more|less) effective than)\b|这一说法|该结论|该方案|这种做法|是否属实|是否成立|上述(?:做法|条件)",
    re.I,
)


def _noun_phrase(t):
    """Imperatives such as Count the rows have noun lookalikes."""
    return re.match(
        r"^(?:return\s+(?:on|rate|period|time|value|data)|"
        r"supply\s+(?:and|is|was|has|of|capacity|costs?|rates?|constraints?|levels?|lines?)|"
        r"count\s+(?:data|variables?|of|is|was|rates?|statistics|columns?|measurements?|table|distribution)|"
        r"fit\s+(?:statistics|quality|errors?|is|was))\b",
        t,
        re.I,
    )


def draft(inventory):
    """Attach draft obligations and account for every source clause."""
    tasks, retained, negatives = [], [], []
    previous = []
    for position, clause in enumerate(inventory["clauses"]):
        cid = clause["id"]
        text = clause["text"]
        flags = clause["flags"]
        cues = {}
        muted = list(_DECLINED_COPY.finditer(text))
        if muted:
            for mark in muted:
                negatives.append(dict(clause=cid, at=mark.start(), verb=mark[0], role="communication"))
        # Spaces preserve source offsets in the source clause. Only
        # communication verbs use this projection, never the math.
        document_text = _DECLINED_COPY.sub(lambda m: " " * (m.end() - m.start()), text) if muted else text
        for kind, pat in _CUE:
            for m in pat.finditer(document_text if kind == "communication" else text):
                lead = text[: m.start()]
                if _NEG.search(lead) or (
                    kind == "communication"
                    and re.match(
                        r"\s+(?:no|neither)\s+(?:memo|letter|report|caption|note|summary)\b",
                        text[m.end() :],
                        re.I,
                    )
                ):
                    negatives.append(dict(clause=cid, at=m.start(), verb=m[0], role=kind))
                    continue
                if _noun_phrase(text[m.start() :]):
                    continue
                clean = lead.strip()
                if not (
                    not clean
                    or _JOIN.search(lead)
                    or _MARKER.fullmatch(clean)
                    or (
                        kind == "forecast"
                        and re.search(
                            r"(?:利用|依据|根据|请从|请用|使用|你能否用|用已有|给出)[^。！？；，]{1,38}$",
                            lead,
                        )
                    )
                    or (
                        kind == "decision"
                        and re.search(
                            r"(?:(?:请|希望|要求|需要)(?:从|在|根据|按|对|为|用)|(?:用|按照|根据)第)[^。！？；，]{1,35}$",
                            lead,
                        )
                    )
                    or (
                        kind == "review"
                        and re.search(r"(?:只|仅|单独|请|只要|只需)[^。！？；，]{0,16}$", lead)
                    )
                    or (kind == "communication" and re.search(r"(?:给|为|向|将|把|针对|面向).{1,22}$", lead))
                    or re.search(
                        r"\b(?:only|just|must|should|please|can you|you will|we need to|"
                        r"explicitly|specifically|in particular|asked(?: by [^.!?]{1,80})? to|"
                        r"tasked (?:to|with)|need you to)\s*$|(?:明确|另行|特别|务必|尤其|重点|由此|为此)$",
                        lead,
                        re.I,
                    )
                ):
                    continue
                if (
                    kind == "analysis"
                    and m[0].lower() == "model"
                    and re.search(r"\b(?:the|your|a|our|this)\s+$", lead, re.I)
                ):
                    continue
                if (
                    re.search(
                        r"\b(?:develop|make|construct|build) (?:an? |the )?(?:\w+ )?model to\s*$", lead, re.I
                    )
                    and cues
                ):
                    # "Develop a model to determine ..." names one output.
                    continue
                # More specific writing cues take precedence at one verb.
                cues[m.start()] = (kind, m[0])
        # Passive instructions and lists of required outputs often lack an imperative.
        # Keep separate offsets for an audience artifact and a mathematical result.
        for kind, pattern in PASSIVE:
            for m in pattern.finditer(document_text if kind == "communication" else text):
                if _NEG.search(text[: m.start()]):
                    continue
                if (
                    kind == "communication"
                    and not re.match(r"include|attach|enclose|附|另交", m[0], re.I)
                    and any(
                        role == kind
                        and index < m.start()
                        and not re.search(
                            r"\b(?:and|plus|also|another|include)\b|以及|同时|另|和",
                            text[index : m.start()],
                            re.I,
                        )
                        for index, (role, _) in cues.items()
                    )
                ):
                    continue
                if kind != "communication" and (
                    "audience" in flags
                    or (
                        cues
                        and not (
                            kind == "analysis"
                            and re.search(r"\b(?:and|plus)\s+(?:an?\s+)?$", text[: m.start()], re.I)
                        )
                    )
                ):
                    continue
                cues.setdefault(m.start(), (kind, m[0]))
        # An explicit question still has an operation. Keep any words
        # before it as source context, and don't infer a new task from a
        # quoted material name, a numbered heading or a negated verb.
        if not cues and not any(a["clause"] == cid for a in negatives):
            # Fallback for an imperative whose qualifier precedes the verb.
            # Preserve the entire clause: the qualifier may set its unit or scope.
            extra = re.search(
                r"^(?:please\s+)?(?:return|recover|supply|give|report|list|show|derive|draw|flag|chart|describe|summari[sz]e|"
                r"assess|estimate|reconstruct|find|deduce|simulate|seek|infer|test|describe|"
                r"replay|reproduce|identify|compare)\b|"
                r"(?:请|希望|需要|麻烦|应当|分别|逐条|逐项|利用|结合|根据|要求|按给定|用[这该上])"
                r"[^。！？；]{0,38}(?:能否|怎样|估计|推算|求出|求解|给出|算出|换算|量化|列出|分解|提取|推算|选出|推荐|算清|报出|选.{0,10}最|画出|挑出|汇报|折算|排出|描述|"
                r"(?<![要需征追])求|标出|报出|还原|重算|计算|估算|检查|核对|复核|算[每各一全总哪整])",
                text,
                re.I,
            )
            if extra and not _noun_phrase(text[extra.start() :]):
                action = "review" if re.search(r"复核|核对|检查|reproduce", extra[0], re.I) else "analysis"
                cues[extra.start()] = (action, extra[0])
        if not cues and re.search(r"[?？]", text):
            probe = re.match(
                r"^\s*(?:what|which|how (?:much|many|long|large|far|fast|often)|where|"
                r"at what|to what extent)\b|^\s*(?:如何|怎样|多少|哪一|哪种|何处|何时|哪些)",
                text,
                re.I,
            )
            if probe and not _MARKER.fullmatch(text):
                cues[probe.start()] = ("analysis", probe[0])
        positions = sorted(cues)
        if not positions and ("?" in text or "？" in text):
            positions = [0]
            cues[0] = ("unresolved", "")
        if (
            not positions
            and "audience" in flags
            and "request" in flags
            and not any(n["clause"] == cid for n in negatives)
        ):
            positions = [0]
            cues[0] = ("communication", "")
        if not positions:
            retained.append(dict(clause=cid, flags=flags, review=clause["state"] == "REVIEW"))
            continue
        for j, pos in enumerate(positions):
            kind, verb = cues[pos]
            end = positions[j + 1] if j + 1 < len(positions) else len(text)
            # The pointer may precede the verb ("using these results,
            # draft ..."). Do not copy a later callback to the first item.
            ref = _CALLBACK.search(text[positions[j - 1] if j else 0 : end])
            prior = previous[-1:] if previous and ref else []
            antecedents = []
            if position and not j and _ELLIPSIS.search(text) and "numbered" not in flags:
                last = inventory["clauses"][position - 1]
                if (
                    last["page"] == clause["page"]
                    and "audience" not in last["flags"]
                    and "numbered" not in last["flags"]
                ):
                    antecedents = [last["id"]]
            tasks.append(
                dict(
                    id=f"D{len(tasks)+1:03d}",
                    clause=cid,
                    offset=pos,
                    stop=end,
                    role=kind,
                    verb=verb,
                    source_excerpt=text[pos:end],
                    qualifiers=list(dict.fromkeys(m[0] for m in _BOUND.finditer(text))),
                    verify=CHECKS[kind],
                    context_clauses=antecedents,
                    possible_upstream=prior,
                    reference_cue=ref[0] if ref else None,
                )
            )
            if kind in ("forecast", "analysis", "decision"):
                previous.append(tasks[-1]["id"])
    owners = {r["clause"] for r in tasks}
    context = {r["clause"] for r in retained}
    if owners & context or owners | context != {q["id"] for q in inventory["clauses"]}:
        raise ValueError("Incomplete clause accounting")
    return dict(
        status="DRAFT",
        scope="Check every verb, denial, relation and reference against the original. "
        "Do not treat the count as a completeness check.",
        locator_sha256=inventory["locator_sha256"],
        tasks=tasks,
        other_clauses=retained,
        negative_actions=negatives,
    )


def brief_lines(plan):
    lines = ["**分开验收的草稿**　原句与指代关系须逐项复核。"]
    for a in plan["tasks"]:
        lines.append(f"- {a['id']} / {a['clause']}　{a['verb'] or '待核问句'}　{a['verify']}")
        if a.get("context_clauses"):
            lines.append("  - 核清指代　" + "、".join(a["context_clauses"]))
        if a.get("method_review"):
            r = a["method_review"]
            lines.append("  - 分项核对　" + r["status"] + "　" + "、".join(r["candidates"][:5]))
            lines.extend("    - " + s for s in r["checks"])
    for x in plan["negative_actions"]:
        lines.append("- " + x["clause"] + "　否定范围待核　" + x["verb"])
    if plan["other_clauses"]:
        lines.append("保留作背景或条件的原句　" + "、".join(q["clause"] for q in plan["other_clauses"]))
    return lines
