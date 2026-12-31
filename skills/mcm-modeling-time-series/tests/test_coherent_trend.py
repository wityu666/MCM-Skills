"""Persistent changes, discontinuities and numerical checks."""
import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from coherent_trend import coherent_trend as trend


def example():
    return (np.array([1., 4., 10., 20.])[:, None] + np.arange(25))


def test_line():
    x = example()
    s = trend(x, 41, delay=2, bounds=(-100, 100))
    assert s["status"] == "SCENARIO"
    np.testing.assert_allclose(s["weight"], 1)
    np.testing.assert_allclose(s["path"], x[:, [-1]] + 10*(1-np.exp(-np.arange(3, 44)/10)))
    assert s["common_slope"] == pytest.approx(1.)


def test_no_direction():
    a = example()
    for x in [a * 0, a[:, [0] * 12 + [23] * 13],
              np.vstack((a, -a)), np.column_stack((a[:, :13], a[:, 11::-1]))]:
        z = trend(x, 41, bounds=(-100, 100))
        assert np.all(z["weight"] == 0)
        np.testing.assert_array_equal(z["path"], z["reference"]["path"])


def test_units_shift_prefix_and_point_limit():
    x = example()
    x[0, :] = 6.
    z = trend(x, 16, bounds=(-100, 100))
    assert 0 < z["weight"][1] < 1 and z["weight"][0] == 0
    prior = trend(4 - 0.3*x[::-1], 51, bounds=(-26, 34))
    np.testing.assert_allclose(4 - 0.3*z["path"], prior["path"][::-1, :16], atol=1e-11)
    a = trend(x, 10, delay=6, bounds=(-100, 100))
    np.testing.assert_allclose(z["path"][:, 6:], a["path"], atol=1e-14)
    for limit in (0., 0.2):
        u = trend(x, 41, bounds=(-100, 100), point_limit=limit)
        assert np.all(u["point_bound"] <= limit + 1.e-12)
        y = np.random.default_rng(52).uniform(-500, 500, u["path"].shape)
        extra = abs(u["path"] - y) - abs(x[:, [-1]] - y)
        assert np.all(extra <= limit + 1.e-12)
        assert np.all(extra.mean(1) <= u["mae_penalty_bound"] + 1.e-12)


def test_half_robustness():
    x = example()
    x[:, 12] += 11
    z = trend(x, 11, bounds=(0, 45))
    np.testing.assert_allclose(z["individual_slope"], 1)
    assert z["modified"].any()
    assert np.max(z["path"]) == 45


@pytest.mark.parametrize("a", [np.zeros((2, 9)), np.zeros((1, 24)), np.zeros((2, 257)),
                               np.full((3, 16), np.nan), np.arange(30), np.ones((2,18), bool)])
def test_reject(a):
    with pytest.raises(ValueError):
        trend(a, 5, bounds=(0, 10))


@pytest.mark.parametrize("h,d,cap", [(0,0,1),(1,True,0),(3,1,-1),(5,0,np.nan),(5,0,True)])
def test_bad_clock(h,d,cap):
    with pytest.raises(ValueError):
        trend(example(), h, bounds=(0,100), delay=d, point_limit=cap)
