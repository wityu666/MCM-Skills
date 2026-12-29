"""Difference in signed traction work on a shared motion trace (SI units).

Each segment has length, grade sine, entry and exit ground speeds, along-wind
component (positive headwind) and signed crosswind. Acceleration is constant
within a segment. See references/route-work.md for limits of the yaw model.
"""
from math import atan2, degrees, fsum, hypot, isclose, isfinite, sqrt
from numbers import Integral, Real


def _real(x):
    if isinstance(x,bool) or not isinstance(x,Real) or not isfinite(x):
        raise ValueError('Use finite SI values')
    return float(x)


def _calibrate(v0, v1, distance, grade):
    if not 0<v1<v0 or distance<=0 or not 0<grade<=1:
        raise ValueError('Require a decelerating positive reference climb')
    return _real((v0-v1)*(v0+v1)/(2*distance*grade))


def speed_exit(entry, length, grade_sine, *, reference):
    """Constant acceleration a = -k sin(theta). No extrapolation past rest."""
    u,L,g = map(_real,(entry,length,grade_sine))
    k = _calibrate(*map(_real,reference))
    r = _real(u*u-2*k*g*L)
    if u<=0 or L<=0 or abs(g)>1 or r<=0:
        raise ValueError('Invalid grade, nonpositive length/speed, or stop inside segment')
    return sqrt(r)


def route_work(segments, *, mass_delta, spin_delta, area_gain, density,
               rolling, gravity=9.81, yaw_limit=0., yaw_factor=0., panels=32):
    """Report option B minus A. Lower drag area of B gives positive area_gain.

    spin_delta is change in I/r^2 in kg. Input is a complete continuous trace.
    yaw_factor is a scenario coefficient for gain(yaw)/gain(0)=1+c*sin^2(yaw).
    No interpolation beyond the declared yaw range or reversed axial flow.
    """
    dm,di,da,rho,cr,g,angle,c = map(_real,(mass_delta,spin_delta,area_gain,
                                          density,rolling,gravity,yaw_limit,yaw_factor))
    if rho<=0 or g<=0 or not 0<=cr<1 or not 0<=angle<90:
        raise ValueError('Check density, gravity, rolling coefficient and yaw domain')
    if not isinstance(panels,Integral) or isinstance(panels,bool) or panels<2 or panels%2:
        raise ValueError('Use an even number of quadrature panels')
    pieces=[];last=None
    for seg in segments:
        L,s,u,v,h,w=map(_real,seg)
        if L<=0 or abs(s)>1 or min(u,v)<=0:
            raise ValueError('Nonphysical segment')
        if last is not None and not isclose(u,last,abs_tol=1e-10,rel_tol=1e-10):
            raise ValueError('Unaccounted speed discontinuity')
        last=v
        if min(u,v)+h<=0:
            raise ValueError('Reverse or stalled flow requires a different law')
        yaw=degrees(atan2(abs(w),min(u,v)+h))
        if yaw>angle+1e-12:
            raise ValueError('Outside declared yaw range')
        # v(x)^2 varies linearly in distance. The signed projection of total
        # air drag uses axial speed times air speed, never air speed squared.
        if w==0:
            # Average square computed in a positive Bernstein basis for
            # near-cancellation between speed and tailwind.
            a=u+h;b=v+h
            i=L*(u*(3*a*a+2*a*b+b*b)+v*(a*a+2*a*b+3*b*b))/(6*(u+v))
        else:
            def value(j):
                t=j/panels
                x=sqrt((1-t)*u*u+t*v*v)+h
                norm=hypot(x,w)
                return x*norm*(1+c*(w/norm)**2)
            i=L*fsum((1 if j in (0,panels) else (4 if j%2 else 2))*value(j)
                     for j in range(panels+1))/(3*panels)
        climb=dm*g*L*s
        friction=dm*g*L*cr*sqrt(1-s*s)
        spin=(dm+di)*(v-u)*(v+u)/2
        aero=-rho*da*i/2
        seconds=2*L/(u+v)
        components=dict(elevation=climb,rolling=friction,kinetic=spin,air=aero)
        work=_real(fsum(components.values()))
        pieces.append(dict(**{k:_real(z)for k,z in components.items()},joules=work,seconds=_real(seconds),
                           mean_delta_watts=_real(work/seconds),max_yaw_deg=yaw,exposure=_real(i)))
    if not pieces:
        raise ValueError('Empty motion trace')
    def total(field):
        return _real(fsum(d[field]for d in pieces))
    energy=total('joules');duration=total('seconds')
    fixed=_real(fsum(total(k) for k in ('elevation','rolling','kinetic')))
    slope=_real(rho*total('exposure')/2)
    return dict(joules=energy,seconds=duration,mean_delta_watts=_real(energy/duration),
                critical_area=None if not slope else _real(fixed/slope),
                better_if='ABOVE' if slope>0 else 'BELOW' if slope<0 else 'INDEPENDENT',
                fixed_joules=fixed,area_slope=-slope,segments=pieces)


def bracket_power(length, grade, entry, exit_speed, low, high, **options):
    """Single segment, axial wind only. Classify strict B preference on [low,high].

    Monotonicity follows from positive forward velocity and signed area gain.
    A tie has zero width, except when both fixed difference and gain vanish.
    """
    lo,hi=map(_real,(low,high))
    if lo>=hi:
        raise ValueError('Need an increasing domain')
    def f(wind):
        return route_work([[length,grade,entry,exit_speed,wind,0]],**options)['joules']
    a,b=f(lo),f(hi)
    if not options['area_gain']:
        return dict(kind='ALL_TIED' if a==0 else 'ALL_B' if a<0 else 'NONE_B',threshold=None)
    if a<0 and b<0:return dict(kind='ALL_B',threshold=None)
    if a>0 and b>0:return dict(kind='NONE_B',threshold=None)
    if a==b:raise ValueError('Unresolvable area effect')
    if not a:root=lo
    elif not b:root=hi
    else:
        for _ in range(80):
            mid=lo/2+hi/2
            if mid in (lo,hi):break
            y=f(mid)
            if y==0:
                lo=hi=mid;break
            if (y>0)==(a>0):lo=mid
            else:hi=mid
        root=lo/2+hi/2
    return dict(kind='ABOVE' if a>b else 'BELOW',threshold=root)
