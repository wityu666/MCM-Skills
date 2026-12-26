"""Validate an axis-aligned layout. This does not optimize the placement."""
from itertools import combinations
import math
import numbers


def _real(v):
    if isinstance(v,bool) or not isinstance(v,numbers.Real) or not math.isfinite(v):
        raise ValueError('finite real values required')
    return float(v)


def packing_witness(box, items, *, gap=0, wall=0, tol=0):
    """Return minimum margins and limiting pair, using 1-based row numbers.

    box=(length,width). Each item=(cx,cy,span_x,span_y,corner_radius) is
    a closed rounded rectangle in its actual orientation. A disk uses equal
    spans and radius=span/2. No free rotation. gap and wall are edge gaps.
    A negative margin beyond the stated absolute tolerance fails the check.
    """
    L,W=map(_real,box)
    gap,wall,tol=map(_real,(gap,wall,tol))
    if min(L,W)<=0 or min(gap,wall,tol)<0:raise ValueError('invalid bounds or gap')
    records=[];borders=[]
    for i,item in enumerate(items,1):
        x,y,a,b,r=map(_real,item)
        if min(a,b)<=0 or r<0 or r>min(a,b)/2:
            raise ValueError('invalid spans or corner radius')
        # Minkowski sum of a core rectangle and a radius-r disk.
        records.append((x,y,a/2-r,b/2-r,r))
        edge=min(x-a/2,L-x-a/2,y-b/2,W-y-b/2)-wall
        borders.append((_real(edge),i))
    best=None
    for (i,u),(j,v) in combinations(enumerate(records,1),2):
        dx=abs(u[0]-v[0])-u[2]-v[2]
        dy=abs(u[1]-v[1])-u[3]-v[3]
        # Preserve negative overlap for sharp rectangles at zero gap.
        dist=math.hypot(max(dx,0),max(dy,0))+min(max(dx,dy),0)
        val=(_real(dist-u[4]-v[4]-gap),i,j)
        if best is None or val<best:best=val
    edge=min(borders,default=None)
    return dict(feasible=all(b is None or b[0]>=-tol for b in (edge,best)),count=len(records),
                wall_margin=edge[0] if edge else None,limiting_item=edge[1] if edge else None,
                pair_margin=best[0] if best else None,limiting_pair=best[1:] if best else None)
