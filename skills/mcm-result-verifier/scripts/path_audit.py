"""Audit a locked, matched forecast loss panel with missing cases and calendar blocks.

Use one target, one unit of loss and one horizon or path per panel. Called
after issue and scoring. This cannot reconstruct data vintages, prove
independence or select a model. The fixed plan contains unscored rows too.
"""

from collections import Counter, defaultdict
from math import fsum, isfinite
from numbers import Integral, Real


def _tag(x):
    return isinstance(x, str) and x.strip() == x and bool(x)


def _tick(x):
    return isinstance(x, Integral) and not isinstance(x, bool) and abs(x) < 2**53


def _loss(x):
    return isinstance(x, Real) and not isinstance(x, bool) and isfinite(x) and x >= 0


def _mean(seq):
    values = list(seq)
    if not values:
        return None
    value = fsum(values) / len(values)
    if not isfinite(value):
        raise ValueError('Rescale losses before averaging')
    return value


def _estimate(rows, expected):
    by_unit = defaultdict(list)
    for unit, _, _, gain in rows:
        by_unit[unit].append(gain)
    means = [_mean(v) for v in by_unit.values()]
    missing = sorted(expected - set(by_unit))
    return dict(
        n=len(rows),
        units=len(by_unit),
        absent=missing,
        equal_unit_gain=_mean(means),
        equal_row_gain=_mean(r[3] for r in rows),
    )


def _summaries(selections, tolerance):
    values = [s['equal_unit_gain'] for s in selections]
    comparable = bool(values) and all(x is not None and not t['absent'] for t, x in zip(selections, values))
    return dict(
        complete=comparable,
        minimum=min(values) if comparable else None,
        positive=all(x > tolerance for x in values) if comparable else None,
        subsets=selections,
    )


def audit_paths(plan, records, *, horizon, stride=1, tolerance=0.0):
    """Compare matched nonnegative losses. All calendar indices in common ticks.

    plan rows are (unit, origin, block). records rows are (unit, origin,
    status, baseline loss, candidate loss). The only allowed exceptions are
    unissued and unscored, marked by two None losses. Split issues by origin
    modulo ceil(horizon / stride), preserving planned gaps.
    """
    if not (_tick(horizon) and _tick(stride) and min(horizon, stride) > 0 and _loss(tolerance)):
        raise ValueError('Positive integer horizon and stride and a nonnegative tolerance required')
    grid = {}
    calendar = {}
    for row in plan:
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            raise ValueError('Bad plan row')
        unit, origin, block = row
        if not (_tick(origin) and _tag(unit) and _tag(block)):
            raise ValueError('Use stable unit, time and block names')
        key = (unit, int(origin))
        if key in grid or calendar.setdefault(int(origin), block) != block:
            raise ValueError('Repeated plan key or inconsistent origin block')
        grid[key] = block
    if not grid:
        raise ValueError('Empty plan')
    first = min(calendar)
    if any((o - first) % stride for o in calendar):
        raise ValueError('Planned dates disagree with the specified stride')
    expected = {u for u, _ in grid}
    blocks = set(grid.values())
    received = {}
    for row in records:
        if not isinstance(row, (list, tuple)) or len(row) != 5:
            raise ValueError('Bad results row')
        unit, origin, status, b, c = row
        if not (_tag(unit) and _tick(origin)) or (unit, origin) not in grid or (unit, origin) in received:
            raise ValueError('Unexpected or duplicate result')
        if status == 'scored':
            if not (_loss(b) and _loss(c)):
                raise ValueError('Each usable case needs both finite losses')
        elif status not in ('unissued', 'unscored') or b is not None or c is not None:
            raise ValueError('Specify both missing losses and the reason')
        received[unit, origin] = (status, b, c)
    if received.keys() != grid.keys():
        raise ValueError('A planned result or exception is absent')

    rows = []
    counts = {u: Counter() for u in sorted(expected)}
    for (u, o), block in sorted(grid.items()):
        tag, b, c = received[u, o]
        counts[u][tag] += 1
        if tag == 'scored':
            rows.append((u, o, block, float(b) - float(c)))
    summary = _estimate(rows, expected)
    coverage = []
    for unit, v in counts.items():
        gains = [r[3] for r in rows if r[0] == unit]
        coverage.append(
            dict(
                unit=unit,
                planned=sum(v.values()),
                issued=v['scored'] + v['unscored'],
                scored=v['scored'],
                unissued=v['unissued'],
                unscored=v['unscored'],
                gain=_mean(gains),
            )
        )
    by_unit = (
        [dict(omitted=u, **_estimate([r for r in rows if r[0] != u], expected - {u})) for u in sorted(expected)]
        if len(expected) > 1
        else []
    )
    by_block = (
        [dict(omitted=m, **_estimate([r for r in rows if r[2] != m], expected)) for m in sorted(blocks)]
        if len(blocks) > 1
        else []
    )
    parts = (int(horizon) + int(stride) - 1) // int(stride)
    observed = defaultdict(list)
    for r in rows:
        observed[((r[1] - first) // stride) % parts].append(r)
    phases = [dict(offset=i, **_estimate(v, expected)) for i, v in sorted(observed.items())]
    sensitivity = dict(
        omit_unit=_summaries(by_unit, tolerance),
        omit_block=_summaries(by_block, tolerance),
        nonoverlap=_summaries(phases, tolerance),
    )
    if len(phases) != parts:
        sensitivity['nonoverlap'].update(complete=False, positive=None, minimum=None)
    sensitivity['nonoverlap']['expected_offsets'] = parts
    sensitivity['nonoverlap']['absent_offsets'] = parts - len(phases)
    # A block without a single scored outcome is not an informative deletion.
    absent_blocks = sorted(blocks - {r[2] for r in rows})
    if absent_blocks:
        sensitivity['omit_block'].update(complete=False, positive=None, minimum=None)
    missing = sum(q['unissued'] + q['unscored'] for q in coverage)
    weaknesses = [q['unit'] for q in coverage if q['gain'] is not None and q['gain'] < -tolerance]
    if not rows:
        status = 'NO_SCORE'
    elif summary['absent'] or any(not b['complete'] for b in sensitivity.values()):
        status = 'INCOMPLETE_SUPPORT'
    elif min(summary['equal_unit_gain'], summary['equal_row_gain']) <= tolerance:
        status = 'NO_SHARED_MEAN_GAIN'
    elif not all(b['positive'] for b in sensitivity.values()):
        status = 'SENSITIVE'
    elif weaknesses:
        status = 'SOME_UNITS_WORSE'
    else:
        status = 'DESCRIPTIVE_GAIN'
    return dict(
        status=status,
        scope='Matched loss only. No model selection or future guarantee.',
        horizon=int(horizon),
        stride=int(stride),
        tolerance=float(tolerance),
        planned=len(grid),
        issued=sum(r['issued'] for r in coverage),
        missing=missing,
        scored=len(rows),
        absent_blocks=absent_blocks,
        coverage=coverage,
        worse=weaknesses,
        summary=summary,
        checks=sensitivity,
    )
