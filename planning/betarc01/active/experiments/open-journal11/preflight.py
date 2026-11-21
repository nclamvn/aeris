#!/usr/bin/env python3
"""Offline Registry17 all-UNUSED archive evidence preflight."""
from pathlib import Path
import argparse
import base64
import importlib
import json
import os
import re
import stat
import sys

HERE = Path(__file__).resolve().parent
ACTIVE = HERE.parents[1]
REPO = ACTIVE.parents[2]
sys.path[:0] = [str(ACTIVE / 'source'), str(REPO)]
os.environ['AERIS_REPOSITORY_ROOT'] = str(REPO)

from aeris_runtime.once_reader import read_receipts, read_ref
from aeris_runtime.product_native09 import verify_originals
from planning.betarc01.archive.archive_rc01 import INDEX_MAGIC, MAGIC, verify_archive_index_rc01
from planning.betarc01.archive.common_rc01 import HASH, canonical, decode, original_ref, regular, sha
from planning.betarc01.continuation_h13.anchor import _closed_unused
from planning.betarc01.tar_profile_h7.reader import native_tar

PIN_FORMAT = 'aeris-open-journal11-offline-input-pins'
PACKAGE = 'vn.rtr.aeris.betasim09'
INDEX = 'files/product-input-registry17/highwater.aj17'
NATIVE_ROOT = 'evidence/nativejournal17/candidates'
MAX_TAR = 192 * 2**20
MAX_SOURCE_BYTES = 32 * 2**20


def need(condition, code):
    if not condition:
        raise ValueError(code)


def path_fact(path, within, maximum):
    path = Path(path)
    need(path.is_absolute() and path == path.resolve() and path.is_relative_to(within)
         and not any(p.is_symlink() for p in (path, *path.parents)), 'EXACT_ORIGINAL_PATH')
    info = path.stat()
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= maximum,
         'EXACT_BOUNDED_REGULAR_ORIGINAL')
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def expected_manifest(repo, identity):
    need(type(identity) is str and HASH.fullmatch(identity), 'EXACT_CANDIDATE_SHA')
    path = repo / NATIVE_ROOT / identity / 'candidate.json'
    original = regular(path, 2**20, within=repo / NATIVE_ROOT)
    manifest = decode(original)
    need(original == canonical(manifest) + b'\n' and sha(canonical(manifest)) == identity,
         'CANDIDATE_MANIFEST_ORIGINAL_IDENTITY')
    need(manifest['native']['package'] == PACKAGE and manifest['simulationOnly'] is True,
         'SIMULATION_NATIVE_SOURCE_SCOPE')
    return manifest


def status_store_sha(root):
    """Exact bounded file-table digest, including the original receipt streams."""
    need(root.is_absolute() and root == root.resolve() and root.is_dir()
         and not any(p.is_symlink() for p in (root, *root.parents)), 'SOURCE_STORE_PATH')
    rows = []
    total = 0
    entries = 0
    for path in root.rglob('*'):
        entries += 1
        need(entries <= 1024 and not path.is_symlink(), 'SOURCE_STORE_ENTRY_BOUND_OR_ALIAS')
        if path.is_dir():
            continue
        info = path.stat()
        need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 <= info.st_size <= MAX_SOURCE_BYTES,
             'SOURCE_STORE_REGULAR')
        total += info.st_size
        need(total <= MAX_SOURCE_BYTES, 'SOURCE_STORE_TOTAL32M')
        if info.st_size:
            raw = regular(path, MAX_SOURCE_BYTES, within=root)
        else:
            with path.open('rb') as empty:
                opened = os.fstat(empty.fileno())
                need((opened.st_dev, opened.st_ino) == (info.st_dev, info.st_ino)
                     and empty.read(1) == b'', 'SOURCE_STORE_EXACT_EMPTY')
            raw = b''
        rows.append([path.relative_to(root).as_posix(), len(raw), sha(raw)])
    need(rows, 'SOURCE_STORE_NONEMPTY')
    return sha(canonical(sorted(rows)))


