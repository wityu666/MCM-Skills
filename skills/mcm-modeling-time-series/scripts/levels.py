"""Additional level-drift diagnostic for chronological, nonnegative hourly counts."""

from math import fsum, isfinite
from statistics import median, fmean
from numbers import Real

if __package__:
    from .commuter import commuter_path
else:
    from commuter import commuter_path


def change_path(history, start_weekday, *, relative_budget=0.50):
    """48 hours starting at midnight, with a second bound against the old forecast.

    Compare each of the last seven days to its three weekday peers, hour by
    hour on the same support. Use only the prefix, not today's incomplete
    vector. A missing calendar slot must appear as None. The default cap
    is on *mean displacement* from commuter_path, in units of its mean.
    The first target weekday is a declared integer, Monday=0.
    """
    if (isinstance(relative_budget, bool) or not isinstance(relative_budget, Real)
            or not isfinite(relative_budget) or relative_budget < 0):
        raise ValueError("Supply a finite nonnegative displacement budget")
    if isinstance(history, (str, bytes, dict, set, frozenset)):
        raise ValueError("Pass ordered counts with missing time slots preserved")
    try:
        history = list(history)
    except TypeError as exc:
        raise ValueError("Expected hourly counts") from exc
    base = commuter_path(history, start_weekday)
    x = history[-672:]
    ratios, counts = [], []
    for j in range(7):
        recent, past = [], []
        for hour in range(24):
            i = 24 * j + hour
            last = x[i + 504]
            peers = [x[i + k * 168] for k in range(3) if x[i + k * 168] is not None]
            if last is not None and len(peers) >= 2:
                recent.append(float(last))
                past.append(float(median(peers)))
        counts.append(len(recent))
        ratio = None
        if len(past) >= 18 and fsum(past) > 0:
            ratio = min(2.5, max(0.05, fsum(recent) / fsum(past)))
        ratios.append(ratio)
    observed = [z for z in ratios if z is not None]
    shift = median(observed) if len(observed) >= 4 else 1.0
    # A sustained change requires at least five days on the same side.
    down = sum(z <= 0.75 for z in observed)
    up = sum(z >= 1.25 for z in observed)
    strong = max(up, down) >= 5
    step = 0.8 if strong else 0.5
    factor = 1 + step * (shift - 1)
    factor = max(1 - relative_budget, min(1 + relative_budget, factor))
    path = [v * factor for v in base["path"]]
    bound = fmean(abs(a - b) for a, b in zip(path, base["path"]))
    cap = relative_budget * fmean(base["path"])
    if not all(isfinite(z) for z in [*path, cap, bound]):
        raise ValueError("Rescale the input counts")
    return dict(status="CANDIDATE" if len(observed) >= 4 else "LIMITED_SUPPORT",
                origin=base["origin"], start_weekday=base["start_weekday"],
                reference=base["reference"], base_path=base["path"], path=path,
                matched_hours=counts, ratios=ratios, days_used=len(observed),
                sustained=strong, shift=shift, factor=factor,
                mae_penalty_bound=bound, mae_penalty_limit=cap)
