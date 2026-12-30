"""Extrema, crossing references, constrained choices and short issue clocks."""

from pathlib import Path
from statistics import fmean
from random import Random
import pytest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from reference_center import reference_center
from path_limits import path_limits
from annual_issue import annual_issue


def test_crossing_references_are_not_one_constant_benchmark():
    z = reference_center([[0, 5, 10], [5, 10, 0], [10, 0, 5]])
    assert z["path"] == [5, 5, 5]
    assert z["status"] == "SCENARIO"
    assert z["mean_step_bound"] == 5
    assert z["worst_fixed_mae"] == pytest.approx(10 / 3)
    assert z["worst_terminal"] == 5
    assert z["minimum_unconstrained"] == [5, 5, 5]


@pytest.mark.parametrize("seed", range(24))
def test_brute_force_and_extreme_truth(seed):
    g = Random(seed)
    refs = [[g.randrange(21) for _ in range(41)] for j in range(2 + seed % 5)]
    cap = [None, 0, 1.5, 5, 12][seed % 5]
    z = reference_center(refs, bounds=(0, 20), primary_limit=cap)
    for t, p in enumerate(z["path"]):
        col = [r[t] for r in refs]
        can = [k / 2 for k in range(41) if cap is None or abs(k / 2 - col[0]) <= cap]
        optimum = min(max(abs(v - q) for q in col) for v in can)
        assert max(abs(p - q) for q in col) == optimum == z["worst_per_step"][t]
        assert z["minimum_unconstrained"][t] <= optimum
        for q in col:
            for y in (0.0, 20.0, q, g.random() * 20):
                assert abs(p - y) - abs(q - y) <= optimum + 1e-12
    assert z["worst_fixed_mae"] <= z["mean_step_bound"] + 1e-12
    for j, p in enumerate(refs):
        assert z["penalties"][j]["path"] == pytest.approx(
            fmean(abs(a - b) for a, b in zip(z["path"], p))
        )
    q = reference_center([p[:5] for p in refs], bounds=(0, 20), primary_limit=cap)
    assert all(
        z[k][:5] == q[k]
        for k in ("path", "worst_per_step", "minimum_unconstrained", "primary_displacement")
    )
    assert q["clipped_leads"] == [u for u in z["clipped_leads"] if u <= 5]
    assert refs == [[int(x) for x in p] for p in refs]


def test_infeasible_limits_stay_infeasible():
    paths = [[40.0, 40.0, 20.0], [30.0, 33.0, 20.0]]
    z = reference_center(paths, primary_limit=2.0)
    assert z["path"] == [38.0, 38.0, 20.0] and z["clipped_leads"] == [1, 2]
    assert z["worst_per_step"] == [8.0, 5.0, 0.0]
    assert path_limits(z["path"], paths, [2.0, 2.0])["status"] == "INCOMPATIBLE"
    assert reference_center(paths, primary_limit=0.0)["path"] == paths[0]
    assert reference_center([paths[1], paths[0]])["path"] == reference_center(paths)["path"]


def test_clock_changes_preserve_the_same_future_prefix():
    years = list(range(1960, 2025))
    values = [1 + j % 16 for j in years]
    opts = dict(origin=2011, comparable_since=1980, length=25, period=7)

    def emit(h, vals):
        raw = annual_issue(years, vals, [y + 2 for y in years], horizon=h, **opts)
        assert raw["status"] == "ISSUED" and raw["delay"] == 2
        return reference_center(
            [raw["forecasts"][m] for m in ("last", "mean5", "mean30", "cycle")], primary_limit=2.0
        )

    a = emit(41, values)
    assert a["path"][:5] == emit(5, values)["path"]
    assert emit(41, values[:50] + [-900] * 15) == a


def test_large_and_degenerate_examples():
    upper = 9.0e307
    z = reference_center([[upper] * 41, [0.0] * 41], bounds=[0.0, upper])
    assert z["worst_fixed_mae"] == upper / 2
    assert z["minimum_unconstrained"] == [upper / 2] * 41
    x = reference_center([[3.0], [3.0]])
    assert x["maximum"] == 0 and x["clipped_leads"] == [] and x["path"] == [3.0]


@pytest.mark.parametrize(
    "p,kw",
    [
        ([], {}),
        ([[1]], {}),
        ([[], []], {}),
        ([[0, 2], [0]], {}),
        ([[False], [1]], {}),
        ([[2], [-1]], {}),
        ([[0], [101]], {}),
        ([[2], [None]], {}),
        ([[2], [float("inf")]], {}),
        ([[1], [1]], dict(bounds=(0, 0))),
        ([[1], [2]], dict(primary_limit=True)),
        ([[1], [2]], dict(primary_limit=float("nan"))),
        ([[1], [2]], dict(primary_limit=-1)),
        ([{1}, [1]], {}),
        ([[2], [3]], dict(bounds=(-1e308, 1e308))),
    ],
)
def test_bad_input(p, kw):
    with pytest.raises(ValueError):
        reference_center(p, **kw)
