"""Independent loss, extension, availability and cap checks for the annual combination."""

from pathlib import Path
from math import sqrt, exp, fsum
from statistics import fmean
import sys
import random
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from annual_blend import annual_blend
from anchored_share import anchored_share
from prefix_guard import prefix_guard
from balanced_share import balanced_share
from stable_paths import annual_path
from share_guard import share_guard


@pytest.mark.parametrize("n", [1, 4, 8, 9, 11, 12, 19, 20, 30, 37, 57])
@pytest.mark.parametrize("kind", ["constant", "shocks", "season", "drift"])
def test_blend_properties(n, kind):
    g = random.Random(n)
    x = dict(
        constant=[30] * n,
        shocks=[100 * g.random() for _ in range(n)],
        season=[40 + i % 3 * 20 for i in range(n)],
        drift=list(range(n)),
    )[kind]
    period = 3 if kind == "season" and n >= 3 else None
    v = annual_blend(iter(x), 41, period=period)
    u = annual_blend(x, 5, period=period)
    assert u["path"] == v["path"][:5] and u["weights"] == v["weights"]
    assert v["validation"] == u["validation"]
    assert v["origin"] == n - 1 and v["n"] == n
    assert all(
        f["last_label"] <= n - 1
        and 0 < f["steps"] <= 16
        and f["origin"] + f["steps"] == f["last_label"]
        for f in v["validation"]
    )
    assert fsum(v["weights"]) == pytest.approx(1) and min(v["weights"]) >= 0
    assert 0 <= min(v["path"]) <= max(v["path"]) <= 100
    assert len(v["methods"]) == len(v["weights"]) == 6 + (period is not None)
    if n <= 8:
        assert not v["validation"] and v["relative_loss"] is None
        assert v["status"] == "NO_INTERNAL_VALIDATION"
        assert v["path"] == anchored_share(x, 41)["path"]
    else:
        assert v["status"] == "CANDIDATE"
    if kind == "constant":
        assert v["path"] == [30] * 41
    scaled = annual_blend([t / 100 for t in x], 41, bounds=(0, 1), period=period)
    assert [t * 100 for t in scaled["path"]] == pytest.approx(v["path"], abs=1e-9)
    limited = annual_blend(x, 41, period=period, point_limit=0.75)
    assert limited["weights"] == v["weights"]
    y = [g.uniform(-20, 120) for _ in range(41)]
    over = [abs(a - b) - abs(x[-1] - b) for a, b in zip(limited["path"], y)]
    assert max(over) <= limited["point_bound"] + 1e-11 <= 0.75 + 2e-11
    assert fmean(over) <= limited["mae_penalty_bound"] + 1e-11
    assert over[-1] <= limited["endpoint_penalty_bound"] + 1e-11
    assert annual_blend(x, 5, point_limit=0)["path"] == [x[-1]] * 5


def test_known_cycle_and_exact_historical_losses():
    x = [1.0, 3.0, 79.0, 95.0] * 9
    z = annual_blend(x, 11, period=4)
    assert z["relative_loss"][-1] == 0 and z["weights"][-1] > 0.9
    losses = [[] for _ in z["methods"]]
    for i in range(8, len(x), 2):
        p = x[:i]
        y = x[i : i + 16]
        h = len(y)
        weight = sqrt(h) * exp(-len(x[i:]) / 15)
        expected = [
            [p[-1]] * h,
            anchored_share(p, h)["path"],
            prefix_guard(p, h)["path"],
            *[[fmean(p[-n:])] * h for n in (5, 10, 30)],
            (p[-4:] * h)[:h],
        ]
        for col, path in zip(losses, expected, strict=True):
            col.append(weight * fmean(abs(a - b) for a, b in zip(y, path)))
    total = list(map(fsum, losses))
    assert z["relative_loss"] == pytest.approx([v / fmean(total) for v in total])
    assert annual_blend(x, 6, period=len(x))["status"] == "NO_INTERNAL_VALIDATION"


@pytest.mark.parametrize("k", [0, 1, 2.0, False, 40, "2"])
def test_invalid_period(k):
    with pytest.raises(ValueError):
        annual_blend([1.0, 2.0, 1.0, 2.0], 4, period=k)


@pytest.mark.parametrize(
    "method", [annual_path, share_guard, prefix_guard, anchored_share, balanced_share, annual_blend]
)
@pytest.mark.parametrize("x", [{0, 1, 2}, {0: 20, 1: 30}, frozenset(range(10)), [1, None], [True, 4]])
def test_never_coerce_unordered_or_incomplete_series(method, x):
    with pytest.raises(ValueError):
        method(x, 5)
