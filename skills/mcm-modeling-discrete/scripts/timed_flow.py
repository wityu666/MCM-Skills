"""Time-expanded single-commodity transport with inventories and positive travel times.

Start with demand units at the source at t=0. Arrival at t can depart at t.
Capacity is per departure period. Zero-cost storage is unlimited. Costs are
nonnegative per delivered unit. Optional integer trips add a per-trip cost.
"""
import math
from numbers import Integral, Real

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import coo_matrix, hstack


def _step(x, lower=0):
    if isinstance(x, bool) or not isinstance(x, Integral) or x < lower:
        raise ValueError('Expected integer nodes, horizon or positive transit time')
    return int(x)


def _value(x):
    if isinstance(x, bool) or not isinstance(x, Real) or not math.isfinite(x) or x < 0:
        raise ValueError('Demand, capacities and costs must be finite and nonnegative')
    return float(x)


def _calendar(values, h, convert):
    data = [convert(values)]*h if isinstance(values, Real) else [convert(c) for c in values]
    if len(data) != h:
        raise ValueError('Calendar length must equal the horizon')
    return data


def _dispatch_rows(dispatch, h):
    result = []
    for item in dispatch:
        if item is None:
            result.append(None)
            continue
        capacity, fee, trips, full = item
        capacity, fee = _value(capacity), _value(fee)
        if capacity <= 0 or type(full) is not bool:
            raise ValueError('Specify positive payload and a boolean full-load condition')
        limits = _calendar(trips, h, _step)
        if max(limits) > 2**53-1:
            raise ValueError('Dispatch limit loses integer precision')
        result.append((capacity, fee, limits, full))
    return result


