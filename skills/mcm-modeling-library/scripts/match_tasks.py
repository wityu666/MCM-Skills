#!/usr/bin/env python3
"""Read existing MCM problem/model contracts and explain candidate routes per task.

This is a read-only planning aid. It does not infer data permission from a
problem letter, certify a mathematical model, run models or modify contracts.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

from query_models import (contains_phrase, knowledge_gaps, match_routes, named_cards, narrow_context, reject_constant, route_index, search,
                          unique_object, validate_cards, version_conflict)


LIBRARY = Path(__file__).resolve().parents[1]
COMMUNICATION = re.compile(
    r'\b(?:memo(?:randum)?|briefing|letter\s+(?:to|for|addressed)|'
    r'(?:write|draft|prepare|compose|page|formal|cover|business|advisory)\s+'
    r'(?:(?:an?|the|short|brief|formal|separate|signed)\s+)*letter|'
    r'advertising sheet|non.technical summary|non.technical explanation)\b|^letter$|'
    r'备忘录|建议书|建议信|致信|广告页|非技术说明|非技术摘要', re.I)
SENSITIVITY = ('敏感性', '灵敏度', '敏感度', '参数扰动', '改变参数', '影响程度', '变化对',
               '对结果的影响', '固定策略', '调整比例', '重选方案', '不同情景', '改变占比',
               'sensitivity', 'perturbation', 'perturbations', 'dependence on', 'effect of',
               'effects of', 'affect performance', 'vary', 'stress test', 'retuned',
               'what if', 'change in', 'increasing share', 'alternative assumptions')
MECHANISM_ONLY_EXCLUDES = {'time-series', 'machine-learning', 'statistics'}
SCOPE = 'MCM A-C task and candidate screening only. No model adopted or validated.'


def read_data(path):
    raw = Path(path).read_bytes()

    def finite(s):
        number = float(s)
        if not math.isfinite(number):
            raise ValueError('Nonfinite JSON value')
        return number

    data = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique_object,
                      parse_constant=reject_constant, parse_float=finite)
    return data, hashlib.sha256(raw).hexdigest()


def nonblank(s):
    return isinstance(s, str) and bool(s.strip())


def human_text(value):
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        return ' '.join(filter(None, (human_text(v) for v in value)))
    if isinstance(value, dict):
        return human_text(list(value.values()))
    return ''


def task_id(item):
    key = item.get('id') if isinstance(item, dict) else None
    if not nonblank(key) or key.strip() != key:
        raise ValueError('Each task requires an unambiguous nonblank string id')
    return key


def dependencies(task):
    rows = task.get('dependencies', [])
    if not isinstance(rows, list):
        raise ValueError(f'{task_id(task)} dependencies must be a list')
    result = []
    for row in rows:
        key = row.get('task_id', row.get('id')) if isinstance(row, dict) else row
        if not nonblank(key) or key in result:
            raise ValueError(f'{task_id(task)} has an invalid or repeated dependency')
        result.append(key)
    return result


def dependency_plan(tasks):
    """Separate strongly coupled tasks from ordinary downstream consumers."""
    graph = {name: dependencies(item) for name, item in tasks.items()}
    unknown = {u for edges in graph.values() for u in edges} - tasks.keys()
    if unknown:
        raise ValueError('Unknown upstream task(s): ' + ', '.join(sorted(unknown)))

    def upstream(start):
        seen, pending = set(), list(graph[start])
        while pending:
            node = pending.pop()
            if node not in seen:
                pending.extend(graph[node])
                seen.add(node)
        return seen

    ancestors = {name: upstream(name) for name in tasks}
    groups, used = [], set()
    for key in tasks:
        if key in ancestors[key] and key not in used:
            group = [n for n in tasks if n in ancestors[key] and key in ancestors[n]]
            groups.append(group)
            used.update(group)
    return graph, ancestors, groups


def facts_for(task, definitions):
    facts = task.get('method_facts', {})
    if not isinstance(facts, dict):
        raise ValueError(f'{task_id(task)} method_facts must be an object')
    for key, value in facts.items():
        if key not in definitions or (value is not None and type(value) is not bool):
            raise ValueError(f'{task_id(task)} unknown fact or non-boolean value: {key}')
    facts = dict(facts)
    if facts.get('integer_decisions') is True:
        if facts.get('continuous_only') is True:
            raise ValueError(f'{task_id(task)} executable integer and continuous-only requirements conflict')
        facts['continuous_only'] = False
    return facts


def route_card(card, required, facts, role, labels):
    missing = [labels[k] for k in required if facts.get(k) is None]
    failed = [labels[k] for k in required if facts.get(k) is False]
    if facts.get('continuous_mechanism') is True and card['family'] in MECHANISM_ONLY_EXCLUDES:
        role = 'support_only'
    state = 'REJECTED' if failed else 'CONDITIONAL' if missing else 'REVIEW'
    return {'card_id': card['id'], 'name': card['name'], 'kind': card['kind'], 'level': card['knowledge_level'],
            'role': role, 'disposition': state, 'missing': missing, 'failed': failed}


def comparison_order(routes, has_gap=False):
    """Round-robin across requested outputs. Never promote a mere lookup."""
    if has_gap:
        return []
    groups = [[m for m in route['candidates']
               if m['role'] in ('candidate','integer_dispatch','baseline')
               and m['disposition'] != 'REJECTED'] for route in routes]
    result, used = [], set()
    for position in range(max(map(len, groups), default=0)):
        for route, methods in zip(routes, groups):
            if len(methods) <= position:
                continue
            item = methods[position]
            if item['card_id'] not in used:
                used.add(item['card_id'])
                result.append(dict(topic=route['topic'], **item))
    return result


def specialize(matches, outputs, text, facts, upstream):
    """Resolve which time direction, unit or system a terse question refers to."""
    ids = {r['id'] for r, _ in matches}
    rules = {r['id']: r for r in route_index()['routes']}
    def cue(*terms):
        return any(contains_phrase(text, t) for t in terms)
    # Repeated observations do not establish intertemporal coupling.
    # A declared finite menu or separability warrants a comparison even
    # when a question only names a sequence of decisions.
    if ('decision' in ids and 'local-action' not in ids
            and (facts.get('stage_separable') is True or facts.get('action_grid') is True)
            and 'calendar-action' not in ids):
        matches.append((rules['local-action'], []))
        ids.add('local-action')
    # Only a direct, usable parent and a population-specific follow-up can
    # disambiguate a terse effect question. Never inherit the parent's facts.
    if 'population-response' not in ids and upstream and cue(
            'population', 'populations', 'species', '种群', '物种') and cue(
            'benefits', 'advantages', 'disadvantages', 'costs', 'persistence',
            'survival', 'effects', '得失', '生存', '利弊', '收益', '代价'):
        for parent in upstream:
            eligible = {c['card_id'] for c in parent['comparison_order']
                        if c['topic'] in {'ecological-coupling','population-response'}}
            rule = rules['population-response']
            shared = [m for m in rule['methods'] if m['card'] in eligible]
            if shared:
                matches.insert(0, ({**rule, 'methods':shared, 'response_parent':parent['task_id']}, []))
                break
    # A declared output is intentional even where the weak textual reading
    # was filtered. Do not erase explicitly requested objectives or shares.
    keep = {k for label in outputs for k in route_index()['outputs'][label]}
    retained = {r['id'] for r,_ in narrow_context(matches)}
    matches = [(r,h) for r,h in matches if r['id'] in retained or r['id'] in keep]
    ids = {r['id'] for r, _ in matches}
    # Identification of earlier records and prediction of future geography
    # require different baselines, even when both mention locations.
    if 'observed-onset' in ids and not (set(outputs) & {'region_of_future_event','future_event'} or
            cue('future','next year','in the next','未来','下一期','下年度')):
        matches = [(r,h) for r,h in matches if r['id'] not in ('event-location','first-occurrence')]
    if 'observed-crossing' in ids and facts.get('continuous_mechanism') is not True:
        if not cue('continuous time','continuous model','continuous trajectory','连续时间','连续轨迹'):
            matches = [(r,h) for r,h in matches if r['id'] != 'first-passage']
    if 'siting' in ids and 'spatial_locations' in outputs and 'region_of_future_event' not in outputs:
        # Only remove a generic geographical hint. Explicit requests to
        # predict events are separate from the decision to deploy a resource.
        matches = [(r,h) for r,h in matches if r['id']!='event-location' or h]
    if 'review-selection' in ids and 'preference_order' in outputs:
        matches = [(r,h) for r,h in matches if r['id']!='ranking' or h]
    if 'tracking-change' in ids or 'review-selection' in ids:
        matches.sort(key=lambda x: x[0]['id'] not in {'review-selection','tracking-change'})
    # A timed resource allocation, service simulation and order-preserving
    # schedule are different tasks even if all mention a timetable.
    if 'ordered-departures' in ids and ('occupancy' in ids or 'time_slots' in outputs):
        matches.sort(key=lambda r:r[0]['id']!='ordered-departures')
    if 'operations-rule' in ids and ('service_counterfactual' in outputs or cue(
            'priority line','priority queue','batch service','return window','boarding',
            '分批放行','优先排队','优先队列','回场时段')):
        matches.sort(key=lambda r:r[0]['id']!='operations-rule')
    if 'calendar-action' in ids and (not outputs or 'timed_actions' in outputs):
        matches.sort(key=lambda r:r[0]['id']!='calendar-action')
    if 'local-action' in ids and 'calendar-action' not in ids and (
            not outputs or set(outputs) <= {'successive_actions','local_action_menu','multiple_objectives'}):
        matches.sort(key=lambda r:r[0]['id']!='local-action')
    if 'reservation-limit' in ids and not set(outputs).difference({
            'reservation_limit','uncertain_cost','finite_assignment','service_counterfactual'}):
        matches.sort(key=lambda r:r[0]['id']!='reservation-limit')
    if 'attendance-demand' in ids and not set(outputs).difference({
            'reservation_limit','attendance_distribution','uncertain_cost','finite_assignment','service_counterfactual'}):
        # Replacement seats in a booking problem do not automatically imply
        # an inter-node network flow. Retain an explicit transportation output.
        matches=[(r,h)for r,h in matches if not (
            r['id']=='transport' and h==['运力'] and not cue('中转','运输','航线网络','库存'))]
        matches.sort(key=lambda r:r[0]['id'] not in {'attendance-demand','reservation-limit'})
    if not outputs:
        # Match the actual output first. On an explicit multi-output task
        # preserve the order chosen by the analyst.
        if 'same-ballots' in ids and cue('compare','contrast','alternative','replay','对比','比较','回放','改制'):
            matches.sort(key=lambda r:r[0]['id']!='same-ballots')
        if 'participant-factors' in ids and cue('effect','effects','impact','influence','影响','归因'):
            matches.sort(key=lambda r:r[0]['id']!='participant-factors')
        if 'conditional-choice' in ids and cue('predict','forecast','probability','预测','概率'):
            matches.sort(key=lambda r:r[0]['id']!='conditional-choice')
    preferred = {'observed-onset','observed-crossing','local-stability','population-response'}
    if facts.get('continuous_mechanism') is True:
        preferred.discard('observed-crossing')
    # A generic label should not hide a more specific task. Preserve the
    # user's order between explicit, independent outputs.
    if not outputs or set(outputs) <= {'first_occurrence','spatial_locations','threshold_time',
            'region_of_future_event','continuous_response','regional_differences',
            'observed_onset','reported_threshold_time','population_response',
            'interaction_dynamics','equilibrium_stability'}:
        matches.sort(key=lambda z: z[0]['id'] not in preferred)
    return matches


def task_routes(task, index, cards, upstream=()):
    labels = route_index()['facts']
    facts = facts_for(task, labels)
    request = human_text(task.get('request'))
    deliverable = human_text(task.get('deliverables'))
    acceptance = human_text(task.get('acceptance'))
    kind = task.get('kind')
    if kind not in (None, 'model', 'analysis', 'communication', 'mixed'):
        raise ValueError(f'{task_id(task)} unknown task kind')
    # A short, auditable mathematical restatement is useful for long English
    # narratives. Retain the original request, keep facts strictly separate.
    structure = task.get('structure')
    if structure is not None and not nonblank(structure):
        raise ValueError(f'{task_id(task)} structure must be a nonempty string')
    text = ' '.join((request, deliverable, structure or '')).strip()
    communication = kind in ('communication', 'mixed') or bool(
        COMMUNICATION.search(request) or COMMUNICATION.search(deliverable))
    outputs = task.get('output_types', [])
    available = route_index()['outputs']
    if (not isinstance(outputs, list) or any(not isinstance(s,str) or s not in available for s in outputs)
            or len(outputs) != len(set(outputs))):
        raise ValueError(f'{task_id(task)} output_types must list distinct supported output types')
    # An inconsistent analysis label must not attach an upstream model to
    # a pure memo. Preserve the original kind for the user to resolve.
    writing_review = (kind == 'analysis' and communication and not outputs and
                      (re.search(r'^\s*(?:write|draft|prepare|compose|summarize|总结|撰写|拟写|写一)', request, re.I)
                       or re.search(r'^\s*(?:memo|letter|备忘录|建议书)', request, re.I)))
    original_kind = kind
    if writing_review:
        kind = 'communication'
    physical = {g['route']:g for g in route_index()['gaps']}
    missing_mechanisms = [] if kind == 'communication' else knowledge_gaps(text)
    gaps = list(missing_mechanisms)
    if writing_review:
        gaps.append('文稿与 analysis 标注冲突。若只汇总已有结果，使用 communication。另有计算时拆成独立任务或标为 mixed。')
    if kind == 'communication' and outputs:
        gaps.append('纯文稿任务不据 output_types 新增模型。需要新计算时请单独拆问。')
    for field, value in [('request', request), ('deliverables', deliverable), ('acceptance', acceptance)]:
        if not value:
            gaps.append('缺少 ' + field)
    if 'dependencies' not in task:
        gaps.append('待确认 dependencies，独立任务可写空数组')
    if kind == 'communication':
        matches = []
    else:
        matches = match_routes(text)
        if outputs:
            rules = {r['id']: r for r in route_index()['routes']}
            direct = {r['id']: h for r,h in matches}
            wanted = list(dict.fromkeys(k for label in outputs for k in available[label]))
            # A multistage decision should not become a descriptive ranking
            # or a statistical location forecast because both mention places.
            if ('siting' in direct and 'event-location' in wanted
                    and 'region_of_future_event' not in outputs):
                wanted.remove('event-location')
                wanted.insert(0, 'siting')
            if 'budget-portfolio' in direct and 'finite_assignment' in outputs:
                wanted.insert(0, 'budget-portfolio')
            if 'renewal' in direct and 'stock_trajectory' in outputs:
                wanted.insert(0, 'renewal')
            if 'first-occurrence' in direct and 'future_event' in outputs and 'event-warning' not in direct:
                wanted = ['first-occurrence'] + [k for k in wanted if k != 'event-warning']
            if 'descriptive_evidence' in outputs:
                wanted = [k for k in ('intervention','composition-shift','response-patterns',
                                      'paired-performance') if k in direct] + wanted
            if 'monitoring-measures' in direct and 'preference_order' in outputs:
                wanted.insert(0, 'monitoring-measures')
            if 'ecological-coupling' in direct and 'minimum_units' in outputs and 'capacity-assignment' not in direct:
                wanted = ['ecological-coupling'] + [k for k in wanted if k != 'capacity-assignment']
                gaps.append('先核数量是投入决策还是解释变量。若要估计响应阈值，不应直接做最少设备配置。')
            wanted = list(dict.fromkeys(wanted))
            if 'shortest-negative' in direct and 'shortest' in wanted:
                wanted.remove('shortest')
            matches = [(rules[k], direct.get(k, [])) for k in wanted] + [
                (r,h) for r,h in matches if r['id'] not in wanted]
        matches = specialize(matches, outputs, text, facts, upstream)
    # A domain label can find a reference example, never supply calibration.
    for rule, _ in matches:
        if rule['id'] in physical:
            note = physical[rule['id']]['note']
            if note not in missing_mechanisms:
                missing_mechanisms.append(note)
                gaps.append(note)
    if not kind and communication and matches:
        gaps.append('确认文稿只消费已有结果，还是还需独立计算。可用 kind 标明 communication 或 mixed')
    if kind != 'communication' and facts.get('continuous_mechanism') and not any(
            rule['id'] in ('ode', 'battery', 'discovery', 'thermal', 'balance', 'tracking', 'first-passage')
            for rule, _ in matches):
        matches += match_routes('连续时间')
    if kind not in ('communication', 'analysis') and facts.get('ordered_history') is True and '预测' in text:
        if not any(r['id'] in ('battery', 'forecast', 'seasonal', 'counts', 'event-warning',
                               'classification', 'future-reports', 'composition','first-occurrence',
                               'misclassification','tracking','space-time-spread','conditional-choice') for r, _ in matches):
            matches += match_routes('时间序列')
    if any(r['id'] == 'shortest-negative' for r, _ in matches):
        if facts.get('nonnegative_edges') is True:
            gaps.append('文本涉及负权，结构字段称非负。先核对边表和问题语境')
        elif facts.get('nonnegative_edges') is None:
            gaps.append('核实负权边是否实际存在，Dijkstra 只作前提对照')
    if facts.get('nonnegative_edges') is False and any(rule['id'] == 'shortest' for rule, _ in matches):
        matches = [(r, h) for r, h in matches if r['id'] != 'shortest'] + match_routes('负权边')
    if facts.get('integer_decisions') and not any(rule['id'] == 'integer' for rule, _ in matches) and kind not in ('analysis', 'communication'):
        matches += match_routes('整数决策')
    if kind != 'communication' and 'scenario_probabilities' in facts and (not matches or
            any(contains_phrase(text, s) for s in ('情景', '场景', 'scenario', 'scenarios'))) and not any(
            rule['id'] in ('risk','scenario-comparison','monte-carlo','decision') for rule, _ in matches):
        matches += match_routes('情景比较')
    if kind != 'communication' and ('transfer_calendar' in facts or 'static_flow' in facts) and not any(
            rule['id'] in ('flow', 'transport') for rule, _ in matches):
        matches += match_routes('分期运输')
    if kind == 'communication' or (not kind and communication and matches):
        # No model should be assigned to a communication artifact by accident.
        matches = []
    topics = {rule['id'] for rule, _ in matches}
    local = 'local-action' in topics
    if kind != 'communication' and (kind is not None or not communication):
        if local or 'decision' in topics:
            if facts.get('stage_separable') is True:
                gaps.append('已声明逐期可分。用两步枚举核实行动不影响以后，核是否遗漏累计预算、启停成本或信息变化。')
            elif facts.get('stage_separable') is False:
                gaps.append('逐期可分条件不成立。保留跨期资源、前次动作与末期要求，核对状态转移后再优化。')
            else:
                gaps.append('先改变当前行动，检查下期的资源、信息、可行集和收益。逐期可分才可逐步选优，重复观测本身不要求动态规划。')
        if topics & {'votes','rank-exit','same-ballots'}:
            gaps.append('区分由已知出局结果反演的条件一致性、独立预测和同名单规则回放。没有总量锚点只能给份额。')
        if 'conditional-choice' in topics:
            gaps.append('每个候选集一起封存、评分与留出。不能用当轮结果反演的特征预测当轮答案。')
        if 'participant-factors' in topics:
            gaps.append('在择配和存活选择下只报关联。另做去掉整列因素的跨期比较及反演误差传播。')
        if 'reservation-limit' in topics:
            gaps.append('先按售票时掌握的信息确定统一上限。分别报告净额最大、服务限制、无座概率和平均无座人数，固定成本与边际成本分列。')
        if 'calendar-action' in topics and facts.get('cost_calendar') is not True:
            gaps.append('先核可用报价、成交延迟、持仓结转、休市与费用。预测准确不等于决策增益。')
        if 'calendar-action' in topics and facts.get('nonanticipative_law') is not True:
            gaps.append('给出当时可见的转移机制前，依赖完整未来路径的动态规划仅作收益上界。先与现金及持有策略同日历对照。')
        if 'calendar-action' in topics and facts.get('switching_account') is not True:
            gaps.append('核实是否允许全仓单资产切换、当期不可成交即取消与小数份额。不满足时改用与题目一致的账户递推。')
        if 'ordered-departures' in topics and not (facts.get('ordered_motion') and facts.get('shift_invariant')):
            gaps.append('先证明全程保序、相邻约束充分且延后启动仍可行。只核相邻出发不足以检验途中相遇。')
        if 'geometric-packing' in topics:
            gaps.append('按实际轮廓复算每件的位置和方向。面积或背包只能提供上界，不能单独确认摆得下。')
        if 'frontier-switch' in topics and upstream:
            gaps.append('复用上游可行布局和目标原值，核实两项尺度。已有线性权重时，先求交叉点和并列解。')
        if any('edge_temperature' in x.get('output_types',[]) for x in upstream) and any(
                contains_phrase(text,q) for q in ('uniformity','even distribution','均匀度','温差','离散度')):
            gaps.append('先读取上游全边界热场与弧长权重，对齐中心温升、时点和方向，核等温或旋转特例。已有场只换指标时无需重解。')
        if 'review-selection' in topics:
            if facts.get('review_budget') is not True:
                gaps.append('调查预算待核。按名额列结果，不自设真实预算。')
            if facts.get('comparable_scores') is not True:
                gaps.append('核实分数对应的类别、审核时点与校准。未结案记录不能作负例。')
        if 'tracking-change' in topics and facts.get('comparable_windows') is not True:
            gaps.append('先核对前后两窗相同对象的覆盖、进入退出和缺期。不要把缺记录补为零。')
        if topics & {'observed-onset', 'observed-crossing', 'panel-change'}:
            if facts.get('reporting_scope') is not True:
                gaps.append('核题面、字典与数据的范围差集，按实际覆盖对象列缺期。重复出现的分母只能计一次。')
        if 'observed-onset' in topics:
            gaps.append('最早记录不等于真实起源。标明首期已有、报告延迟和观察窗外的可能性。')
        if topics & {'observed-onset','observed-crossing'} and facts.get('at_risk') is not True:
            gaps.append('建模首达风险前按每期可观测且此前未达的对象建风险集，首期已有记录需另列。')
        if 'observed-crossing' in topics:
            gaps.append('先确认事件阈值、统计期和分母。按期观测的首次超限不可直接插值为连续时刻。')
        if 'local-stability' in topics and facts.get('local_operator') is not True:
            gaps.append('先核时间尺度、平衡点残差和线性化矩阵。临界谱与数值不稳定情况保留未定。')
        if 'classification' in topics and facts.get('labels') is False:
            gaps.append('外部类别标签不可用。可以在训练集内构造带明确定义的代理分档，验证时保留原分界及众数基准。')
        if 'first-occurrence' in topics:
            if any(facts.get(k) is not True for k in ('at_risk', 'supported_history')):
                gaps.append('需核预测前已参加但无事件的风险集。未参加、缺失和历史零值分开。')
        if 'intervention' in topics:
            if any(facts.get(k) is not True for k in ('intervention_timing','identification')):
                gaps.append('干预时间或识别依据不足，不能声称已估计因果贡献。可比较注明假设的条件情景。')
        if 'composition-shift' in topics and facts.get('conserved_total') is not True:
            gaps.append('核对共同预算和分配守恒，重算情景差异前先分开构成变化与规模变化。')
        if 'response-patterns' in topics and facts.get('stable_denominators') is not True:
            gaps.append('核对曝光、观察时长与互动分母，先报告可直接复算的描述量。')
        if 'monitoring-measures' in topics and facts.get('outcome_time') is not True:
            gaps.append('尚未明确要预测的后续结果和记录时点，先按冗余与可解释性比较。')
        if 'event-warning' in topics:
            if facts.get('event_clock') is not True:
                gaps.append('要预测事件，先定义当时可见的预警起点、提前期、去重方式与随访终点。')
        if 'composition' in topics:
            if facts.get('simplex') is not True:
                gaps.append('先核各档是否互斥完备且分母一致。未知或多选占比不能直接归一。')
    # A sensitivity task can refer to a parent without repeating its domain.
    # Reuse direct structural matches only, never import a parent's facts,
    # inferred permissions, lexical suggestions or already rejected methods.
    reused = {r['id']:r['response_parent'] for r,_ in matches if 'response_parent' in r}
    reusing = any(contains_phrase(text, s) for s in (
        'use your model', 'using your model', 'use the model', 'apply the model', 'based on your model',
        '沿用上问', '利用上述模型', '利用你的模型', '使用前述模型', '根据已有模型'))
    if kind == 'analysis' and upstream and (reusing or any(contains_phrase(text, s) for s in SENSITIVITY)):
        known = {rule['id'] for rule, _ in matches}
        rules = {r['id']: r for r in route_index()['routes']}
        for parent in upstream:
            for route in parent['routes']:
                topic = route['topic']
                if topic not in rules:
                    continue
                if topic in known or topic in reused:
                    break
                allowed = {m['card_id'] for m in route['candidates']
                           if m['disposition'] != 'REJECTED' and m['role'] in ('candidate', 'baseline')}
                methods = [m for m in rules[topic]['methods'] if m['card'] in allowed]
                if methods:
                    reused[topic] = parent['task_id']
                    matches.append(({**rules[topic], 'methods': methods}, []))
                    break
    # A sensitivity check may have acquired a local menu from a direct
    # dependency. Recheck its clock with this task's own facts.
    local = any(rule['id']=='local-action' for rule,_ in matches)
    # A task-dependent constraint follows the same card on every hit of this
    # task. Another topic must not turn a rejection into an admissible option.
    extra_conditions = {'event-warning':['event_clock'],'sample-total':['sample_design'],
                        'calendar-action':['ordered_history','cost_calendar'],
                        'shape-design':['physical_domain'],'siting':['network_sites'],
                        'unique-assignment':['feasible_labels'],'partition':['feasible_labels'],
                        'state-budget':['energy_model'],'first-occurrence':['at_risk','supported_history'],
                        'composition-shift':['conserved_total'],
                        'response-patterns':['stable_denominators'],
                        'observed-onset':['reporting_scope','observation_window','ordered_history'],
                        'observed-crossing':['reporting_scope','observation_window','ordered_history'],
                        'review-selection':['review_budget','comparable_scores'],
                        'tracking-change':['ordered_history','comparable_windows']}
    task_requirements = {}
    for rule, _ in matches:
        if rule['id'] in extra_conditions:
            for method in rule['methods']:
                if method.get('role') not in ('contrast', 'relaxation', 'diagnostic'):
                    task_requirements.setdefault(method['card'], set()).update(extra_conditions[rule['id']])
    routes = []
    for rule, triggers in matches:
        options = []
        for method in rule['methods']:
            card = index[method['card']]
            if version_conflict(text, card['id']):
                gaps.append('指定版本与 ' + card['id'] + ' 不同，须另核接口与证据')
                continue
            role = method.get('role', 'candidate')
            if card['id'] == 'opt-lp' and facts.get('integer_decisions') is True:
                role = 'relaxation'
            required = list(method['requires'])
            if card['id'] in ('disc-dp','sim-mdp','opt-stochastic') and (
                    local or rule['id']=='decision' or 'decision' in topics):
                if 'nonanticipative_law' not in required:
                    required.append('nonanticipative_law')
                if local and 'control_history' not in required:
                    required.append('control_history')
                if facts.get('stage_separable') is True:
                    role='support_only'
            if (card['id']=='inverse-share-bounds' and topics & {'rank-exit','same-ballots'}
                    and not (facts.get('additive_score') and facts.get('single_elimination'))):
                role='contrast'
            if ('conditional-choice' in topics and card['id']=='ml-probability-calibration'
                    and rule['id']=='conditional-choice'):
                role='diagnostic'
            if 'calendar-action' in topics and card['id'] in ('disc-dp','sim-mdp','opt-stochastic'):
                if facts.get('nonanticipative_law') is not True:
                    role='support_only'
                elif 'nonanticipative_law' not in required:
                    required.append('nonanticipative_law')
            if 'geometric-packing' in topics and card['id']=='disc-knapsack':
                role='relaxation'
            if 'frontier-switch' in topics and 'weight_intervals' in outputs and card['id']=='eval-topsis':
                role='contrast'
            if 'frontier-switch' in topics and 'weight_intervals' in outputs and rule['id']=='multicriteria' and card['id']=='opt-lp':
                role='support_only'
            if 'ordered-departures' in topics and card['id']=='disc-dp' and rule['id']=='ordered-departures':
                role='support_only'
            if (card['id'] in {'sim-mm1','sim-finite-capacity'} and 'operations-rule' in topics
                    and not (facts.get('markov_queue') and facts.get('single_server'))):
                role='contrast'
            if card['id'] == 'mech-heat-diffusion-cn' and missing_mechanisms:
                role = 'contrast'
            if rule['id'] == 'space-time-spread' and missing_mechanisms:
                role = 'support_only'
            if rule['id'] == 'intervention' and card['id'] != 'inverse-identifiability':
                role = 'diagnostic'
            if rule['id']=='local-stability' and card['id']=='mech-ode-ivp':
                role = 'diagnostic'
            if topics & {'observed-onset','observed-crossing'} and card['id']=='stat-discrete-time-survival':
                required.append('at_risk')
            if rule['id'] == 'monitoring-measures' and card['id']=='stat-elasticnet':
                required.append('outcome_time')
            if rule['id']=='composition' and card['id']=='stat-ridge':
                required.append('simplex')
            if rule['id']=='first-occurrence' and role=='diagnostic':
                required.extend(('at_risk','supported_history'))
            if ('intervention' in topics and
                    card['id'] in ('stat-panel-fixed-effects','stat-mixed-effects','stat-ols','stat-correlation')
                    and not (facts.get('intervention_timing') and facts.get('identification'))):
                role = 'diagnostic'
            if card['id'] == 'disc-time-expanded-flow' and (
                    facts.get('integer_decisions') is True or facts.get('divisible_flow') is False):
                role = 'integer_dispatch'
                required = ['transfer_calendar', 'trip_rules', 'linearizable']
            if role == 'relaxation':
                required = [key for key in required if key != 'continuous_only']
            if role not in ('contrast', 'relaxation', 'diagnostic'):
                required.extend(sorted(task_requirements.get(card['id'],set()).difference(required)))
            options.append(route_card(card, required, facts, role, labels))
        baseline, check = rule['baseline'], rule['check']
        if rule['id'] in ('risk', 'scenario-comparison', 'monte-carlo'):
            if facts.get('scenario_probabilities') is not True:
                baseline = '保持同一事前决策，逐情景列可行性、损失及最坏情景，暂不计算概率加权量。'
                check = '核情景来源、发生时点、持续期及补救权限。先重算一组联合不利情景的硬约束。'
                if facts.get('scenario_probabilities') is None:
                    check += '另核联合概率是否有依据。'
        if rule['id'] == 'decision' and facts.get('scenario_probabilities') is not True:
            baseline = '给出确定性的一步状态更新、可选动作与终止条件，再比较事前固定的动作和合法反馈。'
            check = '核转移顺序、状态信息和可达范围。无概率时先做确定性或逐情景检查，不求期望价值。'
        if rule['id']=='local-action' and facts.get('stage_separable') is False:
            baseline = '保存当前状态和可行转移，用短时域完整搜索比较固定规则与反馈。逐行最大值仅在放松约束后作为界。'
        if rule['id'] == 'seasonal' and facts.get('complete_season') is not True:
            baseline = '先检查可知历史，有可用历史时用最后已知值。完整周期未确认前不报季节结果。'
        if rule['id'] in ('forecast', 'seasonal', 'availability') and facts.get('ordered_history') is False:
            baseline = '无法还原有序历史，先核可重建的截面和观测单位。'
            check = '查发布日历和历史版本。缺少可还原信息集时保留条件情景。'
        if rule['id'] in ('table', 'classification', 'regression', 'support-vector','misclassification') and facts.get('labels') is False:
            baseline = '先列无标签时能回答的描述量，监督模型缺少训练依据。'
            check = '核实标签定义与独立取得方式，不能以聚类编号替代真实标签。'
        if rule['id'] == 'votes' and (facts.get('single_elimination') is False or facts.get('additive_score') is False):
            baseline = '按实际名次、并列、多淘汰或救援规则构造可行分配，先核一个手算反例。'
        if rule['id'] == 'transport' and (facts.get('divisible_flow') is False
                                          or facts.get('integer_decisions') is True):
            baseline = '按时空节点连接各段，在每段绑定整数车次和载荷，先给满足停运与库存限制的排程。'
            check = '手算一次跨停运期中转，逐期核对整数车次、出发、到货、留存及节点关闭范围。'
        parent = reused.get(rule['id'])
        if rule.get('response_parent'):
            baseline = '核对上游 ' + parent + ' 采用的群体与资源定义。' + baseline
        elif parent:
            if reusing:
                baseline = '先核上游 ' + parent + ' 实际采用的模型、输入单位和拟合范围，按新的目标或期限复算。'
                check = '核查新期限、对象和信息时点是否超出上游证据，另做边界情景并标明外推。'
            else:
                baseline = '核实上游 ' + parent + ' 实际采用的方程或规则，只改变本问指定条件。有决策时分别列固定策略与重新选优的结果。'
                check = '核对上游模型、量纲和可操作时点。再核一组同时不利的变化，报告最小约束余量或响应变化。'
        declared = [name for name in outputs if rule['id'] in available[name]]
        routes.append(dict(topic=rule['id'], patterns=rule['pattern_ids'], matched=triggers,
                           output_types=declared, upstream_task=parent,
                           baseline=baseline, candidates=options,
                           first_check=check, fallback=rule['fallback']))
    if kind != 'communication' and (kind is not None or not communication):
        mentions = named_cards(cards, text)
        listed = {c['card_id'] for r in routes for c in r['candidates']}
        additional = []
        for cid in mentions:
            if cid in listed:
                continue
            prereqs = set()
            for rule in route_index()['routes']:
                for method in rule['methods']:
                    if method['card'] == cid and method.get('role') not in ('contrast', 'relaxation'):
                        prereqs.update(method['requires'])
            if cid in ('ml-lstm', 'ml-rnn', 'ml-narx'):
                prereqs.update(['ordered_history', 'labels'])
            if cid in ('ml-xgboost', 'ml-lightgbm', 'ml-gradient-boosting', 'ml-knn'):
                prereqs.add('labels')
            if cid == 'opt-lp' and facts.get('integer_decisions') is True:
                prereqs.discard('continuous_only')
            role = 'relaxation' if cid == 'opt-lp' and facts.get('integer_decisions') else 'mentioned'
            additional.append(route_card(index[cid], sorted(prereqs), facts, role, labels))
        if additional:
            routes.append(dict(topic='mentioned', patterns=[], matched=[mentions[c['card_id']] for c in additional],
                               baseline=None, candidates=additional,
                               first_check='对照题面确认该方法是指定、对照还是禁用。读取完整卡，核查适用条件。',
                               fallback='指定版本无法使用时说明缺口，未经授权不得替换。'))
        for cid in ('ts-chronos3', 'ml-tabpfn4'):
            if version_conflict(text, cid) and not any(cid in gap for gap in gaps):
                gaps.append('指定版本与 ' + cid + ' 不同，须另核接口与证据')
    else:
        mentions = {}
    if not routes and not communication and text and not missing_mechanisms:
        found = search(cards, request, limit=3) if request else []
        if found:
            routes.append(dict(topic='lexical', patterns=[], matched=[], baseline=None,
                               candidates=[route_card(c, [], facts, 'lookup_only', labels) for c in found],
                               first_check='核对卡片公式、输入和失败边界，关键词仅供查找。', fallback=None))
        if kind != 'analysis' or found:
            gaps.append('需人工核对输出对象与输入条件，当前未匹配到结构化路线')
        else:
            gaps.append('未匹配到模型路线，按本分析任务的实际验收要求核对，纯定性任务无需增加模型')
    limited = [r for r in routes if r['topic'] in physical]
    diagnostics = [dict(topic=r['topic'], **item) for r in limited for item in r['candidates']]
    adequate = {item['topic'] for item in diagnostics if item['disposition']=='REVIEW'}
    # A physical topic is withheld when its conditions are unknown. The full
    # question can still need other mechanisms even if one kernel applies.
    requested = {k for k,g in physical.items() if g['note'] in missing_mechanisms}
    compare = comparison_order(routes, bool(missing_mechanisms))
    if requested and requested <= adequate:
        compare = comparison_order(limited)
        gaps = [g for g in gaps if g not in missing_mechanisms]
        missing_mechanisms = []
        gaps.append('已确认的条件仅覆盖所列物理子问题。检查完整任务还需要的测量、标定与决策。')
    if missing_mechanisms and kind=='analysis' and dependencies(task) and not compare:
        # A missing constitutive law blocks a numerical answer. A downstream
        # recurrence can still be derived conditionally on the law or input.
        propagation = [r for r in routes if r['topic']=='cumulative-loss']
        if propagation:
            gaps.append('可先做有条件的逐段递推。上游物理量未核实前只给符号关系，不能报告实测阈值。')
            for route in propagation:
                for method in route['candidates']:
                    if facts.get('transfer_law') is False:
                        method['failed'].append(labels['transfer_law'])
                        method['disposition']='REJECTED'
                    elif facts.get('transfer_law') is None:
                        method['missing'].append(labels['transfer_law'])
                        if method['disposition'] != 'REJECTED':
                            method['disposition']='CONDITIONAL'
            compare = comparison_order(propagation)
    if 'intervention' in topics and not (facts.get('identification') and facts.get('intervention_timing')):
        # Lack of attribution cannot preclude a conditional decision model.
        # Retain independent planning/constraint tasks and their own gates.
        compare = [r for r in compare if r['card_id']=='inverse-identifiability' or
                   index[r['card_id']]['family'] in ('optimization','discrete','control','mechanisms')]
    if 'classification' in topics and facts.get('labels') is False:
        compare = [r for r in compare if r['topic']!='association']
    incompatible = (facts.get('reporting_scope') is False and
                    topics & {'panel-change','observed-onset','observed-crossing','space-time-spread'})
    unknown_periods = (facts.get('observation_window') is False and
                       topics & {'observed-onset','observed-crossing'})
    if incompatible or unknown_periods:
        gaps.append('覆盖范围或报告窗口冲突。先给分地区描述，暂缓联合推断。')
        compare = []
    if 'observed-onset' in topics:
        # A spread map alone cannot locate a source prior to observation.
        compare = [r for r in compare if r['topic']!='space-time-spread'
                   or 'spatial_evolution' in outputs]
    if 'local-stability' in topics:
        # Keep diagnostics and model construction in the detailed list.
        # Promote them only for a separately declared output.
        keep_topics = {k for label in outputs for k in available[label]}
        compare = [r for r in compare if r['topic']=='local-stability' or r['topic'] in keep_topics]
    if 'review-selection' in topics and not set(outputs).difference({'preference_order','review_priority'}):
        compare = [r for r in compare if r['topic']=='review-selection']
    if 'tracking-change' in topics and not set(outputs).difference(
            {'within_unit_trend','monitoring_measures','descriptive_evidence'}):
        compare = [r for r in compare if r['topic']=='tracking-change']
    if routes and not compare and not gaps and kind in ('model', 'mixed'):
        gaps.append('没有通过前提筛选的主候选，先核输出定义、所缺资料和可验证的基准。')
    return {'task_id': task_id(task), 'kind': original_kind or ('communication_review' if communication else 'unspecified'),
            'comparison_order':compare, 'knowledge_gaps':missing_mechanisms,
            'physical_baselines':diagnostics,
            'structure': structure, 'output_types':outputs,
            'request': task.get('request'), 'deliverables': task.get('deliverables'),
            'acceptance': task.get('acceptance'), 'source_anchor': task.get('source_anchor'),
            'dependencies': task.get('dependencies', []), 'declared_facts': task.get('method_facts', {}),
            'communication_output': communication, 'mentions': mentions, 'routes': routes, 'gaps': gaps}


def review_project(root):
    """Consume the existing project, retaining unknowns and localizing affected tasks."""
    root = Path(root).expanduser().resolve(strict=True)

    def local(name):
        if not nonblank(name) or Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError('Project-relative input required')
        path = (root/name).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Input leaves the selected project')
        return path

    context, context_hash = read_data(local('context.json'))
    if (not isinstance(context, dict) or context.get('contest') != 'MCM'
            or 'problem' not in context
            or context.get('problem') not in ('A', 'B', 'C', None)
            or context.get('mode') not in ('practice', 'live', 'reproduce')
            or 'year' not in context
            or not ((context['mode'] == 'practice' and context['year'] is None)
                    or (type(context['year']) is int and 1985 <= context['year'] <= 9999))):
        raise ValueError('Expected MCM A-C context with year and mode')
    problem, fingerprint = read_data(local('contracts/problem.json'))
    if (not isinstance(problem, dict) or type(problem.get('schema_version')) is not int
            or problem['schema_version'] != 1 or problem.get('status') not in ('DRAFT', 'FROZEN', 'STALE')
            or not isinstance(problem.get('tasks'), list)):
        raise ValueError('Invalid problem contract')
    if not isinstance(problem.get('unresolved', []), list):
        raise ValueError('Problem unresolved must be a list')
    warnings = []
    if context['year'] is None:
        warnings.append('未指定年份的练习，年度规则待核实')
    if not problem['tasks']:
        warnings.append('尚无题面任务，先按可验收交付拆题')
    if problem['status'] != 'FROZEN':
        warnings.append('问题合同尚未冻结或已失效，只作候选分析')
    elif not nonblank(problem.get('freeze_id')):
        warnings.append('问题声明已冻结但缺少 freeze_id')
    if context.get('problem') is None:
        warnings.append('题号尚未选定')
    files = problem.get('statement_files', [])
    if not isinstance(files, list):
        raise ValueError('statement_files must be a list')
    if not files:
        warnings.append('未登记题面副本，保留题面位置与来源核验缺口')
    for row in files:
        if not isinstance(row, dict):
            raise ValueError('Invalid statement file entry')
        p = local(row.get('path'))
        if p.is_file():
            with p.open('rb') as stream:
                valid_file = hashlib.file_digest(stream, 'sha256').hexdigest() == row.get('sha256')
        else:
            valid_file = False
        if not valid_file:
            warnings.append('题面或附件缺失或已变化，复核影响范围后再使用旧合同 ' + row['path'])
    tasks = {}
    for item in problem['tasks']:
        key = task_id(item)
        if key in tasks:
            raise ValueError('Duplicate task id: ' + key)
        tasks[key] = item
    graph, ancestors, groups = dependency_plan(tasks)
    coupled = {n for block in groups for n in block}
    catalog, catalog_hash = read_data(LIBRARY / 'assets/catalog.json')
    cards = catalog['cards']
    validate_cards(cards)
    index = {c['id']: c for c in cards}
    direct = {key: task_routes(t, index, cards) for key, t in tasks.items()}
    output = []
    for key, task in tasks.items():
        parents = [direct[n] for n in graph[key] if n not in coupled and
                   direct[n]['kind'] in ('model', 'mixed') and not direct[n]['communication_output']]
        output.append(task_routes(task, index, cards, parents) if parents and key not in coupled
                      and task.get('kind') == 'analysis' else direct[key])
    for row in output:
        key = row['task_id']
        row['depends_on'] = graph[key]
        row['affected_if_changed'] = [k for k in tasks if k != key and key in ancestors[k]]
        if key in coupled:
            row['gaps'].append('检测到耦合或循环，明确共同求解或反馈时序后再安排顺序')
    model_path = local('contracts/model.json')
    model_info = None
    if model_path.exists():
        model, model_hash = read_data(model_path)
        if not isinstance(model, dict) or not isinstance(model.get('models'), list):
            raise ValueError('Invalid model contract')
        linked = model.get('problem_sha256') == fingerprint
        mapped = []
        for entry in model['models']:
            if not isinstance(entry, dict):
                raise ValueError('Model entry must be an object')
            key = entry.get('task_id')
            if not nonblank(key) or key not in tasks:
                warnings.append('现有模型缺少有效的任务 ID，需核对任务映射')
            else:
                mapped.append(key)
        if model.get('status') == 'FROZEN':
            if not linked:
                warnings.append('模型绑定的问题合同已变化，不能复用旧冻结结论')
            for row in output:
                if row['kind'] in ('model', 'mixed') and row['task_id'] not in mapped:
                    row['gaps'].append('冻结模型缺少此任务的明确映射')
        model_info = dict(status=model.get('status'), sha256=model_hash,
                          matches_problem_sha256=linked, declared_task_ids=mapped)
    return {'status':'NEEDS_REVIEW' if warnings or groups or problem.get('unresolved')
            or any(row['gaps'] for row in output) else 'CANDIDATES_ONLY',
            'scope':SCOPE, 'contest':'MCM', 'year':context['year'], 'problem':context.get('problem'),
            'context_sha256':context_hash, 'problem_sha256':fingerprint, 'catalog_sha256':catalog_hash,
            'task_routes_sha256':hashlib.sha256((LIBRARY/'assets/task-routes.json').read_bytes()).hexdigest(),
            'model':model_info, 'coupled_tasks':groups, 'unresolved':problem.get('unresolved',[]),
            'warnings':warnings, 'tasks':output}


def brief(report):
    """A compact human view, never a substitute for the underlying task file."""
    lines = ['# MCM 逐问选模简报', '', '本次只筛选路线，采用前核题面、输入与验证依据。',
             '', '问题合同 SHA-256 为 ' + report['problem_sha256'], '']
    for warning in report['warnings']:
        lines.append('- ' + warning)
    for unknown in report['unresolved']:
        lines.append('- 待核 ' + (human_text(unknown) or json.dumps(unknown, ensure_ascii=False)))
    for row in report['tasks']:
        lines.extend(['', '## ' + row['task_id'] + '　' + human_text(row['request']), ''])
        lines.append('交付 ' + (human_text(row['deliverables']) or '待确认'))
        lines.append('验收 ' + (human_text(row['acceptance']) or '待确认'))
        if row.get('structure'):
            lines.append('数学重述（需对照原文） ' + row['structure'])
        if row.get('output_types'):
            lines.append('待交付的量 ' + '、'.join(row['output_types']))
        if row['depends_on']:
            lines.append('依赖 ' + '、'.join(row['depends_on']))
        if row['affected_if_changed']:
            lines.append('变化后复核 ' + '、'.join(row['affected_if_changed']))
        if row['communication_output']:
            lines.append('单列受众、篇幅、结论依据及行动建议。')
        lines.extend('- ' + issue for issue in row['gaps'])
        if row['physical_baselines']:
            lines.append('下列物理计算限于给定条件。逐项核实后才能用于结果。')
            for m in row['physical_baselines']:
                state = {'CONDITIONAL':'待核','REJECTED':'已排除','REVIEW':'可检验局部关系'}[m['disposition']]
                lines.append('- ' + m['card_id'] + '　' + m['name'] + '（' + state + '）')
        if row['mentions']:
            lines.append('题面提及 ' + '、'.join(row['mentions']) + '，需核指定、对照或禁用语境。')
        if row['comparison_order']:
            options = [m['name'] + ('（待核）' if m['disposition']=='CONDITIONAL' else '')
                       for m in row['comparison_order'][:3]]
            lines.append('可先比较 ' + '、'.join(options) + '。前提和对照见下文。')
        seen = set()
        for route in row['routes']:
            lines.append('')
            if route['baseline']:
                lines.append('**基准建议**  ' + route['baseline'])
            grouped = {}
            for method in route['candidates']:
                key = (method['card_id'],method['role'],method['disposition'])
                if key in seen:
                    continue
                seen.add(key)
                issue = method['failed'] or method['missing']
                status = {'REJECTED':'排除', 'CONDITIONAL':'待核', 'REVIEW':'可比较'}[method['disposition']]
                role = {'candidate':'候选', 'support_only':'仅辅助', 'baseline':'基准',
                        'integer_dispatch':'整数车次', 'contrast':'反例对照', 'relaxation':'仅作松弛界',
                        'mentioned':'原文提及', 'lookup_only':'仅供检索',
                        'diagnostic':'诊断'}[method['role']]
                message = ('未满足 ' if method['failed'] else '待确认 ') + '、'.join(issue) if issue else ''
                grouped.setdefault((status, role, message), []).append(method['name'])
            if grouped:
                lines.append('')
            for (status, role, message), names in grouped.items():
                lines.append('- ' + status + ' · ' + role + '　' + '、'.join(names)
                             + ('。' + message if message else ''))
            lines.extend(['', '**首检**  ' + route['first_check']])
            if route['fallback']:
                lines.append('**回退**  ' + route['fallback'])
    return '\n'.join(line + ('  ' if line and not line.startswith(('#', '-')) else '')
                      for line in lines).rstrip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--root', type=Path, help='Project containing context.json and contracts/problem.json')
    group.add_argument('--facts', action='store_true', help='List optional tri-state facts')
    group.add_argument('--outputs', action='store_true', help='List optional output types and topic baselines')
    parser.add_argument('--brief', action='store_true', help='Print a Chinese Markdown brief for --root')
    args = parser.parse_args()
    if args.brief and (args.facts or args.outputs):
        parser.error('--brief requires --root')
    try:
        if args.outputs:
            data = route_index()
            rules = {r['id']: r for r in data['routes']}
            value = {k: [dict(topic=t,baseline=rules[t]['baseline']) for t in topics]
                     for k, topics in data['outputs'].items()}
        else:
            value = route_index()['facts'] if args.facts else review_project(args.root)
        print(brief(value) if args.brief else json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (ValueError, KeyError, OSError, TypeError, RecursionError, RuntimeError) as exc:
        print(json.dumps(dict(status='ERROR', error=str(exc)), ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
