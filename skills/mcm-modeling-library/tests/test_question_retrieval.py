"""Check independent shortlists, data-driven gates and local-only model selection."""

from pathlib import Path
import hashlib
import io
import json
import os
import subprocess
import sys

import pytest

LIB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIB / 'scripts'))
from intake import standalone
from related_questions import QuestionIndex, combined, examples
from query_models import route_index
from local_similarity import verify
import fetch_retriever
import local_similarity


CARDS = json.loads((LIB / 'assets/catalog.json').read_bytes())['cards']
TABLE = route_index()
SETTINGS = [
    (q['id'], next(k for k, v in TABLE['outputs'].items() if q['id'] in v), key)
    for q in TABLE['routes']
    for key in q.get('additional_conditions', [])
]


@pytest.mark.parametrize('topic,output,condition', SETTINGS)
def test_all_route_conditions_enforced(topic, output, condition):
    row = standalone(
        dict(text='Solve the stated problem.', output_types=[output], method_facts={condition: False}),
        related=True,
    )['tasks'][0]
    route = next(r for r in row['routes'] if r['topic'] == topic)
    affected = [c for c in route['candidates'] if c['role'] in ('candidate', 'baseline')]
    assert affected and all(TABLE['facts'][condition] in c['failed'] for c in affected)
    assert not set(m['card_id'] for m in row['reading_order']) & {c['card_id'] for c in affected}


@pytest.mark.parametrize(
    'text',
    [
        'Just check the reported total for these two estimates.',
        'Use the approved price. Write a one-page note for the public.',
        '请只核对已有排班，不用重算路线。',
        '请写一段给经理的通知，沿用已经确认的扩容方案。',
    ],
)
def test_no_reading_leakage_into_fixed_work(text):
    r = standalone(text, related=True)['tasks'][0]
    assert not r['related_questions'] and not r['reading_order']
    assert r['work_review'] in ('REUSE', 'COMMUNICATION')


def test_frozen_reading_is_not_candidate_adoption():
    t = 'How can we estimate the median and quartiles of a measured sample?'
    a = standalone(t)['tasks'][0]
    b = standalone(t, related=True)['tasks'][0]
    assert b['comparison_order'] == a['comparison_order'] and b['declared_facts'] == {}
    assert 'stat-empirical-summary' in [q['card_id'] for q in b['related_questions'][:3]]
    assert all(q['role'] == 'lookup_only' for q in b['related_questions'])
    assert b['reading_order'][0]['source'] == 'structured'
    order = [r['card_id'] for r in b['reading_order']]
    assert len(order) == len(set(order))
    assert standalone('zxqvunknown', related=True)['tasks'][0]['reading_order'] == []


def test_rejection_precedes_similarity_even_if_perfect_match():
    r = standalone(
        dict(
            text='Forecast weekly demand with a time series, but do not use ARIMA.',
            excluded_methods=['ts-ets'],
            method_facts={'complete_season': False, 'pretrained_allowed': False},
        )
    )['tasks'][0]
    idx = QuestionIndex(CARDS)
    denied = {'ts-ets', 'ts-arima', 'ts-seasonal-naive', 'ts-chronos3', 'ml-tabpfn4'}
    assert not idx.permitted(r) & denied
    v = {k: float(k in denied) for k in idx.cards}
    assert not denied & {q['card_id'] for q in idx.rank(r, v)}
    v['ts-arima'] = float('nan')
    with pytest.raises(ValueError):
        idx.rank(r, v)


def test_hash_seed_does_not_affect_rank():
    command = [
        sys.executable,
        '-B',
        str(LIB / 'scripts/intake.py'),
        '--related',
        '--text',
        'Classify observations given labeled examples.',
    ]
    a, b = (subprocess.check_output(command, env={**os.environ, 'PYTHONHASHSEED': k}) for k in ('42', '8'))
    assert a == b


def test_unavailable_model_is_not_substituted(tmp_path):
    with pytest.raises(ValueError):
        verify(tmp_path)
    r = subprocess.run(
        [
            sys.executable,
            '-B',
            str(LIB / 'scripts/intake.py'),
            '--text',
            'Check this.',
            '--local-model',
            str(tmp_path),
        ],
        capture_output=True,
    )
    assert r.returncode == 2 and json.loads(r.stderr)['status'] == 'ERROR'
    assert not list(tmp_path.iterdir())


def test_incomplete_or_repeated_example(tmp_path):
    path = tmp_path / 'bad.json'
    row = {'id': 'x', 'en': 'X', 'zh': '甲'}
    for rows in ([row, row], [dict(row, zh='')], [dict(row, foreign='other')]):
        path.write_text(json.dumps(dict(schema=1, examples=rows)))
        with pytest.raises(ValueError):
            examples(path)
    path.write_text(json.dumps(dict(schema=1, examples=[row])))
    with pytest.raises(ValueError):
        QuestionIndex(CARDS, path)


def test_only_explicit_verified_weight_fetch(tmp_path, monkeypatch):
    valid = b'synthetic'
    spec = {'test': (len(valid), hashlib.sha256(valid).hexdigest())}
    monkeypatch.setattr(local_similarity, 'FILES', spec)
    monkeypatch.setattr(fetch_retriever, 'FILES', spec)
    target = tmp_path / 'fresh'
    for bad in [b'', b'X' * 9, b'oversize artifact']:
        with pytest.raises(ValueError):
            fetch_retriever.fetch(target, lambda *args, **kw: io.BytesIO(bad))
        assert not target.exists()
    assert fetch_retriever.fetch(target, lambda *args, **kw: io.BytesIO(valid)) == local_similarity.REVISION
    assert verify(target) == target.resolve()
    with pytest.raises(ValueError):
        fetch_retriever.fetch(target, lambda *args, **kw: io.BytesIO(valid))
    (target / 'unapproved').write_bytes(b'x')
    with pytest.raises(ValueError):
        verify(target)
