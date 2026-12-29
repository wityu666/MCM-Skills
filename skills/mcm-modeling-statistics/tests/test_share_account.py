from pathlib import Path
from importlib.util import module_from_spec,spec_from_file_location
import pytest
spec=spec_from_file_location('acc',Path(__file__).parents[1]/'scripts/share_account.py')
m=module_from_spec(spec);spec.loader.exec_module(m)


def compare(a,b):
    return m.share_account(a,b,disjoint=True)


def test_joint_decline_despite_individual_progress():
    before={'A':(9,10),'B':(1,10)};after={'B':(19,100),'A':(1,1)}
    d=compare(before,after)
    assert d['before']==.5 and d['within']>0 and d['change']<0
    assert d['mix']==pytest.approx(d['change']-d['within'])
    e=compare(after,before)
    for k in ('mix','within','change'):assert d[k]==pytest.approx(-e[k])
    assert compare(before,dict(reversed(list(after.items()))))==d


def test_simple_and_constant():
    z=compare({'a':[0,1]},{'a':[2,2]})
    assert z['within']==1 and not z['mix']
    t=compare({'a':[1,1],'b':[0,1]},{'a':[2,2],'b':[0,2]})
    assert t['mix']==t['change']==t['within']==0


@pytest.mark.parametrize('bad',[{}, {'a':[0,0]}, {' a':[1,1]}, {'b':[1,2]}, {'a':[True,4]}, {'a':[None,1]},
                                {'a':[4,3]}, {'a':[-1,2]}, {'a':[1,float('inf')]}, {'a':[2]}])
def test_bad_input(bad):
    with pytest.raises(ValueError):compare({'a':[1,2]},bad)


def test_explicit_hypothesis():
    with pytest.raises(ValueError):m.share_account({'a':[1,2]},{'a':[1,2]},disjoint=False)
