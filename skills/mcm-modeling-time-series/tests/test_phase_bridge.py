from math import exp
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from phase_bridge import phase_bridge


def test_no_anomaly_reproduces_asymmetric_cycle_without_delay():
    x=[1,4,12,2]*7
    a=phase_bridge(x,period=4,cycles=7,horizon=8,min_blocks=3)
    assert a['path']==x[:8] and a['previous']!=a['path']
    assert a['departure']==0 and a['stride']==8
    assert a['median_peak']==a['quantile_peak']==12
    assert [b['start']for b in a['blocks']]==[20,12,4]


def test_positive_shock_propagates_on_correct_phase():
    a=phase_bridge([3,10,4,3,10,4,3,10,7],period=3,cycles=3,horizon=2,tau=2)
    assert a['path']==pytest.approx([3+3*exp(-.5),10+3*exp(-1)])
    assert a['departure']==3 and a['phase_center']==4
    assert a['peak_status']=='INSUFFICIENT_BLOCKS' and a['quantile_peak'] is None


def test_alignment_incomplete_block_and_off_origin():
    x=[1,2,3,4,1,2,3,4,1,2,None,4,1,10,9,8,1,2,3,4,1,2,3,4]
    a=phase_bridge([99]*5+x,period=4,cycles=6,horizon=5,coverage=.8,min_blocks=2,quantile=.8)
    assert a['stride']==8 and a['dropped']==[13]
    assert a['blocks']==[dict(start=21,maximum=4),dict(start=5,maximum=4)]
    assert a['rank']==2 and a['quantile_peak']==4


def test_shock_floor_and_quantile_are_explicit():
    x=[1,10,1,11,1,9,1,12,1,0]
    a=phase_bridge(x,horizon=2,period=2,cycles=5,tau=20,quantile=.6,floor=0)
    assert a['path'][0]==0 and a['median_peak']==10 and a['quantile_peak']==10
    b=phase_bridge(x,horizon=2,period=2,cycles=5,tau=20,quantile=.8)
    assert b['path'][0]<0 and b['quantile_peak']==11


@pytest.mark.parametrize('settings', [dict(quantile=True),dict(quantile=1),dict(quantile=0),
        dict(min_blocks=.25),dict(min_blocks=0),dict(floor=True),dict(floor=2),
        dict(horizon=0),dict(tau=0),dict(period=0),dict(floor=float('nan'))])
def test_reject_invalid(settings):
    with pytest.raises(ValueError):phase_bridge([1.]*672,**settings)
