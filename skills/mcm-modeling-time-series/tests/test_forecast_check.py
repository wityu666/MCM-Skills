"""Availability, delay, no target leakage, matched folds and quantile scoring."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

spec = spec_from_file_location('forecast', Path(__file__).parents[1] / 'scripts/forecast_check.py')
m = module_from_spec(spec)
spec.loader.exec_module(m)


def test_delayed_labels_shift_both_forecasters_and_never_pass_target():
    calls = []

    def fake(history, steps):
        calls.append((history, steps))
        return [[i, i+1, i+2] for i in range(steps)]

    y = [10, 20, 30, 40, 50, 60, 70, 80]
    result = m.evaluate(y, range(2, 10), [4, 5], 2, 3, predictor=fake)
    assert calls == [((10, 20, 30), 4), ((10, 20, 30, 40), 4)]
    assert [r['seasonal'] for r in result['rows']] == [30, 10, 40, 20]
    assert [r['p50'] for r in result['rows']] == [3, 4, 3, 4]
    assert result['overlap'] and result['by_horizon'][0]['n_origins'] == 2


def test_held_out_target_cannot_change_same_origin_predictions():
    def forecast(history, horizon):
        return [[history[-1]] * 3] * horizon
    args = dict(known_at=range(6), origins=[3], horizon=2, period=2, predictor=forecast)
    a, b = [m.evaluate([4, 5, 6, 7, *tail], **args) for tail in ([8, 9], [1000, 2000])]
    for col in ['naive', 'seasonal', 'p50']:
        assert [r[col] for r in a['rows']] == [r[col] for r in b['rows']]
    assert a['by_horizon'] != b['by_horizon']


def test_width_pinball_and_coverage_use_the_correct_horizon():
    def fake(history, steps):
        return [[1, 2, 4], [10, 12, 13]]
    out = m.evaluate([1, 2, 3, 15], range(4), [1], 2, 1, predictor=fake)
    a, b = out['by_horizon']
    assert a['empirical_coverage_80'] == 1 and b['empirical_coverage_80'] == 0
    assert a['mean_width_80'] == 3 and a['p10_pinball'] == pytest.approx(.2)
    assert b['candidate_mae'] == 3 and b['p90_pinball'] == pytest.approx(1.8)


def test_default_baselines_need_no_weights_and_do_not_claim_a_candidate():
    out = m.evaluate([1, 2, 1, 2, 1, 2], range(6), [1, 3], 2, 2)
    assert not out['overlap'] and all(r['seasonal_mae'] == 0 for r in out['by_horizon'])
    assert all('candidate_mae' not in r for r in out['by_horizon'])


@pytest.mark.parametrize('change', [
    {'known_at': [0, 2, 1, 3, 4]}, {'known_at': [0, 4, 2, 3, 4]},
    {'origins': [2, 2]}, {'origins': [4]}, {'origins': [0]},
    {'values': [1, 2, 3, None, 6]}, {'period': True}, {'horizon': 0},
    {'predictor': lambda *args: [[2, 1, 3]]}, {'predictor': lambda *args: []}])
def test_bad_inputs_cannot_hide_misalignment(change):
    args = dict(values=[1, 2, 3, 4, 5], known_at=range(5), origins=[2], horizon=1, period=2)
    args.update(change)
    with pytest.raises(ValueError):
        m.evaluate(**args)


def test_wrong_local_weight_is_rejected_before_optional_import(tmp_path):
    (tmp_path / 'config.json').write_text('{}')
    with pytest.raises(ValueError, match='revision'):
        m.offline_tiny(tmp_path)
