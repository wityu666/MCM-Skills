"""Time, event identity, calibration separation and exact random controls."""
import importlib.util
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
import pytest

SCRIPT = Path(__file__).parents[1]/'scripts/event_alerts.py'
spec = importlib.util.spec_from_file_location('mcm_event_alerts', SCRIPT)
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)


def row(t, p=.9, hit=None, group='x', **kw):
    return dict(dict(group=group, at=t, p=p, hit_at=hit,
                     observed_until=t+4, terminal=False), **kw)


def demo():
    return dict(horizon=4, cooldown=4, cap=2, thresholds=[.3, .5, .7],
                validation=[row(1, .4), row(3, .8, 4)],
                test=[row(1, .6, 4, group='y'), row(5, .8, group='y')])


def test_early_false_alert_consumes_capacity_and_ties_choose_larger_cut():
    a = e.evaluate(**demo())
    assert a['validation']['cutoff'] == .7
    assert a['test']['hits'] == 0 and a['test']['missed'] == 1
    assert a['test']['issued'] == 1 and a['test']['false_alarms'] == 1
    assert a['test']['recall'] == 0 and a['test']['f1'] == 0
    assert a['test']['macro_brier'] == pytest.approx(.4)


def test_permuting_test_truth_cannot_move_cut_or_alert_times():
    d = demo()
    a = e.evaluate(**d)
    d['test'] = [row(5, .8, 6, group='y'), row(1, .6, group='y')]
    b = e.evaluate(**d)
    assert a['validation'] == b['validation']
    assert b['test']['hits'] == 1 and b['test']['lead_times'] == [1]
    assert e.schedule([(8, .99), (5, .7), (1, .7)], .7, 4, 2) == [1, 5]


def test_same_switch_once_and_same_timestamp_in_different_groups_distinct():
    rows = [row(1, hit=4), row(2, hit=4), row(2, hit=4, group='y')]
    a = e.score(rows, 4, .5, 1, 3)
    assert a['eligible_events'] == a['hits'] == 2
    assert a['issued'] == 3 and a['duplicate_alerts'] == a['false_alarms'] == 1
    assert a['expected_random_hits'] is None


def test_truncated_followup_is_not_negative_and_does_not_change_budget():
    truncated = row(1, observed_until=3)
    positive = row(2, hit=3, observed_until=3)
    a = e.score([truncated, positive], 4, .5, 1, 1)
    assert a['issued'] == a['unscored_alerts'] == a['censored_origins'] == 1
    assert a['precision'] is None and a['recall'] == 0
    assert a['expected_random_hits'] is None
    assert a['macro_brier'] == pytest.approx(.01)
    a = e.score([dict(truncated, terminal=True)], 4, .5, 1, 1)
    assert a['scored_origins'] == a['false_alarms'] == 1
    assert a['recall'] is None


def test_undefined_measures_and_zero_budget():
    a = e.score([row(1, observed_until=2)], 4, .5, 4, 0)
    for k in ('recall', 'precision', 'macro_brier', 'f1', 'expected_random_hits'):
        assert a[k] is None
    assert e.score([row(1, hit=5)], 4, .5, 4, 0)['expected_random_hits'] == 0


@pytest.mark.parametrize('gap', [1, 2, 4, 8])
def test_uniform_schedule_expectation_against_exhaustive_enumeration(gap):
    times = [0, 2, 4, 5, 8, 9, 16]
    y = [0, 0, 1, 1, 0, 1, 1]
    for n in range(8):
        sets = [s for s in combinations(range(len(y)), n) if
                all(times[b]-times[a] >= gap for a, b in zip(s, s[1:]))]
        if sets:
            expected = sum(sum(y[j] for j in s) for s in sets)/len(sets)
            assert e.random_hits(times, y, n, gap) == pytest.approx(expected)
        else:
            with pytest.raises(ValueError):
                e.random_hits(times, y, n, gap)


@pytest.mark.parametrize('rows', [
    [], [row(1), row(1)], [row(1, hit=1)], [row(2, hit=7)],
    [row(1, p=float('nan'))], [row(1, p=True)], [row(1, p=1.2)], [row(0, group=' ')],
    [row(3, observed_until=2)], [row(1, hit=4, observed_until=3)],
    [row(1, terminal=True, observed_until=2), row(2)], [dict(row(1), future=0)]])
def test_bad_rows_are_rejected(rows):
    with pytest.raises(ValueError):
        e.score(rows, 4, .5, 4, 1)


def test_mature_validation_and_disjoint_groups_required():
    for rows in ([row(1)], [row(1, hit=3, group='y')], [row(1, hit=3),row(2, observed_until=3)]):
        with pytest.raises(ValueError):
            e.evaluate(**dict(demo(), validation=rows))


def test_command_is_read_only_and_binds_source(tmp_path):
    src = tmp_path/'test.json'
    src.write_text(json.dumps(demo()))
    cmd = [sys.executable, '-B', str(SCRIPT), str(src)]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True, cwd=tmp_path)
    assert len(json.loads(result.stdout)['input_sha256']) == 64
    assert list(tmp_path.iterdir()) == [src] and json.loads(src.read_text()) == demo()
    src.write_text('{"cap":0,"cap":1}')
    assert subprocess.run(cmd, capture_output=True, cwd=tmp_path).returncode == 2
