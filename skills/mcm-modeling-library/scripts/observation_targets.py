"""Attach a non-voting test to an explicit output. Do not infer a dependency.

The local list answers "what should I check?". A provisional method must
be justified separately against the original assumptions, data and scale.
A purely editorial output may carry a stated evidence obligation.
"""

import re
from document_scope import _visible, _GLOSSARY

# Each tuple contains independent mathematical roles. Keep the object's
# own verb, never the title of an example. No problem ID or topic vote.
CHECKS = (
    (
        "peak_and_extent",
        (
            r"flood(?:ing|ed|s)?\b|inundat\w*|淹水|洪水|淹没|受淹|积水",
            r"reach|extend|how far|inland|how much|upstream|reachab\w*|上溯|到达|淹到|能否|是否|多远|面积",
            r"water|downstream|stream|river|creek|ground|hill|上游|下游|支流|地面|水位|河流|山坡",
        ),
        (
            "先由给定入流和校准曲线求水位过程，再求受体可连通门槛。最大影响范围、面积、峰高和到达时刻分别核验。",
            "统一高程基准，复查分水岭、缺测屏障和临界等号。河程与直线距离、地面与楼板分列。缺同步资料时不报实测传播时间。",
        ),
        ("mech-storage-chain", "mech-connected-inundation"),
    ),
    (
        "integer_gaps",
        (
            r"channels?|integer labels?|frequen\w*|编号|频道|标签|频率",
            r"differ|separation|at least|gap|apart|相隔|间隔|至少相差|差值",
            r"transmitters?|neighbou?rs?|sites?|distances?|vertices|站点|发射机|距离|顶点|相邻",
        ),
        (
            "按每对站点的实际距离取最强适用间隔。区间宽度、标签起点与用过的标签数分列。",
            "分开证明构造与下界。无界构造逐一查跨缝位移，有限下界须适用于所有赋值，不能要求对方也周期重复。",
        ),
        ("disc-label-span",),
    ),
    (
        "observable_success",
        (
            r"text.based|review text|written feedback|comments?|language|textual|文字|正文|文本|评价内容",
            r"ratings?|stars?|scores?|星级|星等|评分|打分",
            r"success\w*|fail\w*|future (?:performance|outcome)|outcome class|成败|成功|失败|后续表现",
        ),
        (
            "先问成功标签是否真的被测到。未观测的销量、退货和曝光不得填成差评、安静期或好评率。",
            "若改用可测的后续类别，先定义证据不足类。整组隔离后先发基础概率，再发新增特征概率。按时点和对象分别比较，核冷启动与删除一个类别组。",
        ),
        ("inverse-identifiability", "stat-cohort-scores"),
    ),
    (
        "exposure_and_followup",
        (
            r"ratings?|stars?|score|评价等级|评分|星级|打分",
            r"reviews?|comments?|postings?|replies|评论|留言|发帖|回复",
            r"incite|cause|encourage|influence|prompt|more likely|after seeing|trigger|induce|带来|引起|导致|诱发|更可能|看到.{0,6}后",
        ),
        (
            "区分被展示、看见、作出回应和记录入档。没有曝光和可识别对照时只报告后续关联。",
            "锁定事件时点、同日次序和完整跟随窗，记录无后续反馈。匹配同一对象和历史活跃度，用反向时间或前置窗口做对照。",
        ),
        ("inverse-identifiability", "stat-hypothesis-tests"),
    ),
    (
        "composition_and_change",
        (
            r"reputation|satisfaction|overall rating|complaint (?:share|rate)|口碑|声誉|满意度|总体评分|投诉率",
            r"increas\w*|decreas\w*|trend|declin\w*|change\w*|improv\w*|恶化|变好|上升|下降|变化|趋势",
            r"time|period|month|years?|sets?|weekly|over|时间|同期|月份|月度|各期|年度|按周",
        ),
        (
            "先比较同窗稳定对象的变化与总体变化。再分解同对象权重变化、进入和退出，保留各期样本数与缺失原因。",
            "若方向相反，给出使总体翻转的权重条件。不要从已发表期的局部趋势推断未来或个体行为。",
        ),
        ("stat-share-account", "stat-panel-fixed-effects"),
    ),
    (
        "language_signal",
        (
            r"words?|quality descriptors?|adjectives?|phrases?|terms?|用语|形容词|描述词|词语|关键词",
            r"ratings?|stars?|grades?|低分|星级|评分|打分",
            r"associat\w*|related|relationship|correlat\w*|predictive|关联|关系|相关|预测力",
        ),
        (
            "区分词条覆盖、条件评分和同对象对照。低频词给分母，复查否定、转折、其他产品及时间指代。",
            "用整组重抽或预设多重比较控制误报。用词带来的额外预测损失要在未参与拟合的对象上另测。",
        ),
        ("stat-hypothesis-tests", "stat-bootstrap"),
    ),
    (
        "feature_availability",
        (
            r"reviews?|feedback|comments?|评价|评论|留言",
            r"helpful\w*|votes?|ratings?|点赞|有用|星级|投票",
            r"measure\w*|track|monitor|pattern|relationship|指标|跟踪|监测|规律|模式|相关",
        ),
        (
            "原始反馈、对象、作者和投票各用自己的分母。票数没有生成时间时只作事后描述。",
            "列词义覆盖和重复对象。比较前后期需同步纳入、删失与最低证据口径。",
        ),
        (),
    ),
)
_NEGATED = re.compile(
    r"\b(?:do not|never|no need to|without using|only (?:review|edit|translate)|"
    r"do not need|not asked|must not (?:calculate|derive|fit|use|model))\b|"
    r"不采用|不使用|不用|不做|不要求|仅改写|仅复核|仅翻译|无需|禁止|不得|不要|不必",
    re.I,
)
_SERIES = re.compile(
    r"\b(?:repeat|revisit|extend|redo|adapt)\s+(?:the\s+)?"
    r"(?:part|question|requirement|task)s?\s+([a-z]|\d{1,2})\b",
    re.I,
)
_HEAD = re.compile(r"^(?:part|question|requirement|task)\s+([a-z]|\d{1,2})\s*[:.]", re.I)
_REPEAT = re.compile(
    r"^(?:what|how|which|does|is|find|determine|give|prove|compare|能否|如何|求|证明|试问)", re.I
)


