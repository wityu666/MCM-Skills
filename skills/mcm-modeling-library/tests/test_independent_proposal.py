from pathlib import Path
import sys, json, copy
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from intake import standalone
from compare_choices import compare, review_lines
from match_tasks import brief

CARDS = json.loads((ROOT / 'assets/catalog.json').read_bytes())['cards']
PATH = ROOT / 'assets/independent-example.json'
T = 'Mass is 4 kg. Initial speed is 8 m/s. A constant 3 N opposes motion. Find when the speed first falls to 2 m/s.'
BASE = json.loads(PATH.read_bytes())[0]


def test_candidate_never_overwrites_screen():
    original = standalone(T, related=True, breakdown=True)
    revised = standalone(T, related=True, breakdown=True, compare_file=PATH)
    assert '首轮未列入主方法' in brief(revised) or '同一候选' in brief(revised)
    q = revised['tasks'][0].pop('independent_review')[0]
    import hashlib

    assert revised.pop('independent_source_sha256') == hashlib.sha256(PATH.read_bytes()).hexdigest()
    assert q['independent'] == BASE and q['card']['risk']
    assert original == revised
    assert q['status'] in ('CONDITIONS_OPEN', 'SAME_CARD', 'DIFFERENT')


def judge(t, method, **opts):
    doc = standalone(dict(text=t, **opts))
    note = dict(BASE, source=t, method=method)
    return compare(doc, CARDS, [note])[0]


@pytest.mark.parametrize(
    'text,method,opts,status',
    [
        ('只需校对已有表格的输出。', 'ts-arima', {}, 'NO_NEW_WORK'),
        ('Write a memo to the client.', 'custom', {}, 'NO_NEW_WORK'),
        ('Prove that the chosen solution is unique.', 'custom', {}, 'CUSTOM_REVIEW'),
        ('Forecast demand but do not use ARIMA.', 'ts-arima', {}, 'CONFLICT'),
        ('Which configuration works?', 'opt-ga', {'excluded_methods': ['opt-ga']}, 'CONFLICT'),
        ('Explore the process.', 'ts-chronos3', {}, 'CONFLICT'),
        ('Estimate a new point.', 'ml-knn', {'method_facts': dict(labels=False)}, 'CONFLICT'),
        ('Estimate output.', 'ts-arima', {'method_facts': dict(ordered_history=False)}, 'CONFLICT'),
        (
            'Give numerical results from a normal collision with a ball.',
            'mech-normal-impact',
            {},
            'SPLIT_OR_VERIFY',
        ),
    ],
)
def test_decision_has_an_explanation(text, method, opts, status):
    r = judge(text, method, **opts)
    assert r['status'] == status and r['checks']
    assert r['checks'][-1] in '\n'.join(review_lines(dict(independent_review=[r])))


@pytest.mark.parametrize(
    'problem',
    [
        {},
        None,
        'wrong type',
        {'method': 'imaginary'},
        {'task_id': 'missing'},
        {'source': 'invented input'},
        {'disproof': ''},
        {'target': '   '},
        {'unexpected': True},
    ],
)
def test_reject_unanchored_ambiguous_proposals(problem):
    original = standalone(T)
    snapshot = copy.deepcopy(original)
    with pytest.raises(ValueError):
        q = {**BASE, **problem} if isinstance(problem, dict) and problem else problem
        compare(original, CARDS, [q])
    assert snapshot == original
    with pytest.raises(ValueError):
        compare(original, CARDS, [BASE, BASE])


def test_reading_lens_exposes_real_forms_for_all_methods():
    assert all(c['mathematics']['core'] and c['failure_modes'][0] and c['verification'][0] for c in CARDS)
    q = standalone('Find the median of an observed sample.', related=True)['tasks'][0]
    assert q['related_questions'] and all(
        'relation' in r['verify_against_target'] for r in q['related_questions']
    )
    assert not any('verify_against_target' in c for c in q['comparison_order'])


def test_compare_file_is_not_accepted_with_duplicated_or_unbound_data(tmp_path):
    p = tmp_path / 'bad.json'
    for body in ('[]', '{"id":"x","id":"y"}', '[NaN]', '[] []', '[{"x":1}]'):
        p.write_text(body)
        with pytest.raises(ValueError):
            standalone(T, compare_file=p)
