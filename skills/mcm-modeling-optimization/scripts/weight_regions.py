"""Exact support intervals of a finite two-criterion menu.

Input columns are already meaningful commensurate utility scores to maximize.
The arithmetic is exact for *reported decimal inputs*, not physical measurements.
"""
from fractions import Fraction
from decimal import Decimal,InvalidOperation
from numbers import Real


def _value(z):
    if isinstance(z,bool) or not isinstance(z,(Real,str,Decimal)):
        raise ValueError("expected a decimal score")
    if isinstance(z,Fraction):
        return z
    try:
        x=Decimal(str(z))
    except (ValueError,InvalidOperation) as e:
        raise ValueError("expected a finite decimal") from e
    if not x.is_finite() or abs(x.as_tuple().exponent)>256 or len(x.as_tuple().digits)>256:
        raise ValueError("score must be finite and of manageable precision")
    return Fraction(x)


def weight_regions(points):
    """For each row solve p*x+(1-p)*y >= score(other) for every competitor.

    Endpoints are inclusive. Nondominated points can be unsupported, and a
    dominated point can tie only when one objective receives zero weight.
    """
    items=[]
    for row in points:
        if isinstance(row,(str,dict,bytes)):
            raise ValueError('each row must contain two scores')
        try:
            x,y=row
        except (TypeError,ValueError) as e:
            raise ValueError('each row must contain two scores') from e
        items.append((_value(x),_value(y)))
    if not items:
        raise ValueError('no feasible alternatives')
    out=[]
    for i,(x,y) in enumerate(items):
        lo,hi=Fraction(0),Fraction(1)
        worse=[]; impossible=False
        for j,(a,b) in enumerate(items):
            if a>=x and b>=y and (a>x or b>y):
                worse.append(j)
            m=(x-a)-(y-b)
            d=b-y
            if m>0:lo=max(lo,d/m)
            elif m<0:hi=min(hi,d/m)
            elif d>0:impossible=True
        supported=not impossible and lo<=hi
        out.append(dict(index=i,pareto=not worse,dominated_by=worse,
                        interval=(lo,hi) if supported else None))
    return out


def minimax_regret(utilities):
    """Finite scenarios by alternative. A None cell is infeasible, not unknown.

    A scenario with no feasible option is an error. With no jointly feasible
    decision the shortlist is empty. No scenario probabilities are assumed.
    """
    rows=[]
    for raw in utilities:
        if isinstance(raw,(bytes,str,dict)):
            raise ValueError('expected rows')
        r=[None if x is None else _value(x) for x in raw]
        if (rows and len(r)!=len(rows[0])) or all(v is None for v in r):
            raise ValueError('ragged or no feasible option in a scenario')
        rows.append(r)
    if not rows:raise ValueError('empty scenario menu')
    bounds=[max(x for x in r if x is not None) for r in rows]
    worst=[];active=[]
    for col in zip(*rows):
        if any(x is None for x in col):
            worst.append(None);active.append([]);continue
        regrets=[hi-val for hi,val in zip(bounds,col)]
        w=max(regrets);worst.append(w);active.append([i for i,r in enumerate(regrets) if r==w])
    best=min((w for w in worst if w is not None),default=None)
    return dict(scenario_best=bounds,worst_regret=worst,binding_scenarios=active,
                choices=[i for i,w in enumerate(worst)if best is not None and w==best])
