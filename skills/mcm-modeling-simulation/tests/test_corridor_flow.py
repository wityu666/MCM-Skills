from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from corridor_flow import corridor_flow


def run(**kw):
    x = np.zeros((60, 2))
    x[0, 0] = 2
    inputs = dict(sections=[[1, 2, 0.5, 0], [1, 2, 0, 0]], entries=x, step_seconds=60, share=0.5)
    return corridor_flow(**(inputs | kw))


def test_free_pulse_ledger():
    p = run()
    assert p["mean_headway"] == pytest.approx(1.6)
    assert p["capacity"].tolist() == pytest.approx([4500.0, 4500.0])
    assert p["exits"].sum(0).tolist() == [1.0, 1.0]
    assert p["resident"][:4].tolist() == [[0.0, 0.0], [2.0, 0.0], [0.0, 1.0], [0.0, 0.0]]
    assert (
        p["status"] == "DRAINED"
        and p["remaining"] == 0
        and p["average_delay_minutes"] == pytest.approx(0)
    )
    assert not p["backpressure"].any()
    assert run(link=0)["mean_headway"] == 1.8
    assert run(pair=0)["mean_headway"] == 1.8
    assert run(pair=0.5)["mean_headway"] == pytest.approx(1.4)
    assert run(entries=[[2, 0]])["average_delay_minutes"] is None
    assert run(entries=[[0, 0]])["average_delay_minutes"] is None


def test_unobserved_backlog_and_spill():
    x = np.zeros((400, 2))
    x[:25, 0] = 100
    x[:12, 1] = 18
    p = run(entries=x, sections=[[1, 3, 0.95, 0], [1, 1, 0, 0.1]], speeds=[60, 15], jam=120)
    assert p["backpressure"].any()
    assert p["fundamental_limit"][1] < p["capacity"][1]
    assert p["queues"].max() > 0 and p["average_delay_minutes"] > 0
    assert p["exits"].sum() == pytest.approx(x.sum(), abs=1e-6)
    assert p["max_balance_error"] < 1e-8
    assert p["status"] == "DRAINED"
    assert np.allclose(
        p["resident"][1:].sum(1) + p["queues"][1:].sum(1), np.cumsum((x - p["exits"]).sum(1)), atol=1e-8
    )


@pytest.mark.parametrize(
    "options",
    [
        dict(share=-0.1),
        dict(share=0.9, pair=0.3),
        dict(share=0.2, pair=0.3),
        dict(link=1.1),
        dict(entries=[[1, True]]),
        dict(speeds=[60.0, False]),
        dict(step_seconds=61),
        dict(share=True),
        dict(entries=[1, 2]),
        dict(sections=[[1.0, 1.2, 0.1, 0], [1.0, 1, 0, 0]]),
        dict(sections=[[1.0, 1, 0.5, 0], [1.0, 1, 0.1, 0]]),
        dict(entries=[[1, 2, 3]]),
        dict(jam=-2),
        dict(headways=(0.0, 2.0)),
        dict(speeds=(60.0, -10.0)),
        dict(entries=[[np.inf, 1]]),
        dict(entries=[[-1, 1]]),
        dict(entries=[[False, True]]),
        dict(pair=float("nan")),
    ],
)
def test_check_stream(options):
    with pytest.raises(ValueError):
        run(**options)
