"""Compare an independently justified mathematical choice with a preliminary screen.

Read-only second opinion. The order, card IDs, factual assertions and gates in
the first pass are never modified. No numerical result or authority to proceed
is inferred from a match.
"""

from pathlib import Path
import json
import hashlib

from query_models import unique_object, reject_constant, version_conflict, route_index
from task_scope import history_only
from math_evidence import EXTRA, VETO

KEYS = {'task_id', 'target', 'relation', 'method', 'source', 'baseline', 'disproof'}


def _load(data):
    value = json.loads(
        data.decode('utf-8-sig'), object_pairs_hook=unique_object, parse_constant=reject_constant
    )
    if not isinstance(value, list) or not value:
        raise ValueError('Use a nonempty array of independent method notes')
    return value


def compare(report, cards, choices):
    if not isinstance(choices, list) or not choices:
        raise ValueError('Provide independent notes first')
    index = {c['id']: c for c in cards}
    rows = {r['task_id']: r for r in report['tasks']}
    result = []
    seen = set()
    for note in choices:
        if (
            not isinstance(note, dict)
            or set(note) != KEYS
            or any(not isinstance(v, str) or not v.strip() or v != v.strip() for v in note.values())
        ):
            raise ValueError('Give one complete independent note per selected task and target')
        item = (note['task_id'], note['target'])
        key, cid = item[0], note['method']
        if key not in rows or item in seen:
            raise ValueError('Unknown task or repeated target')
        seen.add(item)
        row = rows[key]
        card = index.get(cid)
        if card is None and cid != 'custom':
            raise ValueError('Use a registered method ID or custom')
        if note['source'] not in (row.get('request') or ''):
            raise ValueError('Identify a literal passage from the original request for ' + key)
        hits = [m for r in row['routes'] for m in r['candidates'] if m['card_id'] == cid]
        primary = [m for m in row['comparison_order'] if m['card_id'] == cid]
        ranks = [j for j, m in enumerate(row['comparison_order'], 1) if m['card_id'] == cid]
        denied = [reason for m in hits for reason in m['failed']]
        declared = row['declared_facts']
        check = []
        if card:
            denied.extend(route_index()['facts'][v] for v in row.get('operation_conflicts', {}).get(cid, []))
            # A separate proposal cannot bypass a negative statement or
            # recast a solver/diagnostic as a mathematical justification.
            if cid=='sim-mm1' and (declared.get('finite_capacity') is True or VETO[cid].search(row['request'])):
                denied.append('先区分有限与无限等候空间，检查是否允许拒入及并行服务。')
            if cid in row.get('target_conflicts', {}):
                denied.append(row['target_conflicts'][cid])
            if row['excluded_methods'].get(cid):
                denied.append(row['excluded_methods'][cid])
            if version_conflict(row['request'], cid):
                denied.append('原题所指版本与库中实现不一致')
            if card['family'] == 'time-series' and (
                row['forecast_review'] == 'INSUFFICIENT' or history_only(row['request'])
            ):
                check.append('只能回看可识别的历史部分，不把它当未来预报。')
            if (
                card['family'] == 'time-series'
                and not primary
                and (declared.get('ordered_history') is False or declared.get('forecast_clock') is False)
            ):
                denied.append('有序历史或发布时间被否决，当前不能据此外推')
            if card['family'] in ('statistics', 'machine-learning', 'time-series') and declared.get(
                'continuous_mechanism'
            ):
                check.append('机理要求下只能作辅助对照，另列题目指定的演化关系。')
            if card['kind'] in ('solver', 'auxiliary'):
                check.append('只列了求解器或辅助工具。补决策变量、关系和目标。')
            if declared.get('integer_decisions') and cid == 'opt-lp':
                check.append('整数决策下松弛值只作界，仍需实际可行见证。')
            if not hits or all(m['role'] in ('lookup_only', 'mentioned') for m in hits):
                # Vetoes common to every reference of the card can also
                # be checked when the natural-language matcher missed it.
                instances = [
                    set(m['requires']) | set(r.get('additional_conditions', []))
                    for r in route_index()['routes']
                    for m in r['methods']
                    if m['card'] == cid and m.get('role') not in ('diagnostic', 'contrast', 'relaxation')
                ]
                invariant = set.intersection(*instances) if instances else set()
                invariant.update(EXTRA.get(cid, ()))
                if cid in ('sim-station-chain', 'stat-all-distinct') and VETO[cid].search(row['request']):
                    denied.append('原问的抽样或排队机制与该模型不相容。')
                if cid == 'mech-normal-impact' and declared.get('pivot_impact'):
                    invariant = (invariant - {'free_impact'}) | {'pivot_impact'}
                if cid in (
                    'ml-lstm',
                    'ml-rnn',
                    'ml-knn',
                    'ml-xgboost',
                    'ml-lightgbm',
                    'ml-svc',
                    'ml-random-forest',
                    'stat-logit',
                ):
                    invariant.add('labels')
                for fact in sorted(invariant):
                    if declared.get(fact) is False:
                        denied.append(route_index()['facts'][fact])
                    elif declared.get(fact) is None:
                        check.append('按独立材料核对　' + route_index()['facts'][fact])
            if cid in ('ts-chronos3', 'ml-tabpfn4') and declared.get('pretrained_allowed') is not True:
                denied.append('未确认题设允许预训练模型')
        fixed = row['work_review'] in ('COMMUNICATION', 'REUSE')
        missing = sorted({reason for m in hits for reason in m['missing']})
        if fixed:
            status = 'NO_NEW_WORK'
            check.append('本问只复核或转述。存在新计算时先另列任务。')
        elif denied:
            status = 'CONFLICT'
            check.append('保留原否决，复查声明和证据，不能借独立提名恢复。')
        elif (
            row['knowledge_gaps']
            or row['work_review'] in ('MIXED_REVIEW', 'INSUFFICIENT')
            or (
                not primary
                and any(
                    cid == m['card']
                    for r in route_index()['routes']
                    if r['id'] in {g['route'] for g in route_index()['gaps']}
                    for m in r['methods']
                )
            )
        ):
            status = 'SPLIT_OR_VERIFY'
            check.append('先拆出有足够证据的子问题，复核未满足的物理、预报或交付限制。')
        elif cid == 'custom':
            status = 'CUSTOM_REVIEW'
            check.append('给自建关系补上量纲、已知极限、独立实现或可行性检验。')
        elif primary:
            status = 'CONDITIONS_OPEN' if missing or check else 'SAME_CARD'
            check.append('相同卡号不能证明题意正确。用原题单位独立回代或求一个反例。')
        elif hits and all(m['role'] in ('support_only', 'diagnostic', 'relaxation', 'contrast') for m in hits):
            status = 'SUPPORT_ONLY'
            check.append('原入口只允许作对照、松弛或诊断，尚缺完整的主关系。')
        else:
            status = 'DIFFERENT'
            check.append('回到输出与关键约束。若独立推导更合适，保留检索漏项并说明选择理由。')
        card_check = None
        if card:
            card_check = dict(
                name=card['name'],
                purpose=card['purpose'],
                prerequisites=card['minimum_data'],
                assumptions=card['assumptions'],
                mathematics=card['mathematics']['core'],
                first_check=card['verification'][0],
                risk=card['failure_modes'][0],
            )
        result.append(
            dict(
                independent=note,
                screen_rank=ranks[0] if ranks else None,
                status=status,
                screen_roles=sorted({m['role'] for m in hits}),
                failed=list(dict.fromkeys(denied)),
                missing=missing,
                checks=check,
                card=card_check,
            )
        )
    return result


