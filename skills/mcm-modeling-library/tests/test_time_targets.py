"""Separate the time of issue and conditional mean from variance and causal effects."""
from pathlib import Path
import sys
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from intake import standalone
from query_models import match_routes

PRESSURE = (
    "The pressure is stationary. Each reading depends on the previous value, an independent "
    "new shock and the previous shock. Estimate the shock variance and forecast pressure tomorrow."
)
TICKET = (
    "有连续八年的月度售票数。减去上年同期数得到差值，对差值用上月滞后和上年同期的新息建模，预报未来三个月。"
)
TREND = (
    "有连续二十个季度观测。把每次预测误差的一部分加到基础量、增量和季度效应。"
    "只调整当前季度的季节项，逐步更新并预报未来各季。"
)
GAP = (
    "Jointly forecast two series. Their gap is stationary. Next changes depend on the short-run "
    "changes and an adjustment for the previous gap. Return to the original levels."
)


def task(q,**options):
    return standalone(dict(text=q,**options),breakdown=True,related=True)["tasks"][0]


def ordered(r):
    return [y["card_id"]for y in r["comparison_order"]]


@pytest.mark.parametrize('prompt,method,condition',[
    (PRESSURE,'ts-arma','regular_clock'),
    (TICKET,'ts-sarima','complete_season'),
    (TREND,'ts-ets','complete_season'),
    (GAP,'ts-vecm','series_relation'),
    ("两条序列存在平稳价差。用联合增量递推，加上上期差额的修正，预测下期水平。",'ts-vecm','series_relation'),
    ("A quarterly baseline and trend plus monthly offsets are updated from the forecast error. "
     "Forecast the next two periods using the seasonal cycle.",'ts-ets','regular_clock'),
    ("Forecast a monthly series. Subtract last year's value then model changes using a lagged shock.",
     'ts-sarima','complete_season'),
    ("平稳读数由上一期的观测叠加独立新息和上期扰动而成。预测次日值。",'ts-arma','regular_clock'),
])
def test_forecast_when_recurrence_is_given(prompt,method,condition):
    x=task(prompt)
    assert ordered(x)[0]==method
    assert x["forecast_mode"]=="time_series"
    assert x["comparison_order"][0]["disposition"]=="CONDITIONAL"
    assert not x["declared_facts"]
    proof=next(m for m in x["math_evidence"]if m["card_id"]==method)
    assert all(prompt[t["start"]:t["end"]]==t["text"]for t in proof["fragments"])
    for key in [condition, "ordered_history", "forecast_clock"]:
        r=task(prompt,method_facts={key:False})
        assert method not in ordered(r)
        assert all(a["card_id"]!=method for a in r["related_questions"])
    assert method not in ordered(task(prompt,excluded_methods=[method]))


def test_estimated_noise_variance_is_not_a_variance_recursion():
    assert 'ts-garch' not in ordered(task(PRESSURE))
    a=task("The conditional variance of each forecast error depends on the previous squared error "
           "and previous variance. Forecast its volatility.")
    assert ordered(a)[0]=='ts-garch'


def test_ticket_counts_and_ballot_counts():
    assert 'votes' not in {r['id']for r,_ in match_routes(TICKET)}
    assert 'votes' in {r['id']for r,_ in match_routes('只看到每周的得票数和淘汰结果，反推投票比例。')}
    assert 'votes' in {r['id']for r,_ in match_routes(TICKET+'另核每周观众投票数和评委打分。')}


def test_nonseasonal_is_not_the_same_as_a_stated_baseline():
    a=task(PRESSURE+' There is no seasonal cycle.')
    assert not set(ordered(a)) & {'ts-seasonal-naive','ts-sarima','ts-calendar-paths'}
    b=task(PRESSURE+' There is no seasonal cycle. Compare with a seasonal baseline.')
    assert not b.get('target_conflicts')
    assert 'ts-arma' in ordered(b)


def test_pure_writing_never_fits_quoted_formula():
    q=task('Write a two-sentence footnote about the approved forecast. No new analysis. '
           'The stationary signal includes the previous value and previous shock with independent noise.')
    assert q['work_review']=='COMMUNICATION' and not ordered(q)
