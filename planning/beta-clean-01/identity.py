"""Derive the first clean-install draft from the verified C0 role projection."""

import copy
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / 'planning/betasim25/guardian-launch-next/raw-successor'))
from candidate_raw import C0_SHA, c0, prior, selected

INTEGRATED = 'aeris_runtime/integrated_release.py'
ROLE_ASSET = 'aeris_runtime/assets/release-plan-h13.json'
PACKAGE_ROOT = HERE / 'draft' / 'aeris_runtime'
SPEC = HERE / 'draft' / 'emulator-spec.json'
INDEX = HERE / 'draft' / 'avd-index.ini'


def need(value, error):
    if not value:
        raise ValueError('CLEAN01_' + error)


def derive(base, manifest, parent):
    from aeris_runtime import integrated_release, handoff_registry

    original = integrated_release.config()
    before = integrated_release.roles(original)
    result = copy.deepcopy(original)
    for row in result['steps']:
        row['slot'] = c0.SLOTS[row['slot']]
        run = row['run'].replace('-repair02-', '-repair03-', 1)
        need(run != row['run'], 'C0_RUN_PROJECTION')
        row['run'] = run
    result.update(metadataRoot=parent['escrow'], profileHome=parent['profile'])
    raw = (base / 'source' / INTEGRATED).read_bytes()
    need(c0.sha(raw) == manifest['sourceSHA256'][INTEGRATED], 'INTEGRATED_SOURCE_PIN')
    for key in ('metadataRoot', 'profileHome'):
        old = repr(original[key]).encode()
        need(raw.count(old) == 1, 'EXACT_PATH_PREIMAGE:' + key)
        raw = raw.replace(old, repr(result[key]).encode(), 1)
    original_spec = handoff_registry._read(REPO / original['profileSpec'], 65536)
    need(c0.sha(original_spec) == manifest['productInputClosure']['pins'][original['profileSpec']],
         'BASE_SPEC_PIN')
    spec = json.loads(original_spec)
    need(c0.sha(c0.canonical(spec)) == parent['baseSpecSHA256'], 'C0_BASE_SPEC')
    old_spec = copy.deepcopy(spec)
    index_ref = spec['prerequisites']['avdIndex']
    original_index = handoff_registry._read(Path(index_ref['path']), 4096)
    need(c0.sha(original_index) == index_ref['sha256'], 'BASE_AVD_INDEX')
    for key in ('AVD', 'ANDROID_USER_HOME'):
        old = '/' + original['profileHome']
        need(spec[key].count(old) == 1, 'C0_SPEC_PATH_PROJECTION')
        spec[key] = spec[key].replace(old, '/' + parent['profile'], 1)
    old_path = (old_spec['AVD'] + '\n').encode()
    need(original_index.count(old_path) == 1, 'C0_AVD_INDEX_PREIMAGE')
    index = original_index.replace(old_path, (spec['AVD'] + '\n').encode(), 1)
    spec['prerequisites']['avdIndex'] = {'path': spec['AVD'].removesuffix('.avd') + '.ini',
                                         'sha256': c0.sha(index)}
    need(c0.sha(index) == parent['derivedAVDIndexSHA256']
         and c0.sha(c0.canonical(spec)) == parent['derivedSpecSHA256'], 'C0_DERIVED_SPEC_AND_INDEX')
    result['profileSpec'] = SPEC.relative_to(REPO).as_posix()
    # The C0 role digest covers all role fields. Derive the stored reader view
    # only after joining each projected row to the exact sealed predecessor.
    roles = {name: {**item, 'slot': parent['roleSlots'][name],
                    'run': item['run'].replace('-repair02-', '-repair03-', 1)}
             for name, item in before.items()}
    need(c0.sha(c0.canonical(roles)) == parent['rolePlanSHA256'], 'C0_FULL_ROLE_PLAN_SHA')
    projection = {**integrated_release.compatible_plan(), 'roles': roles}
    return {PACKAGE_ROOT / 'integrated_release.py': raw,
            PACKAGE_ROOT / 'assets/integrated-release.json': c0.canonical(result),
            PACKAGE_ROOT / 'assets/release-plan-h13.json': c0.canonical(projection),
            SPEC: c0.canonical(spec), INDEX: index}


def materialize(files):
    # Only the new milestone draft is writable.
    for path, raw in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            need(not path.is_symlink() and path.read_bytes() == raw, 'DRAFT_ALREADY_EXISTS_DIFFERENT')
        else:
            with path.open('xb') as out:
                out.write(raw)
    return {str(p.relative_to(REPO)): hashlib.sha256(raw).hexdigest() for p, raw in files.items()}


if __name__ == '__main__':
    with selected() as (base, manifest, parent, _, _, _, pipeline):
        pipeline.require_closed_contract()
        print(json.dumps({'parentC0SHA256': C0_SHA,
                          'draftFilesSHA256': materialize(derive(base, manifest, parent)),
                          'actorAuthorityGranted': False}, indent=2, sort_keys=True))
