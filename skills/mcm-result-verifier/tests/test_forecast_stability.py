"""Decisions must be made on mature observations and on the specified time unit."""
from pathlib import Path
import sys,copy,math,csv,json,subprocess
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from forecast_stability import evaluate, read_pairs, FIELDS


def observation(t,y,b,c,unit='a',h=1,role='validation',**kw):
    return dict(dict(unit=unit,origin=t,available=t,target=t+h,released=t+h,
                     actual=y,baseline=b,candidate=c,role=role),**kw)


def trial():
    return [observation(k,0,2,0)for k in range(4)]+[observation(4,4,4,0,role='test')]


def test_future_truth_and_reordering_cannot_rewrite_decisions():
    data=trial();original=copy.deepcopy(data)
    a=evaluate(data,locked_at=4)
    assert data==original and a==evaluate(reversed(data),locked_at=4)
    data[-1]['actual']=0
    b=evaluate(data,locked_at=4)
    left,right=[s['by_horizon'][0]for s in (a,b)]
    assert left['predictions']==right['predictions'] and left['weight']==right['weight']==1.
    assert left['test_selected']['origin_gain']==-4 and right['test_selected']['origin_gain']==4


def test_leave_one_and_no_selective_weighting():
    x=trial()
    for j,k in enumerate((0,3,3,3)):x[j]['candidate']=k
    x[0]['baseline']=12
    r=evaluate(x,locked_at=4,weights=[0,1])['by_horizon'][0]
    v=r['validation'][1]['diagnostic']
    assert v['origin_gain']>0 and v['min_without']==-1 and v['flips']==[0]
    assert r['weight']==0 and r['test_selected']['origin_gain']==0


def test_imbalance_blocks_selection_even_when_annual_average_looks_good():
    x=trial()+[observation(0,0,0,1,unit='b'+str(j))for j in range(30)]
    r=evaluate(x,locked_at=4,weights=[0,1])['by_horizon'][0]
    diag=r['validation'][1]['diagnostic']
    assert diag['origin_gain']>0>diag['row_gain'] and diag['unit_gain']<0
    assert r['weight']==0 and 'WEIGHTING_SENSITIVE'in r['validation'][1]['reasons']


def test_guard_on_worst_origin_and_equal_scores():
    x=trial();x[0]['candidate']=3
    assert evaluate(x,locked_at=4,weights=[0,1])['by_horizon'][0]['weight']==1.
    a=evaluate(x,locked_at=4,worst_allowed=0.)['by_horizon'][0]
    assert a['weight']==0.
    assert 'WORST_ORIGIN_LIMIT'in a['validation'][-1]['reasons']
    assert evaluate([dict(r,candidate=r['baseline'])for r in x],locked_at=4)['by_horizon'][0]['weight']==0.


def test_blending_beats_both_and_request_weights_are_predeclared():
    raw=[observation(i,5,0,10)for i in range(3)]+[observation(3,4,1,7,role='test')]
    r=evaluate(raw,locked_at=3)['by_horizon'][0]
    assert r['weight']==.5 and r['predictions'][0]['selected']==4
    assert r['test_full_candidate']['candidate_mae']==3


def test_tiny_overlap_and_horizon_specific_decision():
    r=trial()+[observation(i,0,4,0,h=2,unit='other')for i in range(3)]+[observation(4,12,11,12,h=2,role='test',unit='other')]
    a,b=evaluate(r,locked_at=4)['by_horizon']
    assert (a['weight'],b['weight'])==(1.,0.)
    support=b['validation'][1]['diagnostic']
    assert support['overlapping'] and support['nonoverlap_chain']==2
    assert b['test_selected']['min_without']is None


def test_reuse_absent_test_and_absent_validation():
    a=evaluate([],locked_at=0)
    assert a['status']=='NO_TEST_ROWS' and not a['by_horizon']
    a=evaluate(trial(),locked_at=4,reused=True)
    assert a['status']=='DESCRIPTIVE_ONLY'
    b=evaluate(trial()[:-1],locked_at=4)
    assert b['status']=='NO_TEST_ROWS'and b['by_horizon'][0]['test_selected']is None
    x=evaluate(trial()[-1:],locked_at=4)['by_horizon'][0]
    assert x['weight']==0 and x['validation'][0]['diagnostic']is None


