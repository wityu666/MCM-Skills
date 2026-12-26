"""Two checks for equal-cost review and paired changes in repeated units."""
from collections import defaultdict
from math import fsum, isfinite
from numbers import Integral, Real


def _positive_integer(k, *, zero=False):
    if isinstance(k, bool) or not isinstance(k, Integral) or k < (0 if zero else 1):
        raise ValueError("invalid count or capacity")
    return int(k)


def _finite(x):
    if isinstance(x, bool) or not isinstance(x, Real) or not isfinite(x):
        raise ValueError("expected finite numeric input")
    return float(x)


def review_bounds(scores, truth, k):
    """Rank high-to-low. Unknown outcomes are None. Randomize only the boundary tie.

    No label is used for ranking. The caller certifies pre-decision scores,
    equal cost per record, mutually distinct records, and one common target.
    """
    k = _positive_integer(k, zero=True)
    scores = [_finite(v) for v in scores]
    labels = list(truth)
    if not scores or len(scores) != len(labels) or k > len(labels):
        raise ValueError("nonempty aligned records and 0 <= k <= n required")
    if any(t is not None and (isinstance(t, bool) or not isinstance(t, Integral)
                              or t not in (0, 1)) for t in labels):
        raise ValueError("outcomes must be 0, 1 or None")
    threshold = sorted(scores, reverse=True)[k-1] if k else None
    above = [i for i, s in enumerate(scores) if k and s > threshold]
    tied = [i for i, s in enumerate(scores) if k and s == threshold]
    take = k-len(above)
    def counts(index):
        return [sum(labels[i] == v for i in index) for v in (1, 0, None)]
    a, b = counts(above), counts(tied)
    frac = take/len(tied) if tied else 0.0
    expected = [int(x)+frac*int(y) for x, y in zip(a,b)]
    lo = int(a[0]+max(0, take-(b[1]+b[2])))
    hi = int(a[0]+a[2]+min(take,b[0]+b[2]))
    return dict(n=len(scores), k=k, threshold=threshold, strictly_above=len(above),
                tied=len(tied), take_from_tie=take, expected_positive=expected[0],
                expected_negative=expected[1], expected_unknown=expected[2],
                expected_yield_bounds=[expected[0],expected[0]+expected[2]],
                extreme_yield_bounds=[lo,hi],
                precision_bounds=[lo/k,hi/k] if k else None,
                random_known_hits=k*sum(int(t == 1) for t in labels)/len(scores))


def paired_change(rows, *, minimum=1):
    """Rows contain (unit, period in {0,1}, sum, n) once per observed cell.

    Unobserved means absent; it is not a record with n=0 or mean=0.
    Use one common scale, mutually disjoint windows and stable entity keys.
    """
    minimum=_positive_integer(minimum)
    by_window=[{},{}]
    for row in rows:
        if not isinstance(row,(tuple,list)) or len(row)!=4:
            raise ValueError("expected four fields")
        unit, period, total, count=row
        if not isinstance(unit,str) or not unit or unit.strip()!=unit:
            raise ValueError("unit must be a nonempty trimmed string")
        period=_positive_integer(period,zero=True)
        if period>1 or unit in by_window[period]:
            raise ValueError("invalid period or repeated cell")
        by_window[period][unit]=(_finite(total),_positive_integer(count))
    left,right=by_window
    if not left and not right:
        raise ValueError("empty dataset")
    def pool(d):
        n=sum(v[1] for v in d.values())
        return (n,fsum(v[0] for v in d.values())/n if n else None)
    n0,m0=pool(left)
    n1,m1=pool(right)
    common=left.keys() & right.keys()
    changed=[]
    for u in sorted(common):
        x,n=left[u]
        y,k=right[u]
        if min(n,k)>=minimum:
            changed.append((y/k-x/n,n))
    size=len(changed)
    return dict(records=[n0,n1], units=[len(left),len(right)], common=len(common),
                entered=len(right)-len(common), exited=len(left)-len(common), eligible=size,
                raw_change=m1-m0 if n0 and n1 else None,
                unit_change=fsum(d for d,_ in changed)/size if size else None,
                fixed_change=fsum(d*n for d,n in changed)/sum(n for _,n in changed) if size else None)
