"""Finite 2-stage, fully observed recourse. Exact rational calculations for reported inputs."""
from fractions import Fraction
from math import isfinite
from numbers import Real


def _value(v):
    if isinstance(v,bool) or not isinstance(v,Real) or not isfinite(v):
        raise ValueError('Use finite utilities or None for explicitly forbidden moves')
    return Fraction(str(v))


def recourse_menu(payoffs, *, probabilities=None):
    """payoffs[plan][state][recovery] includes the first-stage cost exactly once.

    All states remain hard feasibility tests, even when probability is zero.
    An empty action set means infeasible and cannot be silently assigned payoff zero.
    A plan may have a different set of post-state actions in each state.
    """
    best=[]
    recourse=[]
    n=None
    for plan in payoffs:
        row=[];actions=[]
        for options in plan:
            if not isinstance(options,(tuple,list)):
                raise ValueError('Provide a list of feasible moves for each state')
            vals=[_value(v) if v is not None else None for v in options]
            hi=max((v for v in vals if v is not None),default=None)
            row.append(hi)
            actions.append([i for i,v in enumerate(vals)if hi is not None and v==hi])
        if not row or (n is not None and n!=len(row)):
            raise ValueError('All plans need the same ordered states')
        n=len(row)
        best.append(row);recourse.append(actions)
    if not best:
        raise ValueError('Need a nonempty plan menu')
    oracle=[max((v for v in col if v is not None),default=None)for col in zip(*best)]
    if any(v is None for v in oracle):
        raise ValueError('An entire state is infeasible, review the requirements')
    regret=[[None if v is None else b-v for b,v in zip(oracle,row)]for row in best]
    eligible=[i for i,row in enumerate(best)if None not in row]
    worst=[max(row)if None not in row else None for row in regret]
    strict=min((worst[i]for i in eligible),default=None)
    choices=[i for i in eligible if worst[i]==strict]
    mean=expected=evpi=expected_choices=None
    if probabilities is not None:
        p=list(map(_value,probabilities))
        mass=sum(p)
        if len(p)!=n or min(p)<0 or abs(mass-1)>Fraction(1,10**10):
            raise ValueError('Use a defined probability mass on every state')
        def average(row):return sum(w*v for w,v in zip(p,row))/mass
        mean=[average(row) if None not in row else None for row in best]
        expected=max((mean[i]for i in eligible),default=None)
        expected_choices=[i for i in eligible if mean[i]==expected]
        evpi=average(oracle)-expected if eligible else None
    return dict(status='FEASIBLE' if eligible else 'NO_COMMON_PLAN',eligible=eligible,
                best_by_state=best,recovery_choices=recourse,clairvoyant=oracle,
                regrets=regret,worst_regret=worst,minimax_choices=choices,expected=mean,
                expected_choices=expected_choices,value=expected,evpi=evpi)
