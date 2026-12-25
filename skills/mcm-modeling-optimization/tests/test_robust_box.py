"""Independent corner enumeration and split calibration -> robust cost integration."""
import itertools
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
import pytest


def load(name, family):
    script = Path(__file__).parents[2] / f'mcm-modeling-{family}/scripts/{name}.py'
    spec = spec_from_file_location(name, script)
    m = module_from_spec(spec)
    spec.loader.exec_module(m)
    return getattr(m, name)


robust = load('robust_box', 'optimization')
calibrate = load('conformal_box', 'statistics')


def test_signed_decisions_against_all_vertices_and_ties():
    plans = np.array([[1, -2, 0], [2, 0, 1], [2, 0, 1], [0, 0, 0]])
    low = [0, -1, -5]
    high = [1, 2, -3]
    r = robust(plans, low, high)
    costs = np.array(list(itertools.product(*zip(low, high)))) @ plans.T
    np.testing.assert_allclose(r['worst'], costs.max(axis=0))
    np.testing.assert_allclose(r['best'], costs.min(axis=0))
    np.testing.assert_array_equal(r['minimax_rows'], [1, 2])


def test_two_route_decision_reverses_after_joint_calibration():
    z = np.zeros((4, 2))
    cal = calibrate([[1, 0], [2, 0], [0, .3], [0, .4]], z, z, [[5, 6]], [[5, 6]],
                    scale=[1, .1], alpha=.4)
    plans = np.eye(2)
    result = robust(plans, cal['lower'][0], cal['upper'][0])
    assert np.argmin(plans @ [5, 6]) == 0
    assert result['minimax_rows'].tolist() == [1]
    np.testing.assert_allclose(result['worst'], [8, 6.3])
    assert result['scope'] == 'finite menu, cost uncertainty only'


@pytest.mark.parametrize('args', [([[1, 0]], [1], [1]), ([[1]], [4], [3]), ([[np.nan]], [1], [1]),
                                  ([[1]], [0], [float('inf')]), ([[1e308]], [1], [4])])
def test_uncalibrated_malformed_or_overflowing_inputs(args):
    with pytest.raises(ValueError):
        robust(*args)
