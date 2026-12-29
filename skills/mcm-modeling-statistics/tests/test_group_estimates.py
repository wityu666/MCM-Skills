from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import numpy as np
import pytest
spec=spec_from_file_location('group_estimates',Path(__file__).parents[1]/'scripts/group_estimates.py')
m=module_from_spec(spec);spec.loader.exec_module(m)
est=m.stratified_fraction
cif=m.competing_incidence


def test_equal_and_unequal_strata():
    z=est([(100,20,2),(900,20,4)])
    assert z['estimate']==pytest.approx(.19) and z['unweighted']==pytest.approx(.15)
    assert z['variance']==pytest.approx((.01*.8*.1*.9+.81*(1-20/900)*.2*.8)/19)
    assert est([[4,1,0]])['se']is None and est([[1,1,0]])['se']==0


def test_variance_against_all_possible_draws():
    from itertools import combinations,product
    x=[0,0,1,1];y=[0,0,1,1,1]
    all_estimates=[est([(4,2,sum(i)),(5,3,sum(j))])for i,j in product(combinations(x,2),combinations(y,3))]
    assert np.mean([z['variance']for z in all_estimates])==pytest.approx(np.var([z['estimate']for z in all_estimates]))
    assert np.mean([z['estimate']for z in all_estimates])==pytest.approx(5/9)


@pytest.mark.parametrize('rows',[[],[[0,0,0]],[[2,3,1]],[[3,2,3]],[[30,1,False]],[[2.5,2,0]]])
def test_bad_sample(rows):
    with pytest.raises(ValueError):est(rows)


def test_chances_with_competing_outcomes():
    r=cif([1,1,2,3],[1,2,1,0],2)
    assert r['survival']==.25 and r['cumulative']==[.5,.25]
    assert cif([1,2],[2,0],3)['cumulative']is None
    assert cif([1,2],[2,1],3)['cumulative']==[.5,.5]
    # The censor at the first failure remains in that risk set.
    assert cif([1,1,2,2],[1,0,2,1],2)['cumulative']==[.625,.375]
    assert cif([],[],1)['status']=='UNSUPPORTED'


@pytest.mark.parametrize('seed',range(6))
def test_without_censoring(seed):
    g=np.random.default_rng(seed)
    x=g.integers(1,9,75);e=g.integers(1,5,len(x))
    a=cif(x,e,7,causes=4)
    assert a['cumulative']==pytest.approx([np.mean((e==s)&(x<=7))for s in range(1,5)])
    assert a['survival']==pytest.approx(np.mean(x>7))


@pytest.mark.parametrize('dur,ev', [([2],[True]),([2],[3]),([None],[1]),([2,1],[1]),([-1],[0])])
def test_bad_pair(dur,ev):
    with pytest.raises(ValueError):cif(dur,ev,4)
