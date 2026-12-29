"""Transparent empirical quantiles and labeled denominator checks, no parametric fit."""
from math import floor,isfinite
from numbers import Real


def _real(x):
    if isinstance(x,bool)or not isinstance(x,Real)or not isfinite(x):
        raise ValueError('Require finite measured numbers. Register unknown values separately.')
    return float(x)


def empirical_summary(values,probabilities=(.25,.5,.75),*,denominators=None):
    """Hyndman–Fan type 7. If given, divide each paired observation before sorting."""
    x=list(map(_real,values));p=list(map(_real,probabilities))
    if not p or any(t<0 or t>1 for t in p):
        raise ValueError('Use a nonempty vector of probabilities in [0,1]')
    if denominators is not None:
        b=list(map(_real,denominators))
        if len(b)!=len(x) or any(t<=0 for t in b):
            raise ValueError('Every numerator needs its own positive denominator')
        x=[_real(u/v) for u,v in zip(x,b)]
    x.sort()
    q=[]
    for t in p:
        if not x:
            q.append(None)
            continue
        j=(len(x)-1)*t
        i=floor(j);r=j-i
        q.append(_real((1-r)*x[i]+r*x[min(i+1,len(x)-1)]))
    return dict(n=len(x),method='linear (type 7)',probabilities=p,quantiles=q)
