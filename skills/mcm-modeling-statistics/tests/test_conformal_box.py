"""Order-statistic checks for joint calibration, finite samples and scale changes."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
import pytest

spec = spec_from_file_location('conformal', Path(__file__).parents[1] / 'scripts/conformal_box.py')
m = module_from_spec(spec)
spec.loader.exec_module(m)
box = m.conformal_box


def test_exact_marginal_rank_by_holding_out_each_exchangeable_unit():
    # Use every possible test position of a fixed multiset with distinct scores.
    y = np.arange(1, 11)
    covered = []
    for i in range(len(y)):
        z = np.zeros(9)
        out = box(np.delete(y, i), z, z, [0], [0], alpha=.2)
        covered.append(out['lower'].item() <= y[i] <= out['upper'].item())
    assert sum(covered) == 8


def test_one_score_per_row_joint_coverage_and_scale():
    y = [[1, 0], [2, 0], [0, 60], [0, 80]]
    z = np.zeros((4, 2))
    out = box(y, z, z, [[3, 2]], [[5, 9]], alpha=.4, scale=[1, 20])
    # Row maxima 1,2,3,4. Third order statistic is 3.
    assert out['rank'] == 3 and out['radius'] == 3
    np.testing.assert_allclose(out['lower'], [[0, -58]])
    np.testing.assert_allclose(out['upper'], [[8, 69]])


def test_small_calibration_is_unbounded_not_clipped():
    q = box([1, 2], [0, 0], [0, 0], [0], [0], alpha=.05)
    assert q['status'] == 'UNBOUNDED' and q['rank'] == 3
    assert q['radius'] is None and q['lower'] is None and q['upper'] is None


def test_decimal_boundary_not_accidentally_rounded_up():
    z = np.zeros(99)
    for alpha, rank in [(.29, 71), (np.nextafter(.29, 0.), 72)]:
        assert box(np.arange(99), z, z, [0], [0], alpha=alpha)['rank'] == rank


def test_intervals_never_shrink_and_allow_ties():
    out = box([0, 0, 0, 0], [-1]*4, [1]*4, [-2], [3], alpha=.2)
    assert out['radius'] == 0 and out['lower'].item() == -2 and out['upper'].item() == 3


@pytest.mark.parametrize('invalid', [
    {'alpha': True}, {'alpha': 1}, {'alpha': 0}, {'scale': [0]}, {'scale': [1, 2]},
    {'new_upper': [-1]}, {'lower': [2, 2, 2]}, {'y': [1, np.inf, 2]},
    {'new_lower': [[0, 1]]}, {'y': [1, 2]}, {'upper': [1, 2, 1j]}])
def test_invalid_arrays_rejected_before_scoring(invalid):
    args = dict(y=[1, 2, 3], lower=[0]*3, upper=[1]*3, new_lower=[0], new_upper=[1], alpha=.3)
    args.update(invalid)
    with pytest.raises(ValueError):
        box(**args)
