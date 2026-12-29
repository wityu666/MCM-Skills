"""Suggest separable obligations while preserving each source clause and its scope.

A single clause can generate several work items. No implied dependency is
written into a contract. Each excerpt uses offsets in the displayed clause
text, not byte positions in a PDF.
"""

import re

ACTIONS = {
    'forecast': (
        r'\b(?:project|extrapolate|forecast|predict)\b(?!\s+(?:accuracy|error|quality|results?|'
        r'intervals?|from last year))|(?:外推|预测|预报)(?!误差|效果|结果|性能|准确)'
    ),
    'decision': (
        r'\b(?:decide|design|set|assign|allocate|distribute|schedule|recommend|choose|'
        r'select|prioriti[zs]e|optimi[zs]e|propose)\b|选出|选择|制定|决定|建议采用|配置|分配|调度|排班|安排|设定|给出建议'
    ),
    'analysis': (
        r'\b(?:calculate|compute|estimate|model|determine|derive|provide|identify|measure|'
        r'evaluate|compare|construct|explain|describe|summari[sz]e|analy[sz]e|find|'
        r'characteri[zs]e|develop(?: and analy[sz]e)?|demonstrate|prove|discuss|show|rank|'
        r'consider|make (?:an? |the )?model|under what conditions|when (?:will|would|does|is|are))\b|'
        r'在什么条件下|何时|考虑|在哪些条件下|'
        r'计算|求解|(?:^|请)求|估计|建模|建立|评价|比较|验证|推导|论证|给出|列出|分析|解释|说明|判断|检验|评估'
    ),
    'review': (
        r'\b(?:audit|verify|review|check|inspect|proofread|reproduce)\b|'
        r'按原式|核对|核查|审核|检查|验算|复算|校对|复核|校核'
    ),
    'communication': (
        r'\b(?:draft|compose|write|prepare|produce|present|submit|give)\b'
        r'(?=[^.!?\n]{0,85}\b(?:brief(?:ing)?|letter|memo(?:randum)?|note|caption|'
        r'summary|paper|report|article|email|notice|message|public statement|slide|'
        r'paragraph|recommendations? to)\b)|'
        r'(?:撰写|写成|写出|起草|编写|写一|整理成|提交|准备|给出|改写)(?=[^。！？]{0,38}'
        r'(?:说明|摘要|建议信|备忘录|信件|简报|通告|通知|脚注|图注|材料|短文|消息|稿|话|报告|论文|封.{0,12}信))'
    ),
}
CHECKS = {
    'forecast': '标发出时点、目标、跨度、可见输入和同尺度基准。',
    'decision': '列行动、硬约束、比较对象和失败时的替代方案。',
    'analysis': '指明可验算的结果、单位与适用范围，给一个第二种算法或反例。',
    'review': '按原定义复算，标出证据、冲突和最小更正。',
    'communication': '明确读者、篇幅、必须出现的数字、行动与局限，另交可独立阅读的成稿。',
    'unresolved': '回看题面与附件，确认本句是背景、约束还是独立交付。',
}
_CUE = [(k, re.compile(v, re.I)) for k, v in ACTIONS.items()]
_JOIN = re.compile(
    r'(?:^|[,，、;；:：]\s*|\b(?:then|and|also|finally|next|separately)\s+|'
    r'请|并(?:且|据此)?|之后|然后|再|并另|另行|另|最后|同时|随后|还要|以及|据此|先|还需)$',
    re.I,
)
_NEG = re.compile(
    r'(?:\b(?:do not|should not|avoid|never|without|cannot|will not|no need to)\s+|'
    r'(?:禁止|不能|不再|无需|不要求|不必|不要|不做|不需|未要求|不得)(?:另|再|重新|进行)?)$',
    re.I,
)
_MARKER = re.compile(
    r'^(?:(?:task|part|question|problem|section|item)\s+)?(?:\(?[A-Z\d]{1,3}[.)、）]|'
    r'问题[一二三四五六七八九十\d]+[、.：:]?|[•●▪◦‣*–—-])\s*$',
    re.I,
)
_BOUND = re.compile(
    r'(?<!\w)(?:at most|at least|less than|more than|equal to|exactly|within|before|after|'
    r'per|excluding|including|not exceed|no more than)\b|[<>≤≥=]|至多|不少于|不多于|'
    r'恰好|只用|仅用|每个|至少|严格|必须|不得|超过|低于|高于|之前|之后|以内|以内含|'
    r'包括|含等号|不含|正好|排除|最大|最小',
    re.I,
)
_CALLBACK = re.compile(
    r'\b(?:using (?:this|that|the above)|based on|these results|your (?:model|'
    r'answer|results|forecasts)|earlier results|this (?:table|curve|forecast|is true|more|less|strategy|scenario)|'
    r'(?:is|does|would) (?:this|that|it)\b|the current practice|such a (?:plan|strategy)|'
    r'it to|with those|the table|the results|from part \w+)\b|'
    r'利用上述|上问|据此|前述|沿用|上表|上述|以此|以上结果|该结果|同一模型|上一步|该做法|这种做法|这一方案|该方案',
    re.I,
)


