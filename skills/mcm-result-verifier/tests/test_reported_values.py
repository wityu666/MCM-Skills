"""A bilingual copy error can survive language-to-language comparison."""
import hashlib
import importlib.util
import json
from pathlib import Path
from zipfile import ZipFile
import pytest

spec=importlib.util.spec_from_file_location('mcm_printed_numbers',Path(__file__).parents[1]/
                                          'scripts/verify_reported_values.py')
v=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def ref(p):
    return {'path':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}


def sample(p):
    (p/'sample.csv').write_text('item,hits,cases,p\nA,2,9,0.25665\nB,4,18,0.333\n')
    (p/'zh.md').write_text('分数为 (5 + 1)/(27 + 3)')
    (p/'en.md').write_text('Ratio (5+1)/(27+3)')
    data=dict(tables={'t':ref(p/'sample.csv')},documents={k:ref(p/(k+'.md')) for k in ('en','zh')},
        checks=[dict(id='ratio',values={k:dict(table='t',op='sum',column=k) for k in ('hits','cases')},
                 phrases=dict(zh='({hits}+1)/({cases}+3)',en='({hits}+1)/({cases}+3)'))])
    return data


def run(p,data):
    (p/'recipe.json').write_text(json.dumps(data))
    return v.audit(p,'recipe.json')


def test_reject_same_mistake_and_recheck_corrected_source(tmp_path):
    d=sample(tmp_path)
    r=run(tmp_path,d)
    assert r['status']=='MISMATCH' and all(not a['blocks'] for a in r['results'])
    for k in ('en','zh'):
        p=tmp_path/(k+'.md')
        p.write_text(p.read_text().replace('5','6'))
        with pytest.raises(ValueError,match='Stale'):
            run(tmp_path,d)
        d['documents'][k]=ref(p)
    assert run(tmp_path,d)['status']=='MATCH'


def test_read_docx_runs_and_round_half_up(tmp_path):
    d=sample(tmp_path)
    p=tmp_path/'paper.docx'
    with ZipFile(p,'w')as z:
        z.writestr('word/document.xml', f'<w:document xmlns:w="{v.WORD[1:-1]}"><w:p>'
                   '<w:r><w:t>Probability 25.</w:t></w:r><w:r><w:t>67%</w:t></w:r>'
                   '</w:p></w:document>')
    d['documents']={'en':ref(p)}
    d['checks']=[dict(id='p',values={'value':dict(op='single',table='t',where={'item':'A'},
                 column='p',percent=True,places=2)},phrases={'en':'Probability {value}'})]
    assert run(tmp_path,d)['results'][0]['blocks']==[1]
    del d['checks'][0]['values']['value']['where']
    with pytest.raises(ValueError):
        run(tmp_path,d)


@pytest.mark.parametrize('bad',['16','6.7','6%','-6','106','6,003'])
def test_substrings_are_not_numbers(tmp_path,bad):
    d=sample(tmp_path)
    p=tmp_path/'en.md'
    p.write_text(bad)
    d['documents']={'en':ref(p)}
    d['checks']=[dict(id='x',values={'a':dict(op='sum',column='hits',table='t')},phrases={'en':'{a}'})]
    assert run(tmp_path,d)['status']=='MISMATCH'


def test_aggregate_counts(tmp_path):
    d=sample(tmp_path)
    d['checks']=[dict(id='x',values={
        'n':dict(op='rows',table='t'),
        'passing':dict(op='count_ge',threshold='3',column='hits',table='t')},
        phrases={'en':'{passing}/{n}','zh':'{passing}/{n}'})]
    for lang in ('en','zh'):
        f=tmp_path/(lang+'.md')
        f.write_text('1 / 2')
        d['documents'][lang]=ref(f)
    assert run(tmp_path,d)['status']=='MATCH'


@pytest.mark.parametrize('problem',['no_fields','missing_language','unknown_column','template',
                                      'missing_source','unbound','escaped','unsupported_op'])
def test_incomplete_or_ambiguous_contract(tmp_path,problem):
    d=sample(tmp_path)
    c=d['checks'][0]
    if problem=='no_fields':c['values']={}
    elif problem=='missing_language':del c['phrases']['zh']
    elif problem=='unknown_column':c['values']['hits']['column']='bad'
    elif problem=='template':c['phrases']['en']='{hits.__dict__}/{cases}'
    elif problem=='missing_source':d['tables']={}
    elif problem=='unbound':c['phrases']['zh']='{hits}'
    elif problem=='escaped':d['documents']['zh']['path']='../outside.txt'
    else:c['values']['hits']['op']='formula'
    with pytest.raises(ValueError):
        run(tmp_path,d)
