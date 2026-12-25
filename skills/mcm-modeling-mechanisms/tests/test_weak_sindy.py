"""Analytic trajectories and rank failures for the weak ODE reference."""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path

import numpy as np
import pytest

spec = spec_from_file_location('weak_ode', Path(__file__).parents[1] / 'scripts/weak_sindy.py')
module = module_from_spec(spec)
spec.loader.exec_module(module)
fit = module.weak_sindy


@pytest.mark.parametrize('power', [1.0, 1.3])
def test_decay_on_uniform_and_irregular_observations(power):
    t = 6 * np.linspace(0, 1, 401) ** power
    x = 2 * np.exp(-0.35*t)
    result = fit(t, x, np.c_[np.ones_like(t), x, x**2], window=61, stride=10, threshold=0.005)
    np.testing.assert_allclose(result['coefficients'][:, 0], [0, -.35, 0], atol=2e-5)
    # Forward check on an unseen initial condition and a longer time horizon.
    np.testing.assert_allclose(3*np.exp(result['coefficients'][1, 0]*8), 3*np.exp(-.35*8), rtol=2e-4)


def test_coupled_states_and_library_rescaling():
    t = np.linspace(0, 9, 501)
    x = np.column_stack([np.sin(t), np.cos(t)])
    out = fit(t, x, x * [1000, .01], window=61, stride=5, threshold=.001)
    np.testing.assert_allclose(out['coefficients'], [[0, -.001], [100, 0]], atol=1e-12, rtol=1e-5)
    assert out['rank'] == 2 and out['condition'] < 2


def test_exact_flat_state_and_identifiability_are_separate():
    t = np.arange(31)
    out = fit(t, np.full(len(t), 4), np.ones_like(t), window=7, stride=2, threshold=0.)
    assert out['coefficients'].item() == 0
    with pytest.raises(ValueError, match='Nonidentifiable'):
        fit(t, t, np.c_[t, 2*t], window=7, stride=2, threshold=.01)
    with pytest.raises(ValueError, match='Nonidentifiable'):
        fit(t, t, np.c_[t, np.ones_like(t)], window=len(t), stride=1, threshold=.01)


@pytest.mark.parametrize('change', ['repeated_time', 'wrong_length', 'threshold', 'window',
                                     'zero_term', 'complex', 'nonfinite'])
def test_invalid_weak_inputs(change):
    t = np.arange(24, dtype=float)
    x = t.copy()
    library = x.copy()
    args = dict(window=9, stride=2, threshold=.01)
    if change == 'repeated_time':
        t[5] = t[4]
    elif change == 'wrong_length':
        x = x[:-1]
    elif change == 'threshold':
        args['threshold'] = -1
    elif change == 'window':
        args['window'] = 4
    elif change == 'zero_term':
        library[:] = 0
    elif change == 'complex':
        x = x + 1j
    else:
        x[2] = np.nan
    with pytest.raises(ValueError):
        fit(t, x, library, **args)
