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
        r"route(?=\s+(?:the |interval |given )*(?:inflow|flow|hydrograph))|"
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
    r"answer|results|forecasts)|earlier results|(?:repeat|revisit|extend|redo) (?:requirements?|tasks?|parts?|questions?)|"
    r"this (?:table|curve|forecast|is true|more|less|strategy|scenario)|"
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



_DELIVERY = [
    (label, re.compile(pattern, re.I)) for label, pattern in (
        ("communication",
         r"\b(?:shorten|draft|write|turn|translate|produce|prepare|summari[sz]e|compose|rephrase|rewrite|condense|"
         r"present|polish|edit|create|adapt|convert|give|needs?|wants?)\b(?=[^.!?]{0,94}\b(?:signs?|notice|newsletter|memo|headings?|"
         r"notes?|conclusion|speaking notes|briefing|paragraph|display text|speech|labels?|caption|sentences?|slogans?|announcement|title|opening|headline|words?|"
         r"handout|letter|message|takeaway|wording|instructions? for|poster|bullet points?|blurb|plain language)\b)|"
         r"(?:换一种说法|帮我写|请写|翻成|写成|写两|只要一段|变成|改写|转述|草拟|压到|缩成|译成|压缩|写一|制作|改成|起草|编写|拟一|润色|整理成)"
         r"(?=[^。！？]{0,48}(?:开场白|图注|标题|图例|纪要|简报|海报|摘要|公告|脚注|模型假设|标牌|告示|句|字|文案|信|便条|答复|展签|交接单|交接卡|文字|导语|标语|符号说明|说明段|介绍))"),
        ("review",
         r"\b(?:point out|identify|circle|mark|highlight)\b(?=[^.!?]{0,60}\b(?:claims?|unsupported|issues?|weaknesses?|errors?|unit errors?|contradictions?|assumptions?)\b)|"
         r"(?:只|请|仅|作为|查|审|知道).{0,18}(?:量纲|是否相符|错误|欠缺的证据)|"
         r"^(?:请|只需|仅需|请帮我|帮我|麻烦|请只|请仅|只|仅)?(?:审查|审这|审核一下|审一下|校对|复核|核对|核实|核查|检查一下|审读|查一下|验算|查错)|"
         r"(?:^|(?<=[”’] ))(?:please )?(?:verify|recheck|inspect|audit|cross.check|reconcile|proofread|recalculate|annotate|examine|mark (?:any|the|all))\b|"
         r"(?:请|只|按|帮我|麻烦).{0,26}(?:打勾|标错|查一下|核一下|审一遍|验一下|标出错误)"),
        ("decision",
         r"^(?:请|需要|要|想|希望|请帮忙|帮我)?(?:找|给|挑|选|列|定|制定)(?=.{0,16}(?:最[高低大少短优小省]|方案|排班|分配|选址|组合))|"
         r"^(?:please )?(?:locate|optimise|optimize|decide|choose|allocate|route|place|select|design|schedule)\b(?!\s+(?:is|of|and|data|for))"),
        ("analysis",
         r"(?:^|(?<=, )|(?<=，))(?:please\s+)?(?:update|produce|list|formulate|report|build|specify|construct|"
         r"devise|use (?:a |an |the )?(?:single )?(?:threshold|cutoff|interval)|recover|determine|divide|quantify|compute|estimate|indicate|calculate|locate|split|plan|replay|derive|obtain|"
         r"show|solve|set up|describe|identify|rank|find|give|provide|work (?:out|backward)|"
         r"write (?:down |out )?(?:the |an? )?(?:rule|update|formula|expression|equation|recursion|model))\b"
         r"(?!\s+(?:is|was|from|states|says|suggests|shows|of|reports|records)\b)|"
         r"\b(?:we (?:also )?|staff |they |i )?(?:need|want|would like|seek)\s+(?:an? |the |to )?(?:estimate|number|probability|comparison|interval|percentage|bound|share|ratio|ranking|formula|cost|amount|decision|rule|set)\b|"
         r"(?:^|(?<=，))(?:请|需要|要求|希望|麻烦|想要|请帮忙|帮我|请你|试|请先|先|我们想|只需|我要|想知道)"
         r"(?:(?:把|用|从|按|基于|对|以|给|让|将|根据|逐|结合|在|利用|写出|用上)[^。！？，]{0,33})?"
         r"(?:给(?!了|定|的)|找|列|画|求|算|估|更新|展示|遍历|寻找|比较|推演|预测|预报|可否|能否|拆成|分解|反推|判断|归类|归入|合并|拆分|排序|解释|变化|最|确定|重建|明确|说明|分析|汇总|报告|导出|建立|检验)|"
         r"(?:^|(?<=，))(?:我要|我们要|请给(?!定)|(?:请)?(?:交付|恢复|设计一种|算新增|寻找|报出|标出|算该|算每|报告(?=首|次|本|每|各|结果|误差|入选|总|最终|第一|第二|全部|该|上述)|请报(?!警|表|告|文|名|社|销|价|道|纸|单|修)))"
         r"|(?:^|(?<=，))(?:请给(?!定)|我想知道|想知道|估一下|想画出|再算(?!法)|圈出|数出|算出|报告(?=各|每|[两三四一二\\d]|相对|总|最终)|"
         r"逐[年月日时分秒期季次个组段类行点列](?:给出|估计|标记|记录|统计|核对|列出|汇报|更新|报告|计算|比较))|"
         r"(?:请分别按|分别算|算一遍|逐项指出|逐条指出|想给(?:每|各)|(?:也要|务必)(?:标出来|标记|标明)|只在.{0,34}比较|让.{0,16}保留尽可能|要一张.{0,8}(?:表|图|清单)|再估计)|"
         r"(?:用|按|根据|逐|请|试用|以|想|需要|希望)[^，。！？；]{0,42}(?:估出|推演|圈出|估算|汇报|标出来|压低|求解|概括|保留尽可能|算出|估计响应|怎样变化|比较平均|填出|交出|报告入选)|"
         r"\b(?:for (?:each|every)|given|using|based on|from|for all)\b[^.?!]{1,68}\b(?:list|give|report|"
         r"find|estimate|specify|calculate|compute|update|derive|work out|determine|obtain)\b(?!\s+(?:is|was|of|from)\b)"),
    )
]