def _verified_original_rows(repo, stores, native):
    all_rows = []
    for evidence in stores:
        need(type(evidence) is dict and set(evidence) == {'slot', 'run', 'candidateSHA256', 'storeSHA256'},
             'ORIGINAL_STATUS_STORE_PIN_SCHEMA')
        slot, run = evidence['slot'], evidence['run']
        need(type(slot) is str and re.fullmatch(r'g[0-9]{3}', slot) and type(run) is str
             and re.fullmatch(r'beta-rc01-[a-z0-9-]{1,72}', run), 'ORIGINAL_STATUS_FIXED_PATH')
        root = repo / 'evidence/betarc01' / slot / 'sessions' / run / 'android-api'
        manifest = expected_manifest(repo, evidence['candidateSHA256'])
        same = ('APK_SHA256', 'sourceSHA256', 'productProtocolSHA256', 'journalLifecycleProtocolSHA256')
        need(all(manifest['native'][key] == native[key] for key in same), 'ORIGINAL_STATUS_SAME_APK_SOURCE_PROTOCOL')
        need(type(evidence['storeSHA256']) is str and HASH.fullmatch(evidence['storeSHA256'])
             and status_store_sha(root) == evidence['storeSHA256'], 'ORIGINAL_STATUS_STORE_SHA')
        verified = verify_originals(root, manifest)
        requests = read_receipts(root, 'request')
        need(1 <= len(requests) <= 240 and verified['count'] == len(requests), 'ORIGINAL_STATUS_COUNT')
        for request, observation in zip(requests, verified['observations'], strict=True):
            raw = read_ref(root, request['snapshotRef'])
            status = decode(raw)
            need(status['requestNonce'] == request['requestNonce'] == observation['requestNonce']
                 and status['pid'] == observation['pid'] and status['processEpoch'] == observation['processEpoch'],
                 'ORIGINAL_STATUS_NONCE_PID_EPOCH')
            all_rows.append((evidence['candidateSHA256'], status, raw))
        need(status_store_sha(root) == evidence['storeSHA256'], 'ORIGINAL_STATUS_STORE_CHANGED')
    return all_rows


def verifier_provenance(manifest):
    modules = (
        'planning.betarc01.tar_profile_h7.reader',
        'planning.betarc01.archive.archive_rc01',
        'planning.nativejournal17.receiver17',
        'planning.betarc01.continuation_h13.anchor',
        'aeris_runtime.once_reader',
        'aeris_runtime.product_native09',
        'aeris_runtime.status15_reader',
        'aeris_runtime.reconcile_h13',
    )
    product_pins = manifest.get('productSourceSHA256', {})
    source_pins = manifest.get('sourceSHA256', {})
    rows = {}
    for name in modules:
        module = importlib.import_module(name)
        path = Path(module.__file__).resolve()
        base = ACTIVE / 'source' if name.startswith('aeris_runtime.') else REPO
        logical = path.relative_to(base).as_posix()
        used = sha(regular(path, 2**20, within=base))
        expected = (source_pins if name.startswith('aeris_runtime.') else product_pins).get(logical)
        rows[name] = {'path': path.relative_to(REPO).as_posix(), 'actualSHA256': used,
                      'captureCandidateExpectedSHA256': expected,
                      'matchesCaptureCandidatePin': used == expected}
    return rows


def decision(status, **fields):
    return {'format': 'aeris-open-journal11-offline-preflight', 'version': 1, 'status': status,
            'archiveAuthorized': False, 'authorityRestorable': False,
            'liveDeviceStateEstablished': False, 'flightAcceptance': False, **fields}


