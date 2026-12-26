"""Compare per-epoch decisions against exhaustive, independent joint choices."""
from pathlib import Path
from itertools import product
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from local_menu import local_menu


def test_disjoint_mask_ties_and_infeasible_rows():
    out=local_menu([[4,4,2],[-6,np.nan,-4],[7,8,9],[3,5,1]],
                   [[True,True,True],[True,False,True],[False]*3,[True,False,True]],
                   True,[0,1,2,4])
    assert out['choice'].tolist()==[1,3,0,1]
    assert out['ties'].tolist()==[2,1,0,1]
    assert out['feasible'].tolist()==[3,2,0,2]
    np.testing.assert_equal(out['value'],[4,-4,np.nan,3])


@pytest.mark.parametrize('seed',range(10))
def test_enumeration(seed):
    rng=np.random.default_rng(seed)
    for periods,actions in [(1,1),(1,5),(5,1),(3,4),(4,3)]:
        a=rng.integers(-8,9,size=(periods,actions))
        b=rng.random(a.shape)>.35
        b[:,0]=True
        result=local_menu(a,b,True)
        legal=[(sum(a[t,j]for t,j in enumerate(m)),m) for m in product(range(actions),repeat=periods)
               if all(b[t,j]for t,j in enumerate(m))]
        best=max(x[0]for x in legal)
        witnesses=[x for x in legal if x[0]==best]
        assert best==sum(result['value'])
        assert witnesses[0][1]==tuple(result['choice']-1)
        assert len(witnesses)==int(np.prod(result['ties']))


def test_budget_counterexample():
    # Spending now earns 5. Saving the only unit for tomorrow earns 9.
    a=[[0,5],[0,9]]
    mask=[[True,True],[True,True]]
    with pytest.raises(ValueError):
        local_menu(a,mask,False)
    assert sum(local_menu(a,mask,True)['choice']-1)==2  # infeasible if budget were 1
    assert max(sum(a[t][j]for t,j in enumerate(m))
               for m in product(range(2),repeat=2)if sum(m)<=1)==9


def test_future_perturbation_and_no_mutation():
    a=np.arange(12,dtype=float).reshape(4,3)
    before=a.copy()
    mask=np.ones_like(a,dtype=bool)
    left=local_menu(a,mask,True)
    np.testing.assert_equal(a,before)
    a[2:]*=-1
    mask[3]=False
    right=local_menu(a,mask,True,[0,1,2,3])
    for key in left:
        np.testing.assert_equal(left[key][:2],right[key][:2])
    assert left['choice'][-1]==3 and right['choice'][-1]==0


@pytest.mark.parametrize('kw',[
    {'reward':[]},{'reward':[1]},{'reward':[[2j]]},{'reward':[[True]]},
    {'reward':[[float('nan')]]},{'reward':[[float('inf')]],'allowed':[[False]]},
    {'reward':[[2**53+1]]},{'reward':[[-(2**53+1)]]},{'reward':np.array([[2**63]],dtype='uint64')},
    {'allowed':[[1]]},{'allowed':[[False,True]]},{'allowed':[]},
    {'separable':None},{'separable':1},{'separable':False},{'separable':'yes'},
    {'available':[2]},{'available':[-1]},{'available':[.5]},{'available':[0,1]},
    {'available':[np.nan]},{'available':[True]},{'available':[[1]]}])
def test_reject(kw):
    with pytest.raises(ValueError):
        local_menu(**dict(dict(reward=[[1]],allowed=[[True]],separable=True),**kw))
