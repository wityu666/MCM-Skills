from pathlib import Path
import sys
import json
import pytest
from pypdf import PdfWriter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from audit_practice_pages import audit, count_pages, digest


def setup_case(tmp_path, mode='practice'):
    p = tmp_path/'paper.pdf'
    w = PdfWriter()
    for _ in range(6):
        w.add_blank_page(width=300,height=400)
    w.write(p)
    src = tmp_path/'problem.txt'
    src.write_text('Synthetic policy for counts only')
    def bind(f):
        return {'path':f.name,'sha256':digest(f)}
    ctx = dict(contest='MCM',year=2017,problem='B',mode=mode)
    (tmp_path/'context.json').write_text(json.dumps(ctx))
    doc = dict(year=2017,problem='B',language='zh',statement=bind(src),pdf=bind(p),
               pages=['summary','letter','contents','solution','references','appendix'],
               policy=dict(anchor='Synthetic p1, last paragraph',total_limit=4,solution_limit=2,
                           excluded={'references':'ref exemption','appendix':'appendix exemption'},
                           required={'summary':[1,1],'solution':[1,None],'letter':[1,2]}))
    (tmp_path/'review.json').write_text(json.dumps(doc))
    return doc


def test_count_source_and_terminal_matter(tmp_path):
    doc = setup_case(tmp_path)
    z = audit(tmp_path,'review.json')
    assert z['physical']==6 and z['counted']==4 and z['solution']==2
    assert z['official_submission']=='NOT_SUBMITTED'
    assert z['status']=='COUNTS_WITHIN_DECLARED_LIMITS'
    p = doc['policy']
    assert count_pages(dict(p,total_limit=None),doc['pages'])['status']=='PARTIAL_RULES'
    assert count_pages(dict(p,excluded={}),doc['pages'])['status']=='OUT_OF_BOUNDS'
    assert count_pages(dict(p,solution_limit=1),doc['pages'])['issues']
    assert count_pages(p,['summary','letter','letter','letter','solution'])['issues']
    assert count_pages(p,['summary','letter','solution','ai','references'])['issues']


@pytest.mark.parametrize('n,valid',[(0,False),(1,True),(2,True),(3,False)])
def test_advertising_limits(tmp_path,n,valid):
    p=setup_case(tmp_path)['policy']
    del p['required']['letter']
    p['required']['advertising']=[1,2]
    p['total_limit']=None
    pages=['summary','solution']+['advertising']*n
    result=count_pages(p,pages)
    assert result['counted']==2+n
    assert result['status']==('PARTIAL_RULES' if valid else 'OUT_OF_BOUNDS')
    assert count_pages(p,['summary','advertising','solution','advertising'])['issues']
    with pytest.raises(ValueError):
        count_pages(dict(p,excluded={'advertising':'unsupported'}),pages)


@pytest.mark.parametrize('mode',['live','unknown',None])
def test_never_accept_live(tmp_path,mode):
    setup_case(tmp_path,mode)
    with pytest.raises(ValueError):
        audit(tmp_path,'review.json')


@pytest.mark.parametrize('patch',[
    {'excluded':{'contents':'unverified'}},{'excluded':{'ai':' '}},
    {'total_limit':True},{'solution_limit':0},{'anchor':''},
    {'required':{'solution':[1,None]}},{'required':{'summary':[True,1],'solution':[1,None]}}])
def test_invalid_practice_policy(tmp_path,patch):
    d = setup_case(tmp_path)
    with pytest.raises(ValueError):
        count_pages(dict(d['policy'],**patch),d['pages'])


@pytest.mark.parametrize('name',['paper.pdf','problem.txt'])
def test_stale_binding(tmp_path,name):
    setup_case(tmp_path)
    (tmp_path/name).write_bytes(b'stale')
    with pytest.raises(ValueError):
        audit(tmp_path,'review.json')


def test_physical_count_and_year(tmp_path):
    doc = setup_case(tmp_path)
    for new in [dict(doc,pages=doc['pages'][:-1]),dict(doc,year=2024)]:
        (tmp_path/'review.json').write_text(json.dumps(new))
        with pytest.raises(ValueError):
            audit(tmp_path,'review.json')