def evaluate(pins, *, repo=REPO):
    required = {'format', 'version', 'scope', 'candidateSHA256', 'nativeAPKSHA256', 'nativeSourceSHA256',
                'expectedRegistryHead', 'originalTar', 'captureOriginal', 'archiveReceivers', 'sourceStores'}
    need(type(pins) is dict and set(pins) == required and pins['format'] == PIN_FORMAT
         and type(pins['version']) is int and pins['version'] == 1
         and pins['scope'] in ('COLD_G109_OBSERVATION', 'HISTORICAL_M801_OBSERVATION', 'OFFLINE_ORIGINAL_OBSERVATION'),
         'EXACT_OFFLINE_PINS_SCHEMA')
    head = pins['expectedRegistryHead']
    need(type(head) is str and HASH.fullmatch(head) and head != '0' * 64, 'EXTERNAL_EXACT_TERMINAL_HEAD_REQUIRED')
    candidate = pins['candidateSHA256']
    manifest = expected_manifest(repo, candidate)
    native = manifest['native']
    need(native['APK_SHA256'] == pins['nativeAPKSHA256'] and native['sourceSHA256'] == pins['nativeSourceSHA256'],
         'SELECTED_NATIVE_APK_AND_SOURCE')
    ref = pins['originalTar']
    need(type(ref) is dict and set(ref) == {'path', 'bytes', 'sha256'} and type(ref['path']) is str
         and type(ref['bytes']) is int and type(ref['sha256']) is str and HASH.fullmatch(ref['sha256']), 'TAR_PIN_SCHEMA')
    path = Path(ref['path'])
    capture = decode(original_ref(pins['captureOriginal'], 32768, within=repo / 'evidence/betarc01'))
    need(capture.get('candidateSHA256') == candidate and type(capture.get('version')) is int
         and capture['version'] == 1 and capture.get('authorityRestorable') is False, 'ORIGINAL_CAPTURE_SOURCE')
    capture_path = Path(pins['captureOriginal']['path'])
    case = path.parents[2]
    if capture.get('format') == 'aeris-root-closed-native-inputs':
        need(capture_path == case / 'reports/native-closed-inputs-01.json' and path.name == 'native-closed.tar',
             'ORIGINAL_CLOSED_CAPTURE_PATH')
        captured = capture.get('tar')
    else:
        need(capture.get('format') == 'aeris-h10-forensic-raw-observation'
             and capture.get('disposition') == 'FORENSIC_NOT_QUALIFICATION_NOT_G1'
             and capture_path == case / 'reports/forensic-capture-h10.json'
             and path.name == 'native-restart-metadata.tar', 'ORIGINAL_FORENSIC_CAPTURE_SCOPE')
        captured = capture.get('rootPrivateBackup')
        need(type(captured) is dict and captured.get('captureComplete') is True
             and type(captured.get('exit')) is int and captured['exit'] == 0
             and captured.get('readOnlyExport') is True, 'ORIGINAL_COMPLETE_FORENSIC_CAPTURE')
    need(type(captured) is dict and all(type(captured.get(k)) is type(v) and captured[k] == v for k, v in ref.items()),
         'ORIGINAL_CAPTURE_EXACT_TAR_JOIN')
    if pins['scope'] == 'COLD_G109_OBSERVATION':
        need(case == repo / 'evidence/betarc01/g109', 'COLD_G109_CASE_SCOPE')
    if pins['scope'] == 'HISTORICAL_M801_OBSERVATION':
        need(case == repo / 'evidence/betarc01/m801', 'HISTORICAL_M801_CASE_SCOPE')
    before = path_fact(path, repo / 'evidence/betarc01', MAX_TAR)
    need(before[2] == ref['bytes'], 'TAR_PIN_BYTE_COUNT')
    scan = native_tar(path, ref['sha256'], allow_empty_active=True)
    need(path_fact(path, repo / 'evidence/betarc01', MAX_TAR) == before
         and scan['transportProfile']['rawSHA256'] == ref['sha256'] and scan['tarBytes'] == ref['bytes'],
         'TAR_ORIGINAL_CHANGED_OR_NOT_PINNED')
    receivers = pins['archiveReceivers']
    need(type(receivers) is list and len(receivers) <= 8, 'ORIGINAL_RECEIVER_LIST_BOUND')
    exact_receivers = {}
    for item in receivers:
        raw = original_ref(item, 32768, within=repo / 'evidence/betarc01')
        digest = sha(raw)
        need(digest not in exact_receivers, 'ORIGINAL_RECEIVER_DUPLICATE')
        exact_receivers[digest] = raw
    stores = pins['sourceStores']
    need(type(stores) is list and len(stores) <= 8, 'ORIGINAL_SOURCE_STORES8')
    args = {'source_candidate': candidate, 'archive_receivers': exact_receivers, 'approved_sources': [],
            'node': 'NOT_USED_ALL_UNUSED_ONLY'}
    provenance = verifier_provenance(manifest)
    if pins['scope'] == 'COLD_G109_OBSERVATION':
        need(all(row['matchesCaptureCandidatePin'] for row in provenance.values()), 'G109_HELD_VERIFIER_SOURCE_DRIFT')
    proof = verify_archive_index_rc01(scan, head, **args)
    need(proof['registryHead'] == head and proof['pendingTransactions'] == 0,
         'PIN_MUST_EQUAL_ACTUAL_TERMINAL_REGISTRY_HEAD')
    generations = sorted(scan['journals'])
    need(proof['activeJournals'] == len(generations), 'EXACT_ALL_DIRECT_MEMBER_COUNT')
    if not generations:
        return decision('NO_DIRECT_MEMBERS_TO_ARCHIVE', scope=pins['scope'], registryHead=head, directMembers=[])
    # Classification uses the already replayed exact rows. A header alone is
    # never used to infer a CLOSE. The positive path replays selected CLOSE for all.
    dispositions = {}
    committed = set()
    for row in scan['inputOriginals'][INDEX][len(INDEX_MAGIC):].splitlines():
        fields = row.split(b'\t')
        if fields[2] == b'GEN_COMMIT':
            commit = base64.b64decode(fields[3], validate=True).decode('ascii').split('\t')
            committed.add(commit[1])
        elif fields[2] == b'CLOSE':
            close = base64.b64decode(fields[3], validate=True).decode('ascii').split('\t')
            dispositions[close[0]] = close[4]
    members = [{'generation': generation, 'registryDisposition': dispositions.get(generation, 'OPEN' if generation in committed else 'UNKNOWN_NO_DIRECT_CLOSE_ROW'),
                'journalBytes': len(scan['journals'][generation]['raw']),
                'journalRecords': scan['journals'][generation]['records'],
                'originalSourceCloseVerified': False} for generation in generations]
    context = {'scope': pins['scope'], 'candidateSHA256': candidate, 'nativeAPKSHA256': native['APK_SHA256'],
               'nativeSourceSHA256': native['sourceSHA256'], 'registryHead': head, 'originalTARSHA256': ref['sha256'],
               'archivedJournals': proof['archivedJournals'], 'directMembers': members,
               'verifierProvenance': provenance}
    if any(member['registryDisposition'] in ('OPEN', 'UNRESOLVED') for member in members):
        return decision('BLOCKED_DIRECT_OPEN_OR_UNRESOLVED', sourceClosedStatusReplay='NOT_RUN_BLOCKED_BY_REGISTRY', **context)
    if any(member['registryDisposition'] == 'UNKNOWN_NO_DIRECT_CLOSE_ROW' for member in members):
        return decision('UNKNOWN_MISSING_ORIGINAL_DIRECT_CLOSE_ROW', **context)
    verify_archive_index_rc01(scan, head, require_selected_closed=generations, **args)
    if any(member['registryDisposition'] != 'UNUSED' for member in members):
        return decision('UNKNOWN_USED_MEMBER_NEEDS_ORIGINAL_APPROVED_SOURCE_CAPSULE', **context)
    if not stores:
        return decision('UNKNOWN_MISSING_ORIGINAL_SOURCE_CLOSE', **context)
    candidates = _verified_original_rows(repo, stores, native)
    # Keep the latest observed STATUS for each source producer and reject an
    # ambiguous generation appearing in another producer/source store.
    latest = {}
    for source_candidate, status, raw in candidates:
        generation = status['input']['journal']['generation']
        if generation not in generations:
            continue
        identity = (source_candidate, status['pid'], status['processEpoch'], status['input']['producerKeyId'])
        prior = latest.get(generation)
        need(prior is None or prior[0] == identity, 'AMBIGUOUS_GENERATION_PRODUCER')
        latest[generation] = (identity, status, raw)
    if set(latest) != set(generations):
        return decision('UNKNOWN_MISSING_ORIGINAL_SOURCE_CLOSE', **context)
    for field in (2, 3):
        need(len({entry[0][field] for entry in latest.values()}) == len(latest),
             'ONE_PRODUCER_CANNOT_PROVE_DISTINCT_GENERATIONS')
    for member in members:
        generation = member['generation']
        identity, status, raw = latest[generation]
        journal = scan['journals'][generation]['raw']
        found = scan['files'].get('files/product-observations01/status-' + status['requestNonce'] + '.json')
        need(found == {'bytes': len(raw), 'sha256': sha(raw)}, 'ORIGINAL_CLOSE_STATUS_BYTES_NOT_IN_PINNED_TAR')
        need(journal == MAGIC and member['journalRecords'] == 0, 'UNUSED_BYTES_ZERO_RECORDS')
        _closed_unused(status, journal)
        member.update(originalSourceCloseVerified=True, sourceCandidateSHA256=identity[0],
                      sourcePID=identity[1], sourceProcessEpoch=identity[2], sourceProducerKeyId=identity[3],
                      originalSTATUSNonce=status['requestNonce'], originalSTATUSSHA256=sha(raw))
    return decision('OFFLINE_ALL_DIRECT_UNUSED_CLOSED_EVIDENCE_ELIGIBLE_FOR_REVIEW', **context)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--pins', type=Path, required=True)
    parser.add_argument('--pins-sha256', required=True)
    options = parser.parse_args(argv)
    try:
        raw = regular(options.pins, 32768)
        need(HASH.fullmatch(options.pins_sha256) and sha(raw) == options.pins_sha256, 'EXTERNAL_PIN_MANIFEST_SHA')
        value = evaluate(decode(raw))
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, IndexError) as error:
        value = decision('REFUSED_INVALID_OR_UNVERIFIED_ORIGINALS', reason=str(error)[:256])
    print(json.dumps(value, ensure_ascii=False, sort_keys=True))
    return 0 if value['status'].startswith('OFFLINE_ALL_DIRECT_') else 2


if __name__ == '__main__':
    raise SystemExit(main())
