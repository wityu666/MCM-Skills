"""Finite bipartite supply/demand cut with a common fractional delivery loss.

Small recipient sets only. Returns a min-cut certificate and a feasible flow
without a solver. Demand is in delivered units, all link limits in sent units.
"""
from itertools import combinations
from math import fsum, isfinite
from numbers import Real
from collections import deque


def _value(v):
    if isinstance(v,bool)or not isinstance(v,Real)or not isfinite(v)or v<0:
        raise ValueError('Use finite nonnegative amounts')
    return float(v)


def delivery_cut(supply, demand, limits, *, loss=0):
    """Maximal total delivery. No multi-hop links, correlated rights or ramping.

    A positive shortfall on a recipient subset proves infeasibility. Return
    a feasible gross allocation for the maximum value by residual paths.
    """
    s=list(map(_value,supply))
    q=list(map(_value,demand))
    bounds=[list(map(_value,row))for row in limits]
    n,m=len(s),len(q)
    ell=_value(loss)
    if not n or not 1<=m<=16 or ell>=1 or len(bounds)!=n or any(len(v)!=m for v in bounds):
        raise ValueError('Check dimensions, recipient count or common loss')
    e=1-ell
    need=fsum(q)
    tol=1e-10*max(need,1e-18)
    def support(idx):
        return fsum(min(a,fsum(v[j] for j in idx))for a,v in zip(s,bounds))
    threshold=1. if need else None
    worst=0.;subset=();critical=None
    for count in range(1,m+1):
        for idx in combinations(range(m),count):
            req=fsum(q[j]for j in idx)
            cap=support(idx)
            delta=req-e*cap
            if delta>worst:
                worst,subset=delta,idx
            if req:
                # A lossless shortfall means there is no feasible loss, even 0.
                if req>cap+tol or cap==0:
                    if threshold is not None:critical=idx
                    threshold=None
                elif threshold is not None:
                    val=max(0.,1-req/cap)
                    if val<threshold:
                        threshold=val;critical=idx
    size=n+m+2
    source=n+m;target=source+1
    residual=[{}for _ in range(size)]
    def add(i,j,v):
        residual[i][j]=v;residual[j][i]=0.
    for i,v in enumerate(s):
        add(source,i,e*v)
        for j,c in enumerate(bounds[i]):add(i,n+j,e*c)
    for j,v in enumerate(q):add(n+j,target,v)
    while True:
        parent={source:None}
        queue=deque([source])
        while queue and target not in parent:
            u=queue.popleft()
            for v,a in residual[u].items():
                if v not in parent and a>0:
                    parent[v]=u
                    queue.append(v)
        if target not in parent:break
        v=target;inc=need
        while v!=source:
            u=parent[v];inc=min(inc,residual[u][v]);v=u
        v=target
        while v!=source:
            u=parent[v];residual[u][v]-=inc;residual[v][u]+=inc;v=u
    allocation=[[residual[n+j][i]/e for j in range(m)]for i in range(n)]
    delivered=[fsum(a[j]*e for a in allocation)for j in range(m)]
    value=fsum(delivered)
    if abs(need-value-worst)>tol or any(d>x+tol for d,x in zip(delivered,q)):
        raise ArithmeticError('Primal and cut disagree. Rescale quantities.')
    if any(fsum(row)>u+tol/e for row,u in zip(allocation,s)):
        raise ArithmeticError('Gross allocation exceeds donor supply')
    return dict(needed=need,delivered=value,shortfall=worst,cut=list(subset),
                feasible=worst<=tol,loss_limit=threshold,loss_cut=list(critical) if critical else None,
                allocation=allocation,by_recipient=delivered,tolerance=tol)
