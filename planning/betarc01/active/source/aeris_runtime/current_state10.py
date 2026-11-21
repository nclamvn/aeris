"""Post-disposal cold anchor. G108 itself remains a failed native attempt."""
from pathlib import Path
from types import SimpleNamespace
import base64
import re

from . import current_state08 as previous
from .forensic_h13 import verify_capture
from .installclosure_h4 import original_command
from .metadata_budget import encoded
from .native17 import decode, need, sha, workspace17
from .once_reader import read_ref, read_receipts
from .paths import PACKAGE_ROOT, repository
from .sdk_shutdown05 import normal_close

ASSET = 'aeris_runtime/assets/current-state10-originals.json'
RAW_SHA = '184b84e9afc7789cf8020e8ee08a0cb4690e2d124cea6977a1ae8f43375ee92a'
HEAD = 'ff73c82d281a015d2c5e22bc2a61aef820912d5670db6d02ff467cabfe6341e2'
G108 = '994f88fa1eeb5e744c42164ef87349a9896a7e6f161523a69b70af18598e3e0c'
G108_BOOT = 'b5279330-4fa5-4b9c-9461-735fe75109ad'
CLOSED = '1bcb1edfaacb4bbab5548294dd591806'
FORENSIC_RUN = 'beta-rc01-forensic-ui08'
FORENSIC_ROOT = Path('evidence/betarc01/m1605')
FORENSIC_REPORT = FORENSIC_ROOT/'reports/forensic-capture-h10.json'
FORENSIC_TAR = FORENSIC_ROOT/'sessions'/FORENSIC_RUN/'native-restart-metadata.tar'
G108_ROOT = Path('evidence/betarc01/g108')
G108_SESSION = G108_ROOT/'sessions/beta-rc01-native-ui08'


def asset():
    raw = (PACKAGE_ROOT/'assets/current-state10-originals.json').read_bytes()
    need(0 < len(raw) <= 65536, 'CURRENT10_ASSET_BOUND')
    value = decode(raw)
    state = value['state']
    expected = {
        'format': 'aeris-current-private-state10-counts',
        'version': 1,
        'anchorRawSHA256': RAW_SHA,
        'registryHead': HEAD,
        'lifetimeGenerations': 12,
        'archivedGenerations': 8,
        'directGenerations': sorted(previous.asset()['state']['directGenerations'] + [CLOSED]),
        'inputRecords': 0,
        'newCaseMaximumGenerations': 2,
        'authorityRestorable': False,
    }
    need(value['format'] == 'aeris-current-private-state10'
         and type(value['version']) is int and value['version'] == 1
         and value['observedCandidateSHA256'] == G108
         and value['raw'] == {'path': str(FORENSIC_TAR), 'bytes': 272384, 'sha256': RAW_SHA}
         and all(type(state.get(key)) is type(item) and state[key] == item
                 for key, item in expected.items()) and set(state) == set(expected),
         'CURRENT10_EXACT_ANCHOR')
    need(value['quarantine'] == previous.asset()['quarantine']
         and len(value['table']['files']) == 90 and len(value['table']['directories']) == 9,
         'CURRENT10_TABLE_AND_OPEN')
    return value


def state_descriptor():
    value = asset()
    return {
        'format': 'aeris-current10-source-bound-state-reference',
        'version': 1,
        'assetSourcePath': ASSET,
        'assetSHA256': sha((PACKAGE_ROOT/'assets/current-state10-originals.json').read_bytes()),
        'state': value['state'],
        'quarantine': value['quarantine'],
    }


def _manifest(repo, value):
    manifest = decode((repo/'evidence/nativejournal17/candidates'/G108/'candidate.json').read_bytes())
    need(sha(encoded(manifest).rstrip(b'\n')) == G108
         and manifest['native']['APK_SHA256'] == value['APKSHA256']
         and manifest['native']['sourceSHA256'] == value['nativeSourceSHA256'],
         'CURRENT10_G108_EXACT_CANDIDATE')
    return manifest


