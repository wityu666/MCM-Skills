"""Independent last-value, OLS and delay checks using the exact prefix."""
from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from annual_references import annual_references,NAMES


def test_original_calendar_and_nine_valid_references():
    vals=np.array([np.arange(25.)*1.5,np.full(25,18.)])
    r=annual_references(vals,41,bounds=(-9,100),delay=2)
    t=np.arange(3.,44.)
    np.testing.assert_array_equal(r["steps"],t)
    assert len(r["forecasts"])==9 and tuple(r["forecasts"])==NAMES
    assert all(np.allclose(v[1],18) for v in r["forecasts"].values())
    f=r["forecasts"]
    assert np.allclose(f["mean25"][0],18.)and np.allclose(f["mean5"][0],33.)
    for k in ["drift","line","five_ends"]:
        np.testing.assert_allclose(f[k][0],np.minimum(100,36+1.5*t))
        assert f[k][0,0]==40.5
    np.testing.assert_array_equal(f["last"][0],np.full(41,36.))


@pytest.mark.parametrize("h",[1,5,16,41])
def test_random_trend_against_direct_fit(h):
    gen=np.random.default_rng(805+h);x=gen.normal(1,.4,(4,25))
    f=annual_references(x,h,bounds=(-10,10),delay=1)["forecasts"]
    q=annual_references(x[::-1],h,bounds=(-10,10),delay=1)["forecasts"]
    slope=np.linalg.lstsq(np.c_[np.ones(25),np.arange(25.)],x.T,rcond=None)[0][1]
    np.testing.assert_allclose(f['line'],x[:,[-1]]+slope[:,None]*np.arange(2,h+2),atol=1e-13)
    for k in NAMES:np.testing.assert_allclose(f[k],q[k][::-1])


@pytest.mark.parametrize("n,h,delay",[(24,1,1),(26,1,1),(25,-1,1),(25,1,True),(25,1,-1)])
def test_invalid(n,h,delay):
    with pytest.raises(ValueError):annual_references(np.ones((1,n)),h,bounds=[0,100],delay=delay)
