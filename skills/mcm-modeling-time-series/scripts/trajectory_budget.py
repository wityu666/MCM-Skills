"""Issue one coherent mix under multiple path, tail and final loss budgets.

Every reference must be declared and computable before seeing any future value.
Only an interpolation of incumbent and proposal is authorized. This keeps any
common convex intertemporal constraints, provided both endpoints satisfy them.
There are no targets or fitted parameters in this function.
"""
from collections.abc import Mapping
from math import fsum, isfinite, ulp
from numbers import Real
from statistics import fmean

if __package__:
    from .path_limits import _vector
else:
    from path_limits import _vector

METRICS = ("path", "last_block", "endpoint", "maximum")


def _checked(x):
    """Reject masked arrays, unordered objects, logical flags and nested arrays."""
    if getattr(x, "mask", None) is not None:
        raise ValueError("Resolve masks and verify the aligned issue roster first")
    try:
        row = _vector(x)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Use a nonempty ordered row with finite real values") from exc
    return row


def _mean(row):
    largest = max(row)
    return largest * fmean(v / largest for v in row) if largest else 0.


def _summary(x, y):
    d = [abs(a - b) for a, b in zip(x, y)]
    return dict(path=_mean(d), last_block=_mean(d[-5:]), endpoint=d[-1], maximum=max(d))


def _metric_names(name):
    return isinstance(name, str) and name.strip() == name and name and name.isprintable()


def _path_at(a, b, t):
    if t == 0.:
        return list(a)
    if t == 1.:
        return list(b)
    # Compute from the nearer endpoint, then constrain the final rounding.
    return [
        min(max(u, v), max(min(u, v), u + (v - u) * t if t <= .5 else v + (u - v) * (1. - t)))
        for u, v in zip(a, b)
    ]


def _interval(a, b, r, metric, limit):
    """Invert a convex piecewise-linear function on [0,1]."""
    if metric == "endpoint":
        a, b, r = a[-1:], b[-1:], r[-1:]
    elif metric == "last_block":
        a, b, r = a[-5:], b[-5:], r[-5:]
    left, right = 0., 1.
    if metric in ("maximum", "endpoint"):
        for p, q, ref in zip(a, b, r):
            change = q - p
            d = ref - p
            if not change:
                if abs(d) > limit:
                    return None
                continue
            # Intersect with the image of [0,1] first. Only form an
            # endpoint when the bound is strictly inside this segment.
            start_bad = abs(d) > limit
            end_bad = abs(q - ref) > limit
            if start_bad and end_bad and ((p > ref) == (q > ref)):
                return None
            if start_bad:
                left = max(left, (abs(d) - limit) / abs(change))
            if end_bad:
                # Compute the allowed travel from the first endpoint.
                # The equivalent 1 - removed_fraction loses tiny budgets
                # when nearly all of a long extrapolation is prohibited.
                directed = d if change > 0 else -d
                right = min(right, (limit + directed) / abs(change))
        return (left, right) if left <= right + 8*ulp(1.) else None
    if a == r:
        gap = _mean([abs(u - v) for u, v in zip(b, r)])
        return (0., 1. if gap <= limit else limit / gap)
    # A weighted median minimizes sum |a + t(b-a) - r|. Clamp each
    # breakpoint to this segment and use normalized slopes as weights.
    changes = [abs(q - p) for p, q in zip(a, b)]
    largest = max(changes)
    if not largest:
        return (0., 1.) if _mean([abs(u - v) for u, v in zip(a, r)]) <= limit else None
    events = []
    for p, q, z, w in zip(a, b, r, changes):
        if not w:
            continue
        point = (min(max(p, q), max(min(p, q), z)) - p) / (q - p)
        events.append((point, w / largest))
    events.sort()
    half = .5 * fsum(v for _, v in events)
    total = 0.
    for pivot, w in events:
        total += w
        if total >= half:
            break

    def feasible(t):
        return _mean([abs(q - v) for q, v in zip(_path_at(a, b, t), r)]) <= limit

    if not feasible(pivot):
        return None

    def to_boundary(bad):
        if feasible(bad):
            return bad
        good = pivot
        for _ in range(64):
            t = .5 * (bad + good)
            if t == bad or t == good:
                break
            if feasible(t):
                good = t
            else:
                bad = t
        return good

    return to_boundary(0.), to_boundary(1.)


