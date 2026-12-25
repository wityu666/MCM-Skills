"""Compare a special-case monotone solver to independent full LP extrema."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import linprog

spec = spec_from_file_location('bounded_shares', Path(__file__).parents[1] / 'scripts/share_bounds.py')
m = module_from_spec(spec)
spec.loader.exec_module(m)


def test_equal_scores_allow_a_continuum_and_different_witnesses():
    result = m.share_bounds([.25]*4, 1)
    np.testing.assert_allclose(result['lower'], 0)
    np.testing.assert_allclose(result['upper'], [1, .25, 1, 1])
    assert result['upper'].sum() > 1  # marginal extrema are NOT a feasible joint share vector
    np.testing.assert_allclose(result['upper_witness'].sum(axis=1), 1)


def test_two_participants_have_dependent_extrema():
    out = m.share_bounds([.6, .4], 0, margin=.1)
    np.testing.assert_allclose(out['lower'], [0, .65])
    np.testing.assert_allclose(out['upper'], [.35, 1])


def test_no_solution_is_explicit_and_not_repaired():
    test = m.share_bounds([.9, .05, .05], 0)
    assert test['status'] == 'INFEASIBLE' and test['upper'] is None


def test_random_extrema_against_independent_scipy_lp():
    rng = np.random.default_rng(13)
    for n in [2, 3, 6, 10]:
        for e in [0, n-1]:
            scores = rng.dirichlet(np.ones(n))
            margin = .015
            result = m.share_bounds(scores, e, margin=margin)
            others = np.arange(n) != e
            eye = np.eye(n)
            constraints = eye[e] - eye[others]
            rhs = scores[others] - scores[e] - margin
            for j in range(n):
                for sign, bound in [(1, 'lower'), (-1, 'upper')]:
                    sol = linprog(sign*eye[j], A_ub=constraints, b_ub=rhs,
                                  A_eq=np.ones((1, n)), b_eq=[1], bounds=(0, 1))
                    if sol.status == 2:
                        assert result['status'] == 'INFEASIBLE'
                        continue
                    assert sol.success and result['status'] == 'BOUNDED'
                    assert result[bound][j] == pytest.approx(sign*sol.fun, abs=1e-9)
                    w = result[bound+'_witness'][j]
                    assert w.sum() == pytest.approx(1) and np.all(w >= 0)
                    assert np.all((scores + w)[others] >= scores[e] + w[e] + margin - 1e-10)


@pytest.mark.parametrize('scores,e,margin', [([1], 0, 0), ([1, 2], True, 0), ([1, 2], 2, 0),
                                            ([np.inf, 3], 0, 0), ([0, 1], 1, -.1)])
def test_invalid_evidence_rejected(scores, e, margin):
    with pytest.raises(ValueError):
        m.share_bounds(scores, e, margin=margin)
