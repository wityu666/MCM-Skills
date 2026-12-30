"""Retrieve related MCM question examples. This read-only route does not validate methods.

The standard-library ranking uses sparse word and character features in the
supplied bilingual examples, names and aliases. A separately requested local
embedding model can supply a second view. No data is sent to a service.
"""

import hashlib
from collections import Counter, defaultdict
from math import log, isfinite
from pathlib import Path
import json
import re
import unicodedata

from query_models import unique_object, reject_constant, version_conflict, route_index
from task_scope import history_only


ASSETS = Path(__file__).resolve().parents[1] / 'assets'
STOP = set(
    """a an and as at be being both by can compare consider could did do does each
either else every find for from get give given had has have how i if in include into is it its
let make may much my need of on one only or other our out per provide same see should show
so some such than that the their there these they this through to two us use using want we what
when where which who why will with without would you your first second new data model
result between many used also tell time previous next must all then after before under different
already report please assume determine calculate estimate explain asked following whether""".split()
)
IGNORE = set(
    '怎样 如何 能否 什么 多少 是否 哪些 可以 一个 一种 不同 哪个 比较 估计 给出 已知 需要 每个 根据 一次 使用 如果'.split()
)


def terms(text):
    """Word stems for English and short contiguous Chinese features. No digit matching."""
    src = unicodedata.normalize('NFKC', text).lower()
    tokens = set()
    words = []
    for word in re.findall(r"[a-z]{2,}|[\u3400-\u9fff]{2,}", src):
        if word.isascii():
            if word in STOP:
                continue
            if len(word) > 4 and word.endswith('ies'):
                word = word[:-3] + 'y'
            elif len(word) > 4 and word.endswith('s') and not word.endswith(('us', 'ss', 'is')):
                word = word[:-1]
            if word in STOP:
                continue
            tokens.add(word)
            words.append(word)
        else:
            for k in (2, 3):
                tokens.update(
                    word[j : j + k] for j in range(len(word) + 1 - k) if word[j : j + k] not in IGNORE
                )
    tokens.update(a + ' ' + b for a, b in zip(words, words[1:]))
    return tokens


def examples(path):
    raw = path.read_bytes()
    data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object, parse_constant=reject_constant)
    if not isinstance(data, dict) or data.get('schema') != 1 or not isinstance(data.get('examples'), list):
        raise ValueError('Use the bundled bilingual example index')
    rows = {}
    for q in data['examples']:
        if (
            not isinstance(q, dict)
            or set(q) != {'id', 'zh', 'en'}
            or not all(isinstance(v, str) and v.strip() == v and v for v in q.values())
            or not re.search(r'[\u3400-\u9fff]', q['zh'])
            or not re.search('[a-zA-Z]', q['en'])
            or q['id'] in rows
        ):
            raise ValueError('Missing or repeated question example')
        rows[q['id']] = q
    return rows, hashlib.sha256(raw).hexdigest()


