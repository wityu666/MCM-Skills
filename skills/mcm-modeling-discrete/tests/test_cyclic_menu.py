from itertools import product
import numpy as np
from pathlib import Path
import pytest
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from cyclic_menu import cyclic_menu


@pytest.mark.parametrize("seed",range(35))
def test_enumerated_cycles_and_each_start(seed):
    rnd=np.random.default_rng(seed)
    n,m=2+seed%5,1+seed%4
    ok=rnd.random((n,m))>.19
    c=rnd.integers(0,13,(n,m))
    arcs=rnd.random((n,m,m))>.31
    out=cyclic_menu(ok,c,arcs)
    options=[(sum(int(c[i,j])for i,j in enumerate(path)),path[0],*reversed(path[1:]))
             for path in product(range(m),repeat=n)
             if all(ok[i,j]and arcs[i,j,path[(i+1)%n]]for i,j in enumerate(path))]
    if not options:
        assert out==dict(status="INFEASIBLE",cost=None,choice=None,by_start=[None]*m)
    else:
        opt=min(options)
        assert out["status"]=="OPTIMAL" and out["cost"]==opt[0]
        assert out["choice"]==[opt[1],*reversed(opt[2:])]
        assert out["by_start"]==[min((v[0]for v in options if v[1]==s),default=None)for s in range(m)]


def test_seam_is_not_optional():
    q=np.ones((3,2),bool)
    a=np.ones((3,2,2),bool)
    a[2,0,0]=False
    v=cyclic_menu(q,[[0,6],[0,4],[0,2]],a)
    assert v["choice"]==[0,0,1]and v["cost"]==2 and v["by_start"]==[2,6]
    a[2]=False
    assert cyclic_menu(q,[[0,6],[0,4],[0,2]],a)["status"]=="INFEASIBLE"


@pytest.mark.parametrize("bad",["float","bool","large","mask","axis","negative","nonbool","one","empty"])
def test_invalid_cases(bad):
    q=np.ones((3,2),bool);a=np.ones((3,2,2),bool);c=np.ones((3,2),np.int64)
    if bad=="float":c=c.astype(float)
    if bad=="bool":c=[[1,True],[0,2],[1,3]]
    if bad=="large":c[0,1]=2**53
    if bad=="mask":q=np.ma.array(q,mask=False)
    if bad=="axis":a=a[:,:1]
    if bad=="negative":c[2,0]=-1
    if bad=="nonbool":a=a.astype(int)
    if bad=="one":q,c,a=q[:1],c[:1],a[:1]
    if bad=="empty":q,c,a=q[:0],c[:0],a[:0]
    with pytest.raises(ValueError):cyclic_menu(q,c,a)
