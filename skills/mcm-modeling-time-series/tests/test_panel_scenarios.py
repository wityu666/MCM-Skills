"""Different time scopes, omitted units, coercion and precommitted trend limits."""
import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from panel_scenarios import panel_scenarios, issue_scenarios


def waves():
    rng = np.random.default_rng(213)
    return rng.uniform(-9., 9., (18,25)) + np.arange(25)/12.


@pytest.mark.parametrize("m", [15,50])
def test_consistent_straight_line(m):
    # At full support the answer is the known line advanced by a damped clock.
    x = np.arange(1., 20.)[:,None] + .25*np.arange(24)
    r = panel_scenarios(x, 41, bounds=(0, 100), delay=3, memory=m)
    target = x[:, [-1]] + .25*m*(1-np.exp(-np.arange(4,45)/m))
    np.testing.assert_allclose(r["path"], target, atol=1e-11)
    np.testing.assert_allclose(r["linear_slope"], .25)
    np.testing.assert_allclose(r["trend_weight"], 1)
    assert r["status"] == "SCENARIO"
    assert r["steps"].tolist()==list(range(4,45))
    for k, b in [("last",1), ("recent",5), ("prefix", x.shape[1])]:
        z = np.repeat(x[:, -b:].mean(axis=1, keepdims=True),41,axis=1)
        np.testing.assert_allclose(z,r["baselines"][k])


def test_persistent_discontinuity_and_flat():
    x = np.array([[0]*14 + [9]*11,[10]*14 + [5]*11,[3]*25], float)
    r = panel_scenarios(x, 41, bounds=(-30, 30))
    assert np.all(r["trend_weight"]==0)
    assert np.all(r["pooling_weight"]==0)
    np.testing.assert_array_equal(r["path"][2], 3.0)
    np.testing.assert_allclose(r["path"],np.repeat(x[:,[-1]],41,axis=1))


def test_identity_and_horizon_stability():
    x = waves()
    a = panel_scenarios(x,12,bounds=(-20,20))
    for m in [15,50]:
        t = panel_scenarios(x, 4, bounds=(-20,20), delay=0, memory=m)
        b = panel_scenarios(7 - 2*x[::-1],42,bounds=(-33,47), memory=m)
        np.testing.assert_allclose(7 - 2*t["path"], b["path"][::-1,:4],atol=1e-11)
    c = panel_scenarios(x, 4,bounds=(-20,20),delay=8)
    np.testing.assert_array_equal(c["path"],a["path"][:,8:])


def test_loss_bound():
    x = waves()
    y = np.random.default_rng(2).normal(size=(18,41))
    for cap in [0,.1,2,None]:
        r = panel_scenarios(x,41,bounds=(-20,20),point_limit=cap)
        e = abs(r["path"]-y)-abs(x[:,[-1]]-y)
        assert np.all(e.mean(1)<=r["mae_penalty_bound"]+1e-11)
        assert np.all(e[:,-5:].mean(1)<=r["tail_penalty_bound"]+1e-11)
        assert np.all(e[:,-1]<=r["terminal_penalty_bound"]+1e-11)
        if cap is not None:
            assert (r["point_bound"]<=cap+1e-11).all()


def test_missing_and_future_are_distinct():
    x = waves().tolist()
    x[0][6]=None
    x[1][22]=float("inf")
    a = list(range(1960,1985))
    rel=[y+1 for y in a]
    def issue(v):
        return issue_scenarios(a,x,rel,[str(i)for i in range(len(x))],origin=v,
                               horizon=18,length=16,bounds=(-20,20),comparable_since=1960)
    r=issue(1982)
    assert r["eligible"]==[str(i) for i in range(1,len(x))] and r["missing"]==["0"]
    assert r["delay"]==1 and r["available_through"]==1981
    f=r["scenario"]
    assert f["path"].shape==(17,18)
    np.testing.assert_array_equal(f["baselines"]["reversion"], r["forecast"]["path"])
    for y in x:y[22:]=[9999]*3
    np.testing.assert_array_equal(f["path"],issue(1982)["scenario"]["path"])
    rel[14]=1983
    assert issue(1982)["reason"]=="PUBLICATION_GAP" and issue(1982)["scenario"] is None


@pytest.mark.parametrize("m", [None,0.,10,25, [50], True, '50',15.])
def test_invalid_memory(m):
    with pytest.raises(ValueError):
        panel_scenarios(waves(),10,bounds=(-20,20),memory=m)


@pytest.mark.parametrize("x", [np.zeros((1,25)),np.ones((3,257)),np.ones((2,11),bool),np.full((4,14),np.nan)])
def test_invalid_history(x):
    with pytest.raises(ValueError):
        panel_scenarios(x,5,bounds=(-20,20))
