from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import numpy as np
import pytest
spec=spec_from_file_location('receiver',Path(__file__).parents[1]/'scripts/merge_queue.py')
m=module_from_spec(spec);spec.loader.exec_module(m)


def test_two_lane_structures_and_censoring():
    a=[[8,8],[0,0],[0,0],[0,0]]
    cap=[[10,10]]*4;turn=[[1,0],[0,1]];svc=[[2,10]]*4
    common=m.merge_queue(a,cap,turn,svc,[0,0])
    sep=m.merge_queue(a,cap,turn,svc,[0,0],coupling='separate')
    assert np.array_equal(common['pending'],[12,8,4,0])
    assert np.array_equal(sep['pending'],[6,4,2,0])
    q=m.merge_queue(a,cap,[[.5],[.25]],[[0]]*4,[0],coupling='separate')
    assert q['pending'][-1]==6 and q['exit_cumulative'][-1]==10
    assert q['max_balance_residual']==0


def test_unserved_loads_are_not_pretend_zeroes():
    r=m.merge_queue([[10],[0]],[[5],[5]],[[.4]],[[0],[0]],[8])
    assert list(r['upstream'].flat)==[5,0]
    assert list(r['downstream'].flat)==[2,4]and list(r['exit_cumulative'])==[3,6]
    assert r['pending'][-1]==4


@pytest.mark.parametrize('mode',['common','separate'])
def test_movement_balance_and_permutation(mode):
    gen=np.random.default_rng(798)
    for _ in range(10):
        a=gen.uniform(2,10,(12,4));c=gen.uniform(0,13,a.shape);p=gen.uniform(0,1/3,(4,3))
        b=gen.uniform(0,6,(12,3));space=gen.uniform(.2,2,3)
        x=m.merge_queue(a,c,p,b,space,coupling=mode)
        f=x['by_movement']
        assert (x['crossed']<=c+1e-10).all()
        assert (x['downstream']<=space+1e-10).all()
        assert (x['served']<=b+1e-10).all()
        assert np.allclose((a-x['crossed']).cumsum(axis=0),x['upstream'])
        assert np.allclose((f[:,:,:3].sum(1)-x['served']).cumsum(axis=0),x['downstream'])
        assert np.all(f.sum(0)[:,:3]<=a.sum(0)[:,None]*p+1e-9)
        y=m.merge_queue(a[:,::-1],c[:,::-1],p[::-1,::-1],b[:,::-1],space[::-1],coupling=mode)
        assert np.allclose(x['exit_cumulative'],y['exit_cumulative'])


def test_suffix_critical_slot():
    assert m.deadline_limit([0,0],[6,1],2)['limit']is None
    assert m.deadline_limit([0,9],[6,1],1)['status']=='LATE_ARRIVAL'
    a=m.deadline_limit([1,4],[20,2],2)
    assert a['limit']==.5 and a['critical_start']==1


def test_replay_matches_independent_suffix_bound():
    gen=np.random.default_rng(0)
    for _ in range(40):
        a=gen.uniform(1,6,10);b=gen.uniform(1,10,10)
        d=m.deadline_limit(a,b,10)
        for scale in (.999,1.001):
            left=0.
            for arrival,capacity in zip(a,b):
                left=max(0,left+arrival*d['limit']*scale-capacity)
            assert (left<1e-9)==(scale<1)


@pytest.mark.parametrize('invalid',[
    ([[1]],[[1]],[[1.1]],[[1]],[1]),([[None]],[[1]],[[0]],[[1]],[0]),
    ([[1]],[[True]],[[0]],[[1]],[1]),([[1]],[[1]],[[1,0]],[[1]],[1]),
    ([[1]],[[1]],[[1]],[[1]],[-1]),([[1]],[[1]],[[1]],[[np.nan]],[1])])
def test_invalid(invalid):
    with pytest.raises(ValueError):m.merge_queue(*invalid)
