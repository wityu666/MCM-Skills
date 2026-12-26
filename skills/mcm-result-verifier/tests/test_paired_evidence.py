"""Held-out comparisons must not silently pool incompatible observations."""
import csv,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from paired_evidence import FIELDS,read_pairs,compare


def ex(i,**changes):
    values=dict(key=str(i),unit='series'+str(i),origin=i,available=i,target=i+1,
                role='test' if i>=0 else 'validation',baseline=2,candidate=1)
    return {**values,**changes}


def test_row_weighting_can_reverse_a_recommendation():
    r=[ex(-1),ex(1),ex(2),*[ex(i,unit='C',candidate=3)for i in range(3,13)]]
    a=compare(r,locked_at=0,draws=200,seed=37)
    assert a['test']['row_gain']==pytest.approx(-2/3)
    assert a['test']['unit_gain']==pytest.approx(1/3)
    assert (a['test']['improved'],a['test']['worse'])==(2,1)
    assert a['interval']['limits'][0]<0<a['interval']['limits'][1]
    assert a==compare(reversed(r),locked_at=0,draws=200,seed=37)


def test_earlier_test_targets_can_be_used_when_observed():
    q=compare([ex(i,available=i) for i in range(-2,7)],locked_at=0,
              draws=140,block_length=2,seed=8)
    assert q['test']['rows']==7 and q['validation']['units']==2
    assert q['interval']['limits']==[1,1]
    assert q['interval']['method']=='moving blocks'


def test_missing_and_reused_tests_are_explicit():
    assert compare([ex(-1)],locked_at=0)['test'] is None
    assert compare([],locked_at=0)['status']=='NO_TEST_ROWS'
    r=compare([ex(1),ex(2)],locked_at=0,test_reused=True,draws=200)
    assert r['status']=='DESCRIPTIVE_ONLY' and r['interval']is None
    assert compare([ex(1)],locked_at=0,draws=100)['interval_status']=='TOO_FEW_UNITS'


@pytest.mark.parametrize('rows',[[ex(1),ex(2,key='1')],[ex(1,available=2)],[ex(1,target=1)],
  [ex(0,role='validation')],[ex(-1,role='test')],[ex(-1),ex(0,unit='series-1')],
  [ex(1,role='train')],[ex(1,key='')],[ex(1,baseline=float('nan'))],
  [ex(1,baseline=-4)],[ex(1,candidate=True)],[ex(1,origin=1.)],[ex(1,missing=1)]])
def test_bad_pair_or_release_time(rows):
    with pytest.raises(ValueError):compare(rows,locked_at=0)


@pytest.mark.parametrize('options',[dict(test_reused=1),dict(draws=50),dict(seed=-1),
                                    dict(block_length=1),dict(draws=200,block_length=0)])
def test_bad_sampling_contract(options):
    with pytest.raises(ValueError):compare([ex(1)],locked_at=0,**options)


@pytest.mark.parametrize('rows',[[ex(1),ex(2),ex(4)],[ex(1),ex(1,unit='2',key='2')],
                                 [ex(1),ex(3,unit='series1')]])
def test_invalid_time_block_rows(rows):
    with pytest.raises(ValueError):compare(rows,locked_at=0,draws=100,block_length=2)


def test_csv_roundtrip(tmp_path):
    p=tmp_path/'example.csv'
    records=[ex(-1),ex(0),ex(1)]
    with p.open('w',newline='')as f:
        w=csv.DictWriter(f,FIELDS);w.writeheader();w.writerows(records)
    assert read_pairs(p)==records
    with p.open('a')as f:f.write('1,2,3,4\n')
    with pytest.raises(ValueError):read_pairs(p)
    p.write_text('one,one\n')
    with pytest.raises(ValueError):read_pairs(p)
