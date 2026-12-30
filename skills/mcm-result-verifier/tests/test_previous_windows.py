"""Check that a shifted split, a changed file version or an alias cannot erase prior use."""
from pathlib import Path
import csv
import copy
import json
import random
import subprocess
import sys

import pytest

LIB=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(LIB))
from previous_windows import compare_windows, FIELDS


def entry(a=1,b=5,**changes):
    return dict(dict(source='counter',sha256='a'*64,unit='station 1',target='entries',
                     clock='UTC hours since 2000-01-01',start=a,end=b),**changes)


def test_roles_and_nonoverlap_are_not_one_claim():
    old=[entry(),entry(3,8),entry(9,10)]
    new=[entry(),entry(2,7,sha256='b'*64),entry(7,11),entry(8,9),
         entry(target='duration'),entry(source='new region',sha256='d'*64)]
    ref=copy.deepcopy(new)
    a=compare_windows(old,new)
    assert new==ref and a['status']=='HISTORY_UNVERIFIED'
    assert a['same_bytes']==4 and a['same_source']==5
    assert a['exact']==1 and a['shared']==3 and a['shared_fraction']==.5
    assert [r['shared_ticks'] for r in a['rows']]==[4,5,2,0,0,0]
    assert [r['status']for r in a['rows']]==['EXACT','FULLY_COVERED','PARTIAL','OTHER_DATES','OTHER_SERIES','UNLISTED_SOURCE']
    assert a['rows'][1]['source_seen'] and not a['rows'][1]['bytes_seen']
    assert compare_windows(reversed(old),iter(new))==a


def test_touching_windows_and_nontrivial_revisions():
    a=compare_windows([entry(0,24),entry(24,48)],[entry(0,48),entry(48,96),entry(0,24,sha256='0'*64)],history_complete=True)
    assert a['status']=='LEDGER_COMPARED'
    assert [r['status']for r in a['rows']]==['FULLY_COVERED','OTHER_DATES','EXACT']
    assert a['shared']==2 and a['no_shared_target']==1


def test_empty_proposal_and_empty_history():
    a=compare_windows([],[])
    assert a['status']=='NO_WINDOWS' and a['shared_fraction'] is None
    b=compare_windows([],[entry()])
    assert b['status']=='HISTORY_UNVERIFIED' and b['shared_fraction']==0
    assert b['by_status']=={'UNLISTED_SOURCE':1}


@pytest.mark.parametrize('seed',range(12))
def test_agrees_with_explicit_sets(seed):
    rng=random.Random(seed)
    def create():
        return [entry(a,b) for a,b in sorted({(x,x+rng.randint(1,21)) for x in rng.sample(range(-180,181),95)})]
    old,new=create(),create()
    target={j for a in old for j in range(a['start'],a['end'])}
    a=compare_windows(old,new)
    for r in a['rows']:
        want=set(range(r['start'],r['end']))
        assert r['shared_ticks']==len(target & want)
        assert r['uncovered_ticks']==len(want-target)


@pytest.mark.parametrize("key,bad",[
    ('unit',''),('target',None),('source',' a'),('clock','U\nT'),('sha256','x'*64),('sha256','a'*63),
    ('start',True),('start',.5),('end',False),('end',-1),('start',1<<53),('end',1<<53),
])
def test_do_not_coerce_bad_keys(key,bad):
    with pytest.raises(ValueError):compare_windows([],[entry(**{key:bad})])


def test_same_bytes_distinct_alias_or_clock_is_not_a_new_test():
    with pytest.raises(ValueError):compare_windows([entry()],[entry(source='copy',sha256='A'*64)])
    with pytest.raises(ValueError):compare_windows([entry()],[entry(clock='seconds')])
    with pytest.raises(ValueError):compare_windows([entry(),entry()],[])
    with pytest.raises(ValueError):compare_windows([entry()],[entry(),entry(sha256='A'*64)])
    with pytest.raises(ValueError):compare_windows([],[entry(extra='unannounced')])
    with pytest.raises(ValueError):compare_windows([],[],history_complete='yes')
    with pytest.raises(ValueError):compare_windows([],[entry(-(1<<52),1<<52)])


def test_distinct_vintages_identical_target_periods():
    a=compare_windows([entry(),entry(sha256='b'*64)],[entry(sha256='c'*64)])
    assert a['rows'][0]['shared_ticks']==4 and a['exact']==1 and a['same_bytes']==0


def test_cli_relative_csv_and_duplicate_headers(tmp_path):
    for k,records in [('old',[entry()]),('new',[entry(4,10)])]:
        with (tmp_path/(k+'.csv')).open('w',newline='')as f:
            w=csv.DictWriter(f,fieldnames=FIELDS)
            w.writeheader()
            w.writerows(records)
    cmd=[sys.executable,'-B',str(LIB/'previous_windows.py'),'old.csv','new.csv']
    a=json.loads(subprocess.check_output(cmd,cwd=tmp_path))
    assert a['rows'][0]['status']=='PARTIAL' and a['rows'][0]['shared_ticks']==1
    (tmp_path/'new.csv').write_text('source,source\nx,x\n')
    v=subprocess.run(cmd,cwd=tmp_path,text=True,capture_output=True)
    assert v.returncode==2 and json.loads(v.stderr)['status']=='ERROR'
