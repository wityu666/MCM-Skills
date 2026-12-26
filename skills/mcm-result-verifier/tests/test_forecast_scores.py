import importlib.util
from pathlib import Path
import pytest

spec = importlib.util.spec_from_file_location(
    'forecast_scores', Path(__file__).parents[1]/'scripts/forecast_scores.py')
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


@pytest.mark.parametrize('x', [[33,33,33], [34,33,34], [0,1,99]])
def test_rounding_intersection_is_checked_before_normalization(x):
    r = s.rounded_percentages(x)
    assert r['raw_sum'] == sum(x) and sum(r['proxy']) == pytest.approx(1)
    assert r['proxy'][0] == pytest.approx(x[0]/sum(x))


@pytest.mark.parametrize('x', [[50,52], [0,0], [1,2,18,44,26,26,9], [None,100],
                                [-1,101], [float('nan'),0], [99.5,.5], [False,100]])
def test_rounding_cannot_hide_corruption(x):
    with pytest.raises(ValueError):
        s.rounded_percentages(x)


def test_composition_and_empty_results():
    assert s.rounded_percentages([99.5, .5], .5)['proxy'] == [.995,.005]
    r = s.composition([[1,0],[.5,.5]], [[0,1],[.75,.25]])
    assert r['mean_tv'] == .625 and r['category_mae'] == [.625,.625]
    assert s.composition([], [])['mean_tv'] is None
    with pytest.raises(ValueError):
        s.composition([[.5,.6]], [[.1,.9]])
    with pytest.raises(ValueError):
        s.composition([[.5,.5]], [[.5,.3,.2]])


def test_miscoverage_penalty_and_endpoints():
    r = s.intervals([0, 1, 2, 3], [1]*4, [2]*4, .1)
    assert r == dict(n=4, hits=2, coverage=.5, width=1, interval_score=11)
    assert s.intervals([], [], [], .1)['coverage'] is None
    with pytest.raises(ValueError):
        s.intervals([1], [3], [2], .1)
    with pytest.raises(ValueError):
        s.intervals([1], [], [], .1)


def test_class_order_and_missing_class():
    r = s.classes(['a','a','b'], ['a','b','a'], ['a','b','c'])
    assert r['hits'] == 1 and r['confusion'][0] == [1,1,0]
    assert r['recall'] == [.5, 0, None]
    assert r['balanced_observed'] == .25 and r['balanced_all'] is None
    assert s.classes([], [], ['a','b'])['accuracy'] is None
    with pytest.raises(ValueError):
        s.classes(['a'], ['x'], ['a','b'])
