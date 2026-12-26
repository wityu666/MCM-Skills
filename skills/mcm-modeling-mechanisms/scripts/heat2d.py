"""Transient plane heat balance on a supplied conforming triangular mesh.

Depth-normalized heat capacity c and conductivity k are constant. Exterior
Robin exchange h*(ambient-u) on every exposed edge. Optionally include an
area source and a uniform face exchange b*(ambient-u). Backward Euler with
linear elements, lumped volume and edge mass. Does not generate the mesh.
"""
import math
import numbers
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import factorized


def _float(x):
    if isinstance(x,(bool,np.bool_)) or not isinstance(x,numbers.Real) or not math.isfinite(x):
        raise ValueError('expected finite real number')
    return float(x)


def _field(x,n):
    a=np.asarray(x)
    if a.dtype.kind not in 'uif' or a.shape not in [(), (n,)] or not np.isfinite(a).all():
        raise ValueError('expected finite scalar or one real value per node')
    out=np.broadcast_to(a,(n,)).astype(float,copy=True)
    if not np.isfinite(out).all():
        raise ValueError('outside supported floating point range')
    return out


def _mesh(points,triangles):
    x=np.asarray(points)
    f=np.asarray(triangles)
    if (x.ndim!=2 or x.shape[1]!=2 or len(x)<3 or x.dtype.kind not in 'iuf'
            or not np.isfinite(x).all() or len(np.unique(x,axis=0))!=len(x)):
        raise ValueError('require unique real, finite 2D coordinates')
    if (f.ndim!=2 or f.shape[1]!=3 or not len(f) or f.dtype.kind not in 'iu'
            or f.min()<0 or f.max()>=len(x) or len(np.unique(f))!=len(x)):
        raise ValueError('invalid 0-based triangles or unused vertices')
    f=f.astype(np.intp,copy=True)
    x=x.astype(float)
    u=x[f[:,1]]-x[f[:,0]]
    v=x[f[:,2]]-x[f[:,0]]
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    tolerance=128*np.finfo(float).eps*np.maximum((u*u).sum(1),(v*v).sum(1))
    if not np.isfinite(det).all() or np.any(np.abs(det)<=tolerance):
        raise ValueError('degenerate or unresolved triangle')
    # Consistent orientation also catches two faces on one side of an edge.
    neg=det<0
    f[neg]=f[neg][:,[0,2,1]]
    edges=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    pair,index,counts=np.unique(np.sort(edges,axis=1),axis=0,return_index=True,return_counts=True)
    if not np.any(counts==1) or (counts>2).any() or len(np.unique(edges,axis=0))!=len(edges):
        raise ValueError('invalid edge incidence or repeated face')
    rim=edges[index[counts==1]]
    degree=np.bincount(rim.ravel(),minlength=len(x))
    if np.any((degree!=0)&(degree!=2)):
        raise ValueError('pinched boundary')
    return x,f,np.abs(det)/2,rim


def heat2d(points,triangles,initial,*,conductivity,capacity,exchange,ambient,
           dt,steps,face_exchange=0,source=0,keep_every=None,probe=None):
    """Return selected node temperatures and per-step energy diagnostics.

    Coordinates are in length units; the weak equation is c*u_t =
    k*Laplacian(u) + b*(ambient-u) + source, k*du/dn=h*(ambient-u).
    Python node numbering is zero-based. Supplied mesh must have no crossing
    edges, hanging nodes or overlaps. Interior holes also exchange heat.
    exchange may be a nonnegative scalar or an array of nodal coefficients.
    probe=(zero_based_node, level) saves the first crossing between adjacent
    solver steps by linear interpolation, even if these steps were not saved.
    None denotes no crossing or no request. No substep extrema are inferred.
    """
    k,c,env,b,dt=map(_float,(conductivity,capacity,ambient,face_exchange,dt))
    if min(k,c,dt)<=0 or b<0:
        raise ValueError('require k,c,dt positive and h,b nonnegative')
    if keep_every is None:keep_every=steps
    if any(isinstance(v,(bool,np.bool_)) or not isinstance(v,numbers.Integral)
           or v<1 for v in [steps,keep_every]):
        raise ValueError('steps and keep_every must be positive integers')
    with np.errstate(over='raise',invalid='raise',divide='raise'):
        x,f,a,rim=_mesh(points,triangles)
        n=len(x)
        prev=_field(initial,n)
        q=_field(source,n)
        h=_field(exchange,n)
        if np.any(h<0):raise ValueError('require nonnegative nodal exchange')
        crossing=None
        if probe is not None:
            if (not isinstance(probe,(tuple,list)) or len(probe)!=2
                    or isinstance(probe[0],(bool,np.bool_))
                    or not isinstance(probe[0],numbers.Integral) or not 0<=probe[0]<n):
                raise ValueError('specify a valid probe node and level')
            node,level=int(probe[0]),_float(probe[1])
            if prev[node]==level:
                crossing=dict(time=0.,temperature=prev.copy(),bracket=(0,0))
        lengths=np.linalg.norm(x[rim[:,1]]-x[rim[:,0]],axis=1)
        volume=np.bincount(f.ravel(),weights=np.repeat(a/3,3),minlength=n)
        perimeter=np.bincount(rim.ravel(),weights=np.repeat(lengths/2,2),minlength=n)
        # Gradients differ from opposite edge vectors by a rotation and 1/(2A).
        opposite=x[f[:,[2,0,1]]]-x[f[:,[1,2,0]]]
        gram=opposite@np.swapaxes(opposite,1,2)
        stiffness=k*gram/(4*a[:,None,None])
        i=np.repeat(f,3,axis=1).ravel()
        j=np.tile(f,(1,3)).ravel()
        K=coo_matrix((stiffness.ravel(),(i,j)),shape=(n,n)).tocsc()
        w=h*perimeter+b*volume
        mass=c*volume
        system=K+diags(mass/dt+w,format='csc')
        if not np.isfinite(system.data).all() or np.any(mass<=0):
            raise ValueError('invalid assembled matrix')
        solve=factorized(system)
        snapshots=[prev.copy()];times=[0.]
        energy=[]
        for step in range(1,steps+1):
            cur=solve((mass/dt)*prev+w*env+volume*q)
            change=mass@(cur-prev)
            gain=dt*(w@(env-cur)+volume@q)
            if not np.isfinite(cur).all() or not math.isfinite(gain+change):
                raise FloatingPointError('nonfinite heat balance')
            energy.append((change,gain,change-gain))
            if probe is not None and crossing is None:
                left,right=prev[node],cur[node]
                if min(left,right)<=level<=max(left,right):
                    fraction=(level-left)/(right-left)
                    crossing=dict(time=(step-1+fraction)*dt,
                                  temperature=(1-fraction)*prev+fraction*cur,
                                  bracket=(step-1,step))
            if step%keep_every==0 or step==steps:
                snapshots.append(cur.copy());times.append(step*dt)
            prev=cur
    return dict(temperature=np.vstack(snapshots),time=np.array(times),areas=volume,
                rim_weights=perimeter,rim_edges=rim,energy=np.asarray(energy),crossing=crossing)
