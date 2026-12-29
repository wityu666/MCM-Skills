from pathlib import Path
import sys
import pytest

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from cutoff_rule import select_cutoff,check_cutoff

def test_cost_and_capacity_are_not_test_tuned():
    a=select_cutoff([(8,1),(4,1),(4,0),(1,1)],[8,4,1],cap=3,fp_cost=1,fn_cost=3)
    assert a['policy']['cutoff']==4 and a['validation'][2]['loss']==1
    r=check_cutoff([(9,1),(9,0),(4,1),(5,0),(2,1)],**a['policy'])
    assert r['status']=='CAP_EXCEEDED' and r['sent']==4 and r['over']==1
    assert r['indices']==[0,1,2,3] and r['loss']==5
    assert r['precision']==.5 and r['recall']==2/3 and a['policy']['cutoff']==4


def test_true_zero_and_no_solution():
    b=select_cutoff([(1,1)],[0,1],cap=0,fp_cost=1,fn_cost=1)
    assert b['policy'] is None and b['status']=='NO_FEASIBLE_RULE'
    a=select_cutoff([(1,0)],[1,2,3],cap=1,fp_cost=1,fn_cost=1,include_equal=False)
    assert a['policy']['cutoff']==3
    assert a['validation'][0]['precision'] is a['validation'][0]['recall'] is None
    assert check_cutoff([(3,1)],**a['policy'])['recall']==0.


@pytest.mark.parametrize('p',[
    dict(validation=[]),dict(validation=[(1,None)]),dict(validation=[(float('inf'),1)]),
    dict(validation=[(1,2)]),dict(validation=[(1,True)]),dict(cap=True),
    dict(cutoffs=[]),dict(cutoffs=[3,3]),dict(fp_cost=-1),dict(fn_cost=float('nan')),dict(include_equal=1)])
def test_reject_malformed(p):
    with pytest.raises(ValueError):
        select_cutoff(**{**dict(validation=[(1,0)],cutoffs=[1,2],cap=1,fp_cost=1,fn_cost=1),**p})
