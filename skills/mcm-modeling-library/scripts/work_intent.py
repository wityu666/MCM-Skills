"""Recheck the requested artifact outside quotations in a plain single request.

The calling route already screened hard constraints and mixed instructions.
Agreement is only evidence about an operation. It cannot supply model facts.
"""

import re
from hashlib import sha256
from pathlib import Path

DIGEST = sha256(Path(__file__).read_bytes()).hexdigest()
_ONLY = re.compile(
    r"\b(?:just|only|solely|merely)\s+(?:need to |please )?(?:inspect|verify|check|audit|"
    r"restate|proofread|rewrite|translate|polish|format|draft|write|use the existing)\b|"
    r"\b(?:do not|don't|never|no need to|without)\s+(?:re.?calculat\w*|comput\w*|solv\w*|"
    r"train\w*|estimating|fitting|predicting|forecasting|model\w*|designing)\b|"
    r"只(?:需|要)?(?:检查|复核|核对|核查|判断|解释|成文|改写|翻译|润色|写信|核实|确认|校对)|"
    r"仅(?:需|要)?(?:查|检查|核对|判断|翻译|润色|审核)|不(?:要|需|用|必|允许)(?:计算|重算|估计|建模|推导|优化|求解|预测|训练|拟合)",
    re.I,
)
_EDIT = re.compile(
    r"\b(?:locked|fixed|unchanged|approved) (?:rule|policy|procedure|instructions?|plan).{0,48}(?:steps|numbered items|sentences|paragraph)|"
    r"(?:请|帮忙|帮我|需要)?写.{0,19}(?:过渡|幻灯片要点|幻灯片标题|讲稿|过渡语|要点)|"
    r"\b(?:write|draft|compose|translate|rewrite|reword|format|polish|prepare|shorten|"
    r"rephrase|turn .*? into)\b.{0,55}\b(?:memorandum|memo|notice|caption|legend|paragraph|"
    r"briefing|poster|letter|table|sentence|bulletin|abstract|slide|glossary|entries|prose|report)\b|"
    r"(?:请|帮(?:忙|我)).{0,12}(?:概括.{0,13}介绍|用.{0,8}措辞说明)|"
    r"(?:写成|拟一|撰写|压缩为|改成|整理为|翻译成|起草|编写).{0,20}(?:答辩用语|正式用语|说明|公告|摘要|条款|"
    r"信件|备忘|图注|标题|图例|小节|符号表|报告|短文)|排成.{0,9}符号表",
    re.I,
)
_VERIFY = re.compile(
    r"\b(?:check|audit|review|verify|judge|inspect|reconcile|approve|is it valid|"
    r"does .{0,29}follow|is .{0,40}supported|are .{0,34}consistent)\b|"
    r"只查|只核|只(?:请|帮我|需要)?判断|该不该通过|复核|核对|验算|检查|核查|审查|有无依据|能否成立|能否签字|是否正确|是否一致|"
    r"对照.{0,14}(?:条件|公式|初值|初始值|日志|证据)|指出.{0,12}(?:过不了|不符合|未满足)|能否支撑|能支撑|"
    r"是否满足|对不对|能留吗|哪里出错|矛盾吗|支持.{0,9}结论",
    re.I,
)
_RECORD = re.compile(
    r"(?:已经定了|规则已定|已作决定|决定已定|已通过|已核准|已决定|定下了|固定政策)|"
    r"\b(?:locked|approved|earlier|published|reported|existing|claim\w*|wrote|worksheet|"
    r"draft|printed|stated|assertion|previously|ledger|already|records?|table|logs?|numbers?)\b|"
    r"原文|现有|定稿|已有|示意图|图例|图注|日志|结论|论文写|原表|原解|原方案|记录|标题|旧稿|说明写|同事|声称|"
    r"这句|该句|报告|队友|表内|说明书|摘要|结果|原报告|现成",
    re.I,
)
_COMPUTE = re.compile(
    r"\b(?:obtain (?:a |the )?(?:central |two.sided )?\d+% (?:interval|band)|sample .{0,30}with replacement|compute the interval|"
    r"write the training problem|work out (?:the )?(?:holdings|input|step|equation)|state the constraints|write the objective|write the equation|write the optimi[sz]ation)\b|"
    r"(?:化简|写出每.{0,9}导数|求.{0,14}方差.{0,6}倍数|算到秒|特征值对应|提取.{0,12}权重)|"
    r"\b(?:please )?(?:calculate|compute|fit|derive|estimate|solve|design|simulate|forecast|"
    r"choose|rank|predict|infer|construct|optimi[zs]e|recover|evaluate|find|allocate|replay|"
    r"reconstruct|give|show|identify|report|classify|determine|sum|trace|count the complement)\b|"
    r"\b(?:what (?:is|are|would|will|coefficients?|probability|fraction|proportion|value|rate|prediction|"
    r"share|weight|output|count)|how (?:much|many|long|far|quickly|often)|which .{1,34} (?:wins?|"
    r"minimi[zs]es?|maximi[zs]es?|gives?|has|have|should))\b|"
    r"怎么选|算均方比|算出均值|算前.{0,6}次|求均值|选哪.{0,8}最|求出|求解|首先求|推导|选出|给出|计算|估计|预测|拟合|求最|求.{0,12}概率|是多少|有多大|"
    r"几分钟|何时|最多能|怎样算|要多久|算出|判断.{0,15}类别|归哪|构建|推算|并算|还原|反推|选取|每次更新",
    re.I,
)
_REPEAT = re.compile(
    r"\b(?:and|also|then|first|now|afterwards)\s+(?:fit(?! (?:the |our )?(?:caption|text|letter|paragraph|memo|report|brief|summary) (?:into|within))|solve|compute|derive|find|estimate|"
    r"optimise|optimize|design|train|predict|forecast|also calculate|choose|replay)\b|"
    r"(?:再|然后|另外|还要|同时|先|并且|另行|另|(?<!合)并)(?:重新)?(?:解题|计算|算出|预测|推导|求解|估计|重算|重做|优化|选择|拟合|验证)",
    re.I,
)
_DIRECT = re.compile(
    r"(?:^|[.!?;\n]\s+)(?:please\s+)?(?:derive|compute|calculate|optimi[zs]e|estimate|fit|"
    r"forecast|predict|design|build|find|simulate|determine|solve|infer|allocate|construct|classify)\b|"
    r"(?:(?:^|[。！？；，])(?:请|再|帮我)?(?:推导|估计|计算|建模|求出|求解(?!日志|记录|器|结果|报告)|优化|预测(?!日志|记录|报告|误差|结果|表)|另算|拟合|算出))",
    re.I,
)


