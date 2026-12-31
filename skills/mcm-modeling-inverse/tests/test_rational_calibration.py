from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from rational_calibration import rational_calibration, support_gaps, _margin


def data(k=31):
    x = np.linspace(-0.9, 1.0, k)
    p = np.array([1.0, 0.7, -0.6, 0.3, -0.4, 0.3, 0.15])
    s = np.linspace(0.9, 1.1, k)
    y = np.polyval(p[:4][::-1], x) / np.polyval(np.r_[1.0, p[4:]][::-1], x)
    return x, y, p, s


def test_cubic_shift_and_holdout_independence():
    x, y, p, s = data()
    a = rational_calibration(x, y, [0.8 * p, p * 1.3], sigma=s, x_new=[0.5, 1.4])
    b = rational_calibration(x, y, [0.8 * p, p * 1.3], sigma=s, x_new=[100.0])
    np.testing.assert_allclose(a["parameters"], p, atol=1e-8)
    np.testing.assert_array_equal(a["parameters"], b["parameters"])
    assert a["rank"] == 7 and a["dof"] == 24
    assert len(a["attempts"]) == 4 and all(t["eligible"] for t in a["attempts"])
    assert a["support"]["outside"].tolist() == [False, True]
    assert "EXTRAPOLATION" in a["flags"] and "POLE_RISK" not in a["flags"]
    assert 0 < a["denominator_margin"] <= 1


def test_positive_ends_do_not_exclude_an_interior_pole():
    assert _margin(np.array([-2.0, 1.0, 0.0]), 0, 2) == 0
    assert _margin(np.array([-4.0, 3.0, 0.0]), 0, 2) == 0
    x, y, p, s = data()
    a = rational_calibration(x, y, [p], sigma=s, x_new=[0.1, -15.0])
    assert a["predictions"] is None and "POLE_RISK" in a["flags"]
    assert a["rss"] < 1e-20


def test_residual_se_check():
    x, y, p, s = data(75)
    r = rational_calibration(x, y + 0.0005 * np.sin(15 * x), [p], sigma=s, x_new=[0.0])
    M = np.vander(x, 4, increasing=True)
    denom = 1 + M[:, 1:] @ r["parameters"][4:]
    J = np.c_[M, -M[:, 1:] * r["fitted"][:, None]] / (denom * s)[:, None]
    C = np.linalg.inv(J.T @ J) * r["rss"] / 68
    np.testing.assert_allclose(r["standard_errors"], np.sqrt(np.diag(C)), rtol=1.0e-7)


def test_underdetermined_and_df():
    z = np.arange(10.0)
    q = rational_calibration(z, np.ones(10), [[1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]], sigma=z + 1)
    assert "RANK_DEFICIENT" in q["flags"] and q["standard_errors"] is None
    x, y, p, s = data(7)
    a = rational_calibration(x, y, [p], sigma=s)
    assert "NO_RESIDUAL_DF" in a["flags"] and a["standard_errors"] is None
    a = rational_calibration(x, y, [[1, 1, 1, 1, -1, 0, 0]], sigma=s)
    assert a["status"] == "NO_ADMISSIBLE_FIT" and a["parameters"] is None


def test_unsampled_peak_in_a_locally_fine_design():
    x = [0, 8, 16, 24, 32, 40, 41, 42, 51, 52, 53, 61, 69, 77]
    y = [0, 16, 45, 51, 78]
    r = support_gaps(x + [24, 0, 77], y)
    assert r["distinct"] == len(x)
    assert r["outside"].tolist() == [0, 0, 0, 0, 1]
    assert r["exact"].tolist() == [1, 1, 0, 1, 0]
    assert r["wide"].tolist() == [0, 0, 1, 0, 0]
    assert not any(r["global_gap"])
    assert r["local_typical"][2] == 1 and r["spacing"][2] == 9
    s = support_gaps([1, 1, 1], [0, 1])
    assert s["typical"] is None and not any(s["wide"])
    assert s["outside"].tolist() == [1, 0]


@pytest.mark.parametrize(
    "bad", ["coeff", "nan", "negative", "empty", "support", "pole", "count", "logical", "grid", "level"]
)
def test_invalid(bad):
    x, y, p, s = data()
    kw = dict(x=x, y=y, sigma=s, starts=[p])
    if bad == "coeff":
        kw["starts"] = [p[:5]]
    if bad == "nan":
        kw["x_new"] = [np.nan]
    if bad == "negative":
        s[3] = -0.5
    if bad == "empty":
        kw["starts"] = []
    if bad == "support":
        kw["x"] = np.repeat(x[2], len(x))
    if bad == "pole":
        kw["margin"] = 0.0
    if bad == "count":
        kw["y"] = y[:-1]
    if bad == "logical":
        kw["starts"] = [[True] + list(p[1:])]
    if bad == "grid":
        kw["grid_factor"] = 0.1
    if bad == "level":
        kw["margin"] = True
    with pytest.raises(ValueError):
        rational_calibration(**kw)