def append_review(report, cards, path):
    raw = Path(path).read_bytes()
    items = compare(report, cards, _load(raw))
    report['independent_source_sha256'] = hashlib.sha256(raw).hexdigest()
    for t in report['tasks']:
        t['independent_review'] = [q for q in items if q['independent']['task_id'] == t['task_id']]
    return report


def review_lines(row):
    labels = {
        'NO_NEW_WORK': '沿用或复核',
        'CONFLICT': '已否决或存在冲突',
        'SPLIT_OR_VERIFY': '先拆问或核前提',
        'CUSTOM_REVIEW': '自建关系待验',
        'CONDITIONS_OPEN': '同一候选，前提待核',
        'SAME_CARD': '同一候选，仍需验算',
        'SUPPORT_ONLY': '仅辅助',
        'DIFFERENT': '首轮未列入主方法',
    }
    lines = []
    for review in row.get('independent_review', []):
        n = review['independent']
        lines.extend(
            [
                '',
                '**独立推导与检索核对**　' + n['target'] + '　·　' + labels[review['status']],
                '原题依据　' + n['source'],
                '推导　' + n['relation'],
                '独立提名　' + n['method'],
                '简单基准　' + n['baseline'],
                '反例检验　' + n['disproof'],
            ]
        )
        if review['card']:
            lines.append('卡片适用对象　' + review['card']['purpose'])
            lines.append('需防止　' + review['card']['risk'])
        for k, title in [('failed', '未满足'), ('missing', '待核'), ('checks', '检查')]:
            lines.extend('- ' + title + '　' + msg for msg in review[k])
    return lines
