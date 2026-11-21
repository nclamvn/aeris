"""Read-only admission for BETA-CLEAN01, with the predecessor fence held."""

import importlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from identity import HERE, REPO, C0_SHA, c0, derive, need, prior, selected

R2 = 'planning.betasimrc02.runtime-betasim25-repair02'
LAUNCH_PROOF = HERE / 'launch-rehearsal.json'
BUDGET_PLAN = REPO / 'planning/betasim25/guardian-launch-next/forecast-budget.json'


def polygon_projection(full, short, long, roles, startup, funding):
    """Show the bounded delivery slice while preserving today's whole gate."""
    lanes = ('APRaw', 'clockJournalQuota', 'hostMainJournalQuota', 'transport')
    short_bytes = sum(short['categories'][name] for name in lanes)
    long_bytes = sum(long['categories'][name] for name in lanes)
    short_count = sum(row['seconds'] == 180 for row in roles.values())
    need(short_count == 20 and len(roles) == 21, 'EXACT_ROLE_ACCOUNTING')
    auditor = importlib.import_module(R2 + '.campaign_admission')
    prefix = auditor.required_roles('polygon')
    need(tuple(roles)[:len(prefix)] == prefix, 'EXACT_POLYGON_PREFIX')
    fixed_bytes = full['requiredWholeFreeBytes'] - (short_count + 2) * short_bytes - long_bytes
    disk = fixed_bytes + (len(prefix) + 2) * short_bytes
    guardian = sum(startup['normalGuardianRoleAllocatedBytes'][name] for name in prefix)
    guardian += max(funding['phaseGeneralWindowsBytes'].values())
    return {'scope': 'REVIEW_PROJECTION_NOT_EXECUTION_POLICY', 'roles': list(prefix),
            'diskRequiredBytes': disk, 'includesTwoShortReserveLanes': True,
            'guardianRequiredBytesWithSourcePeak': guardian,
            'guardianAvailableBytes': funding['availableGeneralBytes'],
            'authorizationGranted': False}


