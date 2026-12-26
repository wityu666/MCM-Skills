"""Panel totals and explicit censoring are invariants under record shuffles."""
import itertools
import random
import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from panel_counts import audit_panel

ROWS = [('A','007',1,'x',1,10),('A','007',1,'y',2,10),('A','007',2,'x',4,5),
        ('A','007',3,'x',0,8),('B','007',1,'x',1,2),('B','007',3,'x',4,4)]


def check(rows, **opts):
    return audit_panel(rows, **{'expected_regions':['A','B'], 'periods':[1,2,3],
                                'threshold':4, **opts})


def test_repeat_and_gap():
    result=check(ROWS,expected_regions=['A','C'],dictionary_regions=['A','D'])
    assert result['status']=='REVIEW'
    assert result['scope']==dict(expected_only=['C'],observed_only=['B'],
                                  dictionary_only=['D'],absent_from_dictionary=['B'])
    assert result['numerator']==12 and result['denominator']==29
    assert result['recorded_ratio']==12/29
    assert result['observed_cells']==5 and result['missing_cells']==1
    a,b=result['units_detail']
    assert a['status']=='first_seen_in_window' and a['first']==2
    assert b['status']=='first_seen_after_gap' and b['first']==3 and b['missing']==[2]
    assert a['unit']==b['unit']=='007' and result['units']==2


def test_no_observed_crossing_does_not_mean_no_event():
    result=check(ROWS,threshold=5)
    assert result['scope']['dictionary_only'] is None
    assert [a['status'] for a in result['units_detail']]==['not_observed_by_end','unresolved_gap']
    assert all(a['first'] is None for a in result['units_detail'])


def test_missing_is_not_an_observed_zero_or_absent_unit():
    out=check([('Q','1',1,'x',0,0)],expected_regions=['Q'],periods=[1])
    assert out['status']=='REVIEW' and out['recorded_ratio'] is None
    assert out['zero_denominator_cells']==1 and out['missing_cells']==0
    assert out['observed_cells']==1 and out['units_detail'][0]['first'] is None


def test_threshold_includes_equality_and_entry_prevalence():
    r=check(ROWS[:4],expected_regions=['A'],threshold=3)
    assert r['status']=='CONSISTENT_ON_OBSERVED_UNITS'
    assert r['units_detail'][0]['status']=='already_at_entry'
    assert r['units_detail'][0]['first']==1 and r['denominator']==23


@pytest.mark.parametrize("rows",[
    [], ROWS+[ROWS[0]], ROWS+[('A','007',1,'z',1,11)], ROWS+[('B','007',3,'z',2,4)],
    [('A','1',3,'x',-1,2)], [('A','1',3,'x',None,2)], [('A','1',3,'x',0,float('nan'))],
    [('A','1',3,'x',True,2)], [('A','1',3,'x',1.5,2)], [('A','',1,'x',1,3)],
    [('A',7,1,'x',1,3)], [('A','1',1,' ',1,2)], [('A','1',4,'x',1,2)], [('A','1',1)],
    ['123456'],[None]])
def test_invalid_detail(rows):
    with pytest.raises(ValueError):
        check(rows)


@pytest.mark.parametrize("options",[dict(periods=[2,1]),dict(periods=[1,2,2,3]),
                                     dict(threshold=True),dict(threshold=-1),dict(expected_regions='AB'),
                                     dict(expected_regions=['A','A']),dict(dictionary_regions=[]),
                                     dict(periods=[]),dict(periods=None)])
def test_invalid_roster(options):
    with pytest.raises(ValueError):
        check(ROWS,**options)


def test_independent_cartesian_product():
    rng=random.Random(40)
    for _ in range(40):
        entries={}
        for g,u,y in itertools.product('AB',('1','2','3'),range(1,4)):
            if rng.random()<0.2:
                continue
            entries[g,u,y]=(rng.randrange(4),rng.randrange(6))
        records=[(g,u,y,c,n,10) for (g,u,y),pair in entries.items()
                 for c,n in zip('ab',pair)]
        rng.shuffle(records)
        got=check(records)
        keys=sorted(set(k[:2] for k in entries))
        assert got['denominator']==10*len(entries)
        assert got['missing_cells']==len(keys)*3-len(entries)
        assert got['numerator']==sum(sum(x) for x in entries.values())
        assert [(u['region'],u['unit']) for u in got['units_detail']]==keys
        for unit in got['units_detail']:
            times=[t for (g,u,t),v in entries.items() if
                   (g,u)==(unit['region'],unit['unit']) and sum(v)>=4]
            assert unit['first']==(min(times) if times else None)
