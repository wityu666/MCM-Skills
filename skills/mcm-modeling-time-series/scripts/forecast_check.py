"""Leakage-aware single-series rolling evaluation, with optional offline Chronos-3 Tiny.

The input rows are regular time steps. Index i's target is visible at known_at[i].
At origin k, training receives strictly historical values available by k. A
delayed prefix requires forecasting across the unavailable gap. No covariates
or text are loaded. The CLI accepts a local JSON object and writes JSON to stdout.
"""
import argparse
import hashlib
import json
from math import isfinite
from numbers import Integral, Real
from pathlib import Path
import sys


TINY_REVISION = '54f1ce6f9b179e4d276c025ba91ccb17c93df235'
TINY_SHA256 = {
    'config.json': '987951c221b210544209b1a5bf35dd7406f5eb5923d92a796c1667fcd9e383d5',
    'model.safetensors': 'cb2bcc4c3fdd82bf1a76c19f1265c2eea42eb0639f010239e5f35bd9417ed582',
}
LEVELS = (.1, .5, .9)


def _number(value):
    if isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value):
        raise ValueError('A finite real observation is required. Do not map missing data to zero')
    return float(value)


def _index(value, minimum=0):
    if isinstance(value, bool) or not isinstance(value, Integral) or value < minimum:
        raise ValueError(f'Integer time step >= {minimum} required')
    return int(value)


def offline_tiny(directory):
    """Check the specific public checkpoint and load it locally with no remote code."""
    folder = Path(directory).resolve(strict=True)
    if not folder.is_dir():
        raise ValueError('Provide a local directory with Chronos-3 Tiny configuration and weights')
    for name, expected in TINY_SHA256.items():
        path = folder / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f'Missing regular checkpoint file {name}')
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
                raise ValueError(f'Unexpected Chronos-3 Tiny file or revision for {name}')
    from chronos import Chronos3Pipeline
    import torch
    import numpy as np
    model = Chronos3Pipeline.from_pretrained(
        str(folder), device_map='cpu', local_files_only=True, dtype=torch.float32,
        use_safetensors=True, trust_remote_code=False)

    def predict(history, steps):
        if len(history) > model.model_context_length or steps > model.model_prediction_length:
            raise ValueError('Outside this adapter’s direct context or forecast horizon')
        raw = np.asarray(history, dtype=np.float32)
        if not np.isfinite(raw).all():
            raise ValueError('Rescale target before float32 inference')
        quantiles, _ = model.predict_quantiles(
            [raw], prediction_length=steps, quantile_levels=list(LEVELS), cross_learning=False)
        return quantiles[0][0].cpu().tolist()

    return predict


def _quantiles(rows, steps):
    data = [tuple(_number(value) for value in row) for row in rows]
    if len(data) != steps or any(len(row) != 3 or not row[0] <= row[1] <= row[2] for row in data):
        raise ValueError('Expected one ordered p10, p50, p90 vector per forecast step')
    return data


def evaluate(values, known_at, origins, horizon, period, *, predictor=None):
    """Evaluate identical origin/horizon pairs. Never silently skip unavailable targets.

    All time indices start at zero. This strict implementation rejects internal
    holes and retrospective revisions. Overlapping origins do not create
    independent observations. Inputs are the final evaluation data snapshot.
    """
    history = [_number(v) for v in values]
    releases = [_index(t) for t in known_at]
    folds = [_index(t) for t in origins]
    horizon, period = _index(horizon, 1), _index(period, 1)
    if len(history) != len(releases) or any(r < i for i, r in enumerate(releases)):
        raise ValueError('Each observation requires a valid availability step >= event step')
    if not folds or folds != sorted(set(folds)) or folds[-1] + horizon >= len(history):
        raise ValueError('Require increasing, distinct origins and full realized horizons')
    if any(a > b for a, b in zip(releases, releases[1:])):
        raise ValueError('This reference needs an ordered release prefix. Resolve vintage gaps first')
    records = []
    from bisect import bisect_right
    for origin in folds:
        n = bisect_right(releases, origin)
        if n < period:
            raise ValueError(f'Origin {origin} lacks a complete available season')
        train = tuple(history[:n])
        gap = origin + 1 - n
        steps = gap + horizon
        q = None if predictor is None else _quantiles(predictor(train, steps), steps)
        for h in range(1, horizon + 1):
            offset = gap + h - 1
            actual = history[origin + h]
            row = dict(origin=origin, last_known=n-1, h=h, target_step=origin+h,
                       actual=actual, naive=train[-1], seasonal=train[-period + offset % period])
            if q is not None:
                row['p10'], row['p50'], row['p90'] = q[offset]
            records.append(row)
    groups = {}
    for row in records:
        groups.setdefault(row['h'], []).append(row)
    scores = []
    for h, rows in groups.items():
        def average(evaluate_row):
            return _number(sum(evaluate_row(r) for r in rows) / len(rows))

        metrics = dict(h=h, n_origins=len(rows),
                       naive_mae=average(lambda r: abs(r['actual'] - r['naive'])),
                       seasonal_mae=average(lambda r: abs(r['actual'] - r['seasonal'])))
        if predictor is not None:
            metrics.update(candidate_mae=average(lambda r: abs(r['actual'] - r['p50'])),
                           empirical_coverage_80=average(lambda r: int(r['p10'] <= r['actual'] <= r['p90'])),
                           mean_width_80=average(lambda r: r['p90']-r['p10']))
            for level, key in zip(LEVELS, ('p10', 'p50', 'p90')):
                def pinball(row):
                    diff = row['actual'] - row[key]
                    return max(level*diff, (level-1)*diff)
                metrics[f'{key}_pinball'] = average(pinball)
        scores.append(metrics)
    return dict(scope='single_series_rolling_backtest', rows=records, by_horizon=scores,
                overlap=any(b-a < horizon for a, b in zip(folds, folds[1:])),
                note='Empirical scores only. Coverage is per horizon, not a joint or future guarantee.')


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key ' + key)
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='Local JSON with values, known_at, origins, horizon, period')
    parser.add_argument('--tiny-dir', type=Path, help='Optional pre-downloaded Chronos-3 Tiny directory')
    args = parser.parse_args()
    try:
        raw = args.input.read_bytes()
        data = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=_unique)
        if not isinstance(data, dict) or set(data) != {'values', 'known_at', 'origins', 'horizon', 'period'}:
            raise ValueError('Expected exactly values, known_at, origins, horizon, period')
        if not all(isinstance(data[k], list) for k in ['values', 'known_at', 'origins']):
            raise ValueError('values, known_at and origins must be arrays')
        candidate = offline_tiny(args.tiny_dir) if args.tiny_dir is not None else None
        result = evaluate(**data, predictor=candidate)
        result['input_sha256'] = hashlib.sha256(raw).hexdigest()
        result['model_revision'] = TINY_REVISION if candidate else None
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
        return 0
    except (ValueError, OSError, ImportError, TypeError, RuntimeError, ArithmeticError, RecursionError) as exc:
        print(json.dumps(dict(status='ERROR', error=str(exc)), ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
