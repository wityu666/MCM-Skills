"""Check repeated denominators, panel coverage and first observed crossings.

Rows are (region, unit, period, category, count, denominator). The numerator
must be a mutually exclusive subset of the repeated unit-period denominator.
Only recorded cells are aggregated. No assumption is made for missing cells.
"""
from collections import defaultdict
from collections.abc import Iterable
from numbers import Integral


def _number(value, name):
    if isinstance(value, bool) or not isinstance(value, Integral) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return int(value)


def _identifier(value):
    if isinstance(value, str) and value and value == value.strip():
        return value
    raise ValueError("region, unit and category must be nonempty trimmed strings")


def _roster(values, check):
    if not isinstance(values, Iterable) or isinstance(values, (str, bytes, dict)):
        raise ValueError("supply an explicit sequence of codes")
    data = [check(v) for v in values]
    if not data or len(set(data)) != len(data):
        raise ValueError("an explicit nonempty roster without duplicates is required")
    return data


def audit_panel(rows, *, expected_regions, periods, threshold, dictionary_regions=None):
    """Return exact coverage and first *observed* count >= threshold per unit.

    Identifiers are strings. Units are scoped within a region. The grid uses
    the union of observed units, not an inferred census. The period sequence
    defines adjacent observations and must include the full intended window.
    """
    expected = set(_roster(expected_regions, _identifier))
    dictionary = (None if dictionary_regions is None else
                  set(_roster(dictionary_regions, _identifier)))
    times = _roster(periods, lambda v: _number(v, "period"))
    if times != sorted(times):
        raise ValueError("periods must be strictly increasing")
    limit = _number(threshold, "threshold")
    known = set(times)
    if not isinstance(rows, Iterable):
        raise ValueError("supply an iterable of rows")
    cells, seen = {}, set()
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != 6:
            raise ValueError("each row needs six fields")
        region, unit, t, category, count, den = row
        key = (_identifier(region), _identifier(unit), _number(t, "period"))
        if key[2] not in known:
            raise ValueError("period not in the declared grid")
        item = key + (_identifier(category),)
        if item in seen:
            raise ValueError("duplicate region-unit-period-category")
        seen.add(item)
        count, den = _number(count, "count"), _number(den, "denominator")
        value = cells.setdefault(key, [0, den])
        if den != value[1]:
            raise ValueError("conflicting unit-period denominators")
        value[0] += count
        if value[0] > den:
            raise ValueError("sum exceeds denominator; check overlapping categories")
    if not cells:
        raise ValueError("no records")
    panel = defaultdict(dict)
    for (region, unit, t), (n, d) in sorted(cells.items()):
        panel[region, unit][t] = (n, d)
    observed = {g for g, _ in panel}
    missing_count = 0
    details = []
    for (g, u), cell in sorted(panel.items()):
        missing = [t for t in times if t not in cell]
        missing_count += len(missing)
        first = next((t for t in times if t in cell and cell[t][0] >= limit), None)
        if first is None:
            status = "unresolved_gap" if missing else "not_observed_by_end"
        elif first == times[0]:
            status = "already_at_entry"
        elif missing and missing[0] < first:
            status = "first_seen_after_gap"
        else:
            status = "first_seen_in_window"
        details.append({"region":g, "unit":u, "missing":missing, "first":first, "status":status})
    num = sum(pair[0] for pair in cells.values())
    den = sum(pair[1] for pair in cells.values())
    discrepancy = {
        "expected_only": sorted(expected - observed),
        "observed_only": sorted(observed - expected),
        "dictionary_only": None if dictionary is None else sorted(dictionary - observed),
        "absent_from_dictionary": None if dictionary is None else sorted(observed - dictionary),
    }
    return {
        "status":"REVIEW" if missing_count or any(discrepancy.values()) or
                 any(d == 0 for _, d in cells.values()) else "CONSISTENT_ON_OBSERVED_UNITS",
        "scope":discrepancy, "observed_regions":sorted(observed),
        "periods":times, "threshold":limit, "rows":len(seen), "units":len(panel),
        "observed_cells":len(cells), "missing_cells":missing_count,
        "zero_denominator_cells":sum(d == 0 for _,d in cells.values()),
        "numerator":num, "denominator":den, "recorded_ratio":num/den if den else None,
        "cells":[[g,u,t,n,d] for (g,u,t),(n,d) in sorted(cells.items())], "units_detail":details,
    }
