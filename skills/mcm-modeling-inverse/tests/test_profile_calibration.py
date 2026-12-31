"""Independent checks against bounded linear solves, analytic cases and nonlinear fits."""

import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import least_squares, lsq_linear

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from profile_calibration import profile_calibration as profile, _curve, _derivative


def apply(x, y, law="power", shape=(0.1, 3.0), a=(-4.0, 5.0), b=(0.01, 8.0), budget=1.0, **kw):
    kw.setdefault("sigma", np.ones(len(x)))
    return profile(x, y, law, shape, a, b, budget=budget, **kw)


@pytest.mark.parametrize("law", ["power", "rise", "decay", "gaussian", "sine"])
def test_curve_and_profile_against_bounded_scipy(law):
    rng = np.random.default_rng(79345)
    x = np.linspace(0.08, 5.0, 42)
    sigma = np.linspace(0.01, 0.055, len(x))
    y = 0.83 + 2.7 * _curve(x, 1.17, law) + rng.normal(size=len(x)) * sigma
    ans = apply(x, y, law, sigma=sigma, x_new=[0.005, 1.0, 5.0, 7.0])
    other = least_squares(
        lambda p: (p[0] + p[1] * _curve(x, p[2], law) - y) / sigma,
        [0.8, 2.3, 1.1],
        bounds=([-4, 0.01, 0.1], [5.0, 8, 3]),
        ftol=1e-13,
        xtol=1e-13,
        gtol=1e-13,
    )
    np.testing.assert_allclose(ans["parameters"], other.x, atol=3e-7, rtol=1e-7)
    assert ans["rss"] == pytest.approx(2 * other.cost, rel=1e-9)
    assert ans["rank"] == 3 and ans["dof"] == 39
    assert ans["status"] == "INTERIOR" and list(ans["outside"]) == [True, False, False, True]
    assert (ans["lower"] <= ans["predictions"]).all() and (ans["upper"] >= ans["predictions"]).all()
    p = ans["parameters"]
    k = p[-1]
    step = 3e-6
    num = (_curve(x, k + step, law) - _curve(x, k - step, law)) / (2 * step)
    np.testing.assert_allclose(_derivative(x, k, law, _curve(x, k, law)), num, rtol=2e-7, atol=1e-9)
    for i in [0, 35, 84, 151, 160]:
        t = ans["grid"][i]
        M = np.c_[np.ones(len(x)), _curve(x, t, law)] / sigma[:, None]
        opt = lsq_linear(M, y / sigma, bounds=([-4.0, 0.01], [5.0, 8.0]), tol=1e-13, method="bvls")
        np.testing.assert_allclose(2 * opt.cost, ans["profile"][i], rtol=1e-10)


def test_tight_interior_not_at_a_sample_and_support_endpoints():
    x = np.geomspace(0.1, 3.0, 20)
    y = 1.7 * x**1.35437
    z = apply(x, y, a=(0, 0), grid_points=17, budget=0.0125, x_new=[0.01, 1, 7])
    assert abs(z["parameters"][2] - 1.35437) < 3e-9
    assert z["rank"] == 2 and z["dof"] == 18 and z["rss"] < 1e-20
    left, right = z["shape_components"][0]
    for k in [left, right]:
        raw = x**k
        c = (raw @ y) / (raw @ raw)
        assert np.sum((c * raw - y) ** 2) == pytest.approx(z["level"], abs=1e-11)
    exact = apply(x, y, a=(0, 0), grid_points=17, budget=0)
    assert exact["shape_components"][0, 0] <= exact["parameters"][2] <= exact["shape_components"][0, 1]


def test_exact_rank_failure_distinguishes_replicates_from_identification():
    x = np.ones(12)
    z = apply(x, np.full(12, 4.0), a=(0, 5), b=(1, 6), x_new=[1.0, 2.0], budget=0.0)
    assert z["rank"] == 1 and z["scaled_condition"] is None
    assert {"FLAT", "RANK_DEFICIENT", "PROFILE_TOUCHES_BOUND"} <= set(z["flags"])
    np.testing.assert_allclose(z["shape_components"], [[0.1, 3.0]])
    np.testing.assert_allclose([z["lower"][0], z["upper"][0]], [4.0, 4.0])
    assert z["upper"][1] - z["lower"][1] > 19
    x = np.zeros(6)
    z = apply(x, np.ones(6), "rise", a=(1, 1), b=(1, 4), x_new=[0, 10])
    assert z["rank"] == 0 and "RANK_DEFICIENT" in z["flags"]
    assert z["upper"][1] >= 4.9999


def test_uncertainty_contains_the_conditional_envelope_and_box_edges():
    x = np.array([0.4, 0.7, 1.0, 1.1, 1.4])
    y = 0.3 + 1.1 * x**0.8
    z = np.array([0.3, 2.6])
    sig = np.array([0.2, 0.2, 0.8, 0.5, 0.7])
    result = apply(x, y, a=(0.2, 0.4), b=(0.97, 1.14), budget=1.0, x_new=z, sigma=sig, grid_points=41)
    rng = np.random.default_rng(411)
    a = rng.uniform(0.2, 0.4, 10000)
    b = rng.uniform(0.97, 1.14, 10000)
    tested = 0
    for k in result["support_grid"]:
        predictions = a[:, None] + b[:, None] * x**k
        ok = np.sum(((predictions - y) / sig) ** 2, axis=1) <= result["level"]
        vals = a[ok, None] + b[ok, None] * z**k
        assert np.all((vals >= result["lower"] - 1e-10) & (vals <= result["upper"] + 1e-10))
        tested += len(vals)
    assert tested > 1000


