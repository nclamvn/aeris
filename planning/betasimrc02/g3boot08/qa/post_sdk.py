"""Read-only BOOT08 first/pair cold SDK acceptance, never G1 or flight.

No actor, writer, lock acquisition, budget construction or output file. Run
only after the requested prefix has normally finished and all its PIDs died.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse
import json
import os
import sys

sys.dont_write_bytecode = True
from post_fresh import ROOT, CANDIDATE, need, original, sha, dead


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--through', required=True,
                        choices=('sdk-first', 'sdk-second'))
    args = parser.parse_args()
    need(not any(n == 'aeris_runtime' or n.startswith('aeris_runtime.')
                 for n in sys.modules), 'SDK_NO_CACHED_RUNTIME')
    selected = ROOT / 'evidence/nativejournal17/candidates' / CANDIDATE
    os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),
                      AERIS_CANDIDATE_DIR=str(selected),
                      AERIS_CANDIDATE_SHA256=CANDIDATE,
                      PYTHONDONTWRITEBYTECODE='1')
    sys.path[:0] = [str(selected / 'source'), str(ROOT)]
    from aeris_runtime.candidate import load
    from aeris_runtime.entry import module_origin_receipt
    from aeris_runtime.integrated_release import config, genesis_anchor, metadata_root, roles
    from aeris_runtime.fresh_contract import verify_fresh_cold_close
    from aeris_runtime.fresh_qualification import verify_sdk, require_sdk_pair
    from aeris_runtime.sdk_shutdown05 import normal_close
    from aeris_runtime.metadata_campaign import Escrow, canonical
    from aeris_runtime.metadata_budget import encoded, OWNERS, CLOSURE, CLOSING_OWNERS

    manifest = load(selected, CANDIDATE)
    module_origin_receipt(selected)
    declared = roles()
    names = ['fresh-install', 'sdk-first']
    if args.through == 'sdk-second':
        names.append('sdk-second')
    need([(name, declared[name]['slot']) for name in names] ==
         [('fresh-install', 'm3301'), ('sdk-first', 'm3302')]
         + ([('sdk-second', 'm3303')] if args.through == 'sdk-second' else []),
         'SDK_EXACT_PREFIX')
    state, _, snapshots = Escrow(metadata_root(), CANDIDATE, config()).read()
    need(state['completed'] == len(names) and state['active'] is None
         and state['mockOnly'] is False and len(state['history']) == len(names),
         'SDK_EXACT_INACTIVE_COMMITTED_PREFIX')
    _, spec = original(ROOT / config()['profileSpec'], 131072)
    identity = sha(encoded({name.removeprefix('aeris_runtime/'): digest
        for name, digest in manifest['sourceSHA256'].items()
        if Path(name).suffix in ('.py', '.json', '.txt')}))
    anchor = genesis_anchor()
    prior_remaining = dict(OWNERS)
    rows = []
    observed_pids = []
    boots = [anchor['kernelBootUUID']]
    for index, name in enumerate(names):
        planned = declared[name]
        slot, run = planned['slot'], planned['run']
        scope = ROOT / 'evidence/betarc01' / slot
        terminal_raw, terminal = original(scope / 'reports/owner-terminal.json', 4096)
        local_raw, local = original(scope / 'metadata-budget/metadata-ledger.json', 128*1024)
        need(local['phase'] == 'CLOSED' and local['closed'] is True
             and not local['failed'] and not local['inFlight'] and not local['leaseActors']
             and not local['normalReserve'] and not local['normalCleanupReserve']
             and local['normalDrain'] is None, 'SDK_CLOSED_NO_PENDING_OWNER')
        need(state['history'][index] == dict(slot=slot,
                  terminalSHA256=sha(terminal_raw), ledgerSHA256=sha(canonical(local))),
             'SDK_ORIGINAL_COMMIT_HASH_JOIN')
        cap = local['normalDrainClosed']
        need(local['sourceIdentity'] == state['sourceIdentity'] == identity
             and cap['release'] == CANDIDATE and cap['slot'] == slot
             and cap['rootPID'] == local['rootPID'] and cap['sourceIdentity'] == identity
             and set(local['remaining']) == set(OWNERS)
             and all(type(value) is int and 0 <= value <= prior_remaining[owner]
                     for owner, value in local['remaining'].items())
             and local['closureRemaining'] == state['closureRemaining'] == CLOSURE
             and local['closingOwners'] == state['closingOwners'] == CLOSING_OWNERS
             and local['releaseEscrow']['release'] == CANDIDATE
             and local['releaseEscrow']['slot'] == slot
             and local['releaseEscrow']['root'] == str(metadata_root())
             and local['releaseEscrow']['planSHA256'] == state['planSHA256']
             and local_raw == encoded(local), 'SDK_MONOTONIC_SOURCE_HANDOFF')
        prior_remaining = local['remaining']
        _, physical = original(scope / 'diagnostics/guardian-process/close.json', 4096)
        _, launch = original(scope / 'guardian/launch.json', 16384)
        pids = [local['rootPID'], physical['pid'], launch['pid']]
        for pid in pids:
            dead(pid)
        observed_pids.extend(pids)
        normal = normal_close(scope, physical, CANDIDATE, manifest, spec=spec)
        need(normal['normalSDKAndGuardianExitZero'] is True,
             'SDK_ORIGINAL_NORMAL_PROCESS_CLOSE')
        owner = SimpleNamespace(root=scope, digest=CANDIDATE, manifest=manifest)
        if name == 'fresh-install':
            _, proof = original(scope / 'reports/fresh-result.json', 32768)
            verify_fresh_cold_close(owner, proof)
            need(terminal == dict(format='aeris-fresh-bootstrap-terminal',
                 status='FRESH_GENESIS_COLD_CLOSED_NOT_G1_NOT_FLIGHT',
                 candidateSHA256=CANDIDATE, normalExitZero=True, activityStarted=False,
                 APStarted=False, flightAcceptance=False, authorityRestorable=False),
                 'SDK_RETAINED_FRESH_TERMINAL')
        else:
            report_raw, report = original(scope / 'reports/fresh-sdk.json', 32768)
            store = scope / 'sessions' / run / 'android-api'
            owner.case = {'device': SimpleNamespace(root=store, adb=report['adb'])}
            verified = verify_sdk(owner, {'freshSDK': report})
            boot = verified['actualKernelBootUUID']
            need(boot not in boots, 'SDK_DISTINCT_ORIGINAL_COLD_BOOT')
            boots.append(boot)
            need(terminal == dict(status='FRESH_SDK_COLD_CLOSED_NOT_FLIGHT',
                 candidateSHA256=CANDIDATE, kernelBootUUID=boot,
                 flightAcceptance=False, authorityRestorable=False),
                 'SDK_EXACT_COLD_TERMINAL')
            rows.append(dict(role=name, slot=slot, kernelBootUUID=boot,
                             reportSHA256=sha(report_raw)))
        _, case = original(scope / 'reports/native-maintenance-case-closure.json', 32768)
        expected = ('SDK_ONLY_ADMINISTRATIVE_CLOSED_AWAITING_ROOT_ACCEPTANCE'
                    if name != 'fresh-install' else
                    'NATIVE_MAINTENANCE_CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE')
        writer, monitor = case['writer'], case['monitor']
        p = monitor['noActorProof']
        need(case['status'] == expected and case['activityStarted'] is False
             and case['APStarted'] is False and case['flightAcceptance'] is False
             and case['authorityRestored'] is False and case['monitorStarted'] is False
             and case['monitorDurableDrainClaimed'] is False
             and writer['closed'] is True and writer['failure'] is None
             and writer['observerFailure'] is None and writer['allRoleThreadsStopped'] is True
             and writer['threadStopped'] is True
             and monitor['status'] == 'CLOSED_NO_ACTOR_NOT_ACCEPTANCE'
             and monitor['disposition'] == 'NOT_STARTED_NO_ACTOR'
             and monitor['failure'] is None and monitor['durablyDrained'] is False
             and monitor['health'] is None and monitor['guardianOriginalPrefix'] is None
             and p['startAttempted'] is False and p['startAttempts'] == 0
             and p['startPhase'] == 'NEVER_ATTEMPTED'
             and all(p[k] is True for k in ('healthObjectAbsent', 'threadObjectAbsent', 'entryAbsent'))
             and p['monitorLeaseClaims'] == 0
             and p['originalBudgetRoot'] == str(scope / 'metadata-budget')
             and p['originalLedgerSourceIdentity'] == identity
             and p['monitorSourceSHA256'] == manifest['sourceSHA256']['aeris_runtime/monitor.py']
             and local['writes'] >= p['originalLedgerWrites'] + 1,
             'SDK_POSITIVE_MAINTENANCE_NO_ACTOR_CLOSE')
        _, monitor_original = original(scope / 'sessions' / run / 'resources/resource-close.json', 32768)
        need(monitor_original == monitor, 'SDK_ORIGINAL_MONITOR_JOIN')
    need(state['remaining'] == prior_remaining, 'SDK_CURRENT_GLOBAL_LOCAL_HANDOFF')
    pair = require_sdk_pair(manifest, CANDIDATE) if args.through == 'sdk-second' else None
    if pair is not None:
        need(pair == [{k: row[k] for k in ('slot', 'kernelBootUUID', 'reportSHA256')}
                      for row in rows], 'SDK_GENUINE_PAIR_RESULT_JOIN')
    result = dict(format='aeris-boot08-root-post-sdk-cold-check', version=1,
        status=('TWO_SDK_COLD_ORIGINALS_AND_NORMAL_HANDOFFS_VERIFIED_NOT_G1'
                if pair is not None else
                'FIRST_SDK_COLD_ORIGINALS_AND_NORMAL_HANDOFF_VERIFIED_NOT_PAIR'),
        candidateSHA256=CANDIDATE, through=args.through, completedRoles=len(names),
        originalSDKBoots=rows, genesisRegistryHead=anchor['registryHead'],
        privateTARSHA256=anchor['privateTARSHA256'], escrowSnapshots=snapshots,
        observedDeadPIDs=observed_pids, SDKPairVerified=pair is not None,
        nextRole='native-gate' if pair is not None else 'sdk-second',
        newAdmissionStillRequired=True, G1Accepted=False, flightAcceptance=False,
        authorityRestorable=False, actorsStarted=False, filesWritten=False)
    raw = encoded(result)
    need(len(raw) <= 4096, 'SDK_OUTPUT4KiB')
    sys.stdout.buffer.write(raw)


if __name__ == '__main__':
    try:
        main()
    except BaseException as error:
        sys.stdout.write(json.dumps(dict(status='REFUSED_NOT_ACCEPTANCE',
            error=type(error).__name__ + ':' + str(error)[:1536],
            actorsStarted=False, filesWritten=False, flightAcceptance=False),
            sort_keys=True, separators=(',', ':')) + '\n')
        raise SystemExit(1)
