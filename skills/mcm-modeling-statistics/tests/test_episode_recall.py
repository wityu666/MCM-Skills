from pathlib import Path
import sys
import pytest
import random

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from episode_recall import episode_recall


def sample(**kwargs):
    d=dict(times=[1,2,3,7],scores=[.5,.9,.5,.7],events=[1,4,5,9],end=9,horizon=3,cutoff=.5,cooldown=1,budget=5)
    return episode_recall(**{**d,**kwargs})


def test_duplicates_do_not_collect_a_second_hit():
    s=sample()
    assert s['issued']==[1,2,3,7] and s['matched']==[(1,4),(7,9)]
    assert s['hits']==s['false_alarms']==s['eligible']==2
    assert s['precision']==s['recall']==s['f1']==.5
    assert s['conditional_recall']==1 and s['conditional_f1']==pytest.approx(2/3)
    assert sample(cooldown=2,budget=2)['issued']==[1,3]
    assert sample(events=[])['issued']==s['issued']


def test_no_denominator():
    assert sample(budget=0)['precision'] is None and sample(budget=0)['recall']==0
    assert sample(events=[])['recall'] is None and sample(events=[])['precision']==0
    no=sample(events=[],times=[],scores=[])
    assert no['precision'] is no['recall'] is no['conditional_recall'] is no['f1'] is None
    assert sample(events=[1])['conditional_recall'] is None


def test_clock_direct_forward_scan():
    gen=random.Random(24)
    for _ in range(80):
        times=sorted(gen.sample(range(90),30))
        ps=[gen.random() for _ in times]
        y=sorted(gen.sample(range(1,91),15))
        r=episode_recall(times,ps,y,end=90,horizon=8,cutoff=.6,cooldown=4,budget=7)
        targets={j:next((k for k in range(j+1,j+9) if k in y),None)for j in times}
        observed=set()
        chosen=[]
        for j,p in zip(times,ps):
            if p>=.6 and len(chosen)<7 and (not chosen or j>=chosen[-1]+4):
                chosen.append(j);observed.add(targets[j])
        assert r['issued']==chosen and r['hits']==len(observed-{None})
        assert r['eligible']==len(set(targets.values())-{None})


@pytest.mark.parametrize('kw',[{'end':8},{'horizon':0},{'cutoff':1.1},{'cutoff':False},
    {'events':[1,4,4,5]},{'scores':[.5,.8,.9,float('nan')]},{'scores':[.1]},
    {'times':[1,3,2,7]},{'times':[1,2,3,9]},{'budget':-1},{'cooldown':0},{'events':[1.1]}])
def test_reject(kw):
    with pytest.raises(ValueError):sample(**kw)
