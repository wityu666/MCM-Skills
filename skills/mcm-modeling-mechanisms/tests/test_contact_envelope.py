from pathlib import Path
import sys, math, itertools
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from contact_envelope import contact_envelope


def scene(**kw):
    a = dict(
        apex=(7.0, 8.0),
        curvature=(0.1, 0.2),
        obstacle=(0.5, 6.0),
        footprint=(1.0, 1.0),
        shifts=(0.5, 0.5),
        limits=(1.0, 8.0, 4.0),
        cells=(0.5, 10, 1.6, 3.0, 0.6),
    )
    return contact_envelope(**(a | kw))


def test_extremes_are_attained():
    v = scene()
    cases = [math.sqrt((a - 5.0) / k) for a, k in itertools.product([7.0, 8.0], [0.1, 0.2])]
    assert v["first"] == min(cases) and v["last"] == max(cases)
    assert v["clearance"] == pytest.approx(0.95)
    assert v["feasible"] and v["work_margin"] == pytest.approx(2.0)
    assert v["span"] == pytest.approx(max(cases) - min(cases) + 2.0)
    assert v["count"] == 4 * 10 * math.ceil(2 * v["span"])
    assert scene(coupling=1.0)["failures"] == ["work"]
    assert scene(coupling=0.8)["feasible"]
    assert scene(obstacle=(1.0, 7.0))["failures"] == ["obstacle"]
    assert scene(obstacle=(3.0, 2.0))["failures"] == ["offset"]
    assert scene(limits=(1.0, 4.0, 2.0))["failures"] == ["height", "peak"]
    assert scene(cells=(0.5, 14, 1.6, 3.0, 0.6))["status"] == "NO_DESCENDING_CONTACT"


@pytest.mark.parametrize(
    "kw",
    [
        dict(coupling=-0.1),
        dict(coupling=1.01),
        dict(curvature=(0.5, 0.1)),
        dict(apex=[None]),
        dict(cells=(1.0, 5.0, 2.0, 3.0, 0.5)),
        dict(cells=(1.0, 5, 2.0, 3.0, 0.5)),
        dict(shifts=(-0.1, 0.0)),
        dict(limits=(1.0, 8.0, float("nan"))),
        dict(footprint=(False, 1.0)),
        dict(cells=(0.5, True, 1.0, 3.0, 0.6)),
        dict(obstacle=(0.5, -1.0)),
        dict(footprint=(0.5, 0.0)),
        dict(curvature=(0.0, 0.4)),
        dict(cells=(0.5, 3, 1.0, 3.0, 1.2)),
        dict(shifts=(1.0,)),
        dict(shifts={1.0, 2.0}),
        dict(cells=(0.5, 2**53, 1.0, 3.0, 0.6)),
    ],
)
def test_reject_input(kw):
    with pytest.raises(ValueError):
        scene(**kw)
