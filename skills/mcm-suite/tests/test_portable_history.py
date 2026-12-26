"""Machine-specific input locations are optional, file integrity is not."""
from pathlib import Path
import json,sys,hashlib
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from init_project import initialize


@pytest.mark.parametrize('portable',[True,False])
def test_project_input_lineage(tmp_path,portable):
    p=tmp_path/'example.txt';p.write_text('practice case')
    q=tmp_path/'working'
    reply=initialize(q,2001,'practice','B',[p],portable=portable)
    d=json.loads((q/'contracts/problem.json').read_text())
    row=d['statement_files'][0]
    assert (q/row['path']).read_bytes()==p.read_bytes()
    assert row['sha256']==hashlib.sha256(p.read_bytes()).hexdigest()
    assert ('original' in row)!=portable
    assert (reply['root']=='.')==portable
    if portable:assert str(tmp_path) not in json.dumps(d)
