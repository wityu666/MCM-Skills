import math
import sys
from pathlib import Path
from itertools import product
import numpy as np
from scipy.ndimage import binary_propagation,generate_binary_structure
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from physical_limits import impact,reflection,erosion,coast,pivot_impact


@pytest.mark.parametrize('offset',[-2.,0.,.5,2.])
@pytest.mark.parametrize('e',[0.,.25,1.])
def test_support_can_absorb_impulse_but_not_axis_moment(offset,e):
    z=pivot_impact(.5,2.,offset,8.,e,duration=.01)
    assert 2*z['angular_after']==pytest.approx(offset*z['impulse'])
    assert z['ball_after']-z['contact_speed']==pytest.approx(-8*e)
    assert .25*z['ball_after']**2+z['transferred_energy']+z['dissipation']==pytest.approx(16)
    assert z['mean_power']*.01==pytest.approx(z['transferred_energy'])
    if offset==0:
        assert z['transferred_energy']==0
        assert z['ball_after']==pytest.approx(-8*e)


def test_pivot_and_free_are_distinct():
    assert pivot_impact(1,4,2,6,1)['ball_after']==0
    assert impact(1,1,4,2,6,1)['ball_after']!=0
    for args in [(1,0,2,4,.5),(1,2,3,4,2),(1,1,True,1,0)]:
        with pytest.raises(ValueError):pivot_impact(*args)
    with pytest.raises(ValueError):pivot_impact(1,4,2,6,.5,duration=0)


def test_flood_equality_changes_connectivity_not_just_depth():
    masks=[[True,False,False,False]]
    a=[[0,2,1,1]]
    strict=coast(a,masks,2,5)
    allow=coast(a,masks,2,5,include_equal=True)
    assert (strict['area'],strict['isolated_area'],strict['volume'])==(0,10,0)
    assert (allow['area'],allow['isolated_area'],allow['volume'])==(15,0,10)
    assert allow['depth'][0,1]==0 and allow['connected'][0,1]
    assert coast([[2,2]],[[True,False]],2,1,include_equal=True)['area']==1
    with pytest.raises(ValueError):coast(a,masks,2,5,include_equal=1)


@pytest.mark.parametrize('r,e',list(product([-1.5,-.3,0,.3,.8],[0,.4,1])))
def test_impulse_restitution_momentum_energy(r,e):
    w=impact(.2,1,.3,r,10,e,duration=.002)
    u,v,omega=w['ball_after'],w['body_after'],w['angular_after']
    assert .2*u+v==pytest.approx(2)
    assert u-(v+r*omega)==pytest.approx(-10*e)
    assert .3*omega==pytest.approx(r*v)
    assert .1*u*u+.5*v*v+.15*omega*omega+w['dissipation']==pytest.approx(10)
    assert w['mean_power']*.002==pytest.approx(.5*v*v+.15*omega*omega)


def test_impulse_without_time_has_no_power():
    v=impact(1,1,1,0,4,1)
    assert v['mean_power'] is None and v['transferred_energy']==8 and v['ball_after']==0


@pytest.mark.parametrize('pol',['TE','TM'])
def test_normal_incidence_and_total_internal_reflection(pol):
    assert reflection(1,1.5,0,1,0,pol)['smooth_power']==pytest.approx(.04)
    assert reflection(1,1,.77,.8,.1,pol)['smooth_power']==0
    assert reflection(1.5,1,1,1,0,pol)['coherent_power']==1
    a=reflection(1,1.5,.4,1,.02,pol)
    assert 0<a['coherent_power']<a['smooth_power']<1


def test_brewster_and_length_scaling():
    t=math.atan(1.5)
    assert reflection(1,1.5,t,1,.2,'TM')['smooth_power']<1e-28
    v=reflection(1,1.5,t,1,.2,'TE')
    assert v['smooth_power']>.1
    assert v==pytest.approx(reflection(1,1.5,t,10,2,'TE'))


def test_diagonal_unknown_wall_and_land_only():
    sea=np.array([[True,False],[False,False]])
    x=np.array([[-1,1],[1,0]])
    a=coast(x,sea,1,3)
    b=coast(x,sea,1,3,neighbors=8)
    assert a['area']==0 and a['isolated_area']==3 and b['area']==3
    assert b['volume']==3
    v=coast([[-1,np.nan,0]],[[True,False,False]],1,2,valid=[[True,False,True]])
    assert math.isnan(v['depth'][0,1]) and v['isolated_area']==2


@pytest.mark.parametrize('conn',[4,8])
def test_external_connectivity_check(conn):
    rng=np.random.default_rng(72)
    for _ in range(24):
        x=rng.random((13,11));s=np.zeros(x.shape,bool);s[:,0]=True;x[:,0]=-1
        original=x.copy();area=0
        for h in (.1,.4,.7,.99):
            ans=coast(x,s,h,.5,neighbors=conn)
            expected=binary_propagation(s,structure=generate_binary_structure(2,conn//4),mask=x<h)
            assert np.array_equal(ans['connected'],expected)
            assert ans['area']>=area and ans['area']==.5*(expected&~s).sum()
            assert np.array_equal(x,original)
            area=ans['area']


def test_cutoff_partial_last_and_right_censoring():
    assert erosion([1,2,4],[4,2,1],1,.5,2)==dict(elapsed=6+2/3,loss=2,failed=True)
    assert erosion([3,3],[1,1],1,.5,2)==dict(elapsed=2,loss=2,failed=True)
    assert erosion([.1,3],[4,2],3,2,10)==dict(elapsed=6,loss=0,failed=False)
    assert erosion([5],[4],3,.01,1)['loss']==pytest.approx(.08)


@pytest.mark.parametrize('f',[
    lambda:impact(1,1,-1,0,1,1),lambda:impact(1,1,1,0,1,1.1),lambda:impact(1,1,1,0,1,1,duration=0),
    lambda:reflection(1,1.5,math.pi/2,1,.1,'TE'),lambda:reflection(1,0,0,1,0,'TM'),
    lambda:reflection(1,2,0,1,0,'x'),lambda:reflection(1,2,0,1,True,'TE'),
    lambda:coast([[1]],[[1]],3,3),lambda:coast([[0]],[[False]],1,2),
    lambda:coast([[1,0]],[[True,False]],1,2),lambda:coast([[0]],[[True]],1,2,neighbors=6),
    lambda:coast([[np.nan]],[[True]],1,1),lambda:erosion([1,2],[2],1,.5,1),
    lambda:erosion([-1],[1],0,1,1),lambda:erosion([1],[0],1,1,1),
    lambda:erosion([np.nan],[2],1,1,1),lambda:erosion([1],[1],1,-.1,1)])
def test_invalid(f):
    with pytest.raises(ValueError):
        f()
