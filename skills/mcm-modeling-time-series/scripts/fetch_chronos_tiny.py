#!/usr/bin/env python3
"""Explicit, optional public-weight download. No contest data or API key required."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import sys
import tempfile
import urllib.request


def checkpoint_spec():
    entry = Path(__file__).resolve().with_name('forecast_check.py')
    spec = importlib.util.spec_from_file_location('mcm_forecast', entry)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.TINY_REVISION, mod.TINY_SHA256


def fetch_new(destination, opener=urllib.request.urlopen):
    """Publish only a verified new folder. Refuse an existing path or alias."""
    rev, expected = checkpoint_spec()
    folder = Path(destination).expanduser()
    if folder.is_symlink() or folder.exists():
        raise ValueError('Choose a new destination. Existing files will not be replaced')
    folder = folder.absolute()
    if folder.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError('Store optional checkpoints outside installed skill contents')
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix='.chronos-stage-') as tmp:
        stage = Path(tmp) / 'model'
        stage.mkdir()
        for name, sha in expected.items():
            url = f'https://huggingface.co/amazon/chronos-3-tiny/resolve/{rev}/{name}'
            with opener(url, timeout=60) as stream, (stage/name).open('xb') as writer:
                size = 0
                digest = hashlib.sha256()
                for block in iter(lambda: stream.read(1024*1024), b''):
                    size += len(block)
                    if size > (1024*1024 if name == 'config.json' else 51_000_000):
                        raise ValueError('Unexpected checkpoint size')
                    digest.update(block)
                    writer.write(block)
            if digest.hexdigest() != sha:
                raise ValueError(f'Unexpected bytes for {name}')
        if folder.is_symlink() or folder.exists():
            raise ValueError('Destination appeared during download')
        stage.rename(folder)
    return rev


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    try:
        print('Verified Amazon Chronos-3 Tiny revision', fetch_new(args.destination))
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2)