_SECOND_READ = [
    (label, re.compile(pat, re.I)) for label, pat in (
        ("review",
         r"\b(?:mark up|list only|proof|flag any|list the|list all|annotate|spot)\b"
         r"(?=[^!?;]{0,60}(?:errors?|discrepanc\w*|conflict|note|label|excerpts?|figures?|statements?|units?))|"
         r"(?:只|仅)(?:帮我)?(?:验收|找问题|核实|检阅|审)?[^，。！？]{0,19}(?:不一致|标出哪里|错误|退修意见|勘误)|"
         r"审阅一下|复查(?:导出|原|这些|既有)|核一下表|查一下.{0,12}有没有|按原.{0,5}查|复查这个|我只想确认|只验收|打勾或打叉|指出漏项|审核一份|(?:替我|帮我|麻烦|请)(?:核一下|查一下|核一核|逐格指出|逐行指出|标出哪里)"),
        ("communication",
         r"\b(?:draft|turn|make|write|caption|compose|edit|prepare|shorten|condense|adapt|rewrite|use (?:one|two|three) sentences?|needs? a plain.language)\b"
         r"(?=[^.?!]{0,74}(?:note|memo|label|caption|words?|cue card|short |brief|poster|paragraph|handbook|notice|text|rewrite|for visitors))|"
         r"(?:写句|写个|写成|压成|改成|换个句式|换种说法|照此写|用[一两二三四\d]句|需要.{0,6}(?:条|句))"
         r"(?=[^。！？]{0,48}(?:中文|说明|脚注|表注|话|文字|展板|简报|解说|通知|句|字|报告|旁白|依据|提示|标题))|"
         r"\b(?:replace|format|put|write|tighten|use|need)\b(?=[^.!?]{0,78}(?:alt text|plain english|"
         r"sentence|short labels?|newsletter|wording|accessible description|operations section|report section|briefing))|"
         r"(?:照.{0,9}写一段|改成.{0,10}口播|配一段|统一.{0,12}表头|帮我改一下|重写.{0,6}句|"
         r"补一小段|按.{0,10}次序写|写个.{0,7}结语|并成.{0,12}图注|排成.{0,14}提示)|"
         r"写一则|变成图下注释|换个句式|照此写|改成口语|说得通俗|写给读者|只写通知|写一小段|转述给.{0,10}(?:读者|公众|同学|居民)"),
        ("decision",r"(?:帮(?:我们|我|忙)?挑出|帮排|排一份|排一个)|(?:请|帮我|麻烦|替我|想)(?:替我|给我)?(?:选一|排个|排一|布置|挑一|选两|定个|安排好|找一组.{0,12}(?:最优|反馈|增益))"),
        ("forecast",r"\b(?:use|apply)\b[^.?!]{0,80}\b(?:forecast|predict)\b|"
                    r"(?:要|请给|请做|请交|需要).{0,22}(?:对照预报|基准预测|天的预测|天预报|小时预报)"),
        ("forecast",r"^(?:请|需要|打算|麻烦|想要)(?:联立|联合|逐日|逐时|逐年|依次|按序|直接|分开)(?:预报|预测|外推)"),
        ("analysis",r"^(?:给我们|给我|请|帮我们)(?:把|将).{0,16}(?:分片|划片|分组|合并|分区)|^(?:then |please )?(?:halve|double|vary|perturb|integrate|solve for|evaluate at)\b|"
                    r"(?:按|把).{0,15}(?:列好|累加|相乘|反推|重建|推回|代入验证)|"
                    r"(?:请一次生成|算发报|算覆盖率|帮算|学一个|想要.{0,18}曲线|给每个.{0,5}分组)|"
                    r"\b(?:please get|need a model|turn these into a map|mark ties|can you get|give a rule)\b")
    )
]
# When a PDF loses its list markers, a repeated interrogative verb
# can still delimit multiple outputs. Do not split "model to determine".
_REPEATED = re.compile(
    r"\b(?:determine|estimate|calculate|identify|specify|explain|evaluate|compare|state)\s+"
    r"(?=how\b|which\b|whether\b|if\b|what\b|why\b|where\b|when\b)|"
    r"\bgenerali[sz]e\s+(?=to\b|for\b|across\b)", re.I,
)
_DIRECTIVE = [
    (name,re.compile(pat,re.I)) for name,pat in (
        ("analysis", r"\b(?:tasks?|goals?|objectives?|job|responsibilit(?:y|ies)) (?:are|is) to\s*:?\s*"
         r"(?:formulate|determine|construct|evaluate|build|model|derive|compare|develop|establish|investigate)\b|"
         r"\b(?:must|should|shall) (?:then )?(?:include|contain|incorporate|provide) (?:an? |the )?"
         r"(?:mathematical |statistical |physical |dynamic |discrete |predictive )?model\b|"
         r"\b(?:your|the resulting) model (?:must|should|shall) (?:then )?(?:account for|explain|address|"
         r"allow for|capture|describe|incorporate|be (?:applied|used|tested|validated))\b|"
         r"^(?:in particular[, ]+)?(?:how (?:do|can|would|does|should)|do(?:es)? (?:any )?(?:such |stable )?"
         r"(?:equilibria|solutions?|steady states?)|is there (?:an? )?(?:critical|threshold|tipping|distinct|unique))\b|"
         r"^(?:我们|团队|我)?(?:还)?(?:需要|想|希望)(?:写进.{1,20}的|联立|一并)?(?:估计|知道|求|识别|分析|确定|推导|比较|.{1,14}随时间.{0,5}公式)|"
         r"(?:^|(?<=，))(?:对|给|为).{0,12}(?:算一算|算出|估一估|推导|算清)|"
         r"^(?:请|麻烦|希望|需要)(?:用|以|把|按|从|设|给|将).{0,40}(?:拟合|验证|推断|联立预测|估计|反推)"),
        ("decision", r"\b(?:does|can|could|would) .{0,38}\b(?:suggest|support|justify) (?:any )?(?:other |new )?"
         r"(?:polic\w*|recommendations?|changes?|actions?)\b|^(?:please )?pick (?:a|an|one|the|out|which)\b|"
         r"^cover (?:the |a )?.{0,54}as much as possible|^(?:use|require) as (?:few|little) .{1,35}as possible\b|^(?:maximi[sz]e|minimi[sz]e)\s+(?:total|the number of|overall)\b|"
         r"(?:帮忙?|请|麻烦|希望|需要|我们想|想)(?:从.{0,28}|按.{0,26})?选(?:一|两|最|个|出|取|好|定|哪)"),
        ("review", r"(?:逐句过|圈出错误|查查.{0,12}原始|逐.{1,3}指出|请.{0,12}审稿|复核.{0,9}结论|"
         r"看看.{0,28}(?:自洽|站不站得住|原始|支撑|成立)|请.{0,18}(?:判断|核对|查对|审查))|"
         r"\b(?:can you|please|would you|could you) (?:comment on|mark|annotate|read|flag|check)\b"),
        ("communication", r"\b(?:draft|turn|shorten|tighten|edit|organize|prepare|reword|put|state|format).{0,56}"
         r"(?:question|legend|explanation|heading|readable|accessible description|script|slides?|bullet points?|talk)\b|"
         r"(?:整理成.{0,15}提醒|讲稿|发言稿|写成问答|改成.{0,12}表述|这句.{0,9}顺一|句子顺|请消掉.{0,12}歧义|"
         r"写.{0,12}正式些|排成.{0,8}短句|替我组织|写进图|把图注.{0,14}写好|改作.{0,14}说明)")
    )
]
_DEFINITION = re.compile(
    r"^(?:[A-Za-z][A-Za-z0-9_ -]{0,28}|[\u3400-\u9fff]{1,12})\s*[:：]\s*"
    r"(?:the (?:number|name|total|amount|average|length|identifier|distance|ratio|sum|value) of\b|"
    r"an? (?:number|identifier|measure|unit|value|road|highway|vehicle|written evaluation|evaluation|assessment|rating|description|record|score)\b|指|表示|是指|观测单位)",
    re.I,
)


