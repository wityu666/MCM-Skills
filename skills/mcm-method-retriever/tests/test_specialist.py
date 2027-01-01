"""A second opinion must preserve the initial screen, literal evidence and vetoes."""
from pathlib import Path
import sys
import json
import subprocess

import pytest
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/"scripts"))
import specialist as sp
from intake import standalone

BASE=[
    ("ml-rnn","Use h(t)=tanh(x(t)+w h(t−1)) starting with h(0)=0. Derive the state at both steps and its gradient with respect to w for a sequence of two inputs."),
    ("ml-mlp-bp","The predictor has a hidden layer with sigmoid activation and a linear readout. For one input, derive the gradient of the squared error by the chain rule."),
    ("ml-rbf-network","Calculate the output weights from samples when two Gaussian basis units have distinct centres and widths. Use a linear readout without a bias."),
    ("ml-rvm","Each weight on a design column has an independent zero mean normal prior with a separate precision. Given the noise variance, derive the posterior and marginal likelihood."),
    ("ts-gm1n","给出一个响应与两列驱动序列。各列从第一期起累加，目标原量加相邻两个累计值均值的三倍等于两项外部累计投入之和。请用给定驱动做未来预测。"),
    ("ts-gm21","一组累计量满足 X″+X′=2。两端累计值给定，X(0)=2 和 X(3)=8。请解出边值问题，再用相邻差还原原量。"),
    ("ts-mgm-ago-white","We have four coupled series. The data are raw increments. Fit a sparse matrix using the midpoints of adjacent running totals. Give the continuous reconstruction."),
    ("ml-lightgbm","Train a histogram-based tree ensemble on a sparse table. At each split grow the leaf with largest gain and limit the depth. Give a comparison with ordinary boosting."),
]
HOLD=[
    ("ml-tabpfn4","A frozen pretrained tabular predictor accepts labeled context examples. Compare its probabilities on unseen rows without fitting its weights."),
    ("ts-chronos3","A frozen time-series predictor accepts historical observations and returns forecast quantiles. Design an interval evaluation at a fixed horizon."),
    ("ml-boosting-components","Within each query the gain of swapping two results changes a ranking. Compute the pairwise loss gradient for updating each leaf of the tree."),
]


def single(text,**extra):return sp.preview(dict(text=text,**extra))["tasks"][0]


def test_dictionary_and_version():
    assert sp.DIGEST==sp.sha256(sp.HERE.read_bytes()).hexdigest()
    assert {cid for cid,_ in sp.rules()}==set(sp.TASKS)=={cid for cid,_ in BASE+HOLD}
    assert all(len(q)>=3 and not any(p.search("")for p in q)for _,q in sp.rules())


@pytest.mark.parametrize("cid,text",BASE+HOLD)
def test_explicit_equation_has_its_own_scope(cid,text):
    raw=standalone(text,breakdown=True)["tasks"][0]
    before=json.dumps(raw)
    v=sp.assess(raw)
    assert not v["confirmed"] and before==json.dumps(raw)
    assert v["raw_order"]==[r["card_id"]for r in raw["comparison_order"]]
    assert len(v["review_only"])==1
    h=v["review_only"][0]
    assert h["card_id"]==cid and h["check"] and h["requires"] and h["assumptions"]
    left=0
    for m in h["fragments"]:
        assert m["start"]>=left and text[m["start"]:m["end"]]==m["text"]
        left=m["end"]
    if cid in sp.CHECK_ONLY:
        assert v["conditional_first"] is None and v["disposition"]=="CHECK_COMPONENT_OR_LICENSE"
        assert not v["changed"]
    else:
        assert v["conditional_first"]==v["comparison_first"]==cid and v["suggested_work"]=="CANDIDATES"
        assert v["disposition"]=="CONDITIONAL"


@pytest.mark.parametrize("cid,text",BASE+HOLD)
def test_no_bypass(cid,text):
    for fields in [dict(excluded_methods=[cid]),dict(kind="communication"),dict(method_facts={"labels":False})]:
        r=single(text,**fields)
        assert not r["changed"] and r["conditional_first"]is None and not r["review_only"]


@pytest.mark.parametrize("text",[
    "A single series of monthly data has four time rows. Compute first-order accumulated totals and a continuous equation with a constant source.",
    "原料只有连续四个月的量，按月累加，拟合相邻两个月度累计量均值与当期量的关系。没有外部输入，请求解一阶方程并还原各月的原量。",
    "Our one-cell recurrent architecture has a forget gate, an input gate and a logistic output gate. Calculate the hidden state from its previous cell state and tanh activation.",
    "The camera records pixels. Replace the middle pixel by a normalized weighted mean of nearby readings, using a Gaussian response at each center and a width of 2.",
    "Fit only the linear output of a network with random hidden units and a frozen hidden map, activation max(0,x). Is a gradient update of the hidden units required?",
    "The table gives four observations and an activation. Find the prediction for the next row given the training weights.",
    "Only review the following excerpt for wording. “Compute the derivative of the squared error with respect to the hidden sigmoid unit's first weight.”",
    "A sequence starts with a vector and an initial state.\n\nClassify images using tanh and determine the hidden state at the previous step.",
    "The survey has four columns. Each entry is a raw monthly total. Compute a mean for each group and return the results.",
])
def test_nuisance_terms_do_not_override_the_screen(text):
    r=single(text)
    assert not r["changed"] and r["conditional_first"] is None


@pytest.mark.parametrize("text,kind",[
    ("Can you validate our evidence statement without computing any new statistics? Only judge the reported conclusion.", "REUSE"),
    ("Our report describes a fixed table. Compare the caption with the saved sheet only. No new estimates.", "REUSE"),
    ("旧表各班的总人数均为四。请对这份表查重复和漏项，不要重做排班。", "REUSE"),
    ("请把已核定的调查结论整理成两句中文报告说明。仅按现有结果写，不补数值。", "COMMUNICATION"),
])
def test_audit_or_fixed_copy_no_new_work(text,kind):
    r=single(text)
    assert r["suggested_work"]==kind and r["comparison_first"] is None


@pytest.mark.parametrize("text",[
    "Compare the caption against the original sheet only. Then derive a new forecast from the 10 years of recorded quantities.",
    "Please check the original caption with the printed log only. Compute the values at 6 other locations on the grid.",
    "请把已核实的结论整理成报告，再计算明年所需库容。不要改原计划。",
])
def test_review_cannot_suppress_new_job(text):
    assert sp.fixed_work(standalone(text,breakdown=True)["tasks"][0]) is None


def test_command_line_ids_and_wrong_fields(tmp_path):
    p=tmp_path/"x.json"
    p.write_text(json.dumps([dict(id="test",text=BASE[0][1],title="caption")]),encoding="utf8")
    command=[sys.executable,"-I","-B",str(sp.HERE),"--file",str(p)]
    q=json.loads(subprocess.check_output(command,cwd=tmp_path))
    assert q["tasks"][0]["conditional_first"]==BASE[0][0]
    p.write_text(json.dumps([dict(text=BASE[0][1],accepted=[BASE[0][0]])]),encoding="utf8")
    z=subprocess.run(command,capture_output=True,cwd=tmp_path)
    assert z.returncode==2 and json.loads(z.stdout)["status"]=="INVALID_INPUT"
