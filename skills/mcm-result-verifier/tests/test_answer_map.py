"""A matching list of titles cannot stand in for bilingual answers."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest
BASE = Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(BASE))
from verify_answer_map import parse, verify


@pytest.fixture
def mapped(tmp_path):
    def bind(file, content, **info):
        b = content.encode()
        (tmp_path/file).write_bytes(b)
        return dict(path=file,sha256=hashlib.sha256(b).hexdigest(),**info)
    agenda = dict(requirements=[dict(id='A', expected='Bound'),
                                dict(id='B', expected='Reason')])
    plan = bind('plan.json',json.dumps(agenda))
    docs = dict(A=bind('en.md','Headline\nPrice 42 or more.\n',language='en'),
                B=bind('zh.txt','至少为 42 元。',language='zh'))
    sources = {'table':bind('answer.csv','floor\n42\n')}
    locations = dict(en=dict(document='A',at=2,text='Price 42'),
                     zh=dict(document='B',at=1,text='至少为42元'))
    return dict(plan=plan,documents=docs,sources=sources,answers=[
        dict(id='A',state='conditional',boundary='Constant costs',answer='At least 42',
             locations=locations,evidence=['table']),
        dict(id='B',state='gap',boundary='Missing cost table')])


def test_gap_and_missing_distinct(tmp_path,mapped):
    r = verify(tmp_path,mapped)
    assert r['counts']==dict(answered=0,conditional=1,gap=1) and not r['missing']
    assert r['status']=='INCOMPLETE'
    mapped['answers'].pop()
    q = verify(tmp_path,mapped)
    assert q['missing']==['B'] and q['linked']==1
    mapped['answers'].append(dict(mapped['answers'][0],id='B',state='answered'))
    assert verify(tmp_path,mapped)['status']=='LINKS_VERIFIED'


@pytest.mark.parametrize('bad',[
    'no_zh','wrong_document','wrong_position','bool_position','missing_passage','no_evidence',
    'bad_ref','duplicate','unknown','path','stale','counterfeit','missing_boundary','bad_status',
    'empty_document','duplicate_plan','empty_plan','wrong_language','mixed_plan','source_as_doc',
    'doc_as_source','unreported','field_typo'])
def test_reject_inconsistent_map(tmp_path,mapped,bad):
    a=mapped['answers'][0]
    d=a['locations']['en']
    if bad=='no_zh':del a['locations']['zh']
    if bad=='wrong_document':d['document']='B'
    if bad=='wrong_position':d['at']=1
    if bad=='bool_position':d['at']=True
    if bad=='missing_passage':d['text']='Price 4.2'
    if bad=='no_evidence':a['evidence']=[]
    if bad=='bad_ref':a['evidence']=['table','none']
    if bad=='duplicate':mapped['answers'].append(a)
    if bad=='unknown':a['id']='C'
    if bad=='path':mapped['documents']['A']['path']='../en.md'
    if bad=='stale':(tmp_path/'answer.csv').write_bytes(b'43')
    if bad=='counterfeit':(tmp_path/'zh.txt').write_text('不同。')
    if bad=='missing_boundary':a['boundary']=' '
    if bad=='bad_status':a['state']='correct'
    if bad=='empty_document':mapped['documents']={}
    if bad=='wrong_language':mapped['documents']['A']['language']='ch'
    if bad=='source_as_doc':d['document']='table'
    if bad=='doc_as_source':
        b=mapped['documents']['A']
        mapped['sources']['table']=dict(path=b['path'],sha256=b['sha256'])
    if bad=='unreported':mapped['answers'][1]['answer']='exists'
    if bad=='field_typo':a['id2']='C'
    if bad in ['duplicate_plan','empty_plan','mixed_plan']:
        p=tmp_path/'plan.json'
        t=json.loads(p.read_bytes())
        if bad=='duplicate_plan':t['requirements']*=2
        if bad=='empty_plan':t['requirements']=[]
        if bad=='mixed_plan':t['criteria']=t['requirements']
        p.write_text(json.dumps(t))
        mapped['plan']['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
    with pytest.raises(ValueError):
        verify(tmp_path,mapped)


@pytest.mark.parametrize('bad',[b'{"x":0,"x":0}',b'{"n":1e9999}',b'NaN',b'Infinity'])
def test_finite_unique_json(bad):
    with pytest.raises(ValueError):
        parse(bad)


def test_cli_read_only_and_failure_status(tmp_path,mapped):
    f=tmp_path/'map.json'
    f.write_text(json.dumps(mapped))
    command=[sys.executable,'-B',str(BASE/'verify_answer_map.py'),'--root',str(tmp_path),'--manifest',f.name]
    names=set(tmp_path.iterdir())
    r=subprocess.run(command,cwd=tmp_path,text=True,capture_output=True)
    assert r.returncode==1 and json.loads(r.stdout)['status']=='INCOMPLETE'
    (tmp_path/'en.md').write_bytes(b'other')
    r=subprocess.run(command,cwd=tmp_path,text=True,capture_output=True)
    assert r.returncode==2 and json.loads(r.stderr)['status']=='ERROR'
    assert names==set(tmp_path.iterdir())
