"""Audit immutable baseline membership and locate exact local restoration bytes."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

REPO = Path(__file__).resolve().parents[2]
AREA = Path(__file__).resolve().parent


def sha(path):
    with path.open('rb') as fd:
        return hashlib.file_digest(fd, 'sha256').hexdigest()


def expected_files():
    source = REPO / 'planning/beta-clean-01/a7/preservation.json'
    expected = {}
    for name, pin in json.loads(source.read_bytes()).items():
        path = REPO / name
        assert sha(path) == pin['manifestSHA256'], name
        raw = path.read_bytes()
        rows = json.loads(gzip.decompress(raw) if name.endswith('.gz') else raw)['files']
        for n, row in rows.items():
            if n in expected:
                assert expected[n]['sha256'] == row['sha256'], n
            expected[n] = row
    for ref in ('planning/beta-clean-01/a8/a7-preservation.json',
                'planning/beta-sim-integrated02/preservation-before.json'):
        expected.update(json.loads((REPO / ref).read_bytes()))
    return expected


def audit():
    expected = expected_files()
    absent = {}
    changed = []
    for name, row in expected.items():
        path = REPO / name
        if not os.path.lexists(path):
            absent[name] = row
            continue
        value = path.lstat()
        if (not stat.S_ISREG(value.st_mode) or stat.S_IMODE(value.st_mode) != row['mode']
                or value.st_size != row['bytes'] or sha(path) != row['sha256']):
            changed.append(name)
    return expected, absent, changed


def donors(absent):
    by_hash = {}
    sizes = {row['bytes'] for row in absent.values()}
    hashes = {row['sha256'] for row in absent.values()}
    for root in ('evidence', 'planning', 'delivery', 'native'):
        for directory, names, files in os.walk(REPO / root, followlinks=False):
            names[:] = [n for n in names if n not in ('.git', '__pycache__', 'node_modules')]
            for name in files:
                path = Path(directory) / name
                info = path.lstat()
                if not stat.S_ISREG(info.st_mode) or info.st_size not in sizes:
                    continue
                digest = sha(path)
                if digest in hashes:
                    by_hash.setdefault(digest, str(path.relative_to(REPO)))
    return by_hash


if __name__ == '__main__':
    expected, absent, changed = audit()
    candidates = donors(absent)
    result = {'expected': len(expected), 'missing': absent, 'changed': changed,
              'donors': candidates, 'unresolved': [n for n, r in absent.items() if r['sha256'] not in candidates]}
    (AREA / 'baseline-audit.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    print(json.dumps({'expected': len(expected), 'missing': len(absent), 'changed': changed,
                      'donors': len(candidates), 'unresolved': result['unresolved']}, indent=2))
