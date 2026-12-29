#!/usr/bin/env python3
"""Explicit download of five optional public data files. No request text is read."""
import argparse
import hashlib
from pathlib import Path
import sys
import tempfile
import urllib.request
from local_similarity import FILES, REVISION, REPO, verify


def fetch(target, opener=urllib.request.urlopen):
    p = Path(target).expanduser().absolute()
    if p.is_symlink() or p.exists() or p.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError('Choose a new directory outside installed skills')
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=p.parent, prefix='.retrieval-') as tmp:
        staging = Path(tmp) / 'files'
        staging.mkdir()
        for name, (size, digest) in FILES.items():
            url = f'https://huggingface.co/{REPO}/resolve/{REVISION}/{name}'
            count = 0
            h = hashlib.sha256()
            with opener(url, timeout=180) as f, (staging / name).open('xb') as out:
                for block in iter(lambda: f.read(1024 * 1024), b''):
                    count += len(block)
                    if count > size:
                        raise ValueError('Oversize asset ' + name)
                    h.update(block)
                    out.write(block)
            if h.hexdigest() != digest or count != size:
                raise ValueError('Unexpected download ' + name)
        verify(staging)
        if p.is_symlink() or p.exists():
            raise ValueError('Destination now exists')
        staging.rename(p)
    return REVISION


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('directory', type=Path)
    try:
        print('Verified optional local retriever', fetch(a.parse_args().directory))
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)
