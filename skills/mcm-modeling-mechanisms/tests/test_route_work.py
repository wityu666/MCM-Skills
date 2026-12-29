from pathlib import Path
from importlib.util import module_from_spec,spec_from_file_location
import numpy as np
import pytest
from math import sqrt
from scipy.integrate import quad
spec=spec_from_file_location('route',Path(__file__).parents[1]/'scripts/route_work.py')
m=module_from_spec(spec);spec.loader.exec_module(m)
opt=dict(mass_delta=.4,spin_delta=.2,area_gain=.002,density=1.,rolling=.004)


def test_constant_and_equal_wheels():
    d=m.route_work([[80,0,9,9,1,0]],**opt)
    assert d['joules']==pytest.approx(80*(.4*9.81*.004-.1))
    assert d['mean_delta_watts']==pytest.approx(d['joules']*9/80)
    eq=m.bracket_power(15,.15,4,4,0,1,**{**opt,'mass_delta':0,'spin_delta':0,'area_gain':0})
    assert eq==dict(kind='ALL_TIED',threshold=None)
    assert m.bracket_power(5,.3,10,10,0,1,**{**opt,'area_gain':0})['kind']=='NONE_B'


@pytest.mark.parametrize('cross',[0,.1,-.1,1,-1])
def test_independent_quadrature_and_limit(cross):
    for u,v,h in [(8,12,1),(7,7,0),(11,5,-1),(9,9.00001,-5)]:
        seg=[115,.01,u,v,h,cross]
        r=m.route_work([seg],**opt,yaw_limit=25,yaw_factor=-.5,panels=128)
        t=230/(u+v);a=(v-u)/t
        def p(tau):
            vel=u+a*tau
            x=vel+h
            q=np.hypot(x,cross)
            return vel*(.4*9.81*(.01+.004*sqrt(1-.01**2))+.6*a-.001*x*q*(1-.5*cross**2/q**2))
        direct=quad(p,0,t)[0]
        assert abs(direct-r['joules'])<3e-7
        assert abs(m.route_work([seg],**{**opt,'area_gain':r['critical_area']},
            yaw_limit=25,yaw_factor=-.5,panels=128)['joules'])<5e-12


def test_kinetic_terms_cancel_and_use_calibration():
    assert m.speed_exit(12.,25,.2,reference=(12.,8.,100.,.05))==pytest.approx(8.)
    with pytest.raises(ValueError):m.speed_exit(12.,500.,.2,reference=(12.,8.,100.,.05))
    z=m.route_work([[1,0,7,5,0,0],[2,0,5,7,0,0]],**opt)
    assert sum(v['kinetic']for v in z['segments'])==0


@pytest.mark.parametrize('sign',[1,-1])
def test_strict_crossing_direction(sign):
    args=dict(mass_delta=1.*sign,spin_delta=0.,area_gain=.1*sign,density=2.,rolling=.1,gravity=100.)
    a=m.bracket_power(50,0,6,6,0,10,**args)
    assert a['kind']==('ABOVE'if sign>0 else'BELOW')and a['threshold']==pytest.approx(4.)
    assert m.bracket_power(50,0,6,6,0,4,**args)['threshold']==4.
    assert m.bracket_power(50,0,6,6,5,10,**args)['kind']==('ALL_B'if sign>0 else'NONE_B')


@pytest.mark.parametrize('segments,edits',[([],{}),([[1,0,7,7,-7,0]],{}),([[1,1.1,2,2,0,0]],{}),
    ([[1,0,8,9,0,0],[1,0,8,9,0,0]],{}),([[1,0,10,10,0,3]],{}),([[1,0,10,10,0,0]],{'panels':1}),
    ([[1,0,10,10,0,0]],{'mass_delta':True}),([[1,0,10,10,0,0]],{'density':float('nan')})])
def test_invalid_traces(segments,edits):
    with pytest.raises(ValueError):m.route_work(segments,**{**opt,**edits})
