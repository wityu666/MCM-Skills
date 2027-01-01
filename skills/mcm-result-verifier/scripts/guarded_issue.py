"""Choose and return present forecasts from matured, roster-checked comparisons.

Pass a plan of past keys *before* removing absences. Give no truth for
current or pending forecasts. Do not backdate a late observation. The
caller must keep the target, clock, feature release rules, calibration and
model recipes fixed across all windows. Names alone cannot certify that.
"""
from collections.abc import Mapping

if __package__:
    from .path_challenge import challenge_paths, _ordered, _name
    from .path_decision import _tick, _path
else:
    from path_challenge import challenge_paths, _ordered, _name
    from path_decision import _tick, _path


def guarded_issue(records, *, plan, current, candidate, references, horizon,
                  origin, minimum=3, panel=True, tolerance=0.0):
    """One issue policy for one already defined panel and horizon.

    plan rows are (unit, region, past origin, last planned label release).
    A released late label is allowed at or after its planned availability,
    never later than this issue. Omit unobserved records, not plan entries.
    records use challenge_paths fields. current is an ordered collection
    of unit, region, available and forecasts mappings (one row per unit).
    The first reference is the fixed fallback. If any current forecast
    other than the fallback is absent, the whole panel retains the fallback.
    Wrong keys, leaked truth or a missing fallback are input errors.
    """
    when, h = _tick(origin), _tick(horizon)
    _tick(when+h)
    refs = tuple(map(_name, _ordered(references)))
    names = set(refs) | {_name(candidate)}
    if h < 1 or len(refs) < 2 or len(names) != len(refs)+1:
        raise ValueError("Specify distinct ordered references, challenger and positive horizon")
    roster, regions = {}, {}
    for row in _ordered(plan):
        if not isinstance(row, (tuple, list)) or len(row) != 4:
            raise ValueError("Use (unit, region, origin, release) for every prior issue")
        uid, area, t, r = _name(row[0]), _name(row[1]), _tick(row[2]), _tick(row[3])
        if t >= when or _tick(t+h) > r or (uid,t) in roster:
            raise ValueError("Invalid release date, repeated key or future issue in the plan")
        if regions.setdefault(uid, area) != area:
            raise ValueError("Reconcile changed regions before issuing")
        roster[uid, t] = r
    expected = [k for k, due in roster.items() if due <= when]
    past = _ordered(records)
    for item in past:
        if not isinstance(item, Mapping) or not {"unit", "region", "origin", "released"} <= item.keys():
            raise ValueError("Missing validation key or release")
        key = (_name(item["unit"]), _tick(item["origin"]))
        if (key not in roster or item["region"] != regions[key[0]]
                or not roster[key] <= _tick(item["released"]) <= when):
            raise ValueError("Wrong unit, region, premature or unreleased label")
    audit = challenge_paths(
        past, candidate=candidate, references=refs, expected_keys=expected, horizon=h,
        locked_at=when, minimum=minimum, panel=panel, tolerance=tolerance,
    )
    missing, present = [], {}
    for row in _ordered(current):
        if (not isinstance(row, Mapping)
                or row.keys() != {"unit", "region", "available", "forecasts"}
                or not isinstance(row["forecasts"], Mapping)):
            raise ValueError("Current records contain forecasts and availability only")
        uid, area = _name(row["unit"]), _name(row["region"])
        if uid in present or regions.setdefault(uid, area) != area or _tick(row["available"]) > when:
            raise ValueError("Duplicate current unit, unstable region or unreleased input")
        forecasts = row["forecasts"]
        if refs[0] not in forecasts or not set(forecasts) <= names:
            raise ValueError("Missing current fallback or undeclared model")
        present[uid] = {key: _path(forecasts, key, h) for key in forecasts}
        missing.extend((uid,k) for k in (*refs, candidate) if k not in forecasts)
    if not present or (not panel and len(regions) != 1):
        raise ValueError("Supply a nonempty matched unit set, and declare panels as such")
    status = "UNSCORED" if missing else audit["status"]
    use = candidate if status == "PASS" else refs[0]
    return dict(
        origin=when, horizon=h, choice=use, status=status, audit=audit, missing_current=missing,
        future_steps=(when+1, when+h), planned=len(roster), pending=len(roster)-len(expected),
        selected={uid: list(p[use]) for uid,p in present.items()},
    )
