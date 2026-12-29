"""Bounded physical baselines. Parameters come from the current problem, never from a past answer."""
from collections import deque
import math
from numbers import Real
import numpy as np


def _real(*args):
    if any(isinstance(x,(bool,np.bool_)) or not isinstance(x,Real) or not math.isfinite(x) for x in args):
        raise ValueError('finite real scalars required')
    return tuple(map(float,args))


def _finite(**values):
    if any(v is not None and not math.isfinite(v) for v in values.values()):
        raise ValueError('nonfinite result, rescale quantities')
    return values


def impact(ball_mass, body_mass, inertia, offset, closing_speed, restitution, *, duration=None):
    """Normal impact on a stationary free body, with a perpendicular moment arm.

    Working frame: incident ball at +closing_speed along the normal, target
    initially at rest. Integrate no external force or torque during contact.
    """
    m,M,I,r,v,e=_real(ball_mass,body_mass,inertia,offset,closing_speed,restitution)
    if min(m,M,I,v)<=0 or not 0<=e<=1:
        raise ValueError('positive masses, inertia and closing speed; restitution in [0,1]')
    if duration is not None:
        duration,=_real(duration)
        if duration<=0:raise ValueError('contact duration must be positive')
    inv=1/M+r*r/I
    if not math.isfinite(inv) or inv<=0 or not math.isfinite(1/m+inv):
        raise ValueError('ill-scaled effective mass')
    j=(1+e)*v/(1/m+inv)
    u=v-j/m
    energy=.5*j*j*inv
    return _finite(effective_mass=1/inv,impulse=j,ball_after=u,body_after=j/M,
                   angular_after=r*j/I,transferred_energy=energy,
                   dissipation=.5*(1-e*e)*v*v/(1/m+inv),
                   mean_power=energy/duration if duration is not None else None)


def reflection(n_in,n_out,angle_rad,wavelength,rms_height,polarization):
    """Specular power fraction for a lossless nonmagnetic interface.

    Incidence angle from the normal, wavelength in the incident medium.
    Coherent roughness loss assumes Gaussian heights, one specular path.
    """
    n1,n2,theta,lam,sigma=_real(n_in,n_out,angle_rad,wavelength,rms_height)
    if min(n1,n2,lam)<=0 or sigma<0 or not 0<=theta<math.pi/2 or polarization not in ('TE','TM'):
        raise ValueError('invalid index, incidence angle, roughness, wavelength or polarization')
    c=math.cos(theta)
    ratio=n1/n2
    if not math.isfinite(ratio):raise ValueError('rescale refractive indices')
    transmitted=ratio*math.sin(theta)
    if n1==n2:
        R=0.
    elif transmitted>=1:
        R=1.
    else:
        ct=math.sqrt((1-transmitted)*(1+transmitted))
        a,b=(ratio*c,ct) if polarization=='TE' else (c,ratio*ct)
        if a+b==0:raise ValueError('degenerate incidence')
        R=((a-b)/(a+b))**2
    g=4*math.pi*sigma*c/lam
    if not math.isfinite(g):raise ValueError('rescale roughness and wavelength')
    return _finite(smooth_power=R,coherent_power=R*math.exp(-g*g),roughness_phase=g)


def pivot_impact(ball_mass, pivot_inertia, offset, closing_speed, restitution, *, duration=None):
    """Normal impulse on a stationary, ideally pinned body. Inertia about the pin.

    Offset is the signed perpendicular moment arm. The support can transmit an
    impulse but no impulsive moment about the axis. There is no independent
    translational degree of freedom and no linear-momentum test for the pair.
    """
    m, inertia, r, v, e = _real(ball_mass,pivot_inertia,offset,closing_speed,restitution)
    if min(m,inertia,v)<=0 or not 0<=e<=1:
        raise ValueError('Positive mass, axis inertia and speed. Restitution must lie in [0,1].')
    if duration is not None:
        duration, = _real(duration)
        if duration<=0:raise ValueError('Positive contact time required')
    denom=1/m+r*r/inertia
    if not math.isfinite(denom) or denom<=0:
        raise ValueError('Rescale the pivot inertia and lever arm')
    j=(1+e)*v/denom
    omega=j*r/inertia
    energy=.5*inertia*omega*omega
    return _finite(impulse=j,ball_after=v-j/m,angular_after=omega,
                   contact_speed=omega*r,transferred_energy=energy,
                   dissipation=.5*(1-e*e)*v*v/denom,
                   mean_power=energy/duration if duration is not None else None)


