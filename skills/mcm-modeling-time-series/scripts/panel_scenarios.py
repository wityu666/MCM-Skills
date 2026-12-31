"""A same-unit annual scenario menu. The analyst still selects the incumbent.

The input is a complete, already visible, rectangular panel. Supply the exact
published vintage. This is a sensitivity calculation with fixed tuning, not a
selector trained on the evaluation horizon. Time runs across columns.
"""

import numpy as np

if __package__:
    from .coherent_trend import _fit
    from .panel_reversion import panel_reversion, issue_panel
else:
    from coherent_trend import _fit
    from panel_reversion import panel_reversion, issue_panel


def _ratio(x, y):
    return np.divide(x, y, out=np.zeros_like(x, dtype=float), where=y > 0)


def _path(x, base, damping):
    # Different origin years and physical datums must be separated upstream.
    n, m = x.shape
    eps = 32 * np.finfo(float).eps
    z = x - x.mean(axis=1, keepdims=True)
    center = np.median(z, axis=0, keepdims=True)
    common = _fit(center)[0][0]
    b, a, noise = _fit(x)
    b[abs(b) <= eps] = 0.0
    if abs(common) <= eps:
        common = 0.0
    q = m // 3
    early = np.median(x[:, :q], axis=1)
    middle = np.median(x[:, q:-q], axis=1)
    late = np.median(x[:, -q:], axis=1)
    sustained = ((middle - early) * b > 0) & ((late - middle) * b > 0)
    aligned = b * common > 0
    rise = abs(b) * (m - 1)
    clarity = _ratio(rise, rise + 2 * noise)
    support = _ratio(rise, rise + noise)
    shared = float(np.mean(aligned * clarity))
    fraction = float(np.mean(aligned & sustained))
    # Large trend weights require broad agreement and at least 16 rows.
    clip = lambda s: np.clip(s, 0.0, 1.0)
    scale = clip((shared - .6) / .12) * min(1., n / 16.) * clip((fraction - .65) / .25)
    rho = clip(_ratio((z[:, :-1] * z[:, 1:]).sum(1), (z[:, :-1]**2).sum(1)))
    flat_steps = (np.diff(x, axis=1) == 0).mean(1)
    continuous = clip(1 - 2 * flat_steps)
    persistence = clip((rho - .6) / .3)
    here = persistence * x[:, -1] + (1 - persistence) * x[:, -5:].mean(1)
    shrink = .75 * continuous * (.7 + .3 * clip((.96 - rho) / .2))
    pull = here[:, None] + shrink[:, None] * (base - here[:, None])
    weak = .25 * support * continuous * (1 - persistence) * sustained
    weight = np.maximum(weak, scale * np.where(aligned & sustained, support, .25 * aligned))
    idx = np.arange(m) - .5 * (m - 1)
    gradient = (x * idx).sum(1) / (idx @ idx)
    end = x.mean(1) + gradient * .5 * (m - 1)
    straight = (.5 * (a + end))[:, None] + (.5 * (b + gradient))[:, None] * damping
    return pull + weight[:, None] * (straight - pull), dict(
        persistence=rho, flat_fraction=flat_steps, shared_signal=shared,
        sustained_fraction=fraction, pooling_weight=shrink, trend_weight=weight,
        common_weight=float(scale), median_slope=b, linear_slope=gradient,
    )


def panel_scenarios(history, horizon, *, bounds, delay=0, point_limit=None, memory=50):
    """Keep simple baselines alongside an adaptive, unscored annual scenario.

    Use 15 or 50 years of damping, fixed before backtesting. Coefficients are
    design constants, not calibrated probability thresholds. The cap applies
    to the proposed trajectory only. Raw benchmarks are not changed by it.
    For discontinuous definitions, missing periods or incomparable units,
    first split or decline the projection. No past survival test can condition
    on future completeness. Complexity in prefix length is quadratic.
    """
    if type(memory) is not int or memory not in (15, 50):
        raise ValueError("Predeclare 15 or 50 years of trend memory")
    shape = np.shape(history)
    if len(shape) != 2 or not 10 <= shape[1] <= 256:
        raise ValueError("Use 10 to 256 annual slots in a rectangular panel")
    prior = panel_reversion(history, horizon, bounds=bounds, delay=delay, point_limit=point_limit)
    y = np.asarray(history, dtype=float)
    lo, hi = map(float, bounds)
    last = y[:, [-1]]
    base = y.min()
    width = float(y.max() - base) or 1.0
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        try:
            x = (y - base) / width
            steps = prior["steps"].astype(float)
            horizon = prior["horizon"]
            damping = -memory * np.expm1(-steps / memory)
            norm, note = _path(x, (prior["path"] - base) / width, damping)
            raw = base + width * norm
            path = np.clip(raw, lo, hi)
            if point_limit is not None:
                path = last + np.clip(path - last, -float(point_limit), float(point_limit))
            path = np.clip(path, lo, hi)
            frozen = (y == last).all(axis=1)
            path[frozen] = last[frozen]
            delta = abs(path - last)
            for label in ("median_slope", "linear_slope"):
                note[label] *= width
            if not np.isfinite(path).all() or not np.isfinite(delta).all():
                raise ValueError("Nonfinite candidate. Rescale inputs")
            menu = dict(last=np.repeat(last, horizon, axis=1), reversion=prior["path"])
            for label, w in (("recent", 5), ("prefix", x.shape[1])):
                val = np.clip(base + width * x[:, -w:].mean(1, keepdims=True), lo, hi)
                val[frozen] = last[frozen]
                menu[label] = np.repeat(val, horizon, axis=1)
            return dict(
                status="SCENARIO",
                path=path, baselines=menu, memory=memory,
                delay=prior["delay"], steps=prior["steps"].copy(),
                point_limit=point_limit, clipped=(raw < lo) | (raw > hi),
                point_bound=delta.max(axis=1), mae_penalty_bound=delta.mean(axis=1),
                tail_penalty_bound=delta[:, -5:].mean(axis=1),
                terminal_penalty_bound=delta[:, -1], **note,
            )
        except (OverflowError, FloatingPointError) as exc:
            raise ValueError("Unsafe numerical scale. Change the unit") from exc


def issue_scenarios(years, values, releases, ids, *, origin, horizon, length, bounds,
                    comparable_since, point_limit=None, memory=50):
    """Use the shared publication calendar and attach scenarios only to eligible units."""
    if type(memory) is not int or memory not in (15, 50):
        raise ValueError("Predeclare 15 or 50 years of trend memory")
    if any(isinstance(a, (str, bytes, dict, set, frozenset)) for a in (years, values, releases, ids)):
        raise ValueError("Use ordered panel inputs")
    yrs, mat, time, keys = map(list, (years, values, releases, ids))
    info = issue_panel(yrs, mat, time, keys, origin=origin, horizon=horizon,
                       length=length, bounds=bounds, comparable_since=comparable_since,
                       point_limit=point_limit)
    info["scenario"] = None
    if info["status"] == "ISSUED":
        first = yrs.index(info["history_start"])
        end = yrs.index(info["available_through"]) + 1
        include = set(info["eligible"])
        x = [row[first:end] for key, row in zip(keys, mat) if key in include]
        info["scenario"] = panel_scenarios(x, horizon, bounds=bounds, delay=info["delay"],
                                            point_limit=point_limit, memory=memory)
    return info
