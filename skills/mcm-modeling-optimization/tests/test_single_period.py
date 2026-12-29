from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import numpy as np
import pytest
spec=spec_from_file_location('single_period',Path(__file__).parents[1]/'scripts/single_period.py')
m=module_from_spec(spec);spec.loader.exec_module(m)
f=m.single_period


def test_vendors_with_discrete_demands_and_feasible_options():
    assert f([2,9],1,1)['chosen']==2
    assert f([2,9],2,1)['chosen']==9
    assert f([2,9],1,1,options=[0,4,12])['chosen']==4
    assert f([0,7,10],2,3,weights=[0,.5,.5])['chosen']==7
    assert f([0,1,2],1,4,weights=[1,0,0])['expected_loss']==0


@pytest.mark.parametrize('seed',range(12))
def test_unconstrained_against_all_integers(seed):
    g=np.random.default_rng(seed)
    x=g.integers(0,38,size=60)
    lo,hi=g.integers(1,9,size=2)
    r=f(x,lo,hi)
    loss=[np.mean(hi*np.maximum(0,q-x)+lo*np.maximum(0,x-q)) for q in range(38)]
    assert r['expected_loss']==pytest.approx(min(loss))
    assert loss[int(r['chosen'])]==pytest.approx(min(loss))


@pytest.mark.parametrize('p,menu',[([1,1],None),([0,1],[]),([0,1],[-1]),([0,1],[np.nan]),([.8,.2,0],[0]),([True,False],None)])
def test_invalid(p,menu):
    with pytest.raises(ValueError):f([1,2],1,1,weights=p,options=menu)
