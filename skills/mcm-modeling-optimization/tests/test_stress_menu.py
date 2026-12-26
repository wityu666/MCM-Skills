import importlib.util
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('stress_menu',Path(__file__).parents[1]/'scripts/stress_menu.py')
s=importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


def test_adaptive_choices_are_not_fixed_solutions():
    r=s.stress_menu([1,2],[[[1],[-1]],[[-1],[1]]])
    assert r['min_cost'] is None and len(r['max_slack_rows'])==0
    assert r['scenario_bounds']==[1,2]
    assert r['passed'].tolist()==[1,1]


def test_choice_is_fixed_and_budget_applies_before_comparison():
    m=[[[0,2],[1,4],[1,4],[2,5]],[[0,3],[1,4],[1,4],[2,5]]]
    r=s.stress_menu([1,2,2,3],m,scales=[1,2],budget=2)
    assert r['min_cost_rows'].tolist()==[0]
    assert r['max_slack_rows'].tolist()==[1,2]
    assert r['feasible'].tolist()==[True,True,True,False]
    assert r['passed'].tolist()==[2,2,2,0]


@pytest.mark.parametrize('m,scale', [([[[0]]],[0]),([[[0]]],[1,2]),([[[None]]],[1]),([[[float('nan')]]],[1])])
def test_unknown_or_invalid_input(m,scale):
    with pytest.raises(ValueError):
        s.stress_menu([1],m,scales=scale)
