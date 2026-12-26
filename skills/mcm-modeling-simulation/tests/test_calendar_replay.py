from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from calendar_replay import calendar_replay as replay


def test_both_sides_of_a_switch():
    x=replay([[2,2],[2,2],[2,2]],[1,2,0],[0,1,2],[.01,.02],100)
    assert x['final_cash']==pytest.approx(100*.99*.98/(1.01*1.02))
    assert x['fees']==pytest.approx(100-x['final_cash'])
    assert list(x['ledger'][:,6])==[1,2,1]
    assert x['max_drawdown']==pytest.approx(x['fees']/100)


def test_quote_calendar_block_and_mark_only():
    n=np.nan
    z=replay([[n,1],[2,1],[n,10],[4,1],[n,1]],[1,1,2,1,0],[0,0,2,2,0],[0,0])
    assert z['blocked']==3 and z['legs']==1
    assert z['final_cash'] is None and z['marked']==2
    assert list(z['ledger'][:,0])==[0,1,1,1,1]
    assert list(z['ledger'][:,3])==[1,1,1,2,2]
    # A missing destination quote does not trigger a sale into cash.
    z=replay([[1,1],[2,n],[1,3]],[1,2,0],[0,1,2],[0,0])
    assert z['blocked']==1 and z['final_cash']==1


def test_terminal_downside_and_prefix_invariance():
    rng=np.random.default_rng(10)
    p=rng.uniform(1,5,(40,3));p[::5,0]=np.nan
    r=rng.integers(0,4,40);seen=np.arange(40);rates=[0,.01,.005]
    full=replay(p,r,seen,rates,20)['ledger']
    for i in range(1,40):
        v=replay(p[:i],r[:i],seen[:i],rates,20)
        assert np.array_equal(v['ledger'],full[:i])
    assert np.allclose(full[:,2],full[:,3]+full[:,4])
    assert replay([[2],[1]],[1,1],[0,1],[0])['max_drawdown']==.5


@pytest.mark.parametrize('data',[
    ([[0]],[1],[0],[.1]),([[-1]],[1],[0],[.1]),([[np.inf]],[1],[0],[.1]),
    ([[1]],[1],[1],[.1]),([[1]],[1],[-1],[.1]),([[1]],[1],[.5],[.1]),
    ([[1]],[2],[0],[.1]),([[1]],[1.1],[0],[.1]),([[1]],[1],[0],[1]),
    ([[1]],[1],[0],[np.nan]),([[1]],[1],[0],[-.1]),([[1]],[0],[0],[0],False),
    ([[1]],[0],[0],[0],0),([[1]],[0],[0,1],[0])])
def test_bad_input(data):
    with pytest.raises(ValueError):replay(*data)
