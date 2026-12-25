"""Compare event times to analytic current and RC limits, not an identical integrator."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import math

import pytest

spec = spec_from_file_location('battery', Path(__file__).parents[1] / 'scripts/battery_cutoff.py')
m = module_from_spec(spec)
spec.loader.exec_module(m)
PARAMS = dict(initial_soc=.5, capacity_ah=2, ocv_empty_v=3, ocv_span_v=1,
              r0_ohm=.1, r1_ohm=.2, c1_f=500, cutoff_v=0.)


def test_first_empty_and_censoring_are_distinguished():
    out = m.battery_cutoff([300, 4000], [0., 1.], **PARAMS)
    assert out['event'] == 'empty' and out['time_to_empty_s'] == pytest.approx(3900.)
    assert out['trace'][-1]['soc'] == 0
    result = m.battery_cutoff([200], [0], **PARAMS)
    assert result['event'] == 'right_censored' and result['time_to_empty_s'] is None


def test_voltage_drop_at_a_load_jump_cuts_immediately_with_residual_charge():
    out = m.battery_cutoff([140, 20], [0, 2], **dict(PARAMS, cutoff_v=3.4))
    assert out['event'] == 'voltage' and out['time_to_empty_s'] == 140
    assert out['trace'][-1]['soc'] == .5


def test_rc_half_life_without_soc_voltage_dependence():
    out = m.battery_cutoff([500], [1], **dict(PARAMS, ocv_span_v=0, cutoff_v=2.8))
    assert out['time_to_empty_s'] == pytest.approx(100*math.log(2))
    assert out['trace'][-1]['end_v'] == pytest.approx(2.8)


def test_recovery_and_charge_integral():
    segments = [60, 90, 100]
    current = [2, .5, 0]
    trace = m.battery_cutoff(segments, current, **PARAMS)['trace']
    assert trace[-1]['soc'] == pytest.approx(.5-(120+45)/7200)
    assert trace[-1]['vp_v'] == pytest.approx(trace[-2]['vp_v']/math.e)
    assert trace[-1]['end_v'] > trace[-1]['start_v']


@pytest.mark.parametrize('bad', [dict(capacity_ah=0), dict(initial_soc=1.1), dict(c1_f=0),
                                 dict(ocv_span_v=-.1), dict(cutoff_v=float('nan'))])
def test_invalid_parameters_do_not_hide_state_errors(bad):
    with pytest.raises(ValueError):
        m.battery_cutoff([10], [1], **dict(PARAMS, **bad))


def test_charge_mode_requires_an_explicit_extension():
    with pytest.raises(ValueError):
        m.battery_cutoff([3600], [-1], **PARAMS)
