"""Read-only source inventory and conservative MCM task-boundary checks.

UTF-8 text is supplied explicitly. A clause is a locator for human review,
not a model-ready task. No file path stored inside the text is followed.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


_WRITING = re.compile(
    r'\b(?:newspaper article|public article|op[- ]ed|press release|executive summary|'
    r'(?:one|1)[- ]page (?:summary|abstract)|summary sheet|'
    r'policy brief|public notice|information sheet|newspaper story|'
    r'letter (?:to|for)|memo(?:randum)?|guide for|briefing note)\b|'
    r'新闻稿|报刊文章|报纸文章|面向公众.{0,8}短文|备忘录|致信|建议信|执行摘要|政策简报|说明信|宣传页|给.{1,10}的信|'
    r'一页摘要|单页摘要|英文摘要|无障碍说明|撰写图注|改写成.{0,25}建议|\b(?:draft|write|prepare)\s+(?:captions?|figure legends?)\b',
    re.I,
)
_WRITE_FIRST = re.compile(
    r'^\s*(?:(?:please|also|then|required|your task is to)[, :：]*\s*)*'
    r'(?:write|prepare|draft|compose|summari[sz]e|explain|communicate|present|produce|'
    r'provide|give|submit|issue|memo\b|letter\b|(?:请|另|再|并|给|向|为|面向|针对|以|用|在)?'
    r'[^。！？\n]{0,20}?(?:写一|撰写|起草|编写|拟写|简述|总结|概括|发布|说明)|备忘录|建议书)',
    re.I,
)
_NEW_WORK = re.compile(
    r'(?:\b(?:and|then|also|plus)\s+(?:(?:use|develop|construct|build)\s+(?:a\s+)?(?:new\s+)?model|'
    r'compute|calculate|predict|estimate|optimi[sz]e|forecast\b(?!\s+(?:results|errors|figures)))\b'
    r'|(?:[,，。；;]|并且|同时|以及|并|再|另)(?:另行|重新|还需|请|单独|需)?(?:计算|预测|求解|拟合|建模|建立|给出.{0,4}模型))',
    re.I,
)
_HIST_ONLY = re.compile(
    r'(?<!\w)(?:do\s+not|don[’\x27]t|must\s+not|never|no\s+need\s+to)\s+(?:forecast|predict|extrapolate)\b'
    r'|\b(?:do not|never|no need to) (?:generate|produce|issue|fit|make) (?:a |any )?(?:new |fresh |additional )?forecasts?\b'
    r'|\b(?:no\s+(?:future\s+)?forecasts?\b(?!\s+(?:errors?|residuals?|leakage|bias|data|updates?|models?|'
    r'accuracy|intervals?|values?|labels?|improvement|failures?|results?))(?:\s+(?:are\s+)?(?:needed|required))?|'
    r'historical description only|historical analysis only)\b'
    r'|(?:不做|无需|不需|不要|不得|禁止|不要求|不用)(?:对未来|进行|作|再)?(?:预测|外推|估(?:计)?下个?[周期月年])|只作历史描述',
    re.I,
)
_COMPETING = re.compile(
    r'\b(?:forecast|predict|estimate)\b[^.?!\n]{0,94}\b(?:and|then|also)\s+'
    r'(?:select|optimi[sz]e|allocate|schedule|choose|assign|dispatch|plan|decide)\b'
    r'|(?:预测|估计)[^。！？\n]{0,38}(?:并|再|随后|，|同时|然后)(?:据此|确定|选择|制定|安排|进行|计算|给出)?'
    r'[^。！？\n]{0,8}?(?:排班|调度|配置|分配|班次|选址|采购|决策)',
    re.I,
)
_INSTRUCTION = re.compile(
    r'\b(?:develop|establish|build|construct|design|determine|select|estimate|calculate|'
    r'predict|forecast|optimi[sz]e|evaluate|identify|provide|compare|describe|recommend|'
    r'explain|generate|assess|consider|submit|prepare|write|include|propose|test|show|'
    r'discuss|address|find|derive|demonstrate|must|should|require[ds]?|may not|only use|'
    r'copy|assign|arrange|place|give|draft|list|report|rank|choose|flag|produce|compute|'
    r'locate|simulate|summari[sz]e|determine|present|translate|draw|sketch|map|plot|evaluate|make (?:a |an )?model)\b'
    r'|求出|求解|求得|(?:^|[，。；、])求[^。！？]{1,55}|画进|画出|找出|输出|给定顺序|'
    r'改写|填到|填入|压缩|沿用|安排|选出|挑选|设计|检验|分成|说明|标明|判断|测算|计算|估计|预测'
    r'|请|要求|需要|必须|不得|仅限|不超过|给出|解释|分析|估算|评估|比较|提交|建立|预测|确定|查明|提出|撰写|设计|求解|检验|论证|讨论|[?？]',
    re.I,
)
_START = re.compile(
    r'^\s*(?:[•●▪◦‣*]|[-–—]\s+|(?:\(?\d{1,3}|[A-Za-z])[.)、）]\s*(?!\d)|'
    r'\([a-zA-Z]\)|(?:task|part|question|requirement|problem)\s*(?:\d+|[A-Z])\b|'
    r'(?:问题|任务|小问)\s*[一二三四五六七八九十\d]+|[一二三四五六七八九十]+[、.])',
    re.I,
)
_BOUNDARY = re.compile(
    r'\b(?:no more than|at most|not exceed|only|must|at least|excluding|without|within|'
    r'do not|limited to|prior to|per (?:day|hour|week|year)|page limit)\b'
    r'|\b(?:one|two|three|\d+)[- ]pages?\b|最多|至少|仅用|不得|不超过|只允许|限制|之前|[页%％]',
    re.I,
)
_FIXED = re.compile(
    r'\b(?:assume|always|never|unchanged|remains? fixed|held constant|fixed at|may not|is not allowed|'
    r'for each of the (?:tasks|cases|scenarios)|subject to|cannot|is defined|defined (?:as|to)|'
    r'(?:directly |inversely )?proportional to|ratio of|sine of|cosine of|given that|provided that|'
    r'(?:one|two|three|four|five|six) (?:lanes?|lines?|types? of))\b|'
    r'不变|均保持|一律|恒为|不能|仅可|假设|定义为|正比|反比|正弦|余弦|分别固定',
    re.I,
)
_MEASURE = re.compile(
    r'\d[\d,.]*\s*(?:%|％|km/h|kph|mph|[kmc]?m/s|kg|kw|kwh|mw|watts?|'
    r'hours?|minutes?|days?|years?|meters?|metres?|miles?|people|persons?|vehicles?|lanes?|'
    r'variables?|observations?|records?|residents?|samples?|[毫千公]?[米克瓦]|小时|分钟|万人|千人|个变量|个记录|人次|条车道)(?![A-Za-z])'
    r'|\b(?:about|approximately|between|from|up to)\s+[\d,]+|(?:约|至少|不低于|大概)[\d,.]+',
    re.I,
)
_VISUAL = re.compile(
    r'\b(?:fig(?:ure)?\.?\s*\d+|diagram|schematic|simplified map|attached data|attached file|'
    r'worksheet|appendi(?:x|ces)|attachments?)\b|见图|示意图|附图|地图|工作表|附件|附录',
    re.I,
)
_PREDICT = frozenset(
    (
        'numerical_forecast',
        'hourly_load',
        'category_shares',
        'future_event',
        'single_choice_probability',
        'region_of_future_event',
        'threshold_time',
        'count_rate',
        'class_label',
    )
)
_DECIDE = frozenset(
    (
        'time_slots',
        'policy_targets',
        'finite_assignment',
        'funding_by_period',
        'facility_sites',
        'timed_actions',
        'successive_actions',
        'local_action_menu',
        'reservation_limit',
        'ordered_starts',
        'review_priority',
        'cost_and_flow',
        'minimum_units',
        'search_effort',
        'balanced_partition',
        'physical_layout',
    )
)
_BAN_BEFORE = re.compile(
    r'(?:\b(?:no|do not|does not|must not|may not|cannot|never|don[’\x27]t|avoid|without|exclude|'
    r'prohibit|not allowed to)\s+(?:(?:use|using|apply|applying|run|running|employ|include|rely on|fit|the|a|an)\s+)*'
    r'|(?:禁止|不允许|不得|不能|不要|不采用|不用|不使用|排除|禁用|不许|不准)(?:使用|采用|调用|拟合|应用|选用|引入|借助|依赖|直接|再|任何|该)*)\s*$',
    re.I,
)
_BAN_AFTER = re.compile(
    r'^\s*(?:(?:is|are|must be|shall be)\s+(?:strictly\s+)?(?:forbidden|prohibited|disallowed|not permitted|not allowed|banned|excluded)\b|'
    r'(?:模型|法)?(?:被禁止|禁止使用|不得使用|不允许使用|不可使用|不准使用))',
    re.I,
)


def writing(text):
    return bool(_WRITING.search(text))


def writing_only(request, marked, declared):
    return bool(marked and not declared and _WRITE_FIRST.search(request) and not _NEW_WORK.search(request))


def history_only(request):
    # Scope to the clause. "Do not forecast X, but forecast Y" needs review.
    if not _HIST_ONLY.search(request):
        return False
    remaining = _HIST_ONLY.sub(' ', request)
    if (re.search(r"(?:do not|never) (?:forecast|predict) (?:the )?(?:level|mean|height|series|price|value)\b|"
                  r"不(?:必|要|用)预测.{0,8}(?:水平|均值|数值|价格|序列本身)", request, re.I)
            and re.search(r"(?:need|find|predict|forecast|estimate).{0,48}(?:variance|volatility).{0,28}(?:next|ahead)|"
                          r"(?:给出|需要|求|计算|预测).{0,16}(?:下期|未来|接下来).{0,10}(?:方差|波动率)", request, re.I)):
        return False
    return not re.search(
        r'(?:\b(?:but|instead|then|also|and)\b[^.;\n]{0,28}\b(?:forecast|predict|extrapolate)'
        r'|(?:^|[.!?。！？]\s*)\s*(?:forecast|predict|extrapolate)\b'
        r'|(?:^|[。！？]\s*)\s*(?:请)?(?:预测|外推)'
        r'|(?:但|而要|另需|还要|而是|同时|却要).{0,16}(?:预测|外推))',
        remaining,
        re.I,
    )


def split_notes(request, outputs, marked=False):
    keys = set(outputs)
    notes = []
    if _COMPETING.search(request) or (keys & _PREDICT and keys & _DECIDE):
        notes.append(
            '预测与行动分别验收。先记录预测对象、单位、提前期和发布时间，再按当时可见的情景评估决策代价。'
        )
    if marked and (outputs or _NEW_WORK.search(request) or _COMPETING.search(request)):
        notes.append('单独登记受众文稿的篇幅、读者与上游依据。另有计算时分开交付。')
    if (
        re.search(r'\b(?:causal effect|causality|caused by)\b|因果(?:影响|解释|贡献|效应)', request, re.I)
        and keys & _PREDICT
    ):
        notes.append('把预测和因果估计分开。分别核留出表现与识别依据。')
    return notes


def banned_cards(request, mentions, index, explicit=None):
    """Block direct prohibitions only. No blanket propagation across clauses."""
    if explicit is None:
        explicit = []
    if (
        not isinstance(explicit, list)
        or any(not isinstance(v, str) or v not in index for v in explicit)
        or len(set(explicit)) != len(explicit)
    ):
        raise ValueError('excluded_methods must contain distinct registered card IDs')
    exclusions = {cid: '已登记不允许使用该方法' for cid in explicit}
    if not re.search(
        r'\b(?:no|not|don[’\x27]t|cannot|avoid|without|never|forbid\w*|prohibit\w*|exclude\w*|banned|disallowed)\b'
        r'|不|禁止|禁用|不得|排除',
        request,
        re.I,
    ):
        return exclusions
    # A prohibition may use an umbrella term absent from a card title,
    # or may use a different alias than the first positive mention.
    broad = {'opt-milp': {'integer programming', 'integer optimization', 'mixed integer linear programming',
                          'integer linear programming', '整数规划', '整数优化', '混合整数规划', '整数线性规划'},
             'opt-miqp': {'integer programming', 'integer optimization', '整数规划', '整数优化', '混合整数规划'},
             'opt-lp': {'linear programming'}}
    candidates = dict(mentions)
    for cid, terms in broad.items():
        if cid in index and any(term in request.casefold() for term in terms):
            candidates.setdefault(cid, '')
    for cid, found in candidates.items():
        terms = {cid, index[cid]['name'], found, *index[cid].get('aliases', []), *broad.get(cid,())}
        for term in terms:
            if not term or not isinstance(term, str):
                continue
            pat = re.escape(term).replace(r'\ ', r'[\s_-]+')
            if term[0].isascii() and term[0].isalnum():
                pat = '(?<![a-zA-Z0-9])' + pat
            if term[-1].isascii() and term[-1].isalnum():
                pat += '(?![a-zA-Z0-9])'
            for m in re.finditer(pat, request, re.I):
                before = request[: m.start()].rstrip(' “"‘「《')
                after = request[m.end() :].lstrip(' ”"’」》')
                if re.search(
                    r'(?:(?:不禁止|未禁止|未禁用|并非禁止|不是禁止|不排除|不能不|未排除)(?:使用|调用|采用|应用)?|not forbidden to use|not prohibited to use|not (?:exclude|avoid|prohibit)|never exclude)\s*$',
                    before,
                    re.I,
                ):
                    continue
                # "No method is prohibited" and "no X is needed" are
                # not direct bans. Keep an explicit contrast local.
                if re.search(r'\bno\s*$',before,re.I) and re.match(
                        r"(?:is |are )?(?:required|necessary|needed|forbidden|banned|prohibited|excluded|mandatory)\b|"
                        r"(?:can|could|has|would|will|should) |(?:tool|software|package|license|solver) (?:is )?(?:installed|available|provided|needed)\b",after,re.I):
                    continue
                if _BAN_BEFORE.search(before + ' ') or _BAN_AFTER.search(after):
                    exclusions[cid] = '原问包含紧邻方法名的禁用表述，复核其适用范围'
    return exclusions


def inventory(text):
    """Locate numbered or imperative clauses; retain context and physical line anchors."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError('Nonempty statement text required')
    data = []
    artifacts = []
    for page, body in enumerate(text.split('\f'), 1):
        block = []
        start = end = None

        def close():
            if not block:
                return
            raw = '\n'.join(block)
            msg = re.sub(r'\s+', ' ', raw).strip()
            # Split only at a sentence boundary followed by a fresh directive.
            # Decimal points and internal enumerator punctuation remain intact.
            # Avoid splits at country initials, personal initials and
            # well-known abbreviations. Do not normalize original wording.
            bits = []
            last = 0
            for sep in re.finditer(r'(?<=[?？。!！;；])\s*(?=\S)|(?<=[.])\s+(?=[A-Z\u4e00-\u9fff])', msg):
                prior = msg[last : sep.start()]
                if re.search(r'(?:\b(?:[A-Za-z]\.){2,}|\b(?:Mr|Ms|Dr|Prof|Fig|Eq|No|vs)\.)$', prior):
                    continue
                bits.append(prior)
                last = sep.end()
            bits.append(msg[last:])
            if len(bits) > 1 and re.fullmatch(r'(?:\d+|[A-Z]|[Tt]ask\s+\d+)\.', bits[0]):
                bits[:2] = [bits[0] + ' ' + bits[1]]
            numbered = bool(_START.search(msg))
            for j, phrase in enumerate(bits):
                if not phrase:
                    continue
                flags = []
                if numbered and j == 0:
                    flags.append('numbered')
                if _INSTRUCTION.search(phrase):
                    flags.append('request')
                if _BOUNDARY.search(phrase):
                    flags.append('constraint')
                if _FIXED.search(phrase):
                    flags.append('fixed_condition')
                if _MEASURE.search(phrase):
                    flags.append('data_check')
                if _VISUAL.search(phrase):
                    flags.append('source_check')
                if re.search(r'\b(?:19|20|21)\d\d\s*[-–—]\s*(?:19|20|21)\d\d\b', phrase):
                    flags.append('time_span')
                if writing(phrase):
                    flags.append('audience')
                data.append(
                    dict(
                        id='C%03d' % (len(data) + 1),
                        page=page,
                        lines=[start, end],
                        text=phrase,
                        flags=flags,
                        state='REVIEW' if flags else 'CONTEXT',
                    )
                )
            block.clear()

        for n, line in enumerate(body.splitlines(), 1):
            if re.fullmatch(r'\s*[\u4e00-\u9fff：。]\s*', line):
                artifacts.append(
                    dict(
                        page=page,
                        line=n,
                        text=line.strip(),
                        check='孤立字符可能来自水印或公式。保留原文，在原页确认后再连接相邻片段。',
                    )
                )
            if not line.strip():
                close()
                continue
            if block and (
                _START.search(line)
                or (
                    re.search(r'[。？！?!；;.][”"’）)]?$', block[-1])
                    and not re.search(
                        r'(?:\b(?:[a-zA-Z]\.){2,}|\b(?:Mr|Ms|Dr|Prof|Fig|Eq|No|vs)\.)$', block[-1]
                    )
                )
            ):
                close()
            if not block:
                start = n
            end = n
            block.append(line.strip())
        close()
    # Old entries identify physical spans. Preserve the original inventory,
    # including split watermark and context fragments, and give the reader
    # a second pass grouped under the visible section header.
    groups = []
    parent = None
    for item in data:
        msg = item['text']
        header = re.match(
            r'^\s*(?:(?:task|part|question|problem|section)\s+(?:\d+|[ivxlcdm]+|[A-Z])\b'
            r'|(?:[A-Z]|\d{1,2})[.)、]\s+|\([a-z0-9]{1,3}\)\s*|(?:任务|问题|小问)[一二三四五六七八九十\d]+)',
            msg,
            re.I,
        )
        if header or parent is None or item['page'] != parent['page']:
            parent = dict(
                page=item['page'], header=header[0].strip() if header else None, clauses=[], review=[]
            )
            groups.append(parent)
        parent['clauses'].append(item['id'])
        if item['state'] == 'REVIEW':
            parent['review'].append(item['id'])
    return dict(
        scope='Locator only. Verify implicit requests, figures, tables, page counts and OCR against the original.',
        text_sha256=hashlib.sha256(text.encode('utf-8')).hexdigest(),
        clauses=data,
        review_ids=[r['id'] for r in data if r['state'] == 'REVIEW'],
        extraction_checks=artifacts,
        section_hints=groups,
        locator_sha256=hashlib.sha256(
            json.dumps(data, sort_keys=True, ensure_ascii=False).encode('utf-8')
        ).hexdigest(),
    )