def _complete_clause(text, cues, negatives, cid):
    if _DEFINITION.match(text) and not re.search(r"[?？]|(?:please|must|should)\b|请|应当|要求", text,re.I):
        cues.clear()
        return
    if any(a["clause"] == cid for a in negatives):
        return
    for m in re.finditer(
        r"\b(?:issue|make|give|provide|publish|deliver|produce)\s+(?:a |an |the )?(?:\w+[ -]){0,2}forecast\b(?! error| result)|"
        r"\b(?:we|i) need (?:an? )?(?:hourly|daily|monthly|yearly) .{1,48}(?:next|ahead)\b|"
        r"(?:逐时|逐日|逐月|逐年)(?:给出|制作|生成).{0,10}(?:预测|预报)",text,re.I):
        if not _NEG.search(text[:m.start()]) and not any(
                kind=="forecast" and m.start()<=pos<m.end() for pos,(kind,_) in cues.items()):
            cues[m.start()]=("forecast",m[0])
    for m in re.finditer(
        r"\b(?:add|enclose|attach) (?:an? |the )?(?:short |separate )?(?:letter|memo|summary|report)\b|"
        r"\b(?:turn|convert) (?:it|them|this|that|these|those) into (?:an? )?(?:short |brief |public |technical ){0,2}(?:summary|caption|note|notice)|"
        r"(?:仅|只)(?:需|要)?(?:重写|改写|润色|翻译)(?:这[份段个篇])?(?:摘要|正文|简报|备忘录|信件|措辞)",text,re.I):
        if not _NEG.search(text[:m.start()]) and not any(
                k=="communication" and abs(m.start()-a)<=12 for a,(k,_) in cues.items()):
            cues[m.start()]=("communication",m[0])
    if not cues and re.search(r"^(?:is|does|are)\s+(?:the|that|this|our)\b.{0,54}"
                              r"(?:justified|warranted|supported|hold|follow|consistent|correct)\b",text,re.I):
        cues[0]=("review",text.split()[0])
    for pos,(kind,verb) in list(cues.items()):
        if (kind=="analysis" and re.fullmatch(r"summari[sz]e",verb,re.I)
                and re.search(r"(?:then|finally|and)\s+$",text[:pos],re.I)
                and re.match(r"\s+(?:the |our )?(?:difference|conclusion|results?|findings?)\b",text[pos+len(verb):],re.I)):
            cues[pos]=("communication",verb)
    # Background actors may evaluate objects. They are not the requested auditor.
    for pos, (kind, verb) in list(cues.items()):
        if (kind == "review" and re.search(
                r"\b(?:users?|customers?|clients?|participants?|visitors?|members?|readers?)\b"
                r"[^.!?]{0,52}\b(?:may|can|could|opportunity to|allowed to|able to)\b"
                r"(?:\s+\w+\s+and)?\s*$", text[:pos], re.I)):
            del cues[pos]
    # Keep a compound directive intact if an earlier action has no object of its own.
    for pos, (kind, verb) in sorted(list(cues.items())):
        next_pos = min((k for k in cues if k > pos), default=None)
        if (next_pos is not None and kind == cues[next_pos][0] == "analysis"
                and re.fullmatch(r"\s*(?:,\s*)?(?:and|or|以及|并|、)\s*",
                                 text[pos+len(verb):next_pos], re.I)):
            del cues[next_pos]
    # "Analyze ... to identify, describe and explain X" has one object.
    # Do not emit an orphan "to identify," as a separate answer.
    for pos, (role, verb) in sorted(list(cues.items())):
        if (role == "analysis" and re.fullmatch(r"describe|characteri[sz]e|explain", verb, re.I)
                and re.search(r"\bto (?:identify|locate|estimate|detect)\s*,\s*$", text[:pos], re.I)
                and any(j < pos and r == "analysis" for j, (r, _) in cues.items())):
            del cues[pos]
    # Analysis in a new list item requires its own locator even inside a sentence.
    for m in re.finditer(
            r"(?:^|[•●▪◦‣]\s*|(?:under|given) [^?!;.]{1,60},\s*|for example,\s*)"
            r"(?P<q>(?:what|which|where|how (?:far|much|many|long|often)|(?:is|do|does|can|could|will|are|would)\s+"
            r"(?!you\b|we need\b|these correct\b))\b)(?=[^!?]{1,310}\?)", text, re.I):
        q = m.start("q")
        if not any(q <= p < text.find("?", q) for p in cues) and re.search(
                r"\b(?:affect|exceed|reach|change|depend|vary|explain|raise|alter|increase|decrease|improve|"
                r"associated|correlated|likely|cause|influence|predict|drive|indicate|incite|lead to|result in|can we|should we)\b",
                text[q:text.find("?", q)], re.I):
            cues[q] = ("analysis", m["q"].strip())
    # A sentence truncated in a source scan can end directly at the next
    # heading. Preserve both pieces, flag the incomplete question for review.
    for m in re.finditer(
            r"\b(what|which|how (?:many|far|large|long|much))\b(?=[^!?]{1,155}\b"
            r"(?:requirement|part|question|task)\s+(?:[a-z]|\d{1,2})\s*:)", text, re.I):
        if not cues and not _NEG.search(text[:m.start()]):
            cues[m.start()] = ("unresolved", m[0])
    for m in re.finditer(
            r"\b(?:repeat|revisit|redo|adapt|extend)\s+(?:the\s+)?(?:parts?|questions?|tasks?|requirements?|"
            r"analysis (?:in|of) (?:part|question))\s+(?:[a-z]|\d{1,2})\b|"
            r"(?:重复|重做|推广|拓展)第?[一二三四五六七八九十\d]+问", text, re.I):
        if (not _NEG.search(text[:m.start()]) and
                re.search(r"(?:^|[.:：]\s*|(?:please|then|now)\s+)$", text[:m.start()], re.I)):
            cues.setdefault(m.start(), ("analysis", m[0]))
    repeated = list(_REPEATED.finditer(text))
    if len(repeated)>=2 and (len({m[0].strip().lower() for m in repeated})<len(repeated)
                             or re.search(r"\b(?:job|task|role|goal)s? (?:is|are)\b",text,re.I)):
        for m in repeated:
            if not _NEG.search(text[:m.start()]):
                cues.setdefault(m.start(),("analysis",m[0].strip()))
    if re.search(r"\b(?:tasks?|objectives?|goals?) (?:is|are) to\b",text,re.I):
        m=re.search(r"\b(?:formulate|build|derive|construct|determine|estimate|develop)\b",text,re.I)
        if m and not _NEG.search(text[:m.start()]):
            cues.setdefault(m.start(),("analysis",m[0]))
    # A summary and a second reader-specific artifact may be in the same
    # sentence. A page limit that just qualifies a document is not another job.
    if any(role=="communication" for role,_ in cues.values()):
        for m in re.finditer(r"\b(?:an? |the )?(?:\d+(?:\s*[-–]\s*\d+)?[ -]pages? )?"
                             r"(?:letter (?:to|for)|memo(?:randum)? (?:to|for)|brief (?:to|for))\b",text,re.I):
            previous=[t for t,(role,_) in cues.items() if t<m.start() and role=="communication"]
            if previous and re.search(r"\b(?:summary|abstract|handout|notice|poster)\b",text[max(previous):m.start()],re.I):
                cues.setdefault(m.start(),("communication",m[0]))
    if cues:
        return
    # Common indirect requests. A mathematical object on its own is
    # insufficient and quoted fragments keep their original offsets.
    prompt = re.sub(r'"[^"\n]{1,800}"|[“‘「『][^”’」』\n]{1,800}[”’」』]', lambda m: " " * len(m[0]), text)
    extra = re.search(
        r"(?:帮(?:我|我们)|想|请|麻烦)(?:按|根据|用|把|将|只看|再|来|从|先|具体|直接)?"
        r"[^。；！？]{0,42}?(?:反推|生成|算算|分清|写进模型|相差多少|再估)|"
        r"(?:写|建立|列出|给出|用).{0,20}递推式|(?:估|算)(?:第|出).{0,25}(?:概率|比例|占比|最省|最低|最高)|"
        r"再估.{0,20}(?:多少|变化|平均)", prompt)
    if (extra and not _NEG.search(text[:extra.start()]) and
            not re.search(r"(?:禁止|不要|不必|不需|不再|无须|避免|只改|勿)",extra[0])):
        cues[extra.start()] = ("analysis", extra[0])
        return
    # A new application and its subsequent comparison are distinct.
    # Preserve the original instruction verb without promoting a quotation.
    cue = re.search(
        r"^(?:(?:then|also|finally|next|if so|in addition|as part of (?:your|the) "
        r"(?:analysis|report|solution|answer))\s*[,;:]?\s+)*(?:please )?"
        r"(?P<operation>(?:apply|use|modify|extend|adapt|validate|test)\s+"
        r"(?:your|the|this|that|our|an?) (?:new |proposed |modified |previous |resulting )?"
        r"(?:model(?:s|\(s\))?|method|plan|framework|procedure|formula|algorithm|policy|strategy)\b|"
        r"discuss (?:other |additional |any |the )?(?:criteria|trade.offs|alternatives?|limitations?|assumptions?)\b|"
        r"(?:extend|apply|adapt) (?:these|your|the) results|"
        r"(?:将|把)(?:上述|该|你的|已建立的)?(?:模型|方案|方法)应用到|(?:应用|改进|扩展)(?:你的|该|上述)模型)",
        prompt, re.I,
    )
    if cue and not re.search(r"only (?:to )?(?:check|verify|explain|rewrite|edit)|仅用于复核|只需核对", prompt, re.I):
        cues[cue.start("operation")] = ("analysis", cue["operation"])
        return
    for role,pat in _DIRECTIVE:
        m=pat.search(text)
        if m and not _NEG.search(text[:m.start()]):
            cues[m.start()] = (role,m[0])
            return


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
                        kind == "analysis" and re.search(
                            r"^(?:for|based on|using|given|from)\b[^.!?;]{1,65}\s+$|"
                            r"(?:联立|根据|利用|依据)[^，。！？]{1,21}$", lead, re.I
                        ) and re.fullmatch(r"derive|estimate|compute|calculate|求出|推导|计算|拟合", m[0], re.I)
                    )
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
        # A short explicit deliverable may have no main verb from the
        # analysis lexicon. Locate it in the same sentence. A proposed
        # deliverable is a draft and does not authorize a second model.
        if not cues:
            for action, pat in _DELIVERY:
                m = pat.search(document_text if action == "communication" else text)
                if not m or _NEG.search(text[:m.start()]) or _noun_phrase(text[m.start():]):
                    continue
                lead = text[:m.start()]
                if re.search(r"(?i)(?:do not|no need to|without|don't|never|needn't)\s+(?:\w+\s+){0,2}$|"
                             r"(?:无需|不要|不用|不再|不得|不需|禁止|忽略|不必|不许|请勿|切勿|不能)[^”’。！？；，]{0,5}$", lead):
                    continue
                cues[m.start()] = (action, m[0])
                break
        # Preserve short, hand-off style instructions too. Only affirmative
        # clauses with their own action can become a draft task.
        if not cues:
            stop = min((n["at"] for n in negatives if n["clause"] == cid), default=len(text))
            for role, trigger in _SECOND_READ:
                hit = trigger.search((document_text if role == "communication" else text)[:stop])
                if hit and not _NEG.search(text[:hit.start()]):
                    cues[hit.start()] = (role, hit[0])
                    break
        _complete_clause(text,cues,negatives,cid)
        if not cues and not any(x["clause"] == cid for x in negatives):
            q = re.search(
                r"(?:^|[:,]\s*)(?P<ask>when (?:should|could|must|can)|how (?:do|would|can|should|might) "
                r"(?:you|one|we|a|the)|are there (?:any |specific )*(?:concerns|risks|limitations)|"
                r"what if|which of|should (?:we|the))\b(?=[^?!]{2,340}\?)", text, re.I
            )
            if q and not re.search(r"[\"“”]|(?:translate|quote|rephrase|copy|edit) .{0,20}(?:sentence|question)",text,re.I):
                cues[q.start("ask")]=("analysis",q["ask"])
            follow = re.match(r"^\s*\((?:[2-9]|\d{2})\)\s*(during|over|at|in|when|under|for)\b[^?!]{1,180}\?", text, re.I)
            if (follow and tasks and tasks[-1]["role"] in {"analysis","decision","forecast"}
                    and tasks[-1]["clause"] == inventory["clauses"][position-1]["id"]):
                cues[follow.start(1)]=(tasks[-1]["role"],follow[1])
        if not any(x["clause"] == cid for x in negatives):
            # A PDF line break can split “modify ... from Part ... to ...”
            # into two locators. Retain both without manufacturing a second model.
            if re.match(r"^part\s+(?:\d+|[a-z])\s+to\s+\w+", text, re.I) and tasks and not cues:
                previous_clause = inventory["clauses"][position-1]
                if (tasks[-1]["clause"] == previous_clause["id"]
                        and re.search(r"\b(?:from|in|of)\s*$", previous_clause["text"], re.I)):
                    tasks[-1].setdefault("continuation_clauses", []).append(cid)
            extra = re.match(
                r"^(?:identifying|derive|determining|give|state|find)\s+(?:the |any |significant |critical |key |"
                r"relevant |possible )*(?:parameter\s+)?(?:bounds?|limits?|thresholds?|conditions?)\b", text, re.I,
            )
            if not cues and extra and tasks and tasks[-1]["role"] in {"analysis","decision","forecast"}:
                cues[extra.start()]=("analysis",extra[0])
            if re.match(r"^where and when\b", text, re.I) and re.search(
                r"predict|forecast|future|will|expected", text, re.I
            ) and len(cues) <= 1:
                cues = {0: ("forecast", text[:14])}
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
            # An appended example or note retains its locator but is not
            # part of the last requested operation.
            note = re.search(r"\s+(?:Note that,|For background only,|补充背景[：:])",text[pos:end],re.I)
            if note and len(positions)>1:
                end=pos+note.start()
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
            if not j and previous and re.match(
                r"^(?:(?:identify|determin|estimat)ing|at what|where and when|how (?:do|does)|"
                r"apply your model|modify your model|use your model|compare your results)\b",
                text[pos:end], re.I,
            ):
                prior = previous[-1:]
            if kind=="communication" and previous and re.search(
                r"your (?:results?|findings|analysis|conclusions?|solution)|"
                r"defend|summari[sz]\w*|据此|基于上述|说明结果|总结结论", text, re.I,
            ):
                prior=list(previous)
            if pos and re.match(r"^\s*\((?:[2-9]|\d{2})\)", text) and tasks and not j:
                antecedents = list(dict.fromkeys([*tasks[-1]["context_clauses"],tasks[-1]["clause"]]))[-3:]
                prior = previous[-1:]
            if re.match(r"(?i)^(?:compare|contrast|对照|比较)",text[pos:end]) and previous and re.search(
                r"your (?:results?|estimate|solution|model)|实地|应用结果|公示", text, re.I
            ):
                prior = previous[-1:]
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


