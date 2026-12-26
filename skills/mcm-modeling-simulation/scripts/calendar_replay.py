"""Historical, no-borrowing all-in switching ledger on a common clock.

This is a simulator of specified requests. Nothing here estimates future
returns or verifies when the caller actually learned a signal. State 0 is
cash. Assets are indexed 1..m on both Python and MATLAB paths.
"""
import math
from numbers import Real
import numpy as np


def _array(data,shape=None):
    x=np.asarray(data)
    if x.dtype.kind not in 'uif' or (shape is not None and x.shape!=shape):
        raise ValueError('expected real arrays of matching dimensions')
    return x.astype(float)


def calendar_replay(prices,requested,available,fees,initial=1.):
    """Replay a T-by-M quote panel. NaN = no executable quote.

    At tick t (1-based), consume a request known at tick 0..t-1. Request
    0 for liquidation, even on the final day. If either required leg lacks
    a quote the switch is blocked in full, with no automatic carry of the
    order. A prior quote can mark an existing position only. Purchases pay
    1+fee and sales receive 1-fee. No interest, fractional units, no impact.
    """
    p=_array(prices)
    if p.ndim!=2 or min(p.shape)<1 or np.isinf(p).any() or (p<=0).any():
        raise ValueError('quotes must be positive or NaN')
    t,m=p.shape
    target=_array(requested,(t,));seen=_array(available,(t,));fee=_array(fees,(m,))
    if not (np.isfinite(target).all() and (target==np.floor(target)).all()
            and ((target>=0)&(target<=m)).all() and np.isfinite(seen).all()
            and (seen==np.floor(seen)).all() and ((seen>=0)&(seen<=np.arange(t))).all()
            and ((fee>=0)&(fee<1)).all()):
        raise ValueError('check action state, declared information time and proportional fees')
    if isinstance(initial,(bool,np.bool_)) or not isinstance(initial,Real) or not math.isfinite(initial) or initial<=0:
        raise ValueError('positive initial cash required')
    amount=float(initial)
    peak=amount;state=0
    marks=np.full(m,np.nan)
    history=[]
    with np.errstate(over='raise',invalid='raise',divide='raise'):
        for i,row in enumerate(p):
            dest=int(target[i])
            quoted=np.isfinite(row)
            marks[quoted]=row[quoted]
            before=amount if not state else amount*marks[state-1]
            expense=0.;legs=0
            blocked=state!=dest and any(v and not quoted[v-1] for v in (state,dest))
            if not blocked and state!=dest:
                if state:
                    debit=before*fee[state-1]
                    amount=before-debit
                    expense+=debit;legs+=1
                if dest:
                    gross=amount/(1+fee[dest-1])
                    expense+=gross*fee[dest-1]
                    amount=gross/row[dest-1];legs+=1
                state=dest
            worth=amount if not state else amount*marks[state-1]
            if (not math.isfinite(worth) or not math.isfinite(amount) or min(worth,amount)<=0
                    or not math.isclose(before,worth+expense,rel_tol=1e-11,abs_tol=0)):
                raise ArithmeticError('invalid ledger balance')
            peak=max(peak,worth)
            history.append((state,amount,before,worth,expense,int(blocked),legs,1-worth/peak))
    a=np.asarray(history)
    return dict(ledger=a,marked=float(a[-1,3]),final_cash=float(amount) if not state else None,
                fees=math.fsum(a[:,4]),blocked=int(a[:,5].sum()),legs=int(a[:,6].sum()),
                max_drawdown=float(a[:,7].max()))
