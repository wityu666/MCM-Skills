"""Physical coordinates, grouping, extrapolation and degeneracy in age-response curves."""

from pathlib import Path
import sys

import numpy as np
import pytest
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from maturity_profile import maturity_profile

T = np.array([1.0, 3.0, 4.0, 8.0, 14.0, 28.0])
BASE = dict(
    reference=28.0,
    exponent=0.5,
    shape_bounds=(0.01, 1.7),
    amplitude_bounds=(0.0, 100.0),
    budget=0.5,
)


def fit(t, y, z=(4.0, 28.0, 50.0), **kwargs):
    return maturity_profile(t, y, z, **(BASE | kwargs))


@pytest.mark.parametrize("q", [0.25, 0.5, 1.0, 1.5])
def test_full_curve_against_original_scale(q):
    z = np.array([0.7, 5.0, 10.0, 28.0, 35.0, 79.0, 370.0])
    response = lambda p, t: p[0] * np.exp(p[1] * (1 - (28.0 / t) ** q))
    y = response([42.0, 0.37], T) + np.array([0.02, 0.05, 0.25, 0.1, -0.3, 0.04])
    result = fit(T, y, z, exponent=q)
    independent = least_squares(
        lambda p: response(p, T) - y,
        [38.0, 0.24],
        bounds=([0.0, 0.01], [100.0, 1.7]),
        x_scale="jac",
    )
    np.testing.assert_allclose(result["parameters"], independent.x, rtol=2.0e-6)
    np.testing.assert_allclose(
        result["predictions"], response(independent.x, z), rtol=2e-5, atol=1e-6
    )
    assert result["predictions"][3] == pytest.approx(result["parameters"][0])
    assert np.max(result["predictions"]) < result["limiting_response"]
    np.testing.assert_array_equal(result["outside"], [1, 0, 0, 0, 1, 1, 1])
    assert (
        result["rank"] == 2
        and result["dof"] == 4
        and result["flags"] == ["OUTSIDE_OBSERVED_AGE"]
    )
    assert np.all(result["lower"] <= result["predictions"]) and np.all(
        result["upper"] >= result["predictions"]
    )


def test_replicates_order_and_unit():
    t = np.array([7.0, 7.0, 14.0, 5.0, 28.0, 5.0])
    y = np.array([11.0, 19.0, 22.0, 8.0, 25.0, 12.0])
    p = fit(t, y)
    assert p["dof"] == 2
    np.testing.assert_array_equal(p["means"], [10, 15, 22, 25])
    np.testing.assert_array_equal(p["replicates"], [2, 2, 1, 1])
    np.testing.assert_array_equal(p["last_observed"], [25] * 3)
    a = fit(t[::-1] / 7, y[::-1], np.array([4.0, 28.0, 50.0]) / 7, reference=4.0)
    b = fit([5.0, 7.0, 14.0, 28.0], [10, 15, 22, 25])
    np.testing.assert_allclose(a["predictions"], p["predictions"], rtol=2.0e-7)
    np.testing.assert_allclose(b["parameters"], p["parameters"], rtol=1.0e-10)


def test_two_points_and_boundaries():
    p = fit([2.0, 8.0], [2.0, 4.0], [3.0])
    assert "NO_RESIDUAL_DF" in p["flags"] and p["status"] == "LIMITED"
    z = fit([2.0, 4.0, 8.0], [5.0, 7.0, 9.0], [7.0, 6.0], amplitude_bounds=(0.0, 4.0))
    assert "ACTIVE_BOUND" in z["flags"] and 4 >= z["parameters"][0]
    s = fit([2.0, 4.0, 8.0], [0.0] * 3, [2.0])
    assert "RANK_DEFICIENT" in s["flags"] and s["limiting_response"] == 0


def test_unordered_future_does_not_change_fit():
    p = fit(T, [2.0, 4.0, 5.0, 8.0, 9.0, 13.0], [1.0])
    z = fit(T, [2.0, 4.0, 5.0, 8.0, 9.0, 13.0], [50.0, 1.0, 50.0])
    assert p["status"] == "INTERIOR"
    np.testing.assert_array_equal(p["parameters"], z["parameters"])
    assert z["predictions"][0] == z["predictions"][2]
    assert p["rss"] == z["rss"]


@pytest.mark.parametrize(
    "options",
    [
        dict(t=[1.0, 1.0, 1.0]),
        dict(t=[0.0, 1.0, 2.0]),
        dict(t=[np.nan, 1.0, 2.0]),
        dict(t=[True, 1.0, 2.0]),
        dict(t=[0.00001, 1.0, 2.0], exponent=15.0),
        dict(y=[0.0, -1.0, 4.0]),
        dict(y=[0.0, 1.0]),
        dict(y=[1.0, 2.0, np.inf]),
        dict(z=[]),
        dict(z=[1.0, 0.0]),
        dict(z=[True]),
        dict(reference=False),
        dict(exponent=0.0),
        dict(exponent=np.inf),
        dict(amplitude_bounds=(-1.0, 5.0)),
        dict(shape_bounds=(0.0, 0.4)),
        dict(amplitude_bounds=(5.0, 5.0)),
        dict(budget=-1.0),
        dict(grid_points=1),
        dict(shape_bounds=(0.5, 0.1)),
    ],
)
def test_invalid_inputs(options):
    with pytest.raises(ValueError):
        fit(**(dict(t=[1.0, 2.0, 3.0], y=[3.0, 4.0, 5.0]) | options))
