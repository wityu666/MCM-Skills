from pathlib import Path
import sys,math,itertools
import pytest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from reservation_menu import reservation_menu as menu
c=[40,10,50,20,45,80]


def test_exact_cartesian_person_outcomes():
    rows=[[.35,5,.8,.25,1,1],[.65,4,.5,.5,0,2]]
    r=menu(2,rows,c)
    assert list(r['extra'])==[0,1,2,3]
    for ix,(_,d,p,v,k,l)in enumerate(rows):
        for j in range(4):
            q=min(j+2,d);ex=np.zeros(8)
            for choices in itertools.product(range(3),repeat=q):
                w=math.prod([1-p,p*(1-v),p*v][s]for s in choices)
                y=q-choices.count(0);b=max(0,y-2);u=min(k,choices.count(2),b)
                h=min(b-u,l);f=b-u-h
                net=q*40-10*min(y,2)-50-20*u-45*h-80*f
                ex+=w*np.array([q,min(y,2),b,int(b>0),u,h,f,net])
            assert np.allclose(ex,r['conditional'][ix,j],atol=1e-10,rtol=0)
    assert np.allclose(.35*r['conditional'][0]+.65*r['conditional'][1],r['mean'])


def test_state_risk_is_not_risk_at_average_show_rate():
    s=menu(1,[[.5,2,0,0,0,0],[.5,2,1,0,0,0]],c)
    t=menu(1,[[1,2,.5,0,0,0]],c)
    assert s['mean'][1,3]==.5 and t['mean'][1,3]==.25
    assert s['mean'][0,3]==t['mean'][0,3]==0


def test_demand_below_capacity_and_volunteer_limit():
    a=menu(5,[[1,0,0,0,0,0]],c)
    assert a['mean'].shape==(1,8) and a['mean'][0,-1]==-50
    x=menu(1,[[1,5,1,1,2,1]],c)
    assert np.array_equal(x['mean'][-1,:7],[5,1,4,1,2,1,1])
    assert x['mean'][-1,7]==5*40-10-50-2*20-45-80


@pytest.mark.parametrize('bad',[[.8,5,.5,.5,1,0],[1,5,1.1,.1,1,0],[1,5,.1,-1,1,0],
     [1,5,.1,.2,1,1.2],[1,5,.1,.1,0,-1],[1,2001,1,1,1,1],[1,5.1,0,0,0,0]])
def test_bad_probabilities_and_counts(bad):
    with pytest.raises(ValueError):menu(1,[bad],c)


@pytest.mark.parametrize('bad',[True,0,2001,1.5])
def test_bad_capacity(bad):
    with pytest.raises(ValueError):menu(bad,[[1,1,1,1,1,1]],c)
