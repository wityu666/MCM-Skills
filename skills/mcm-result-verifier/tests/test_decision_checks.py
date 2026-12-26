"""Direct enumerations for ties and composition reversal."""
from pathlib import Path
import sys
import itertools
import random
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from decision_checks import paired_change,review_bounds


def test_randomized_exact_small_reviews():
    rng=random.Random(2101)
    for _ in range(55):
        n=rng.randint(1,9)
        s=[rng.randrange(3) for _ in range(n)]
        y=[rng.choice([0,1,None]) for _ in range(n)]
        for k in range(n+1):
            x=review_bounds(s,y,k)
            choices=list(itertools.combinations(range(n),k))
            best=max(sum(s[i] for i in z)for z in choices)
            tied=[z for z in choices if sum(s[i] for i in z)==best]
            possible=[(sum(y[i]==1 for i in z),sum(y[i]!=0 for i in z))for z in tied]
            assert x['extreme_yield_bounds']==[min(p[0]for p in possible),max(p[1]for p in possible)]
            assert x['expected_yield_bounds']==pytest.approx(
                [sum(col)/len(col)for col in zip(*possible)])
            assert x['random_known_hits']==pytest.approx(
                sum(sum(y[i]==1 for i in z) for z in choices)/len(choices))
            assert (x['precision_bounds'] is None)==(k==0)
            assert x==review_bounds(reversed(s),reversed(y),k)


def test_tie_is_broken_without_truth_access():
    r=review_bounds([3,2,2,2,1],[None,1,None,0,1],2)
    assert (r['take_from_tie'],r['tied'],r['strictly_above'])==(1,3,1)
    assert r['expected_yield_bounds']==pytest.approx([1/3,5/3])
    assert r['extreme_yield_bounds']==[0,2]
    assert r['precision_bounds']==[0,1]
    assert review_bounds([1,2],[None,None],1)['expected_unknown']==1
    assert review_bounds([1],[0],1)['precision_bounds']==[0,0]


@pytest.mark.parametrize('args',[([],[],0),([1],[],0),([1],[0],2),([1],[1],True),
    ([1],[0],-1),([1],[1],0.5),([float('nan')],[1],0),([True],[0],1),
    ([1],[False],1),([1],[-1],1),([1],[float('nan')],1),([1],[2],1)])
def test_invalid_selection(args):
    with pytest.raises(ValueError):
        review_bounds(*args)


def test_population_mix_can_reverse_an_observed_trend():
    cells=[('a',0,100,100),('a',1,2,1),('b',0,4,1),('b',1,500,100)]
    d=paired_change(cells)
    assert d['raw_change']>0 and d['unit_change']==d['fixed_change']==1
    x=paired_change([('b',0,400,100),('b',1,5,1),('a',0,1,1),('a',1,200,100)])
    assert x['raw_change']<0 and x['unit_change']==x['fixed_change']==1
    assert paired_change(cells,minimum=2)['unit_change'] is None


def test_movers_sparse_and_single_window_do_not_pollute_the_denominator():
    r=paired_change([('A',0,20,4),('B',0,6,3),('C',0,1,1),
                     ('A',1,12,3),('B',1,9,3),('D',1,15,3)])
    assert r['records']==[8,9] and r['entered']==r['exited']==1 and r['common']==2
    assert r['raw_change']==pytest.approx(4-27/8)
    assert r['unit_change']==0 and r['fixed_change']==pytest.approx(-1/7)
    missing=paired_change([('X',1,3,1)])
    assert missing['raw_change'] is None and missing['eligible']==0


@pytest.mark.parametrize('cells',[[],[('a',0,1,1),('a',0,2,1)],[('a',2,1,1)],
                                    [('a',1,2,0)],[(1,1,1,1)],[('a',0,float('inf'),1)],
                                    [['X',1,4]], [('a',1,1,True)],[('a',0,1,1.25)]])
def test_invalid_changes(cells):
    with pytest.raises(ValueError):
        paired_change(cells)
