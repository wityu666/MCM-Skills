"""Calibrate count bands on released outcomes and audit a separate test roster.

An interval here is a retrospective diagnostic. A time index, a volume
stratum or a rolling split does not establish exchangeability. Split the
model-selection, calibration and test rows upstream and check release times.
"""
from numbers import Integral,Real
from math import floor,isfinite
import numpy as np


def _row(values,counts=False,empty=False):
    if np.ma.isMaskedArray(values):
        raise ValueError("Account for missing observations before calibration")
    a=np.asarray(values)
    if (a.ndim!=1 or not (a.size or empty) or a.dtype.kind not in "iuf"
            or not np.isfinite(a).all() or (a<0).any() or (a>=2**52).any()
            or (counts and not np.equal(a,np.floor(a)).all())):
        raise ValueError("Supply nonnegative aligned count or prediction vectors")
    if not isinstance(values,np.ndarray) and any(isinstance(x,(bool,np.bool_))for x in values):
        raise ValueError("Flags are not counts")
    return a.astype(float)


def _level(alpha):
    if (isinstance(alpha,(bool,np.bool_)) or not isinstance(alpha,Real)
            or not isfinite(alpha) or not 0<alpha<1):
        raise ValueError("Use a fixed tail probability strictly between zero and one")
    return float(alpha)


def _order(n,alpha):
    tail=floor((n+1)*alpha)
    tail+=int((tail+1)/(n+1)<=alpha)
    tail-=int(tail/(n+1)>alpha)
    return n+1-tail


def count_bands(actual,point,previous,new_point,new_previous,*,alpha=.1,scale="sqrt",split=None):
    """Return one interval for each new point, or None when rank exceeds sample.

    previous is the last observed count at each issue, not the true future
    size. With a split, calibrate <split and >=split separately. Never borrow
    an outcome from the other stratum. The point models and scale must have
    been fixed without the calibration or new outcomes.
    """
    a=_level(alpha)
    if not isinstance(scale,str) or scale not in ("absolute","sqrt","relative"):
        raise ValueError("Declare absolute, sqrt or relative scaling")
    if split is not None and (isinstance(split,(bool,np.bool_)) or not isinstance(split,Integral)
                              or not 1<=split<2**52):
        raise ValueError("Split on an integer pre-issue count")
    y=_row(actual,True,True);q=_row(point,empty=True);b=_row(previous,True,True)
    v=_row(new_point);u=_row(new_previous,True)
    if not (len(y)==len(q)==len(b) and len(v)==len(u)):
        raise ValueError("The two rosters must each align")
    power={"absolute":0.0,"sqrt":0.5,"relative":1.0}[scale]
    err=abs(y-q)/np.power(1.+b,power)
    factor=np.power(1.+u,power)
    grp=lambda x:x>=split if split is not None else np.zeros(len(x),bool)
    old,new=grp(b),grp(u)
    limits={}
    for flag in ([False,True]if split is not None else [False]):
        scores=np.sort(err[old==flag])
        rank=_order(len(scores),a)
        limits[flag]=(len(scores),rank,float(scores[rank-1]) if rank<=len(scores)else None)
    records=[]
    for estimate,group,width in zip(v,new,factor):
        n,k,t=limits[bool(group)]
        row=dict(point=float(estimate),group=("all" if split is None else "high" if group else "low"),
                 n=n,rank=k,threshold=t,lower=None,upper=None)
        if t is not None:
            delta=t*width
            row.update(lower=float(max(0.,estimate-delta)),upper=float(estimate+delta))
        records.append(row)
    return dict(status="DIAGNOSTIC",alpha=a,scale=scale,split=None if split is None else int(split),
                n_calibration=len(y),rows=records)


def score_bands(actual,bands,groups,*,alpha=.1):
    """Return marginal coverage, direction of misses, mean width and interval score.

    actual uses None for an unavailable label, never zero. bands contains
    (lower,upper) or None for an unissued interval. Groups must have been
    defined at issue. Missing endpoints and missing labels can overlap.
    """
    a=_level(alpha)
    for x in (actual,bands,groups):
        if isinstance(x,(str,bytes,set,frozenset,dict))or np.ma.isMaskedArray(x):
            raise ValueError("Use aligned sequences with explicit None")
    y,r,g=list(actual),list(bands),list(groups)
    if not (len(y)==len(r)==len(g)) or any(not isinstance(k,str) or not k or k!=k.strip() for k in g):
        raise ValueError("Keep the whole issue roster with stable group labels")
    rows=[]
    for j,(v,p) in enumerate(zip(y,r)):
        if v is not None and (not isinstance(v,Real) or isinstance(v,(bool,np.bool_))
                              or not 0<=v<2**52 or int(v)!=v):
            raise ValueError("Use a count or None")
        if p is None:
            rows.append(None)
            continue
        if (not isinstance(p,(tuple,list,np.ndarray)) or np.ma.isMaskedArray(p) or np.ndim(p)!=1
                or len(p)!=2 or not all(isinstance(z,Real) and not isinstance(z,(bool,np.bool_))
                and isfinite(z)and z>=0 for z in p)or p[1]<p[0]):
            raise ValueError("Use a nonnegative ordered pair or None")
        lo,hi=map(float,p)
        if v is None:
            rows.append(None)
            continue
        score=hi-lo+(2/a)*max(lo-v,v-hi,0.)
        if not isfinite(score):
            raise ValueError("Rescale interval scores")
        rows.append((int(v<lo),int(v>hi),hi-lo,score))

    def total(index):
        data=[rows[i] for i in index if rows[i] is not None]
        n=len(data)
        rec=dict(n=len(index),scored=n,missing_outcome=sum(y[i]is None for i in index),
                 missing_interval=sum(r[i] is None for i in index),
                 covered=None,below=None,above=None,coverage=None,width=None,score=None)
        if n:
            below,above,width,values=zip(*data)
            k=n-sum(below)-sum(above)
            avg=lambda z:float(np.mean(np.asarray(z)/max(z))*max(z)) if max(z)else 0.
            rec.update(covered=k,below=sum(below),above=sum(above),coverage=k/n,
                       width=avg(width),score=avg(values))
        return rec
    return dict(overall=total(range(len(y))),groups={k:total([i for i,q in enumerate(g)if q==k])for k in sorted(set(g))})