def _ids(value, name):
    if (
        not isinstance(value, list)
        or any(not isinstance(q, str) or not q.strip() or q.strip() != q for q in value)
        or len(set(value)) != len(value)
    ):
        raise ValueError(name + ' requires distinct nonempty strings')
    return value


def coverage(problem, rows, raw=None):
    """Reconcile an optional, author-curated inventory without certifying completeness."""
    refs = problem.get('requirements')
    if refs is None:
        if 'context_clauses' in problem:
            raise ValueError('context_clauses requires a registered clause inventory')
        if any('requirement_ids' in task for task in problem['tasks']):
            raise ValueError('requirement_ids require a requirements inventory')
        return None
    if not isinstance(refs, list) or not refs:
        raise ValueError('requirements must be a nonempty list')
    ids = {}
    mapping = {}
    issues = []
    known = {r['id'] for r in raw['clauses']} if raw else None
    locations = set()
    for q in refs:
        if not isinstance(q, dict):
            raise ValueError('invalid requirement')
        for k in ('id', 'anchor', 'expected'):
            if not isinstance(q.get(k), str) or not q[k].strip() or q[k] != q[k].strip():
                raise ValueError('Each requirement needs id, anchor and expected')
        k = q['id']
        if k in ids or q.get('role') not in ('analysis', 'communication', 'model', 'constraint'):
            raise ValueError('Duplicate requirement or invalid role ' + k)
        clauses = _ids(q.get('clause_ids', []), k + ' clause_ids')
        if known is not None and not set(clauses) <= known:
            raise ValueError('Unknown clause for ' + k)
        locations.update(clauses)
        ids[k] = q
        mapping[k] = []
    for t, r in zip(problem['tasks'], rows, strict=True):
        keys = _ids(t.get('requirement_ids', []), t['id'] + ' requirement_ids')
        if not keys:
            issues.append(t['id'] + ' 未说明对应要求，若为补充分析应注明依据。')
        for k in keys:
            if k not in ids:
                raise ValueError('Unknown requirement ' + k)
            role = ids[k]['role']
            task_kind = r.get('kind')
            valid = (
                role == 'constraint'
                or (role == 'communication' and task_kind in ('communication', 'mixed'))
                or (role == 'model' and task_kind in ('model', 'mixed'))
                or (role == 'analysis' and task_kind in ('model', 'analysis', 'mixed'))
            )
            valid = (
                valid and bool(t.get('deliverables')) and bool(t.get('acceptance')) and bool(r.get('task_id'))
            )
            valid = valid and not any(
                item.startswith(('缺少 deliverables', '缺少 acceptance', '缺少 request'))
                for item in r.get('gaps', [])
            )
            if role == 'communication' and not r.get('communication_output'):
                valid = False
            if (
                role == 'model'
                and task_kind != 'mixed'
                and r.get('communication_output')
                and not r.get('routes')
            ):
                valid = False
            mapping[k].append(dict(task_id=t['id'], compatible=valid))
    covered = [k for k, m in mapping.items() if any(a['compatible'] for a in m)]
    missing = [k for k, m in mapping.items() if not m]
    conflicts = [k for k, m in mapping.items() if m and k not in covered]
    if missing:
        issues.append('尚未分配对应任务的要求　' + '、'.join(missing))
    if conflicts:
        issues.append('任务类型或验收项不符　' + '、'.join(conflicts))
    unassigned = []
    if raw:
        if raw.get('extraction_checks'):
            issues.append('存在孤立字符，逐页核对换行、水印或公式后再确认语义。')
        loose = [k for k, r in ids.items() if not r.get('clause_ids')]
        if loose:
            issues.append('以下要求未定位到具体原文片段，另核图、表或引申约束　' + '、'.join(loose))
        rationale = problem.get('context_clauses', {})
        if not isinstance(rationale, dict) or any(
            k not in known or not isinstance(v, str) or not v.strip() for k, v in rationale.items()
        ):
            raise ValueError('context_clauses needs known identifiers and documented reasons')
        if locations.intersection(rationale):
            raise ValueError('A clause cannot be both assigned and dismissed')
        unassigned = [v for v in raw['review_ids'] if v not in locations and v not in rationale]
        if unassigned:
            issues.append('原文待核片段仍未认领　' + '、'.join(unassigned))
    elif 'context_clauses' in problem:
        raise ValueError('Provide a registered clause source before excluding context')
    elif locations:
        issues.append('仅提供片段编号，未绑定原文定位表。')
    return dict(
        scope='Declared mapping only, not semantic coverage or solution quality.',
        declared=len(ids),
        assigned=len(covered),
        missing=missing,
        role_conflicts=conflicts,
        extraction_checks=raw.get('extraction_checks', []) if raw else [],
        locator_sha256=raw.get('locator_sha256') if raw else None,
        source_pending=unassigned,
        issues=issues,
        items=[{**ids[k], 'tasks': mapping[k]} for k in ids],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='UTF-8 plain text. Retain form feeds for PDF page numbers.')
    parser.add_argument(
        '--breakdown',
        action='store_true',
        help='Include draft obligations without changing any source locations',
    )
    args = parser.parse_args()
    try:
        raw = args.source.read_bytes()
        result = inventory(raw.decode('utf-8-sig'))
        if args.breakdown:
            from workplan import draft

            result['draft_work'] = draft(result)
        result['file_sha256'] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, ValueError, UnicodeError) as exc:
        print(json.dumps(dict(status='ERROR', error=str(exc)), ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
