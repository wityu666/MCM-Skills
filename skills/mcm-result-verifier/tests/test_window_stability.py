"""An isolated run of nearly identical forecast origins can dominate validation."""
import csv
import json
import math
import random
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(HERE))
from forecast_stability import _overlap_check, evaluate, FIELDS


@pytest.mark.parametrize("spacing", [1,2,5,12])
@pytest.mark.parametrize("h", [1,2,5,19,24,1000])
def test_sparse_closed_right_windows_against_direct_enumeration(spacing,h):
    rng=random.Random(9281+spacing+h)
    origins=sorted({0, -spacing} | {spacing*rng.randint(1,34) for _ in range(18)})
    vals=[rng.uniform(-2000,2000) for _ in origins]
    actual=_overlap_check(origins,vals,h)
    means=[]
    counts=[]
    for x in origins:
        col=[v for y,v in zip(origins,vals) if x+h<=y or y+h<=x]
        counts.append(len(vals)-len(col))
        means.append(math.fsum(col)/len(col) if col else None)
    assert actual["max_origins_removed"]==max(counts)
    if None in means:
        assert actual["min_without_window"] is None and actual["critical_window"] is None
    else:
        assert actual["min_without_window"]==pytest.approx(min(means))
        assert means[origins.index(actual["critical_window"])]==pytest.approx(min(means))


def data():
    # Gains +3,+3,+3,-1,-1. Each single deletion has positive average.
    # Each of the first three windows removes all three successes. Ties use the first origin.
    result=[]
    for o in (0,1,2,5,9,12):
        result.append(dict(unit="a",origin=o,available=o,target=o+3,released=o+3,
                           role="validation" if o<12 else "test",actual=0,
                           baseline=3 if o<=2 else 0,candidate=0 if o<=2 else 1))
    return result


def test_overlapping_cluster_can_reverse_the_conclusion():
    rows=data()
    a=evaluate(rows,locked_at=12,weights=[0,1])["by_horizon"][0]
    b=evaluate(rows,locked_at=12,weights=[0,1],require_window_robustness=True)["by_horizon"][0]
    d=a["validation"][1]["diagnostic"]
    assert d["min_without"]==1 and d["min_without_window"]==-1
    assert d["max_origins_removed"]==3 and d["critical_window"]==0
    assert d["nonoverlap_chain"]==3 and d["overlapping"]
    assert a["weight"]==1 and b["weight"]==0
    assert b["validation"][-1]["reasons"]==["WINDOW_OMISSION_UNSTABLE"]
    assert b["selected_minus_candidate_mae"]==-1
    rows[-1]["actual"]=10
    c=evaluate(reversed(rows),locked_at=12,weights=[1,0],require_window_robustness=True)["by_horizon"][0]
    assert b["predictions"]==c["predictions"] and b["validation"]==c["validation"]
    assert c["selected_minus_candidate_mae"]==1


def test_no_disjoint_denominator():
    r=evaluate(data()[:3],locked_at=5,require_window_robustness=True)
    assert r["status"]=="NO_TEST_ROWS"
    v=r["by_horizon"][0]["validation"][-1]
    assert v["diagnostic"]["min_without_window"] is None
    assert "NO_DISJOINT_REMAINDER" in v["reasons"]


def test_same_origin_is_one_vote_across_unequal_units():
    rows=data()
    rows+=[dict(rows[0],unit='other'+str(i)) for i in range(9)]
    r=evaluate(rows,locked_at=12,require_window_robustness=True)
    final=r["by_horizon"][0]["validation"][-1]["diagnostic"]
    assert final["min_without_window"]==-1 and final["critical_window"]==0 and final["origins"]==5
    assert final["row_gain"]>final["origin_gain"]


def test_no_partial_overlap_at_exact_boundary_and_cancellation():
    d=_overlap_check([0,3,6],[2.0,2.0,2.0],3)
    assert d["max_origins_removed"]==1 and d["min_without_window"]==2.0
    a=_overlap_check([0,1,2,8],[1e19,3.,-1e19,1e20],3)
    assert a["min_without_window"]==1. and a["critical_window"]==8
    r=evaluate([dict(v,baseline=1,candidate=0)for v in data()],locked_at=12,require_window_robustness=True)
    assert r["by_horizon"][0]["weight"]==1.0


@pytest.mark.parametrize("v",[None,0,1,"True",[],{}])
def test_explicit_flag(v):
    with pytest.raises(ValueError):
        evaluate(data(),locked_at=12,require_window_robustness=v)


def test_command_line_with_paired_data(tmp_path):
    p=tmp_path/'monthly.csv'
    with p.open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(data())
    s=subprocess.check_output([sys.executable,'-B',str(HERE/'forecast_stability.py'),str(p),
        '--locked-at','12','--require-window-robustness','--weights','0','1'],text=True)
    value=json.loads(s)
    assert value["require_window_robustness"] is True and value["by_horizon"][0]["weight"]==0