def test_omitted_pairs_and_conflicting_vintages():
    a=trial()
    index=[(r['unit'],r['origin'],r['target'])for r in a]
    assert evaluate(a,locked_at=4,expected_keys=index)['expected_grid_checked']
    for bad in [index[:-1],index+[index[-1]],[['x']],[(True,1,2)]]:
        with pytest.raises(ValueError):evaluate(a,locked_at=4,expected_keys=bad)
    with pytest.raises(ValueError):evaluate(a+[a[-1]],locked_at=4)
    with pytest.raises(ValueError):evaluate(a+[observation(1,7,1,3,h=2)],locked_at=4)
    with pytest.raises(ValueError):evaluate(a+[observation(1,0,1,3,h=2,released=4)],locked_at=4)


@pytest.mark.parametrize('field,val',[
    ('role','train'),('origin',True),('target',3),('released',5),('available',4),('baseline',float('nan')),
    ('target',float('inf')),('candidate',float('inf')),('actual',False),('unit',''),('unit',' a'),('actual',None)])
def test_data_guard(field,val):
    d=trial();d[3][field]=val
    with pytest.raises(ValueError):evaluate(d,locked_at=4)


@pytest.mark.parametrize('args',[{'weights':[1]},{'weights':[-1,0,1]},{'weights':[0,.5,.5,1]},
    {'minimum':1},{'minimum':True},{'reused':1},{'tolerance':-1},{'worst_allowed':-1},
    {'weights':[0,1.,True]},{'minimum':2**53}])
def test_invalid_spec(args):
    with pytest.raises(ValueError):evaluate(trial(),locked_at=4,**args)


def test_command_and_csv_readback(tmp_path):
    f=tmp_path/'pairs.csv'
    with f.open('w',newline='')as s:
        z=csv.DictWriter(s,fieldnames=FIELDS);z.writeheader();z.writerows(trial())
    assert list(read_pairs(f))==trial()
    script=Path(__file__).resolve().parents[1]/'scripts/forecast_stability.py'
    r=subprocess.run([sys.executable,'-B',str(script),str(f),'--locked-at','4'],capture_output=True,text=True,check=True)
    assert json.loads(r.stdout)['by_horizon'][0]['weight']==1
    with f.open('a')as s:s.write('x,0\n')
    with pytest.raises(ValueError):list(read_pairs(f))


def test_cli_rejects_missing_unit_without_dropping_a_period(tmp_path):
    script=Path(__file__).parents[1]/'scripts/forecast_stability.py'
    f=tmp_path/'obs.csv';keys=tmp_path/'registered.csv'
    with f.open('w',newline='')as s:
        z=csv.DictWriter(s,fieldnames=FIELDS);z.writeheader();z.writerows(trial())
    keys.write_text('unit,origin,target\n'+''.join('a,%d,%d\n'%(i,i+1)for i in range(5)))
    cmd=[sys.executable,'-B',str(script),str(f),'--expected',str(keys),'--locked-at','4']
    assert json.loads(subprocess.check_output(cmd))['expected_grid_checked']
    for bad in ['b,4,5\n','a,4,5\n','a,1,2,3\n']:
        old=keys.read_text();keys.write_text(old+bad)
        assert subprocess.run(cmd,capture_output=True).returncode==2
        keys.write_text(old)


def test_insufficient_evidence_is_not_a_candidate_failure():
    x=[observation(t,1,10,1,h=6)for t in range(7)]
    x+=[observation(t,1,10,1,role='test',h=6)for t in range(12,17)]
    h=evaluate(x,locked_at=12)['by_horizon'][0]
    assert h['weight']==0 and h['validation_support']=='LIMITED_SUPPORT'
    assert h['selected_minus_candidate_mae']==9
    assert h['predictions'][0]['candidate']==1


