from pathlib import Path
import sys
import numpy as np
import pytest
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from storage_chain import storage_chain


def run(**kw):
    return storage_chain(
        **(
            dict(
                discharge=[0, 1, 5],
                storage=[[0, 2, 10]],
                stage=[[-3, -2, 2]],
                inputs=[[3], [0], [0], [0]],
                duration=[1.0, 1.0, 1.0, 1.0],
            )
            | kw
        )
    )


def test_box_response_and_recession():
    r = run()
    truth = np.array([0, 1, 2 / 3, 4 / 9, 8 / 27])
    np.testing.assert_allclose(r["outflow"][:, 0], truth)
    np.testing.assert_allclose(r["stage"][:, 0], truth - 3)
    np.testing.assert_allclose(r["residual"], 0, atol=1e-13)
    np.testing.assert_allclose(r["local_residual"], 0, atol=1e-13)
    assert r["time"].tolist() == list(range(5))
    a = run(side=[[0, 1, 5]], lag=[0])
    assert a["outflow"][1, 0] == pytest.approx(0.75)


def test_nonlinear_variable_steps_against_nested_scalar_root():
    rate = np.array([0, 0.2, 1.1, 2.9, 6.2, 10.0, 20.0, 50.0])
    prefix = np.array([0, 0.5, 1.8])
    stock = np.array([i * rate**1.3 for i in (1.0, 3.0, 2.0)])
    head = 4 + stock * 0.7
    side = np.maximum(stock - 2, 0.0) * 0.6
    tau = np.array([0.0, 2.0, 0.1])
    flux = np.random.default_rng(38).uniform(0, 2, (40, 3))
    dt = np.geomspace(0.2, 3, len(flux))
    v = storage_chain(
        rate, stock, head, flux, dt, side=side, lag=tau, initial=prefix, side_initial=[0.0, 0.8, 0.0]
    )
    prev = np.array([np.interp(k, rate, u) for k, u in zip(prefix, stock)])
    old = np.array([0, 0.8, 0.0])
    for j, h in enumerate(dt):
        q = 0.0
        for i in range(3):
            amount = flux[j, i] + q

            def f(t):
                r = (tau[i] * old[i] + h * np.interp(t, rate, side[i])) / (tau[i] + h)
                return np.interp(t, rate, stock[i]) - prev[i] + r - old[i] - h * (amount - t)

            q = brentq(f, 0, rate[-1], xtol=1e-14)
            prev[i] = np.interp(q, rate, stock[i])
            old[i] = (tau[i] * old[i] + h * np.interp(q, rate, side[i])) / (tau[i] + h)
            assert q == pytest.approx(v["outflow"][j + 1, i], abs=1e-10)
            assert v["stage"][j + 1, i] == pytest.approx(4 + 0.7 * prev[i])
            assert old[i] == pytest.approx(v["side_storage"][j + 1, i], abs=1e-10)
    assert np.max(abs(v["residual"])) < 1e-11


def test_refinement_and_no_future_history():
    errors = []
    for n in [10, 20, 40, 80]:
        a = run(duration=[2 / n] * n, inputs=[[1.0]] * n)
        errors.append(abs(1 - np.exp(-1) - a["outflow"][-1, 0]))
        b = run(duration=[2 / n] * (n + 2), inputs=[[1.0]] * n + [[3.0], [0.0]])
        np.testing.assert_array_equal(a["outflow"], b["outflow"][: n + 1])
    assert np.all(np.diff(errors) < 0) and errors[0] > 7 * errors[-1]


def test_no_side_and_exact_boundaries():
    r = run(inputs=[[5], [5]], initial=[5], duration=[1.0, 5.0])
    assert np.all(r["outflow"] == 5)
    b = run(inputs=[[0]], duration=[1.0], side=[[0, 2, 10]], lag=[4.0], side_initial=[3])
    assert b["outflow"][-1, 0] > 0 and b["side_storage"][-1, 0] < 3


@pytest.mark.parametrize(
    "kw",
    [
        dict(storage=[[0, 1, 1]]),
        dict(stage=[[0, 0, 5]]),
        dict(discharge=[1, 2, 3]),
        dict(discharge=[0, False, 2]),
        dict(inputs=[[2], [3], [4], [300]]),
        dict(inputs=[[1, -1]]),
        dict(inputs=[0, 0]),
        dict(initial=[6]),
        dict(side_initial=[0]),
        dict(side=[[0, 0, 4]]),
        dict(lag=[0]),
        dict(lag=[-1], side=[[0, 1, 3]]),
        dict(lag=[0], side=[[0, 2, 1]]),
        dict(lag=[1], side=[[0, 2, 3]], side_initial=[4]),
        dict(duration=[1, 0, 2, 3]),
        dict(duration=[1, np.inf, 2, 3]),
        dict(duration=[1, 1, 1, 1e-19]),
        dict(stage=[[-1e308, 1e308, 1.1e308]]),
    ],
)
def test_fail_closed(kw):
    with pytest.raises(ValueError):
        run(**kw)
