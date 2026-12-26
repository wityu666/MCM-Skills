"""One observed choice among variable candidate sets, ridge conditional logit."""
from numbers import Integral,Real
import numpy as np


def _sets(X,sizes):
    x=np.asarray(X);s=np.asarray(sizes)
    if (x.ndim!=2 or min(x.shape)<1 or x.dtype.kind not in 'iuf'
            or not np.isfinite(x).all() or s.ndim!=1 or not s.size
            or s.dtype.kind not in 'iu' or (s<2).any() or sum(map(int,s))!=len(x)):
        raise ValueError('stack finite 2D rows in contiguous sets of >=2 candidates')
    s=s.astype(np.intp)
    start=np.cumsum(s)-s
    idx=np.repeat(np.arange(len(s)),s)
    x=x.astype(float)
    # A constant added to a whole set cannot affect choice probabilities.
    return x-x[start[idx]],start,idx


def _normal(x,start,idx,beta):
    z=x@beta
    centered=z-np.maximum.reduceat(z,start)[idx]
    mass=np.exp(centered)
    denom=np.add.reduceat(mass,start)
    logp=centered-np.log(denom[idx])
    if not np.isfinite(logp).all():raise ArithmeticError('rescale features')
    return logp,np.exp(logp)


def predict_choice(X,sizes,beta):
    """Return log probabilities and probabilities in the input row order."""
    x,start,idx=_sets(X,sizes)
    b=np.asarray(beta)
    if b.shape!=(x.shape[1],) or b.dtype.kind not in 'iuf' or not np.isfinite(b).all():
        raise ValueError('one finite coefficient per column required')
    return _normal(x,start,idx,b.astype(float))


def choice_logit(X,sizes,chosen,*,ridge=1.,tolerance=1e-8,max_steps=100):
    """Fit using one 0/1 indicator per row, one chosen row per set.

    Minimize summed negative log likelihood plus ridge/2 * ||beta||^2.
    Returns a solution only on gradient convergence. The caller verifies
    feature availability, completeness of each risk set, and split order.
    """
    for v in [ridge,tolerance]:
        if isinstance(v,(bool,np.bool_)) or not isinstance(v,Real) or not np.isfinite(v) or v<=0:
            raise ValueError('positive finite ridge and tolerance required')
    if isinstance(max_steps,(bool,np.bool_)) or not isinstance(max_steps,Integral) or max_steps<1:
        raise ValueError('positive iteration limit required')
    with np.errstate(over='raise',invalid='raise',divide='raise'):
        x,start,idx=_sets(X,sizes)
        y=np.asarray(chosen)
        if (y.shape!=(len(x),) or y.dtype.kind not in 'biuf' or not np.isin(y,[0,1]).all()
                or not (np.add.reduceat(y.astype(float),start)==1).all()):
            raise ValueError('need exactly one selected row in each set')
        y=y.astype(float)
        def objective(b):
            lp,p=_normal(x,start,idx,b)
            value=float(-y@lp+.5*ridge*(b@b))
            if not np.isfinite(value):raise ArithmeticError('nonfinite loss')
            return value,p
        b=np.zeros(x.shape[1])
        for iteration in range(max_steps+1):
            value,p=objective(b)
            g=x.T@(p-y)+ridge*b
            if not np.isfinite(g).all():raise ArithmeticError('rescale features')
            if np.linalg.norm(g,np.inf)<=tolerance:
                return dict(beta=b,probabilities=p,objective=value,steps=iteration,
                            gradient_norm=float(np.linalg.norm(g,np.inf)))
            if iteration==max_steps:break
            means=np.add.reduceat(x*p[:,None],start,axis=0)
            centered=x-means[idx]
            h=(centered.T*p)@centered+ridge*np.eye(len(b))
            step=np.linalg.solve(h,g)
            if not np.isfinite(step).all():raise ArithmeticError('invalid Newton step')
            alpha=1.
            for _ in range(50):
                trial=b-alpha*step
                target=value-1e-4*alpha*(step@g)
                if objective(trial)[0]<=target+8*np.finfo(float).eps*max(1.,value):
                    b=trial
                    break
                alpha*=.5
            else:raise ArithmeticError('line search failed')
    raise ArithmeticError('gradient did not converge')
