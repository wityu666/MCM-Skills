"""Steady one-dimensional conduction with distributed piecewise constant heating."""
from math import fsum,isfinite
from numbers import Real


def _finite(x):
    if isinstance(x,bool) or not isinstance(x,Real) or not isfinite(x):
        raise ValueError("Require finite real inputs")
    return float(x)


def steady_bar(segments,left,right):
    """Rows (length, conductivity times area, signed source power per length).

    Positive flux points to the right. No side loss, point source or contact
    resistance. Peak coordinates are witnesses, not the complete set of
    maximizers when a segment is isothermal.
    """
    a,b=_finite(left),_finite(right)
    layers=[]
    for row in segments:
        if not isinstance(row,(list,tuple)) or len(row)!=3:
            raise ValueError("Expected (length, kA, distributed heating)")
        length,ka,s=map(_finite,row)
        if min(length,ka)<=0:
            raise ValueError("Length and kA must be positive")
        layers.append((length,ka,s))
    if not layers:
        raise ValueError("Empty bar")
    heat=0.
    forcing=[]
    for length,ka,s in layers:
        forcing.append(_finite((heat+.5*length*s)*length/ka))
        heat=_finite(heat+length*s)
    resistance=_finite(fsum(length/ka for length,ka,_ in layers))
    if not resistance:
        raise ArithmeticError("Rescale lengths and conductivity")
    q0=_finite((a-b-fsum(forcing))/resistance)
    x,temp,q=0.,a,q0
    readings=[dict(x=x,temperature=temp,flux=q)]
    for length,ka,s in layers:
        def at(dx):
            return dict(x=_finite(x+dx),temperature=_finite(temp-dx*(q+.5*s*dx)/ka),
                        flux=_finite(q+s*dx))
        if s and 0< -q/s <length:
            readings.append(at(-q/s))
        stop=at(length)
        readings.append(stop)
        x,temp,q=stop['x'],stop['temperature'],stop['flux']
    scale=max(1.,abs(a),abs(b),*(abs(v['temperature'])for v in readings))
    if abs(temp-b)>1e-9*scale or abs(q-q0-heat)>1e-10*max(1.,abs(q),abs(q0),abs(heat)):
        raise ArithmeticError("Endpoint or energy discrepancy. Rescale before use")
    return dict(left_out=-q0,right_out=q,input_power=heat,readings=readings,
                maximum=max(readings,key=lambda v:v['temperature']),
                minimum=min(readings,key=lambda v:v['temperature']))
