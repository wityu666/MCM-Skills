from pathlib import Path
import sys,itertools
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from vote_replay import vote_replay
from rank_support import rank_support


@pytest.mark.parametrize('tie',['fans','judges'])
def test_matches_independent_permutation_counts(tie):
    x=[3.,1.,4.,1.,5.,9.]
    v=np.array(list(itertools.permutations(range(1,7))))/21
    z=vote_replay(x,v,tie=tie)
    jr=[4.,5.5,3,5.5,2,1]
    assert list(z['judge_ranks'])==jr
    for j in range(len(x)):
        count=rank_support(jr,j,tie=tie)
        r=z['rank']['order'][:,-2:]
        assert int((r[:,-1]==j+1).sum())==count['last']
        assert int((r==j+1).sum())==count['bottom_two']
    for i in range(len(v)):
        a=z['share']['order'][i]
        scores=np.array(x)/sum(x)+v[i]
        assert np.max(np.diff(scores[a-1]))<=1e-12
        j=int(z['share']['save_exit'][i])
        assert x[j-1]==min(x[a[-1]-1],x[a[-2]-1])


def test_multiple_exits_and_column_relabeling():
    x=[8,10,4,7];v=[[.1,.2,.4,.3],[.4,.2,.1,.3]]
    a=vote_replay(x,v,bottom=2)
    assert a['share']['save_exit'] is a['rank']['save_exit'] is None
    assert a['share']['exits'].shape==(2,2)
    perm=np.array([2,0,1,3])
    b=vote_replay(np.array(x)[perm],np.array(v)[:,perm],bottom=2)
    for k in ('share','rank'):
        assert np.array_equal(perm[b[k]['order']-1]+1,a[k]['order'])
    assert np.array_equal(b['disagree'],a['disagree'])


def test_break_ties_and_expose_different_roles():
    z=vote_replay([3,1],[[.25,.75]])
    assert z['rank']['exits'][0,0]==z['share']['exits'][0,0]==1
    assert z['rank']['save_exit'][0]==2
    q=vote_replay([3,1],[[.25,.75]],tie='judges')
    assert q['rank']['exits'][0,0]==q['share']['exits'][0,0]==2


@pytest.mark.parametrize('x,v,opt',[([1],[[1]],{}),([1,2],[[.5,.5]],{}),
    ([1,2],[[.2,.5]],{}),([1,2],[[.1,.2,.7]],{}),([1,-1],[[.3,.7]],{}),([0,0],[[.3,.7]],{}),
    ([1,2],[[.6,.4]],{'bottom':2}),([1,2],[[.6,.4]],{'bottom':True}),
    ([1,2],[[.6,.4]],{'judge_weight':np.nan}),([1,2],[[.6,.4]],{'tie':'none'})])
def test_reject_invalid_input(x,v,opt):
    with pytest.raises(ValueError):vote_replay(x,v,**opt)
