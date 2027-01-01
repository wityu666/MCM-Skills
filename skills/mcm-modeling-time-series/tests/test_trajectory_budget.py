"""Independent LP checks and edge cases for a common path fraction."""
import random
import sys
from pathlib import Path
import numpy as np
import pytest
from scipy.optimize import linprog

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from trajectory_budget import trajectory_budget,METRICS


def test_one_fraction_and_absolute_regret_per_competitor():
    base=[10,12,14]
    z=trajectory_budget(base,[16,9,17],{"locked":base},{"locked":{"path":2}},bounds=[0,30])
    assert z["status"]=="SCENARIO" and z["fraction"]==pytest.approx(.5)
    assert z["path"]==pytest.approx([13.,10.5,15.5])
    assert z["penalties"]["locked"]==pytest.approx(
        dict(path=2,last_block=2,endpoint=1.5,maximum=3))
    assert base==[10,12,14]


def test_small_budget_on_a_large_baseline():
    a=np.repeat(1e10,41)
    b=a+1.
    cap=.00009181
    z=trajectory_budget(a,b,{"current":a},{"current":{"path":cap,"endpoint":cap}},
                        bounds=[0.,2e10])
    assert z["status"]=="SCENARIO" and 0 < z["fraction"] <= cap
    assert np.max(abs(np.asarray(z["path"])-a)) <= cap
    assert z["fraction"] >= cap - 2*np.spacing(a[0])


def test_lower_upper_and_infeasibility_are_different():
    a=[0.,0.,0.]; b=[8.,8.,8.]
    refs={"A":a,"B":b}
    budgets={"A":{"path":3.},"B":{"last_block":6.}}
    z=trajectory_budget(a,b,refs,budgets,bounds=[0,8])
    assert z["lower"]==pytest.approx(.25)
    assert z["fraction"]==pytest.approx(.375)
    budgets["B"]["last_block"]=5.
    t=trajectory_budget(a,b,refs,budgets,bounds=[0,8])
    assert t["status"]=="SCENARIO" and t["fraction"]==pytest.approx(.375)
    budgets["B"]["last_block"]=4.
    f=trajectory_budget(a,b,refs,budgets,bounds=[0,8])
    assert f["status"]=="INCOMPATIBLE" and not f["individually_impossible"]
    assert f["path"] is None and f["lower"]>f["upper"]
    refs["C"]=[8.,0.,8.];budgets["C"]={"maximum":1.}
    assert ("C","maximum") in trajectory_budget(a,b,refs,budgets,bounds=[0,8])["individually_impossible"]


def _independent_opt(base,proposal,rules,budgets):
    # Maximize alpha. e is an upper bound on |base + alpha*delta - ref|.
    h=len(base);n=len(rules)
    A=[];rhs=[];eye=np.eye(n*h+1)
    for j,(name,r) in enumerate(rules.items()):
        e=eye[1+j*h:1+(j+1)*h]
        for i,(u,v,z) in enumerate(zip(base,proposal,r)):
            for sign in [-1.,1.]:
                A.append(sign*(v-u)*eye[0]-e[i]);rhs.append(sign*(z-u))
        for key,x in budgets[name].items():
            if key=="maximum":
                for row in e:A.append(row);rhs.append(x)
            else:
                A.append(dict(path=e.mean(0),last_block=e[-5:].mean(0),endpoint=e[-1])[key]);rhs.append(x)
    return linprog(-eye[0],A_ub=A,b_ub=rhs,bounds=[(0.,1.)]+[(0.,None)]*(n*h),method="highs")