PASSIVE = [
    (kind, re.compile(pattern, re.I)) for kind, pattern in (
        ('communication', r'\b(?:one|1)[- ]page (?:summary|abstract)\b|(?:一页|单页)摘要'),
        ('communication', r'\b(?:include|attach|enclose)\s+(?:an? |the )?(?:letter|memo(?:randum)?|brief)\b|'
                          r'(?:附上|附带|附|另交)(?:一封)?(?:信件|信|备忘录|简报)'),
        ('review', r'\b(?:must|should|shall) be based on\b|(?:必须|应当)基于'),
        ('decision', r'\b(?:must|should|shall)\s+(?:contain|include|specify|state)\b'
                     r'(?=[^.;]{0,100}(?:prioriti|rank|allocation|amount|duration|time frame|schedule))|'
                     r'(?:必须|应)(?:包含|给出|列出)(?=.{0,30}(?:排名|金额|清单|期限|时序))'),
        ('analysis', r'\bestimated (?:return on investment|effect|cost|value)\b|'
                     r'(?:(?:预估|估算)的?(?:投入回报|成本|效应))'),
    )
]
_ELLIPSIS = re.compile(
    r'\b(?:(?:this|that|it) is true|these (?:ones|conditions)|such (?:a )?(?:plan|strategy)|'
    r'(?:does|can|would|is) (?:it|this|that)|this (?:strategy|method|approach)|'
    r'(?:more|less) effective than)\b|这一说法|该结论|该方案|这种做法|是否属实|是否成立|上述(?:做法|条件)',
    re.I,
)


