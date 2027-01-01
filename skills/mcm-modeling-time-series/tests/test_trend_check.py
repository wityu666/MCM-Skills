from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from trend_check import trend_check
from stable_paths import annual_path

X = np.arange(20)[:, None]*10 + np.arange(25.)
REF = np.repeat(X[:, -1:], 41, axis=1)
B = (-100., 500.)


def test_linear_support_cap_and_delay():
    r = trend_check(X, REF, bounds=B, delay=1)
    t = np.arange(2., 43.)
    damp = np.array(annual_path(X[0],42,bounds=B)["path"])[1:] - X[0,-1]
    d = .35*np.minimum(t/18,1)*(.5*t+.5*damp)
    assert r["status"] == "SCENARIO"
    assert r["persistence"] == r["increments"] == r["agreement"] == 1
    assert np.array_equal(r["steps"], t)
    assert (r["trend_support"]==1).all() and not r["level_support"].any()
    np.testing.assert_allclose(r["proposal"], REF+d)
    np.testing.assert_allclose(r["path"], REF+d*min(1,7./max(d)))
    assert tuple(r["metrics"]) == ("maximum","path","last_block","endpoint")
    assert (r["bound"] <= r["allowance"]).all()


@pytest.mark.parametrize("h", [1,3,5,9,16,41])
@pytest.mark.parametrize("caps", [(1.,1.,1.,1.), (7.,2.,1.,.25), (0.,0.,0.,0.)])
def test_penalty_inequalities_and_order(h,caps):
    rng = np.random.default_rng(70+h)
    x = rng.normal(0., 1., (51,25)).cumsum(axis=1)
    x[0] = .056
    ref = np.repeat(x[:, -1:], h, axis=1)
    ref[0] = 10.
    y = rng.normal(5., 3., ref.shape)
    s = trend_check(x, ref, bounds=B, caps=caps)
    scale = abs(np.diff(x, axis=1)).mean(1)
    np.testing.assert_array_equal(s["allowance"],scale[:,None]*caps)
    assert s["fraction"][0] == 0 and np.array_equal(s["path"][0],ref[0])
    np.testing.assert_allclose(s["path"], ref+s["fraction"][:,None]*(s["proposal"]-ref))
    gap = abs(s["path"]-ref)
    cost = abs(y-s["path"])-abs(y-ref)
    for j,m in enumerate([lambda z:z.max(1),lambda z:z.mean(1),lambda z:z[:,-5:].mean(1),lambda z:z[:,-1]]):
        np.testing.assert_allclose(m(gap),s["bound"][:,j])
        assert (m(cost) <= s["bound"][:,j]+1.e-12).all()
        assert (s["bound"][:,j] <= s["allowance"][:,j]).all()
    order=rng.permutation(len(ref))
    np.testing.assert_allclose(trend_check(x[order],ref[order],bounds=B,caps=caps)["path"],s["path"][order])


def test_flat_and_reversing_panels():
    const = np.full((6,25),.056)
    y = np.full((6,8), .5)
    f = trend_check(const,y,bounds=(0,1))
    assert not f["fraction"].any() and np.array_equal(f["path"], y)
    x=np.tile(np.r_[np.tile([-1.,1.],12), 0.], (5,1))
    ref=np.full((5,18), 2.)
    p = trend_check(x,ref,bounds=B)
    # The end differs from the start by one over total variation 47.
    assert (p["trend_support"]==0).all()
    level = 1.-1./(47.*.40)
    np.testing.assert_allclose(p["level_support"], level)
    np.testing.assert_allclose(p["path"][:,-1], 2.-.5*level)


def test_units_and_splitting_the_clock():
    a=trend_check(X,REF,bounds=B,caps=(3,1,.7,.4))
    b=trend_check(X*3+500,REF*3+500,bounds=(200.,2000.),caps=(3,1,.7,.4))
    np.testing.assert_allclose(3*a["path"]+500,b["path"])
    r=trend_check(X,REF[:,:5],bounds=B)
    z=trend_check(X,REF[:,:4],bounds=B,delay=1)
    np.testing.assert_allclose(r["proposal"][:,1:],z["proposal"])


@pytest.mark.parametrize("kw",[
    {"bounds":[0.,20.]},{"bounds":[-100.,-101.]},{"bounds":(0.,np.inf)},
    {"caps":[1.,2.,3.]},{"caps":[-1,1,1,1]},{"caps":[1,1,1,False]},
    {"caps":[1.,2.,3.,np.nan]},{"caps":[1.,2.,3.,101.]},{"delay":-1},
    {"delay":True},{"delay":1.2},{"delay":2**52},
    {"history":X[:,:-1]},{"history":X[0:1]},{"reference":REF[:-1]},
    {"history":X*np.nan}, {"reference":REF*np.inf}, {"reference":REF[:,:0]},
    {"history":np.ma.array(X)}, {"reference":REF>0}, {"bounds":[-1.e308,1.e308]},
])
def test_input_failures(kw):
    args=dict(bounds=B,history=X,reference=REF)
    args.update(kw)
    with pytest.raises(ValueError):
        trend_check(**args)
