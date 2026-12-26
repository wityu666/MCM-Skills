"""Integer point decisions for nested count forecasts under absolute loss.

Two levels only. Each scenario is one coherent allocation with the same
(column 0, column 1) budgets. The output is a decision, never a new draw.
"""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix


def coherent_counts(draws):
    """Return an L1-optimal coherent allocation for equally weighted scenarios.

    Input shape (scenarios, entities, 2), with 0 <= subset <= total for each
    entity. Count-valued draws are required. The minimum-cost flow uses one
    tier per distinct marginal slope, not one variable per unit of budget.
    """
    x = np.asarray(draws)
    if (x.ndim != 3 or x.shape[-1] != 2 or not x.size or x.dtype.kind not in 'iuf'
            or not np.isfinite(x).all() or np.any(x < 0) or np.any(x >= 2**53)
            or np.any(x != np.floor(x)) or np.any(x[:, :, 0] > x[:, :, 1])):
        raise ValueError('Use nonnegative exact nested count draws of shape (n, d, 2)')
    x = x.astype(np.int64)
    n, d, _ = x.shape
    if int(x.max())*d >= 2**53 or int(x.max())*n*max(1, 4*d) >= 2**63:
        raise ValueError('Counts too large for reliable sum or loss checks')
    totals = x.sum(axis=1)
    if np.any(totals != totals[0]):
        raise ValueError('All scenarios need the same two aggregate budgets')
    a, b = (int(v) for v in totals[0])
    if not b:
        return dict(decision=np.zeros((d, 2), dtype=np.int64), budgets=totals[0],
                    mean_absolute_sum=0., dual_bound=0., arcs=0)
    costs, widths, src, dst, owner = [], [], [], [], []

    def edge(tail, head, width, cost, position):
        if width > 0:
            src.append(tail)
            dst.append(head)
            widths.append(width)
            costs.append(cost)
            owner.append(position)

    def tiers(tail, head, values, budget, position):
        # When units k=left+1..right have the same CDF at k-1, their
        # incremental expected absolute costs are the same.
        values, freq = np.unique(values, return_counts=True)
        left = seen = 0
        for right, count in zip(values, freq):
            edge(tail, head, int(right)-left, 2*seen-n, position)
            seen += int(count)
            left = int(right)
        edge(tail, head, budget-left, n, position)

    # Nodes 0 and 1 supply subset and complement units. Each entity passes
    # both on to a common sink. Integrality follows from network incidence.
    sink = d+2
    for i in range(d):
        tiers(0, 2+i, x[:, i, 0], a, (i, 0))
        edge(1, 2+i, b-a, 0, None)
        tiers(2+i, sink, x[:, i, 1], b, (i, 1))
    size = len(costs)
    matrix = coo_matrix((np.repeat([1., -1.], size),
                        (src + dst, np.tile(np.arange(size), 2))),
                        shape=(sink+1, size)).tocsc()
    rhs = np.zeros(sink+1)
    rhs[[0, 1, sink]] = [a, b-a, -b]
    sol = linprog(costs, A_eq=matrix, b_eq=rhs,
                  bounds=np.column_stack((np.zeros(size), widths)), method='highs-ds')
    if not sol.success:
        raise RuntimeError('Flow solver failed: ' + sol.message)
    flow = np.rint(sol.x).astype(np.int64)
    if (np.max(abs(sol.x-flow)) > 1e-7 or np.any(flow < 0) or np.any(flow > widths)
            or np.any(matrix @ flow != rhs)):
        raise RuntimeError('Nonintegral flow or conservation failure')
    result = np.zeros((d, 2), dtype=np.int64)
    for f, pos in zip(flow, owner):
        if pos is not None:
            result[pos] += f
    if (np.any(result[:, 0] > result[:, 1]) or np.any(result.sum(0) != totals[0])):
        raise RuntimeError('Output violates nesting or a budget')
    # For any potentials y, c.f >= rhs.y + sum u_j min(0,c_j - A_j.y).
    # Round to integral potentials and compute both certificate sides with
    # Python integers to keep unit gaps observable for large budgets.
    y = [round(float(t)) for t in sol.eqlin.marginals]
    lower = a*y[0] + (b-a)*y[1] - b*y[sink]
    lower += sum(u*min(0, cost-y[i]+y[j])
                 for cost, u, i, j in zip(costs, widths, src, dst))
    loss = int(np.abs(x-result).sum())
    if loss != n*(a+b) + lower:
        raise RuntimeError('Independent dual bound does not certify this allocation')
    return dict(decision=result, budgets=totals[0], mean_absolute_sum=loss/n,
                dual_bound=(n*(a+b)+lower)/n, arcs=size)
