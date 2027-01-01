"""No names, regions or future values can influence a numeric proposal."""
import numpy as np
from pathlib import Path
import pytest
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from panel_trend import panel_trend


def setup():
    x = np.arange(18.)[:, None]*100.+np.arange(25.)*2.
    r = np.repeat(x[:, [-1]],41,1)
    return x, r


def test_sustained_common_direction_and_constant_shift():
    x,r=setup()
    data=x.copy()
    q=panel_trend(x,r,bounds=[0,3000],delay=2)
    np.testing.assert_array_equal(x,data)
    t=np.arange(3.,44)
    np.testing.assert_array_equal(q["steps"],t)
    assert q["status"]=="SCENARIO"
    np.testing.assert_allclose(q["slope"],2.)
    np.testing.assert_allclose(q["line_support"],1.)
    np.testing.assert_allclose(q["level_support"],0.)
    z=0.45*np.minimum(1,t/18)*2*t
    np.testing.assert_allclose(q["path"],r+z*16/z[-1],atol=5e-10)
    np.testing.assert_allclose(q["fraction"],16/z[-1],atol=5e-10)
    assert (q["point_bound"]<=16).all()
    assert np.allclose(q["terminal_penalty_bound"],16.)
    translated=panel_trend(15*x-1e5,15*r-1e5,bounds=[-1e5,5000],delay=2)
    np.testing.assert_allclose((translated["path"]+1e5)/15,q["path"],atol=2e-11)


def test_weak_support_and_constant_units():
    x=np.array([[8.,4.]*10,[5.,5.]*10,[3.,2.]*10])
    r=np.repeat(x[:,[-1]], 7, axis=1)
    t=panel_trend(x,r,bounds=(0,10))
    assert t["sustained"]==0 and not t["line_support"].any()
    np.testing.assert_allclose(t["level_support"],1)
    alt=r+.35*(x.mean(1,keepdims=True)-r)*np.arange(1,8)/18
    np.testing.assert_allclose(t["path"],alt)
    assert t["budget"][1]==0 and np.array_equal(t["path"][1],r[1])
    assert t["fraction"][1] == 0.
    hold=panel_trend(x,r,bounds=(0,10),change_limit=0.)
    np.testing.assert_array_equal(hold["path"],r)
    assert not hold["point_bound"].any()


@pytest.mark.parametrize("seed",range(12))
def test_aligned_losses_for_every_reference_truth(seed):
    rng=np.random.default_rng(seed)
    h=[1,5,16,41][seed%4]
    n=2+3*seed
    x=rng.uniform(-1.,1.,(n,19+seed))
    r=rng.uniform(-1.,1.,(n,h))
    v=rng.uniform(-8,9,(n,h))
    q=panel_trend(x,r,bounds=(-1.,1.),delay=1,change_limit=.031)
    other=panel_trend(x[::-1],r[::-1],bounds=(-1.,1.),delay=1,change_limit=.031)
    np.testing.assert_allclose(q["path"],other["path"][::-1],rtol=2e-11,atol=2e-11)
    gain=abs(q["path"]-v)-abs(r-v)
    for a,key in [(gain.mean(1),"mae_penalty_bound"),(gain[:,-5:].mean(1),"tail_penalty_bound"),
                  (gain[:,-1],"terminal_penalty_bound"),(gain.max(1),"point_bound")]:
        assert (a<=q[key]+1.e-13).all() and (q[key]<=q["budget"]+1.e-13).all()
    np.testing.assert_allclose(q["path"],r+q["fraction"][:,None]*(q["proposal"]-r))


@pytest.mark.parametrize("case",["masked","delay","delay_real","budget","nan","bounds","gap",
                                  "one","wrong","tiny","empty","flag","unordered","big","numeric"])
def test_refuse_bad_history_or_misaligned_reference(case):
    x,r=setup()
    cfg={"bounds":(0,3000)}
    if case=="masked":x=np.ma.masked_less(x,1)
    if case=="delay":cfg["delay"]=True
    if case=="delay_real":cfg["delay"]=.25
    if case=="budget":cfg["change_limit"]=-1
    if case=="nan":cfg["change_limit"]=float("nan")
    if case=="bounds":cfg["bounds"]=(2900,3000)
    if case=="gap":x[1,0]=np.nan
    if case=="one":x,r=x[:1],r[:1]
    if case=="wrong":r=r[1:]
    if case=="tiny":x=x[:,:11]
    if case=="empty":r=r[:,:0]
    if case=="flag":x=[[True]+[3]*24]*len(r)
    if case=="unordered":x=set(range(30))
    if case=="big":cfg["delay"]=2**52
    if case=="numeric":cfg["bounds"]=(-1.e308,1.e308)
    with pytest.raises(ValueError):panel_trend(x,r,**cfg)


def test_constant_decimal_never_records_a_model_switch():
    # Reconstructing the mean from normalized values may change its last bit.
    x=np.vstack((np.full(25,.056),np.linspace(.047,.55,25),np.linspace(.99,.12,25)))
    ref=np.repeat(x[:,[-1]],41,1)
    r=panel_trend(x,ref,bounds=(0,1))
    assert r["fraction"][0]==0. and np.array_equal(r["proposal"][0],ref[0])
    z=panel_trend(x,ref,bounds=(0,1),change_limit=0.)
    assert not z["fraction"].any() and np.array_equal(z["path"],ref)
