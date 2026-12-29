from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import numpy as np
import pytest
spec=spec_from_file_location('risk_set',Path(__file__).parents[1]/'scripts/risk_set.py')
m=module_from_spec(spec);spec.loader.exec_module(m)
f=m.risk_set


def test_ties_counted_before_censoring():
    r=f([1,1,2,3],[True,False,True,False],2)
    assert r['survival']==.375 and r['initially_at_risk']==2 and r['through_time']==1
    assert r['history'][0]==dict(time=1.,failed=1,censored=1,at_risk=4,survival=.75)
    assert f([3,2,1,1],[False,True,False,True],2)==r
    assert f([1],[False],2)['survival']is None
    assert f([1],[True],2)['survival']==0
    assert f([],[],0)['survival']is None


def test_complete_events_are_empirical_survival():
    t=[2,4,6,6,7,10]
    for d in range(13):
        assert f(t,[True]*len(t),d)['survival']==pytest.approx(np.mean(np.asarray(t)>d))


@pytest.mark.parametrize('t,d,h',[([-1],[True],1),([1],[0],1),([1],[None],1),([2],[],3),([1],[True],-1),([1],[True],np.inf)])
def test_invalid(t,d,h):
    with pytest.raises(ValueError):f(t,d,h)
