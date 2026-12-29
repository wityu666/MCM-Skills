from pathlib import Path
from itertools import product
import sys
import pytest
import numpy as np

sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from standard_bounds import standard_bounds


def test_strict_reversal_complete():
    z=standard_bounds({'a':[9,10,0],'b':[1,2,0]},{'b':[6,10,0],'a':[1,1,0]},{'a':.5,'b':.5})
    assert z['first']['raw']>z['second']['raw']
    assert z['lower']==pytest.approx(.1) and z['upper']==z['lower'] and z['direction']=='second'


@pytest.mark.parametrize('seed',range(12))
def test_all_completions(seed):
    g=np.random.default_rng(seed)
    def arm():
        return {k:(int(g.integers(0,5)),4,int(g.integers(0,5))) for k in 'AB'}
    x,y=arm(),arm()
    w={'A':.7,'B':.3}
    def scores(c):
        return [sum(w[k]*(c[k][0]+p)/(4+c[k][2])for k,p in zip(w,r))
                for r in product(*(range(c[k][2]+1)for k in w))]
    a=standard_bounds(x,y,w)
    b=[v-u for u in scores(x)for v in scores(y)]
    assert a['lower']==pytest.approx(min(b))
    assert a['upper']==pytest.approx(max(b))
    z=standard_bounds(y,x,w)
    assert z['upper']==pytest.approx(-a['lower'])


def test_unobserved_and_zero_weight():
    a={'x':[0,0,2],'y':[0,0,0]}
    b={'x':[1,2,0],'y':[3,3,0]}
    z=standard_bounds(a,b,{'x':1,'y':0})
    assert z['first']['raw']is None and z['first']['standardized']is None
    assert (z['lower'],z['upper'],z['direction'])==(-.5,.5,'not_strict')


@pytest.mark.parametrize('bad',[[1,0,1],[True,1,2],[0,0,0],[-1,1,2],[1,2],[0,1,1.5]])
def test_bad_values(bad):
    with pytest.raises(ValueError):standard_bounds({'A':bad},{'A':[0,1,0]},{'A':1})


@pytest.mark.parametrize('weights',[{}, {'B':1},{'A':.5},{'A':True},{'A':float('nan')}])
def test_bad_weights(weights):
    with pytest.raises(ValueError):standard_bounds({'A':[0,1,0]},{'A':[0,1,0]},weights)
