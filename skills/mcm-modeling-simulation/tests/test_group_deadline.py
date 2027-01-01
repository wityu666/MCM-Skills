"""Check arbitrary membership by exhaustive choice and independent service recursion."""
from itertools import combinations
from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from group_deadline import group_deadline


def replay(x,ids,s,wait,chosen,service):
    arrivals=[]
    for i in chosen:
        rank=sum(ids[i]==ids[q] and (wait or q<=i) for q in chosen)
        arrivals.append(x[i]+s*rank)
    t=0.
    for v in sorted(arrivals):
        t=max(v,t)+service
    return t


@pytest.mark.parametrize("seed",range(42))
def test_compare_all_subsets(seed):
    r=np.random.default_rng(seed)
    n=1+seed%9
    x=r.integers(0,41,(n,1+seed%3))*.25
    ids=r.integers(1,5,n)
    step=float(r.choice([0.,.5,1.,2.25]))
    server=float(r.choice([.25,.75,1.,2.]))
    deadline=float(r.integers(0,100))*.25
    for hold in (True,False):
        s=group_deadline(x,ids,step,server,deadline,together=hold)
        best=n
        for times,v in zip(x.T,s["scenarios"]):
            ceil=n
            for k in range(1,n+1):
                fail=any(replay(times,ids,step,hold,c,server)>deadline for c in combinations(range(n),k))
                if fail:ceil=k-1;break
            best=min(best,ceil)
            assert v["limit"]==ceil
            if ceil<n:
                w=v["failure"]
                assert len(w)==len(set(w))==ceil+1
                t=replay(times,ids,step,hold,w,server)
                assert t==v["finish"]and t>deadline
            else:assert v["failure"]==[]and v["finish"] is None
        assert best==s["limit"]


def test_exact_deadline_and_ordering():
    a=np.zeros((3,1))
    assert group_deadline(a,[1,1,1],1.,1.,4.)["limit"]==3
    assert group_deadline(a,[1,1,1],1.,1.,4.,together=True)["limit"]==2
    assert group_deadline(a,[1,1,1],1.,1.,3.875,tolerance=.125)["limit"]==3
    v=group_deadline([[0,1],[2,0]],[1,1],2.,1.,6.)
    assert v["limit"]==1 and v["scenarios"][0]["failure"]==[0,1]
    assert v["scenarios"][0]["finish"]==7


@pytest.mark.parametrize("change",[
    {"step":-1},{"step":True},{"travel":[[0],[True]]},{"travel":[[1],[-2]]},
    {"groups":[1,0]},{"service":0},{"deadline":-1},{"tolerance":-1},
    {"travel":[[0],[np.nan]]},{"travel":np.ma.array([[1],[1]],mask=[[0],[1]])},
    {"groups":[0.5,1.]},{"groups":[1]},{"together":1},{"travel":[1,2]},
])
def test_invalid(change):
    cfg=dict(travel=[[0],[1]],groups=[1,1],step=2.,service=.75,deadline=5.)
    with pytest.raises(ValueError):group_deadline(**{**cfg,**change})
