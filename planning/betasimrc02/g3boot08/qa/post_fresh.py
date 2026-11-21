"""Read-only cold acceptance of exactly BOOT08 m3301, not G1 or flight.

Run only after the original Root and its children exit. No writer, process,
MetadataBudget instance, lock acquisition or report publication is created.
"""
from pathlib import Path
from types import SimpleNamespace
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
CANDIDATE = 'b9a8bc16477948e9b4f7480ffa092a42b57c6f8f07116c79c52ce5266a16cb56'
SLOT = 'm3301'
RUN = 'beta-rc01-boot08-install'


def need(ok, reason):
    if not ok:
        raise ValueError('POST_FRESH_' + reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pairs(items):
    value = {}
    for key, item in items:
        need(key not in value, 'DUPLICATE_JSON_KEY')
        value[key] = item
    return value


def original(path, maximum):
    path = Path(path)
    need(path.is_absolute() and path.is_file()
         and not any(p.is_symlink() for p in (path, *path.parents)),
         'ORIGINAL_REGULAR_NO_ALIAS')
    before = path.stat()
    need(before.st_nlink == 1 and 0 < before.st_size <= maximum,
         'ORIGINAL_BOUND')
    raw = path.read_bytes()
    after = path.stat()
    need(len(raw) == before.st_size
         and (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns,
              before.st_ctime_ns) ==
             (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns,
              after.st_ctime_ns), 'ORIGINAL_CHANGED')
    return raw, json.loads(raw, object_pairs_hook=pairs,
                          parse_constant=lambda _: need(False, 'NONFINITE_JSON'))


def dead(pid):
    need(type(pid) is int and 1 < pid < 2**31 and pid != os.getpid(),
         'ORIGINAL_OWNED_PID')
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return
    except PermissionError:
        need(False, 'PID_LIVENESS_UNKNOWN')
    need(False, 'ORIGINAL_PID_STILL_PRESENT')


def main():
    need(len(sys.argv) == 1, 'NO_OVERRIDE_OR_ACTOR_ARGUMENTS')
    selected = ROOT / 'evidence/nativejournal17/candidates' / CANDIDATE
    need(not any(n == 'aeris_runtime' or n.startswith('aeris_runtime.')
                 for n in sys.modules), 'NO_CACHED_RUNTIME')
    os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),
                      AERIS_CANDIDATE_DIR=str(selected),
                      AERIS_CANDIDATE_SHA256=CANDIDATE,
                      PYTHONDONTWRITEBYTECODE='1')
    sys.path[:0] = [str(selected / 'source'), str(ROOT)]
    from aeris_runtime.candidate import load
    from aeris_runtime.entry import module_origin_receipt
    from aeris_runtime.integrated_release import config, genesis_anchor, metadata_root, roles
    from aeris_runtime.fresh_contract import verify_fresh_cold_close
    from aeris_runtime.sdk_shutdown05 import normal_close
    from aeris_runtime.metadata_campaign import Escrow, canonical
    from aeris_runtime.metadata_budget import encoded, CLOSURE, CLOSING_OWNERS, OWNERS

    manifest = load(selected, CANDIDATE)
    module_origin_receipt(selected)
    declared = roles()['fresh-install']
    need(declared['slot'] == SLOT and declared['run'] == RUN
         and declared['driver'] == 'forensic', 'EXACT_INSTALL_ROLE')
    scope = ROOT / 'evidence/betarc01' / SLOT
    terminal_raw, terminal = original(scope / 'reports/owner-terminal.json', 4096)
    need(terminal == dict(format='aeris-fresh-bootstrap-terminal',
                         status='FRESH_GENESIS_COLD_CLOSED_NOT_G1_NOT_FLIGHT',
                         candidateSHA256=CANDIDATE, normalExitZero=True,
                         activityStarted=False, APStarted=False,
                         flightAcceptance=False, authorityRestorable=False),
         'EXACT_TERMINAL_NOT_ACCEPTANCE')
    local_raw, local = original(scope / 'metadata-budget/metadata-ledger.json', 128*1024)
    # Fail before deeper replay if this owner is still live or incomplete.
    need(local.get('phase') == 'CLOSED' and local.get('closed') is True
         and not local.get('failed') and not local.get('inFlight')
         and not local.get('leaseActors') and not local.get('normalReserve')
         and not local.get('normalCleanupReserve') and local.get('normalDrain') is None,
         'LOCAL_CLOSED_NO_PENDING_OWNER')
    dead(local['rootPID'])
    _, physical = original(scope / 'diagnostics/guardian-process/close.json', 4096)
    _, launch = original(scope / 'guardian/launch.json', 16384)
    dead(physical['pid'])
    dead(launch['pid'])
    _, spec = original(ROOT / config()['profileSpec'], 131072)
    normal = normal_close(scope, physical, CANDIDATE, manifest, spec=spec)
    need(normal['normalSDKAndGuardianExitZero'] is True, 'SDK_GUARDIAN_COLD_CLOSE')
    proof_raw, proof = original(scope / 'reports/fresh-result.json', 32768)
    owner = SimpleNamespace(root=scope, digest=CANDIDATE, manifest=manifest)
    verified = verify_fresh_cold_close(owner, proof)
    anchor = genesis_anchor()
    need(verified['coldGenesisVerified'] is True
         and anchor['scope'] == 'RAW_FRESH_INSTALL_GENESIS_ONLY_NOT_G1_OR_BETA_ACCEPTANCE',
         'RAW_GENESIS_VERIFIED')

    case_raw, case = original(scope / 'reports/native-maintenance-case-closure.json', 32768)
    need(case['status'] == 'NATIVE_MAINTENANCE_CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE'
         and case['activityStarted'] is False and case['APStarted'] is False
         and case['originalPrivateBytesConserved'] is True
         and case['flightAcceptance'] is False and case['authorityRestored'] is False
         and case['monitorStarted'] is False and case['monitorDurableDrainClaimed'] is False,
         'COLD_CASE_SCOPE')
    writer = case['writer']
    need(writer['closed'] is True and writer['failure'] is None
         and writer['observerFailure'] is None and writer['allRoleThreadsStopped'] is True
         and writer['threadStopped'] is True, 'ORIGINAL_WRITER_CLOSED')
    monitor = case['monitor']
    no_actor = monitor['noActorProof']
    need(monitor['format'] == 'aeris-resource-monitor-closure'
         and monitor['version'] == 2 and monitor['status'] == 'CLOSED_NO_ACTOR_NOT_ACCEPTANCE'
         and monitor['disposition'] == 'NOT_STARTED_NO_ACTOR'
         and monitor['failure'] is None and monitor['durablyDrained'] is False
         and monitor['health'] is None and monitor['guardianOriginalPrefix'] is None
         and no_actor['startAttempted'] is False and no_actor['startAttempts'] == 0
         and no_actor['startPhase'] == 'NEVER_ATTEMPTED'
         and all(no_actor[k] is True for k in ('healthObjectAbsent', 'threadObjectAbsent', 'entryAbsent'))
         and no_actor['monitorLeaseClaims'] == 0
         and no_actor['originalBudgetRoot'] == str(scope / 'metadata-budget')
         and no_actor['originalLedgerSourceIdentity'] == local['sourceIdentity']
         and no_actor['monitorSourceSHA256'] == manifest['sourceSHA256']['aeris_runtime/monitor.py']
         and local['writes'] >= no_actor['originalLedgerWrites'] + 1,
         'POSITIVE_ORIGINAL_NO_MONITOR_ACTOR')
    _, original_monitor = original(scope / 'sessions' / RUN / 'resources/resource-close.json', 32768)
    need(monitor == original_monitor, 'CASE_ORIGINAL_MONITOR_JOIN')

    # This class's constructor and read() do not acquire/create a lock or write.
    state, _, snapshots = Escrow(metadata_root(), CANDIDATE, config()).read()
    need(state['completed'] == 1 and state['active'] is None and state['mockOnly'] is False
         and len(state['history']) == 1, 'ONE_NORMAL_COMMITTED_INSTALL')
    h = state['history'][0]
    need(h == dict(slot=SLOT, terminalSHA256=sha(terminal_raw),
                   ledgerSHA256=sha(canonical(local))), 'EXACT_COMMITTED_ORIGINALS')
    expected_identity = sha(encoded({name.removeprefix('aeris_runtime/'): digest
        for name, digest in manifest['sourceSHA256'].items()
        if Path(name).suffix in ('.py', '.json', '.txt')}))
    cap = local['normalDrainClosed']
    need(local['sourceIdentity'] == state['sourceIdentity'] == expected_identity
         and cap['release'] == CANDIDATE and cap['slot'] == SLOT
         and cap['rootPID'] == local['rootPID'] and cap['sourceIdentity'] == expected_identity
         and local['remaining'] == state['remaining']
         and set(local['remaining']) == set(OWNERS)
         and local['closureRemaining'] == state['closureRemaining'] == CLOSURE
         and local['closingOwners'] == state['closingOwners'] == CLOSING_OWNERS
         and local['releaseEscrow']['release'] == CANDIDATE
         and local['releaseEscrow']['slot'] == SLOT
         and local['releaseEscrow']['root'] == str(metadata_root())
         and local['releaseEscrow']['planSHA256'] == state['planSHA256'],
         'SOURCE_AND_NO_REFUND_HANDOFF')
    need(encoded(local) == local_raw, 'EXACT_LOCAL_LEDGER_CANONICAL')
    result = dict(format='aeris-boot08-root-post-fresh-cold-check', version=1,
                  status='FRESH_COLD_ORIGINALS_AND_NORMAL_HANDOFF_VERIFIED_NOT_G1',
                  candidateSHA256=CANDIDATE, slot=SLOT,
                  registryHead=anchor['registryHead'], privateTARSHA256=anchor['privateTARSHA256'],
                  coldResultSHA256=sha(proof_raw), maintenanceClosureSHA256=sha(case_raw),
                  terminalSHA256=sha(terminal_raw), ledgerSHA256=sha(local_raw),
                  escrowSnapshots=snapshots, completedRoles=1,
                  observedDeadPIDs=[local['rootPID'], physical['pid'], launch['pid']],
                  nextRole='sdk-first', newAdmissionStillRequired=True,
                  SDKPairAccepted=False, G1Accepted=False, flightAcceptance=False,
                  authorityRestorable=False, actorsStarted=False, filesWritten=False)
    raw = encoded(result)
    need(len(raw) <= 4096, 'OUTPUT4KiB')
    sys.stdout.buffer.write(raw)


if __name__ == '__main__':
    try:
        main()
    except BaseException as error:
        raw = (json.dumps(dict(status='REFUSED_NOT_ACCEPTANCE',
               error=type(error).__name__ + ':' + str(error)[:1536],
               actorsStarted=False, filesWritten=False, flightAcceptance=False),
               sort_keys=True, separators=(',', ':')) + '\n').encode()
        sys.stdout.buffer.write(raw)
        raise SystemExit(1)
