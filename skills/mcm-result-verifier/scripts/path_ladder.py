"""Prespecified sequence of head-to-head path checks on mature data only."""

from collections.abc import Mapping

if __package__:
    from .path_decision import path_decision
else:
    from path_decision import path_decision


def path_ladder(
    records, *, order, expected_keys, horizon, locked_at, minimum=3, panel=True, tolerance=0.0
):
    """Retain a competent incumbent when a later proposal lacks evidence.

    Supply the same models in every row's 'forecasts' mapping. The first
    member of order is the declared fallback. A new proposal must beat
    every previously accepted model, including the fallback. This is a
    training decision; score this full procedure on later untouched data.
    """
    if isinstance(order, (str, bytes, set, dict, frozenset)):
        raise ValueError("Specify an ordered list, starting with the prespecified fallback")
    try:
        order, keys = tuple(order), tuple(expected_keys)
    except TypeError as e:
        raise ValueError("Declare the model order and expected validation keys") from e
    if (
        len(order) < 2
        or any(not isinstance(s, str) or not s or s != s.strip() for s in order)
        or len(set(order)) != len(order)
    ):
        raise ValueError("Supply at least two distinct method names")
    fields = {"unit", "region", "origin", "available", "released", "actual", "forecasts"}
    data = []

    def materialize(x):
        if isinstance(x, (str, bytes, Mapping, set, frozenset)):
            raise ValueError("Pass an ordered trajectory")
        try:
            return tuple(x)
        except TypeError as e:
            raise ValueError("Pass an ordered trajectory") from e

    for r in records:
        if (
            not isinstance(r, dict)
            or r.keys() != fields
            or not isinstance(r["forecasts"], Mapping)
            or set(r["forecasts"]) != set(order)
        ):
            raise ValueError("Validate all declared forecasts on the same roster")
        item = {k: r[k] for k in fields - {"forecasts", "actual"}}
        item["actual"] = materialize(r["actual"])
        data.append((item, {name: materialize(p) for name, p in r["forecasts"].items()}))
    accepted = [order[0]]
    checks = []
    for candidate in order[1:]:
        results = {}
        for incumbent in accepted:
            pairs = [
                dict(row, baseline=pred[incumbent], candidate=pred[candidate]) for row, pred in data
            ]
            results[incumbent] = path_decision(
                pairs,
                horizon=horizon,
                locked_at=locked_at,
                minimum=minimum,
                panel=panel,
                tolerance=tolerance,
                expected_keys=keys,
            )
        passed = all(v["choice"] == "CANDIDATE" for v in results.values())
        checks.append(dict(candidate=candidate, comparisons=results, promoted=passed))
        if passed:
            accepted.append(candidate)
    return dict(
        order=list(order),
        choice=accepted[-1],
        accepted=accepted,
        checks=checks,
        horizon=horizon,
        locked_at=locked_at,
        validation_rows=len(data),
    )
