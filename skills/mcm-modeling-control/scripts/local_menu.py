"""One-step action selection with an explicit separability assumption.

All rows are decision epochs. Columns correspond to predeclared actions.
Use only values available when the decision is due. The mask represents
hard local constraints, never the observed success of a future action.
"""
import numpy as np


def local_menu(reward, allowed, separable, available=None):
    """Maximize each row over its admissible actions. Return 1-based indices.

    Inputs must already give the complete objective for each local choice.
    No shared budgets, state effects, information gains or switch costs.
    If available is given, it is the latest input timestamp in integer ticks
    for each row (decision ticks 1..T). A caller cannot establish actual
    data provenance by setting this field. Infeasible rows are preserved as
    choice 0 with value NaN. An explicit fallback is a normal eligible column.
    Ties are exact in float64. The first declared action wins an exact tie.
    """
    if not isinstance(separable, (bool, np.bool_)) or not separable:
        raise ValueError('Confirm independent feasible sets and additive rewards.')
    score = np.asarray(reward)
    mask = np.asarray(allowed)
    if score.ndim != 2 or not score.size or score.dtype.kind not in 'iuf':
        raise ValueError('Use a nonempty real reward matrix.')
    if score.dtype.kind in 'iu' and ((score > 2**53).any() or (score < -(2**53)).any()):
        raise ValueError('Rescale integer rewards to preserve the ordering.')
    if score.dtype.kind == 'f' and score.dtype.itemsize > 8:
        raise ValueError('Convert to float64 after checking ties.')
    if mask.dtype.kind != 'b' or mask.shape != score.shape:
        raise ValueError('Use a logical eligibility matrix of the same size.')
    score = score.astype(np.float64, copy=False)
    if not np.isfinite(score[mask]).all() or np.isinf(score).any():
        raise ValueError('Finite rewards required. Only masked cells may be NaN.')
    n = score.shape[0]
    if available is not None:
        stamp = np.asarray(available)
        if (stamp.dtype.kind not in 'iuf' or stamp.shape != (n,)
                or not np.isfinite(stamp).all() or (stamp != np.floor(stamp)).any()
                or ((stamp < 0) | (stamp > np.arange(1, n + 1))).any()):
            raise ValueError('Input availability must be an integer from 0 to the decision tick.')
    legal = np.where(mask, score, -np.inf)
    value = legal.max(axis=1)
    winner = mask & (score == value[:, None])
    count = winner.sum(axis=1)
    choice = np.where(count > 0, winner.argmax(axis=1) + 1, 0)
    value[count == 0] = np.nan
    return dict(choice=choice, value=value, ties=count, feasible=mask.sum(axis=1))