def _hints(s):
    from math_evidence import _witness

    for key, pats, notes, ids in _RULES:
        proof = _witness(s, pats, 0)
        if proof:
            yield key, notes, ids, proof


_RULES = tuple((k, tuple(re.compile(p, re.I) for p in pats), *rest) for k, pats, *rest in CHECKS)


def attach_targets(plan, inventory, task, primary, index, rejected, inherited):
    """Keep draft probes outside the independent comparison order and role."""
    if (
        primary["work_review"] not in {"CANDIDATES", "MANUAL_REVIEW", "MIXED_REVIEW"}
        or primary["forecast_review"] == "INSUFFICIENT"
        or primary["knowledge_gaps"]
        or task.get("kind") == "communication"
        or any(
            task.get(k)
            for k in (
                "dependencies",
                "output_types",
                "forecast_evidence",
                "structure",
                "source_anchor",
                "acceptance",
                "deliverables",
                "method_facts",
            )
        )
    ):
        return
    source = inventory["clauses"]
    pos = {v["id"]: j for j, v in enumerate(source)}
    sections = {k: n for n, a in enumerate(inventory["section_hints"]) for k in a["clauses"]}
    ban = set(rejected) | set(inherited)
    denied = {v["clause"] for v in plan["negative_actions"]}
    for t in plan["tasks"]:
        key = t["clause"]
        if key in denied:
            continue
        i = pos[key]
        txt = _visible(t["source_excerpt"])
        if _NEGATED.search(txt) or _GLOSSARY.match(txt):
            continue
        result = t["method_review"]
        if t["role"] == "communication" and result["status"] == "COMMUNICATION" and i + 1 < len(source):
            near = source[i + 1]
            phrase = _visible(near["text"])
            if (
                near["page"] == source[i]["page"]
                and near["id"] not in denied
                and not _NEGATED.search(phrase)
                and not _GLOSSARY.match(phrase)
                and "numbered" not in near["flags"]
                and near["lines"][0] <= source[i]["lines"][-1] + 1
                and re.match(
                    r"(?:include|provide|state|give|explain|add|附上|给出|说明|请列|列出)", phrase, re.I
                )
                and re.search(r"justif|evidence|reason|limitation|依据|理由|限制|证据", phrase, re.I)
            ):
                result["evidence_clause"] = near["id"]
                result["checks"].append(
                    "回看紧随其后的证据要求 " + near["id"] + "。逐项指向上游数据与保留限制。"
                )
            continue
        if t["role"] not in {"analysis", "decision", "forecast"} or result["status"] in {
            "REUSE",
            "COMMUNICATION",
            "INSUFFICIENT",
        }:
            continue
        if _GLOSSARY.match(_visible(source[i]["text"])) or _NEGATED.search(_visible(source[i]["text"])):
            continue
        context = []
        repeat = _SERIES.search(txt)
        if repeat and re.search(
            r"grid|lattice|assignment|infinite|arbitrar|unbounded|扩展|网格|无限", txt, re.I
        ):
            # Require one explicit local reference to an earlier part. Even a
            # valid pointer cannot repair a truncated original statement.
            for j in range(i - 1, max(-1, i - 7), -1):
                if (
                    sections.get(source[j]["id"]) != sections.get(key)
                    or source[j]["page"] != source[i]["page"]
                ):
                    break
                prev = _visible(source[j]["text"])
                if (
                    _GLOSSARY.match(prev)
                    or source[j]["id"] in denied
                    or "audience" in source[j]["flags"]
                    or _NEGATED.search(prev)
                ):
                    break
                title = _HEAD.match(prev)
                if title and title[1].casefold() == repeat[1].casefold():
                    context = [v["id"] for v in source[j:i]]
                    break
                if "numbered" in source[j]["flags"]:
                    break
        if (
            not context
            and i
            and _REPEAT.search(txt)
            and re.search(r"\bspan\b|assignment strateg|间隔分配|跨度", txt, re.I)
            and "numbered" not in source[i]["flags"]
            and source[i - 1]["page"] == source[i]["page"]
            and source[i - 1]["lines"][-1] + 1 >= source[i]["lines"][0]
            and sections.get(source[i - 1]["id"]) == sections.get(key)
            and source[i - 1]["id"] not in denied
            and "audience" not in source[i - 1]["flags"]
            and not _GLOSSARY.match(_visible(source[i - 1]["text"]))
            and not _NEGATED.search(_visible(source[i - 1]["text"]))
        ):
            context = [source[i - 1]["id"]]

        def record(name, notes, cards, proof, sources, scope):
            record = dict(
                test=name,
                checks=list(notes),
                source_clauses=list(sources),
                offset_basis=scope,
                fragments=proof,
                inspect=[c for c in cards if c in index and c not in ban],
                condition="VERIFY_SCOPE",
                confirmed=False,
            )
            result.setdefault("inspection", []).append(record)

        found = list(_hints(txt))
        direct = {name for name, *_ in found}
        for name, notes, ids, proof in found:
            record(name, notes, ids, proof, [key], "source_excerpt")
        if context and "integer_gaps" not in direct:
            backing = " ".join(_visible(source[pos[k]]["text"]) for k in context)
            for name, notes, ids, proof in _hints(backing):
                if name == "integer_gaps" and ids[0] not in ban:
                    record(name, notes, ids, proof, context, "space_joined_clauses")
                    result["checks"].append("核对引用的小问和原约束。缺失的题面仍需回查，不能自动补齐。")
