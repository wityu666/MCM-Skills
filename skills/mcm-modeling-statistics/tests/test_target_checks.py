"""Independent oracles for local estimands. Original scope is deliberate."""
from pathlib import Path
import sys
import itertools

import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from target_checks import coordinate, rank_probability, within_slope, spatial_response, lag_check
from risk_set import risk_set
from group_estimates import competing_incidence


@pytest.mark.parametrize("l1,l2",[(0.,0.),(.2,0.),(0.,.3),(.2,.3)])
@pytest.mark.parametrize("v",[-.8,-.2,0.,.2,.8])
def test_single_coordinate(v,l1,l2):
    p=coordinate(v,1.,l1=l1,l2=l2)
    assert p["status"]=="UNIQUE" and p["kkt"]<=1e-13
    b=p["coefficient"]
    f=lambda z:.5*(1+l2)*z**2-v*z+l1*abs(z)
    pts=np.linspace(-1,1,10001)
    assert f(b)<=np.min(f(pts))+1e-14
    assert (b==0)==(abs(v)<=l1)
    if v==.8 and l1==.2 and l2==.3:
        assert abs(b-6/13)<1.e-14


def test_flat_coordinate_and_single_positive_class():
    assert coordinate(0,0,l1=0,l2=0)["coefficient"] is None
    assert coordinate(0,0,l1=1,l2=0)["coefficient"]==0
    assert rank_probability([.8,.1],[1,1])["probability"] is None


def test_rank_by_all_pairs():
    x=[.4,.7,.1,.7,.4,.3]
    for flags in itertools.product([0,1],repeat=len(x)):
        r=rank_probability(x,flags)
        pairs=[(v,w) for v,y in zip(x,flags) for w,z in zip(x,flags) if y>z]
        assert r["pairs"]==len(pairs)
        assert r["ties"]==sum(v==w for v,w in pairs)
        assert r["wins"]==sum(v>w for v,w in pairs)
        if pairs:assert r["probability"]==np.mean([(1. if v>w else .5 if v==w else 0.)for v,w in pairs])


def test_projection_compares_to_independent_dummy_regression():
    rng=np.random.default_rng(273)
    x=rng.normal(size=(8,4));y=rng.normal(size=x.shape)
    for i in [0.,1.e3]:
        u=x+np.arange(8)[:,None]*i+np.arange(4)*i
        p=within_slope(u,y)
        X=np.c_[np.repeat(np.eye(8),4,axis=0),np.tile(np.eye(4),(8,1))[:,:3],x.ravel()]
        coef=np.linalg.lstsq(X,y.ravel(),rcond=None)[0][-1]
        assert abs(coef-p["slope"])<1e-9
        assert abs(p["within_x"].sum(0)).max()<1.e-9
        assert abs(p["within_y"].sum(1)).max()<1.e-9
    assert within_slope(np.arange(32.).reshape(8,4),y)["slope"] is None


@pytest.mark.parametrize("rho",[.2,-.3,.65,0.])
def test_network_feedback_by_iteration(rho):
    w=np.array([[0,1.,0],[.5,0,.5],[0,1.,0]])
    q=np.array([2.,0.,0.])
    r=spatial_response(w,q,rho)
    z=q
    for _ in range(200):z=q+rho*w@z
    np.testing.assert_allclose(z,r["response"],atol=1.e-13)
    assert r["residual"]<1.e-12
    if rho==.2:np.testing.assert_allclose(z,[49/24,5/24,1/24])


def test_lags_are_residual_lags_not_variance_forecasts():
    r=lag_check(110,[.1,0.,-.2],1)
    assert r["df"]==2
    assert abs(r["statistic"]-110*112*(.01/109+.04/107))<1.e-13


def test_censoring_and_two_causes_have_same_total():
    t=[1,2,2,3,4,5];event=[1,2,0,1,2,0]
    s=risk_set(t,[bool(j)for j in event],3)
    a=competing_incidence(t,event,3)
    assert abs(a["survival"]-4/9)<1e-14
    assert a["survival"]==s["survival"]
    np.testing.assert_allclose(a["cumulative"],[7/18,1/6])


@pytest.mark.parametrize("fn",[
    lambda:coordinate(3.,0.,l1=0.,l2=1.),
    lambda:coordinate(0.,1.,l1=True,l2=1.),
    lambda:coordinate(1.,1.,l1=.5,l2=-1.),
    lambda:rank_probability([0.,1.],[1,2]),
    lambda:rank_probability([0.,1.],[True,0]),
    lambda:rank_probability([0.,np.nan],[0,1]),
    lambda:rank_probability([],[]),
    lambda:rank_probability([1.,2.],[1]),
    lambda:within_slope([[1.,2.]],[[1.,2.]]),
    lambda:within_slope(np.eye(2),np.eye(3)),
    lambda:within_slope(np.eye(2),np.ma.array(np.eye(2))),
    lambda:spatial_response(np.eye(2),[1,1],.2),
    lambda:spatial_response([[0,1],[1,0]],[1,1],1.),
    lambda:spatial_response([[0,.9],[.9,0]],[1,1],.1),
    lambda:spatial_response([[0,1],[1,0]],[1,1],1.-1e-12),
    lambda:lag_check(10,[.2],1),
    lambda:lag_check(2,[.2,.3],0),
    lambda:lag_check(25,[1.1],0),
    lambda:lag_check(25,[.1],True)
])
def test_malformed(fn):
    with pytest.raises(ValueError):fn()
