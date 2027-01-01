"""A bounded alternative for 25 released annual observations per unit.

Confirm direction across units, blocks and increments before extrapolation.
Damp the estimated slope with an existing local trend and keep a bounded
distance from a prespecified reference. No truth argument or method switch.
"""
import numpy as np
if __package__:
    from .panel_trend import _plain
    from .panel_reversion import _tick
    from .stable_paths import annual_path
else:
    from panel_trend import _plain
    from panel_reversion import _tick
    from stable_paths import annual_path


def _measure(gap):
    return np.column_stack((gap.max(1), gap.mean(1), gap[:, -5:].mean(1), gap[:, -1]))


def trend_check(history, reference, *, bounds, delay=0, caps=(7., 7., 7., 7.)):
    """Return a conditional scenario. Keep release checks and validation separate.

    Each row is one unit. Columns of reference target delay+1..delay+h
    after the last released annual value. No unit may be selected on the
    basis of future availability. caps = maximum, mean, last-five mean
    and final displacement as multiples of each row's mean absolute change.
    They constrain extra absolute loss, not forecast error. The defaults
    are exploratory, never empirical risk tolerances or coverage levels.
    """
    x, ref, box, caps = _plain(history, 2), _plain(reference, 2), _plain(bounds, 1), _plain(caps, 1)
    n, h = ref.shape
    delay = _tick(delay)
    if (x.shape != (n, 25) or n < 2 or h < 1 or delay < 0 or h+delay >= 2**52
            or len(caps) != 4 or caps.min() < 0 or caps.max() > 100
            or len(box) != 2 or not box[0] < box[1]
            or min(x.min(), ref.min()) < box[0] or max(x.max(), ref.max()) > box[1]):
        raise ValueError("Check the 25-year panel, reference, limits and release lag")
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        try:
            if not np.isfinite(box[1] - box[0]):
                raise ValueError("Rescale the allowed range")
            return _issue(x, ref, box, caps, delay)
        except (FloatingPointError, OverflowError) as exc:
            raise ValueError("Rescale this panel before extrapolating") from exc


def _issue(x, ref, box, caps, delay):
    n, h = ref.shape
    clip = lambda z: np.clip(z, 0., 1.)
    t = delay + np.arange(1, h+1)
    # Normalize each series independently for tests of direction. Avoid
    # cancellation across panels whose absolute measurement origins vary.
    last = x[:, [-1]]
    span = np.ptp(x, axis=1)
    y = (x-last) / np.where(span > 0., span, 1.)[:, None]
    delta = np.diff(y, axis=1)
    direction = lambda d: np.where(abs(d) <= 64*np.finfo(float).eps, 0., np.sign(d))
    early, mid, late = [np.median(a, axis=1) for a in (y[:, :8], y[:, 8:17], y[:, 17:])]
    signed = direction(late-early)
    persistence = np.mean(direction(mid-early)*direction(late-mid) > 0.)
    agreement = abs(signed.mean())
    increments = (direction(delta)*signed[:, None]).mean()
    participation = clip((direction(delta) != 0).mean(1)*2.)
    ticks = np.arange(-12., 13.)
    slope = (y @ ticks) / (ticks @ ticks)
    same = (direction(late-mid) == direction(slope))
    support = (clip((persistence-.42)/.48)*clip((agreement-.26)/.57)*clip((n-3)/15.)
               * (.25+.75*clip((increments-.025)/.275))*participation*(.5+.5*same))
    total = abs(delta).sum(1)
    ratio = np.divide(abs(y[:, 0]), total, out=np.zeros(n), where=total>0.)
    level = (1.-support)*clip((.80-persistence)/.32)*(1.-clip(np.median(ratio)/.40))
    line = np.clip(last+(slope*span)[:, None]*t, *box)
    damped = np.asarray([annual_path(r, h+delay, bounds=box.tolist())["path"][delay:] for r in x])
    trend = .5*line+.5*damped
    center = np.clip(last+(span*y.mean(1))[:, None], *box)
    proposal = np.clip(ref + clip(t/18.)*(
        .35*support[:, None]*(trend-ref)+.25*level[:, None]*(center-ref)
    ), *box)
    scale = abs(np.diff(x, axis=1)).mean(1)
    budgets = scale[:, None]*caps[None, :]
    gap = _measure(abs(proposal-ref))
    # Every loss difference is bounded by the displacement, by the
    # triangle inequality. One coefficient for every lead in a row.
    part = np.divide(budgets, gap, out=np.ones_like(gap), where=gap>budgets).min(1)
    part[scale == 0.] = 0.
    path = np.clip(ref+part[:, None]*(proposal-ref), *box)
    for i in np.flatnonzero((_measure(abs(path-ref)) > budgets).any(1)):
        lo, hi = 0., part[i]
        path[i] = ref[i]
        for _ in range(64):
            trial = lo+(hi-lo)*.5
            if trial in (lo, hi):
                break
            v = np.clip(ref[i]+trial*(proposal[i]-ref[i]), *box)
            if (_measure(abs(v-ref[i])[None, :])[0] <= budgets[i]).all():
                path[i], lo = v, trial
            else:
                hi = trial
        part[i] = lo
    limits = _measure(abs(path-ref))
    if ((limits > budgets).any()
            or not all(np.isfinite(a).all() for a in (proposal, path, scale, budgets, part, limits))):
        raise ValueError("No representable scenario under these limits")
    return dict(status="SCENARIO", path=path, proposal=proposal, reference=ref.copy(),
                steps=t, delay=delay, agreement=float(agreement), persistence=float(persistence),
                increments=float(increments), trend_support=support, level_support=level,
                scale=scale, allowance=budgets, fraction=part, bound=limits,
                metrics=("maximum", "path", "last_block", "endpoint"))