def test_unconstrained_ellipse_extrema_for_one_sampled_shape():
    x = np.linspace(0.1, 3.0, 20)
    y = -0.5 + 1.2 * x
    z = np.array([0.5, 1.1])
    fit = apply(
        x,
        y,
        shape=(0.2, 1.8),
        a=(-100.0, 100.0),
        b=(-100, 100),
        x_new=z,
        grid_points=17,
        budget=0.000001,
    )
    A = np.c_[np.ones(len(x)), x]
    C = np.c_[np.ones(len(z)), z]
    radius = np.sqrt(np.diag(C @ np.linalg.inv(A.T @ A) @ C.T) * fit["level"])
    assert np.all(fit["upper"] >= C @ [-0.5, 1.2] + radius - 1e-10)
    assert np.all(fit["lower"] <= C @ [-0.5, 1.2] - radius + 1e-10)


def test_multiple_aliases_and_coarse_grid():
    x = np.arange(1.0, 18.0)
    r = apply(
        x, 2 * np.sin(0.88 * x), "sine", shape=(0.05, 9.0), a=(0, 0), budget=0.001, grid_points=601
    )
    np.testing.assert_allclose(r["parameters"][1], 2.0, atol=1e-6)
    assert "MULTIPLE_COMPONENTS" in r["flags"]
    assert len(r["shape_components"]) == 2
    assert all(
        any(lo < val < hi for lo, hi in r["shape_components"]) for val in [0.88, 2 * np.pi + 0.88]
    )
    coarse = apply(x, 2 * np.sin(0.88 * x), "sine", shape=(0.01, 30.0), a=(0, 0), grid_points=35)
    assert "COARSE_OSCILLATIONS" in coarse["flags"]


def test_no_holdout_influence_and_scale_invariance():
    x = np.linspace(1.0, 4.0, 22)
    y = 2 + x**1.3 + 0.03 * np.sin(8 * x)
    f = apply(x, y, budget=0.01, x_new=[0.7, 1.3])
    g = apply(x, y, budget=0.01, x_new=[8.0, 13.0])
    assert np.array_equal(f["parameters"], g["parameters"])
    h = apply(
        x,
        10 * y,
        a=(-40.0, 50.0),
        b=(0.1, 80.0),
        sigma=10 * np.ones(len(x)),
        budget=0.01,
        x_new=[8.0, 13.0],
    )
    np.testing.assert_allclose(g["parameters"] * [10, 10, 1], h["parameters"], rtol=1e-7)
    np.testing.assert_allclose(g["shape_components"], h["shape_components"], rtol=1e-7)
    np.testing.assert_allclose(g["lower"] * 10, h["lower"], rtol=1e-7)


def test_limits_change_fit_and_cannot_be_described_as_data_identification():
    x = np.linspace(0.2, 3.0, 20)
    y = 7.0 + 8 * x**3
    fit = apply(x, y, shape=(1.0, 2.0), a=(0, 1), b=(0, 1), budget=0.5)
    np.testing.assert_allclose(fit["parameters"], [1.0, 1.0, 2.0])
    assert set(fit["active"]) == {"offset", "amplitude", "shape"}
    assert fit["status"] == "LIMITED" and "PROFILE_TOUCHES_BOUND" in fit["flags"]


@pytest.mark.parametrize(
    "change",
    [
        dict(x=[True, 2, 3]),
        dict(x=[1, 2, np.inf]),
        dict(x=[1, 2, 0]),
        dict(x=[1, 2, 3j]),
        dict(x=[1, 2]),
        dict(y=[1, np.nan, 2]),
        dict(y=[[1, 2, 3]]),
        dict(sigma=[1, 2]),
        dict(sigma=[1, -2, 3]),
        dict(sigma=[1, 0, 2]),
        dict(sigma=[1, 2, 1e-300]),
        dict(law="other"),
        dict(grid_points=True),
        dict(grid_points=9),
        dict(grid_points=47.0),
        dict(grid_points=10002),
        dict(a=(2, 1)),
        dict(shape=(0, 1)),
        dict(shape=(1, 1)),
        dict(b=(1,)),
        dict(b=(-np.inf, 3)),
        dict(budget=-0.1),
        dict(budget=True),
        dict(x_new=[1, np.nan]),
        dict(x_new=[0]),
        dict(law="rise", x_new=[-1]),
        dict(x=[1e150, 1e151, 1e152], shape=(2.0, 4.0)),
    ],
)
def test_bad_data(change):
    with pytest.raises(ValueError):
        apply(**(dict(x=[1, 2, 3], y=[2, 4, 6]) | change))
