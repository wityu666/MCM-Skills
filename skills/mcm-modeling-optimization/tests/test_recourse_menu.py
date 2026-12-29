from itertools import product
from pathlib import Path
import random
import sys
import pytest

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from recourse_menu import recourse_menu as menu


def test_nonanticipation_and_information_value():
    z=menu([[[0,2],[5,5]],[[9],[0,1]]],probabilities=[.25,.75])
    assert z['recovery_choices'][0][1]==[0,1] and z['expected_choices']==[0]
    assert z['value']==4.25 and z['evpi']==1.75 and z['minimax_choices']==[1]
    assert z['best_by_state'][0]==[2,5] and z['clairvoyant']==[9,5]


def test_unsettled_and_zero_probability_states():
    z=menu([[[0],[None]], [[],[1]]])
    assert z['status']=='NO_COMMON_PLAN' and z['minimax_choices']==[] and z['expected']is None
    assert menu([[[-4],[0]],[[10],[]]],probabilities=[1,0])['expected_choices']==[0]
    assert menu([[[-1],[2]],[[1],[0]]])['minimax_choices']==[0,1]


@pytest.mark.parametrize('seed',range(9))
def test_cartesian_recovery_comparison(seed):
    rng=random.Random(seed)
    a=[[[rng.randrange(-7,9)for _ in range(3)]for k in range(3)] for j in range(4)]
    r=menu(a,probabilities=[.25,.5,.25])
    payoff=lambda q:(q[0]+q[2]+2*q[1])/4
    values=[max(map(payoff,product(*p))) for p in a]
    assert r['expected']==values
    assert r['value']==max(values) and r['evpi']>=0
    assert r['evpi']==payoff([max(max(p[k])for p in a)for k in range(3)])-max(values)


@pytest.mark.parametrize('bad',[[],[[[None]]],[[[1],[float('nan')]]],[[[1]],[[1],[2]]],[[[True]]]])
def test_bad_grid(bad):
    with pytest.raises(ValueError):menu(bad)


@pytest.mark.parametrize('p',[[],[0,0],[1],[1,1],[True,False],[1.2,-.2]])
def test_bad_probabilities(p):
    with pytest.raises(ValueError):menu([[[2],[1]]],probabilities=p)