class QuestionIndex:
    def __init__(self, cards, source=ASSETS / 'question-examples.json'):
        self.examples, self.sha = examples(source)
        self.cards = {c['id']: c for c in cards}
        if not self.cards or self.cards.keys() != self.examples.keys() or len(self.cards) != len(cards):
            raise ValueError('Catalog and example IDs disagree')
        self.by_term = defaultdict(list)
        n = len(self.cards)
        for key, c in self.cards.items():
            item = self.examples[key]
            a = terms(item['zh'] + ' ' + item['en'])
            b = terms(' '.join([c['name'], *c.get('aliases', []), c['purpose']]))
            for word in sorted(a | b):
                self.by_term[word].append((key, 1.0 if word in a else 0.62))
        self.idf = {w: log((1 + n) / (1 + len(v))) + 0.7 for w, v in self.by_term.items()}
        lengths = Counter()
        for term, items in sorted(self.by_term.items()):
            for key, w in items:
                lengths[key] += w * self.idf[term]
        self.lengths = {k: v**0.35 for k, v in lengths.items()}
        from math_evidence import EXTRA

        self.needed = defaultdict(set)
        for card_id, conditions in EXTRA.items():
            self.needed[card_id].update(conditions)
        self.restricted = set()
        for r in route_index()['routes']:
            for m in r['methods']:
                if m.get('role') in ('contrast', 'diagnostic', 'relaxation'):
                    continue
                self.needed[m['card']].update(m['requires'] + r.get('additional_conditions', []))
                if r['id'] in {v['route'] for v in route_index()['gaps']}:
                    self.restricted.add(m['card'])
        self.needed.update(
            {
                k: self.needed[k] | {'labels'}
                for k in (
                    'ml-xgboost',
                    'ml-lightgbm',
                    'ml-knn',
                    'ml-rnn',
                    'ml-lstm',
                    'ml-svc',
                    'stat-logit',
                    'ml-random-forest',
                    'ml-smote',
                )
            }
        )

    def lexical(self, text):
        scores = Counter()
        anchors = defaultdict(list)
        for w in sorted(terms(text)):
            for key, weight in self.by_term.get(w, ()):
                scores[key] += weight * self.idf[w] ** 1.25 / self.lengths[key]
                anchors[key].append(w)
        ranking = sorted(scores, key=lambda k: (-scores[k], k))
        return ranking, anchors

    def permitted(self, row):
        facts = row['declared_facts']
        request = row['request']
        blocked = set(row['excluded_methods'])
        blocked.update(row.get('operation_conflicts', {}))
        blocked.update(row.get('target_conflicts', {}))
        for r in row['routes']:
            blocked.update(
                m['card_id']
                for m in r['candidates']
                if m['disposition'] == 'REJECTED'
                or m['role'] in ('relaxation', 'contrast', 'diagnostic', 'support_only')
            )
        if (
            row['knowledge_gaps']
            or row['communication_output']
            or row['work_review'] not in ('MANUAL_REVIEW', 'CANDIDATES')
        ):
            return set()
        if row['output_types'] and not row['comparison_order']:
            # An explicitly scoped request with no admissible primary
            # must not be repopulated with plausible-looking alternatives.
            return set()
        if (
            row['routes']
            and not row['comparison_order']
            and any(x['disposition'] == 'REJECTED' for r in row['routes'] for x in r['candidates'])
        ):
            return set()
        actual = {c['card_id'] for c in row['comparison_order']}
        from math_evidence import VETO
        if facts.get('finite_capacity') is True:
            blocked.add('sim-mm1')
        for key in ('stat-all-distinct', 'sim-station-chain','sim-mm1'):
            if VETO[key].search(request):
                blocked.add(key)
        for k, c in self.cards.items():
            if version_conflict(request, k):
                blocked.add(k)
            needs = self.needed[k]
            if k == 'mech-normal-impact' and facts.get('pivot_impact'):
                needs = (needs - {'free_impact'}) | {'pivot_impact'}
            if any(facts.get(t) is False for t in needs):
                blocked.add(k)
            if k in self.restricted and k not in actual:
                blocked.add(k)
            if k in ('ml-tabpfn4', 'ts-chronos3') and (
                facts.get('pretrained_allowed') is not True or k not in actual
            ):
                blocked.add(k)
            if facts.get('continuous_mechanism') and c['family'] in (
                'time-series',
                'statistics',
                'machine-learning',
            ):
                blocked.add(k)
            if c['family'] == 'time-series' and (
                history_only(request)
                or row['forecast_review'] == 'INSUFFICIENT'
                or facts.get('ordered_history') is False
                or facts.get('forecast_clock') is False
            ):
                blocked.add(k)
            if c['family'] == 'machine-learning' and facts.get('labels') is False:
                if k not in (
                    'ml-dbscan',
                    'ml-kmeans',
                    'ml-hierarchical-clustering',
                    'ml-gaussian-mixture',
                    'ml-som',
                    'ml-fuzzy-cmeans',
                ):
                    blocked.add(k)
        if facts.get('integer_decisions') is True:
            blocked.add('opt-lp')
        return set(self.cards) - blocked

    def rank(self, row, dense=None, limit=5):
        if type(limit) is not int or not 1 <= limit <= 50:
            raise ValueError('Use a result limit between 1 and 50')
        allowed = self.permitted(row)
        if not allowed:
            return []
        raw, anchors = self.lexical(row['request'])
        lex = [k for k in raw if k in allowed]
        if dense is not None:
            if (
                not isinstance(dense, dict)
                or dense.keys() != self.cards.keys()
                or not all(
                    type(v) in (int, float) and isfinite(v) and -1.0001 <= v <= 1.0001 for v in dense.values()
                )
            ):
                raise ValueError('Malformed similarity array')
            semantic = sorted(allowed, key=lambda k: (-dense[k], k)) if terms(row['request']) else []
        else:
            semantic = []
        ranks = Counter()
        for scale, ids in [(1.0, lex), (0.95, semantic)]:
            for i, k in enumerate(ids[:20]):
                ranks[k] += scale / (5 + i)
        out = []
        for k in sorted(ranks, key=lambda i: (-ranks[i], i)):
            if len(out) == limit:
                break
            if (
                dense is None
                and len(anchors[k]) < 2
                and not any(len(w) >= 5 and self.idf[w] >= 4.5 for w in anchors[k])
            ):
                continue
            ex = self.examples[k]
            out.append(
                dict(
                    card_id=k,
                    name=self.cards[k]['name'],
                    role='lookup_only',
                    lexical_rank=lex.index(k) + 1 if k in lex else None,
                    embedding_rank=semantic.index(k) + 1 if semantic else None,
                    matched_terms=sorted(anchors[k], key=lambda w: (-self.idf[w], w))[:5],
                    examples={'zh': ex['zh'], 'en': ex['en']},
                    assumptions=self.cards[k].get('assumptions', [])[:2],
                )
            )
        return out


