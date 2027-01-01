"""Any-subset capacity with group release delays before a single resource.

Every group is ready at time zero. Earlier rows have priority inside
their group, missing jobs are skipped, and the groups run in parallel.
The final work-conserving server has a fixed service time. Columns in
travel are separate scenarios (one available route per run). These are
conditional scheduling calculations; obtain local rates independently.
"""

from numbers import Real
import numpy as np


def _real(x):
    if (isinstance(x,(bool,np.bool_)) or not isinstance(x,Real)
            or not np.isfinite(float(x)) or x<0):
        raise ValueError("Supply a finite nonnegative duration")
    return float(x)


def _data(x, dim, kind):
    if np.ma.isMaskedArray(x):
        raise ValueError("Resolve missing travel times and assignments first")
    a=np.asarray(x)
    if (a.dtype.kind not in kind or a.ndim!=dim or not a.size or not np.isfinite(a).all()
            or (not isinstance(x,np.ndarray)
                and any(isinstance(v,(bool,np.bool_))for v in np.asarray(x,dtype=object).flat))):
        raise ValueError("Ordered, finite, numeric arrays required")
    return a


def _local(travel, limits, step, together):
    m=len(travel)
    if together:
        # A group of size k has the same delay for any of its k members.
        scores=np.zeros((len(limits),m+1),dtype=int)
        for k in range(1,m+1):
            late=(travel[None,:]+k*step>limits[:,None]).sum(1)
            scores[:,k]=np.minimum(k,late)
        return scores
    scores=np.full((len(limits),m+1),-m-1,dtype=int)
    scores[:,0]=0
    for i,t in enumerate(travel,1):
        late=t+step*np.arange(1,i+1)>limits[:,None]
        scores[:,1:i+1]=np.maximum(scores[:,1:i+1],scores[:,:i]+late)
    return scores


def _witness(times, group, chosen, step, together, limit):
    if not chosen:
        return []
    if together:
        return sorted(group,key=lambda i:(-times[i],i))[:chosen]
    options=[(0,[])]+[(-len(group)-1,[]) for _ in range(chosen)]
    for j,k in enumerate(group,1):
        for n in range(min(j,chosen),0,-1):
            previous,ids=options[n-1]
            value=int(times[k]+n*step>limit)+previous
            if value>options[n][0]:
                options[n]=(value,ids+[k])
    return options[chosen][1]


def _scenario(x, groups, step, together, service, end):
    n=len(x)
    ranks=np.arange(1,n+1)
    limits=end-service*ranks
    values=np.zeros((n,1),dtype=int)
    stages=[]
    for g in groups:
        local=_local(x[g],limits,step,together)
        cols=values.shape[1]
        merged=np.full((n,cols+len(g)),-1,dtype=int)
        back=np.zeros_like(merged)
        for k in range(len(g)+1):
            added=values+local[:,[k]]
            section=merged[:,k:k+cols]
            use=added>section
            np.copyto(section,added,where=use)
            back[:,k:k+cols][use]=k
        values=merged
        stages.append(back)
    fails=values>=ranks[:,None]
    first=np.flatnonzero(fails.any(0))
    if not len(first):
        return dict(limit=n,critical_rank=None,failure=[],finish=None)
    selected=int(first[0])
    if selected==0 or not np.all(fails[:,selected:].any(0)):
        raise ArithmeticError("Loss of monotonicity")
    j=int(np.flatnonzero(fails[:,selected])[0]);left=selected
    entries=[]
    for g,mem in reversed(list(zip(groups,stages))):
        k=int(mem[j,left])
        chosen=_witness(x,g,k,step,together,limits[j])
        for q,i in enumerate(sorted(chosen),1):
            arrival=float(x[i]+step*(k if together else q))
            entries.append((int(i),arrival))
        left-=k
    if left or len(entries)!=selected or len({i for i,_ in entries})!=selected:
        raise ArithmeticError("Incorrect witness size")
    # The two expressions can round differently exactly at the deadline.
    # Never claim a strict miss based on an unresolved arithmetic tie.
    arrivals=sorted(v for _,v in entries)
    finish=max(t+service*q for q,t in enumerate(reversed(arrivals),1))
    if finish<=end or sum(v>limits[j] for v in arrivals)<j+1:
        raise ArithmeticError("Unresolved boundary. Use integer time ticks or a declared tolerance.")
    return dict(limit=selected-1,critical_rank=j+1,failure=sorted(i for i,_ in entries),finish=finish)


def group_deadline(travel, groups, step, service, deadline, *, together=False, tolerance=0.):
    """Largest k that completes on time for every subset of k in every scenario.

    Times must have the same unit. Use a 2D n-by-scenario travel matrix
    and a length-n vector of positive integer group identifiers. An active
    group's j-th job is released at j*step or, when together=True, at
    size*step. Exact equality passes. Python failure indices start at zero.
    The optional tolerance changes the deadline explicitly. Dense dynamic
    programming is intended for modest problems; memory grows as O(n^2*g).
    """
    x=_data(travel,2,"iuf").astype(float)
    ids=_data(groups,1,"iu")
    step,service,deadline,tol=map(_real,(step,service,deadline,tolerance))
    if (x.shape[0]!=len(ids) or x.min()<0 or ids.min()<1 or service<=0 or type(together)is not bool):
        raise ValueError("Align rows, positive group IDs, positive service and a Boolean rule")
    sets=[np.flatnonzero(ids==k).tolist() for k in np.unique(ids)]
    end=deadline+tol
    if not np.isfinite(end) or not np.isfinite(float(x.max())+len(ids)*(service+step)):
        raise ValueError("Rescale the time axis")
    cases=[_scenario(t,sets,step,together,service,end)for t in x.T]
    return dict(status="CONDITIONAL",limit=min(s["limit"]for s in cases),
                deadline=deadline,tolerance=tol,together=together,scenarios=cases)