def _forensic(repo, manifest):
    root = repo/FORENSIC_ROOT
    report_raw = (repo/FORENSIC_REPORT).read_bytes()
    report = decode(report_raw)
    api = root/'sessions'/FORENSIC_RUN/'android-api'
    row, boot, _ = original_command(api, report['samples'][-1]['commandRefs']['boot'],
                                    ['cat', '/proc/sys/kernel/random/boot_id'])
    adb = decode(read_ref(api, row['argvRef']))[0]
    owner = SimpleNamespace(root=root, digest=G108, manifest=manifest,
                            case={'device': SimpleNamespace(root=api, adb=adb)})
    proof = verify_capture(owner, {'forensicOnlyH10': report}, current10_historical=True)
    need(proof['actualKernelBootUUID'] == boot.decode().strip()
         and report['priorKernelBootUUID'] == G108_BOOT
         and proof['rawSHA256'] == RAW_SHA
         and Path(report['rootPrivateBackup']['path']) == repo/FORENSIC_TAR
         and not read_receipts(api, 'request'), 'CURRENT10_EXACT_FORENSIC_RAW_NO_REQUESTS')

    proc = decode((root/'diagnostics/guardian-process/close.json').read_bytes())
    normal_close(root, proc, G108, manifest)
    terminal = decode((root/'reports/owner-terminal.json').read_bytes())
    need(terminal['candidateSHA256'] == G108
         and terminal['status'] == 'FORENSIC_CAPTURE_CLOSED_AWAITING_INDEPENDENT_SEMANTICS_NOT_QUALIFICATION_NOT_G1'
         and all(terminal.get(k) is False for k in ('SDKQualificationClaimed', 'G1AcceptanceClaimed',
                 'registrySemanticsChecked', 'flightAcceptance', 'authorityRestorable')),
         'CURRENT10_FORENSIC_SCOPE')
    outer = decode((root.parent/'ROOT-LAUNCH-M1605.json').read_bytes())
    need(outer['slot'] == 'm1605' and type(outer['returncode']) is int and outer['returncode'] == 0
         and outer['outerReason'] is None and outer['outputEOFProven'] is True
         and outer['captureComplete'] is True and outer['automaticRetry'] is False
         and outer['flightAcceptance'] is False, 'CURRENT10_OUTER_NORMAL_EOF')
    for kind in ('stdout', 'stderr'):
        raw = (root.parent/f'ROOT-LAUNCH-M1605.{kind}.txt').read_bytes()
        need(len(raw) == outer['capturedOutputBytes'][kind] == outer['originalOutputBytes'][kind]
             and sha(raw) == outer['capturedSHA256'][kind], 'CURRENT10_OUTER_ORIGINAL_CAPTURE')
    return {
        'scope': 'CURRENT_FORENSIC_M1605_NORMAL_RAW_ANCHOR_NOT_QUALIFICATION',
        'slot': 'm1605',
        'candidateSHA256': G108,
        'reportSHA256': sha(report_raw),
        'kernelBootUUID': boot.decode().strip(),
        'baseAPK': report['baseAPK'],
        'report': report,
        'qualification': False,
    }


