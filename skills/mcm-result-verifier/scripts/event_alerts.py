#!/usr/bin/env python3
"""Score grouped warnings in discrete time, with a validation-only cutoff.

Input is described in references/event-alerts.md. No third-party dependencies.
The event for a positive window must be its first eligible future event.
"""
import argparse
from bisect import bisect_left
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys


def _integer(x, name, low=0):
    if type(x) is not int or x < low:
        raise ValueError(f'{name} must be an integer >= {low}')
    return x


def _probability(p):
    if type(p) not in (int, float) or not 0 <= p <= 1:
        raise ValueError('Expected a finite probability in [0,1]')
    return p


def _group(rows, horizon):
    _integer(horizon, 'horizon', 1)
    if not isinstance(rows, list) or not rows:
        raise ValueError('A nonempty list of forecast origins is required')
    groups = defaultdict(list)
    seen = set()
    for r in rows:
        if not isinstance(r, dict) or set(r) != {
                'group', 'at', 'p', 'hit_at', 'observed_until', 'terminal'}:
            raise ValueError('Missing or unrecognized origin field')
        name = r['group']
        if not isinstance(name, str) or not name or name.strip() != name:
            raise ValueError('Group IDs must be nonempty trimmed strings')
        at = _integer(r['at'], 'at')
        if (name, at) in seen:
            raise ValueError('Duplicate group and origin')
        seen.add((name, at))
        _probability(r['p'])
        end = _integer(r['observed_until'], 'observed_until', at)
        event = r['hit_at']
        if event is not None:
            if _integer(event, 'hit_at', at + 1) > min(at + horizon, end):
                raise ValueError('Event outside observed horizon')
        if type(r['terminal']) is not bool:
            raise ValueError('terminal must be boolean')
        groups[name].append(r)
    for seq in groups.values():
        seq.sort(key=lambda r: r['at'])
        endings = {r['observed_until'] for r in seq if r['terminal']}
        if len(endings) > 1 or (endings and any(
                r['at'] >= min(endings) or r['observed_until'] > min(endings) for r in seq)):
            raise ValueError('Inconsistent group ending')
    return groups


def schedule(origins, cutoff, cooldown, cap):
    """Use only (origin time, probability). No future sort or event access."""
    _probability(cutoff)
    _integer(cooldown, 'cooldown', 1)
    _integer(cap, 'cap', 0)
    last = -cooldown
    issued = []
    for t, p in sorted(origins):
        if len(issued) >= cap:
            break
        if t - last >= cooldown and p >= cutoff:
            issued.append(t)
            last = t
    return issued


def random_hits(times, positive, count, cooldown):
    """Exact expected hits over uniform legal schedules of a fixed size.

    Caller certifies distinct hits for non-overlapping windows. Count legal
    schedules and their summed rewards by earliest possible inclusion.
    """
    _integer(count, 'count')
    _integer(cooldown, 'cooldown', 1)
    n = len(times)
    if len(positive) != n or count > n or any(
            type(t) is not int or t < 0 for t in times) or any(
            a >= b for a, b in zip(times, times[1:])) or any(
            type(y) not in (int, bool) or y not in (0, 1) for y in positive):
        raise ValueError('Invalid times, binary outcomes or count')
    if not count:
        return 0.0
    if count == n:
        if any(b - a < cooldown for a, b in zip(times, times[1:])):
            raise ValueError('Impossible comparison budget')
        return sum(positive)
    jump = [bisect_left(times, t + cooldown, i+1) for i, t in enumerate(times)]
    old_count, old_total = [1] * (n+1), [0] * (n+1)
    for _ in range(count):
        ways, hits = [0] * (n+1), [0] * (n+1)
        for i in reversed(range(n)):
            j = jump[i]
            ways[i] = ways[i+1] + old_count[j]
            hits[i] = hits[i+1] + old_total[j] + int(positive[i]) * old_count[j]
        if not ways[0]:
            raise ValueError('Impossible comparison budget')
        old_count, old_total = ways, hits
    return old_total[0] / old_count[0]


