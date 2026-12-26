"""Finite reservation limits with common demand states and recourse.

The same presale limit must be used in every state. This educational kernel
assumes that arrivals are conditionally independent, sales are capped by
willing buyers, and no-shows retain no refund. It is not a pricing model.
"""
from numbers import Integral
import numpy as np


def _binomial_table(n,p):
    """Table[i,k] = P(k successes among i), built with stable additions."""
    z=np.zeros((n+1,n+1))
    z[0,0]=1.
    for i in range(n):
        z[i+1,:i+1]=(1-p)*z[i,:i+1]
        z[i+1,1:i+2]+=p*z[i,:i+1]
    return z


def reservation_menu(capacity,states,costs):
    """For each nonnegative extra limit return aggregate and state values.

    State rows are [probability,demand,p_show,p_accept,own_slots,other_slots].
    The cost vector is [net_per_sale,per_service,fixed,own,other,residual].
    Inputs use one currency. The residual cost includes any fare refund.
    Order of recourse is willing volunteers up to own slots, outside slots,
    then residual. Re-specify slots/costs to compare alternative policies.
    Output columns: sold, served, excess, P(any excess), volunteers allocated,
    outside, residual, expected net. Row 0 has no extra capacity.
    """
    if (isinstance(capacity,(bool,np.bool_)) or not isinstance(capacity,Integral)
            or not 1<=capacity<=2000):
        raise ValueError('use an integer capacity in 1..2000 for this dense example')
    capacity=int(capacity)
    a=np.asarray(states);c=np.asarray(costs)
    if (a.ndim!=2 or a.shape[1]!=6 or not len(a) or a.dtype.kind not in 'uif'
            or c.shape!=(6,) or c.dtype.kind not in 'uif'):
        raise ValueError('expected a state matrix and six account entries')
    a=a.astype(float);c=c.astype(float)
    z=a[:,[1,4,5]]
    if (not np.isfinite(a).all() or (a<0).any() or (a[:,[0,2,3]]>1).any()
            or abs(a[:,0].sum()-1)>1e-12 or (np.floor(z)!=z).any() or (z>2000).any()
            or not np.isfinite(c).all() or np.any(c[1:]<0)):
        raise ValueError('invalid states, weights, costs, or integer counts outside 0..2000')
    first,service,fixed,own,other,last=c
    extra=np.arange(max(0,int(a[:,1].max())-capacity)+1)
    detail=[]
    for _,d,p,v,k,l in a:
        d=int(d)
        sold=np.minimum(capacity+extra,d)
        y=np.arange(d+1);excess=np.maximum(y-capacity,0)
        own_used=np.minimum(np.minimum(excess,k)[:,None],y[None,:])
        partner=np.minimum(excess[:,None]-own_used,l)
        willing=_binomial_table(d,v)
        u=(willing*own_used).sum(1)
        b=(willing*partner).sum(1)
        show=_binomial_table(d,p)[sold,:]
        moments=show@np.column_stack((np.minimum(y,capacity),excess,y>capacity,u,b,excess-u-b))
        payments=moments[:,[0,3,4,5]]@np.array([service,own,other,last])
        net=first*sold-fixed-payments
        detail.append(np.column_stack((sold,moments,net)))
    detail=np.stack(detail)
    mean=np.einsum('i,ijk->jk',a[:,0],detail)
    if not np.isfinite(detail).all() or not np.isfinite(mean).all():
        raise ArithmeticError('rescale amounts')
    return dict(extra=extra,mean=mean,conditional=detail)
