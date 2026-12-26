from pathlib import Path
import sys,math,random
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from packing_witness import packing_witness as verify


def test_empty_single_touches_and_overlap():
    assert verify([1,1],[])['wall_margin'] is None
    p=[1,1,2,2,0]
    one=verify([2,2],[p])
    assert one['feasible'] and one['pair_margin'] is None and one['wall_margin']==0
    assert not verify([2,2],[p],wall=.001)['feasible']
    assert verify([4,2],[p,[3,1,2,2,0]])['feasible']
    assert verify([4,2],[p,[3,1,2,2,0]],gap=.1)['pair_margin']==pytest.approx(-.1)
    assert verify([4,2],[p,p])['pair_margin']==-2
    assert not verify([4,2],[p,[2.9,1,2,2,0]])['feasible']


def test_mixed_corners_and_limiting_pair():
    z=[[1,1,2,2,1],[3,1,2,2,0],[4.9,1,2,2,.5]]
    a=verify([6,2],z)
    assert not a['feasible'] and a['limiting_pair']==(2,3)
    assert verify([6,2],z,tol=.10001)['feasible']
    x=verify([4,4],[[1,1,2,2,.25],[2.9,2.9,2,2,.25]])
    assert x['pair_margin']==pytest.approx(.4*math.sqrt(2)-.5)
    assert x['feasible']


def test_exact_circle_formula_and_rigid_axis_swap():
    g=random.Random(4)
    for _ in range(90):
        items=[[g.uniform(1,8),g.uniform(1,11),2*r,2*r,r]for r in (g.random() for _ in range(5))]
        a=verify([9,12],items,gap=.1)
        b=verify([12,9],[[y,x,h,w,r]for x,y,w,h,r in items],gap=.1)
        val=min(math.dist(u[:2],v[:2])-u[-1]-v[-1]-.1 for j,u in enumerate(items)for v in items[j+1:])
        assert a['pair_margin']==pytest.approx(val) and a['pair_margin']==b['pair_margin']
        assert a['feasible']==(val>=0)


@pytest.mark.parametrize('item',[[1,1,0,1,0],[1,1,1,1,.6],[1,1,1,1,-1],
                                 [math.nan,1,1,1,0],[True,1,1,1,0],[1,1,1,1]])
def test_bad_shape(item):
    with pytest.raises(ValueError):verify([2,2],[item])


@pytest.mark.parametrize('kw',[{'gap':-.5},{'wall':-1},{'tol':math.nan},{'tol':-1}])
def test_invalid_settings(kw):
    with pytest.raises(ValueError):verify([1,1],[],**kw)
