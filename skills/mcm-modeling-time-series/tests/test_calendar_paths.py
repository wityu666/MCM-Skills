from pathlib import Path
from importlib.util import module_from_spec,spec_from_file_location
from statistics import mean
import math,pytest
spec=spec_from_file_location('weekly',Path(__file__).parents[1]/'scripts/calendar_paths.py')
m=module_from_spec(spec)
spec.loader.exec_module(m)


def test_each_fold_uses_only_its_own_history():
    raw=[float((i%168)+2*(i//168))for i in range(672)]
    q=m.weekly_guard(raw)
    assert len(q['folds'])==10 and q['history_start']==0
    for r in q['folds']:
        j=r['start']
        for name,step in [('weekly',168),('daily',24)]:
            exp=mean(abs(raw[j+i]-raw[j-step+i%step]) for i in range(48))
            assert exp==pytest.approx(r['mae'][name])
    assert q['chosen']=='weekly' and q['enough_paths']


def test_medoid_and_gaps():
    y=[2.]*168+[4.]*168+[6.]*168+[99.]*168
    q=m.weekly_guard(y,minimum=19)
    assert q['forecasts']['phase_median']==[5.]*48
    assert q['chosen']=='daily' and not q['enough_paths']
    y[504]=None
    q=m.weekly_guard(y)
    assert q['forecasts']['phase_median'][0]==4
    assert q['forecasts']['weekly'][0]==4
    assert any(d['reason']=='missing outcome'for d in q['excluded'])
    assert q['missing']==1


def test_fallback_to_observed_donor_uses_the_same_phase_only():
    y=list(range(672));y[-24]=None
    r=m.weekly_guard(y)
    assert r['forecasts']['daily'][0]==312
    with pytest.raises(ValueError):m.weekly_guard(y,coverage=1.)


@pytest.mark.parametrize('options',[dict(weeks=0),dict(coverage=1.01),dict(coverage=False),dict(horizon=True),
                                    dict(horizon=0),dict(minimum=1),dict(buffer=-.1),dict(buffer=math.inf)])
def test_invalid_options(options):
    with pytest.raises(ValueError):m.weekly_guard([3]*672,**options)


def test_donor_failure_is_visible():
    y=[1.]*672
    for j in range(0,672,168):y[j]=None
    with pytest.raises(ValueError,match='phase'):m.weekly_guard(y)
    with pytest.raises(ValueError):m.weekly_guard([False]*672)
    with pytest.raises(ValueError):m.weekly_guard(['5']*672)
    with pytest.raises(ValueError):m.weekly_guard([3.]*671)
    with pytest.raises(ValueError):m.weekly_guard([float('nan')]+[0.]*671)


def test_phase_limit_and_alignment():
    from statistics import median
    raw = [0.,None,20.,10.,4.,24.,-1.,9.,3.]
    for h in (1,3,4,12):
        r = m.phase_reversion(raw, horizon=h, period=3, cycles=3, tau=2., coverage=.8)
        assert r['support'] == [3,2,3][:h]
        for j,value in enumerate(r['path']):
            x = median(t for t in raw[j%3::3] if t is not None)
            assert value == pytest.approx(x+(3-x)*math.exp(-(j+1)/2.))
            assert min(x,3.) <= value <= max(x,3.)
        assert m.phase_reversion([999.]+raw,horizon=h,period=3,cycles=3,tau=2.,coverage=.8)['path']==r['path']


@pytest.mark.parametrize('options',[dict(period=0),dict(tau=False),dict(tau=-1),dict(cycles=5.0),
                                    dict(tau=math.inf),dict(horizon=0),dict(coverage=1.1)])
def test_reversion_invalid_settings(options):
    with pytest.raises(ValueError):m.phase_reversion([1.]*680,**options)


def test_recent_measurement_and_donors_required():
    y = [1.]*672
    with pytest.raises(ValueError):m.phase_reversion(y[:-1]+[None])
    with pytest.raises(ValueError):m.phase_reversion(y[:-1])
    y[::24] = [None]*28
    with pytest.raises(ValueError,match='phase'):m.phase_reversion(y)
    with pytest.raises(ValueError):m.phase_reversion(y,coverage=1.)
    assert m.phase_reversion([0.]*672)['path']==[0.]*48