def combined(row, related, limit=10):
    """Reading order, not a proposed model. Never overwrite the structured screen.

    Prioritize two structural candidates, then alternate examples and
    remaining structural candidates. An explicit rejection cannot be overturned.
    """
    out = []
    for item in row['comparison_order'][:2]:
        out.append(dict(card_id=item['card_id'], source='structured', role=item['role']))
    seen = {t['card_id'] for t in out}
    queues = [iter(related), iter(row['comparison_order'][2:])]
    while len(out) < limit:
        old = len(out)
        for src, queue in zip(('question', 'structured'), queues):
            item = next((m for m in queue if m['card_id'] not in seen), None)
            if item is not None:
                out.append(dict(card_id=item['card_id'], source=src, role=item['role']))
                seen.add(item['card_id'])
                if len(out) == limit:
                    break
        if old == len(out):
            break
    return out[:limit]


def enrich(report, cards, model_path=None, limit=10):
    index = QuestionIndex(cards)
    if model_path is not None:
        from local_similarity import similarities

        results = similarities(index.examples, [x['request'] for x in report['tasks']], model_path)
    else:
        results = [None] * len(report['tasks'])
    for row, dist in zip(report['tasks'], results, strict=True):
        row['related_questions'] = index.rank(row, dist, limit)
        row['reading_order'] = combined(row, row['related_questions'])
        # These mathematical links are reading cues, never dispatches.
        for hit in row['related_questions']:
            c = index.cards[hit['card_id']]
            hit['verify_against_target'] = dict(
                purpose=c['purpose'],
                minimum_data=c['minimum_data'],
                relation=c['mathematics']['core'],
                risk=c['failure_modes'][0],
                test=c['verification'][0],
            )
    report['retrieval'] = dict(
        examples_sha256=index.sha,
        examples=len(index.examples),
        mode='sparse' if model_path is None else 'sparse_plus_multilingual_e5_small',
        scope='Related reading only. No change to comparison_order, work_review or method_facts.',
    )
    return report