@pytest.mark.parametrize("seed",range(32))
def test_independent_linear_program_and_worst_truth(seed):
    prng=random.Random(seed)
    n=1+seed%8
    row=lambda:[prng.randrange(-10,16) for _ in range(n)]
    a=row();b=row()
    refs={"orig":a,"moving":row(),"expert":row()}
    caps={}
    for name in refs:
        active=prng.sample(METRICS,prng.randint(1,4))
        caps[name]={k:prng.randrange(5,21)+.25 for k in active}
    lp=_independent_opt(a,b,refs,caps)
    got=trajectory_budget(a,b,refs,caps,bounds=(-10,15))
    assert lp.status in {0,2}
    if lp.status==2:
        assert got["status"]=="INCOMPATIBLE"
        return
    assert got["status"]=="SCENARIO"
    assert got["fraction"]==pytest.approx(lp.x[0],abs=2.e-9)
    assert got["path"]==pytest.approx(np.array(a)+lp.x[0]*(np.array(b)-a))
    for name,r in refs.items():
        gap=np.abs(np.asarray(got["path"])-r)
        for k,c in caps[name].items():
            assert got["penalties"][name][k]<=c
        assert got["penalties"][name]["path"]==pytest.approx(gap.mean())
        for y in [a,r,b,row()]:
            err=np.abs(np.asarray(got["path"])-y)-np.abs(np.array(r)-y)
            assert (err<=gap+1.e-11).all()
        assert got["penalties"][name]["last_block"]==pytest.approx(gap[-5:].mean())
        assert got["penalties"][name]["endpoint"]==pytest.approx(gap[-1])


@pytest.mark.parametrize("metric",METRICS)
def test_zero_budget_and_constant_rows(metric):
    for a,b in [([2,4],[8,-5]),([8,1],[8,1]),([5],[8])]:
        got=trajectory_budget(a,b,{"a":a},{"a":{metric:0}},bounds=(-8,9))
        assert got["status"]=="SCENARIO"
        assert got["fraction"]==float(a==b)
    z=trajectory_budget([3],[5],{"a":[3],"b":[4]},{"a":{"path":1},"b":{metric:0}},bounds=(0,10))
    assert z["fraction"]==.5 and z["path"]==[4.]


@pytest.mark.parametrize("values",[
    ([1],[2],{},{}),([1],[2],{"a":[0]},{"a":{"path":1}}),
    ([1],[2],{"a":[1]},{"a":{}}),([1],[2],{" x":[1]},{" x":{"path":1}}),
    ([1],[2],{"a":[1]},{"a":{"invalid":2}}),([1],[2],{"a":[1]},{"a":{"path":False}}),
    ([1],[2],{"a":[1]},{"a":{"path":float("nan")}}),([1],[2],{"a":[1]},{"a":{"path":-1}}),
    ([1],[2],{"a":[1]},{"b":{"path":0}}),([1],[2,3],{"a":[1]},{"a":{"path":0}}),
    ([1],[None],{"a":[1]},{"a":{"path":0}}),([1],[4],{"a":[1]},{"a":{"path":1}}),
    ([1],np.ma.array([2],mask=[True]),{"a":[1]},{"a":{"path":1}}),
    ([1],[True],{"a":[1]},{"a":{"path":1}})])
def test_bad_path_or_schema(values):
    with pytest.raises(ValueError):trajectory_budget(*values,bounds=(0,3))


@pytest.mark.parametrize("key",["maximum","endpoint"])
def test_small_positive_fraction_and_almost_touching_intervals(key):
    z=trajectory_budget([0.],[1.],{"a":[0.]},{"a":{key:1.e-24}},bounds=(0.,1.))
    assert z["fraction"]==1.e-24 and z["path"]==[1.e-24]
    y=trajectory_budget([0.],[1.],{"a":[0.],"b":[1.]},{"a":{key:.3},"b":{key:.7}},bounds=(0.,1.))
    assert y["status"]=="NUMERIC_BOUNDARY" and y["path"]is None
    z=trajectory_budget([0.],[-1.],{"a":[0.]},{"a":{key:1.e-24}},bounds=(-1.,0.))
    assert z["fraction"]==1.e-24 and z["path"]==[-1.e-24]
