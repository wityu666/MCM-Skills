import json
import math
import sys
from pathlib import Path
from fractions import Fraction
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from report_odds import report_odds


@pytest.mark.parametrize("p", [0, 0.001, 0.5, 0.95, 1])
def test_full_contingency_table(p):
    z = report_odds(0.1, 0.75, 0.05, 0.9, p, comparisons=10)
    assert z["false_positive"] == pytest.approx(0.12)
    assert z["non_source_odds"]["value"] == pytest.approx(12 / 88)
    true = p * 0.9
    false = (1 - p) * 0.12
    assert z["wrong_given_positive"] == pytest.approx(false / (true + false))
    assert z["posterior_wrong_odds"]["state"] == ("INFINITE" if not p else "FINITE")
    assert z["independent_any"] is None and z["any_non_source"] == pytest.approx([0.12, 1])
    json.dumps(z, allow_nan=False)


def test_search_not_single_case():
    a = report_odds(1e-21, 1, 0, 0.6, 0.02, comparisons=10**7, independent=True)
    assert abs(a["independent_any"] / 1e-14 - 1) < 1e-12
    assert a["wrong_given_positive"] == report_odds(1e-21, 1, 0, 0.6, 0.02)["wrong_given_positive"]
    b = report_odds(0.2, 1, 0, 1, 0.8, comparisons=5, independent=True)
    assert b["independent_any"] == pytest.approx(float(1 - Fraction(4, 5) ** 5))
    c = report_odds(0, 1, 0, 0, 1)
    assert c["positive_mass"] == 0 and c["wrong_given_positive"] is None
    assert c["posterior_wrong_odds"] == dict(state="UNDEFINED", value=None)
    d = report_odds(1, 1, 1, 0, 0.3)
    assert d["non_source_odds"]["state"] == "INFINITE" and d["independent_any"] == 1


@pytest.mark.parametrize("p", [None, True, math.inf, math.nan, -1, 1.001])
def test_probabilities(p):
    for j in range(5):
        x = [0.2] * 5
        x[j] = p
        with pytest.raises(ValueError):
            report_odds(*x)


@pytest.mark.parametrize(
    "options", [dict(comparisons=k) for k in (-1, 0, 2.5, True)] + [dict(independent="yes")]
)
def test_invalid_search(options):
    with pytest.raises(ValueError):
        report_odds(0.3, 0.5, 0, 0.8, 0.01, **options)
