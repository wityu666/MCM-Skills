"""An initially empty, work-conserving fluid queue with piecewise linear arrival rates.

Each segment is (duration, arrival at start, arrival at end, constant service).
Zero waiting permits immediate service, never saving unused capacity for later.
"""
from math import fsum,isfinite
from numbers import Real


def _valid(x):
    if isinstance(x,bool) or not isinstance(x,Real) or not isfinite(x) or x<0:
        raise ValueError("Require finite nonnegative rates, lengths and threshold")
    return float(x)


def fluid_wait(segments,threshold=0.):
    """Queue area omits service time. Mean only when all arrivals have cleared.

    Returns above-threshold durations, split at equality even for a tangent.
    Segment times are continuous, starting at 0. Segments can have rate jumps.
    """
    limit=_valid(threshold)
    t=q=peak=peak_at=area=total=0.
    pieces=[]
    above=[]
    last_clear=None
    for row in segments:
        if not isinstance(row,(list,tuple))or len(row)!=4:
            raise ValueError("Use four values per segment")
        d,a,b,c=map(_valid,row)
        if not d:
            raise ValueError("Require positive durations")
        total=_valid(total+d*(a+b)*.5)
        # Split at net-rate zeros so there is at most one zero in each piece.
        slope=(b-a)/d
        if not isfinite(slope):
            raise ArithmeticError("Rescale segments")
        nodes=[0.,d]
        if min(a,b)<c<max(a,b):
            nodes.insert(1,(c-a)/(b-a)*d)
        for left,right in zip(nodes,nodes[1:]):
            L=right-left
            rate=(a-c)+slope*left
            end=q+L*(rate+.5*slope*L)
            if not isfinite(end)or L<=0:
                raise ArithmeticError("Rescale net flow")
            # Root on a monotone piece. Bisection avoids cancellation.
            def cross(v):
                if q==v:
                    return 0.
                if end==v:
                    return L
                lo,hi=0.,L
                for _ in range(64):
                    m=(lo+hi)/2
                    value=q+m*(rate+.5*slope*m)
                    if (value<v)==(end>q):
                        lo=m
                    else:
                        hi=m
                return (lo+hi)/2
            busy=cross(0.) if end<0 else L
            tail=max(0.,end)
            if q>0 and tail==0:
                last_clear=t+busy
            if tail>peak:
                peak,peak_at=tail,t+L
            if q>limit or tail>limit:
                start=t if q>limit else t+cross(limit)
                stop=t+L if tail>limit else t+cross(limit)
                if q>limit and above and above[-1][1]==t:
                    above[-1][1]=stop
                else:
                    above.append([start,stop])
            inc=fsum((q*busy,.5*rate*busy**2,slope*busy**3/6))
            if not isfinite(inc) or inc < -1e-12*max(1.,total*L):
                raise ArithmeticError("Rescale queue area")
            area=_valid(area+max(0.,inc))
            pieces.append(dict(start=t,end=t+L,queue_start=q,queue_end=tail,area=max(0.,inc)))
            q=tail
            t=_valid(t+L)
    if not pieces:
        raise ValueError("Empty queue schedule")
    return dict(peak=peak,peak_time=peak_at,arrivals=total,area=area,pending=q,
                mean_wait=area/total if total and q==0 else None,
                last_clear=last_clear if q==0 else None,above=above,
                longest=max((b-a for a,b in above),default=0.),timeline=pieces)
