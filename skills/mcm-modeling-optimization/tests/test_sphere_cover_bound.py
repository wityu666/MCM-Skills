from pathlib import Path
import itertools, sys
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from sphere_cover_bound import sphere_cover_bound

S = [[0, 0, 0, 0, 0, 0]]
P = [[0, 0, 0, 1]]


def test_simple_prices():
    for a in [1, 2, 10, 500]:
        assert sphere_cover_bound(a, S, [], P)["cap"] == 1
        assert sphere_cover_bound(a, [], S, P)["cap"] == 8
        assert sphere_cover_bound(a, S, S, P)["cap"] == 8
        assert sphere_cover_bound(a, [], [], P)["cap"] == 0
        z = sphere_cover_bound(a, [], S, [[2 * a, 0, 0, 1]])
        assert z["status"] == "NO_BOUND" and z["cap"] is None
        assert not z["outer_coverage_verified"]
    q = sphere_cover_bound(2, [[-1, -1, -1, 1, 1, 1]], [], P)
    assert q["min_prices"] == [5, None] and q["denominator"] == 40
    assert sphere_cover_bound(2, [[-2, -2, -2, 2, 2, 2]], [], P)["cap"] is None


def test_cannot_exclude_any_discrete_witness():
    # Four centers of a regular tetrahedron; 2r <= distance on each edge.
    a = np.array([[2, 2, 2], [2, -2, -2], [-2, 2, -2], [-2, -2, 2]])
    sites = np.column_stack((a, [1, 1, 1, 1])).tolist() + [[0, 0, 0, 7]]
    b = sphere_cover_bound(2, np.column_stack((a, a)), [], sites)
    assert b["cap"] >= 4
    # Every subset with mixed radii on a line. Sites include tangencies.
    for r in [2, 10, 50, 160, 2000]:
        x = np.array([-3 * r, 0, 3 * r])
        c = np.column_stack([x, np.zeros((3, 2), dtype=int)])
        boxes = np.hstack([c, c])
        z = np.vstack([c, [[r, 0, 0], [r - 1, 0, 0], [-r + 1, 0, 0]]])
        for i, wt in enumerate([1, 7, 32]):
            price = np.column_stack([z, np.array([wt, wt, wt, 1, 9, i + 1])])
            q = sphere_cover_bound(r, boxes[[0, 2]], boxes[1:2], price)
            assert q["cap"] >= 10
            assert q["numerator"] >= q["cap"] * q["denominator"]


@pytest.mark.parametrize(
    "args",
    [
        (0, S, [], P),
        (True, S, [], P),
        (2.1, S, [], P),
        (2049, [], S, P),
        (10, S, S, []),
        (2, [[1, 0, 0, -1, 0, 0]], [], P),
        (3, [[1, 2, 3]], [], P),
        (2, S, S, [[0, 0, 1, 0]]),
        (2, S, S, [[0, 0, 1, -2]]),
        (2, S, S, [[0, 0, 0, 2**52]]),
        (2, S, [], [[1.0, 0.0, 1.0, 1.0]]),
        (2, S, [], [[2, 0, True, 1]]),
    ],
)
def test_bad_certificate(args):
    with pytest.raises(ValueError):
        sphere_cover_bound(*args)
