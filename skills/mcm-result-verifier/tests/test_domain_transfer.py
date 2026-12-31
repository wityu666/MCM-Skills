"""Transfer checks never infer missing outcomes, valid zeros or a deployable oracle."""

from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from domain_transfer import domain_transfer

N = np.nan
X = [[1, 2, 3], [2, 4, 6]]
Y = [[1, 1, 2], [1, 2, 3]]
Z = [[2, 3, 4], [2, 4, 5]]


def test_crossings_and_excess():
    pred = [[0.6, 0.9, 1.1], [1.4, 2.4, 3.5]]
    first = [[1, 1, 2], [3, 3, 5]]
    second = [[0.55, 1.2, 1.2], [1.5, 4, 6]]
    ans = domain_transfer(["u", "v"], pred, [first, second])
    assert ans["primary"]["within_limit"] and not ans["strongest"]["within_limit"]
    assert ans["strongest"]["status"] == "EXCESS"
    np.testing.assert_allclose(ans["best_observed"], [[0.55, 1, 1.2], [1.5, 3, 5]])
    np.testing.assert_allclose(
        ans["primary"]["observed_mean"], [(0.6 + 1.4 / 3) / 2, 0.85, 0.625]
    )
    assert ans["strongest"]["exceeds"].sum() == 1
    assert ans["strongest"]["worst_observed"] == pytest.approx(0.6 / 0.55)
    assert ans["primary"]["worst_observed"] == pytest.approx(0.9)


def test_invariance_and_order_of_references():
    m = np.asarray(X, float)
    b = np.asarray(Y, float)
    c = np.asarray(Z, float)
    one = domain_transfer(["a", "b"], m, [b, c])
    scale = np.array([[1e-6], [1e7]])
    two = domain_transfer(["a", "b"], m * scale, [c * scale, b * scale])
    np.testing.assert_allclose(one["strongest"]["ratio"], two["strongest"]["ratio"])
    assert not np.allclose(one["primary"]["ratio"], two["primary"]["ratio"])


def test_allowance_has_exact_boundary():
    a = domain_transfer(["x"], [[3, 2, 3]], [[[2, 3, 4]], [[3, 4, 5]]], tolerance=0.5)
    assert a["primary"]["within_limit"] and a["primary"]["worse"][0, 0]
    assert not a["primary"]["exceeds"].any()
    assert a["primary"]["status"] == "WITHIN_LIMIT"


def test_unavailable_row_keeps_denominator():
    blank = [N] * 3
    a = domain_transfer(["x", "y"], [blank, Y[0]], [[blank, X[0]], [blank, Z[0]]])
    assert (a["scored"], a["planned"]) == (1, 2)
    assert (
        a["primary"]["status"] == "INCOMPLETE" and a["strongest"]["ratio_domains"] == 1
    )
    np.testing.assert_allclose(a["primary"]["observed_mean"], [1, 0.5, 2 / 3])
    assert not a["primary"]["within_limit"] and np.isnan(a["primary"]["max_ratio"][0])
    b = domain_transfer(["x"], [blank], [[blank], [blank]])
    assert (
        b["primary"]["status"] == "NO_DATA" and b["primary"]["worst_observed"] is None
    )
    assert np.isnan(b["primary"]["observed_mean"]).all()


def test_zero_reference_can_never_disappear():
    for y, status in [(0, "ZERO_TIE"), (1, "ZERO_REFERENCE_LOSS")]:
        t = domain_transfer(["a"], [[y, 0.0, 1.0]], [[[0, 1, 1]], [[1, 1, 1]]])
        r = t["strongest"]
        assert np.isnan(r["ratio"][0, 0]) and not r["within_limit"]
        assert r["zero_tie"][0, 0] == (not y)
        assert r["zero_loss"][0, 0] == bool(y)
        assert r["status"] == status and r["ratio_domains"] == 0


def test_one_component_breaks_the_limit():
    a = domain_transfer(
        ["z"], [[0.1, 0.2, 1.1]], [[[1.0, 1.0, 1.0]], [[1.0, 1.0, 1.0]]]
    )
    assert a["primary"]["exceeds"].tolist() == [[False, False, True]]
    assert a["strongest"]["max_ratio"][0] > 1.0


def test_near_overflow_and_vanishing_reference():
    big = np.finfo(float).max
    y = domain_transfer(["a", "b"], [[big] * 3] * 2, [[[1] * 3] * 2, [[big] * 3] * 2])
    np.testing.assert_array_equal(y["primary"]["observed_mean"], [big] * 3)
    with pytest.raises(ValueError):
        domain_transfer(["a"], [[1e300] * 3], [[[1e-30] * 3], [[1.0] * 3]])


@pytest.mark.parametrize(
    "override",
    [
        dict(domains="AB"),
        dict(domains=["a", "a"]),
        dict(domains=["a"]),
        dict(domains=["a", "b "]),
        dict(domains={"x", "z"}),
        dict(domains=["x", "a\nb"]),
        dict(candidate=[[1, 2], [3, 4]]),
        dict(candidate=[[1, True, 3], [0, 0, 1]]),
        dict(candidate=[[-1, 2, 3], [0, 0, 1]]),
        dict(candidate=[[np.inf, 1, 1], [0, 0, 1]]),
        dict(candidate=[[1, N, 1], [2, 2, 2]]),
        dict(candidate=[[N, N, N], [0, 0, 1]]),
        dict(references=[Z]),
        dict(references=[Y, [Z[0]]]),
        dict(references=[Z, [[N] * 3] * 2]),
        dict(tolerance=True),
        dict(tolerance=np.inf),
        dict(tolerance=-1),
        dict(tolerance="0.1"),
    ],
)
def test_bad_rows_rejected(override):
    with pytest.raises(ValueError):
        domain_transfer(
            **(dict(domains=["a", "b"], candidate=X, references=[Y, Z]) | override)
        )
