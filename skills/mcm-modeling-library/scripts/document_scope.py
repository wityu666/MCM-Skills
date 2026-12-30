"""Recover a shared mechanism separately from a subtask's own model.

Keep the raw clause and document checks independent. A shared input does
not promote any primary, override a denial or create a validated model.
"""

import re

from math_evidence import TARGETS, observe, RULE_DIGEST

_BOUND = re.compile(
    r"\b(?:prohibit|prohibited|not permitted|avoid any|(?:may|shall|must) not|"
    r"no (?:two|overlap|part of)|as (?:few|many|much|little) as|at least|at most|"
    r"as (?:few|many|much|little) .{1,52}as (?:possible|practicable)|"
    r"subject to|the following constraints|in case of (?:a |any )?conflict|relatively few)\b|"
    r"禁止|不允许|不准|不得|不可|至多|至少|尽可能|越少越好|越多越好|硬性要求|不得低于|资料冲突",
    re.I,
)
_SCOPE = {
    "mech-contact-envelope": (
        r"boxes|layers?|stack|absorb|compress|strain|contact|force|landing|height|apex|cushion|"
        r"箱|层数|缓冲|落点|接触|高度|压缩|受力|峰力|吸能",
        [
            (r"size|dimension|scale|尺寸|大小", "在同一行程和接触范围下比较不同尺寸的净功和峰力。"),
            (
                r"number|count|how many|few|数量|多少|最少",
                "由净功求整数层数，平面尺寸向上取整，另核总体积。",
            ),
            (
                r"layout|arrange|stack|layer|摆放|堆|排列|层数",
                "比较最弱吸能点与最高峰力点，核对落区和接缝。",
            ),
            (r"modif|improve|change|改造|改进|调整|改动", "在同一载荷下换曲线，寻找结论翻转区。"),
            (
                r"mass|weight|fall|height|load|generali[sz]|载荷|重量|质量|高度|落差|推广",
                "固定高度基准后再变重量、接触形状和落差。",
            ),
        ],
    ),
    "opt-sphere-cover": (
        r"sphere|ball|volume fraction|target volume|cover|pack|overlap|filling|spatial|球|重叠|体积|覆盖率|容器|装入",
        [
            (
                r"number|count|few|amount|how many|数量|多少|最少",
                "给出目标首次达标的数量，并用少一个时的上界核验。",
            ),
            (
                r"cover|fill|volum|coverage|覆盖|填充|体积",
                "分母用完整物体体积，区分可行下界和连续上界。",
            ),
            (
                r"formulat|model|pack|建模|模型|规划|装填",
                "逐个检查边界和相切条件。先说明覆盖率与数量的优先级。",
            ),
            (
                r"algorithm|efficien|method|search|solve|效率|算法|搜索|求解",
                "写搜索规模、截断条件、未决区间和可复查的坐标。",
            ),
        ],
    ),
    "sim-corridor-flow": (
        r"lane|cooperat|traffic|vehicle|road|highway|ramp|queue|stream|merg|self.driving|automated car|自动驾驶|协作车|车流|"
        r"交通|流量|车道|车辆|公路|匝道|回堵|道路",
        [
            (
                r"proportion|percent|share|effects?|渗透|比例|占比|影响",
                "固定总需求，比较相邻对、单车和无协作假设。",
            ),
            (
                r"equilib|steady|stationar|均衡|稳态|稳定",
                "分别检验当前队列、持续输入下的平衡和扰动后能否消散。",
            ),
            (
                r"threshold|tipping|critical|change.{0,16}marked|临界|拐点|突变",
                "给出通行能力等式和实际指标的转折范围，换步长复算。",
            ),
            (
                r"dedicat|reserved|convert|lane allocation|专用|保留车道|划出|分车道",
                "按总车道数守恒。核各组延误及入口、匝道和下游排队。",
            ),
            (
                r"interact|communicat|each other|interaction|协作|交互|混合",
                "核两种车辆的相互影响，分开车内配备与实际配对成功率。",
            ),
            (
                r"policy|trial|recommend|advice|policies|政策|建议|试行",
                "列可观测的启用、撤回和补测条件。",
            ),
            (
                r"data|workbook|spreadsheet|count|map|数据|工作表|地图|应用",
                "核对区间、方向、车道数和时间单位，避免重复累计同一车流。",
            ),
        ],
    ),
}


def _match(pattern, text):
    return re.search(pattern, text, re.I)


_QUOTED = re.compile(r'"[^"\n]*"|[“‘「『][^”’」』\n]*[”’」』]')
_GLOSSARY = re.compile(
    r"^(?:definition|glossary|example(?: only)?|sample text|quoted example|"
    r"示例|例句|术语|定义|词汇表|名词解释)\s*[:：]|"
    r"^(?:[a-z][\w -]{0,27}|[\u3400-\u9fff]{1,12})\s*[:：]\s*"
    r"(?:the (?:name|number|length|total|type|value) of|a (?:measure|type) of|指|表示|是指)",
    re.I,
)


def _visible(text):
    # Keep original offsets for unquoted evidence on the same line.
    return _QUOTED.sub(lambda m: " " * len(m[0]), text)


