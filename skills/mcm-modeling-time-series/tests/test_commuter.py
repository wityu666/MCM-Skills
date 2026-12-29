"""Clock alignment, coverage and the absolute loss bound for a weekday forecast."""

from pathlib import Path
import math, random, sys
from statistics import mean, median
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from commuter import commuter_path


@pytest.mark.parametrize("w", range(7))
def test_weekday_calendar(w):
    x = [h + 1 + 90 * ((w + d) % 7 < 5) for d in range(28) for h in range(24)]
    s = commuter_path(x, w)
    assert s["path"] == x[:48] == s["reference"] == s["day_type"]
    assert s["adjustment"] == 1 and s["matched"] == 24
    assert s["kind_support"] == [8 if (w + h // 24) % 7 >= 5 else 20 for h in range(48)]
    assert s["support"] == [4] * 48


@pytest.mark.parametrize("w", range(7))
@pytest.mark.parametrize("miss", [0, 1, 29, 33])
def test_oracle_with_gaps(w, miss):
    g = random.Random(w * 928 + miss)
    x = [g.randint(0, 180) for i in range(672)]
    for i in g.sample(range(150, 672), miss):
        x[i] = None
    a = commuter_path(x, w)
    ref = [median(v for v in x[j::168] if v is not None) for j in range(48)]
    assert ref == a["reference"] and a["missing"] == miss
    for i in range(48):
        pool = [
            v
            for j, v in enumerate(x)
            if v is not None and j % 24 == i % 24 and ((w + j // 24) % 7 < 5) == ((w + i // 24) % 7 < 5)
        ]
        assert median(pool) == a["day_type"][i] and len(pool) == a["kind_support"][i]
    assert 0 <= a["shrink"] <= 1 and min(a["path"]) >= 0
    assert commuter_path([789] + x, w)["path"] == a["path"]
    assert commuter_path(x, w, relative_budget=0)["path"] == ref
    for scale in [1.0, 3.5]:
        d = commuter_path((None if v is None else v * scale for v in x), w)
        assert d["path"] == pytest.approx([v * scale for v in a["path"]])
    for truth in ([-80] * 48, [300] * 48, ref, [g.random() * 200 for i in range(48)]):
        loss = lambda p: mean(abs(u - v) for u, v in zip(truth, p))
        assert abs(loss(a["path"]) - loss(ref)) <= a["mae_penalty_bound"] + 1e-10
    assert a["mae_penalty_bound"] <= a["mae_penalty_limit"] + 1e-10
    assert a["mae_penalty_limit"] == pytest.approx(0.15 * mean(ref))


def test_zero_reference_stays_zero():
    x = [8] * 672
    for j in range(4):
        x[168 * j : 168 * j + 48] = [0] * 48
    r = commuter_path(x, 1)
    assert not any(r["path"]) and r["shrink"] == 0
    assert any(r["raw"])
    assert commuter_path([0] * 672, 5)["adjustment"] == 1


def test_adjustment_uses_common_positions():
    x = [10] * 672
    x[-24:] = [1000] * 24
    x[-6:] = [None] * 6
    s = commuter_path(x, 6)
    assert s["matched"] == 18 and s["adjustment"] == pytest.approx(1 + 0.15 * 0.75)
    x[6 * 24] = None
    s = commuter_path(x, 6)
    assert s["matched"] == 17 and s["adjustment"] == 1
    x = [10] * 672
    x[-24:] = [0] * 24
    assert commuter_path(x, 1)["adjustment"] == pytest.approx(1 - 0.15 * 0.55)
    x = [1] * 672
    for k in (6, 13, 20):
        x[k * 24 : (k + 1) * 24] = [0] * 24
    assert commuter_path(x, 1)["adjustment"] == 1


def test_no_supported_hour_is_an_error():
    x = [2] * 672
    x[47::168] = [None] * 4
    with pytest.raises(ValueError, match="weekday"):
        commuter_path(x, 4)
    with pytest.raises(ValueError, match="95"):
        commuter_path([2] * 638 + [None] * 34, 2)


@pytest.mark.parametrize("v", [True, False, math.inf, -math.inf, math.nan, -1, 1.5, "4", None, 7])
def test_weekdays_are_explicit(v):
    with pytest.raises(ValueError):
        commuter_path([2] * 672, v)


@pytest.mark.parametrize("v", [True, False, math.inf, -math.inf, math.nan, -1, "4", None])
def test_denied_scalar_inputs(v):
    with pytest.raises(ValueError):
        commuter_path([2] * 672, 0, relative_budget=v)
    if v is not None:
        with pytest.raises(ValueError):
            commuter_path([2] * 671 + [v], 6)


@pytest.mark.parametrize("x", [4, None, "0" * 672, b"0" * 672, [1] * 671, [1] * 7])
def test_no_short_or_string_inputs(x):
    with pytest.raises(ValueError):
        commuter_path(x, 0)
