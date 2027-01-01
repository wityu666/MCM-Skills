"""Read-only, clause-scoped follow-up for the optional breakdown.

Keep the standalone order and the contextual order separate. A pointer to
a previous clause is a hypothesis to check, not a validated dependency.
"""

import re
from collections import Counter

from task_scope import banned_cards
from query_models import named_cards


def _checks(text):
    tests = [
        (
            r"(?:annual|per year|each year|每年|逐年|年度)",
            "每年单独核收支、是否结转与明确日期。总额相同不足以核逐年可行。",
        ),
        (
            r"rank|prioriti|from 1 to|排序|排名|优先|1\s*到",
            "列唯一标识、优先序、同分规则及退出后替补。",
        ),
        (
            r"return on|return-on|roi\b|公益|社会回报|新增受益",
            "区分条件增量与因果证据，核成本分母、随访窗与最早能用的决策日。",
        ),
        (
            r"subse[t]|link.{0,16}record|join.{0,20}table|名录|子集|连接|关联表",
            "核键、重复、只列字段的目录、缺失、拒配与最终分母。",
        ),
        (
            r"under what conditions|more or less|which is better|何时|在哪些条件|优于|更好",
            "用同输入比较差值及等值边界，明确是胜过当前备选还是所有可行方案。",
        ),
        (
            r"one.{0,26}per|every.{0,16}one|一对一|每.{1,10}(?:一个|一台|一座)",
            "相同配额下，核可达性、共享与独占的差异。",
        ),
        (
            r"no two|distinct|ever lived|unique|至少一对|全体|所有人|互异",
            "区分单次、随机一对与全体事件，核共用对象的相依性。",
        ),
        (r"misidentif|false positive|误报|误认|误判", "逐层核特征一致、报告错误、条件赔率和比较次数。"),
        (
            r"hourly|48[- ]hours?|小时|钟点",
            "核时区、发报空档、跨日重叠与峰值，分开评分首段、后段和末点。",
        ),
        (
            r"investment amount|amount per|how much|金额|拨款",
            "列每对象金额、不可分单位和重复资助冲突。",
        ),
        (r"duration|how long|time period|持续|期限", "列开始、停止、是否连续及何时能续约。"),
    ]
    return [s for p, s in tests if re.search(p, text, re.I)]