def assess():
    proof_raw = LAUNCH_PROOF.read_bytes()
    proof = json.loads(proof_raw)
    need(proof['status'] == 'PASS_SOURCE_FIXTURE' and proof['parentC0SHA256'] == C0_SHA
         and proof['actorAuthorityGranted'] is False, 'EXPECTED_REHEARSAL')
    with selected() as (base, manifest, parent, identity, seal_size, _, pipeline):
        from aeris_runtime.fence_component import SupervisorFence, observe_lock
        from aeris_runtime.handoff_registry import _asset, _originals
        from aeris_runtime.integrated_release import roles
        from aeris_runtime.monitor import host_power
        from aeris_runtime.policy import case_budget

        pipeline.require_closed_contract()
        lifecycle = importlib.import_module(R2 + '.lifecycle')
        control = importlib.import_module(R2 + '.factored_control')
        bootstrap = importlib.import_module(R2 + '.bootstrap.admission')
        handoff = prior.archive.prior
        lock_paths = handoff.original_paths()
        expected_locks = handoff.check_original_lock_identities(lock_paths, observe_lock)
        with prior.six_lock_epoch(lock_paths, expected_locks, SupervisorFence) as fence:
            _originals(_asset()[0])
            before = handoff.retained_owner(base, prior.observe_pid)
            ledger, escrow, pids = before
            need(escrow == parent['predecessorEscrowSHA256'], 'EXACT_PREDECESSOR_ESCROW')
            absent = c0.observe_namespaces(REPO, parent)
            draft = derive(base, manifest, parent)
            need(proof['draftFilesSHA256'] == {p.relative_to(REPO).as_posix(): c0.sha(raw)
                                               for p, raw in draft.items()}
                 and all(p.read_bytes() == raw for p, raw in draft.items()),
                 'C0_REHEARSAL_SOURCE_JOIN')
            full = prior.original_gate(base)
            power = host_power()
            c0_projected = identity['artifactProjectionIncludingReserveBytes'] + seal_size
            fresh = bootstrap.assess_resources(case_budget(full['actualFreeBytes'], 180), c0_projected, power)
            _, startup = prior.guardian_admission(ledger)
            funding = prior.allocation(ledger, startup)
            prefix = polygon_projection(full, case_budget(maximum_seconds=180),
                                        case_budget(maximum_seconds=760), roles(), startup, funding)
            diagnostics_now = lifecycle.physical(lifecycle.ENVELOPE_ROOT)
            diagnostics_need = control.bounds()['wholePhysicalMaximumBytes']
            recorded = json.loads(BUDGET_PLAN.read_bytes())
            diagnostic = recorded['diagnostic']
            need(diagnostic['originalCapBytes'] == lifecycle.LIMIT
                 and diagnostic['requiredBytes'] == diagnostics_need
                 and diagnostic['existingBytes'] == diagnostics_now
                 and recorded['originalEscrowHeadSHA256'] == escrow,
                 'DIAGNOSTIC_REFERENCE_CONSERVATION')
            fence.check_ingress()
            _originals(_asset()[0])
            need(handoff.retained_owner(base, prior.observe_pid) == before
                 and handoff.check_original_lock_identities(lock_paths, observe_lock) == expected_locks
                 and c0.observe_namespaces(REPO, parent) == absent
                 and LAUNCH_PROOF.read_bytes() == proof_raw, 'LOCK_OR_SOURCE_DRIFT')
    blockers = []
    if not full['diskWholeAdmitted']:
        blockers.append('WHOLE_CAMPAIGN_DISK')
    if fresh['blockers']:
        blockers.extend(fresh['blockers'])
    if c0_projected >= parent['artifactCapBytes']:
        blockers.append('NO_ROOM_FOR_SUCCESSOR_ARTIFACT_AFTER_RESERVE')
    if funding['sourceDeficitBytes']:
        blockers.append('GUARDIAN_SOURCE_CAPACITY')
    if not full['metadataSourceInventoryAdmitted']:
        blockers.append('SUCCESSOR_METADATA_AND_OWNER_ADMISSION_UNPROVED')
    # One additional diagnostic envelope was authorized earlier. The source
    # still binds the R2 cap, and the envelope must be bound to a valid candidate.
    blockers.extend(['DIAGNOSTIC_ENVELOPE_UNBOUND', 'SUCCESSOR_PRODUCT_PACKAGE_UNSEALED'])
    return {'milestone': 'BETA-CLEAN01', 'status': 'REFUSED', 'blockers': blockers,
            'firstSlot': parent['firstSlot'], 'parentC0SHA256': C0_SHA,
            'launchFixtureSHA256': c0.sha(proof_raw), 'verifiedPredecessorEscrowSHA256': escrow,
            'locksHeld': len(expected_locks), 'producerPIDsAbsent': sorted(pids),
            'absentNamespaces': len(absent),
            'disk': {'freeBytes': full['actualFreeBytes'], 'wholeRequiredBytes': full['requiredWholeFreeBytes'],
                     'wholeDeficitBytes': full['remainingDeficitBytes'],
                     'freshInstallRequiredBytes': fresh['freshRequiredFreeBytes'],
                     'freshScreenBlockers': fresh['blockers']},
            'power': {'AC': power['AC'], 'batteryPercent': power['batteryPercent']},
            'artifact': {'capBytes': parent['artifactCapBytes'], 'c0IncludingReserveBytes': c0_projected,
                         'headroomBytes': parent['artifactCapBytes'] - c0_projected},
            'guardian': {key: funding[key] for key in ('availableGeneralBytes', 'sourceRequiredBytes',
                                                       'sourceDeficitBytes', 'serialWindowDeficitBytes')},
            'metadata': {'capBytes': parent['metadataCapBytes'],
                         'r2PreviewFailure': full['metadataInventoryFailure'],
                         'successorAdmitted': False},
            'diagnostic': {'physicalExistingBytes': diagnostics_now, 'currentSourceCapBytes': lifecycle.LIMIT,
                           'onePreviouslyAuthorizedEnvelopeBytes': diagnostics_need,
                           'boundToSuccessor': False},
            'polygonPrefixProjection': prefix,
            'registryPublished': False, 'candidateSealed': False,
            'APKInstalled': False, 'SITLStarted': False}


if __name__ == '__main__':
    print(json.dumps(assess(), sort_keys=True, indent=2))
    raise SystemExit(2)
