from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from bounded_panel import bounded_panel


def panel():
    x = np.arange(20.0)[:, None] * 2 + np.arange(25)
    return x, np.repeat(x[:, [-1]], 41, 1)


def test_closed_form_and_delay():
    x, r = panel()
    v = bounded_panel(x, r, bounds=(0, 200), delay=1)
    t = np.arange(2, 43)
    increments = 0.6 * 50 * (1 - np.exp(-t / 50))
    np.testing.assert_allclose(v["path"], r + np.minimum(2.0, increments), rtol=0, atol=1e-11)
    np.testing.assert_array_equal(v["steps"], t)
    assert v["capped"][:, -1].all() and not v["capped"][:, 0].any()
    assert np.all(v["terminal_penalty_bound"] <= 2.0)
    np.testing.assert_allclose(
        bounded_panel(x, r[:, :4], bounds=(0, 200), delay=1)["path"], v["path"][:, :4]
    )


@pytest.mark.parametrize("mult", [0.2, 2.0, 10.0])
@pytest.mark.parametrize("weight", [0.0, 0.15, 0.6, 1.0])
def test_unit_change_and_guarantee(mult, weight):
    x, r = panel()
    rng = np.random.default_rng(81)
    x += rng.uniform(-3, 3, x.shape)
    x[:2, :] = x[:2, [-1]]
    v = bounded_panel(x, r, bounds=(-5, 200), weight=weight, absolute_limit=1.4)
    w = bounded_panel(
        17.0 - mult * x[::-1],
        17.0 - mult * r[::-1],
        bounds=(17 - 200 * mult, 17 + 5 * mult),
        weight=weight,
        absolute_limit=1.4 * mult,
    )
    np.testing.assert_allclose(w["path"][::-1], 17.0 - mult * v["path"], rtol=1.0e-11, atol=1.0e-10)
    np.testing.assert_array_equal(v["path"][:2], r[:2])
    assert np.max(abs(v["path"] - r)) <= 1.4 + 1.0e-12
    if not weight:
        np.testing.assert_array_equal(v["path"], r)
    for y in (r, rng.normal(size=r.shape) * 20):
        extra = abs(y - v["path"]) - abs(y - r)
        for k, z in [
            ("mae_penalty_bound", extra.mean(1)),
            ("tail_penalty_bound", extra[:, -5:].mean(1)),
            ("terminal_penalty_bound", extra[:, -1]),
        ]:
            assert np.all(z <= v[k] + 1.0e-11)
            if y is r:
                np.testing.assert_allclose(v[k], z)


@pytest.mark.parametrize(
    "over",
    [
        dict(weight=True),
        dict(change_limit=np.inf),
        dict(weight=-1),
        dict(memory=60),
        dict(delay=-1),
        dict(absolute_limit=False),
        dict(weight=1.01),
        dict(bounds=(50, 52)),
    ],
)
def test_domains(over):
    x, r = panel()
    with pytest.raises(ValueError):
        bounded_panel(x, r, **(dict(bounds=(-3, 180)) | over))


def test_incomplete():
    x, r = panel()
    for z in (r[1:], r[:, 0], r[:, :0], r * float("nan"), r + 300, r.astype(bool)):
        with pytest.raises(ValueError):
            bounded_panel(x, z, bounds=(-5, 200))
    assert np.array_equal(r, bounded_panel(x, r, bounds=(-5, 200), change_limit=0)["path"])
