"""Optional offline inference check. Explicitly supply pre-downloaded pinned weights.

The target repeats every seven steps. A correctly aligned seasonal baseline
should win or tie here. This is a leakage and adapter check, not a benchmark.
"""
import argparse
from importlib.metadata import version
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from forecast_check import TINY_REVISION, TINY_SHA256, evaluate, offline_tiny


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tiny-dir', required=True, type=Path)
    args = p.parse_args()
    import torch
    torch.set_num_threads(2)
    predict = offline_tiny(args.tiny_dir)
    t = np.arange(168)
    y = np.array([12, 14, 13, 12, 17, 20, 16], dtype=float)[t % 7]
    origins = list(range(111, 161, 7))
    args = dict(known_at=t, origins=origins, period=7, horizon=7, predictor=predict)
    result = evaluate(y, **args)
    rows = result['rows']
    if len(rows) != 56 or any(r['seasonal'] != r['actual'] for r in rows):
        raise AssertionError('Seasonal baseline or horizon alignment failed')
    for r in rows:
        if r['origin'] + r['h'] != r['target_step'] or y[r['target_step']] != r['actual']:
            raise AssertionError('Wrong target index')
    # Replace every unseen observation and repeat origin 111 with release delay 2.
    original = evaluate(y, **dict(args, known_at=t+2, origins=[111]))
    changed = y.copy()
    changed[110:] += 50
    second = evaluate(changed, **dict(args, known_at=t+2, origins=[111]))
    quantiles = ['p10', 'p50', 'p90']
    for a, b in zip(original['rows'], second['rows']):
        if a['last_known'] != 109 or a['actual'] == b['actual']:
            raise AssertionError('Invalid held-out perturbation')
        np.testing.assert_allclose([a[k] for k in quantiles], [b[k] for k in quantiles],
                                   rtol=0, atol=1e-6)
    observed = np.array([r['actual'] for r in rows])
    mae = {k: float(np.mean(np.abs(observed-[r[k] for r in rows]))) for k in ['naive', 'seasonal', 'p50']}
    hits = sum(r['p10'] <= r['actual'] <= r['p90'] for r in rows)
    checks = {'status': 'PASS', 'scope': 'synthetic periodic, CPU direct univariate, no text/covariates',
              'model': 'amazon/chronos-3-tiny', 'revision': TINY_REVISION,
              'artifact_sha256': TINY_SHA256, 'origins': origins, 'horizon': 7,
              'rows': len(rows), 'mae': mae, 'p10_p90_covered': hits,
              'delayed_perturbation': 'unchanged quantiles at the same origin',
              'runtime': {name: version(name) for name in ['torch', 'numpy', 'chronos-forecasting',
                                                           'transformers', 'accelerate', 'einops']},
              'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'adapter_sha256': hashlib.sha256((Path(__file__).parents[1] / 'scripts/forecast_check.py').read_bytes()).hexdigest()}
    print(json.dumps(checks, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
