"""Exact bounds for a small, symmetric minimum-separation labeling problem.

Use only for a finite graph with one positive integer label per vertex.
A pair gap of zero means reuse is allowed. Minimize the largest label,
including unused slots. A cutoff returns a feasible witness and a lower
bound. It never certifies that the last attempted span is impossible.
"""

from numbers import Integral


def _integer(v):
    if isinstance(v, bool) or not isinstance(v, Integral) or not 0 <= v < 2**50:
        raise ValueError("Use nonnegative exact integer gaps and counts")
    return int(v)


def _matrix(a):
    if isinstance(a, (str, bytes, set, frozenset, dict)):
        raise ValueError("Pass a square, symmetric, ordered table")
    rows = []
    for r in a:
        if isinstance(r, (str, bytes, set, frozenset, dict)):
            raise ValueError("Use ordered rows")
        rows.append(tuple(_integer(w) for w in r))
    n = len(rows)
    if not 1 <= n <= 64 or any(len(r) != n for r in rows):
        raise ValueError("Use 1 to 64 vertices with a full separation matrix")
    if any(rows[i][i] or any(rows[i][j] != rows[j][i] for j in range(i)) for i in range(n)):
        raise ValueError("Require zero diagonal and symmetric gaps")
    if max(map(max, rows)) * n >= 2**50:
        raise ValueError("Scale labels to an exact common integer unit")
    return rows


def _tree(g):
    """A sorted label order contains a spanning tree. Zero-cost edges count."""
    costs = list(g[0])
    unplaced = set(range(1, len(g)))
    total = 0
    while unplaced:
        i = min(unplaced, key=lambda j: (costs[j], j))
        unplaced.remove(i)
        total += costs[i]
        for j in unplaced:
            costs[j] = min(costs[j], g[i][j])
    return total


def label_span(gaps, *, budget=100000):
    """Branch on nondecreasing label orders. Work is limited by visited nodes.

    For a fixed order, assigning the earliest compatible label is optimal
    by induction. All orientations are represented, including ties. No
    all-different constraint is implicit on a zero-gap pair. Python vertex
    indices are zero-based. No geometry or wraparound is inferred here.
    """
    g = _matrix(gaps)
    n = len(g)
    cap = _integer(budget)
    if not 1 <= cap <= 10_000_000:
        raise ValueError("Use a positive node budget at most ten million")
    root = 1 + max(max(map(max, g)), _tree(g))
    order = sorted(range(n), key=lambda j: (-sum(g[j]), j))
    best = [0] * n
    for p, j in enumerate(order):
        best[j] = max((best[i] + g[i][j] for i in order[:p]), default=1)
    high = max(best)
    nodes = 0
    cutoff = False
    prefix = [0] * n

    def extend(todo, need, last):
        nonlocal high, best, nodes, cutoff
        if high == root or cutoff:
            return
        if nodes == cap:
            cutoff = True
            return
        nodes += 1
        if not todo:
            if last < high:
                best = prefix.copy()
                high = last
            return
        if max(need[j] for j in todo) >= high:
            return
        for j in todo:
            val = max(last, need[j])
            if val >= high:
                continue
            tail = [i for i in todo if i != j]
            other = need.copy()
            for i in tail:
                other[i] = max(need[i], val + g[i][j])
            prefix[j] = val
            extend(tail, other, val)
            if cutoff or high == root:
                return

    extend(order, [1] * n, 1)
    slack = [abs(best[i] - best[j]) - g[i][j] for i in range(n) for j in range(i)]
    if min(best) != 1 or (slack and min(slack) < 0) or root > high:
        raise ArithmeticError("Failed independent witness or bound check")
    return dict(
        status="BOUNDED" if cutoff else "OPTIMAL",
        lower=root if cutoff else high,
        upper=high,
        labels=best,
        visited=nodes,
        budget=cap,
        initial_lower=root,
        used=len(set(best)),
        pairs=len(slack),
        min_slack=min(slack) if slack else None,
    )


def periodic_check(tile, offsets):
    """Check a periodic labeling on all of Z² for a supplied finite offset list.

    For each (di,dj,gap), test every residue class including seams. The
    caller must prove that the offsets exhaust the geometric constraint.
    Returning a construction never proves minimality over all labelings.
    """

    def row(x):
        if isinstance(x, (str, bytes, dict, set, frozenset)):
            raise ValueError("Use an ordered numeric array")
        return list(x)

    t = [[_integer(v) for v in row(r)] for r in row(tile)]
    if not t or not t[0] or any(len(r) != len(t[0]) or min(r) < 1 for r in t):
        raise ValueError("Use a nonempty rectangular tile of positive labels")
    m, n = len(t), len(t[0])
    disp = []
    for r in row(offsets):
        a = row(r)
        if (
            len(a) != 3
            or any(isinstance(x, bool) or not isinstance(x, Integral) or abs(x) >= 2**50 for x in a)
            or a[:2] == [0, 0]
        ):
            raise ValueError("Use (integer row shift, column shift, nonnegative gap)")
        disp.append((int(a[0]), int(a[1]), _integer(a[2])))
    if not disp:
        raise ValueError("List all required displacements")
    first = None
    bad = 0
    for i in range(m):
        for j in range(n):
            for di, dj, required in disp:
                other = t[(i + di) % m][(j + dj) % n]
                actual = abs(t[i][j] - other)
                if actual < required:
                    bad += 1
                    if first is None:
                        first = [i, j, di, dj, required, actual]
    return dict(
        valid=bad == 0,
        checked=m * n * len(disp),
        violations=bad,
        first=first,
        maximum=max(map(max, t)),
        used=len({v for r in t for v in r}),
    )