def recover_existing(plan,inventory,primary):
    """Retain a decision, audit or editorial request needing a clause check.

    Never manufacture a task for calculation, a model, or a denied action.
    The hint is only a candidate locator, and includes the complete clause.
    """
    if plan["tasks"]:
        return
    if primary.get("resource_review"):
        # Recover the actual objective sentence when a table or an
        # introductory phrase obscures the imperative. No new model is run.
        from resource_plan import locator
        entry = locator(inventory, plan["negative_actions"])
        if entry:
            c, token = entry
            key = c["id"]
            text = c["text"]
            plan["tasks"].append(dict(
                id="D001",clause=key,offset=0,stop=len(text),role="decision",
                verb=token,source_excerpt=text,
                qualifiers=list(dict.fromkeys(q[0] for q in _BOUND.finditer(text))),
                verify=CHECKS["decision"],context_clauses=[],possible_upstream=[],
                reference_cue=None,locator_status="CONFIRM_CLAUSE"))
            plan["other_clauses"]=[v for v in plan["other_clauses"] if v["clause"]!=key]
        return
    if primary["work_review"] not in {"REUSE","COMMUNICATION"}:
        return
    role="review" if primary["work_review"]=="REUSE" else "communication"
    denied={z["clause"] for z in plan["negative_actions"] if z["role"]==role}
    clauses=[x for x in inventory["clauses"] if x["id"] not in denied and not _DEFINITION.match(x["text"])]
    hints={
        "review":r"审|核|声称|有人|报告|只看|评判|判断|检查|裁定|看这|批注|标记|能否|对一遍|看以下|账|请看|指出|圈出|"
                 r"\b(?:review|audit|verify|comment|claim|is (?:it|the|this)|would|should|check|recorded)\b",
        "communication":r"一句|写|译|说明|图注|图下|图例|文字|短语|口吻|讲解|语气|图题|标签|保留|原文|给我|"
                        r"改(?:得|成|一下)|拟(?:稿|一)|并成|并为|润成|提醒|措辞|演讲|排成|变成|标题|压成|解说|通知|简短|整理|用语|听众|"
                        r"\b(?:handout|speaker notes|write|phrase|give|draft|legend|caption|wording|say|edit|polish|condense|shorten|reset|reorder|combine|footnotes?|everyday language|"
                        r"words?|announcement|translat\w*|notes?|keep|slides?|titles?|only|render|statement)\b",
    }
    for c in reversed(clauses):
        text=c["text"]
        match=re.search(hints[role],text,re.I)
        if not match or _NEG.search(text[:match.start()]):
            continue
        plan["tasks"].append(dict(id="D001",clause=c["id"],offset=0,stop=len(text),role=role,verb=match[0],
                                  source_excerpt=text,qualifiers=list(dict.fromkeys(q[0]for q in _BOUND.finditer(text))),
                                  verify=CHECKS[role],context_clauses=[],possible_upstream=[],reference_cue=None,
                                  locator_status="CONFIRM_CLAUSE"))
        plan["other_clauses"]=[s for s in plan["other_clauses"]if s["clause"]!=c["id"]]
        return


