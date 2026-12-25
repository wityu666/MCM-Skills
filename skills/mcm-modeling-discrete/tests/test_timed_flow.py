"""Discrete-time delivery against analytical bottlenecks and an exhaustive toy oracle."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from itertools import product

import numpy as np
import pytest

spec = spec_from_file_location('time_expanded', Path(__file__).parents[1] / 'scripts/timed_flow.py')
m = module_from_spec(spec)
spec.loader.exec_module(m)
solve = m.timed_flow


def test_downstream_bottleneck_and_horizon_are_binding():
    arcs = [(0, 1, 1, 8, 1), (1, 2, 1, 2, 3)]
    assert solve(3, arcs, 0, 2, 5, 3)['status'] == 'INFEASIBLE'
    result = solve(3, arcs, 0, 2, 5, 4)
    assert result['status'] == 'OPTIMAL_LP' and result['cost'] == pytest.approx(20)
    assert max(r['arrival'] for r in result['departures']) <= 4


def test_intermediate_storage_required_during_outage():
    arcs = [(0, 1, 1, [3, 0, 0], 1), (1, 2, 1, [0, 0, 3], 2)]
    result = solve(3, arcs, 0, 2, 3, 3)
    assert result['inventory'][1][1] == pytest.approx(3)
    assert result['cost'] == pytest.approx(9)
    assert [(r['departure'], r['arrival']) for r in result['departures']] == [(0, 1), (2, 3)]


def test_hybrid_compared_with_exhaustive_finite_dispatch():
    # At horizon 2, the two-leg route can only depart at t=0.
    # Direct departures at t=0,1 have capacities 1 and 2.
    arcs = [(0, 1, 1, 2, 1), (1, 2, 1, 3, 1), (0, 2, 1, [1, 2], 5)]
    for volume in range(1, 7):
        oracle = [2*a+5*(b+c) for a,b,c in product(range(3),range(2),range(3)) if a+b+c == volume]
        out = solve(3, arcs, 0, 2, volume, 2)
        if not oracle:
            assert out['status'] == 'INFEASIBLE'
            continue
        assert out['cost'] == pytest.approx(min(oracle))
        balance = np.zeros(3)
        balance[0] = volume
        for t in range(3):
            for row in out['departures']:
                u, v, lag, cap, cost = arcs[row['arc']]
                if row['arrival'] == t:
                    balance[v] += row['quantity']
                if row['departure'] == t:
                    assert row['quantity'] <= (cap[t] if isinstance(cap, list) else cap) + 1e-9
                    assert row['arrival'] == t + lag
                    balance[u] -= row['quantity']
            assert min(balance) >= -1e-9
            if t < 2:
                np.testing.assert_allclose(balance, out['inventory'][t], atol=1e-9)
        np.testing.assert_allclose(balance, [0, 0, volume], atol=1e-9)


def test_non_integer_demand_and_parallel_arcs():
    out = solve(2, [(0,1,1,1,3), (0,1,1,2,8)], 0, 1, 1.5, 1)
    assert out['cost'] == pytest.approx(7.)
    assert solve(2, [], 0, 1, 1e-12, 2)['status'] == 'INFEASIBLE'


@pytest.mark.parametrize('args', [[(0, 1, 0, 1, 2)], [(1, 1, 1, 1, 1)], [(0, 1, 1, [1], 1)],
                                [(0, 2, 1, 1, 1)], [(0, 1, 1, 1, -1)], [(0, 1, 1, np.nan, 1)]])
def test_bad_transit_data_fail(args):
    with pytest.raises(ValueError):
        solve(2, args, 0, 1, 1, 2)


def test_large_time_expansion_is_explicit():
    with pytest.raises(ValueError, match='budget'):
        solve(5, [(0,1,1,3,1)], 0, 1, 2, 1000, max_variables=100)


def test_partial_last_trip_and_full_load_are_different():
    arcs = [(0, 1, 1, 10, 1)]
    out = solve(2, arcs, 0, 1, 7, 1, dispatch=[(4, 5, 2, False)])
    assert out['status'] == 'OPTIMAL_MILP' and out['departures'][0]['trips'] == 2
    assert out['cost'] == pytest.approx(17) and out['trip_cost'] == pytest.approx(10)
    assert solve(2, arcs, 0, 1, 7, 1, dispatch=[(4, 5, 2, True)])['status'] == 'INFEASIBLE'
    assert solve(2, arcs, 0, 1, 8, 1, dispatch=[(4, 5, 2, True)])['cost'] == pytest.approx(18)


def test_dispatch_objective_against_exhaustive_two_route_choices():
    # Charters: cheap per trip, small payload. Scheduled: large, more expensive.
    arcs = [(0, 1, 1, 9, 0), (0, 1, 1, 10, 0)]
    for demand in range(1, 21):
        costs = [4*a + 6*b for a, b in product(range(4), range(3)) if 3*a + 5*b >= demand]
        out = solve(2, arcs, 0, 1, demand, 1, dispatch=[(3, 4, 3, False), (5, 6, 2, False)])
        if not costs:
            assert out['status'] == 'INFEASIBLE'
            continue
        assert out['cost'] == pytest.approx(min(costs))
        assert sum(d['quantity'] for d in out['departures']) == pytest.approx(demand)
        for r in out['departures']:
            assert r['trips'] * [3, 5][r['arc']] >= r['quantity'] - 1e-9


def test_delivery_calendar_counts_receipt_and_departure_closures():
    arcs = [(0, 1, 1, 4, 1), (1, 2, 1, 4, 1)]
    # The middle node receives at t=1 and may only ship at t=2.
    out = solve(3, arcs, 0, 2, 3, 3, dispatch=[(4, 2, [1, 0, 0], False),
                                               (4, 2, [0, 0, 1], False)])
    assert out['cost'] == pytest.approx(10) and out['inventory'][1][1] == pytest.approx(3)
    closed = solve(3, arcs, 0, 2, 3, 3, dispatch=[(4, 2, [0, 0, 0], False), None])
    assert closed['status'] == 'INFEASIBLE'


@pytest.mark.parametrize('rule', [[], [(0, 1, 1, False)], [(1, -1, 1, True)], [(3, 1, 1.5, False)],
                                 [(3, 1, [1, 2], True)], [(3, 1, 2, 1)]])
def test_invalid_dispatch_inputs_fail(rule):
    with pytest.raises(ValueError):
        solve(2, [(0, 1, 1, 5, 3)], 0, 1, 4, 1, dispatch=rule)
