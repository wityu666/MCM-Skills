import importlib.util
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('simulation_windows',Path(__file__).parents[1]/'scripts/check_operations.py')
s=importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


def test_boundary_and_simultaneous_crossings():
    # At time 2 two people leave the gate and one arrives. Count after all three.
    r=s.operation_window([0,1,2,4,6],[2,2,4,4,None],[2,6,4,7,None],2,6)
    assert r==dict(arrivals=2,exits=2,stock_start=2,stock_end=2,growth=0,
                   peak_unreleased=1,unreleased_end=0)


def test_no_output_or_wait_but_in_transit():
    assert s.operation_window([0],[1],[None],3,5)['stock_end']==1
    assert s.operation_window([0],[1],[None],3,5)['peak_unreleased']==0
    assert s.operation_window([],[],[],0,1)['growth']==0
    assert s.operation_window([0,2],[None,None],[None,None],1,3)['peak_unreleased']==2


@pytest.mark.parametrize('r,d',[(1,2),(4,3),(None,5),(9,float('nan'))])
def test_invalid_event_history(r,d):
    with pytest.raises(ValueError):
        s.operation_window([2],[r],[d],0,5)


def test_keys_control_the_difference():
    r=s.paired_changes({'a':1,'b':3},{'b':5,'a':1})
    assert r['mean']==1 and r['ties']==1 and r['standard_error']==pytest.approx(1)
    assert s.paired_changes({}, {})['mean'] is None
    assert s.paired_changes({'x':0},{'x':1})['standard_error'] is None
    with pytest.raises(ValueError):
        s.paired_changes({'a':1},{'b':2})
