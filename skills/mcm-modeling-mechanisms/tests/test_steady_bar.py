import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from steady_bar import steady_bar


def test_distributed_heater_and_sink():
    a=steady_bar([[1,2,0],[2,2,8],[1,2,0]],0,0)
    assert (a['left_out'],a['right_out'],a['input_power'])==(8,8,16)
    assert a['maximum']=={'x':2.,'temperature':6.,'flux':0.}
    assert steady_bar([[2,1,-8]],3,3)['minimum']['temperature']==-1
    b=steady_bar([[2,4,0],[1,2,0]],40,10)
    assert b['readings'][1]['temperature']==25 and b['left_out']==-30


@pytest.mark.parametrize('seed',range(12))
def test_independent_interface_linear_system(seed):
    g=np.random.default_rng(seed)
    z=g.uniform(.1,5,(6,3));z[:,2]-=2
    t=g.uniform(-10,50,2)
    r=steady_bar(z.tolist(),*t)
    # Assemble interior temperatures from segment conductances and split
    # loads without the original shooting formula.
    M=np.zeros((7,7));q=np.zeros(7)
    for j,(length,k,s)in enumerate(z):
        M[j:j+2,j:j+2]+=k/length*np.array([[1.,-1],[-1,1]])
        q[j:j+2]+=s*length/2
    h=np.linalg.solve(M[1:-1,1:-1],q[1:-1]-M[1:-1,[0,-1]]@t)
    for x,T in zip(np.cumsum(z[:,0]),np.r_[h,t[1]]):
        assert min(r['readings'],key=lambda row:abs(row['x']-x))['temperature']==pytest.approx(T)
    b=steady_bar(z[::-1].tolist(),*t[::-1])
    assert r['maximum']['temperature']==pytest.approx(b['maximum']['temperature'])
    assert r['left_out']==pytest.approx(b['right_out'])


@pytest.mark.parametrize('data',[[],[[0,1,2]],[[1,0,2]],[[1,1,False]],[[1,-1,2]],[[1,1,float('inf')]]])
def test_invalid(data):
    with pytest.raises(ValueError):steady_bar(data,2,4)
