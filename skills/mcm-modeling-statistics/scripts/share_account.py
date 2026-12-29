"""Consistent rate aggregation and exact midpoint attribution for aligned panels."""
from math import fsum, isfinite, isclose
from numbers import Real


def _read(snapshot):
    if not isinstance(snapshot,dict) or not snapshot:
        raise ValueError('An explicit nonempty unit -> (part, whole) mapping is required')
    result={}
    for label,pair in snapshot.items():
        if not isinstance(label,str) or not label.strip() or label!=label.strip():
            raise ValueError('Use stable trimmed unit identifiers')
        if not isinstance(pair,(tuple,list)) or len(pair)!=2:
            raise ValueError('Provide a part and its denominator')
        if any(isinstance(x,bool) or not isinstance(x,Real) or not isfinite(x) for x in pair):
            raise ValueError('Missing, Boolean, or non-finite observations are invalid')
        a,b=map(float,pair)
        if a<0 or b<=0 or a>b:
            raise ValueError('Not a share. Check units, overlap and denominator.')
        result[label]=(a,b)
    return result


def share_account(before, after, *, disjoint):
    """For disjoint, exhaustive, same-unit components in both snapshots.

    Values are fractions. Multiply differences by 100 for percentage points.
    This is an accounting identity. No causal effect is estimated.
    """
    if disjoint is not True:
        raise ValueError('Check that totals describe the sum of disjoint components')
    a,b=_read(before),_read(after)
    if a.keys()!=b.keys():
        raise ValueError('Changes in the reporting universe require a separate bridge')
    order=sorted(a)
    x,y=[fsum(row[1] for row in t.values())for t in (a,b)]
    base,final=[fsum(row[0]for row in t.values())/z for t,z in ((a,x),(b,y))]
    records=[]
    for k in order:
        p0,p1=a[k][0]/a[k][1],b[k][0]/b[k][1]
        w0,w1=a[k][1]/x,b[k][1]/y
        records.append(dict(unit=k,from_share=p0,to_share=p1,from_weight=w0,to_weight=w1,
                            within=(p1-p0)*(w0+w1)/2,mix=(w1-w0)*(p0+p1)/2))
    within,mix=[fsum(q[k]for q in records)for k in ('within','mix')]
    if not isclose(within+mix,final-base,abs_tol=2e-12,rel_tol=1e-12):
        raise ArithmeticError('Rate decomposition did not close')
    return dict(before=base,after=final,change=final-base,within=within,mix=mix,units=records)