def source_replay():
    value = asset()
    repo = repository()
    for name, row in value['inputs'].items():
        path = repo/name
        need(path.is_relative_to(repo/'evidence') and path.is_file()
             and not any(q.is_symlink() for q in [path, *path.parents])
             and path.stat().st_size == row['bytes'] and sha(path.read_bytes()) == row['sha256'],
             'CURRENT10_SOURCE_ORIGINAL:' + name)
    old = previous.source_replay()
    manifest = _manifest(repo, value)
    cold = repo/G108_SESSION/'native-journal17-after-first-close.tar'
    initial = repo/G108_SESSION/'native-restart-metadata.tar'
    api = repo/G108_SESSION/'android-api'
    first = decode((repo/G108_ROOT/'reports/native17-first-public-review.json').read_bytes())
    need(first['journalGeneration'] == CLOSED and first['sourceClosed'] is True
         and first['unusedRecords'] == 0
         and len(read_receipts(api, 'request')) == 3,
         'CURRENT10_G108_ORIGINAL_FIRST_CLOSE_STATUS')
    owner = SimpleNamespace(root=repo/G108_ROOT, manifest=manifest)
    case = {'device': SimpleNamespace(root=api), 'firstNative17': first,
            'continuationColdBackupH11': {'path': str(initial)}}
    previous.verify_progress(owner, case, {'path': str(cold), 'sha256': RAW_SHA}, 'first-close',
                             selected_closed=[CLOSED], replay=lambda: old, expected_slot='g108')
    table, scan = previous.historical.rich(cold, RAW_SHA)
    raw_table, _ = previous.historical.rich(repo/FORENSIC_TAR, RAW_SHA)
    need(raw_table == table == value['table'] and workspace17(cold) == workspace17(initial),
         'CURRENT10_M1605_G108_EQUAL_COMPLETE_TABLE_AND_WORKSPACE')

    old_index = old['scan']['inputOriginals'][previous.INDEX]
    index = scan['inputOriginals'][previous.INDEX]
    need(index.startswith(old_index), 'CURRENT10_PREVIOUS_REGISTRY_PREFIX')
    rows = [line.split(b'\t') for line in index[len(old_index):].splitlines()]
    need([row[2] for row in rows] == [b'GEN_BEGIN', b'GEN_COMMIT', b'CLOSE']
         and all(CLOSED in base64.b64decode(row[3], validate=True).decode().split('\t')
                 for row in rows), 'CURRENT10_ONLY_FRESH_CLOSED_NOT_OLD_OPEN')
    open_path = 'files/product-input01/' + previous.OPEN + '.aj02'
    need(scan['inputOriginals'][open_path] == old['scan']['inputOriginals'][open_path] == previous.MAGIC,
         'CURRENT10_OPEN_BYTES_EXACT')
    closed_unused = [*old['closedUnused'], {'generation': CLOSED}]
    storage = previous.verify_storage(
        cold, RAW_SHA, previous.HEAD, source_candidate=G108,
        archive_receivers=[old['archiveReceiver']], approved_sources=[], node='NOT_CALLED_UNUSED_ONLY',
        require_selected_closed=[row['generation'] for row in closed_unused],
    )
    need(storage['registryHead'] == HEAD and storage['activeJournals'] == 4
         and storage['archivedJournals'] == 8 and storage['pendingTransactions'] == 0
         and storage['counters'] == {**old['registryProof']['counters'],
                                     'reservedGenerations': 12, 'committedGenerations': 12},
         'CURRENT10_EXACT_REGISTRY_COUNTERS')
    forensic = _forensic(repo, manifest)
    return {**old, 'asset': value, 'table': table, 'scan': scan, 'registryProof': storage,
            'closedUnused': closed_unused, 'quarantine': value['quarantine'], 'forensicPrior': forensic}


def reconcile(path, digest, *, source_candidate, native_apk_sha, native_source_sha):
    replay = source_replay()
    value = replay['asset']
    need(type(source_candidate) is str and re.fullmatch('[a-f0-9]{64}', source_candidate) is not None
         and native_apk_sha == value['APKSHA256'] and native_source_sha == value['nativeSourceSHA256'],
         'CURRENT10_CANDIDATE_APK_SOURCE')
    table, scan = previous.historical.rich(path, digest)
    need(table == replay['table'], 'CURRENT10_EXACT90_COLD_STATE')
    return {
        'format': 'aeris-current10-cold-reconciliation',
        'version': 1,
        'status': 'CURRENT90_OPEN_QUARANTINED_NOT_AUTHORITY',
        'candidateSHA256': source_candidate,
        'TARSHA256': digest,
        'anchorTARSHA256': RAW_SHA,
        'registryHead': HEAD,
        'pendingTransactions': 0,
        'registryProof': {**replay['registryProof'], 'sourceCandidateSHA256': source_candidate,
                          'nativeTARSHA256': digest},
        'tarTransportProfile': scan['transportProfile'],
        'fileTableSHA256': sha(encoded(table)),
        'fileCount': 90,
        'directoryCount': 9,
        'closedUnused': replay['closedUnused'],
        'quarantine': replay['quarantine'],
        'authorityRestorable': False,
        'flightAcceptance': False,
        'continuousFilesystemAntiRollbackClaim': False,
    }


def forensic_prior(manifest):
    replay = source_replay()
    value = replay['asset']
    need(manifest['native']['APK_SHA256'] == value['APKSHA256']
         and manifest['native']['sourceSHA256'] == value['nativeSourceSHA256'],
         'CURRENT10_FORENSIC_SAME_NATIVE')
    return replay['forensicPrior']


def verify_progress(owner, case, export, stage, *, selected_closed=()):
    return previous.verify_progress(owner, case, export, stage, selected_closed=selected_closed,
                                    replay=source_replay, expected_slot='g109', state_version='10')
