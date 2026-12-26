import sys
from pathlib import Path
import pytest
import numpy as np
from scipy.special import logsumexp
from scipy.optimize import brentq,minimize

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from choice_logit import choice_logit,predict_choice


def test_independent_binary_root_and_nonidentifiable_constant():
    x=[[1,0],[1,1],[2,0],[2,1],[3,0],[3,1]]
    r=choice_logit(x,[2,2,2],[0,1,0,1,1,0],ridge=.5)
    expected=brentq(lambda t:3/(1+np.exp(-t))-2+.5*t,-4,4)
    assert abs(r['beta'][0])<1e-13 and abs(r['beta'][1]-expected)<1e-8
    assert r['gradient_norm']<=1e-8


def test_numerical_optimizer_and_permutation_invariance():
    rng=np.random.default_rng(1903);sizes=np.array([3,5,2,4,2,3])
    x=rng.normal(size=(sum(sizes),4));parts=np.split(np.arange(len(x)),np.cumsum(sizes)[:-1])
    labels=np.zeros(len(x))
    for ids in parts:labels[ids[-1]]=1
    def loss(b):return sum(logsumexp(x[ix]@b)-x[ix[-1]]@b for ix in parts)+1.5*(b@b)
    b=minimize(loss,np.zeros(4),method='BFGS',tol=1e-11).x
    a=choice_logit(x,sizes,labels,ridge=3.)
    assert loss(b)==pytest.approx(a['objective'],abs=1e-10)
    order=np.concatenate([rng.permutation(i)for i in parts])
    c=choice_logit(x[order],sizes,labels[order],ridge=3.)
    d=choice_logit(x+np.repeat(rng.uniform(size=(6,4)),sizes,axis=0),sizes,labels,ridge=3.)
    assert np.allclose(a['beta'],c['beta']) and np.allclose(a['beta'],d['beta'])
    lp,p=predict_choice(x,sizes,a['beta'])
    assert np.allclose(np.exp(lp),a['probabilities']) and np.allclose(p[order],c['probabilities'])
    for ids in parts:assert np.sum(p[ids])==pytest.approx(1)


def test_prediction_without_truth_and_extreme_logits():
    l,p=predict_choice([[0],[10],[200]], [3], [100.])
    assert list(p)==[0.,0.,1.] and np.allclose(l,[-20000,-19000,0])


def test_no_silent_convergence():
    with pytest.raises(ArithmeticError):choice_logit([[1],[-1]],[2],[0,1],max_steps=1)


@pytest.mark.parametrize('s,y', [([2,2],[0,0,0,1]),([3,1],[1,0,0,1]),([4],[0,1,1,0]),
    ([2,2],[0,1,2,0]),([2,2],[1,0]),([2.5,1.5],[0,1,0,1]),([True,True],[0,1,0,1])])
def test_input_sanity(s,y):
    with pytest.raises(ValueError):choice_logit([[0],[1],[2],[3]],s,y)


@pytest.mark.parametrize('kw',[dict(ridge=0),dict(tolerance=-1),dict(max_steps=False),dict(ridge=np.inf)])
def test_fit_settings(kw):
    with pytest.raises(ValueError):choice_logit([[0],[1]],[2],[0,1],**kw)
