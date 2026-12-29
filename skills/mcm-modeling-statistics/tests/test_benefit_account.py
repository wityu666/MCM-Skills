import math
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from benefit_account import benefit_account


def test_named_denominator():
    result = benefit_account([40, 60], [0.3, 0.7], [0.15, -0.05], [25000, 75000])
    assert result["difference"] == pytest.approx(3) and result["per_assigned"] == pytest.approx(0.03)
    assert result["per_cost_unit"] == pytest.approx(30)
    assert result["post"] == pytest.approx([0.45, 0.65])
    assert result["causal_estimate"] is False
    assert result["status"] == "CONDITIONAL"
    assert benefit_account([0], [0.1], [0.1], [20])["per_assigned"] is None
    assert benefit_account([100], [0.5], [0.03], [100], unit=1000)["per_cost_unit"] == pytest.approx(30)


@pytest.mark.parametrize(
    "j,v",
    [
        (0, [1.5]),
        (0, [-1]),
        (0, [False]),
        (1, [1.1]),
        (1, [None]),
        (1, [math.inf]),
        (2, [-0.7]),
        (2, [0.8]),
        (2, [math.nan]),
        (2, []),
        (3, [-5]),
        (3, [0]),
        (3, [1, 2]),
    ],
)
def test_invalid(j, v):
    args = [[10], [0.4], [0.1], [3]]
    args[j] = v
    with pytest.raises(ValueError):
        benefit_account(*args)
