"""One-period asymmetric overage/underage decision under an empirical distribution."""
from math import fsum, isfinite
from numbers import Real


def _value(x):
    if isinstance(x,bool) or not isinstance(x,Real) or not isfinite(x) or x<0:
        raise ValueError('Use finite nonnegative observations, costs and quantities')
    return float(x)


def single_period(demand,under,over,*,options=None,weights=None):
    """Return the minimum empirical loss on the declared menu or observed support.

    The optional probability vector is ordered as demand. No smoothing or
    interpolated quantile is used for this loss. A restricted menu is binding.
    """
    y=list(map(_value,demand));u,c=map(_value,(under,over))
    if not y or min(u,c)<=0 or not isfinite(u+c):
        raise ValueError('Use nonempty uncensored demand and positive marginal costs')
    p=[1/len(y)]*len(y)if weights is None else list(map(_value,weights))
    if len(p)!=len(y)or abs(fsum(p)-1)>1e-10:
        raise ValueError('Provide one probability per observation, summed to one')
    normalizer=fsum(p)
    p=[x/normalizer for x in p]
    choices=sorted(set((a for a,w in zip(y,p)if w>0)if options is None else map(_value,options)))
    if not choices:
        raise ValueError('Empty feasible menu')
    rows=[]
    if options is None:
        # The first observed support point reaching the critical probability
        # is a minimizer. Only its loss is needed for unrestricted samples.
        from fractions import Fraction
        exact=[Fraction(w)for w in p]
        level=Fraction(u)/(Fraction(u)+Fraction(c))*sum(exact)
        cum=Fraction(0)
        for point,w in sorted(zip(y,exact)):
            cum+=w
            if cum>=level:
                choices=[point]
                break
    for q in choices:
        waste=_value(fsum(w*max(0.,q-a)for w,a in zip(p,y)))
        short=_value(fsum(w*max(0.,a-q)for w,a in zip(p,y)))
        rows.append(dict(q=q,loss=_value(c*waste+u*short),overage=waste,shortage=short))
    best=min(rows,key=lambda r:(r['loss'],r['q']))
    return dict(n=len(y),critical_probability=u/(u+c),restricted=options is not None,
                chosen=best['q'],expected_loss=best['loss'],rows=rows)