def _completed_output(raw, intent, score):
    """Check for a final-use request referring to fixed content.

    A sentence about a calculation already made does not order a calculation.
    Any explicit new operation defeats this optional clarification.
    """
    import delivery_type as dt

    if not score:
        return None
    if dt.mixed_scope(raw) or dt._PARTS.search(raw):
        return None
    active = dt._STOP.sub(" ", raw)
    active = re.sub(
        r"已(?:经)?(?:由.{0,9})?(?:复核|核对|检查|确认)|(?:不|无须|不再|无需)(?:复核|核算|重算|计算)|"
        r"求解(?:日志|记录|报告|在.{0,14}停止)|计算(?:值|表|结果|列|说明|过程)|已知结论",
        " ", active,
    )
    if _DIRECT.search(active) or _REPEAT.search(active) or dt._MIXED.search(active):
        return None
    if re.search(
        r"要算|多少|怎么算|算一下|算一算|推导|何时|求出|重新(?:拟合|估计|测算|计算|优化)|"
        r"\b(?:derive|recalculate|recompute|calculate|solve|refit|estimate|optimise|optimize|verify whether)\b",
        active, re.I,
    ):
        return None
    # Direct evidence for an audit can be stronger than a topic score.
    # Require both the existing artifact and a check of that artifact.
    audit = re.search(
        r"(?:附表|原表|记录|日志|清单|已报.{0,6}值).{0,8}(?:有没有|是否|有无)(?:超出|违反|违背|超差|越界)|"
        r"\b(?:confirm|check|verify) whether .{0,32}(?:entry|sheet|row|table|column|account) "
        r"(?:adds up|balances|is consistent|is correct|agrees)\b|"
        r"\b(?:audit|inspection) of .{0,32}(?:table|ledger|report|chart|sheet|totals?)\b"
        r".{0,38}(?:not (?:a|an|another)|without|no new)\b|"
        r"\b(?:assess|check|evaluate) (?:only |just )?(?:the |this )?(?:word|wording|phrase|claim)"
        r".{0,48}(?:existing|stated|reported|printed|submitted)\b",
        active, re.I,
    )
    if (audit and not _EDIT.search(active)
            and not re.search(r"\b(?:rebuild|select|forecast|optimi[sz]e|compute|predict|infer|find|"
                              r"how (?:many|much)|draft|rewrite|translate)\b|设计|选出|重新|求解|另求|生成|改写|撰写|翻译|"
                              r"不(?:要|必|用|许)(?:核实|检查|核查)|(?:do not|don't|never) (?:check|confirm|verify|audit|assess)",
                              active, re.I)):
        return dict(score, original=intent["work"], role="reuse", cue=audit[0],
                    basis="check_existing_decision", source_sha256=DIGEST)
    if score["strength"] < 0.78 or score["gap"] < 0.48 or score["signals"] < 12:
        return None
    label = score["suggested"]
    review = re.search(
        r"(?:只|仅)(?:需|要)?(?:帮我|请)?(?:对一下|检查|核对|复核|审核|判断).{0,38}"
        r"(?:名字|列名|指标名|命名|名称|一致|相符|有没有错|该不该|对不对)|"
        r"only (?:check|review|verify).{0,34}(?:names?|notation|labels?|wording|captions?)", active, re.I,
    )
    draft = re.search(
        r"(?:用|写成|串成|组织成|改成|整理成).{0,8}(?:段|句|条).{0,9}(?:中文|英文|书面语|自然语言)|"
        r"\b(?:make|prepare|draft|create) (?:a |an |the )?(?:dispatch |instruction |reference |briefing )?"
        r"(?:card|checklist|handout|sheet) from (?:the |an )?(?:agreed|approved|existing|given|fixed)\b|"
        r"(?:整理|排成|转写|写成|改为|合并|编成|润色|压缩|配一|配个|组织).{0,26}"
        r"(?:讲稿|答辩稿|图注|图例|正文|句话|条建议|答辩用语|论文段落|注释|说明文字)|"
        r"\b(?:turn|place|put|format|organize|arrange|set out|present|compile)\b.{0,58}"
        r"\b(?:glossary|data dictionary|legend|speaker notes|caption|key|footnote)\b", active, re.I,
    )
    fixed = re.search(
        r"已确认|已核实|现成|给定|已定|定好|正式口径|确认稿|原单位|原说明|原数字|已由.{0,12}复核|不复核|不补|只组织|"
        r"沿用|不要重新|不修改|照原|不重算|无须重算|已核|已经算好|"
        r"\b(?:given|fixed|supplied|existing|confirmed|approved|agreed|unchanged|verbatim)\b", raw, re.I,
    )
    if label == "review" and review and not draft and _RECORD.search(raw):
        cue, role = review, "reuse"
    elif label == "write" and draft and fixed and not review and not _VERIFY.search(active):
        if re.search(r"不要.{0,5}(?:写|出稿|整理|生成|翻译)|无需写|不得写|no writing|do not (?:write|draft)", raw, re.I):
            return None
        cue, role = draft, "writing"
    else:
        return None
    return dict(score, original=intent["work"], role=role, cue=cue[0],
                basis="presentation_of_fixed_material" if role == "writing" else "check_existing_decision",
                source_sha256=DIGEST)


