from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from guarded_issue import guarded_issue


def fixture():
    keys = [(u,u,t,t+6) for t in range(0,25,6) for u in "abc"]
    rec = [dict(unit=u, region=g, origin=t, available=t-1, released=r, actual=[0.]*6,
                forecasts=dict(default=[4.]*6, strong=[2.]*6, alternative=[1.]*6))
           for u,g,t,r in keys if r<=25]
    current = [dict(unit=u, region=u, available=25,
                    forecasts=dict(default=[10.]*6, strong=[8.]*6, alternative=[9.]*6)) for u in "abc"]
    return dict(plan=keys, records=rec, current=current, references=["default","strong"],
                candidate="alternative", horizon=6, origin=25)


def test_all_past_evidence_and_new_predictions_are_distinct():
    d=fixture()
    r=guarded_issue(**d)
    assert r["status"]=="PASS" and r["choice"]=="alternative"
    assert r["planned"]==15 and r["pending"]==3 and r["audit"]["expected"]==12
    assert r["selected"] == {k:[9.]*6 for k in "abc"} and r["future_steps"]==(26,31)
    d["current"][0]["forecasts"]["alternative"][0]=-123.
    assert r["selected"]["a"][0]==9.
    assert guarded_issue(**d)["audit"]==r["audit"]


@pytest.mark.parametrize("case",["past","past_missing","current","strong","last","none","short","pending"])
def test_retain_as_a_panel(case):
    d=fixture()
    if case=="past":
        d["records"].pop()
    elif case=="past_missing":
        d["records"][0]["forecasts"].pop("strong")
    elif case=="current":
        d["current"][0]["forecasts"].pop("alternative")
    elif case=="strong":
        for z in d["records"]:
            z["forecasts"]["strong"]=[.9]*6
    elif case=="last":
        for z in d["records"]:
            z["forecasts"]["alternative"][-1]=2.5
    elif case=="none":
        d["records"]=[];d["plan"]=[]
    elif case=="short":
        d["records"]=d["records"][:6];d["plan"]=d["plan"][:6]
    elif case=="pending":
        d["records"]=[];d["plan"]=d["plan"][-3:]
    r=guarded_issue(**d)
    assert r["selected"]=={s:[10.]*6 for s in "abc"}
    assert r["choice"]=="default"
    if case in ("strong","last","short"):
        assert r["status"]=="RETAIN"
        if case!="short":
            assert r["audit"]["failed_against"]==["strong"]
    else:
        assert r["status"]=="UNSCORED"
    if case=="past":
        assert r["audit"]["missing_records"]==[("c",18)]
    if case=="current":
        assert r["audit"]["status"]=="PASS" and r["missing_current"]==[("a","alternative")]


@pytest.mark.parametrize("case",[
    "undeclared","date","early","wrong_group","extra_label","present_input","no_fallback",
    "repeat","switch","present_unit","length","roster","missing","later","flag","single","nan",
    "current_model","late_obs","shorter","no_plan","empty_current","extra_ref","infinite","bool"
])
def test_explicit_failures(case):
    d=fixture()
    cur=d["current"][0];past=d["records"][0];p=d["plan"]
    if case=="undeclared":past["unit"]="d"
    elif case=="date":p[-1]=("c","c",25,31)
    elif case=="early":p[0]=("a","a",0,5)
    elif case=="wrong_group":past["region"]="x"
    elif case=="extra_label":cur["actual"]=[10]*6
    elif case=="present_input":cur["available"]=26
    elif case=="no_fallback":del cur["forecasts"]["default"]
    elif case=="repeat":p.append(p[-1])
    elif case=="switch":cur["region"]="b"
    elif case=="present_unit":d["current"].append(cur)
    elif case=="length":cur["forecasts"]["alternative"].pop()
    elif case=="roster":p[0]=("a","a",0,7)
    elif case=="missing":past.pop("actual")
    elif case=="later":past["released"]=26
    elif case=="flag":p[-1]=("c","c",True,7)
    elif case=="single":d["panel"]=False
    elif case=="nan":cur["forecasts"]["strong"][0]=float("nan")
    elif case=="current_model":cur["forecasts"]["another"]=[1.]*6
    elif case=="late_obs":past["available"]=1
    elif case=="shorter":d["horizon"]=5
    elif case=="no_plan":d["plan"]=[]
    elif case=="empty_current":d["current"]=[]
    elif case=="extra_ref":d["references"]=["default","strong","strong"]
    elif case=="infinite":past["actual"][-1]=float("inf")
    elif case=="bool":cur["forecasts"]["strong"][0]=False
    with pytest.raises(ValueError):
        guarded_issue(**d)


def test_ten_controls_and_matured_keys():
    d=fixture()
    for i in range(8):
        name=f"more{i}"
        d["references"].append(name)
        for q in [*d["current"],*d["records"]]:
            q["forecasts"][name]=[2.]*6
    d["plan"].append(("d","d",19,25))
    r=guarded_issue(**d)
    assert r["audit"]["missing_records"]==[("d",19)]
    d["plan"][-1]=("d","d",19,26)
    r=guarded_issue(**d)
    assert r["status"]=="PASS" and r["pending"]==4 and len(r["audit"]["comparisons"])==10
