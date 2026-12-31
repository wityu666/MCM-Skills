"""Predeclare all mandatory reference paths and require every comparison to pass."""

from collections.abc import Mapping, Set
from numbers import Integral

if __package__:
    from .path_decision import path_decision
else:
    from path_decision import path_decision


def _ordered(sequence):
    if isinstance(sequence, (str, bytes, Mapping, Set)):
        raise ValueError("Supply an ordered collection")
    try:
        return tuple(sequence)
    except TypeError as exc:
        raise ValueError("Expected an ordered collection") from exc


def _name(value):
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError("Use a named method or stable series identifier")
    return value


def _roster(values):
    expected = []
    for item in _ordered(values):
        if (
            not isinstance(item, (list, tuple))
            or len(item) != 2
            or isinstance(item[1], bool)
            or not isinstance(item[1], Integral)
            or abs(item[1]) >= 2**53
        ):
            raise ValueError("Expected pairs of unit identifier and integer prediction origin")
        expected.append((_name(item[0]), int(item[1])))
    if len(set(expected)) != len(expected):
        raise ValueError("Duplicate keys in declared roster")
    return expected


def challenge_paths(
    records,
    *,
    candidate,
    references,
    expected_keys,
    horizon,
    locked_at,
    minimum=3,
    panel=True,
    tolerance=0.0
):
    """Require agreement against ALL named references on one validation roster.

    The first reference is the prespecified fallback. An absence must never
    win a comparison. Missing rows retain the fallback with a reason.
    Malformed evidence, e.g. an unexpected unit, nonfinite paths or leaked
    labels, raises an exception. Masks cannot be tuned after looking at errors.
    Keep each outcome and unit of measurement separate. This is a validation
    decision, not an estimate of the chosen policy's out-of-sample error.
    """
    refs = tuple(_name(k) for k in _ordered(references))
    names = (*refs, _name(candidate))
    if len(refs) < 2 or len(names) != len(set(names)):
        raise ValueError("Supply at least two distinct references and a separate challenger")
    declared = _roster(expected_keys)
    permitted = set(declared)
    fields = {"unit", "region", "origin", "available", "released", "actual", "forecasts"}
    data = []
    seen = set()
    missing = {name: 0 for name in names}
    for r in records:
        if (
            not isinstance(r, Mapping)
            or r.keys() != fields
            or not isinstance(r["forecasts"], Mapping)
        ):
            raise ValueError("Use the complete path record schema")
        key = _roster([(r["unit"], r["origin"])])[0]
        if key not in permitted or key in seen:
            raise ValueError("Unexpected or duplicate validation record")
        seen.add(key)
        forecasts = r["forecasts"]
        if not set(forecasts).issubset(names):
            raise ValueError("Unexpected forecasting method")
        paths = {}
        for name in names:
            if name not in forecasts:
                missing[name] += 1
            else:
                paths[name] = _ordered(forecasts[name])
        shared = {k: r[k] for k in fields - {"forecasts", "actual"}}
        data.append((dict(shared, actual=_ordered(r["actual"])), paths))
    unavailable = [k for k in declared if k not in seen]
    checks = {}
    gaps = []
    if not declared:
        gaps.append("NO_VALIDATION_KEYS")
    if unavailable:
        gaps.append("MISSING_RECORDS")
    if any(missing.values()):
        gaps.append("MISSING_PATHS")
    settings = dict(
        horizon=horizon, locked_at=locked_at, minimum=minimum, panel=panel, tolerance=tolerance
    )
    if gaps:
        # Reject malformed or leaked records even in an incomplete run.
        # Validate available paths individually, with no fabricated score.
        for name in (*names, None):
            subset = [
                dict(
                    r,
                    baseline=p[name] if name else r["actual"],
                    candidate=p[name] if name else r["actual"],
                )
                for r, p in data
                if name is None or name in p
            ]
            path_decision(subset, **settings)
    else:
        for name in refs:
            pairs = [dict(r, baseline=p[name], candidate=p[candidate]) for r, p in data]
            checks[name] = path_decision(pairs, expected_keys=declared, **settings)
    blocked = [name for name in refs if name in checks and checks[name]["choice"] != "CANDIDATE"]
    passed = not gaps and not blocked
    return dict(
        candidate=candidate,
        references=list(refs),
        fallback=refs[0],
        choice=candidate if passed else refs[0],
        status="UNSCORED" if gaps else "PASS" if passed else "RETAIN",
        missing_records=unavailable,
        missing_paths=missing,
        reasons=gaps,
        failed_against=blocked,
        comparisons=checks,
        expected=len(declared),
        observed=len(data),
        **settings
    )
