"""No-network tests of the optional checkpoint installer."""
from contextlib import closing
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import hashlib
from pathlib import Path

import pytest

spec = spec_from_file_location('fetch_tiny', Path(__file__).parents[1] / 'scripts/fetch_chronos_tiny.py')
m = module_from_spec(spec)
spec.loader.exec_module(m)


def test_corrupt_download_is_never_published(tmp_path):
    path = tmp_path/'check'
    with pytest.raises(ValueError, match='Unexpected bytes'):
        m.fetch_new(path, lambda *args, **kwargs: closing(BytesIO(b'wrong bytes')))
    assert not path.exists() and not list(tmp_path.iterdir())


def test_existing_model_directory_is_protected(tmp_path):
    path = tmp_path/'check'
    path.mkdir()
    (path/'keep').write_text('keep')
    with pytest.raises(ValueError, match='new destination'):
        m.fetch_new(path, lambda *args, **kwargs: pytest.fail('No request expected'))
    assert (path/'keep').read_text() == 'keep'


def test_both_pinned_files_must_match_before_publish(tmp_path, monkeypatch):
    data = {'config.json': b'{}', 'model.safetensors': b'demo'}
    expected = {k: hashlib.sha256(v).hexdigest() for k, v in data.items()}
    monkeypatch.setattr(m, 'checkpoint_spec', lambda: ('mock', expected))

    def open_local(url, timeout):
        assert timeout > 0 and '/mock/' in url
        return BytesIO(data[url.rsplit('/', 1)[1]])

    folder = tmp_path/'model'
    assert m.fetch_new(folder, open_local) == 'mock'
    assert {p.name: p.read_bytes() for p in folder.iterdir()} == data
