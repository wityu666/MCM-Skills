from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import numpy as np
import pytest
spec=spec_from_file_location('empirical_summary',Path(__file__).parents[1]/'scripts/empirical_summary.py')
m=module_from_spec(spec);spec.loader.exec_module(m)
f=m.empirical_summary


@pytest.mark.parametrize('n',[1,2,3,4,7,19,63])
def test_quantile(n):
    values=np.random.default_rng(n).normal(size=n)
    p=[1.,0.,.1,.9,.5,.25,.75,.9]
    r=f(values,p)
    assert r['quantiles']==pytest.approx(np.quantile(values,p,method='linear'))


def test_denominator_before_summary():
    assert f([8,6,42],denominators=[1,2,6])['quantiles']==[5.,7.,7.5]
    assert f([])['quantiles']==[None]*3
    assert f([0])['quantiles']==[0]*3


@pytest.mark.parametrize('y,p,d',[([None],[.5],None),([True],[1],None),([1],[.5],[0]),
             ([1],[-.1],None),([1],[.1],[]),([1],[],[1]),([1],[np.nan],None)])
def test_invalid(y,p,d):
    with pytest.raises(ValueError):f(y,p,denominators=d)
