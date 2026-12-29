from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec
from statistics import mean
import random

import pytest


spec=spec_from_file_location('guard',Path(__file__).parents[1]/'scripts/path_forecast.py')
mod=module_from_spec(spec)
spec.loader.exec_module(mod)
guard=mod.guard_path


def test_coverage_and_short_history():
    r=guard([10,20]*2,2,4)
    assert r['path']==[10,20]*2 and not r['folds']
    assert r['status']=='INSUFFICIENT_PATHS'
    assert all(v['min_without'] is None for v in r['candidates'])


def test_linear_scalar_and_delay():
    r=guard(range(1,29),1,2,windows=5,delay=1)
    assert r['origin']==28 and r['last_known']==27 and r['weight']==1
    assert r['damped'][0]==pytest.approx(29.44) and r['path'][0]==pytest.approx(28.72)
    assert [[f[k]for k in ('last_known','origin','first','last')]for f in r['folds']]==[
        [i,i+1,i+2,i+3]for i in range(16,25,2)]
    assert guard(range(1,29),1,2,buffer=10)['status']=='KEEP_SEASONAL'


def test_cycles_and_differences():
    d=guard([7,9,15]*21,3,4,delay=2)
    assert d['seasonal']==[15,7,9,15]
    assert d['damped']==pytest.approx(d['seasonal'])
    assert d['path']==d['seasonal'] and d['weight']==0
    # Three complete cycles, recent mean 8, seasonal components -1 and +1,
    # previous seasonal differences 2 and 2. Center offset 1/2.
    t=guard([3,5,5,7,7,9],2,2)
    assert t['damped']==pytest.approx([7.5+.8**.5,9.5+.8**.5+.8])


@pytest.mark.parametrize('m,h,delay',[(1,1,0),(2,7,0),(7,3,1),(12,18,3),(3,2,7)])
def test_full_path_backtest_is_prefix_only(m,h,delay):
    rng=random.Random(131)
    raw=[rng.uniform(-2,2)+j%5+.02*j for j in range(300)]
    state=guard(raw,m,h,delay=delay)
    for i,row in enumerate(state['folds']):
        visible=raw[:row['last_known']+1]
        assert row['origin']-row['last_known']==delay
        if i:
            assert row['first']>state['folds'][i-1]['last']
        again=guard(visible,m,h,delay=delay)
        truth=raw[row['first']:row['last']+1]
        assert len(truth)==h
        def mae(w):
            return mean(abs(t-((1-w)*a+w*b))for t,a,b in zip(truth,again['seasonal'],again['pool']))
        assert row['gains']==pytest.approx([mae(0)-mae(w)for w in mod.GRID])
    for i,value in enumerate(state['candidates']):
        gains=[a['gains'][i]for a in state['folds']]
        assert value['min_without']==pytest.approx(min(mean(gains[:j]+gains[j+1:])for j in range(len(gains))))


@pytest.mark.parametrize('history,period,horizon,options',[
    ([],1,1,{}),('1234',1,1,{}),([False,3],1,1,{}),([2,4],2,1,{}),
    ([1,float('nan')],1,2,{}),([2,3],0,1,{}),([2,3],1,1.2,{}),([1,2],1,2,{'minimum':1}),
    ([1,2],1,1,{'buffer':-1}),([1,2],1,1,{'delay':True}),([1,2],1,2,{'windows':0})])
def test_invalid_inputs(history,period,horizon,options):
    with pytest.raises(ValueError):
        guard(history,period,horizon,**options)


@pytest.mark.parametrize('m,h,delay',[(1,1,1),(1,16,0),(4,8,3),(7,21,0),(24,48,5)])
def test_every_adversarial_target_obeys_mae_budget(m,h,delay):
    rng=random.Random(81745)
    for _ in range(10):
        y=[rng.uniform(-15,15)+i/2+20*(i%m)for i in range(180)]
        r=mod.bounded_path(y,m,h,budget=.08,delay=delay)
        s=r['seasonal']
        assert s==[y[-m+(delay+i)%m] for i in range(h)]
        for truth in [s,r['path'],[rng.uniform(5,10)for _ in range(h)]]:
            assert mean(abs(t-p)-abs(t-b) for t,p,b in zip(truth,r['path'],s))<=r['mae_increase_bound']+1e-10
        assert mod.bounded_path(y,m,h,budget=0,delay=delay)['path']==s


def test_deterministic_season_and_flat_tails():
    assert mod.bounded_path([5,1,2]*5,3,7,delay=1)['path']==[1,2,5,1,2,5,1]
    assert mod.bounded_path(list(range(80))+[3]*20,1,5)['path']==[3]*5
    assert mod.bounded_path(range(20),1,8,budget=.2)['factor']<1
    with pytest.raises(ValueError):mod.bounded_path([3,4],1,1,budget=-1)
