import math
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from station_chain import station_chain


@pytest.mark.parametrize("c", [1, 2, 3, 6, 10])
@pytest.mark.parametrize("rho", [0, 0.1, 0.6, 0.9, 0.99])
def test_erlang_against_state_weights(c, rho):
    mu = 7
    rate = rho * c * mu
    a = rate / mu
    w = [a**j / math.factorial(j) for j in range(c + 1)]
    busy = w[-1] / (1 - rho)
    expected = busy / (sum(w[:-1]) + busy)
    r = station_chain(rate, [c], [mu])
    assert r["wait_probability"][0] == pytest.approx(expected)
    assert r["total"] == pytest.approx(1 / mu + expected / (c * mu - rate))
    other = station_chain(rate, [c], [mu], pooled=[False])
    assert other["total"] == pytest.approx(1 / (mu - rate / c))
    assert other["total"] >= r["total"] - 1e-10


def test_series_and_bottleneck():
    assert station_chain(3, [2, 3], [2, 1])["total"] is None
    assert station_chain(4, [2, 3], [2, 5])["status"] == "UNSTABLE"
    assert station_chain(0, [2, 1], [5, 2])["total"] == pytest.approx(0.7)
    assert station_chain(1200, [4, 3], [600, 1440])["total"] * 3600 == pytest.approx(9.08832766655)
    assert station_chain(900, [1000], [1])["total"] >= 1


@pytest.mark.parametrize(
    "a,c,m",
    [
        (-1, [1], [1]),
        (True, [1], [1]),
        (2, [1], [0]),
        (2, [1], [math.nan]),
        (2, [1, 2], [3]),
        (2, [], []),
        (1, [0.5], [1]),
        (1, [True], [1]),
    ],
)
def test_bad(a, c, m):
    with pytest.raises(ValueError):
        station_chain(a, c, m)