def attach(plan, inventory, task, primary, index, rejected, inherited):
    """Attach conditional source suggestions only to a coherent, unnumbered group."""
    clauses = {c["id"]: c for c in inventory["clauses"]}
    fixed = set(plan["constraints"])
    fixed.update(key for key, c in clauses.items() if _BOUND.search(c["text"]))
    plan["constraints"] = [key for key in clauses if key in fixed]
    plan["shared_mechanisms"] = []
    if (
        primary["work_review"] not in {"MIXED_REVIEW", "CANDIDATES", "MANUAL_REVIEW"}
        or task.get("kind") == "communication"
        or primary["knowledge_gaps"]
        or primary["forecast_review"] == "INSUFFICIENT"
        or task.get("output_types")
        or task.get("dependencies")
        or task.get("forecast_evidence")
        or len(plan["tasks"]) < 2
    ):
        return
    allowed = [
        r
        for r in TARGETS
        if r[0] in _SCOPE
        and r[0] not in rejected
        and r[0] not in inherited
        and r[0] in index
        and not any(task.get("method_facts", {}).get(k) is False for k in r[1])
    ]
    denied = {z["clause"] for z in plan["negative_actions"]}
    for section in inventory["section_hints"]:
        ids = section["clauses"]
        parts = [
            t for t in plan["tasks"] if t["clause"] in ids and t["role"] in {"analysis", "decision"}
        ]
        if len(parts) < 2:
            continue
        # Blank or numbered boundaries end the local evidence window.
        chunks = []
        for key in ids:
            c = clauses[key]
            if (
                "audience" in c["flags"]
                or key in denied
                or _GLOSSARY.search(c["text"])
                or not _visible(c["text"]).strip(" .。!?！？")
            ):
                chunks.append([])
                continue
            if (
                not chunks
                or ("numbered" in c["flags"] and chunks[-1])
                or (chunks[-1] and c["page"] != clauses[chunks[-1][-1]]["page"])
                or (chunks[-1] and c["lines"][0] > clauses[chunks[-1][-1]]["lines"][-1] + 1)
            ):
                chunks.append([])
            chunks[-1].append(key)
        for keys in chunks:
            if not keys:
                continue
            items = [t for t in parts if t["clause"] in keys]
            if not items:
                continue
            texts = [_visible(clauses[k]["text"]) for k in keys]
            # Each direct mathematical relation has all its independent
            # cues in one short span. Never join disconnected statements.
            candidates = {}
            for j, key in enumerate(keys):
                for start in range(j, max(-1, j - 6), -1):
                    txt = " ".join(texts[start : j + 1])
                    if _match(
                        r"\b(?:do not|never (?:use|apply|model|assume)|without using|not to be used|must not use)\b|禁用|不用|不得采用|不能用|不要采用",
                        txt,
                    ):
                        continue
                    visible = observe(txt, rules=allowed)
                    for cid, (facts, frags) in visible.items():
                        k = len(frags)
                        score = (k, start - j)
                        if cid not in candidates or score > candidates[cid][0]:
                            candidates[cid] = (score, keys[start : j + 1], facts, frags)
            if len(candidates) != 1:
                continue
            cid, (_, locations, facts, proof) = next(iter(candidates.items()))
            subject, review = _SCOPE[cid]
            # A separate mandatory statement can explicitly define the
            # model used in the preceding question block. Suggest its
            # scope only within one section and one page; never pool
            # independent fragment evidence across the paragraph break.
            context_parts = items
            if _match(
                r"\b(?:answer|solution|analysis) (?:must|should|shall) (?:contain|include|provide) (?:a |an )?(?:\w+ )?model\b|解答.{0,5}应包括.{0,6}模型",
                " ".join(_visible(clauses[k]["text"]) for k in locations),
            ):
                previous = [
                    t
                    for t in parts
                    if t["clause"] not in keys
                    and t["clause"] not in denied
                    and clauses[t["clause"]]["lines"][-1] + 2 == clauses[keys[0]]["lines"][0]
                    and clauses[t["clause"]]["page"] == clauses[keys[0]]["page"]
                    and not _QUOTED.search(clauses[t["clause"]]["text"])
                    and not _GLOSSARY.search(clauses[t["clause"]]["text"])
                    and not {"numbered", "audience"}.intersection(clauses[t["clause"]]["flags"])
                ]
                if len(previous) >= 2 and any(_match(subject, t["source_excerpt"]) for t in previous):
                    context_parts = previous + items
            affected = []
            for item in context_parts:
                text = _visible(item["source_excerpt"])
                v = [s for pat, s in review if _match(pat, text)]
                if not v or not (
                    _match(subject, text)
                    or _match(
                        r"your model|this model|algorithm|tipping|equilib|your analysis|how many|as few|"
                        r"generali[sz]e|前述|本模型|上述|该模型|算法|均衡|拐点|最少|推广",
                        text,
                    )
                ):
                    continue
                if item["method_review"]["status"] in {"REUSE", "INSUFFICIENT"}:
                    continue
                affected.append(item["id"])
                item["method_review"]["shared_context"] = {
                    "card_id": cid,
                    "source_clauses": locations,
                    "condition": "VERIFY_SCOPE",
                    "checks": v,
                    "confirmed": False,
                }
            if len(affected) == 1:
                next(t for t in context_parts if t["id"] == affected[0])["method_review"].pop(
                    "shared_context"
                )
            if len(affected) > 1:
                plan["shared_mechanisms"].append(
                    dict(
                        card_id=cid,
                        source_clauses=locations,
                        affected=affected,
                        condition="VERIFY_SCOPE",
                        required=list(facts),
                        fragments=proof,
                        offsets="space-joined named source clauses",
                        rule_sha256=RULE_DIGEST,
                    )
                )
