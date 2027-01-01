"""Exactly optimize a closed chain of finite local choices.

Rows are positions and columns are alternatives. A permissible edge
links one choice to the next, including the edge from the last row
to the first. Other (non-neighbor) constraints must be checked outside
this routine. Use integer costs in declared units. No automatic priority
weight or relaxation is chosen for you.
"""

import numpy as np


def _array(x, kind, ndim):
    raw = np.asarray(x)
    if (
        np.ma.isMaskedArray(x)
        or raw.ndim != ndim
        or not raw.size
        or raw.dtype.kind not in kind
    ):
        raise ValueError("Require complete arrays with explicit Boolean or integer type")
    if kind != "b" and not isinstance(x, np.ndarray):
        if any(isinstance(v,(bool,np.bool_)) for v in np.asarray(x,dtype=object).flat):
            raise ValueError("Boolean flags are not costs")
    return raw


def cyclic_menu(permitted, cost, links):
    """Minimize the sum over n>=2 rows with m>=1 choices per row.

    permitted and links must be Boolean. links[i,j,k] allows choice j in row i
    followed by k in row (i+1) mod n. Costs are nonnegative integers and all
    possible totals must be exactly representable as binary64 integers. Ties
    are broken by first choice, then last, then earlier choices in reverse.
    Indices in the returned sequence are zero-based. An impossible cycle
    returns no objective and no fabricated sequence.
    """
    ok = _array(permitted, "b", 2)
    c = _array(cost, "iu", 2)
    arc = _array(links, "b", 3)
    n, m = ok.shape
    if n < 2 or c.shape != (n,m) or arc.shape != (n,m,m):
        raise ValueError("Align allowed choices, costs and the n closing transitions")
    if c.min() < 0 or sum(map(int, c.max(axis=1))) >= 2**53:
        raise ValueError("Rescale nonnegative integer costs for exact addition")
    c = c.astype(np.int64)
    inf = np.int64(2**53)
    best, witness = inf, None
    conditional = [None] * m
    for start in np.flatnonzero(ok[0]):
        prev = np.full(m, inf)
        prev[start] = c[0,start]
        trace = []
        for i in range(1, n):
            reachable = arc[i-1] & ok[i, None, :]
            parents = np.where(reachable, prev[:,None], inf)
            trace.append(np.argmin(parents, axis=0))
            prev = np.minimum(inf, parents.min(axis=0) + c[i])
        closed = np.where(arc[-1,:,start], prev, inf)
        last = int(np.argmin(closed))
        if closed[last] == inf:
            continue
        conditional[start] = int(closed[last])
        if closed[last] < best:
            best = closed[last]
            path = [last]
            for stage in reversed(trace):
                path.append(int(stage[path[-1]]))
            witness = path[::-1]
    if witness is None:
        return dict(status="INFEASIBLE", cost=None, choice=None, by_start=conditional)
    if not all(ok[i,j] and arc[i,j,witness[(i+1)%n]] for i,j in enumerate(witness)):
        raise ArithmeticError("Failed independent link readback")
    if sum(int(c[i,j]) for i,j in enumerate(witness)) != int(best):
        raise ArithmeticError("Inconsistent path objective")
    return dict(status="OPTIMAL", cost=int(best), choice=witness, by_start=conditional)
