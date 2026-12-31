"""Publication cutoff, symmetry, stability and deliberately adverse outcomes."""

import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from panel_reversion import panel_reversion as pred, issue_panel


def sample():
    rng = np.random.default_rng(39187)
    return np.cumsum(rng.standard_normal((9, 25)), axis=1) + np.arange(9)[:, None] * 6 + 20


def test_against_independent_unscaled_recurrence():
    X = sample()
    for d in [0, 1, 3]:
        r = pred(X, 41, bounds=(0, 100), delay=d, pooling="spread")
        med = np.median(X, 0)

        def ar(z):
            y = z - z.mean()
            if not np.any(y[:-1]):
                return 0.
            p = (y[1:] @ y[:-1]) / (y[:-1] @ y[:-1])
            return min(0.98, max(0.0, p + 1.2 / len(z)))

        def path(z):
            v = ar(z)
            out = []
            u = 1.0
            equilibrium = z.mean() + v * (0.4 + 0.6 * v) * (z[-1] - z.mean())
            for _ in range(d + 41):
                u *= v
                out.append(z[-1] * u + (1.0 - u) * equilibrium)
            return np.array(out[d:])

        relative = X - med
        means = np.array([np.mean(x) for x in relative])
        noise = np.array([np.median(abs(np.diff(x))) for x in relative])
        w = means @ means / (means @ means + 3 * (noise @ noise))
        assert r["retention_floor"] == pytest.approx(w)
        for i, x in enumerate(relative):
            z = np.array([w + (1.0 - w) * ar(x) ** k for k in range(d + 1, d + 42)])
            expected = np.clip(path(med) + z * path(x), 0.0, 100.0)
            np.testing.assert_allclose(r["path"][i], expected, rtol=3e-13)


def test_equivariance_and_consistency():
    x = sample()
    args = dict(bounds=(0, 100))
    a = pred(x, 41, **args)
    b = pred(x, 16, **args)
    assert np.array_equal(a["path"][:, :16], b["path"])
    c = pred(x, 16, delay=1, **args)
    np.testing.assert_array_equal(c["path"], a["path"][:, 1:17])
    e = pred(x[::-1], 41, **args)
    np.testing.assert_allclose(e["path"][::-1], a["path"], atol=1e-12)
    f = pred(12.0 + x * 0.02, 41, bounds=(12.0, 14.0))
    np.testing.assert_allclose(f["path"], 12.0 + 0.02 * a["path"], atol=3e-13)
    g = pred(x, 41, point_limit=0, **args)
    assert np.all(g["path"] == x[:, [-1]])
    for p in [np.ones((3, 25)), np.broadcast_to([1.0, 2.0, 3.0], (25, 3)).T]:
        i = pred(p, 8, **args)
        np.testing.assert_array_equal(i["path"], np.repeat(p[:, [-1]], 8, axis=1))
    equal = np.tile(np.linspace(5.0, 8.0, 16), (5, 1))
    c = pred(equal, 7, **args)
    np.testing.assert_allclose(c["path"], np.tile(c["center"], (5, 1)))


def test_point_bounds_are_for_excess_loss_only():
    x = sample()
    for limit in [None, 0.1, 2.0]:
        r = pred(x, 41, bounds=(0, 100), point_limit=limit)
        w = r["path"]
        l = x[:, [-1]]
        rng = np.random.default_rng(721)
        for y in [np.zeros_like(w), np.full_like(w, 100.0), l, rng.uniform(-10, 120, w.shape)]:
            excess = np.abs(w - y) - np.abs(l - y)
            assert np.all(excess.mean(1) <= r["mae_penalty_bound"] + 1e-12)
            assert np.all(excess[:, -1] <= r["terminal_penalty_bound"] + 1e-12)
            assert np.all(excess.max(1) <= r["point_bound"] + 1e-12)
        np.testing.assert_allclose(np.abs(w - l).mean(1), r["mae_penalty_bound"])
        assert np.all(r["mae_penalty_bound"] > 0)
        if limit is not None:
            assert r["point_bound"].max() <= limit + 1e-10


def test_publication_isolation_and_non_survival():
    yrs = list(range(1900, 1925))
    dates = [i + 1 for i in yrs]
    x = sample().tolist()

    def issue(data=x, stamp=dates, ids=None, start=1900):
        return issue_panel(
            yrs,
            data,
            stamp,
            ids or list("abcdefghi"),
            origin=1921,
            horizon=5,
            length=15,
            comparable_since=start,
            bounds=(0, 100),
        )

    a = issue()
    r = a["forecast"]
    assert a["available_through"] == 1920 and a["latest_release"] == 1921 and a["delay"] == 1
    assert a["history_start"] == 1906 and a["first_target"] == 1922 and a["last_target"] == 1926
    for t in x:
        t[21:] = [999.0, None, float("nan"), -99.0]
    np.testing.assert_array_equal(issue()["forecast"]["path"], r["path"])
    x[1][8] = None
    u = issue()
    assert len(u["eligible"]) == 8 and u["missing"] == ["b"]
    assert issue(start=1907)["reason"] == "SCOPE_BREAK"
    late = dates.copy()
    late[13] = 1922
    assert issue(stamp=late)["reason"] == "PUBLICATION_GAP"
    late = dates.copy()
    late[9] = None
    with pytest.raises(ValueError):
        issue(stamp=late)
    late[9] = 1907
    with pytest.raises(ValueError):
        issue(stamp=late)
    for t in x[1:]:
        t[7] = None
    assert issue()["reason"] == "NO_PEERS"
    with pytest.raises(ValueError):
        issue(ids=["a"] * 9)
    with pytest.raises(ValueError):
        issue(ids=["n"])


@pytest.mark.parametrize(
    "kw",
    [
        dict(history=[list(range(12))]),
        dict(history=np.ones((2, 9))),
        dict(history=[[1] * 12, [True] * 12]),
        dict(history=np.full((5, 20), np.inf)),
        dict(history=np.arange(9)),
        dict(history=np.ones((2, 10, 1))),
        dict(history=np.full((4, 24), np.nan)),
        dict(bounds=(100, 0)),
        dict(bounds=(-1, 2)),
        dict(bounds=[0, np.inf]),
        dict(delay=True),
        dict(delay=-1),
        dict(delay=1.3),
        dict(horizon=False),
        dict(horizon=0),
        dict(horizon=2.0),
        dict(point_limit=-1.0),
        dict(point_limit=True),
        dict(point_limit=np.nan),
    ],
)
def test_no_partial_or_invalid_panel(kw):
    with pytest.raises(ValueError):
        pred(**(dict(history=sample(), horizon=10, bounds=(0, 100)) | kw))

def test_repeated_offsets_and_crossing_differential():
    x = np.vstack([np.arange(25)*.01+i for i in [-2.,0.,2.]])
    s = pred(x,41,bounds=(-10,10))
    assert s["cross_epoch_agreement"]==pytest.approx(1)
    assert s["retention_floor"]==pytest.approx(1)
    np.testing.assert_allclose(s["path"][2]-s["path"][0],4.)
    x[:,-8:]=x[::-1,:8].copy()
    z = pred(x,41,bounds=(-10,10))
    assert z["cross_epoch_agreement"]==pytest.approx(-1)
    assert z["retention_floor"]==0.
    a=pred(np.ones((4,12)),3,bounds=(-2,3))
    assert a["cross_epoch_agreement"] is None and a["retention_floor"]==0.
    with pytest.raises(ValueError):
        pred(x,41,bounds=(-10,10),pooling="best after test")
