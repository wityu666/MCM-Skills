from pathlib import Path
import sys

import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from fluid_wait import fluid_wait


def test_backlog_and_uniform_pulses():
    a=fluid_wait([[3,0,0,10],[2,6,6,2],[4,0,0,4]],4)
    assert (a['peak'],a['peak_time'],a['last_clear'],a['pending'])==(8,5,7,0)
    assert np.allclose(a['above'],[[4.,6.]])
    assert a['arrivals']==12 and a['area']==16 and a['mean_wait']==pytest.approx(4/3)
    assert fluid_wait([[1,2,2,0]])['mean_wait'] is None
    assert fluid_wait([[1,0,0,2]])['mean_wait'] is None


def test_strict_threshold_tangent_and_discontinuity():
    a=fluid_wait([[1,3,3,1],[1,0,0,1],[1,3,3,1],[4,0,0,1]],1)
    assert np.allclose(a['above'],[[.5,2],[2,5]]) and a['longest']==3.
    assert fluid_wait([[1,3,3,1],[4,0,0,1]],2)['above']==[]


@pytest.mark.parametrize('seed',range(8))
def test_against_reflected_unconstrained_cumulative_arrivals(seed):
    g=np.random.default_rng(seed)
    grid=g.uniform(0,14,(5,3))
    data=[[1,*row]for row in grid]+[[1,0,0,90]]
    a=fluid_wait(data,1.)
    # Independent fine midpoint approximation of the reflection formula.
    x=np.linspace(0.,1.,20000,endpoint=False)+1/40000
    delta=np.concatenate([(u+(v-u)*x-c)/20000 for _,u,v,c in data])
    w=np.r_[0,np.cumsum(delta)]
    q=w-np.minimum.accumulate(w)
    assert a['peak']==pytest.approx(max(q),abs=1e-7)
    assert a['area']==pytest.approx(np.sum(q)/20000,abs=2e-6)
    assert a['pending']==0
    assert abs(sum(b-a for a,b in a['above'])-np.sum(q>1.)/20000)<.0006


@pytest.mark.parametrize('rows',[[],[[0,1,1,0]],[[1,1,1,-1]],[[1,2,2]],[[1,float('nan'),1,0]]])
def test_invalid(rows):
    with pytest.raises(ValueError):fluid_wait(rows)
