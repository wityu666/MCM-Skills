"""Check ranks, missing identities, pre-issue groups and losses independently."""
from pathlib import Path
import numpy as np
from fractions import Fraction
from math import ceil
import pytest
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from count_bands import count_bands, score_bands


@pytest.mark.parametrize("n,alpha",[(0,.2),(3,.2),(4,.2),(8,.1),(9,.1),(99,.29),(99,.01),(199,.71)])
def test_rank_and_unbounded(n,alpha):
    row=count_bands(list(range(n)),np.zeros(n),np.zeros(n),[3.],[8],alpha=alpha)["rows"][0]
    r=ceil((n+1)*(1-Fraction(str(alpha))))
    assert row["rank"]==r and row["n"]==n
    if r>n:
        assert row["threshold"] is None and row["lower"] is None and row["upper"] is None
    else:
        assert row["threshold"]==r-1 and row["upper"]==3+3*(r-1)
        assert row["lower"]==max(0,3-3*(r-1))


def test_count_scale_and_unavailable_group():
    # Standardized residuals 0,1,2,3 and a single high-volume observation.
    s=count_bands([3,5,9,15,200],[3]*5,[0,3,8,15,100],[2.,7.],[8,21],alpha=.2,split=20)
    a,b=s["rows"]
    assert a==dict(point=2,group="low",n=4,rank=4,threshold=3.,lower=0.,upper=11.)
    assert b["upper"]is None and b["group"]=="high" and b["n"]==1
    assert "truth"not in a
    l=count_bands([8]*5,[4]*5,[3]*5,[10],[8],alpha=.2,scale="relative")["rows"][0]
    assert l["lower"]==1 and l["upper"]==19


def test_scores_direction_unobserved_and_unissued_are_separate():
    z=score_bands([1,9,4,None,0,None],[(2,3),(1,7),(4,4),(1,3),None,None],
                  ["a","a","b","c","c","c"],alpha=.2)
    m=z["overall"]
    assert m["n"]==6 and m["scored"]==3 and m["missing_outcome"]==m["missing_interval"]==2
    assert m["covered"]==1 and m["below"]==1 and m["above"]==1
    assert m["coverage"]==pytest.approx(1/3.)
    assert m["score"]==pytest.approx((1+10+6+20)/3)
    assert z["groups"]["a"]["coverage"]==0.0 and z["groups"]["b"]["coverage"]==1.0
    assert z["groups"]["c"]["coverage"] is None and z["groups"]["c"]["width"]is None
    assert score_bands([],[],[])["overall"]["n"]==0


@pytest.mark.parametrize("bad",[
    dict(scale="proportional"),dict(split=0),dict(split=1.2),dict(alpha=True),dict(alpha=0),
    dict(alpha=-.2),dict(alpha=1.1),dict(point=[0.,np.inf]),dict(point=[1]),dict(actual=[1,2.5]),
    dict(new_previous=[1,False]),dict(new_point=[]),dict(new_point=[1,-1]),
    dict(previous=np.ma.array([1,4],mask=[0,1])),dict(new_previous=[3.,2**55]),
])
def test_reject_count_errors(bad):
    v=dict(actual=[1,2],point=[0.,2.1],previous=[3,4],new_point=[1,1.5],new_previous=[1,2])
    with pytest.raises(ValueError):count_bands(**{**v,**bad})


@pytest.mark.parametrize("bad",[
    dict(bands=[(None,3)]),dict(bands=[(-1,2)]),dict(bands=[(3,2)]),dict(bands=[(np.nan,2)]),
    dict(bands=[(1.,True)]),dict(actual=[np.nan]),dict(actual=[1,2]),dict(groups=['']),dict(groups=[]),
    dict(actual=[1.2]),dict(alpha=1.),
])
def test_reject_incomplete_records(bad):
    with pytest.raises((TypeError,ValueError)):score_bands(**{**dict(actual=[2],bands=[[0,3]],groups=["c"]),**bad})
