from pathlib import Path
import sys
from itertools import product
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from ordered_schedule import ordered_schedule


def test_same_tick_and_fixed_prefix():
    a=[[1,0],[1,1]]
    assert ordered_schedule(a,[0,0],3)['schedule']==[(1,1),(1,2),(2,1),(2,2),(3,1),(3,2)]
    r=ordered_schedule(a,[0,0],3,prefix=[(2,2)])
    assert r['count']==3 and r['added']==2 and r['schedule'][0]==(2,2)
    assert ordered_schedule(a,[2,2],2)['count']==0
    assert ordered_schedule(a,[0,0],2,prefix=[(2,2)])['added']==0
    assert ordered_schedule([[float('inf')]],[1],3)['count']==1
    assert ordered_schedule([[1]],[1],3,pattern=[[False]])['count']==0


def test_exhaustive_alternative_witnesses():
    # Enumerate sets of time/type slots. Distinct starts, no DP.
    rng=np.random.default_rng(338)
    for _ in range(55):
        a=rng.integers(1,4,(3,3))
        d=rng.integers(0,3,3)
        mask=rng.integers(0,2,(2,3)).astype(bool)
        best=0
        for code in product(range(4),repeat=4):
            route=[(t+1,j-1)for t,j in enumerate(code) if j]
            if any(not mask[i%2,j] or t+d[j]>4 for i,(t,j) in enumerate(route)):continue
            if any(y-x<a[i,j]for (x,i),(y,j)in zip(route,route[1:])):continue
            best=max(best,len(route))
        r=ordered_schedule(a,d,4,pattern=mask)
        assert r['count']==len(r['schedule'])==best
        assert all(t+d[j-1]<=4 and mask[i%2,j-1] for i,(t,j) in enumerate(r['schedule']))
        assert all(y-x>=a[i-1,j-1] for (x,i),(y,j)in zip(r['schedule'],r['schedule'][1:]))


@pytest.mark.parametrize('a,d,t,kw',[
    ([[0]],[1],3,{}),([[1,0],[0,1]],[1,1],2,{}),([[1,2]],[1],2,{}),
    ([[-1]],[0],2,{}),([[1]],[.5],2,{}),([[1]],[1],True,{}),
    ([[1]],[1],2,{'prefix':[(1,0)]}),([[1]],[1],2,{'prefix':[(1,1),(1,1)]}),
    ([[1]],[1],3,{'pattern':[[1]]}),([[1]],[1],3,{'pattern':[[False]],'prefix':[(1,1)]}),
    ([[1]],[1],3,{'prefix':[(3,1)]}),([[np.nan]],[1],2,{})])
def test_reject(a,d,t,kw):
    with pytest.raises(ValueError):ordered_schedule(a,d,t,**kw)