def test_annual_win_can_hide_a_consistently_hurt_member():
    a=[observation(t,0,4,0,role='test')for t in range(4)]
    a+=[observation(t,0,0,2,unit='b',role='test')for t in range(4)]
    r=evaluate(a,locked_at=0)['by_horizon'][0]
    h=r['test_full_candidate']
    assert r['full_candidate_test_support']=='SOME_UNITS_WORSE'
    assert h['members_worse']==h['members_improved']==1 and h['members_tied']==0
    assert (h['worst_unit'],h['worst_origin'],h['worst_target'])==('b',0,1)
    assert h['by_unit'][1]==dict(unit='b',n=4,gain=-2.)


def test_a_single_area_can_determine_an_apparent_gain():
    rows=[]
    for k in range(4):
        rows.extend([observation(k,0,9,0,unit='driver'),observation(k,0,0,2,unit='b'),
                     observation(k,0,0,4,unit='c')])
    rows.append(observation(4,0,11,0,unit='driver',role='test'))
    raw=evaluate(rows,locked_at=4,weights=[0,1])['by_horizon'][0]
    assert raw['weight']==1
    diag=raw['validation'][1]['diagnostic']
    assert diag['min_without']>0 and diag['unit_gain']==1
    assert diag['unit_omission_sensitive'] and diag['min_without_unit']==-3
    assert diag['critical_unit']=='driver'
    result=evaluate(rows,locked_at=4,require_unit_robustness=True)['by_horizon'][0]
    assert all('UNIT_OMISSION_UNSTABLE' in k['reasons']for k in result['validation'][1:])
    assert result['weight']==0 and result['selected_minus_candidate_mae']==11
    changed=copy.deepcopy(rows)
    changed[-1]['actual']=900
    after=evaluate(changed,locked_at=4,require_unit_robustness=True)['by_horizon'][0]
    assert after['predictions']==result['predictions']and after['validation']==result['validation']

def test_one_unit_never_replicates_just_because_it_has_many_dates():
    result=evaluate(trial(),locked_at=4,require_unit_robustness=True)['by_horizon'][0]
    assert result['weight']==0
    assert result['test_selected']['min_without_unit'] is None
    assert result['test_selected']['unit_omission_sensitive'] is None
    assert 'NO_UNIT_REPLICATION' in result['validation'][-1]['reasons']
    assert evaluate(trial(),locked_at=4)['by_horizon'][0]['weight']==1
    with pytest.raises(ValueError):
        evaluate(trial(),locked_at=4,require_unit_robustness=1)

@pytest.mark.parametrize("values",[(1.,.8,2.),(1.e18,2.,-1.),(0.,3.,0.),(-5.,-6.,-10.),(10.,4.,4.,2.)])
def test_equal_series_deletion_matches_unbalanced_oracle(values):
    rows=[]
    for j,gain in enumerate(values):
        for k in range(3+j):
            rows.append(observation(k,0,max(0,gain),max(0,-gain),unit=str(j)))
    r=evaluate(rows,locked_at=12,weights=[0,1],require_unit_robustness=True)['by_horizon'][0]
    q=r['validation'][1]['diagnostic']
    exact=min(math.fsum(values[:i]+values[i+1:])/(len(values)-1)for i in range(len(values)))
    assert q['min_without_unit']==pytest.approx(exact)
    assert q['unit_omission_sensitive']==(exact<=0)
    assert values[int(q['critical_unit'])]==max(values)
    if min(values)>0:assert r['weight']==1

def test_optional_deletion_threshold_is_strict():
    x=trial()+[dict(r,unit='b',baseline=r['actual']+1,candidate=r['actual'])for r in trial()]
    r=evaluate(x,locked_at=4,weights=[0,1],tolerance=1,require_unit_robustness=True)['by_horizon'][0]
    assert r['weight']==0 and r['validation'][1]['diagnostic']['min_without_unit']==1
    assert evaluate(x,locked_at=4,weights=[0,1],tolerance=.99,require_unit_robustness=True)['by_horizon'][0]['weight']==1
