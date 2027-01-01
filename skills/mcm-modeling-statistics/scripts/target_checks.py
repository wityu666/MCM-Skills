"""Transparent calculation checks for different targets on similar tables.

Each operation has a distinct input contract. The caller chooses the target.
These routines do not train a complete predictive model, select a threshold,
choose a lag, infer causal effects or replace independent model selection.
"""
from math import isfinite, fsum
from numbers import Integral, Real
from collections import Counter

import numpy as np


def _scalar(x):
    if isinstance(x, (bool,np.bool_)) or not isinstance(x,Real) or not isfinite(x):
        raise ValueError("Use finite real inputs with explicit units")
    return float(x)


def _array(values, rank):
    x=np.asarray(values)
    if (np.ma.isMaskedArray(values) or not x.size or x.ndim!=rank or x.dtype.kind not in "iuf"
            or not np.isfinite(x).all() or not np.isfinite(x.astype(float)).all()
            or (not isinstance(values,np.ndarray)
                and any(isinstance(v,(bool,np.bool_))for v in np.asarray(values,dtype=object).flat))):
        raise ValueError("Use complete finite numeric arrays of the requested dimension")
    return x.astype(float)


def _safe(x):
    if not np.isfinite(x).all():
        raise ValueError("Rescale the measurement before computing")
    return x


def coordinate(mean_xr, mean_x2, *, l1, l2):
    """Minimize .5*mean((partial_residual-x*b)^2) + l1*abs(b) + .5*l2*b^2.

    mean_xr and mean_x2 are training averages. Hold intercept and other
    coordinates fixed. Return None for a completely flat objective.
    """
    v,q,a,b=map(_scalar,(mean_xr,mean_x2,l1,l2))
    if q<0 or min(a,b)<0 or (q==0 and v!=0):
        raise ValueError("Check sufficient statistics and nonnegative penalties")
    den=_safe(q+b)
    if den==0 and a==0:
        return dict(status="NONUNIQUE",coefficient=None,kkt=None)
    if abs(v)<=a:
        return dict(status="UNIQUE",coefficient=0.,kkt=0.)
    beta=_safe(float(np.copysign((abs(v)-a)/den,v)))
    if beta==0:
        raise ValueError("Rescale before the soft-threshold update")
    return dict(status="UNIQUE",coefficient=beta,kkt=float(abs(_safe(den*beta-v+np.copysign(a,beta)))))


def rank_probability(scores, labels):
    """Probability of ordering a random positive ahead of a negative, ties half."""
    x=_array(scores,1)
    y=_array(labels,1)
    if len(x)!=len(y) or not np.isin(y,(0,1)).all():
        raise ValueError("Supply one 0/1 label per observation")
    p=Counter(x[y==1]);q=Counter(x[y==0])
    lower=0;wins=0;ties=0
    for s in sorted(p.keys()|q.keys()):
        wins+=p[s]*lower
        ties+=p[s]*q[s]
        lower+=q[s]
    pairs=sum(p.values())*sum(q.values())
    return dict(pairs=pairs,wins=wins,ties=ties,
                probability=(wins+.5*ties)/pairs if pairs else None)


def within_slope(x, y):
    """Balanced unit x date panel, one regressor, unit and date intercepts.

    The caller has already aligned keys. Repeated rows do not give extra
    periods. No missing cells or automatic imputation. No standard errors.
    """
    x=_array(x,2);y=_array(y,2)
    if x.shape!=y.shape or min(x.shape)<2:
        raise ValueError("Align a balanced panel before projection")
    def residual(z):
        u=_safe(z-z[:,[0]])
        u=_safe(u-u[[0],:])
        v=_safe(u-u.mean(1,keepdims=True))
        return _safe(v-v.mean(0,keepdims=True))
    a,b=residual(x),residual(y)
    scale=abs(a).max()
    if scale <= 128*np.finfo(float).eps*max(abs(x).max(),1.e-300):
        return dict(status="UNIDENTIFIED",within_x=a,within_y=b,slope=None)
    w=a/scale
    beta=_safe(float(np.sum(w*b)/np.sum(w*w)/scale))
    return dict(status="IDENTIFIED",within_x=a,within_y=b,slope=beta)


def spatial_response(weights, direct, rho):
    """A simultaneous counterfactual with GIVEN row weights and coefficient.

    This restricted check uses nonnegative row-standard weights, zero diagonal
    and |rho|<1. It does not estimate spatial coefficients from observations.
    """
    w=_array(weights,2);q=_array(direct,1);r=_scalar(rho)
    if (w.shape!=(len(q),len(q)) or np.any(w<0) or not np.all(np.diag(w)==0)
            or np.max(abs(w.sum(1)-1))>1.e-12 or abs(r)*w.sum(1).max()>=1. or abs(r)>=1.):
        raise ValueError("Require a stable, row-standard, zero-diagonal spillover matrix")
    m=np.eye(len(q))-r*w
    if np.linalg.cond(m)>1.e10:
        raise ValueError("Numerically unresolved feedback")
    answer=_safe(np.linalg.solve(m,q))
    return dict(response=answer,residual=float(_safe(np.max(abs(m@answer-q)))))


def lag_check(n, autocorrelation, fitted):
    """Residual portmanteau statistic, lags 1 through m in order.

    fitted is the number of fitted dynamic mean parameters lost from m
    under the assumed reference distribution. Report validity separately.
    """
    if any(not isinstance(k,Integral) or isinstance(k,(bool,np.bool_)) or k<0 or k>=2**52
           for k in (n,fitted)):
        raise ValueError("Use integer counts")
    n,d=int(n),int(fitted)
    vals=_array(autocorrelation,1)
    if not d<len(vals)<n or np.any(abs(vals)>1):
        raise ValueError("Check ordered lags, correlation range and degrees of freedom")
    statistic=fsum(n*(n+2)*float(r)**2/(n-i)for i,r in enumerate(vals,1))
    return dict(statistic=statistic,df=len(vals)-d)
