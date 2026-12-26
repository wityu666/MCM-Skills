"""Compare fixed candidates with a realization-specific complete-information bound."""
import numpy as np


def stress_menu(cost, margins, *, scales=None, budget=None):
    """cost[choice], margins[scenario, choice, constraint] positive inside.

    Scales are fixed, positive, meaningful units for each constraint. They
    affect margin comparisons but must never change the feasibility mask.
    Cost is a single, scenario-invariant resource. Ties are all retained.
    """
    def array(x,ndim):
        a=np.asarray(x)
        if a.ndim!=ndim or not a.size or a.dtype.kind not in 'iuf' or not np.isfinite(a).all():
            raise ValueError('Expected finite real values with the requested dimensions')
        return a.astype(float)
    c=array(cost,1)
    m=array(margins,3)
    if len(c)!=m.shape[1] or np.any(c<0):
        raise ValueError('Use one nonnegative cost per fixed candidate')
    if scales is None:
        scale=np.ones(m.shape[2])
    else:
        scale=array(scales,1)
        if m.shape[2]!=len(scale) or np.any(scale<=0):
            raise ValueError('Require one positive scale per constraint')
    if budget is None:
        allowed=np.ones(len(c),dtype=bool)
    else:
        limit=array(budget,0)
        if limit<0:
            raise ValueError('Budget must be nonnegative')
        allowed=c<=limit
    with np.errstate(over='raise',invalid='raise',under='raise'):
        try:
            slack=(m/scale).min(axis=2)
        except FloatingPointError as exc:
            raise ValueError('Rescale quantities before comparison') from exc
    ok=np.all(m>=0,axis=2) & allowed[None,:]
    fixed=ok.all(axis=0)
    worst=slack.min(axis=0)
    minimum=np.min(c[fixed]) if fixed.any() else None
    safest=np.max(worst[fixed]) if fixed.any() else None
    return dict(feasible=fixed,passed=ok.sum(axis=0),worst_slack=worst,
                worst_scenario=slack.argmin(axis=0),
                min_cost_rows=np.flatnonzero(fixed & (c==minimum)) if minimum is not None else np.array([],int),
                max_slack_rows=np.flatnonzero(fixed & (worst==safest)) if safest is not None else np.array([],int),
                min_cost=float(minimum) if minimum is not None else None,
                scenario_bounds=[float(c[mask].min()) if mask.any() else None for mask in ok])
