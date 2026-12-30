from pathlib import Path
import sys
import pytest
import numpy as np

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from lag_comparison import issue_lags,compare_lags


def test_late_outcomes_and_true_zeros():
    a=compare_lags([6,3,None,0,0,8,2],[1,3],targets=[3,4,5,6])
    assert [r['target'] for r in a['rows']if r['paired']]==[4,6]
    assert a['n']==2 and a['zero_count']==1 and a['absolute_total']==2
    assert [m['mae']for m in a['metrics']]==[3,2.5]
    b=compare_lags([6,3,None,0,0,8,2],[1,3],released=[0,4,None,3,4,5,8],targets=[3,4,5,6])
    assert b['rows'][1]['forecasts'][1]['reason']=='unreleased'
    assert b['rows'][-1]['actual']is None and b['rows'][-1]['label_issue']=='unreleased_actual'
    assert b['n']==0 and b['metrics'][0]['mae'] is None
    assert compare_lags([6,3,None,0,0,8,2],[1,3],released=[0,4,None,3,4,5,8],
                        targets=[3,4,5,6],as_of=8)['n']==1


def test_all_zeros_denominator_and_unsupported_history():
    r=compare_lags([1,0,0],[1],targets=[1,2])
    assert r['n']==2 and r['metrics'][0]['wape']is None and r['metrics'][0]['mae']==.5
    assert issue_lags([],[1])[0]['reason']=='short_history'
    assert issue_lags([0],[1])[0]['value']==0


@pytest.mark.parametrize('seed',range(7))
def test_compare_vs_independent_shift(seed):
    rng=np.random.default_rng(seed)
    y=rng.normal(size=50);y[rng.random(50)<.1]=np.nan
    times=np.arange(50)+rng.integers(0,3,size=50)
    a=compare_lags([v if np.isfinite(v)else None for v in y],[1,3,7],
                   released=times,targets=range(4,50),as_of=51)
    pairs=[i for i in range(7,50)if np.isfinite(y[i]) and
           all(np.isfinite(y[i-k])and times[i-k]<i for k in (1,3,7))]
    assert a['n']==len(pairs)>0
    for k,r in zip([1,3,7],a['metrics']):
        assert r['mae']==pytest.approx(np.mean([abs(y[i]-y[i-k])for i in pairs]))
    assert issue_lags([2,10],[1,2],released=[0,4])[0]['value']is None


@pytest.mark.parametrize('arg',[dict(lags=[1,1]),dict(lags=[0]),dict(lags=[]),dict(targets=[]),
    dict(targets=[2,1]),dict(targets=[0]),dict(targets=[3]),dict(values=[True,0,2]),
    dict(values=[1,2,float('nan')]),dict(released=[1,2]),dict(released=[0,0,3]),dict(released=[0,None,2])])
def test_reject_bad_data(arg):
    with pytest.raises(ValueError):compare_lags(**{**dict(values=[1,2,3],lags=[1],targets=[1,2]),**arg})

@pytest.mark.parametrize("column", ["values", "released", "lags", "targets"])
def test_unordered_clock(column):
    p = dict(values=[1,2,3,4], lags=[1], released=[0,1,2,3], targets=[2,3])
    p[column] = set(p[column])
    with pytest.raises(ValueError):
        compare_lags(**p)
