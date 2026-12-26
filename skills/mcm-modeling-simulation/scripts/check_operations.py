"""Independent half-open window checks for single-visit service logs."""
from collections import Counter
from math import isfinite, fsum
from numbers import Real
from statistics import stdev


def _num(x):
    if isinstance(x,bool) or not isinstance(x,Real) or not isfinite(x):
        raise ValueError('A finite number is required')
    return float(x)


def operation_window(arrival, release, departure, start, stop):
    """Each row is one participant. None denotes an incomplete downstream step.

    Supply all arrivals before stop, including the warm-up period. Report peak
    waiting or in service after simultaneous events, excluding in-transit units.
    """
    start,stop=map(_num,(start,stop))
    if start>=stop:
        raise ValueError('Use a nonempty time window')
    a,r,d=map(list,(arrival,release,departure))
    if not len(a)==len(r)==len(d):
        raise ValueError('Link the same records at all stages')
    entering=leaving=initial=final=0
    held=0
    changes=Counter()
    for ai,ri,di in zip(a,r,d):
        ai=_num(ai)
        if ri is None:
            if di is not None:
                raise ValueError('Exit with no release')
            ri=float('inf')
        else:
            ri=_num(ri)
        di=float('inf') if di is None else _num(di)
        if not ai<=ri<=di:
            raise ValueError('Arrival, release and exit must be ordered')
        initial+=int(ai<start<=di)
        final+=int(ai<stop<=di)
        entering+=int(start<=ai<stop)
        leaving+=int(start<=di<stop)
        held+=int(ai<start<=ri)
        if start<=ai<stop:
            changes[ai]+=1
        if start<=ri<stop:
            changes[ri]-=1
    if initial+entering-leaving!=final:
        raise ArithmeticError('Stock conservation failed')
    peak=held+changes.pop(start,0)
    held=peak
    for t in sorted(changes):
        held+=changes[t]
        if held<0:
            raise ArithmeticError('Negative number before release')
        peak=max(peak,held)
    return dict(arrivals=entering,exits=leaving,stock_start=initial,stock_end=final,
                growth=entering-leaving,peak_unreleased=peak,unreleased_end=held)


def paired_changes(reference, candidate):
    """Summarize common-seed changes. Never join by incidental row position."""
    if not isinstance(reference,dict) or not isinstance(candidate,dict) or reference.keys()!=candidate.keys():
        raise ValueError('Use matching, unique seed keys')
    changes=[_num(_num(candidate[k])-_num(reference[k])) for k in reference]
    n=len(changes)
    mean=fsum(changes)/n if n else None
    se=None
    if n>=2:
        se=stdev(changes)/(n**.5)
    return dict(n=n,mean=mean,standard_error=se,positive=sum(x>0 for x in changes),
                negative=sum(x<0 for x in changes),ties=sum(x==0 for x in changes))
