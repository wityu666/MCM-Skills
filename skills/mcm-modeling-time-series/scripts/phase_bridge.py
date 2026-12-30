"""Carry a decaying *departure* from a typical cycle instead of the level itself.

Call from the same scripts directory as calendar_paths. No fitting or I/O.
A path of central predictions and a distribution of realized block maxima
answer different questions. Do not call the latter a prediction interval.
"""
from math import ceil, isfinite
from numbers import Integral, Real
from statistics import median

from calendar_paths import phase_reversion


def phase_bridge(history, *, horizon=48, period=24, cycles=28, tau=12., coverage=.95,
                 quantile=.8, min_blocks=4, floor=None):
    """Use a known prefix on a regular clock and a predeclared optional lower bound.

    Blocks are aligned by the forecast origin, with the same starting phase.
    If the horizon is not an integer multiple of the period, leave a gap so
    the retained, non-overlapping blocks still start at the same phase.
    """
    if (isinstance(quantile,bool) or not isinstance(quantile,Real) or not isfinite(quantile)
            or not 0 < quantile < 1 or isinstance(min_blocks,bool)
            or not isinstance(min_blocks,Integral) or min_blocks<1):
        raise ValueError('Require a probability in (0,1) and a positive block count')
    if floor is not None and (isinstance(floor,bool) or not isinstance(floor,Real) or not isfinite(floor)):
        raise ValueError('Require a finite physical lower bound')
    if isinstance(history,(str,bytes,dict,set,frozenset)):
        raise ValueError('Use observed values or explicit None gaps')
    data=list(history)
    cfg=phase_reversion(data,horizon=horizon,period=period,cycles=cycles,tau=tau,coverage=coverage)
    y=[float(v) if v is not None else None for v in data[cfg['history_start']:]]
    if floor is not None and any(v is not None and v<floor for v in y):
        raise ValueError('Observed history violates the intended lower bound')
    current=median(v for v in y[period-1::period] if v is not None)
    departure=cfg['last']-current
    path=[cfg['centers'][i%period]+weight*departure for i,weight in enumerate(cfg['weights'])]
    if not isfinite(departure) or not all(isfinite(v)for v in path):
        raise ValueError('Rescale the series')
    if floor is not None:
        path=[max(float(floor),v) for v in path]
    stride=((horizon+period-1)//period)*period
    peaks=[]
    dropped=[]
    for lag in range(stride,len(y)+1,stride):
        start=len(y)-lag
        span=y[start:start+horizon]
        if any(v is None for v in span):
            dropped.append(cfg['history_start']+start)
        else:
            peaks.append(dict(start=cfg['history_start']+start,maximum=max(span)))
    values=sorted(r['maximum'] for r in peaks)
    ready=len(values)>=min_blocks
    typical=median(values) if ready else None
    rank=ceil(quantile*len(values)) if ready else None
    empirical=values[rank-1] if ready else None
    if ready and not isfinite(typical):
        raise ValueError('Rescale historical peaks')
    return dict(path=path,previous=cfg['path'],departure=departure,phase_center=current,
                path_maximum=max(path),blocks=peaks,dropped=dropped,stride=stride,
                median_peak=typical,quantile_peak=empirical,quantile=float(quantile),rank=rank,
                peak_status='HISTORICAL_ONLY' if ready else 'INSUFFICIENT_BLOCKS')