def assess_role(message, intent, current):
    """Offer an auditable correction only in a qualified conflict."""
    import delivery_type as dt
    import transfer_rank as tr

    if (
        not dt.ENABLED
        or not tr.ENABLED
        or not isinstance(message, str)
        or not 26 <= len(message) <= 900
        or intent.get("explicit_gap")
        or intent.get("work") == "insufficient"
        or intent.get("separate_static_output")
        or re.search(r"[\f\v]|\n\s*\n|(?:^|\n)\s*(?:[A-Z][.)]|\d+[.)]|第.{1,4}问)", message)
    ):
        return None
    raw = dt._QUOTES.sub(lambda m: " " * len(m[0]), message)
    presentation = _completed_output(raw, intent, dt.score(message))
    if presentation and not dt.mixed_scope(message):
        return presentation
    if len(message) < 40:
        return None
    if "\n" in message or "\r" in message:
        from request_context import joinable

        if not joinable(message):
            return None
    # Some tasks ask for a new numerical output *and* an interpretation
    # of it. A test scenario or a previously fixed input is not that output.
    if (intent["work"] == "reuse" or (current or {}).get("role") == "reuse") and not (
        _ONLY.search(raw) or _REPEAT.search(raw) or dt._PARTS.search(raw)
        or re.search(
            r"\b(?:no data|claim\w*|only assess|do not (?:compute|calculate|estimate|use|model|predict)|"
            r"just assess|their (?:report|answer)|is .{0,20}correct|already calculated|"
            r"already have|is it true|do not solve)\b|只核|只评价|只判断|声称|是否正确|已算好|不计算|禁用|不采用",
            raw, re.I,
        )
    ):
        action = re.search(
            r"请(?:把|将).{0,30}(?:变化|增量|差额|变动|差距)(?:分解成|拆成|拆为|分为).{0,36}"
            r"(?:构成|结构|份额|组内|比重)|"
            r"\b(?:write|derive|give) (?:the |a )?(?:joint |one.lag |vector |linear )*(?:recursion|equations?)"
            r".{0,68}(?:give|report|compute|find|obtain).{0,30}forecast\b|"
            r"\bhow often does (?:a |one )?(?:randomly chosen |random )?.{1,38}outrank\b|"
            r"\bwhat (?:control )?(?:command|signal|action|input) (?:is|will be|should be) (?:sent|applied|issued)\b",
            raw, re.I,
        )
        if action and not _EDIT.search(raw) and len(re.findall(r"\d+", raw)) >= 2:
            info = dt.score(message)
            if info and info["suggested"] == "solve" and info["strength"] > 0.95:
                return dict(info, original="review", role="review", basis="computed_output",
                            cue=action[0], source_sha256=DIGEST)
    if (
        intent["work"] == "reuse"
        and re.search(r"\b(?:sample|resample|draw)\b.{0,34}with replacement", raw, re.I)
        and re.search(r"replicate\w*|bootstrap|resampl\w*", raw, re.I)
        and re.search(r"\b(?:obtain|build|construct|estimate|calculate)\b.{0,39}\binterval\b", raw, re.I)
        and not (
            _ONLY.search(raw)
            or _EDIT.search(raw)
            or _VERIFY.search(raw)
            or dt.mixed_scope(message)
            or re.search(r"\b(?:do not|already computed|report says)\b", raw, re.I)
        )
    ):
        return dict(
            dt.score(message),
            original="review",
            role="review",
            basis="computed_output",
            cue="with replacement",
            source_sha256=DIGEST,
        )
    if not raw.strip() or dt.mixed_scope(message):
        return None
    old = current["role"] if current else intent["work"]
    a = dt.score(message)
    if not a or a["strength"] < 0.78 or a["gap"] < 0.48 or a["signals"] < 18:
        return None
    kind = a["suggested"]
    role = dt.ROUTE[kind]
    # A proposal *in* an existing document can introduce a numerical
    # question. The user is not necessarily asking to write another memo.
    embedded = bool(
        kind == "solve"
        and re.search(
            r"\b(?:memo|brief|report|letter|note) (?:proposes?|recommends?|records?|proposed|provides?|describes?|states?|says|lists?)\b|"
            r"(?:备忘录|现有报告|文件|说明书)(?:中|里)?(?:提出|说|建议|记载|给出)",
            raw,
            re.I,
        )
    )
    if old == role and not embedded:
        return None
    b = tr.assess(message)
    if not b or b["terms"] < 12 or b["suggested"] != kind or b["strength"] < 0.64:
        return None
    # Neither a denial nor an embedded example is a positive imperative.
    words = dt._STOP.sub(lambda m: " " * len(m[0]), raw)
    review = _VERIFY.search(words)
    edit = _EDIT.search(words)
    original = _RECORD.search(words)
    direct = _DIRECT.search(words)
    both = _REPEAT.search(words)
    if kind == "solve":
        # A local check used inside a new calculation should not impede it.
        # Requiring the additional output to be explicit keeps audit-only
        # statements and new estimates separate.
        requested = re.search(
            r"(?:求|计算|给出|再把).{0,19}(?:方差放大倍数|首次穿越|断开.{0,8}算到秒|耗尽时刻|"
            r"过阈值的时间|首次进入.{0,4}时刻|方差膨胀倍数)",
            words,
        )
        if not requested and not (_ONLY.search(raw) or _EDIT.search(raw) or _VERIFY.search(raw)):
            if re.search(r"\b(?:ramps?|rescale|normalized?|clip)\b", raw, re.I):
                requested = re.search(r"\bconvert (?:the |both |these )?(?:scores|rows|columns|measurements)", raw, re.I)
        if (not requested and b.get("proposal") == "ml-random-forest"
                and re.search(r"with replacement|bootstrap",raw,re.I)
                and re.search(r"trees?.{0,30}(?:never saw|not used|not seen|did not include)|out.of.bag",raw,re.I)
                and not (_ONLY.search(raw) or _EDIT.search(raw))
                and not re.search(r"(?:audit|verify|check) the (?:given|existing|reported|claimed)|already estimated|reported answer",raw,re.I)):
            requested = re.search(r"what (?:prediction|estimate|error|loss)|(?:estimate|compute).{0,12}(?:error|loss)",raw,re.I)
        # A check of the two sides of a jump can be a numerical operation.
        if not requested and re.search(r"empirical (?:cumulative|distribution|curve)", words, re.I):
            requested = re.search(
                r"check (?:the )?(?:left and right|both) (?:limits|sides).{0,70}"
                r"(?:give|report|obtain|compute|find).{0,64}(?:supremum|maximum|discrepanc|deviation)",
                words, re.I,
            )
            if re.search(r"only (?:check|verify)|their claim|our answer|already (?:derived|computed)|previous (?:work|estimate)", words, re.I):
                requested = None
        if requested and not re.search(
            r"只(?:复核|核查|检查原|核对)|既有结论|已算|旧解|声称|声明|原答案|给出过|不得|不允许", words
        ):
            review = None
        else:
            requested = None
        if (
            (b["strength"] < 0.74 and not (
                b.get("proposal") == "num-symbolic" and b["gap"] >= 0.20
                and re.search(r"化简|simplify", words, re.I)
                and re.search(r"导数|derivatives?", words, re.I)
                and not (original or review)
            ))
            or a["strength"] < 0.87
            or not b.get("proposal")
            or b["gap"] < 0.025
            or b["score"] < 0.13
            or len(b["fragments"]) < 3
            or (
                _ONLY.search(raw) and not (
                    requested and b["proposal"] == "stat-vif"
                    and re.search(r"只检查.{0,15}(?:互相|共线|相关|线性关系)", raw)
                    and re.search(r"(?:每列|各列|一个变量).{0,12}(?:另一列|其余列|其他列|另一个变量)", raw)
                    and not re.search(r"只检查.{0,20}(?:旧|现成|答案|对不对)|不要计算|不得计算|别重算", raw)
                )
            )
            or edit
            or dt._DOC_DUE.search(words)
            or (review and original)
            or re.search(
                r"\b(?:insufficient|missing inputs|no measurements|no data|not enough|"
                r"proofread|without solving|translat\w*|approved|already solved|"
                r"as stated|as printed|only the wording)\b|资料不足|原稿|不需重算|已经算好|原解|"
                r"以原文为准|不再求|不许计算|只写|照抄|请勿|不能采用",
                raw,
                re.I,
            )
        ):
            return None
        clues = list(_COMPUTE.finditer(words))
        if requested:
            clues.append(requested)
        if not clues or not any(x.start() >= 0.38 * len(words) for x in clues):
            return None
        # A graph specified by edge lists or explicit groups may have
        # no Arabic numerals. Count independent structural observations.
        graph = (
            embedded
            and re.search(r"\b(?:links?|edges?|vertices|neighbou?rs?|nodes?)\b", words, re.I)
            and re.search(
                r"\b(?:paths?|shortest routes?|through|degrees?|within.group|endpoints?)\b", words, re.I
            )
            and re.search(r"\b(?:fraction|proportion|share|score|compare)\b", words, re.I)
        )
        if len(re.findall(r"\d+(?:\.\d+)?", words)) < 2 and not graph:
            return None
        if sum(words[z["start"] : z["end"]] == z["text"] for z in b["fragments"]) < 3:
            return None
        cue = clues[-1]
    else:
        if direct or both or (edit and review):
            return None
        if kind == "review":
            if not review or not original:
                return None
            cue = review
        elif kind == "write":
            if not edit or review or not (original or dt._QUOTES.search(message)):
                return None
            cue = edit
        else:
            return None
    return dict(
        a,
        original=old,
        role=role,
        basis="confirmed_outer_action",
        cue=cue[0],
        transfer_digest=b["digest"],
        transfer_strength=b["strength"],
        prior_check=current,
        source_sha256=DIGEST,
    )
