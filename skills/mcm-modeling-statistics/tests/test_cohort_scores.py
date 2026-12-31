from pathlib import Path
import sys
import pytest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from cohort_scores import cohort_scores


def inputs():
    c = np.array([[j, j % 2, i, i - 1, i + 1, i + 2] for i in range(4) for j in range(3 + i)])
    y = c[:, 0] % 3 + 1
    a = np.eye(3)[y - 1]
    return dict(
        clock=c,
        outcomes=y,
        baseline=0.5 * a + 0.5 / 3,
        candidate=0.9 * a + 0.1 / 3,
        development=[100, 101],
        scored_at=5,
        roster=c[:, [0, 2]].copy(),
    )


def test_perfect_prediction_and_sparse_alternative():
    d = inputs()
    d["candidate"] = np.eye(3)[d["outcomes"] - 1]
    s = cohort_scores(**d)
    assert s["candidate_loss"] == 0 and s["wins"] == 4
    assert s["baseline_loss"] == pytest.approx(1 / 6)
    assert s["status"] == "CONSISTENT_GAIN" and all(t > 0 for t in s["gains"].values())
    d["tolerance"] = 0.2
    assert cohort_scores(**d)["status"] == "RETAIN"
    d["baseline"] = d["candidate"]
    assert all(abs(t) < 1e-13 for t in cohort_scores(**d)["gains"].values())


def test_independent_omissions_and_assignment():
    d = inputs()
    rng = np.random.default_rng(2217)
    n = len(d["outcomes"])
    d["candidate"] = rng.dirichlet([1.0, 2.0, 3.0], n)
    d["baseline"] = rng.dirichlet([2.0, 4.0, 1.0], n)
    d["roster"] = d["roster"][::-1]
    s = cohort_scores(**d)
    q = d["clock"]

    def brier(p):
        return 1.0 + np.sum(p * p, axis=1) - 2 * p[np.arange(n), d["outcomes"] - 1]

    delta = brier(d["baseline"]) - brier(d["candidate"])
    for j, k in enumerate(("without_unit", "without_group", "without_date")):

        def avg(skip):
            keep = q[:, j] != skip
            return np.mean([delta[keep & (q[:, 2] == u)].mean() for u in set(q[keep, 2])])

        assert s["gains"][k] == pytest.approx(min(avg(v) for v in set(q[:, j])))
    assert s["gains"]["row"] == pytest.approx(delta.mean())
    assert s["gains"]["unit"] == pytest.approx(
        np.mean([delta[q[:, 0] == u].mean() for u in set(q[:, 0])])
    )


def test_no_evidence_if_timepoint_empts():
    d = inputs()
    d["clock"][:, 1] = (d["clock"][:, 0] > 2).astype(int)
    z = cohort_scores(**d)
    assert z["wins"] == 4 and z["gains"]["without_group"] is None and z["status"] == "RETAIN"
    for k in ("clock", "roster", "baseline", "candidate", "outcomes"):
        d[k] = d[k][:1]
    r = cohort_scores(**d)
    assert {"without_date", "without_unit", "few_dates"} <= set(r["failures"])


@pytest.mark.parametrize(
    "error",
    [
        "early",
        "leak",
        "release",
        "wrong_year",
        "overlap",
        "wrong_group",
        "prob",
        "test_in_train",
        "uneven",
        "drop",
        "label",
        "extra",
        "duplicate",
        "flag",
        "missing",
        "tolerance",
        "negative",
        "time",
        "mindates",
    ],
)
def test_mismatches(error):
    x = inputs()
    if error == "early":
        x["scored_at"] = 3
    if error == "leak":
        x["clock"][0, 3] = 3
    if error == "release":
        x["clock"][0, 5] = 0
    if error == "wrong_year":
        x["clock"][0, 4] = 2
    if error == "overlap":
        x["clock"][:, 4] += 1
    if error == "wrong_group":
        x["clock"][0, 1] = 1
    if error == "prob":
        x["candidate"][0, 0] += 0.04
    if error == "test_in_train":
        x["development"] = [0]
    if error == "uneven":
        x["baseline"] = x["baseline"][:-1]
    if error == "drop":
        x["roster"] = x["roster"][1:]
    if error == "label":
        x["outcomes"][2] = 0
    if error == "extra":
        x["roster"][-1, 0] = 123
    if error == "duplicate":
        x["clock"][0] = x["clock"][1]
    if error == "flag":
        x["outcomes"] = np.ones(len(x["clock"]), bool)
    if error == "missing":
        x["candidate"][0, 1] = np.nan
    if error == "tolerance":
        x["tolerance"] = np.inf
    if error == "negative":
        x["candidate"][0] = [0.15, -0.15, 1.0]
    if error == "time":
        x["scored_at"] = True
    if error == "mindates":
        x["minimum"] = 1
    with pytest.raises(ValueError):
        cohort_scores(**x)
