import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from gapped_hours import gapped_hours
from phase_bridge import phase_bridge


@pytest.mark.parametrize("gaps", [0, 1, 4, 20, 30, 33])
@pytest.mark.parametrize("budget", [0, 0.25, 0.5, 5])
def test_explicit_profile_and_bound(gaps, budget):
    rng = np.random.default_rng(gaps + 23)
    x = rng.uniform(0, 44, size=672)
    x[rng.choice(671, gaps, replace=False)] = np.nan
    seq = [float(z) if np.isfinite(z) else None for z in x]
    f = gapped_hours([77, 11] + seq, lower=0, budget=budget)
    phase = x.reshape(28, 24)
    d = 0.75 * np.nanmedian(phase, axis=0) + 0.25 * np.nanmean(phase, axis=0)
    old = phase_bridge(seq, floor=0)["previous"]
    raw = np.maximum(
        0, np.tile(d, 2) + np.exp(-np.arange(1, 49) / 18) * (x[-1] - (np.tile(d, 2) + d[-1]) / 2)
    )
    assert np.allclose(f["reference"], old)
    assert np.allclose(f["raw"], raw)
    assert f["missing"] == gaps and sum(f["support"]) == 672 - gaps
    assert f["history_start"] == 2 and f["origin"] == 673
    assert f["mae_penalty_bound"] <= f["mae_penalty_limit"] + 1e-11
    y = rng.normal(size=48) * 10
    assert np.abs(y - f["path"]).mean() <= np.abs(y - old).mean() + f["mae_penalty_bound"] + 1e-10


def test_structural_missingness_and_degenerate_series():
    x = [0] * 672
    assert gapped_hours(x)["path"] == [0] * 48
    x[0] = None
    assert gapped_hours(x)["support"][0] == 27
    x[0::24] = [None] * 28
    with pytest.raises(ValueError, match="phase"):
        gapped_hours(x)
    for a in (
        [0] * 671,
        [0] * 671 + [None],
        [None] * 34 + [2] * 638,
        [1] * 671 + [math.nan],
        [3] * 671 + [True],
        None,
        "0" * 672,
    ):
        with pytest.raises(ValueError):
            gapped_hours(a)


def test_input_units_and_zero_budget():
    x = np.random.default_rng(5).normal(size=800)
    a = gapped_hours(x)
    b = gapped_hours(2 * x + 5)
    assert np.allclose(2 * np.array(a["path"]) + 5, b["path"])
    assert gapped_hours(x, budget=0)["path"] == a["reference"]
    with pytest.raises(ValueError):
        gapped_hours(x, lower=0)


@pytest.mark.parametrize("bad", [-1, None, math.nan, math.inf, True])
def test_fail_closed(bad):
    with pytest.raises(ValueError):
        gapped_hours([0] * 672, budget=bad)