def review(plan, inventory, task, primary, cards, index, route):
    """Attach draft subtask checks without changing any existing shortlist."""
    clauses = {c["id"]: c for c in inventory["clauses"]}
    from workplan import recover_existing
    recover_existing(plan, inventory, primary)
    items = plan["tasks"]
    counts = Counter(t["clause"] for t in items)
    request = task["request"]
    inherited = sorted(
        set(primary["excluded_methods"])
        | set(banned_cards(request, named_cards(cards, request), index, task.get("excluded_methods")))
    )
    # Do not infer new permissions from an excerpt. Preserve all explicit
    # vetoes, even when they occur outside the clause being considered.
    rejected = {
        m["card_id"] for s in primary["routes"] for m in s["candidates"] if m["disposition"] == "REJECTED"
    }
    rejected.update(primary.get("operation_conflicts", {}))
    rejected.update(primary.get("target_conflicts", {}))
    labels = {x["clause"] for x in plan["negative_actions"] if x.get("role") != "communication"}
    plan["constraints"] = [k for k, c in clauses.items() if "constraint" in c["flags"]]
    grouped = len(items) > 1 or any(t["context_clauses"] for t in items)
    for t in items:
        key = t["clause"]
        text = clauses[key]["text"] if counts[key] == 1 else t["source_excerpt"]
        context = t["context_clauses"]
        continuation = t.get("continuation_clauses", [])
        if continuation:
            text += " " + " ".join(clauses[u]["text"] for u in continuation)
        result = {
            "status": "MANUAL_REVIEW",
            "candidates": [],
            "supports": [],
            "checks": [],
            "direct": [],
            "context": context,
            "disposition": "DRAFT",
        }
        t["method_review"] = result
        if primary["work_review"] == "REUSE":
            result["status"] = "REUSE"
            result["checks"] = ["按原表和原定义核对差异，保留错误位置和修正口径。"]
            continue
        if t["role"] == "communication" or task.get("kind") == "communication":
            result["status"] = "COMMUNICATION"
            result["checks"] = ["逐项核读者、篇数和页数。引用上游数字，不在文稿中重算模型。"]
            continue
        if primary["work_review"] in {"INSUFFICIENT", "COMMUNICATION"}:
            result["status"] = primary["work_review"]
            result["checks"] = [t["verify"]]
            continue
        if t["role"] == "unresolved" or key in labels or any(k in labels for k in [*context, *continuation]):
            result["checks"] = ["先确认是否为题名或否定范围，回看原文后决定是否另行求解。"]
            continue
        if t["role"] == "review":
            result["status"] = "DATA_REVIEW" if _checks(text) else "REVIEW"
            result["checks"] = _checks(text) or [t["verify"]]
            continue
        if grouped and (
            task.get("output_types")
            or task.get("dependencies")
            or task.get("forecast_evidence")
            or primary["knowledge_gaps"]
        ):
            result["checks"] = ["先把已有输出、依赖、预测时点及机理缺口逐项映射。不得靠拆分放宽原合同。"]
            continue

        def screen(s):
            local = dict(
                id=t["id"],
                request=s,
                method_facts=task.get("method_facts", {}),
                excluded_methods=inherited,
            )
            return route(local, index, cards)

        def live(row):
            return [
                m
                for m in row["comparison_order"]
                if m["card_id"] not in rejected
                and m["card_id"] not in inherited
                and m["disposition"] != "REJECTED"
            ]

        direct = screen(text) if grouped else primary
        options = live(direct) if direct["work_review"] == "CANDIDATES" else []
        result["direct"] = [m["card_id"] for m in options]
        result["status"] = direct["work_review"]
        if (
            context
            and direct["work_review"] in {"CANDIDATES", "MANUAL_REVIEW"}
            and not direct["knowledge_gaps"]
        ):
            adjacent = " ".join(clauses[c]["text"] for c in context)
            linked = screen(adjacent + " " + text)
            extra = [m for m in live(linked) if m["card_id"] not in result["direct"]]
            if extra:
                options = options + extra
                result["status"] = "VERIFY_CONTEXT"
                result["checks"].append("先核代词的指向。相邻原句只提出备选，不能代替本句证据。")
        result["candidates"] = [m["card_id"] for m in options]
        result["supports"] = [
            dict(
                card_id=m["card_id"],
                basis=("direct" if m["card_id"] in result["direct"] else "adjacent"),
                missing=m["missing"],
                condition="CONDITIONAL" if m["card_id"] not in result["direct"] else m["disposition"],
                check=index[m["card_id"]]["verification"][0]["method"],
            )
            for m in options
        ]
        result["checks"].extend(_checks(text) or [t["verify"]])
        if re.match(r"(?i)^apply (?:the|your|a|this) (?:model|method|plan|strategy)",t["verb"]):
            result["checks"].append("另做应用计算。先登记实例、实测输入、公式适用范围与可比公示来源，再给结果。")
        if re.match(r"(?i)^compare your results",text) and t["possible_upstream"]:
            result["checks"].append("要用到本题前项新算的结果。先完成应用，再核对单位、范围与同条件差异。")
        if re.search(r"(?i)discuss .{0,24}criteria|讨论.{0,9}标准", text):
            result["checks"].append("区分同时约束的上界与可以补偿的偏好。未经授权不加总硬上限。")
        if re.search(r"(?i)parameter bounds?|参数界限|参数边界", text):
            result["checks"].append("解出结论改变的参数界。阈值两侧分别重算，报告不可识别的取值。")
        for pair in direct.get("comparison_checks", []):
            if pair["first"] in result["direct"] and pair["alternative"] in result["direct"]:
                result["checks"].append(pair["check"])
        if not options and result["status"] == "CANDIDATES":
            result["status"] = "MANUAL_REVIEW"
        if not options and result["status"] == "MANUAL_REVIEW":
            result["checks"].append("还需明确数学关系或输入。可独立推导，不从无关的例题填补候选。")
    from document_scope import attach
    attach(plan, inventory, task, primary, index, rejected, inherited)
    from observation_targets import attach_targets
    attach_targets(plan, inventory, task, primary, index, rejected, inherited)
    from output_guides import output_tests
    output_tests(plan, inventory, task, primary, index, rejected | set(inherited))
    return plan