def timed_flow(nodes, arcs, source, sink, demand, horizon, *, dispatch=None, max_variables=200000):
    """arcs rows = (from, to, delay, capacity or calendar, cost). Nodes start at 0.

    Each calendar has horizon entries for departures 0..horizon-1. Deliver the
    exact demand by the end of horizon and minimize cost, or return INFEASIBLE.
    Optional dispatch entries correspond to arcs: None for continuous shipping
    or (payload, fee_per_trip, integer_limit_or_calendar, require_full_load).
    Closure at the receiving node must be reflected in departure calendars.
    """
    n, origin, target, h = _step(nodes, 2), _step(source), _step(sink), _step(horizon, 1)
    volume = _value(demand)
    if max(origin, target) >= n or origin == target or volume <= 0:
        raise ValueError('Distinct in-range endpoints and positive demand required')
    limit = _step(max_variables, 1)
    if n*h > limit:
        raise ValueError('Time expansion exceeds variable budget. Aggregate periods explicitly')
    def idx(u, t):
        return t*n + u

    arcs = list(arcs)
    vehicles = [None]*len(arcs) if dispatch is None else _dispatch_rows(dispatch, h)
    if len(vehicles) != len(arcs):
        raise ValueError('One dispatch rule per original arc required')
    edges = []
    trip_data = []
    for i, (u, v, delay, cap, cost) in enumerate(arcs):
        u, v, delay = _step(u), _step(v), _step(delay, 1)
        if max(u, v) >= n or u == v:
            raise ValueError('Require distinct in-range arc endpoints')
        cost = _value(cost)
        calendar = _calendar(cap, h, _value)
        for t in range(h - delay + 1):
            if calendar[t]:
                if vehicles[i] is not None:
                    payload, fee, trip_limit, full = vehicles[i]
                    if trip_limit[t] == 0:
                        continue
                    trip_data.append((len(edges), payload, fee, trip_limit[t], full))
                edges.append((idx(u, t), idx(v, t + delay), calendar[t], cost, i, t))
                if len(edges) + len(trip_data) + n*h > limit:
                    raise ValueError('Time expansion exceeds variable budget. Aggregate periods explicitly')
    shipment_count = len(edges)
    edges.extend((idx(u, t), idx(u, t+1), volume, 0., None, t)
                 for t in range(h) for u in range(n))
    columns = np.arange(len(edges))
    rows = [edge[0] for edge in edges] + [edge[1] for edge in edges]
    data = np.r_[np.ones(len(edges)), -np.ones(len(edges))]
    incidence = coo_matrix((data, (rows, np.r_[columns, columns])),
                           shape=(n*(h+1), len(edges))).tocsr()
    # Scale flows by demand so tiny totals cannot disappear inside LP tolerance.
    b = np.zeros(n*(h+1))
    b[origin], b[idx(target, h)] = 1, -1
    bounds = [(0, min(e[2], volume)/volume) for e in edges]
    costs = np.array([e[3] for e in edges])
    upper = np.array([v for _, v in bounds])
    count, nf = len(trip_data), len(edges)
    if count:
        # Fractions are continuous, trip counts are integers. Scaling the
        # objective by demand requires a per-trip coefficient fee / volume.
        pairs = np.arange(count)
        caps = np.array([v[1]/volume for v in trip_data])
        fees = np.array([v[2]/volume for v in trip_data])
        if not np.isfinite(caps).all() or not np.isfinite(fees).all() or np.any(caps <= 0):
            raise ValueError('Rescale demand, payload and fees')
        rows = np.r_[pairs, pairs]
        cols = np.r_[[v[0] for v in trip_data], nf+pairs]
        coupling = coo_matrix((np.r_[np.ones(count), -caps], (rows, cols)),
                              shape=(count, nf+count)).tocsc()
        lower = np.array([0 if v[4] else -np.inf for v in trip_data])
        balance = hstack([incidence, coo_matrix((len(b), count))], format='csc')
        objective = np.r_[costs, fees]
        solution = milp(objective/(objective.max() or 1.),
                        integrality=np.r_[np.zeros(nf), np.ones(count)],
                        bounds=Bounds(0, np.r_[upper, [v[3] for v in trip_data]]),
                        constraints=[LinearConstraint(balance, b, b),
                                     LinearConstraint(coupling, lower, 0)],
                        options={'mip_rel_gap': 0.})
    else:
        normalized = costs / (costs.max() or 1.)
        solution = linprog(normalized, A_eq=incidence, b_eq=b, bounds=bounds, method='highs')
    if solution.status == 2:
        return {'status': 'INFEASIBLE', 'cost': None, 'departures': None, 'inventory': None}
    if not solution.success:
        raise RuntimeError(f'Transport problem not solved: {solution.message}')
    fraction = solution.x[:nf]
    residual = float(np.max(np.abs(incidence @ fraction - b)))
    if (not np.isfinite(fraction).all() or residual > 1e-8 or np.min(fraction) < -1e-10
            or np.any(fraction - upper > 1e-10)):
        raise ArithmeticError('LP residual or capacity violation. Rescale inputs')
    flow = fraction * volume
    trips = {}
    fixed_costs = []
    for (edge, payload, fee, cap, full), value in zip(trip_data, solution.x[nf:]):
        trips_used = round(value)
        load = flow[edge]
        gap = load - payload*trips_used
        if (abs(value-trips_used) > 1e-7 or not 0 <= trips_used <= cap
                or gap > 1e-8*volume or (full and abs(gap) > 1e-8*volume)):
            raise ArithmeticError('Invalid trip count or payload. Check volumes and scaling')
        if fee == 0 and not full:
            trips_used = min(trips_used, math.ceil(max(0., load)/payload))
        trips[edge] = trips_used
        fixed_costs.append(trips_used*fee)
    total = math.fsum([vals[3]*q for vals, q in zip(edges, flow)] + fixed_costs)
    if not math.isfinite(total):
        raise ValueError('Rescale costs')
    shipments = [dict(arc=i, departure=t, arrival=v//n, quantity=float(flow[j]), trips=trips.get(j))
                 for j, (_, v, cap, cost, i, t) in enumerate(edges[:shipment_count])
                 if flow[j] > 0 or trips.get(j, 0) > 0]
    return {'status': 'OPTIMAL_MILP' if count else 'OPTIMAL_LP', 'cost': total,
            'departures': shipments, 'trip_cost': math.fsum(fixed_costs), 'solver_status': int(solution.status),
            'mip_gap': float(solution.mip_gap) if count else None,
            'inventory': flow[shipment_count:].reshape(h, n).tolist(),
            'max_relative_balance_error': residual}