def coast(elevation,sea_seeds,water_level,cell_area,*,valid=None,neighbors=4,include_equal=False):
    """Static connected inundation by prescribed water level, excluding seed cells.

    For a land-only area mask, mark all pre-existing sea cells as seeds.
    With include_equal=True a zero-depth sill can connect the far side.
    Missing cells are NaN. Area counts eligible connected non-seed cells.
    """
    level,area=_real(water_level,cell_area)
    z=np.asarray(elevation);s=np.asarray(sea_seeds)
    m=np.ones(z.shape,dtype=bool) if valid is None else np.asarray(valid)
    if (z.ndim!=2 or not z.size or z.dtype.kind not in 'iuf' or
            s.dtype.kind!='b' or m.dtype.kind!='b' or s.shape!=z.shape or m.shape!=z.shape
            or area<=0 or neighbors not in (4,8) or not np.any(s)
            or not np.isfinite(z[m]).all() or np.any(s&~m)):
        raise ValueError('need finite valid elevations, aligned logical masks and ocean seeds')
    z=z.astype(float)
    if type(include_equal) is not bool:
        raise ValueError('Specify the boundary convention as a Boolean')
    wet=m&((z<=level) if include_equal else (z<level))
    if np.any(s&~wet):
        raise ValueError('Sea seeds must satisfy the declared water level rule')
    connected=s.copy()
    todo=deque(map(tuple,np.argwhere(s)))
    offsets=[(1,0),(-1,0),(0,1),(0,-1)]
    if neighbors==8:offsets.extend([(1,1),(-1,-1),(-1,1),(1,-1)])
    while todo:
        i,j=todo.popleft()
        for a,b in offsets:
            r,c=i+a,j+b
            if 0<=r<z.shape[0] and 0<=c<z.shape[1] and wet[r,c] and not connected[r,c]:
                connected[r,c]=True;todo.append((r,c))
    depth=np.zeros(z.shape);depth[~m]=np.nan
    depth[connected]=level-z[connected]
    land=connected&~s
    summary=_finite(area=area*int(land.sum()),isolated_area=area*int((wet&~connected).sum()),
                    volume=area*float(depth[land].sum()))
    return dict(**summary,connected=connected,depth=depth)


def erosion(shear,duration,critical,erodibility,thickness):
    """Threshold driven surface recession under a piecewise-constant load.

    erodibility is a length / (time * shear stress), not a mass flux.
    No feedback from profile change, slope failure, deposition or drying.
    """
    limit,k,d=_real(critical,erodibility,thickness)
    load,dt=np.asarray(shear),np.asarray(duration)
    if (load.ndim!=1 or not load.size or dt.shape!=load.shape
            or any(x.dtype.kind not in 'iuf' or not np.isfinite(x).all() for x in (load,dt))
            or (load<0).any() or (dt<=0).any() or min(k,limit)<0 or d<=0):
        raise ValueError('invalid load history, resistance or section')
    t=0.;lost=0.
    for force,h in zip(load.astype(float),dt.astype(float)):
        rate=k*max(0.,float(force)-limit)
        if not math.isfinite(rate):raise ValueError('rescale load')
        if rate>0 and rate*h>=d-lost:
            return _finite(elapsed=t+(d-lost)/rate,loss=d,failed=True)
        lost+=rate*h;t+=float(h)
    return _finite(elapsed=t,loss=lost,failed=False)
