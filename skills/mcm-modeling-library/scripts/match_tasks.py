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

from task_scope import banned_cards, coverage, history_only, inventory, split_notes, writing, writing_only
from evidence_review import review_evidence, relation_checks, conditional_projection, fixed_work_checks
from target_mode import target_mode
from math_evidence import match_basis, RULE_DIGEST, EXTRA, VETO, operation_denials, target_conflicts
from method_contrasts import shortlist_checks

from query_models import (copy_scope, contains_phrase, forward_numeric, intent_signals, knowledge_gaps, match_routes, named_cards, narrow_context, pinned, reject_constant, route_index, search,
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
SHARED_KERNELS = {
    'contact-envelope':'mech-contact-envelope',
    'sphere-coverage':'opt-sphere-cover',
    'corridor-stream':'sim-corridor-flow',
}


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


def _requested_order(order, request, outputs, topics, gaps):
    """Disambiguate distinct observed or simulated objects, without adding a model."""
    def prefer(ids, explanation):
        live = {item['card_id'] for item in order}
        if live.intersection(ids):
            original = order[0]['card_id']
            order.sort(key=lambda x: x['card_id'] not in ids)
            if order[0]['card_id'] != original:
                gaps.append(explanation)
    def ask(pat):
        return re.search(pat,request,re.I)
    if ('quadratic-activation' in topics and not set(outputs)-{'quadratic_activation_plan'}
            and not ask(r"ignore|relaxation|only continuous|compare|comparison|alternative|not use|禁止|仅作|比较|忽略|松弛")):
        prefer({'opt-miqp'}, '题面要求整数二次规划。核查开关、二次目标和仿射约束，线性整数规划另需等价变换。')
    if ('ordered-departures' in topics and 'occupancy' in topics
            and not set(outputs)-{'time_slots','operating_performance','maximum_units'}
            and ask(r"varying (?:duration|length)|different speeds?|different durations?|variable duration|"
                    r"不同(?:工期|时长|速度|停留)|时长不同|速度不同") and
            ask(r"same (?:site|resource|place|location|unit|slot) at the same time|cannot share|"
                r"simultaneous occupancy|互斥|不能同时|同一.{0,8}同一|不得共用|同地同时")):
        prefer({'opt-milp'}, '先建全程资源和时段的互斥约束。若速度或持续时间不同，须先证明顺序保持，才可只验相邻间隔。')
    if ('traffic' in topics and 'corridor-stream' not in topics
            and not set(outputs)-{'operating_performance','strategy_comparison','service_counterfactual'}
            and ask(r"pass(?:ing)? (?:another|a |other)|overtak|lane.change|change lanes|超车|换道")
            and ask(r"(?:return|move|lane|follow|manoeuvre|maneuver)|返回|驶回|跟驰|车道")
            and not ask(r"arrival log|event times|replay|逐事件|事件日志|回放")):
        prefer({'sim-agent','sim-cellular'},'逐车规则需要表示车辆所在位置及相邻关系。输入到达日志的事件重放另作对照。')
    if ('space-time-spread' in topics and 'population' in topics and
            not set(outputs)-{'spatial_evolution','location_trajectory'} and
            ask(r"locations?|where|spatial distribution|何处|位置|分布区域|最可能地点") and
            ask(r"move|migrat|relocat|shift|迁移|移动|转移|位移") and
            not ask(r"track(?:ed|ing)|noisy|sensor|posterior|已观测轨迹|跟踪|滤波")):
        prefer({'sim-cellular','sim-agent'},'需要报告空间位置。先选择有显式空间状态的过程，再检查迁移核与无迁移基线。')
    if ('space-time-spread' in topics and 'panel-change' in topics
            and not set(outputs)-{'count_rate','spatial_evolution','within_unit_trend'}
            and ask(r"reports?|reported|recorded|registered|报告|记录|登记")
            and ask(r"over time|yearly|per year|each year|逐年|跨年|各年|随时间")
            and not ask(r"simulate|transition rule|migration rate|反事实|相邻扩散律|模拟")):
        prefer({'stat-poisson','stat-panel-fixed-effects','stat-negative-binomial'},
               '观测记录的地区变化先核报告范围、暴露量和过度离散。模拟扩散需要另有状态转移依据。')
    if ('search-update' in topics and not outputs and
            ask(r"missing|lost|unknown (?:location|position)|unlocated|失联|失踪|下落不明|位置未知") and
            ask(r"detect|signals?|sensors?|measurements?|检测|信号|传感器|漏检") and
            not ask(r"single deterministic|known path|certain detection|确定性路径|一定检出")):
        prefer({'ml-bayesian-network','sim-mdp'},'对象位置未知。先构造位置先验及漏检似然，再用更新后的分布评价搜索动作。')
    if ('response-patterns' in topics and 'association' in topics and
            not set(outputs)-{'descriptive_evidence','dependence_test'} and
            ask(r"relationships?|association|co.variation|links between|关系|关联|相关性") and
            not ask(r"null hypothesis|random counterpart|permutation test|mechanism identif|零假设|原假设|置换检验|因果识别")):
        prefer({'stat-correlation','stat-logit'},'先报告同一分母下的关系大小和方向。随机性检验及识别假设另列。')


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
    if facts.get('free_impact') and facts.get('pivot_impact'):
        raise ValueError('Separate free and fixed-axis impacts into distinct tasks')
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
    if (not outputs and not upstream and not facts.get('integer_decisions') and
            re.search(r"\b(?:only (?:solve|calculate|compute|find|give) (?:the )?continuous relaxation|"
                      r"continuous relaxation only)\b|仅求连续松弛|只求连续松弛",text,re.I)
            and re.search(r"\b(?:MIQP|quadratic (?:cost|objective|penalty))\b|整数二次规划|二次费用|二次目标",text,re.I)):
        if 'quadratic-penalty' not in ids:
            matches.append((rules['quadratic-penalty'], []))
            ids.add('quadratic-penalty')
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


def applied_context(matches, request, text, outputs, facts, parents):
    """Read the requested quantity before ranking incidental topics.

    Resolve a reference to a prior table, metric or threshold only with
    explicit dependencies. Recheck every condition in the new problem.
    """
    rules={r['id']:r for r in route_index()['routes']}
    topics={r['id'] for r,_ in matches}
    notes=[]
    def emphasis(topic):
        matches.sort(key=lambda x:x[0]['id']!=topic)
    def cue(*terms):
        return any(contains_phrase(text,s) for s in terms)
    def approved(topic):
        return [p for p in parents if any(
            a['topic']==topic or a['card_id']==SHARED_KERNELS.get(topic)
            for a in p['comparison_order'])]
    # A short downstream example consumes a quantity, not a mention of a
    # method name. Only carry the parent's non-rejected kernel into the
    # same physical decision; do not inherit a positive factual assertion.
    earlier=approved('route-work')
    if earlier and 'route-work' not in topics and cue(
            'table','lookup','thresholds','curve','前表','查表','阈值','上表','临界值') and cue(
            'course','time trial','route','configuration','segment','wheel','trip','race','赛道','车轮','行程','路线','路段','轮组'):
        live={c['card_id']for p in earlier for c in p['comparison_order']if c['topic']=='route-work'}
        if 'mech-route-work'in live:
            rule=rules['route-work']
            matches.insert(0,({**rule,'methods':[c for c in rule['methods'] if c['card']in live],
                               'context_parent':earlier[0]['task_id']},[]))
            topics.add('route-work')
            notes.append('本问应用或质疑上游查表方案。把同一张表用于两个分段组合相反的实例，记录会推翻局部结论的全程指标。')
    if 'route-work'in topics:
        emphasis('route-work')
        if cue('拖行','拖曳','towing','tow-tank','匀速拖动'):
            notes.append('按题定阻力与距离逐段求功。若各自恒速且排除过渡，直接加总 F(v)×距离，不能拼成连续加速轨迹或借用空气阻力参数。')
        else:
            notes.append('按同一地速轨迹查净功和峰值。决定行程用时另按同功率求速度。若仅有风速大小，必须检查风向、视风偏航与失效域。')
    if 'receiving-capacity'in topics:
        emphasis('receiving-capacity')
        notes.append('先定各路到达、下游接收、等待空间和旁路，再比较同一批需求的末位离开、整体完成和未完成量。至少改变一次共用入口假设。')
    if ('share-accounting'in topics and 'traffic'in topics and not facts.get('denominator_pair') and
            not set(outputs)&{'aggregate_share','share_change'} and
            cue('share of','调整占比','占比变化的影响','改变占比','比例变化的影响')):
        matches=[(r,h)for r,h in matches if r['id']!='share-accounting']
        topics.discard('share-accounting')
    if 'share-accounting'in topics:
        if not cue('rank','ranking','best','most effective','排名','优先级','最佳','最优'):
            emphasis('share-accounting')
        notes.append('单期画像先出分子、总量、单位和分母。只有两期同口径时才分解变化。跨版本重述历史基期，不能把修订差额算成增长。')
    # A profile can use shares but need not seek their decomposition.
    # Respect an explicit action contract and an explicit denominator task.
    if (not outputs and 'profiles' in topics and 'share-accounting' in topics and
            cue('profile','profiles','画像','特征剖面') and not cue(
                'decompose','decomposition','contribution','weight changes','within groups',
                '分解','分摊','贡献','权重变化','组内','份额变化')):
        if 'panel-change' in topics and cue('evolved','over time','longitudinal','历年','演变','随时间'):
            emphasis('panel-change')
            notes.append('先跟踪同一对象的共同时间窗，核分母与单位，再比较多元画像和分组贡献。')
        else:
            emphasis('profiles')
            notes.append('先列同口径多指标并核样本量。对象少或指标重合时保留原表，不强行降维。')
    if (not set(outputs)-{'minimum_units','between_group_effects'} and 'ecological-coupling' in topics
            and re.search(r"how many|minimum (?:number|size)|多少|最少", request,re.I)
            and re.search(r"(?:number of|different|variety of|mix of)\s+(?:species|types|resources)|"
                          r"物种数|种类数|多少种|几种|几个类型",request,re.I)
            and re.search(r"benefit|improvement|advantage|response|受益|收益|改善|提高",request,re.I)):
        if 'group-effects' not in topics:
            matches.append((rules['group-effects'],[]))
            topics.add('group-effects')
        emphasis('group-effects')
        notes.append('数量不是组成。对每个数量取多种组成和相同环境重复，先核是否有可比较观测，再作分组估计。'
                     '没有可识别数据时只给机理情景的首次满足条件，不能声称存在普适阈值。')
    # A kernel taken from the *immediate* parent is just a proposal.
    # Check the new child's conditions, not the parent's accepted facts.
    context_link = {
        'contact-envelope': r"layers?|boxes|contact area|array|crush|peak force|mass|height|resistance law|"
                            r"接触|层数|堆放|排列|阵列|净功|峰力|压缩|落差|单元|边长",
        'sphere-coverage': r"placement|radius|radii|coverage|efficien|search algorithm|solve it|"
                           r"算法|复杂度|装填|覆盖率|半径|坐标|球心",
        'corridor-stream': r"lanes?|traffic|equilibri|bottleneck|tipping|"
                           r"dedicat|other policy|capacity|车道|交通流|排队|协作|拥堵|通行能力|分组延误",
    }
    possible = [(k,approved(k)) for k,pattern in context_link.items()
                if k not in topics and approved(k) and re.search(pattern,text,re.I)]
    if not outputs and len(possible)==1 and not topics.intersection(
            {'review-selection','staggered-adoption','intervention','tracking-change'}):
        topic,suppliers=possible[0]
        rule=rules[topic]
        if not any(facts.get(v) is False for c in rule['methods'] for v in c['requires']):
            matches.insert(0,({**rule,'context_parent':suppliers[0]['task_id']},[]))
            topics.add(topic)
            notes.append('上游只提供候选关系。按本问重新核对适用范围、量纲、约束和证据，另做一次会改变答案的检查。')
    if not outputs:
        direct = topics & {'integer-label-span','storage-routing','held-probabilities',
                           'response-calibration','panel-paths'}
        if len(direct) == 1:
            selected = next(iter(direct))
            if (selected == 'integer-label-span' and 'capacity-assignment' in topics
                    and re.search(r'\b(?:fewest|minimum number of|how many)\b.{0,50}'
                                  r'\b(?:sites?|units?|towers?|stations?|repeaters?|devices?|facilities)\b|'
                                  r'(?:最少|至少|多少).{0,12}(?:站点|中继|设备|台|站|座)',request,re.I)
                    and not re.search(r'\b(?:minimum span|minimum bandwidth)\b|最小跨度|最小带宽',request,re.I)):
                emphasis('capacity-assignment')
                notes.append('求投入设备的数量时，间隔只约束配号。另查容量、覆盖和可行配置，不能按频段宽度推定设备数。')
            else:
                emphasis(selected)
            notes.append(rules[selected]['check'])
    if 'delivery-network'in topics:
        emphasis('delivery-network')
        notes.append('总余量足够仍需核通道与目的地缺口。列出最紧接收集合和一项限运反例，区分发出与交付。')
    if not outputs and 'contact-envelope' not in topics and re.search(
            r"absorb|compress|cushion|crush|net work|吸能|缓冲|压缩|净功",text,re.I) and re.search(
            r"peak force|load|force (?:limit|profile|envelope)|力包络|峰力|载荷|载重",text,re.I) and re.search(
            r"boxes|layers?|packaging|cells|stroke|箱|包装|层数|行程",text,re.I):
        matches.insert(0,(rules['contact-envelope'],[]))
        topics.add('contact-envelope')
        notes.append('冲击吸能与布局相互制约。先画高度基准，核对功下界、峰力上界与落区。')
    if 'normal-impact'in topics:
        if pinned(text) or facts.get('pivot_impact'):
            notes.append('靶体绕固定轴转动，支承可以提供冲量。以支点取矩，使用轴惯量及接触点速度，不加自由平动项。若另有支承力矩须换模型。')
        else:
            notes.append('区分自由刚体和固定转轴。只求冲后状态时先列冲量和接触点的法向恢复关系，不假设接触时长。')
    if 'connected-water' in topics:
        notes.append('先核地面等于水位时是否可穿过。若允许用 include_equal=True，零深度格能连通另一片低地。面积和有正水深的格数分开报。')
    if 'goal-setting'in topics:
        emphasis('goal-setting')
        notes.append('预测提供基线，目标需说明约束、缺口、受益人和执行代价。跨期保证须检验交付能力和失败时的补救。')
    if 'hourly-paths'in topics:
        emphasis('hourly-paths')
        notes.append('小时任务比较日重复、周重复与同星期时刻中位数，按星期几拆开。只在周一验证不能代表一周。')
    if ('forecast'in topics and (forward_numeric(request) or 'numerical_forecast' in outputs) and not topics & {
            'hourly-paths','population','population-response','ecological-coupling',
            'tracking','classification','conditional-choice','event-warning'} and not history_only(request)
            and (not outputs or outputs[0]=='numerical_forecast')):
        emphasis('forecast')
        notes.append('这是面向未来的数值任务。逐个年份核起点、可见历史与提前期。排序、降维、相关和面板拟合均不能代替未来留出。')
    if ('numerical_forecast' in outputs and 'share-accounting' in topics and
            not set(outputs).difference({'numerical_forecast','uncertainty_band'})):
        notes.append('比例是待预测的量。先列末值与同跨度回放，数量和占比须分别评分。分母分解只能核算已知路径。')
    if 'forecast'in topics and 'goal-setting'in topics and forward_numeric(request):
        notes.append('将未来预测与目标设定拆成独立交付，预测变动应重新核算目标可行性。')
    if cue('measures of performance','performance measures','绩效指标','评价方案的指标')and (
            cue('compare strategies','compare policies','比较策略','比较方案') or approved('receiving-capacity')):
        notes.append('先定义比较口径、目标方向、分母、观察终点和未完成对象。评价量本身不要求统计检验或特征筛选。')
        if not set(outputs).difference({'strategy_comparison','operating_performance','monitoring_measures'}):
            matches=[(r,h)for r,h in matches if r['id']not in ('monitoring-measures','paired-performance')]
    if approved('goal-setting')and cue('actions','measures to','meet their','采取','落地','行动','具体措施'):
        notes.append('从上游目标列出行动、作用对象、量化缺口、执行者、检查日期和改选条件。关联分析本身不能证明措施有效。')
        if not set(outputs).difference({'monitoring_measures','descriptive_evidence'}):
            matches=[(r,h)for r,h in matches if r['id']!='monitoring-measures']
    return matches,notes


def task_routes(task, index, cards, upstream=()):
    labels = route_index()['facts']
    facts = facts_for(task, labels)
    submitted = task.get('request') or ''
    analysis_text = submitted
    if (not upstream and task.get('kind') is None and isinstance(submitted, str)
            and not any(task.get(k) for k in ('source_anchor','deliverables','acceptance','structure',
                  'output_types','dependencies','method_facts','forecast_evidence','excluded_methods'))):
        from decision_structure import body_scope, discover
        prefix = body_scope(submitted)
        if prefix != submitted and discover(prefix):
            # No moving offsets. The full request remains the source of record.
            analysis_text = prefix
    request = human_text(analysis_text)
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
    intent=intent_signals(request)
    check_role = None
    attached_scope = None
    has_mixed_scope = False
    if kind is None and not any(task.get(k) for k in (
            'output_types','dependencies','structure','method_facts','forecast_evidence','excluded_methods',
            'deliverables','source_anchor','acceptance')) and not upstream:
        import delivery_type
        from decision_structure import roster_role
        attached_scope = roster_role(request) if not intent["explicit_gap"] else None
        has_mixed_scope = delivery_type.mixed_scope(request)
        check_role = delivery_type.route(request, intent)
        if not attached_scope and not has_mixed_scope:
            from work_intent import assess_role
            check_role = assess_role(request, intent, check_role) or check_role
        if attached_scope:
            has_mixed_scope = attached_scope['role'] == 'mixed'
            check_role = None if has_mixed_scope else attached_scope
        if has_mixed_scope and not intent["explicit_gap"]:
            intent.update(work="review", writing=True, additional_work=True,
                          audit_only=False, discrepancy_check=False)
        if check_role:
            write = check_role['role'] == 'writing'
            audit = check_role['role'] == 'reuse'
            intent.update(work=check_role['role'], writing=write, additional_work=not write and not audit,
                          audit_only=audit, discrepancy_check=audit)
    allocation=None
    discrete=None
    if (kind is None and not upstream and not has_mixed_scope and not attached_scope and not intent['explicit_gap']
            and not any(task.get(k) for k in ('source_anchor','deliverables','acceptance','structure',
                         'output_types','dependencies','method_facts','forecast_evidence','excluded_methods'))):
        from resource_plan import audit_only, planning_task
        from decision_structure import discover
        allocation=planning_task(analysis_text)
        if not allocation or allocation.get('reason')!='bounded_mix_fractional':
            discrete=discover(analysis_text)
            if (discrete and allocation and allocation.get('reason','').startswith('bounded_mix_')
                    and re.search(r"(?im)^\s*(?:team[, ]|subject\s*:|dear\b|to\s*:|from\s*:|memo\s*:)",request)):
                discrete=None
            if (discrete and allocation and allocation.get('reason','').startswith('bounded_mix_')
                    and discrete['name'] not in ('pair_payoff','pair_route','pair_assignment','siting',
                                                 'weighted_selection','distance_sum')):
                discrete=None
            if (discrete and allocation and allocation.get('basis')=='planning_structure'
                    and allocation['card_id']!=discrete['card_id']):
                discrete=None
        if check_role and check_role.get('basis') in ('presentation_of_fixed_material','check_existing_decision'):
            allocation=discrete=None
        if audit_only(task.get('request')) and not intent['writing']:
            intent.update(work="reuse",writing=False,additional_work=False,audit_only=True,discrepancy_check=True)
            check_role=None
        if (allocation or discrete) and intent['work'] in ('writing','reuse'):
            intent.update(work="review",writing=False,additional_work=True,audit_only=False,discrepancy_check=False)
            check_role=None
    if (not kind and not has_mixed_scope and not intent['explicit_gap'] and not check_role
            and re.search(r"(?:拟合|估计|计算|分析|预测)(?:已|已经|均已)(?:结束|做完|完成|确认|锁定|定稿)",request)
            and re.search(r"(?:只|仅)(?:需|要)?(?:重写|改写|润色|整理|翻译|写出|撰写)",request)
            and not re.search(r"(?:然后|之后|另请|还要|再)(?:拟合|预测|计算|求解|估计|设计)",request)):
        intent.update(work="writing", writing=True, additional_work=False, audit_only=False, discrepancy_check=False)
    if history_only(request):
        intent.update(explicit_gap=False,requested_forecast=False,separate_static_output=False)
        if intent['work']=='insufficient':
            intent['work']='review'
    reader_request=copy_scope(request)
    reader_output=copy_scope(deliverable)
    communication = kind in ('communication', 'mixed') or bool(
        COMMUNICATION.search(reader_request) or COMMUNICATION.search(reader_output) or
        writing(reader_request) or writing(reader_output) or intent['writing'])
    if intent['work']=='reuse' and kind not in ('mixed','communication') and (
            intent.get('discrepancy_check') or (not COMMUNICATION.search(request) and not writing(request))):
        communication=False
    if allocation or discrete:
        from planning_structure import incoming
    if (allocation or discrete) and communication and (not writing(reader_request) or incoming(reader_request)) and not re.search(
            r"\b(?:write|prepare|draft|deliver|produce|submit|provide)\b.{0,30}\b(?:briefing|memo|letter|report)\b|撰写|写信",request,re.I):
        communication=False
    if (check_role and check_role.get('role')=='review' and not has_mixed_scope
            and check_role.get('basis') in ('computed_output','confirmed_outer_action')):
        communication=False
    outputs = task.get('output_types', [])
    available = route_index()['outputs']
    if (not isinstance(outputs, list) or any(not isinstance(s,str) or s not in available for s in outputs)
            or len(outputs) != len(set(outputs))):
        raise ValueError(f'{task_id(task)} output_types must list distinct supported output types')
    # An inconsistent analysis label must not attach an upstream model to
    # a pure memo. Preserve the original kind for the user to resolve.
    writing_review = kind in ('analysis','model') and (writing_only(request,communication,outputs)
                       or (intent['work']=='writing' and not outputs))
    original_kind = kind
    if writing_review:
        kind = 'communication'
    physical = {g['route']:g for g in route_index()['gaps']}
    missing_mechanisms = [] if kind == 'communication' else knowledge_gaps(text)
    gaps = list(missing_mechanisms)
    if writing_review:
        gaps.append('文稿与 '+original_kind+' 标注冲突。若只汇总已有结果，使用 communication。另有计算时拆成独立任务或标为 mixed。')
    split = split_notes(request, outputs, communication)
    if intent['work']=='writing' and not outputs and kind!='mixed':
        split=[]
        if not original_kind:
            gaps.append('按专项文稿处理。先核上游结论与数据版本，若还须生成新数值，另列计算任务。')
        if re.search(r'图注|图说|\b(?:captions?|figure legends?)\b',request,re.I):
            gaps.append('图注需可独立阅读。单列来源是实测、试算还是预测，坐标和单位、对象、范围及线型。按题意核字数和图注是否另计。')
    if (communication and intent['additional_work'] and intent['writing'] and not split
            and kind!='communication'):
        split.append('同一段中既有新计算又有文稿。把原题的数值目标和读者任务分开，再核输出条件。')
    if intent['separate_static_output']:
        split.append('隔离可识别任务与后续预测。当前资料能支持的估算、审查或配置继续做，后段缺少的独立信息须单列。')
    if intent['work']=='reuse':
        gaps.append('按给定口径复核算术、原模型和边界反例。检查版本、记录顺序、单位和分母。没有另行要求时不重新拟合。')
    if intent['explicit_gap']:
        gaps.append('当前陈述缺支持跨期预测的历史或时点。确认能获得同期旧版本及独立未来留出前，不给数值预报。')
    gaps.extend(split)
    if communication and kind=='model' and not split:
        gaps.append('核对是否有需要单列的文稿、受众和篇幅。')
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
        # Keep the raw topic search from silently reversing a resolved audit/solve decision.
        own_target = bool(check_role and check_role.get('role')=='review' and
                          check_role.get('basis') in ('new_quantitative_output','computed_output','confirmed_outer_action'))
        matches = match_routes(text, confirmed_output=own_target)
        # Forecasting future levels from a supplied difference equation
        # does not ask for a retrospective comparison of tracking windows.
        if (not facts and not outputs and not kind and not upstream
                and any(r['id']=='tracking-change' for r,_ in matches)
                and re.search(r"(?:month.to.month|year.to.year|first) (?:changes?|differences?)|逐期变化量|一阶差分",request,re.I)
                and re.search(r"forecast|predict|预报|预测|外推",request,re.I)
                and re.search(r"mean zero|zero.mean|innovations?|白噪声|新息|零均值",request,re.I)
                and not re.search(r"compare (?:windows?|periods?)|retrospective|backtest|前后比较|历史比较",request,re.I)):
            matches=[(r,h) for r,h in matches if r['id']!='tracking-change']
        # A whole lot can describe a unit price rather than the choice set.
        # Require both a divisible decision domain and proportional returns.
        if (not kind and not facts and not upstream and not outputs
                and any(r["id"] in {"integer","item-selection"} for r,_ in matches)
                and re.search(r"(?:比例|份额|装入量).{0,20}(?:任意实数|连续取值)|any (?:real )?fraction (?:of|between)",request,re.I)
                and re.search(r"多少比例.{0,14}多少比例|按比例.{0,8}(?:获益|计分|得到)|proportional|pro.rata",request,re.I)
                and not re.search(r"只能整|不可分|不得拆|整批或|二元|固定费用|启动费|只求松弛|"
                                  r"\b(?:binary|indivisible|fixed charge|cannot split|relaxation)\b",request,re.I)):
            matches=[(r,h) for r,h in matches if r['id'] not in ('integer','item-selection')]
            gaps.append('以每份可连续分配的比例为变量，核对收益是否也按比例折算。另有启用费或不可拆份时重审整数约束。')
        # Steady *operation* in a queue asks for occupancy, not the
        # eigenvalues of an unrelated dynamical system.
        if (not outputs and not kind and not facts and not upstream
                and any(r['id']=='queues' for r,_ in matches)
                and re.search(r"arrivals?|waiting time|turned away|rejection|排队|等待时间|拒收",request,re.I)
                and re.search(r"steady operation|steady regime|long.run (?:fraction|average)|长期平均|稳态概率",request,re.I)
                and not re.search(r"eigenvalue|linearization|Jacobian|stability of an? equilibrium|特征值|平衡点|局部稳定性",request,re.I)):
            matches=[(r,h) for r,h in matches if r['id']!='local-stability']
        # Removing a DC component is not a request for stability of
        # a dynamical equilibrium. Preserve either as a separate task.
        if (not kind and not facts and not upstream and not outputs
                and re.search(r"remove (?:the )?(?:constant level|DC component|mean)|去直流|去均值",request,re.I)
                and re.search(r"frequency|spectrum|oscillation|频率|频谱|主频",request,re.I)
                and not re.search(r"stability|unstable|linearization|equilibrium|eigenvalues?|稳定性|特征值|平衡点",request,re.I)):
            matches=[(r,h)for r,h in matches if r['id']!='local-stability']
        # A column of additive item volumes alone does not specify geometric
        # packing. Keep packing if a dimension, layout or orientation matters.
        if (not facts and not kind and not upstream and not outputs
                and any(r['id']=='geometric-packing' for r,_ in matches)
                and re.search(r"体积|容积|volume",request,re.I)
                and re.search(r"可(?:以)?相加|加总|总分|取舍|additive|total (?:value|score)",request,re.I)
                and re.search(r"至多一次|只能.{0,4}一次|选取|不可分|at most once|subset|indivisible",request,re.I)
                and not re.search(r"尺寸|位置|摆放|旋转|半径|长宽|朝向|(?:长|宽|高)\s*\d|外形|不重叠|"
                                  r"\b(?:layout|dimensions?|rotate|orientation|length|width|overlap|shape|stacking)\b",
                                  request,re.I)):
            matches=[(r,h)for r,h in matches if r['id']!='geometric-packing']
            gaps.append('只有可加的体积和效益，先按一维额度选取。若另限外形或摆放，必须补几何检验。')
        if (not outputs and not task.get('forecast_evidence')
                and any(r['id']=='held-probabilities' for r,_ in matches)
                and re.search(r'\b(?:Brier|compare|performance|scoring|already issued)\b|评分|比较|检验',request,re.I)
                and not re.search(r'\b(?:next|future|ahead|tomorrow|predict|generate|issue (?:a|new)|fit a)\b|'
                                  r'今后|下一|明天|外推|未来|新预测|发出预报|拟合新',request,re.I)):
            matches = [(r,h)for r,h in matches if r['id'] not in ('forecast','future-reports')]
            intent.update(requested_forecast=False)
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
        matches,context_notes=applied_context(matches,request,text,outputs,facts,upstream)
        gaps.extend(context_notes)
        if history_only(request):
            matches = [(r,h)for r,h in matches if r['id'] not in (
                'forecast','seasonal','future-reports','availability','hourly-paths','panel-paths')]
            gaps.append('原问明确限制未来预测。先核对历史描述与外推的边界，不按关键词启动数值外推。')
        ids = {r['id']for r,_ in matches}
        if 'parameter-crossing' in ids and 'route-work' not in ids and not set(outputs).difference({'parameter_threshold'}):
            matches.sort(key=lambda x:x[0]['id']!='parameter-crossing')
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
    if kind not in ('communication', 'analysis') and facts.get('ordered_history') is True and '预测' in text and not history_only(request):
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
    if not original_kind and communication and not split and re.search(
            r'\b(?:must|should|shall) (?:then )?(?:include|contain|provide|incorporate) (?:an? |the )?'
            r'(?:mathematical |statistical |physical |dynamic |predictive )?model (?:of|for|to|that)\b|'
            r'\byour model (?:must|should|shall) (?:then )?(?:be applied|address|capture|describe|estimate|allow for)\b|'
            r'(?:答案|分析|解答|方案).{0,6}(?:应|必须|需要)(?:当)?(?:包括|包含|给出|提供).{0,15}模型|'
            r'\b(?:develop|construct|build|make) (?:an? |the )?(?:\w+ )?model (?:to|that|for)\b|'
            r'(?:建立|构建).{0,12}模型(?:来|以|并|，|用于)',request,re.I):
        note='题面同时要求建模和文稿。按原句拆开数学交付与面向读者的材料并分别核对。'
        split.append(note)
        gaps.append(note)
    no_model=intent['work']in ('writing','reuse','insufficient') and not outputs and kind!='mixed'
    if intent['work']=='reuse' and outputs and kind!='mixed':
        gaps.append('原文像是在复核已有结论，但声明了数学输出。核对是否另有新关系要估，已有结果不因类型标注就自动重算。')
    if isinstance(task.get('forecast_evidence'),dict):
        er=task['forecast_evidence']
        if (er.get('support')=='insufficient' and set(outputs)<={'numerical_forecast','hourly_load'}
                and not (intent['separate_static_output'] or intent['current_task'])):
            no_model=True
        elif er.get('support')=='insufficient' and not intent['separate_static_output']:
            note='仅保留有独立依据的子问。用现有数据回答当期任务，未来数值另列缺口。'
            split.append(note)
            gaps.append(note)
        if er.get('kind')=='communication':
            if kind=='mixed' or outputs:
                raise ValueError('Separate the communication-only evidence from new mathematical work')
            no_model=True;communication=True;kind='communication'
    if no_model:
        matches=[]
        missing_mechanisms=[]
        gaps.extend(fixed_work_checks(request,intent['work']))
    declared_evidence=task.get('forecast_evidence',{})
    if isinstance(declared_evidence,dict) and (
            intent['explicit_gap'] or declared_evidence.get('kind')in ('observation','design')
            or declared_evidence.get('support')=='insufficient'):
        matches=[(r,h)for r,h in matches if r['id']not in (
            'forecast','seasonal','future-reports','hourly-paths','availability','period-volume')]
    # Only the original request can express an implicit prohibition. Do
    # not turn an analyst's restatement into another restriction.
    mentions = named_cards(cards,text) if not no_model and kind != 'communication' and (kind is not None or not communication) else {}
    exclusions=banned_cards(human_text(submitted), mentions, index,task.get('excluded_methods'))
    topics = {rule['id'] for rule, _ in matches}
    local = 'local-action' in topics
    if not no_model and kind!='communication' and topics:
        gaps.extend(relation_checks(request,topics))
    if kind != 'communication' and (kind is not None or not communication):
        if 'parameter-crossing' in topics:
            gaps.append('先用同单位的两方案差值定位有利区间。端点、相切、多根、恒等和跳变分别查，不能用一个二分根代替全部区间。')
        if topics & {'forecast','seasonal','future-reports','coupled-history','differenced-history','scale-dynamics'}:
            if facts.get('ordered_history') is False:
                gaps.append('numerical_forecast 缺有序历史。区间、评分或预处理不能单独填补点预测。')
            if facts.get('forecast_clock') is False and facts.get('ordered_history') is not False:
                gaps.append('已知输入晚于预测起点。先重建数据可见时间，再做未来预测。')
            elif facts.get('forecast_clock') is None:
                gaps.append('尚未确认实际发布时点与可见历史。按起点截断，验证误差对应的提前期，不能据检索结果直接预报。')
            if (facts.get('additive_series') is True or
                    re.search(r'(?:must|should|need to|has to)\s+(?:equal|sum to|add up to)|'
                              r'(?:reconcile|sum of)\b.{0,52}(?:totals?|forecasts?|components?)|'
                              r'加总|合计一致|分项之和|总量与分项|总分一致',text,re.I)):
                gaps.append('核各层定义和单位，确认互斥完备后逐期检查加总。分别比较分项、合计和约束前后的留出误差。')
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
    reused.update({r['id']:r['context_parent']for r,_ in matches if 'context_parent'in r})
    reusing = any(contains_phrase(text, s) for s in (
        'use your model', 'using your model', 'use the model', 'apply the model', 'based on your model',
        '沿用上问', '利用上述模型', '利用你的模型', '使用前述模型', '根据已有模型'))
    if not no_model and kind == 'analysis' and upstream and (reusing or any(contains_phrase(text, s) for s in SENSITIVITY)):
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
    topics = {rule['id'] for rule,_ in matches}
    # A task-dependent constraint follows the same card on every hit of this
    # task. Another topic must not turn a rejection into an admissible option.
    extra_conditions = {'forced-motion':['initial_law'],'draining':['initial_law'],
                        'staggered-adoption':['intervention_timing','identification'],
                        'rotating-phase':['phase_equation'],'through-thickness':['heat_domain'],
                        'loan-turnover':['assembly_clock'],'multi-period-peak':['complete_units'],
                        'conditional-trials':['support_match'],'deployment-outcome':['outcome_time'],
                        'period-volume':['complete_units','ordered_history','forecast_clock'],
                        'resource-scheduling':['finite_jobs'],'item-selection':[],
                        'equilibrium-geometry':['force_balance'],'boundary-travel':['travel_domains'],
                        'growth-pulses':['pulse_law'],'paired-lag':['lag_clock','forecast_clock','ordered_history'],
                        'recourse-actions':['recourse_menu'],
                        'steady-source':['bar_segments'],'continuous-queue':['fluid_input'],
                        'finite-transition':['transition_rule'],'priority-allocation':['final_choice'],
                        'paired-trend':['uniform_steps','forecast_clock','ordered_history'],
                        'weather-weights':['fixed_support'],'finite-bounds':['binary_bounds'],
                        'event-warning':['event_clock'],'sample-total':['sample_design'],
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
    blocked_operations = operation_denials(request, facts) if not no_model else {}
    endpoint_veto = (target_conflicts(request) if not no_model and kind != 'mixed'
                    and not outputs and not split and not upstream else {})
    for rule, _ in matches:
        checks = [*extra_conditions.get(rule['id'],()),*rule.get('additional_conditions',())]
        if checks:
            for method in rule['methods']:
                if method.get('role') not in ('contrast', 'relaxation', 'diagnostic'):
                    task_requirements.setdefault(method['card'], set()).update(checks)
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
            if role in ('candidate','baseline'):
                # A known false prerequisite also vetoes more general routes.
                required.extend(k for k in EXTRA.get(card['id'], ())
                                if facts.get(k) is False and k not in required)
            if rule['id']=='normal-impact' and (pinned(text) or facts.get('pivot_impact')):
                required=['pivot_impact','impact_inputs']
                if facts.get('free_impact'):
                    gaps.append('固定轴文字与自由靶体标注明显冲突。先拆清两个受力条件。')
            if card['id']=='disc-knapsack' and 'item-selection'in topics and 'one_resource' not in required:
                required.append('one_resource')
            if card['id']=='disc-flow' and 'bottleneck-flow'in topics:
                required.append('divisible_or_integral')
            if (card['id']=='stat-discrete-time-survival' and 'censored-duration'in topics):
                required.append('independent_censor')
            if card['id']=='stat-share-account' and facts.get('denominator') is False:
                required.append('denominator')
            if card['id']=='disc-delivery-cut' and facts.get('integer_decisions') is True:
                role='relaxation'
            if (rule['id'] in ('paired-performance','monitoring-measures')
                    and topics & {'route-work','receiving-capacity','goal-setting','delivery-network'}
                    and not facts.get('pair_results') and not facts.get('outcome_time')):
                role='diagnostic'
            if (rule['id'] in ('balance','ode') and 'receiving-capacity'in topics
                    and not facts.get('continuous_mechanism') and not facts.get('linear_transfer')):
                role='support_only'
            if card['id']=='disc-flow' and 'delivery-network'in topics:
                role='contrast'
            if card['id']=='num-bisection' and 'parameter-crossing' in topics:
                required.extend(('difference_defined','continuous_bracket'))
            if card['id']=='num-symbolic' and 'parameter-crossing' in topics:
                required.append('difference_defined')
            if (card['family']=='time-series'
                    and topics & {'forecast','seasonal','future-reports','availability','hourly-paths'}):
                required.append('forecast_clock')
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
                # A finite M/M/c/K queue can have several parallel servers.
                finite_service = (card['id']=='sim-finite-capacity'
                    and (re.search(r'poisson|泊松',request,re.I)
                         or re.search(r'(?:memoryless|exponential) (?:gaps?|inter.?arrival)|gaps?.{0,65}(?:exponential|memoryless)|'
                                      r'(?:到达间隔|来客间隔|到达间距|外部独立客流.{0,25}间隔).{0,24}(?:无记忆|指数)',request,re.I))
                    and (re.search(r'exponential|指数分布|(?:服务|操作|处理)时长.{0,12}无记忆',request,re.I) or len(re.findall(r'\bmemoryless\b|无记忆',request,re.I))>=2)
                    and re.search(r'\b(?:full|block|turn\w* away|lost|reject\w*|walk away|leaves? immediately|'
                                  r'places? occupied|walks? away|all spots? taken)\b|满员|拒绝|阻塞|满.{0,9}(?:直接走|离开|退回)',request,re.I)
                    and not re.search(r'batch service|批量服务|priority|优先级',request,re.I))
                single_wait = (
                    card['id']=='sim-mm1' and re.search(
                        r'\b(?:one|single|only one) (?:exponential |service |staffed |photo |badge )?(?:clerk|server|agent|desk|counter|machine|booth|printer)\b|'
                        r'单个服务台|单台|一台服务|一位服务|一个窗口|一名服务|一名师傅|一位师傅|一个.{1,4}窗口|唯一窗口|一个人工窗口|只有一台',request,re.I)
                    and (re.search(r'poisson|泊松',request,re.I) or (
                        re.search(r'\b(?:inter.?arrival|arrival (?:times|gaps)|gaps between arrivals)|到达间隔|相邻到达时间',request,re.I)
                        and re.search(r'\bservice\b|服务时长|服务时间|每单工时|办理用时|办理时间|修理时间|工作时长|服务也独立|服务耗时',request,re.I)
                        and re.search(r'\b(?:infinite|unlimited|unbounded)\b|无限|无上限|无人数上限|一直有空位|可一直排|多长都能排|人再多也能排',request,re.I)
                        and not re.search(r'\b(?:deterministic|constant service|fixed times?|uniformly distributed|'
                                          r'finite sources?|scheduled arrivals?)\b|确定时长|预约到达|固定服务时间',request,re.I)))
                    and re.search(r'exponential|memoryless|无记忆|指数分布|指数服务|指数变量',request,re.I)
                    and re.search(r'wait|length|sojourn|steady|average|queue|等待|等多少|队长|稳态|逗留|平均总时间|纯排队时间|平均排队|平均要等多久|平均时长|平均有几个人.{0,6}没轮到|办完平均要多久|排队.{0,10}平均时间|长期.{0,15}平均时间|平均.{0,8}排.{0,4}(?:多久|几分钟)',request,re.I)
                    and not re.search(
                        r'\b(?:batch service|priority|finite capacity|blocked|loss system|rejected|turned away|'
                        r'limited room|waiting places|maximum number|two servers|multiple|parallel|repair pool)\b|'
                        r'优先级|批量服务|拒绝|满员|劝返|有限容量|多台|(?<!无人数)(?<!无)上限|最多|多个|并行|有限源|报修',request,re.I)
                )
                if not finite_service and not single_wait:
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
            if role in ('candidate', 'baseline', 'integer_dispatch'):
                required.extend(k for k in blocked_operations.get(card['id'], ()) if k not in required)
            option=route_card(card, required, facts, role, labels)
            if card['id'] in endpoint_veto and role in ('candidate', 'baseline', 'integer_dispatch'):
                option['failed'].append(endpoint_veto[card['id']])
                option['disposition']='REJECTED'
            if card['id']=='sim-mm1' and (
                    facts.get('finite_capacity') is True or VETO['sim-mm1'].search(text)):
                option['failed'].append('原题存在有限等候、拒入或并行服务条件。无限等候单台基准仅可另列对照。')
                option['disposition']='REJECTED'
            if card['id'] in ('stat-all-distinct', 'sim-station-chain') and VETO[card['id']].search(text):
                reason = ('抽样不放回或安排不重复，需要另核是否存在随机占位。'
                          if card['id']=='stat-all-distinct' else
                          '出现拒绝、离开或有限等待空间，稳态无阻塞链只可作假设对照。')
                option['failed'].append(reason)
                option['disposition']='REJECTED'
            if rule['id']=='normal-impact' and pinned(text) and facts.get('free_impact'):
                option['failed'].append('支承条件冲突')
                option['disposition']='REJECTED'
            options.append(option)
        baseline, check = rule['baseline'], rule['check']
        if rule['id']=='normal-impact' and (pinned(text) or facts.get('pivot_impact')):
            baseline='以轴为原点核冲量矩。在接触法线过轴的极限，靶体角速度应为零。'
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
        if rule.get('context_parent'):
            baseline = '回到上游 '+parent+'，逐段重建输入和输出，按本问条件重新验证。'+baseline
        elif rule.get('response_parent'):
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
        listed = {c['card_id'] for r in routes for c in r['candidates']}
        additional = []
        for cid in dict.fromkeys([*mentions,*exclusions]):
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
            routes.append(dict(topic='mentioned', patterns=[], matched=[mentions.get(c['card_id'],c['card_id']) for c in additional],
                               baseline=None, candidates=additional,
                               first_check='对照题面确认该方法是指定、对照还是禁用。读取完整卡，核查适用条件。',
                               fallback='指定版本无法使用时说明缺口，未经授权不得替换。'))
        for cid in ('ts-chronos3', 'ml-tabpfn4'):
            if version_conflict(text, cid) and not any(cid in gap for gap in gaps):
                gaps.append('指定版本与 ' + cid + ' 不同，须另核接口与证据')
    else:
        mentions = {}
    if not routes and not no_model and not communication and text and not missing_mechanisms:
        found = search(cards, request, limit=3) if request else []
        if found:
            routes.append(dict(topic='lexical', patterns=[], matched=[], baseline=None,
                               candidates=[route_card(c, [], facts, 'lookup_only', labels) for c in found],
                               first_check='核对卡片公式、输入和失败边界，关键词仅供查找。', fallback=None))
        if kind != 'analysis' or found:
            gaps.append('需人工核对输出对象与输入条件，当前未匹配到结构化路线')
        else:
            gaps.append('未匹配到模型路线，按本分析任务的实际验收要求核对，纯定性任务无需增加模型')
    for route in routes:
        for method in route['candidates']:
            reason=exclusions.get(method['card_id'])
            if reason:
                method['failed'].append(reason)
                method['disposition']='REJECTED'
    if exclusions:
        gaps.append('核对本问的禁用方法及范围　'+'、'.join(exclusions))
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
    if 'programme-impact' in topics and facts.get('identification') is not True:
        gaps.append('效果归因未确认。把按分派的增量写为情景输入，保留零效应和有害情景，列最早能取得真值和据此行动的时间。')
    if 'intervention' in topics and not (facts.get('identification') and facts.get('intervention_timing')):
        # Lack of attribution cannot preclude a conditional decision model.
        # Retain independent planning/constraint tasks and their own gates.
        compare = [r for r in compare if r['card_id'] in ('inverse-identifiability','stat-benefit-account') or
                   index[r['card_id']]['family'] in ('optimization','discrete','control','mechanisms') or
                   (r['topic'] in ('operations-rule','traffic','queues') and
                    set(outputs) & {'service_counterfactual','operating_performance','capacity_and_wait'})]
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
        if ('coupled-history' in topics and not outputs and not facts
                and re.search(r'aligned|synchroni[sz]ed|对齐|同步',request,re.I)
                and re.search(r'joint .{0,15}(?:dynamics|forecast)|forecast.{0,25}together|jointly|同时预测|共同预报|联合预测',request,re.I)
                and re.search(r'lag|past|previous|intercept|滞后|过去|截距',request,re.I)
                and not history_only(request)):
            keep_topics.add('coupled-history')
        if 'growth-pulses'in topics:
            keep_topics.add('growth-pulses')
        if 'corridor-stream' in topics and upstream:
            keep_topics.add('corridor-stream')
        if 'ecological-coupling' in topics and re.search(
                r'找出|求出|构造|建立|构建|find (?:all|the)|build|develop|formulate',request,re.I):
            keep_topics.add('ecological-coupling')
        compare = [r for r in compare if r['topic']=='local-stability' or r['topic'] in keep_topics]
    if 'review-selection' in topics and not set(outputs).difference({'preference_order','review_priority'}):
        compare = [r for r in compare if r['topic']=='review-selection']
    if 'tracking-change' in topics and not set(outputs).difference(
            {'within_unit_trend','monitoring_measures','descriptive_evidence'}):
        compare = [r for r in compare if r['topic']=='tracking-change']
    if history_only(request):
        compare=[r for r in compare if index[r['card_id']]['family']!='time-series'
                 or r['topic']=='tracking-change']
    # A profile, ranking or measurement mentioned as an input must not
    # displace all methods that can actually produce the requested output.
    if topics & {'forecast','hourly-paths'} and forward_numeric(request) and (
            not outputs or set(outputs)<= {'numerical_forecast','hourly_load','uncertainty_band'}):
        if not topics.intersection({'population','population-response','ecological-coupling',
                                    'tracking','classification','conditional-choice','event-warning'}):
            compare.sort(key=lambda x:x['topic']not in ('forecast','hourly-paths'))
    if 'goal-setting'in topics and not set(outputs).difference(
            {'policy_targets','cost_and_flow','multiple_objectives'}):
        compare.sort(key=lambda x:x['topic']not in ('goal-setting','delivery-network'))
    if 'route-work'in topics and 'parameter-crossing'in topics:
        compare.sort(key=lambda x:(x['card_id']!='mech-route-work',x['topic']!='parameter-crossing'))
    # Include explicitly requested methods alongside their reference. A
    # passing mention never overrides rejection, a veto or an unresolved gap.
    if ('forecast'in topics and not set(outputs).difference({'numerical_forecast','uncertainty_band'})
            and re.search(r'\b(?:use|fit|compare|try|apply|implement)\b|使用|拟合|比较|采用|尝试',request,re.I)):
        discussed={k for k in named_cards(cards,request) if k in mentions and k not in exclusions}
        compare.sort(key=lambda x:(x['card_id'] not in discussed and x['role']!='baseline'))
    projection=conditional_projection(request,topics if not no_model and not communication else set())
    if projection['conditions']:
        gaps.extend(projection['conditions'])
    if isinstance(declared_evidence,dict) and (intent['explicit_gap']
            or declared_evidence.get('support')=='insufficient'
            or declared_evidence.get('kind')in ('observation','design')):
        compare=[m for m in compare if index[m['card_id']]['family']!='time-series'
                 or m['topic']=='tracking-change']
    if 'staggered-adoption'in topics and facts.get('identification')is False:
        gaps.append('未识别的影响只能作为关联或反事实敏感性检查。')
    combined_endpoint=bool(re.search(
        r"(?:两种|各类|所有|两类).{0,10}(?:退出|离站|停机|故障)(?:合并|都视为结束|均算终止)|"
        r"不区分(?:退出|失效|终止|事件)(?:的)?(?:原因|类型)|都算作(?:事件|终止|退出|失效)|"
        r"(?:合并|不区分|合在一起)(?:两类|所有|不同|两种).{0,10}(?:事件|退出|终止|停用)|"
        r"(?:两种|各类|所有|两类).{0,10}(?:都算|都作|一并算|均算|均作|都视为)(?:失效|停用|故障|退出|同一事件)|"
        r"(?:两种|各类|所有|这些).{0,10}(?:退出|离开|事件).{0,12}(?:同一|一个)(?:个)?(?:终点|事件)|"
        r"\b(?:either|any|all|both) .{0,22}(?:exits?|events?|causes?).{0,20}(?:ends? |count|single endpoint|combined)\b",
        request,re.I))
    if 'competing-outcomes'in topics and not (combined_endpoint and not outputs and not facts):
        compare=[m for m in compare if m['card_id']!='stat-risk-set']
    if 'deployment-outcome'in topics and facts.get('outcome_time')is False:
        compare=[m for m in compare if index[m['card_id']]['family']not in ('statistics','machine-learning')]
    requested=bool(set(outputs)&{'numerical_forecast','hourly_load','matched_lags','rolling_comparison','joint_forecast','integrated_forecast'}
                   or 'annual_panel_path' in outputs or 'panel-paths' in topics
                   or intent['requested_forecast'] or topics&{'forecast','hourly-paths','future-reports','recursive-mean',
                     'paired-lag','paired-trend','weather-weights','coupled-history','differenced-history'})
    if (re.search(r'(?:(?:for|next) (?:weeks?|months?|days?|years?)\s+\d+|后.{0,10}预计|未来.{0,8}预测)',request,re.I)
            and re.search(r'level|forecast|time series|increment|previous miss|差分|变化量|增加量|扰动|新息|平稳',request,re.I)
            and re.search(r'residual|error|miss\b|update|shock|adjust|噪声|扰动|差分|新息|滞后|平稳',request,re.I)):
        requested=True
    if (topics&{'finite-transition','decision','recourse-actions'} and
        not topics&{'forecast','paired-lag','hourly-paths'} and
        not re.search(r'预报|预测|外推|\b(?:predict\w*|forecast\w*)\b',request,re.I) and not outputs):
        requested=False
    if (kind=='communication'or (not original_kind and communication)or intent['work']in ('reuse','writing')
            or (projection['conditions'] and not set(outputs)&{'numerical_forecast','hourly_load','matched_lags'}
                and not re.search(r'预报|预测|外推|\b(?:predict\w*|forecast\w*|project(?:ion|ed)?)\b',request,re.I)
                and not topics&{'hourly-paths','paired-lag','future-reports'})
            or ('goal-setting'in topics and 'numerical_forecast'not in outputs
                and not forward_numeric(request) and 'forecast' not in topics)):
        forecast='NOT_REQUESTED'
    elif not requested or history_only(request):
        forecast='NOT_REQUESTED'
    elif intent['explicit_gap'] or facts.get('ordered_history')is False or facts.get('forecast_clock')is False:
        forecast='INSUFFICIENT'
    elif (('paired-lag' in topics and facts.get('lag_clock') is False) or
          ('recursive-mean' in topics and facts.get('regular_clock') is False) or
          ('paired-trend' in topics and facts.get('uniform_steps') is False) or
          ('weather-weights' in topics and facts.get('fixed_support') is False)):
        forecast='INSUFFICIENT'
    elif facts.get('ordered_history')is True and facts.get('forecast_clock')is True:
        forecast='CLOCK_DECLARED'
    elif intent['time_series_cue'] or topics & {'forecast','hourly-paths','future-reports'}:
        forecast='CONDITIONAL'
    else:
        forecast='CHECK_TARGET'
    evidence=review_evidence(task,intent,topics,facts,forecast)
    forecast=evidence['status']
    gaps.extend(evidence['conditions'])
    if forecast=='INSUFFICIENT':
        compare=[v for v in compare if index[v['card_id']]['family']!='time-series'
                 or v['topic']=='tracking-change']
    if 'recursive-mean' in topics and facts.get('regular_clock') is False:
        gaps.append('递推移动平均需重建相同间隔的观测。不得压缩缺期或用后续真实值填补当前预测。')
    if 'growth-pulses' in topics and not outputs:
        compare.sort(key=lambda v:v['topic']!='growth-pulses')
    if 'operations-rule' in topics and not outputs and re.search(
            r'重现|重放|还原|模拟|按到达|先来先|先到先|\b(?:simulate|replay|first come|arrival order)\b',request,re.I):
        compare.sort(key=lambda v:v['topic']!='operations-rule')
    if 'ordered-feedback' in topics and not outputs and re.search(
            r'二次|平方|\bquadratic\b',request,re.I):
        compare.sort(key=lambda v:v['card_id']!='ctrl-lqr-discrete')
    if not outputs:
        prefer={
            'scheduled-flow':'disc-time-expanded-flow','one-to-one':'disc-matching',
            'signed-source':'disc-bellman-ford','fixed-layout':'opt-packing-witness',
            'competing-outcomes':('stat-risk-set' if combined_endpoint and not facts else 'stat-competing-incidence'),
            'smooth-interpolant':'num-spline','varying-coefficients':'stat-mixed-effects',
            'widest-relation':'eval-fuzzy-relation-closure','discovery':'mech-weak-sindy',
            'latent-process':'ml-hmm','coupled-history':'ts-var','long-equilibrium':'ts-vecm',
            'joint-calibration':'stat-conformal-box','observed-integral':'num-quadrature'}
        focus={prefer[t] for t in topics if t in prefer}
        if 'counts' in topics and re.search(r'过离散|方差.{0,35}(?:²|平方|高于|大于)|\bvariance\b.{0,65}(?:μ²|quadratic|mean squared|larger than|exceeds)',text,re.I):
            focus.add('stat-negative-binomial')
        if 'ecological-coupling'in topics and re.search(r'捕食率|相遇率|\b(?:per.capita|encounters?)\b',request,re.I):
            focus.add('mech-lotka-volterra')
        focus.update(preferred for topic,preferred in (
            ('normal-modes','num-eigen'),('nearest-responses','ml-knn'),
            ('probability-bins','ml-probability-calibration'),('recursive-mean','ts-moving-average'),
            ('brokerage','disc-network-metrics'),('switching-state','mech-ode-ivp'),
            ('basket-support','ml-association-apriori'),('mixture-game','game-zero-sum'),
        ) if topic in topics)
        if focus:
            compare.sort(key=lambda x:x['card_id'] not in focus)
    # Only a single declared forecast objective can give temporal baselines
    # precedence over incidental profiles. Preserve an explicitly coupled
    # series, other outputs and an exclusively physical mechanism.
    if ('numerical_forecast' in outputs and
            set(outputs) <= {'numerical_forecast','uncertainty_band'} and
            'forecast' in topics and 'share-accounting' in topics and
            not topics & {'coupled-history','event-warning','tracking','classification','conditional-choice'}
            and facts.get('continuous_mechanism')is not True):
        compare.sort(key=lambda v:v['topic'] not in ('forecast','hourly-paths','seasonal'))
    # These comparisons involve only surviving alternatives; in particular
    # an unknown information law cannot promote hindsight planning.
    if not missing_mechanisms and not split and not no_model and not communication:
        if not outputs and upstream and 'corridor-stream' in topics:
            compare.sort(key=lambda v:v['topic']!='corridor-stream')
        if not upstream:
            _requested_order(compare, request, outputs, topics, gaps)
        if ('group-effects' in topics and 'ecological-coupling' in topics
                and set(outputs) <= {'between_group_effects','minimum_units'}
                and re.search(r"how many|minimum (?:number|size)|多少种|最少|几种",request,re.I)
                and re.search(r"benefit|improvement|advantage|response|受益|收益|改善|提高",request,re.I)):
            compare.sort(key=lambda v:v['card_id']!='stat-mixed-effects')
        if upstream and 'first-passage' in topics and 'threshold_time' in outputs and re.search(
                r"elapsed time|how long|time until|多久|多长时间|达到.*时间",request,re.I):
            compare.sort(key=lambda v:v['topic']!='first-passage')
            gaps.append('先用上游连续轨迹求首次跨界时刻。若只有离散到访记录，另报删失与观察间隔。')
        if (upstream and 'multicriteria' in topics and 'regional_differences' in outputs
                and re.search(r"adapted?|transfer|different (?:places|locations)|迁移|改用于|换地点",request,re.I)
                and re.search(r"priorit|balance|most important|取舍|平衡|优先",request,re.I)):
            compare.sort(key=lambda v:v['card_id']!='opt-multiobjective')
            gaps.append('地点改变后只在共同指标和可行域内比较取舍。不同目标权重下的次序不证明实际干预效果。')
        if (upstream and 'ecological-coupling' in topics and outputs==['continuous_response']
                and re.search(r"dynamics|time evolution|long.term|动力学|随时间|长期",request,re.I)):
            compare.sort(key=lambda v:v['card_id']!='mech-ode-ivp')
    if (not outputs and not upstream and not missing_mechanisms and not no_model
            and not split and not communication and 'paired-deployment' in topics
            and re.search(r'平均得分|配对概率|综合分|调和平均|harmonic mean|mean score|f1(?:.score)?\b',request,re.I)
            and re.search(r'持平|平分|并列|倒数|半分|误报|漏报|reciprocal|false positives?|ties?|half credit',request,re.I)
            and not re.search(r'预测未来|训练分类|调阈值|choose a cutoff|fit (?:a |the )?(classifier|model)|train (?:a|the)',request,re.I)):
        compare.sort(key=lambda q:q['card_id']!='ml-preprocessing-validation')
        gaps.append('按给定标签和分数复算判别指标。先核正负例分母、并列和阈值，不能由指标反推未给的概率或新样本标签。')
    output_review=[]
    for label in outputs:
        used=list(available[label])
        # Explicitly scoped alternatives are eligible only if this task
        # independently matched that route. They are not generic defaults.
        alternatives={'strategy_comparison':('route-work','receiving-capacity'),
                      'stock_trajectory':('receiving-capacity',),
                      'operating_performance':('receiving-capacity',),
                      'descriptive_evidence':('share-accounting',),
                      'numerical_forecast':('hourly-paths',)}
        used.extend(k for k in alternatives.get(label,())if k in topics and k not in used)
        relevant=[r for r in routes if r['topic']in used]
        live=[c for r in relevant for c in r['candidates']
              if c['role'] in ('candidate','baseline','integer_dispatch') and c['disposition']!='REJECTED'
              and any(p['card_id']==c['card_id']and p['topic']in used for p in compare)]
        # Same card can serve two declared outputs, but it must have a
        # live role in both. A secondary mention is never sufficient.
        if not live:
            live=[c for r in relevant for c in r['candidates']
                  if c['role'] in ('candidate','baseline','integer_dispatch') and c['disposition']!='REJECTED'
                  and any(p['card_id']==c['card_id'] for p in compare)]
        output_review.append(dict(output=label,topics=used,
             status=('REVIEW'if any(c['disposition']=='REVIEW'for c in live)
                     else 'CONDITIONAL'if live else 'NO_PRIMARY'),
             candidates=list(dict.fromkeys(c['card_id']for c in live))))
    if routes and not compare and not gaps and kind in ('model', 'mixed'):
        gaps.append('没有通过前提筛选的主候选，先核输出定义、所缺资料和可验证的基准。')
    decision=('MIXED_REVIEW' if (kind=='mixed' or (not original_kind and communication and split))else
              'COMMUNICATION' if kind=='communication' or (not original_kind and communication)else
              'REUSE' if no_model and intent['work']=='reuse'else
              'INSUFFICIENT' if no_model and forecast=='INSUFFICIENT'else
              'CANDIDATES' if compare else 'MANUAL_REVIEW')
    mode,basis=target_mode(request,decision,forecast,topics)
    row = {'task_id': task_id(task), 'kind': original_kind or ('communication_review' if communication else 'unspecified'),
            'forecast_mode':mode,'mode_basis':basis,
            'work_review':decision,'forecast_review':forecast,'forecast_assessment':evidence,
            'conditional_projection':projection,
            'comparison_order':compare, 'knowledge_gaps':missing_mechanisms,
            'split_review':split,'excluded_methods':exclusions,'output_review':output_review,
            'physical_baselines':diagnostics,
            'structure': structure, 'output_types':outputs,
            'request': task.get('request'), 'deliverables': task.get('deliverables'),
            'acceptance': task.get('acceptance'), 'source_anchor': task.get('source_anchor'),
            'dependencies': task.get('dependencies', []), 'declared_facts': task.get('method_facts', {}),
            'communication_output': communication, 'mentions': mentions, 'routes': routes, 'gaps': gaps}
    if analysis_text != submitted:
        row['layout_review'] = dict(start=len(analysis_text), end=len(submitted),
            note='仅将末尾提交格式从候选排序中移出。交付时照原文逐项核对输出字段及限制。')
    if check_role:
        row["delivery_check"] = check_role
        row["gaps"].append("文字初筛补判了交付类型。复核原句是否还要求新计算、独立复查或专项行文。")
    if endpoint_veto:
        row['target_conflicts'] = endpoint_veto
        row['gaps'].extend(key + '　' + reason for key, reason in endpoint_veto.items())
    if blocked_operations:
        row['operation_conflicts'] = blocked_operations
        for key, absent in blocked_operations.items():
            row['gaps'].append(key + ' 的必要条件未满足。' + '、'.join(labels[f] for f in absent))
    if not no_model and not upstream and not intent['explicit_gap']:
        match_basis(row, analysis_text, index, facts, route_index(), route_card, history_only)
        if row.get('math_evidence'):
            observed = {x['card_id'] for x in row['math_evidence'] if x.get('support',{}).get('scope')=='conjunction'}
            row['forecast_mode'], row['mode_basis'] = target_mode(
                request, row['work_review'], forecast, topics, relations=observed)
        if not any(task.get(k) for k in ('source_anchor','deliverables','acceptance','kind','forecast_evidence')):
            from resource_plan import propose
            propose(row, analysis_text, index, facts, route_index(), route_card, allocation)
            from requested_quantity import refine
            refine(row, analysis_text, index, facts, route_index(), route_card, history_only)
            chosen = row.get('operator_review')
            if chosen and chosen['strength'] == 'direct':
                row['forecast_mode'], row['mode_basis'] = target_mode(
                    request, row['work_review'], forecast, topics, relations={chosen['card_id']})
            if discrete:
                from decision_structure import propose as propose_discrete
                propose_discrete(row, discrete, index, route_index(), route_card)
    if (row["work_review"] in {"CANDIDATES", "MANUAL_REVIEW"} and
            re.search(r"\bpre.?trained\b|预训练", request, re.I)
            and re.search(r"local(?:ly)?|weights?|checkpoint|frozen|权重|本地|冻结", request, re.I)
            and not re.search(r"chronos|tabpfn", request, re.I)
            and not re.search(r"do not use|not permitted|forbidden|禁止|不能用|不允许|不使用", request, re.I)):
        row["gaps"].append(
            "功能描述不能唯一确定预训练模型及版本。先核任务、模型标识、权重许可和版本校验值。"
            "先按首次可知时间画出输入和目标时点，再比较同一组目标上的传统基准。不得推断已有权重或替换指定模型。"
        )
    # Counterexamples may challenge the shortlist but must never vote on it.
    # The user can inspect a concrete change of assumptions without a second file.
    if row["work_review"] == "CANDIDATES":
        row["comparison_checks"] = shortlist_checks(row["comparison_order"])
    return row


def routing_resources():
    """Identify the parameter tables actually loaded in this process."""
    import delivery_type
    import transfer_rank

    import requested_quantity
    import decision_structure
    import quantity_families
    import request_context
    import reconcile_target
    import work_intent
    import active_objective
    import output_guides
    return dict(output_guides_sha256=output_guides.DIGEST,
                active_objective_sha256=active_objective.DIGEST,
                work_intent_sha256=work_intent.DIGEST,
                reconcile_target_sha256=reconcile_target.DIGEST,
                request_context_sha256=request_context.DIGEST,
                quantity_families_sha256=quantity_families.DIGEST,
                decision_structure_sha256=decision_structure.DIGEST,
                decision_structure_enabled=decision_structure.ENABLED,
                delivery_type_sha256=delivery_type.parameters()[-1],
                requested_quantity_sha256=requested_quantity.DIGEST,
                requested_quantity_enabled=requested_quantity.ENABLED,
                transfer_weights_sha256=transfer_rank.parameters()[-1],
                delivery_type_enabled=delivery_type.ENABLED,
                transfer_rank_enabled=transfer_rank.ENABLED)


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
    raw = None
    if 'clause_source' in problem:
        descriptor=problem['clause_source']
        if not isinstance(descriptor,dict) or not nonblank(descriptor.get('path')):
            raise ValueError('clause_source needs a registered UTF-8 source')
        rel=descriptor['path']
        registered=[f for f in files if f['path']==rel]
        if len(registered)!=1 or not problem.get('requirements'):
            raise ValueError('Declare a unique text source and its requirements first')
        raw_path=local(rel)
        data=raw_path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=registered[0]['sha256']:
            raise ValueError('Clause text changed. Rebuild the inventory before matching.')
        raw=inventory(data.decode('utf-8-sig'))
        if descriptor.get('text_sha256')!=raw['text_sha256']:
            raise ValueError('Clause index refers to different text')
        if 'locator_sha256'in descriptor and descriptor['locator_sha256']!=raw['locator_sha256']:
            raise ValueError('Clause boundaries or review flags changed. Reconcile locations and update the locator hash.')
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
    def transfers(parent):
        return any(m['card_id'] in SHARED_KERNELS.values()
                   for m in parent['comparison_order'])

    output = []
    for key, task in tasks.items():
        parents = [direct[n] for n in graph[key] if n not in coupled and
                   (direct[n]['kind'] in ('model', 'mixed') or transfers(direct[n]))
                   and not direct[n]['communication_output']]
        apply_trace = ((task.get('kind')=='model' and any(
            m['topic']=='route-work' for parent in parents for m in parent['comparison_order']))
            or (task.get('kind') in (None,'model') and any(map(transfers,parents))))
        output.append(task_routes(task, index, cards, parents) if parents and key not in coupled
                      and (task.get('kind') == 'analysis' or apply_trace) else direct[key])
    for row in output:
        key = row['task_id']
        row['depends_on'] = graph[key]
        row['affected_if_changed'] = [k for k in tasks if k != key and key in ancestors[k]]
        if key in coupled:
            row['gaps'].append('检测到耦合或循环，明确共同求解或反馈时序后再安排顺序')
    alignment=coverage(problem,output,raw)
    if alignment:warnings.extend(alignment['issues'])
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
            'method_relations_sha256':RULE_DIGEST, **routing_resources(),
            'task_routes_sha256':hashlib.sha256((LIBRARY/'assets/task-routes.json').read_bytes()).hexdigest(),
            'model':model_info, 'coupled_tasks':groups, 'unresolved':problem.get('unresolved',[]),
            'coverage':alignment,
            'warnings':warnings, 'tasks':output}


def brief(report):
    """A compact human view, never a substitute for the underlying task file."""
    lines = ['# MCM 逐问选模简报', '', '本次只筛选路线，采用前核题面、输入与验证依据。','']
    if 'problem_sha256' in report:
        lines.extend(['问题合同 SHA-256 为 ' + report['problem_sha256'], ''])
    else:
        lines.extend(['根据单独提供的题面初筛。尚未核验原始附件或冻结问题合同。',''])
        if report.get('shared_background'):
            lines.append('共同背景须逐项核对　'+report['shared_background'])
    for warning in report.get('warnings',[]):
        lines.append('- ' + warning)
    for unknown in report.get('unresolved',[]):
        lines.append('- 待核 ' + (human_text(unknown) or json.dumps(unknown, ensure_ascii=False)))
    if report.get('coverage'):
        c=report['coverage']
        lines.append('已登记且有相容任务的要求 %d / %d。此处只核对应关系，仍需读原题补查隐含要求。' % (
            c['assigned'],c['declared']))
    for row in report['tasks']:
        lines.extend(['', '## ' + row['task_id'] + '　' + human_text(row['request']), ''])
        standalone = 'source'in row
        if not standalone or row['deliverables']:
            lines.append('交付 ' + (human_text(row['deliverables']) or '待确认'))
        if not standalone or row['acceptance']:
            lines.append('验收 ' + (human_text(row['acceptance']) or '待确认'))
        if standalone:
            src=row['source']
            if row.get('draft_work'):
                from workplan import brief_lines
                lines.extend(brief_lines(row['draft_work']))
            if src['extraction_checks']:
                lines.append('保留孤立文字，需按原件核对顺序与归属。')
            if len(src['clauses'])>1:
                lines.extend('- '+t['id']+'（第 '+str(t['page'])+' 页）　'+t['text']
                             for t in src['clauses'] if t['state']=='REVIEW')
            if row['work_review']=='MANUAL_REVIEW' and row['physical_baselines']:
                lines.append('已识别局部物理关系。检查所列适用前提，先解题面足以确定的部分。')
            elif row['work_review']=='MANUAL_REVIEW':
                lines.append('请先独立推导关系。当前无直接可比较的路线。')
        if row.get('work_review') in ('REUSE','COMMUNICATION','INSUFFICIENT','MIXED_REVIEW'):
            lines.append('先核任务边界　'+{'REUSE':'按原口径复核或沿用','COMMUNICATION':'只交受众材料',
                         'INSUFFICIENT':'资料不足，先说明限制','MIXED_REVIEW':'分开计算与文稿'}[row['work_review']])
        if row.get('resource_review'):
            note = row['resource_review']
            lines.append('决策域待核　'+note['card_id']+'。核对原句的单位、目标和限制，表中系数需逐行绑定。')
            lines.append('原文线索　'+'、'.join(v['text'] for v in note['fragments']))
        if row.get('transfer_review'):
            z=row['transfer_review']
            lines.append('词项共现提出的条件候选　'+z['proposal']+'。此前首选　'+(z['previous_first'] or '无')+'。')
            lines.append('原文线索　'+'、'.join(q['text']for q in z['fragments'])+'。须从原文独立还原关系，不能当作验证结果。')
        if row.get('operator_review'):
            z = row['operator_review']
            lines.append('按所求量优先核验　' + z['card_id'] + '。此前首选　' + (z['previous_first'] or '无') + '。')
            lines.append('依据　' + '、'.join(q['text'] for q in z['fragments']) + '。核查　' + z['check'])
            if z['strength'] == 'conditional':
                lines.append('只由局部关系与用词共同提名，尚未证实必要条件。')
        if row.get('layout_review'):
            lines.append('格式核对　' + row['layout_review']['note'])
        if row.get('decision_structure'):
            z=row['decision_structure']
            lines.append('按离散约束优先核验　' + z['card_id'] + '　' + z['formulation'])
            lines.append('依据　' + '、'.join(q['text'] for q in z['fragments']) + '。核查　' + z['test'])
        if row.get('delivery_check'):
            lines.append('交付类型经补判。先核是否仅依照原件复查或成文，以及是否另有求解。')
        if row.get('forecast_mode') not in (None,'none'):
            lines.append('目标范围待核　'+row['mode_basis']['check'])
        if row.get('forecast_review')not in (None,'NOT_REQUESTED'):
            lines.append('预测条件　'+{'INSUFFICIENT':'现有时序证据不足，保留能回答的其他部分',
                'CLOCK_DECLARED':'已声明历史与时钟，仍须核对实际样本和验证窗',
                'CONDITIONAL':'可比较基准，实际历史和发布时间待核',
                'BRANCHES':'未来动作未定，各分支单报。核题设是否真的提供了每个分支的依据',
                'ELIGIBLE':'按题设可构造估计，未核实实际精度或采用资格',
                'CHECK_TARGET':'先辨认预测对象与数据来源'}[row['forecast_review']])
        if row.get('structure'):
            lines.append('数学重述（需对照原文） ' + row['structure'])
        if row.get('output_types'):
            lines.append('待交付的量 ' + '、'.join(row['output_types']))
        for entry in row.get('output_review',[]):
            if entry['status']=='NO_PRIMARY':
                lines.append('- 暂无直接主候选　'+entry['output']+'。核对有无更具体的替代路线或单独的交付缺口。')
        if row['depends_on']:
            lines.append('依赖 ' + '、'.join(row['depends_on']))
        if row['affected_if_changed']:
            lines.append('变化后复核 ' + '、'.join(row['affected_if_changed']))
        if row['communication_output']:
            lines.append('单列受众、篇幅、结论依据及行动建议。')
        lines.extend('- ' + issue for issue in row['gaps'] if not standalone or not
                     issue.startswith(('缺少 deliverables','缺少 acceptance','待确认 dependencies')))
        if row['physical_baselines']:
            lines.append('下列物理计算限于给定条件。逐项核实后才能用于结果。')
            for m in row['physical_baselines']:
                state = {'CONDITIONAL':'待核','REJECTED':'已排除','REVIEW':'可检验局部关系'}[m['disposition']]
                lines.append('- ' + m['card_id'] + '　' + m['name'] + '（' + state + '）')
        if row['mentions']:
            lines.append('题面提及 ' + '、'.join(row['mentions']) + '，需核指定、对照或禁用语境。')
        if row.get('independent_review'):
            from compare_choices import review_lines
            lines.extend(review_lines(row))
        if row.get('related_questions'):
            lines.extend(['','**相似问法，仅供检索**',''])
            for item in row['related_questions'][:3]:
                lines.append('- '+item['card_id']+'　'+item['examples']['zh'])
                lines.append('  '+item['examples']['en'])
                if item.get('verify_against_target'):
                    v=item['verify_against_target']
                    lines.append('  核对象　'+v['purpose']+'　风险　'+v['risk'])
            lines.append('')
        if row['comparison_order']:
            options = [m['name'] + ('（待核）' if m['disposition']=='CONDITIONAL' else '')
                       for m in row['comparison_order'][:3]]
            lines.append('可先比较 ' + '、'.join(options) + '。前提和对照见下文。')
        if row.get("span_review"):
            note = row["span_review"]
            lines.append("跨关系待核　" + note["card_id"] + "　" + "、".join(
                "“" + v["text"] + "”" for v in note["fragments"]))
            lines.append("这些片段来自不同关系，可作为查证方向。先核缺失前提和完整运算。")
        for c in row.get('comparison_checks', []):
            lines.append('首选与第 %d 项可怎样区分　%s / %s' % (c['position'],c['first'],c['alternative']))
            lines.append(c['check'])
        for item in row.get('math_evidence', []):
            if item.get('support',{}).get('scope')=='cross-checked cues':
                s = item['support']
                lines.append('对照候选　关系第 %d 条，定位 %d / %d 组。只供核查，不确认条件。' %
                             (s['relation_row'],s['confirmed_groups'],s['required_groups']))
                if 'missing_group' in s:
                    lines.append('缺少独立证据　请查这条关系中的第 %d 组条件。' % s['missing_group'])
            if item.get('support',{}).get('scope')=='conditional alternative only':
                support=item['support']
                lines.append('只找到部分关系　%d / %d 组线索。另查最低输入和缺失条件。' % (support['confirmed_groups'],support['required_groups']))
            lines.append('关系依据　'+item['card_id']+'　'+'、'.join('“'+v['text']+'”'for v in item['fragments']))
            lines.append('用于核对的关系　'+item['relation'])
            lines.append('首个检查　'+item['countercheck'])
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
    parser.add_argument('--related', action='store_true',help='Add local bilingual reading examples for --root')
    parser.add_argument('--compare',type=Path,help='Compare independently drafted method notes with the original --root screen')
    args = parser.parse_args()
    if (args.brief or args.related or args.compare) and (args.facts or args.outputs):
        parser.error('--brief, --compare and --related require --root')
    try:
        if args.outputs:
            data = route_index()
            rules = {r['id']: r for r in data['routes']}
            value = {k: [dict(topic=t,baseline=rules[t]['baseline']) for t in topics]
                     for k, topics in data['outputs'].items()}
        else:
            value = route_index()['facts'] if args.facts else review_project(args.root)
        if args.related or args.compare:
            catalog, fingerprint=read_data(LIBRARY/'assets/catalog.json')
            if value['catalog_sha256']!=fingerprint:
                raise ValueError('Method catalog changed during screening')
        if args.related:
            from related_questions import enrich
            enrich(value,catalog['cards'])
        if args.compare:
            from compare_choices import append_review
            append_review(value,catalog['cards'],args.compare)
        print(brief(value) if args.brief else json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (ValueError, KeyError, OSError, TypeError, RecursionError, RuntimeError) as exc:
        print(json.dumps(dict(status='ERROR', error=str(exc)), ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