def brief_lines(plan):
    lines = ["**分开验收的草稿**　原句与指代关系须逐项复核。"]
    for a in plan["tasks"]:
        lines.append(f"- {a['id']} / {a['clause']}　{a['verb'] or '待核问句'}　{a['verify']}")
        if a.get("locator_status")=="CONFIRM_CLAUSE":
            lines.append("  - 交付类型明确，具体原句待核。对照全文确认这段话是否真是指令。")
        if a.get("continuation_clauses"):
            lines.append("  - 跨段续句，须接回原问　" + "、".join(a["continuation_clauses"]))
        if a.get("context_clauses"):
            lines.append("  - 核清指代　" + "、".join(a["context_clauses"]))
        if a.get("method_review"):
            r = a["method_review"]
            lines.append("  - 分项核对　" + r["status"] + "　" + "、".join(r["candidates"][:5]))
            lines.extend("    - " + s for s in r["checks"])
            for audit in r.get("inspection", []):
                labels = "、".join(audit["inspect"]) or "核对数据"
                lines.append("  - 补充核验，未计入首选　" + labels + "　来源 " + "、".join(audit["source_clauses"]))
                lines.extend("    - " + s for s in audit["checks"])
            for check in r.get("output_tests", []):
                lines.append("  - 所求量待核　" + check["requested"])
                lines.append("    - " + check["relation"])
                lines.append("    - " + check["countercheck"])
                if check["inspect"]:
                    lines.append("    - 可复查的卡片，未计入首选　" + "、".join(check["inspect"]))
            common=r.get("shared_context")
            if common:
                lines.append("  - 共同机制待核　"+common["card_id"]+"　来源 "+"、".join(common["source_clauses"]))
                lines.extend("    - "+s for s in common["checks"])
    for x in plan["negative_actions"]:
        lines.append("- " + x["clause"] + "　否定范围待核　" + x["verb"])
    if plan["other_clauses"]:
        lines.append("保留作背景或条件的原句　" + "、".join(q["clause"] for q in plan["other_clauses"]))
    return lines
