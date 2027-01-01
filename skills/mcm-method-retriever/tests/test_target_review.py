"""Check an advisory calculation without giving it a vote in the model order."""
from pathlib import Path
import sys
import json
import hashlib

import pytest

SELF=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SELF/"scripts"))
from target_review import review, preview, standalone, TASKS, CHECK_ONLY, DIGEST, LIB, _COMPILED

CASES=[
    ("ml-rnn","A hidden state depends on its previous value and on each new input. Apply a tanh activation. Find the result for steps 1 and 2."),
    ("ml-rbf-network","Our centres are set before training. Estimate the linear output from Gaussian responses to distance with width 3."),
    ("ml-rvm","Each weight has its own Gaussian prior with an independent precision. Find the posterior and marginal likelihood."),
    ("ml-mlp-bp","A feedforward predictor has two hidden units with sigmoid activation and a linear output. Give the gradient of squared error."),
    ("ml-boosting-components","从小梯度样本中抽样后，如何给抽到的观测重新设置权重，使分组梯度总和在期望上保持不变？"),
    ("ml-lightgbm","Use histogram counts for each split. Train a tree by growing the leaf with the best decrease in the loss."),
    ("ts-gm1n","已给出一个响应与多个驱动的等时距记录。请使用相邻累加值的平均和未来驱动路径，给出条件预测。"),
    ("ts-gm21","Use the accumulated totals and fix both boundary values. Derive a second-order equation and restore the original sequence."),
    ("ts-mgm-ago-white","给定四列累计数据。请按稀疏矩阵拟合联合线性系统，再将结果还原为原观测。"),
    ("ml-tabpfn4","We have a frozen tabular model that conditions on labeled context. Compare its probabilities on held-out examples."),
    ("ts-chronos3","A pretrained time-series system produces quantiles. Explain how to compare its forecast with a seasonal reference on held-out history."),
]


def test_registry_and_support():
    ids={q["id"] for q in json.loads((LIB/"assets/catalog.json").read_bytes())["cards"]}
    assert set(TASKS)=={k for k,_ in _COMPILED}<=ids
    assert all(len(pats)>=3 and all(not p.search("")for p in pats) for _,pats in _COMPILED)
    assert {k for k,_ in CASES}==set(TASKS)
    assert DIGEST==hashlib.sha256((SELF/"scripts/target_review.py").read_bytes()).hexdigest()


@pytest.mark.parametrize("cid,text",CASES)
def test_independent_proof_and_no_mutation(cid,text):
    raw=dict(text=text,id="alpha")
    row=standalone(raw,breakdown=True)["tasks"][0]
    before=json.dumps(row)
    r=review(row)
    assert json.dumps(row)==before
    assert r["original_order"]==[c["card_id"]for c in row["comparison_order"]]
    assert not r["confirmed"] and r["status"] in ("CHECK_ONLY","REVIEW_AMBIGUITY")
    found=next(q for q in r["checks"] if q["card_id"]==cid)
    assert found["scope"]==("AUXILIARY_OR_ACCESS_REQUIRED"if cid in CHECK_ONLY else"CHECK_RELATION")
    earlier=0
    for cue in found["fragments"]:
        assert earlier<=cue["start"] and cue["text"]==text[cue["start"]:cue["end"]]
        earlier=cue["end"]
    assert preview(dict(text=text,id="other",title="ignored"))["tasks"][0]["checks"]==r["checks"]


@pytest.mark.parametrize("cid,text",CASES)
def test_read_only_tasks_and_exclusions(cid,text):
    for z in [dict(text=text,excluded_methods=[cid]),dict(text=text,kind="communication"),
              dict(text="Only translate this passage from the report. “"+text+"”")]:
        assert not preview(z)["tasks"][0]["checks"]


@pytest.mark.parametrize("text",[
    "Only check whether the existing hidden state and previous input used the tanh activation, without fitting anything.",
    "Do not use a frozen tabular predictor on the supplied labeled context. Fit an ordinary regression instead.",
    "The data include historical series and a table with weighted responses. Compute the weighted mean.",
    "A recurrent hidden state has a value from the preceding step.\n\nA new task asks for a tanh activation at the next input.",
    "One previous hidden state enters a cell state. Derive the forget gate gradient of a recurrent network over time.",
    "已知一个隐层和激活规则。请写一段中文简介，介绍这组设备如何运行。",
])
def test_no_unsafe_or_one_word_hit(text):
    assert not preview(text)["tasks"][0]["checks"]


def test_do_not_drop_explicit_conditions():
    text=CASES[-1][1]
    for v in ({"method_facts":{"pretrained_allowed":False}},{"kind":"analysis"},{"deliverables":["Report"]}):
        assert preview(dict(text=text,**v))["tasks"][0]["status"]=="KEEP_SCOPE"
    with pytest.raises(ValueError):
        preview(dict(text=text,truth="ts-chronos3"))
