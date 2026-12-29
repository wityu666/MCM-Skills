from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from path_audit import audit_paths


def sample(n=8):
    plan = [(u, j * 4, 'early' if j < n // 2 else 'late') for u in ['A', 'B', 'C'] for j in range(n)]
    return plan, [(u, t, 'scored', 3.0, 1.0) for u, t, m in plan]


def test_nonoverlap_and_blocks_use_time_not_surviving_row_number():
    p, r = sample()
    r[1] = ('A', 4, 'unissued', None, None)
    r[6] = ('A', 24, 'unscored', None, None)
    a = audit_paths(p, r, horizon=10, stride=4)
    b = audit_paths(reversed(p), reversed(r), horizon=10, stride=4)
    assert a == b and a['planned'] == 24 and a['issued'] == 23 and a['scored'] == 22
    assert a['status'] == 'DESCRIPTIVE_GAIN'
    assert a['checks']['nonoverlap']['expected_offsets'] == 3
    assert [q['n'] for q in a['checks']['nonoverlap']['subsets']] == [8, 8, 6]
    assert a['checks']['omit_unit']['minimum'] == 2


def test_missing_station_is_not_no_improvement():
    p, r = sample()
    rows = [v if v[0] != 'A' else ('A', v[1], 'unscored', None, None) for v in r]
    a = audit_paths(p, rows, horizon=8, stride=4)
    assert a['summary']['equal_unit_gain'] == 2 and a['summary']['absent'] == ['A']
    assert a['status'] == 'INCOMPLETE_SUPPORT'
    assert a['coverage'][0]['gain'] is None and a['checks']['omit_block']['positive'] is None


def test_average_positive_but_one_month_reverses_it():
    p, r = sample()
    a = audit_paths(p, [(u, t, 'scored', 5 if t < 16 else 1, 2) for u, t, _ in p], horizon=8, stride=4)
    assert a['summary']['equal_unit_gain'] == 1
    assert a['checks']['omit_block']['minimum'] == -1 and a['status'] == 'SENSITIVE'


def test_weak_group_does_not_vanish_behind_stable_mean():
    p, _ = sample()
    a = audit_paths(p, [(u, t, 'scored', 1 if u == 'B' else 6, 2) for u, t, _ in p], horizon=8, stride=4)
    assert a['worse'] == ['B'] and a['status'] == 'SOME_UNITS_WORSE'
    assert a['checks']['omit_unit']['minimum'] == 1.5


def test_no_truth_and_unrepresented_hours():
    p, r = sample()
    a = audit_paths(p, [(u, t, 'unscored', None, None) for u, t, _ in p], horizon=8, stride=4)
    assert a['status'] == 'NO_SCORE' and a['summary']['equal_row_gain'] is None
    assert a['checks']['nonoverlap']['absent_offsets'] == 2
    assert a['checks']['omit_block']['minimum'] is None
    a = audit_paths(p, r, horizon=1000000000, stride=4)
    assert a['checks']['nonoverlap']['absent_offsets'] == 249999992
    assert a['status'] == 'INCOMPLETE_SUPPORT'


@pytest.mark.parametrize(
    'kind',
    [
        'missing',
        'duplicate',
        'bad_unit',
        'duplicate_plan',
        'calendar',
        'stray',
        'zero',
        'nan',
        'boolean',
        'mixed',
        'off_grid',
        'negative',
        'empty',
    ],
)
def test_reject_unpaired_errors(kind):
    p, r = sample()
    if kind == 'missing':
        r.pop()
    if kind == 'duplicate':
        r.append(r[0])
    if kind == 'bad_unit':
        r[0] = (' A', 0, 'scored', 0, 0)
    if kind == 'duplicate_plan':
        p.append(p[0])
    if kind == 'calendar':
        p[0] = ('A', 0, 'other')
    if kind == 'stray':
        r.append(('D', 12, 'unissued', None, None))
    if kind == 'zero':
        r[0] = ('A', 0, 'unissued', 0, 0)
    if kind == 'nan':
        r[0] = ('A', 0, 'scored', float('nan'), 1)
    if kind == 'boolean':
        p[0] = ('A', False, 'early')
    if kind == 'mixed':
        r[0] = ('A', 0, 'scored', None, 1)
    if kind == 'off_grid':
        p[0] = ('A', 5, 'early')
    if kind == 'negative':
        r[0] = ('A', 0, 'scored', -1, 2)
    if kind == 'empty':
        p = []
    with pytest.raises(ValueError):
        audit_paths(p, r, horizon=8, stride=4)