def draft(inventory):
    """Attach draft obligations and account for every source clause."""
    tasks, retained, negatives = [], [], []
    previous = []
    for position, clause in enumerate(inventory['clauses']):
        cid = clause['id']
        text = clause['text']
        flags = clause['flags']
        cues = {}
        for kind, pat in _CUE:
            for m in pat.finditer(text):
                lead = text[: m.start()]
                if _NEG.search(lead):
                    negatives.append(dict(clause=cid, at=m.start(), verb=m[0], role=kind))
                    continue
                clean = lead.strip()
                if not (
                    not clean
                    or _JOIN.search(lead)
                    or _MARKER.fullmatch(clean)
                    or (kind == 'communication' and re.search(r'(?:给|为|向|将|把|针对|面向).{1,22}$', lead))
                    or re.search(
                        r'\b(?:only|just|must|should|please|can you|you will|we need to|'
                        r'explicitly|specifically|in particular|asked(?: by [^.!?]{1,80})? to|'
                        r'tasked (?:to|with)|need you to)\s*$|(?:明确|另行|特别|务必|尤其|重点)$', lead, re.I
                    )
                ):
                    continue
                if (
                    kind == 'analysis'
                    and m[0].lower() == 'model'
                    and re.search(r'\b(?:the|your|a|our|this)\s+$', lead, re.I)
                ):
                    continue
                if re.search(r'\b(?:develop|make|construct|build) (?:an? |the )?(?:\w+ )?model to\s*$', lead, re.I) and cues:
                    # "Develop a model to determine ..." names one output.
                    continue
                # More specific writing cues take precedence at one verb.
                cues[m.start()] = (kind, m[0])
        # Passive instructions and lists of required outputs often lack an imperative.
        # Keep separate offsets for an audience artifact and a mathematical result.
        for kind, pattern in PASSIVE:
            for m in pattern.finditer(text):
                if _NEG.search(text[:m.start()]):
                    continue
                if kind == 'communication' and not re.match(r'include|attach|enclose|附|另交',m[0],re.I) and any(
                    role == kind and index < m.start()
                    and not re.search(r'\b(?:and|plus|also|another|include)\b|以及|同时|另|和',
                                      text[index:m.start()], re.I)
                    for index, (role, _) in cues.items()
                ):
                    continue
                if (kind != 'communication' and ('audience' in flags or
                        (cues and not (kind == 'analysis' and re.search(r'\b(?:and|plus)\s+(?:an?\s+)?$',text[:m.start()],re.I))))):
                    continue
                cues.setdefault(m.start(), (kind, m[0]))
        positions = sorted(cues)
        if not positions and ('?' in text or '？' in text):
            positions = [0]
            cues[0] = ('unresolved', '')
        if not positions and 'audience' in flags and 'request' in flags:
            positions = [0]
            cues[0] = ('communication', '')
        if not positions:
            retained.append(dict(clause=cid, flags=flags, review=clause['state'] == 'REVIEW'))
            continue
        for j, pos in enumerate(positions):
            kind, verb = cues[pos]
            end = positions[j + 1] if j + 1 < len(positions) else len(text)
            # The pointer may precede the verb ("using these results,
            # draft ..."). Do not copy a later callback to the first item.
            ref = _CALLBACK.search(text[positions[j - 1] if j else 0 : end])
            prior = previous[-1:] if previous and ref else []
            antecedents = []
            if (position and not j and _ELLIPSIS.search(text)
                    and 'numbered' not in flags):
                last = inventory['clauses'][position - 1]
                if (last['page'] == clause['page'] and 'audience' not in last['flags']
                        and 'numbered' not in last['flags']):
                    antecedents = [last['id']]
            tasks.append(
                dict(
                    id=f'D{len(tasks)+1:03d}',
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
            if kind in ('forecast', 'analysis', 'decision'):
                previous.append(tasks[-1]['id'])
    owners = {r['clause'] for r in tasks}
    context = {r['clause'] for r in retained}
    if owners & context or owners | context != {q['id'] for q in inventory['clauses']}:
        raise ValueError('Incomplete clause accounting')
    return dict(
        status='DRAFT',
        scope='Check every verb, denial, relation and reference against the original. '
        'Do not treat the count as a completeness check.',
        locator_sha256=inventory['locator_sha256'],
        tasks=tasks,
        other_clauses=retained,
        negative_actions=negatives,
    )


def brief_lines(plan):
    lines = ['**分开验收的草稿**　原句与指代关系须逐项复核。']
    for a in plan['tasks']:
        lines.append(f"- {a['id']} / {a['clause']}　{a['verb'] or '待核问句'}　{a['verify']}")
        if a.get('context_clauses'):
            lines.append('  - 核清指代　' + '、'.join(a['context_clauses']))
        if a.get('method_review'):
            r = a['method_review']
            lines.append('  - 分项核对　' + r['status'] + '　' + '、'.join(r['candidates'][:5]))
            lines.extend('    - ' + s for s in r['checks'])
    for x in plan['negative_actions']:
        lines.append('- ' + x['clause'] + '　否定范围待核　' + x['verb'])
    if plan['other_clauses']:
        lines.append('保留作背景或条件的原句　' + '、'.join(q['clause'] for q in plan['other_clauses']))
    return lines
