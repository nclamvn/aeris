"""Author the compact successor once from the proven source inputs."""

from base64 import b64encode
from difflib import SequenceMatcher
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from polygon_capsule import BASE, FIRST, GUARDS, LIMIT, PARENT, SLOTS, canonical, load, need, sha
from identity import HERE as CLEAN, c0, derive, prior, selected
from candidate_raw import PACKAGE as RAW_PACKAGE, read_overlay

OUTPUT = HERE / 'polygon-capsule.zip'
DIRECT = prior.DIRECT / 'successor-runtime.zip'
RAW_SHA = '1350f7b18573ff9b6a217d8f727674428e5d0c7387a37b165284f3eb29d1f682'


def hunks(old, new):
    a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
    return [[i, j, b64encode(b''.join(b[k:l])).decode('ascii')]
            for tag, i, j, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
            if tag != 'equal']


def overlay(base, manifest, parent, finder):
    resolved = {name: finder.members[name] for name in finder.modules.values()}
    draft = {path.relative_to(CLEAN / 'draft').as_posix(): raw
             for path, raw in derive(base, manifest, parent).items()}
    spec = json.loads(draft['emulator-spec.json'])
    need(sha(canonical(spec)) == parent['derivedSpecSHA256']
         and sha(draft['avd-index.ini']) == parent['derivedAVDIndexSHA256'], 'PROFILE_INDEX_BINDING')
    # Archive-origin config must read the authenticated asset bytes (the
    # inherited source assumes an extracted filesystem asset).
    key = 'aeris_runtime/integrated_release.py'
    for old, new in ((b"ASSET.is_file()and not ASSET.is_symlink()", b"bool(__loader__.asset('aeris_runtime/assets/integrated-release.json'))"),
                     (b'json.loads(ASSET.read_bytes())', b"json.loads(__loader__.asset('aeris_runtime/assets/integrated-release.json'))")):
        need(draft[key].count(old) == 1, 'CONFIG_ARCHIVE_SOURCE_EDIT')
        draft[key] = draft[key].replace(old, new, 1)
    with ZipFile(DIRECT) as old:
        node = old.read('node/node-fence.mjs')
    release_key = 'aeris_runtime/release_plan_h13.py'
    release = (base / 'source' / release_key).read_bytes()
    need(sha(release) == manifest['sourceSHA256'][release_key], 'RELEASE_PLAN_READER_SOURCE')
    old = b"(PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()"
    # Scope this to the role-plan reader. Actor authorization still goes
    # through its unchanged source and is not provided by this capsule.
    needle = b"if enabled():need(json.loads(" + old
    need(release.count(needle) == 1, 'RELEASE_PLAN_READER_EDIT')
    draft[release_key] = release.replace(needle, b"if enabled():need(json.loads(__loader__.asset('aeris_runtime/assets/release-plan-h13.json')", 1)
    raw_sources, _, _, _ = read_overlay(RAW_PACKAGE, RAW_SHA, base, manifest, parent)
    data = {**resolved, **raw_sources, **draft, 'node/node-fence.mjs': node}
    # No original or modified file is silently omitted from the source catalogue.
    need(all(data[name] for name in data) and base.name == BASE and sha(c0.canonical(parent)) == PARENT,
         'SOURCE_CATALOGUE')
    return data


def build(base, manifest, parent, finder):
    resolved = overlay(base, manifest, parent, finder)
    changes = {}
    for name, new in resolved.items():
        old = b''
        if name in manifest['sourceSHA256']:
            old = (base / 'source' / name).read_bytes()
            need(sha(old) == manifest['sourceSHA256'][name], 'BUILD_BASE_PIN')
        changes[name] = hunks(old, new)
        need(bool(changes[name]), 'BUILD_NO_REDUNDANT_MEMBER')
    payload = {'changes.json': canonical(changes),
               **{name: (HERE / name).read_bytes() for name in ('polygon_capsule.py', 'policy.py')}}
    seal = {'version': 1, 'base': base.name, 'parent': PARENT, 'apk': parent['nativeAPKSHA256'],
            'escrow': parent['predecessorEscrowSHA256'], 'rolePlan': parent['rolePlanSHA256'],
            'scope': 'PREACTOR_FIRST_POLYGON', 'guards': GUARDS,
            'roles': [[r, s, 180] for r, s in zip(FIRST, SLOTS, strict=True)],
            'diagnostic': {'additionalBytes': 148 * 1024, 'attempts': 1, 'slot': SLOTS[0]},
            'members': {k: sha(v) for k, v in payload.items()},
            'resolved': {k: sha(v) for k, v in resolved.items()}}
    out = BytesIO()
    with ZipFile(out, 'w', allowZip64=False) as archive:
        for name, raw in sorted({**payload, 'manifest.json': canonical(seal)}.items()):
            archive.writestr(ZipInfo(name), raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    blob = out.getvalue()
    need(0 < len(blob) <= LIMIT, 'BUILD_PHYSICAL_CEILING')
    return blob, resolved


def publish(blob):
    if not OUTPUT.exists():
        fd = os.open(OUTPUT, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o444)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(blob)
            stream.flush()
            os.fsync(stream.fileno())
        fd = os.open(HERE, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


if __name__ == '__main__':
    with selected() as (base, manifest, parent, _, _, finder, pipeline):
        pipeline.require_closed_contract()
        raw, source = build(base, manifest, parent, finder)
        publish(raw)
        _, decoded, _, allocated = load(OUTPUT, sha(raw), base, manifest)
        need(decoded == source, 'BUILD_DISK_REPLAY')
        print(json.dumps({'sha256': sha(raw), 'bytes': len(raw), 'allocatedBytes': allocated,
                          'resolvedMembers': len(decoded)}, sort_keys=True))
