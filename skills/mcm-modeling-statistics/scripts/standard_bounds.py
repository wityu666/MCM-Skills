"""Direct standardization for binary outcomes when a known number of outcomes is missing."""
from fractions import Fraction
from math import isfinite
from numbers import Integral,Real


def _count(v):
    if isinstance(v,bool) or not isinstance(v,Integral) or v<0:
        raise ValueError('Use nonnegative integer counts')
    return int(v)


def _weights(w):
    if not isinstance(w,dict) or not w or any(not isinstance(k,str) or not k.strip() or
            k!=k.strip() for k in w):
        raise ValueError('Name every group under the target composition')
    if any(isinstance(v,bool) or not isinstance(v,Real) or not isfinite(v) or v<0 for v in w.values()):
        raise ValueError('Invalid target composition')
    z={k:Fraction(str(v))for k,v in w.items()}
    total=sum(z.values())
    if abs(total-1)>Fraction(1,10**10):
        raise ValueError('Target shares must add to one')
    return {k:v/total for k,v in z.items()}


def standard_bounds(first,second,weights):
    """Each group maps to (observed successes, observed n, unobserved n).

    Two disjoint cohorts with independent *feasibility* of each missing label,
    not stochastic independence or missing-at-random. Group and arm are known.
    No unidentified group sizes, inferred causal effects or sampling intervals.
    """
    w=_weights(weights)
    def arm(a):
        if not isinstance(a,dict) or a.keys()!=w.keys():
            raise ValueError('Use the same strata and key definitions for both arms')
        yes=seen=unknown=0
        center=lo=hi=Fraction(0)
        groups={}
        for k,p in sorted(w.items()):
            row=a[k]
            if not isinstance(row,(tuple,list)) or len(row)!=3:
                raise ValueError('Expected (observed successes, observed count, unresolved count)')
            y,n,u=map(_count,row)
            if n<y or (p and n+u==0):
                raise ValueError('Impossible counts or unsupported target stratum')
            yes+=y
            seen+=n
            unknown+=u
            if p:
                low=Fraction(y,n+u)
                high=Fraction(y+u,n+u)
                if not n: center=None
                elif center is not None: center+=p*Fraction(y,n)
                lo+=p*low
                hi+=p*high
                groups[k]=dict(lower=float(low),upper=float(high),observed=y/n if n else None)
        return dict(raw=yes/seen if seen else None,observed=seen,unresolved=unknown,
                    standardized=None if center is None else float(center),lower=float(lo),upper=float(hi),
                    groups=groups),lo,hi
    a,l,h=arm(first)
    b,s,t=arm(second)
    return dict(first=a,second=b,lower=float(s-h),upper=float(t-l),
                direction='second' if s>h else 'first' if l>t else 'not_strict',
                scope='Sharp marginal bounds for second minus first, no cross-record restrictions.' )