def trajectory_budget(incumbent, proposal, references, budgets, *, bounds):
    """Retain the largest feasible single fraction of the proposed change.

    references is a mapping from stable names to paths. budgets has the
    same keys. Each value is a nonempty mapping from any subset of METRICS
    to finite nonnegative limits in the original outcome units. The
    incumbent must be a named reference. A reference can have a tighter
    endpoint budget than the path-average budget. Tail means last min(5,h).
    A result marked INCOMPATIBLE applies only to this segment. Never treat
    an incompatible mix or an unresolved numeric boundary as a forecast.
    """
    a, b, box = map(_checked, (incumbent, proposal, bounds))
    if (len(box) != 2 or not box[0] < box[1] or not isfinite(box[1]-box[0])
            or not isinstance(references, Mapping) or not references
            or not all(map(_metric_names, references))
            or not isinstance(budgets, Mapping) or references.keys() != budgets.keys()):
        raise ValueError("Specify two finite limits, named aligned references and matching budgets")
    refs = {k: _checked(references[k]) for k in sorted(references)}
    if a not in refs.values() or any(len(x)!=len(a) or min(x)<box[0] or max(x)>box[1]
                                     for x in (a,b,*refs.values())):
        raise ValueError("Include the incumbent and align every lead in the same admissible range")
    pieces = []
    lo, hi = 0., 1.
    for k, reference in refs.items():
        limits = budgets[k]
        if not isinstance(limits, Mapping) or not limits or not set(limits).issubset(METRICS):
            raise ValueError("Declare one or more recognized metrics for each reference")
        for name in METRICS:
            if name not in limits:
                continue
            v = limits[name]
            try:
                valid = isinstance(v, Real) and not isinstance(v, bool) and isfinite(v) and v>=0
            except OverflowError:
                valid=False
            if not valid:
                raise ValueError("Budgets are finite nonnegative real values")
            cap=float(v)
            interval=_interval(a,b,reference,name,cap)
            pieces.append(dict(reference=k,metric=name,limit=cap,interval=interval))
            if interval is not None:
                lo=max(lo,interval[0])
                hi=min(hi,interval[1])
    info=dict(horizon=len(a),constraints=pieces,lower=lo,upper=hi,
              individually_impossible=[(c["reference"],c["metric"]) for c in pieces
                                       if c["interval"] is None])
    def failure(status):
        return dict(info,status=status,fraction=None,path=None,penalties=None)
    if info["individually_impossible"] or lo-hi > 8*ulp(1.):
        return failure("INCOMPATIBLE")
    if lo > hi:
        return failure("NUMERIC_BOUNDARY")
    # Search in *output* precision. A tiny change in a weight can leave
    # a large, rounded output unchanged for many consecutive weight ULPs.
    # Do not relax any limit when recomputing in the requested units.
    def check(t):
        path=_path_at(a,b,t)
        costs={k:_summary(path,r) for k,r in refs.items()}
        if all(costs[c["reference"]][c["metric"]] <= c["limit"] for c in pieces):
            return dict(info,status="SCENARIO",fraction=t,path=path,penalties=costs)
        return None
    full=check(hi)
    if full:
        return full
    # Start from a separately verified feasible point. A useful lower
    # bound can be strictly positive when a second reference is nearer
    # the new candidate. Zero is never assumed to be feasible.
    seed=check(lo+(hi-lo)*.5) or check(lo)
    if seed is None:
        return failure("NUMERIC_BOUNDARY")
    good,bad=seed["fraction"],hi
    for _ in range(80):
        test=good+(bad-good)*.5
        if test==good or test==bad:
            break
        result=check(test)
        if result:
            seed=result
            good=test
        else:
            bad=test
    return seed
