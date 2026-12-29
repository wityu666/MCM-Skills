"""Two-stage fluid queues on a declared grid, with finite receiving space.

Each source may have its own mix of exit branches. Unassigned mass bypasses
the second stage. Units must be identical throughout, e.g. passenger-car
equivalents per interval, not mixed with persons or vehicles per hour.
"""
import numpy as np


def _values(a,ndim):
    try:
        obj=np.asarray(a,dtype=object)
    except (ValueError,TypeError)as e:
        raise ValueError('Expected rectangular numeric data')from e
    if obj.ndim!=ndim or not obj.size or any(
            isinstance(x,(bool,np.bool_))or not isinstance(x,(int,float,np.integer,np.floating))
            for x in obj.flat):
        raise ValueError('Use real data with the documented dimensions')
    v=np.asarray(a,dtype=float)
    if not np.isfinite(v).all()or np.min(v)<0:
        raise ValueError('Enter finite nonnegative flows, ratios, or storage')
    return v


def merge_queue(arrivals, capacity, shares, service, storage, *, coupling='common'):
    """Process arrivals, admit flow to receiving branches, then serve.

    'common' scales every route at the tightest receiving branch, including
    each route's bypass flow. 'separate' allows segregated lanes: apply one
    ratio to each receiving branch without blocking independent movements.
    Neither rule asserts that either type of lane structure exists.
    """
    a,c,p,b=(_values(v,2)for v in (arrivals,capacity,shares,service))
    space=_values(storage,1)
    t,n=a.shape
    m=len(space)
    if c.shape!=a.shape or p.shape!=(n,m) or b.shape!=(t,m):
        raise ValueError('Misaligned time, approach and receiving dimensions')
    if coupling not in ('common','separate') or (p.sum(axis=1)>1+1e-12).any():
        raise ValueError('Invalid coupling or allocation above available demand')
    total=p.sum(axis=1,keepdims=True)
    p=p/np.maximum(1.,total)
    turn=np.column_stack((p,np.maximum(0.,1-p.sum(axis=1))))
    waiting=np.zeros_like(turn)
    downstream=np.zeros(m)
    upstream=np.zeros_like(a);crossed=np.zeros_like(a)
    stock=np.zeros_like(b);served=np.zeros_like(b);diverted=np.zeros(t)
    limiters=np.ones_like(b);used=np.zeros_like(b)
    arrivals_by_exit=np.zeros((t,n,m+1))
    with np.errstate(all='raise',under='ignore'):
        for i in range(t):
            waiting+=a[i,:,None]*turn
            mass=waiting.sum(axis=1)
            ratio=np.divide(c[i],mass,out=np.ones(n),where=mass>c[i])
            proposed=waiting*ratio[:,None]
            demand=proposed[:,:m].sum(axis=0)
            room=np.maximum(0.,space-downstream)+b[i]
            q=np.divide(room,demand,out=np.ones(m),where=demand>room)
            limiters[i]=q
            multipliers=np.full(m+1,q.min()) if coupling=='common' else np.r_[q,1.]
            moved=proposed*multipliers
            arrivals_by_exit[i]=moved
            waiting=np.maximum(0.,waiting-moved)
            upstream[i]=waiting.sum(axis=1)
            crossed[i]=moved.sum(axis=1)
            diverted[i]=moved[:,m].sum()
            used[i]=moved[:,:m].sum(axis=0)
            downstream+=used[i]
            served[i]=np.minimum(b[i],downstream)
            downstream-=served[i]
            stock[i]=downstream
        inflow=a.sum(axis=1).cumsum()
        released=(served.sum(axis=1)+diverted).cumsum()
        pending=upstream.sum(axis=1)+stock.sum(axis=1)
        error=inflow-released-pending
        if (not np.isfinite(error).all() or not np.allclose(inflow,released+pending,rtol=1e-10,atol=1e-9)
                or np.any(stock>space+1e-9+1e-10*inflow[:,None])):
            raise ArithmeticError('Flow or storage check failed')
    return dict(upstream=upstream,crossed=crossed,downstream=stock,served=served,bypass=diverted,
                by_movement=arrivals_by_exit,entering=used,factors=limiters,pending=pending,
                exit_cumulative=released,max_balance_residual=float(np.max(np.abs(error))))


def deadline_limit(persons, capacities, deadline):
    """Largest uniform load per person for a single work-conserving queue.

    deadline counts included slots from the beginning (one-based length).
    Capacity and arrivals are per slot. No shared receiving constraints,
    queue left from earlier slots, limited storage or imported traffic.
    """
    x,c=_values(persons,1),_values(capacities,1)
    if (x.shape!=c.shape or isinstance(deadline,(bool,np.bool_))
            or not isinstance(deadline,(int,np.integer)) or not 1<=deadline<=len(x)):
        raise ValueError('Invalid deadline or grid')
    if not x.any():
        return dict(status='NO_DEMAND',limit=None,critical_start=None)
    if x[deadline:].any():
        return dict(status='LATE_ARRIVAL',limit=0.,critical_start=deadline)
    with np.errstate(all='raise',under='ignore'):
        A=x[:deadline][::-1].cumsum()[::-1]
        C=c[:deadline][::-1].cumsum()[::-1]
        choices=np.divide(C,A,out=np.full(len(C),np.inf),where=A>0)
        pos=int(choices.argmin())
        limit=float(choices[pos])
    if not np.isfinite(limit):
        raise ArithmeticError('Rescale loads')
    return dict(status='LIMIT',limit=limit,critical_start=pos,demand=float(A[pos]),capacity=float(C[pos]))
