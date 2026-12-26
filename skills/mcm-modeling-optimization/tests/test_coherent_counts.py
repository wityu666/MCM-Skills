from pathlib import Path
import importlib.util
from itertools import product
import numpy as np
import pytest

spec = importlib.util.spec_from_file_location(
    'nested_count_decisions',Path(__file__).parents[1]/'scripts/coherent_counts.py')
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


def test_marginal_medians_need_not_obey_a_budget():
    # Three equally likely single winners. Every individual median is zero.
    x = np.repeat(np.eye(3,dtype=int)[:, :, None],2,axis=2)
    assert not np.median(x,axis=0).any()
    out = s.coherent_counts(x)
    assert out['decision'].sum(axis=0).tolist()==[1,1]
    assert out['mean_absolute_sum']==out['dual_bound']==pytest.approx(8/3)


@pytest.mark.parametrize('g,t', [(0,0),(0,4),(1,3),(2,3),(3,3),(1,5)])
def test_compare_with_every_small_allocation(g,t):
    rng=np.random.default_rng(g+t)
    allpairs = np.array([r for r in product(range(t+1),repeat=3) if sum(r)==t])
    alphabet = [(a,b) for b in allpairs for a in product(range(g+1),repeat=3)
                if sum(a)==g and np.all(a<=b)]
    for n in (1,2,9,18):
        arr=np.array([alphabet[i] for i in rng.integers(len(alphabet),size=n)]).transpose(0,2,1)
        out=s.coherent_counts(arr)
        assert out['decision'].shape==(3,2)
        best=min(np.abs(arr-np.column_stack((a,b))).sum() for a,b in alphabet)
        assert n*out['mean_absolute_sum']==pytest.approx(best)
        assert np.abs(arr-out['decision']).sum()==best


@pytest.mark.parametrize('arg',[
    [],[[1,2]],[[[1,0]]],[[[0,1]],[[0,2]]],[[[1.2,2]]],
    [[[0,float('nan')]]],[[[False,True]]],[[[-1,1]]],[[['1','2']]],[[[0,2**54]]]])
def test_invalid_scenarios(arg):
    with pytest.raises(ValueError):
        s.coherent_counts(arg)


def test_compressed_tiers_scale_with_distinct_observations():
    x=np.array([[[500000,1000000],[0,0]], [[0,0],[500000,1000000]]])
    y=s.coherent_counts(x)
    assert y['arcs']<=14 and y['mean_absolute_sum']==1500000
