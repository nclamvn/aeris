"""Seal one successor preactor identity and verify unused kernel namespaces."""

import hashlib
import json
import os
from pathlib import Path
import stat

BLOCK = 4096
OLD_CANDIDATE = '99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
OLD_ESCROW = '83f192b8c9387aef884e93395c41aa50061e2229b916a5046f028bfa4e1aec67'
GUARDS = {'catchupCapMs': 500, 'diskFloorBytes': 10 * 2**30, 'dropFrames': False,
          'fsyncBeforeSensor': True, 'hostHealthMs': 100, 'inputFreshnessMs': 250,
          'speedup': 1, 'writerMs': 200}
SLOTS = {
    'm4901': 'm5001', 'm4902': 'm5002', 'm4903': 'm5003', 'm4904': 'm5004',
    'm4905': 'm5005', 'm4906': 'm5006', 'm4907': 'm5007', 'm4908': 'm5008',
    **{f'r{880+i}': f'r{900+i}' for i in range(13)},
}
PROFILE = '.local/betaintegrated01/betasim-runtime-betasim25-repair03'
ESCROW = 'evidence/betarc01/release-runtime-betasim25-repair03'
REGISTRY = 'evidence/betarc01/reports/betasim25-repair03-ownership'


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def document(identity, base_plan, base_roles, spec, index, pins, writer):
    """All mission roles inherit their original guards, seconds and corpus."""
    need(identity['baseCandidateSHA256'] == OLD_CANDIDATE and base_plan['guards'] == GUARDS
         and base_plan['artifactCapBytes'] == 40 * 2**20 and base_plan['metadataCapBytes'] == 101 * 2**20,
         'C0_BASE_CAP_OR_GUARD')
    need(len(base_roles) == 21 and set(SLOTS) == {v['slot'] for v in base_roles.values()},
         'C0_EXACT_PREDECESSOR_SLOT_SET')
    roles = {role: {**value, 'slot': SLOTS[value['slot']],
                    'run': value['run'].replace('-repair02-', '-repair03-', 1)}
             for role, value in base_roles.items()}
    need(all(roles[role]['run'] != value['run'] for role, value in base_roles.items()),
         'C0_NEW_RUN_ID')
    spec_keys = {'AVD', 'ANDROID_USER_HOME', 'AVDConfigSHA256', 'prerequisites', 'SDK', 'ADB', 'argv'}
    need(set(spec) == spec_keys, 'C0_INHERITED_SPEC')
    # Use a short canonical seal while binding the complete role and spec data.
    # All unchanged spec fields, including SDK pins and argument vector, are held by SHA.
    spec_new = {**spec}
    old = base_plan['profileHome']
    for key in ('AVD', 'ANDROID_USER_HOME'):
        need(type(spec[key]) is str and spec[key].count('/' + old) == 1, 'C0_EXACT_PROFILE_SPEC')
        spec_new[key] = spec[key].replace('/' + old, '/' + PROFILE, 1)
    prior_index = spec['prerequisites']['avdIndex']
    old_path = (spec['AVD'] + '\n').encode()
    need(sha(index) == prior_index['sha256'] and index.count(old_path) == 1
         and prior_index['path'] == spec['AVD'].removesuffix('.avd') + '.ini',
         'C0_ORIGINAL_AVD_INDEX')
    new_index = index.replace(old_path, (spec_new['AVD'] + '\n').encode(), 1)
    spec_new['prerequisites'] = {**spec['prerequisites'], 'avdIndex': {
        'path': spec_new['AVD'].removesuffix('.avd') + '.ini', 'sha256': sha(new_index)}}
    return {
        'format': 'aeris-zip-successor-c0-preactor', 'version': 1, 'scope': 'PREACTOR_ONLY',
        'archiveSHA256': identity['candidateSHA256'], 'baseCandidateSHA256': OLD_CANDIDATE,
        'nativeAPKSHA256': identity['nativeAPKSHA256'],
        'baseGuardPlanSHA256': identity['baseGuardPlanSHA256'],
        'writerSealSHA256': writer, 'predecessorEscrowSHA256': OLD_ESCROW,
        'sourceInputsSHA256': dict(sorted(pins.items())),
        'guards': GUARDS, 'artifactCapBytes': base_plan['artifactCapBytes'],
        'metadataCapBytes': base_plan['metadataCapBytes'],
        'profile': PROFILE, 'avd': PROFILE + '/avd/aeris-beta-m1.avd',
        'escrow': ESCROW, 'registry': REGISTRY, 'firstSlot': roles['fresh-install']['slot'],
        'roleSlots': {role: row['slot'] for role, row in roles.items()},
        'rolePlanSHA256': sha(canonical(roles)), 'baseSpecSHA256': sha(canonical(spec)),
        'derivedSpecSHA256': sha(canonical(spec_new)), 'derivedAVDIndexSHA256': sha(new_index),
        'automaticRetry': False, 'runtimeAuthority': False,
    }


def write_seal(path, value):
    raw = canonical(value)
    need(len(raw) <= BLOCK and not any(p.is_symlink() for p in path.parents), 'C0_SEAL_SCOPE')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o444)
    with os.fdopen(fd, 'wb') as out:
        out.write(raw)
        out.flush()
        os.fsync(out.fileno())
        need(os.fstat(out.fileno()).st_blocks * 512 <= BLOCK, 'C0_SEAL_PHYSICAL_BOUND')
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return sha(raw)


def read_seal(path, digest, value):
    need(not any(p.is_symlink() for p in path.parents), 'C0_SEAL_SCOPE')
    def identity(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_nlink,
                info.st_blocks, info.st_mtime_ns, info.st_ctime_ns)
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as source:
        a = os.fstat(source.fileno())
        need(stat.S_ISREG(a.st_mode) and not a.st_mode & 0o222 and a.st_nlink == 1
             and 0 < a.st_size <= BLOCK and a.st_blocks * 512 == BLOCK, 'C0_SEAL_FILE')
        raw = source.read(BLOCK + 1)
        need(identity(a) == identity(os.fstat(source.fileno())) == identity(path.lstat()), 'C0_SEAL_DRIFT')
    need(raw == canonical(value) and sha(raw) == digest, 'C0_SEAL_DIGEST_OR_CONTEXT')
    return a.st_blocks * 512


def observe_namespaces(root, value):
    from aeris_runtime.inventory import _absence_original

    relative = [value['profile'], value['avd'], value['escrow'], value['registry'],
                *('evidence/betarc01/' + slot for slot in value['roleSlots'].values())]
    need(len(relative) == len(set(relative)) == 25, 'C0_EXACT_FRESH_NAMESPACES')
    return {name: _absence_original(root / name) for name in relative}