def _score(groups, horizon, cutoff, cooldown, cap, compare_random):
    all_events = set()
    hits = set()
    total = issued = duplicate = censored = prompt_unknown = 0
    lead = []
    null = 0.0 if compare_random and cooldown >= horizon else None
    briers = []
    for name, seq in groups.items():
        # A prompt consumes budget even when its label later proves censored.
        chosen = schedule([(r['at'], r['p']) for r in seq], cutoff, cooldown, cap)
        selected = set(chosen)
        issued += len(chosen)
        errors = []
        for r in seq:
            t, event = r['at'], r['hit_at']
            total += 1
            if event is None and not r['terminal'] and r['observed_until'] < t + horizon:
                censored += 1
                prompt_unknown += int(t in selected)
                null = None
                continue
            errors.append((r['p'] - int(event is not None)) ** 2)
            if event is None:
                continue
            key = name, event
            all_events.add(key)
            if t in selected:
                if key not in hits:
                    hits.add(key)
                    lead.append(event - t)
                else:
                    duplicate += 1
        if errors:
            briers.append(math.fsum(errors) / len(errors))
        if null is not None:
            null += random_hits([r['at'] for r in seq],
                                [r['hit_at'] is not None for r in seq],
                                len(chosen), cooldown)
    h, a, n = len(hits), issued - prompt_unknown, len(all_events)
    return dict(groups=len(groups), origins=total, scored_origins=total-censored,
                censored_origins=censored, issued=issued, unscored_alerts=prompt_unknown,
                scored_alerts=a, eligible_events=n, hits=h, false_alarms=a-h,
                duplicate_alerts=duplicate, missed=n-h, cutoff=cutoff,
                precision=h/a if a else None, recall=h/n if n else None,
                f1=2*h/(a+n) if a+n else None, lead_times=lead,
                scored_groups=len(briers),
                macro_brier=math.fsum(briers)/len(briers) if briers else None,
                expected_random_hits=null)


def score(rows, horizon, cutoff, cooldown, cap, compare_random=True):
    return _score(_group(rows, horizon), horizon, cutoff, cooldown, cap, compare_random)


def evaluate(validation, test, horizon, thresholds, cooldown, cap):
    """Choose on validation only. Reject reused groups and censored calibration."""
    valid = _group(validation, horizon)
    if not isinstance(thresholds, list) or not thresholds:
        raise ValueError('A nonempty threshold grid is required')
    grid = [_probability(t) for t in thresholds]
    if len(grid) != len(set(grid)):
        raise ValueError('Repeated cutoff')
    results = [_score(valid, horizon, c, cooldown, cap, False) for c in grid]
    if not results[0]['eligible_events'] or results[0]['censored_origins']:
        raise ValueError('Calibration requires complete labels and at least one eligible event')
    best = max(results, key=lambda r: (r['f1'], -r['false_alarms'], r['cutoff']))
    held = _group(test, horizon)
    if set(valid) & set(held):
        raise ValueError('A group occurs in validation and test')
    return dict(selection='validation event F1, then fewer false alerts, then higher cutoff',
                validation=best, test=_score(held, horizon, best['cutoff'], cooldown, cap, True))


def _object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('Duplicate JSON field')
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args()
    try:
        payload = args.input.read_bytes()
        obj = json.loads(payload.decode('utf-8-sig'), object_pairs_hook=_object)
        if not isinstance(obj, dict):
            raise ValueError('Expected a JSON object')
        result = evaluate(**obj)
        result['input_sha256'] = hashlib.sha256(payload).hexdigest()
        print(json.dumps(result, allow_nan=False, indent=2))
    except (ValueError, TypeError, OSError, RecursionError, OverflowError) as exc:
        print(json.dumps({'error': str(exc)}), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
