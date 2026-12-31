"""A capped annual panel scenario relative to an already issued reference.

A matching reference path is mandatory. No realized outcomes enter here.
Changing the reference, roster or horizon can change the result. Use the
verification module to check a complete validation calendar before adoption.
"""

from numbers import Real
import numpy as np

if __package__:
    from .panel_reversion import _array
    from .panel_scenarios import panel_scenarios
else:
    from panel_reversion import _array
    from panel_scenarios import panel_scenarios


def bounded_panel(
    history,
    reference,
    *,
    bounds,
    delay=0,
    memory=50,
    weight=0.6,
    change_limit=2.0,
    absolute_limit=None
):
    """Shrink one scenario toward the reference and cap deviations per unit.

    history: one complete already-released row per peer, oldest year first.
    reference: same units, *same row order*, steps delay+1 through delay+h
    after each row's last observation. Reconcile IDs and clocks upstream.
    weight, memory and caps are fixed choices, not estimated probabilities.
    change_limit counts mean absolute one-year changes. absolute_limit, if
    supplied, caps that budget in the original unit. The budget controls
    extra absolute error against the reference, never future absolute error.
    """
    x = _array(history, 2)
    r = _array(reference, 2)
    if len(x) != len(r):
        raise ValueError("Align units before mixing matched paths")
    for v in (change_limit, weight) + (() if absolute_limit is None else (absolute_limit,)):
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, Real) or not np.isfinite(v) or v < 0:
            raise ValueError("Declare nonnegative finite weights and limits")
    if weight > 1 or np.any(r < np.min(_array(bounds, 1))) or np.any(r > np.max(_array(bounds, 1))):
        raise ValueError("Weight must be at most one and all forecasts within range")
    proposed = panel_scenarios(history, r.shape[1], bounds=bounds, delay=delay, memory=memory)
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        try:
            scale = np.mean(abs(np.diff(x, axis=1)), axis=1)
            budget = scale * float(change_limit)
            if absolute_limit is not None:
                budget = np.minimum(budget, float(absolute_limit))
            step = float(weight) * (proposed["path"] - r)
            delta = np.clip(step, -budget[:, None], budget[:, None])
            path = np.clip(r + delta, *bounds)
            gap = abs(path - r)
            if not all(np.isfinite(v).all() for v in (scale, budget, step, path, gap)):
                raise ValueError("Rescale large observations")
            return dict(
                status="SCENARIO",
                path=path,
                reference=r.copy(),
                proposal=proposed["path"].copy(),
                steps=proposed["steps"],
                delay=proposed["delay"],
                weight=float(weight),
                change_limit=float(change_limit),
                absolute_limit=absolute_limit,
                memory=memory,
                scale=scale,
                budget=budget,
                capped=abs(step) > budget[:, None],
                point_bound=gap.max(1),
                mae_penalty_bound=gap.mean(1),
                tail_penalty_bound=gap[:, -5:].mean(1),
                terminal_penalty_bound=gap[:, -1],
            )
        except (FloatingPointError, OverflowError) as exc:
            raise ValueError("Rescale before computing the adjustment") from exc
