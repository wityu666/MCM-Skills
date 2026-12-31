"""Stress scenario for a common, persistent trend on a matched annual panel.

A panel with unrelated levels but comparable *changes* first needs per-unit
centering against the available prefix. Undo any station offsets before scoring.
The decay time and point cap are design choices. Never fit them on future targets.
"""

import numpy as np

if __package__:
    from .panel_reversion import panel_reversion
else:
    from panel_reversion import panel_reversion


def _fit(x):
    """Median pair slope, median endpoint intercept and robust residual scale."""
    n = x.shape[1]
    left, right = np.triu_indices(n, 1)
    slopes = (x[:, right] - x[:, left]) / (right - left)
    slope = np.median(slopes, axis=1)
    y = x - slope[:, None] * (np.arange(n) + 1 - n)
    intercept = np.median(y, axis=1)
    noise = 1.4826 * np.median(abs(y - intercept[:, None]), axis=1)
    return slope, intercept, noise


def _stability(x):
    n = x.shape[1]
    q = n // 2
    b, a, noise = _fit(x)
    early = _fit(x[:, :q])[0]
    late = _fit(x[:, -q:])[0]
    # A single level jump is not evidence of continuing slope.
    aligned = (b * early > 0) & (b * late > 0)
    signal = n * abs(b)
    total = signal + 2 * noise
    ratio = np.divide(signal, total, out=np.zeros_like(b), where=total > 0)
    return a, b, aligned * ratio


def coherent_trend(history, horizon, *, bounds, delay=0, point_limit=None):
    """Return a candidate and its unmodified reversion reference.

    Units form rows with 10 to 256 complete released observations each.
    Fit a damped common slope only where each series and the panel agree
    across disjoint halves and a strict majority moves in that direction.
    The caller is responsible for unit definitions, calendar and sample.
    point_limit bounds added absolute loss relative to the LAST observation.
    It cannot certify future accuracy or remove uncertainty about a break.
    """
    shape = np.shape(history)
    if len(shape) != 2 or not 10 <= shape[1] <= 256:
        raise ValueError("Use a short, rectangular, comparable annual prefix")
    base = panel_reversion(history, horizon, bounds=bounds, delay=delay, point_limit=point_limit)
    x = np.asarray(history, dtype=float)
    lo, hi = map(float, bounds)
    last = x[:, [-1]]
    offset = x.min()
    width = float(x.max() - offset) or 1.0
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        try:
            z = (x - offset) / width
            a, b, signal = _stability(z)
            _, common, support = _stability(np.median(z - z.mean(1, keepdims=True), 0, keepdims=True))
            share = float(np.mean(b * common > 0))
            weight = signal * (b * common > 0) * support * max(0.0, 2 * share - 1)
            # Robust slopes may be numerically nonzero at a constant level.
            weight[abs(b) <= 32 * np.finfo(float).eps] = 0.0
            if abs(common[0]) <= 32 * np.finfo(float).eps:
                weight[:] = 0.0
            steps = base["steps"].astype(float)
            elapsed = -10.0 * np.expm1(-steps / 10.0)
            trend = offset + width * (a[:, None] + common[0] * elapsed)
            prior = base["path"]
            # Combine in the original unit, then apply BOTH external limits.
            raw = prior + weight[:, None] * (trend - prior)
            path = np.clip(raw, lo, hi)
            if point_limit is not None:
                path = last + np.clip(path - last, -float(point_limit), float(point_limit))
                path = np.clip(path, lo, hi)
            delta = abs(path - last)
            if not np.isfinite(path).all() or not np.isfinite(delta).all():
                raise ValueError("Nonfinite candidate. Rescale inputs")
            return dict(
                status="SCENARIO",
                path=path,
                reference=base,
                common_slope=float(width * common[0]),
                individual_slope=b * width,
                direction_share=share,
                weight=weight,
                damping_years=10.0,
                delay=base["delay"],
                steps=base["steps"].copy(),
                point_bound=delta.max(axis=1),
                mae_penalty_bound=delta.mean(axis=1),
                terminal_penalty_bound=delta[:, -1],
                modified=(raw != path),
                point_limit=point_limit,
            )
        except (OverflowError, FloatingPointError) as exc:
            raise ValueError("Unsafe numerical scale. Change the unit") from exc
