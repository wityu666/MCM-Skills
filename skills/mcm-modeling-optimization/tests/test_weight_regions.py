import sys
from pathlib import Path
from fractions import Fraction
import random
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from weight_regions import weight_regions, minimax_regret


def test_endpoints_duplicates_unsupported_and_tie():
    z=weight_regions([[1,0],[0,1],[.6,.3],[.5,.5],[.5,.5],[0,.9],[1,-2]])
    assert z[2]['pareto'] and z[2]['interval'] is None
    assert z[3]['interval']==z[4]['interval']==(Fraction(1,2),Fraction(1,2))
    assert z[5]['interval'] is None and z[5]['dominated_by']==[1]
    assert z[6]['interval']==(1,1) and not z[6]['pareto']
    assert z[0]['interval']==(Fraction(1,2),1)
    assert weight_regions([[8,9]])[0]['interval']==(0,1)


def test_exact_decimal_not_rounded_away():
    w=weight_regions([['1','0'],['0','1'],['0.5000000000000000001','.5']])
    assert w[2]['interval'][0]<w[2]['interval'][1]
    assert w[0]['interval'][0]==Fraction(5000000000000000000,9999999999999999999)


def test_direct_sweep_of_every_break_and_between():
    rng=random.Random(37)
    for _ in range(50):
        xy=[(rng.randrange(-2,6),rng.randrange(-2,6))for _ in range(9)]
        rows=weight_regions(xy)
        cuts=sorted({0,1}|{p for r in rows if r['interval'] for p in r['interval']})
        probes=cuts+[(Fraction(p)+q)/2 for p,q in zip(cuts,cuts[1:])]
        for p in probes+[Fraction(i,17) for i in range(18)]:
            direct=[p*x+(1-p)*y for x,y in xy]
            active=[i for i,v in enumerate(direct)if v==max(direct)]
            assert active==[j for j,r in enumerate(rows)if r['interval'] and r['interval'][0]<=p<=r['interval'][1]]


def test_no_common_feasible_action_and_informed_bound():
    z=minimax_regret([[4,2,4,None],[0,3,0,6]])
    assert z['choices']==[1] and z['scenario_best']==[4,6]
    assert z['worst_regret']==[6,3,6,None] and z['binding_scenarios'][1]==[1]
    assert minimax_regret([[7,None],[None,5]])['choices']==[]
    assert minimax_regret([[0,0],[1,1]])['choices']==[0,1]


@pytest.mark.parametrize('v',[[],[[3]],[[3,4,5]],[[True,1]],[[None,0]],[["nan",.1]],
                              [[float("inf"),1]],[["1e500",1]],['10']])
def test_invalid_candidate(v):
    with pytest.raises(ValueError):weight_regions(v)


@pytest.mark.parametrize('v',[[],[[1,2],[1]],[[None,None]],[[0,float('nan')]],[[False]],['1']])
def test_invalid_payoff(v):
    with pytest.raises(ValueError):minimax_regret(v)
