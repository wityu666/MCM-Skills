"""Tail expectation is independently checked by minimizing the hinge objective."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
import pytest

spec = spec_from_file_location('tail_loss', Path(__file__).parents[1] / 'scripts/scenario_cvar.py')
m = module_from_spec(spec)
spec.loader.exec_module(m)


def test_weighted_boundary_atom_and_zero_probability_outlier():
    out = m.scenario_cvar([[0, 10, 100, 1e8]], [.75, .20, .05, 0], alpha=.9)[0]
    assert out == pytest.approx({'mean': 7, 'var': 10, 'cvar': 55})


def test_plan_choice_depends_on_predeclared_risk_criterion():
    results = m.scenario_cvar([[0, 10, 100], [9, 9, 9]], [.75, .20, .05], alpha=.9)
    assert results[0]['mean'] < results[1]['mean']
    assert results[0]['cvar'] > results[1]['cvar']
    assert results[1]['cvar'] == pytest.approx(9)


def test_ties_gains_and_exact_quantile_boundary():
    result = m.scenario_cvar([[-7, -2, -2, -1]], [.5, .125, .125, .25], alpha=.5)[0]
    assert result['var'] == -7 and result['cvar'] == -1.5


@pytest.mark.parametrize('p,alpha', [([.1,.7,.2],.8), ([.3,.6,.1],.9), ([.1,.2,.7],.3)])
def test_decimal_breakpoint_uses_lower_quantile(p, alpha):
    r = m.scenario_cvar([[1,2,3]], p, alpha=alpha)[0]
    assert r['var'] == 2 and r['cvar'] == pytest.approx(3)


def test_tiny_tail_matters_without_absolute_epsilon_floor():
    p = [1-1e-12, 1e-12]
    r = m.scenario_cvar([[0,1]], p, alpha=1-5e-13)[0]
    assert r['var'] == 1 and r['cvar'] == pytest.approx(1)
    r = m.scenario_cvar([[0,1]], [.9999, .0001], alpha=.9999)[0]
    assert r['var'] == 0 and r['cvar'] == pytest.approx(1)


def test_random_scenarios_against_independent_piecewise_linear_minimum():
    rng = np.random.default_rng(27)
    for count in (1, 3, 13):
        weights = rng.dirichlet(np.ones(count))
        plans = rng.integers(-10, 11, size=(9, count))
        for alpha in (.01, .6, .95, .999):
            result = m.scenario_cvar(plans, weights, alpha=alpha)
            for row, actual in zip(plans, result):
                oracle = min(q + weights @ np.maximum(row - q, 0) / (1-alpha) for q in row)
                assert actual['cvar'] == pytest.approx(oracle)
                assert actual['cvar'] >= actual['var'] - 1e-11


@pytest.mark.parametrize('values,p,a', [
    ([[4, 5]], [1], .9), ([[1, 2]], [-.1, 1.1], .9), ([[4]], [0], .9),
    ([[4]], [.99], .9), ([[float('nan')]], [1], .8), ([1, 2], [.5, .5], .9),
    ([[4]], [1], 1), ([[4]], [1], 0), ([[4]], [1], True), ([[4]], [np.nan], .99)])
def test_bad_scenarios_are_not_silently_reweighted(values, p, a):
    with pytest.raises(ValueError):
        m.scenario_cvar(values, p, alpha=a)
