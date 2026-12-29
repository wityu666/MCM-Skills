from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
import pytest
spec=spec_from_file_location('cut',Path(__file__).parents[1]/'scripts/delivery_cut.py')
m=module_from_spec(spec);spec.loader.exec_module(m)
flow=m.delivery_cut


def test_sufficient_total_does_not_imply_feasibility():
    a=flow([8,9],[6,7],[[8,1],[9,0]])
    assert not a['feasible'] and a['shortfall']==6 and a['cut']==[1]
    assert a['loss_limit']is None and a['loss_cut']==[1]
    b=flow([8,9],[6,7],[[8,8],[9,9]],loss=1-13/17)
    assert b['feasible'] and b['loss_limit']==pytest.approx(1-13/17)
    assert flow([0],[0],[[0]])['loss_limit']is None
    assert not flow([0],[1],[[0]])['feasible']


def test_reverse_paths_are_needed():
    a=flow([1,1],[1,1],[[1,1],[1,0]])
    assert a['allocation']==[[0.,1.],[1.,0.]]


@pytest.mark.parametrize('seed',range(10))
def test_independent_lp(seed):
    g=np.random.default_rng(seed)
    for n,k in [(1,2),(2,3),(4,3),(4,6)]:
        s=g.uniform(1,10,n);q=g.uniform(0,10,k);b=g.uniform(0,5,(n,k))
        x=float(g.uniform(0,.5))
        a=flow(s,q,b,loss=x)
        ref=linprog(-np.ones(n*k),A_ub=np.r_[np.kron(np.eye(n),np.ones((1,k))),np.tile(np.eye(k),(1,n))],
                  b_ub=np.r_[s,q/(1-x)],bounds=[(0,c)for c in b.ravel()],method='highs')
        assert ref.success and -ref.fun*(1-x)==pytest.approx(a['delivered'])
        assert np.all(np.asarray(a['allocation'])<=b+1e-10)
        if a['loss_limit']is not None:
            assert flow(s,q,b,loss=a['loss_limit'])['feasible']
            if a['loss_limit']<.9999:
                assert not flow(s,q,b,loss=a['loss_limit']+.0001)['feasible']


@pytest.mark.parametrize('s,q,b,x',[([1],[],[[]],0),([1],[2],[[2]],1),([1],[2],[[2]],float('nan')),
    ([2],[1],[[-1]],0),([1],[True],[[2]],0),([1],[2],[[None]],0),([1],[1]*17,[[1]*17],0),([1],[1],[[1,1]],0)])
def test_invalid(s,q,b,x):
    with pytest.raises(ValueError):flow(s,q,b,loss=x)
