"""Read-only admission screen and fixture-only rehearsal from m4901."""

import importlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
NEXT = HERE.parent
R2_MODULES = 'planning.betasimrc02.runtime-betasim25-repair02'
CASE = ROOT / 'evidence/betarc01/m4901'
KIB = 1024


def load_inputs():
    raw = (HERE / 'source-revision.json').read_bytes()
    revision = json.loads(raw)
    base = ROOT / revision['baseCandidatePath']
    sys.path[:0] = [str(HERE), str(base / 'source'), str(ROOT)]
    os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT), AERIS_CANDIDATE_DIR=str(base),
                      AERIS_CANDIDATE_SHA256=revision['baseCandidateSHA256'])
    from capsule import require, sha
    from aeris_runtime import candidate

    manifest = candidate.load(base, revision['baseCandidateSHA256'])
    require(sha((NEXT / 'source-revision.json').read_bytes()) == revision['upstreamRevisionSHA256']
            and manifest['sourceSHA256']['aeris_runtime/assets/integrated-release.json']
            == revision['baseGuardPlanSHA256'], 'REVISION_OR_GUARD_PIN')
    return raw, revision, base, manifest


def retained_owner(base, observe_pid):
    from capsule import require, sha
    from aeris_runtime import handoff_registry as registry, metadata_campaign, member_pack
    from aeris_runtime.integrated_release import config, metadata_root

    receipt_path = NEXT.parent / 'repair02/r2-compact-runtime-verification.json'
    receipt = json.loads(receipt_path.read_bytes())
    ledger_raw = registry._read(CASE / 'metadata-budget/metadata-ledger.json', 65536)
    ledger = json.loads(ledger_raw)
    require(sha(ledger_raw) == receipt['ledgerSHA256'] and receipt['candidateSHA256'] == base.name
            and ledger['phase'] == 'FAILURE_DRAIN' and ledger['closed'] is False
            and ledger['mockOnly'] is False, 'M4901_EXACT_FAILED_LEDGER')
    escrow = metadata_campaign.Escrow(metadata_root(), base.name, config())
    head, head_sha, count = escrow.read()
    require(head_sha == receipt['activeEscrowHeadSHA256'] and count == receipt['escrowSnapshots']
            and head['active']['slot'] == CASE.name and head['active']['ownerPID'] == ledger['rootPID']
            and head['completed'] == receipt['completedRoles'] == 0
            and head['remaining'] == ledger['releaseEscrow']['remaining']
            and head['sourceIdentity'] == ledger['sourceIdentity'], 'M4901_ESCROW_LEDGER_JOIN')
    prepared, registry_sha = registry._read_registry(ROOT / registry.REGISTRY_REL)
    lineage = ledger['handoffLineage']
    require(registry_sha == lineage['registrySHA256'] and prepared['epoch'] == lineage['epoch']
            and prepared['binding']['source'] == ledger['sourceIdentity']
            and prepared['binding']['candidate'] == base.name
            and lineage['quarantine'] == registry.QUARANTINE
            and ledger['inFlight'] == receipt['newPendingLeases']
            and not set(ledger['inFlight']).intersection(lineage['quarantine']), 'M4901_R2_REGISTRY_JOIN')
    pack = CASE / 'guardian/normal-evidence.pack'
    require(sha(registry._read(pack, 3 * 2**20)) ==
            'e475bbf8292bcd8b9b62c320639028afb2d4902ef5c7f1d694060e1337059185', 'M4901_GUARDIAN_PACK')
    require(ledger['logicalMemberRefs']['launch.json'] == receipt['launchReference'], 'M4901_LAUNCH_REFERENCE')
    launch = json.loads(member_pack.read_reference(pack, receipt['launchReference'], require_sealed=True))
    require(launch['guardianPID'] == receipt['guardianPID'] and launch['pid'] == receipt['SDKPID']
            and receipt['guardianClosure']['APStarted'] is False
            and receipt['guardianClosure']['flightCommands'] == 0
            and receipt['result']['status'] == 'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE', 'M4901_ACTOR_ORIGIN')
    pids = {ledger['rootPID'], prepared['binding']['supervisor']['pid'], launch['guardianPID'], launch['pid']}
    for actor in ledger['leaseActors'].values():
        pids.update(pid for pid in (actor['parentPID'], actor['childPID']) if pid is not None)
    require(all(observe_pid(pid) == 'ABSENT' for pid in sorted(pids)), 'M4901_PRODUCER_PRESENT_OR_UNPROVEN')
    return ledger, head_sha, pids


def mock_handoff(base, *, busy=False, live_pid=False):
    from capsule import require
    from aeris_runtime.fence_component import SupervisorFence, observe_lock
    import fcntl

    observed = set()

    def process_observation(pid):
        observed.add(pid)
        return 'PRESENT' if live_pid else 'ABSENT'

    ledger, head, pids = retained_owner(base, process_observation)
    with tempfile.TemporaryDirectory(prefix='codex-tmp-m4901-fence-', dir=HERE) as tmp:
        locks = [Path(tmp) / ('lock-' + str(i)) for i in range(6)]
        for path in locks:
            path.touch(mode=0o600)
        facts = [observe_lock(path) for path in locks]
        original = SupervisorFence.acquire(*locks[:4], expected=facts[:4])
        try:
            with locks[-1].open('r+b') as contention:
                if busy:
                    fcntl.flock(contention, fcntl.LOCK_EX | fcntl.LOCK_NB)
                latest = SupervisorFence.acquire(*locks[4:], expected=facts[4:])
                try:
                    original.check_ingress()
                    latest.check_ingress()
                finally:
                    latest.close()
        finally:
            original.close()
    require(observed == pids, 'M4901_MOCK_PID_COVERAGE')
    quarantine = {**ledger['handoffLineage']['quarantine'], **ledger['inFlight']}
    return {'escrowHeadSHA256': head, 'mockedPIDs': sorted(pids), 'fixtureLocks': 6,
            'retainedLeases': len(quarantine), 'quarantineBytes': sum(sum(v.values()) for v in quarantine.values()),
            'completedRoles': 0, 'refundedBytes': 0, 'actorAuthorityGranted': False}


def load_overlay(source, names):
    import aeris_runtime

    for name in names:
        path = source / 'aeris_runtime' / (name + '.py')
        full = 'aeris_runtime.' + name
        spec = importlib.util.spec_from_file_location(full, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[full] = module
        setattr(aeris_runtime, name, module)
        spec.loader.exec_module(module)


def artifact_cut(candidate, base, manifest, decoded, blob, artifact_bytes):
    from capsule import encode_json, sha
    from aeris_runtime.artifact_storage import aligned

    reserve = candidate.r2_artifact_policy()['minimumRemainingReserveBytes']
    available = candidate.CAP - reserve - artifact_bytes
    qa = encode_json({'status': 'UNQUALIFIED_SIZE_MODEL',
                      'changedSourcePins': {name: sha(raw) for name, raw in decoded.items()}}) + b'\n'
    payload = {name: (base / 'source' / name).read_bytes() for name in manifest['sourceSHA256'] if name not in decoded}
    payload.update(decoded)
    extras = [(base / name).read_bytes() for name in manifest['retainedObjects'] if name != 'qa-gate.json']
    objects = {sha(raw): raw for raw in (*payload.values(), *extras, qa)}
    origins, reuse = candidate.immutable_object_plan(base.parent, objects)
    delta = {digest: raw for digest, raw in objects.items() if digest not in origins}
    # The current layout precharges the candidate directory and each source
    # parent, a manifest, a digest file, and the unique objects. Keep the
    # original namespace shape and measure the preview manifest's exact size.
    pins = {**manifest['sourceSHA256'], **{name: sha(raw) for name, raw in decoded.items()}}
    model = {**manifest, 'sourceSHA256': pins, 'qaGateSHA256': sha(qa), 'immutableObjectReuse': reuse,
             'retainedObjects': {**manifest['retainedObjects'], 'qa-gate.json': sha(qa)}}
    model['compressedSourceObjects'] = {name: row for name, row in manifest['compressedSourceObjects'].items()
                                       if name not in decoded}
    model.pop('artifactReserveDecisionSHA256')
    model['externalFrozenSHA256'] = {name: digest for name, digest in manifest['externalFrozenSHA256'].items()
                                    if name != candidate.R2_RESERVE_DECISION}
    stored = candidate.compact_manifest(model)
    stored['label'] = 'guardian-capacity-size-model'
    dirs = {part for name in pins for part in Path('source', name).parents}
    namespace = len(dirs) * 4096 + aligned(len(candidate.canonical(stored)) + 1) + aligned(65)
    materialized = namespace + sum(aligned(len(raw)) for raw in delta.values())
    return {'availableBytes': available, 'capBytes': candidate.CAP, 'minimumReserveBytes': reserve,
            'capsuleBytes': len(blob), 'capsuleSHA256': sha(blob),
            'capsuleBlockBoundBytes': aligned(len(blob)), 'materializedCandidateAdmitted': False,
            'existingLayoutPreviewBytes': materialized, 'existingLayoutMarginBytes': available - materialized,
            'existingLayoutNamespaceBytes': namespace, 'existingLayoutNewObjects': len(delta),
            'scope': 'OFFLINE_SOURCE_TRANSFER_CAPSULE_AND_UNSEALED_UNCOMPRESSED_LAYOUT_PREVIEW'}


def assess():
    revision_raw, _, base, manifest = load_inputs()
    from capsule import pack, require, sha, unpack
    from aeris_runtime import candidate, handoff_registry, inventory, startup_budget

    evidence = mock_handoff(base)
    ledger, _, _ = retained_owner(base, lambda _: 'ABSENT')
    baseline = CASE / 'avd-baseline.json'
    avd = json.loads(baseline.read_bytes())['path']
    census = inventory.Inventory(CASE, ROOT / 'planning/betarc01', avd, baseline, artifact_root=base.parent)()
    preflight = importlib.import_module(R2_MODULES + '.entry').admission__whole_release('fresh-install')
    from aeris_runtime.metadata_campaign import future_plan
    from aeris_runtime.integrated_release import config
    future = future_plan(config())
    lifecycle = importlib.import_module(R2_MODULES + '.lifecycle')
    lifecycle.verify_retained_history()
    diagnostic_pack = importlib.import_module(R2_MODULES + '.diagnostic_pack')
    diagnostic_state = diagnostic_pack.decode((lifecycle.EVIDENCE / 'control.pack10').read_bytes())
    require(diagnostic_state['context']['candidateSHA256'] == base.name
            and not diagnostic_state['completed'] and diagnostic_pack.verify_ranges(diagnostic_state),
            'M4901_DIAGNOSTIC_RANGE_JOIN')
    diagnostic_actual = lifecycle.physical(lifecycle.ENVELOPE_ROOT)
    proof = importlib.import_module(R2_MODULES + '.factored_control').bounds()
    grant = 148 * KIB
    require(diagnostic_actual == lifecycle.LIMIT and proof['wholePhysicalMaximumBytes'] == grant,
            'ONE_DIAGNOSTIC_GRANT_EXACT')

    blob = pack(base / 'source', HERE / 'source', revision_raw)
    decoded = unpack(blob, base / 'source', revision_raw)
    require(all((HERE / 'source' / name).read_bytes() == raw for name, raw in decoded.items()), 'CAPSULE_ROUND_TRIP')
    artifact_bytes = census['artifactBytes']
    artifact = artifact_cut(candidate, base, manifest, decoded, blob, artifact_bytes)
    load_overlay(HERE / 'source', ('campaign', 'resource_model', 'storage_profile'))
    from aeris_runtime import resource_model

    remaining = {**ledger['remaining'], 'campaign': ledger['remaining']['campaign'] - handoff_registry.REGISTRY_CHARGE}
    profile = startup_budget.assess('fresh-install', remaining=remaining, normal_holds=ledger['normalReserve'],
                                    cleanup_holds=ledger['normalCleanupReserve'])
    registry = handoff_registry.REGISTRY_CHARGE
    files = future['ledgerVersionBytes'] + future['controlBytes'] + registry
    metadata = resource_model.project_funding(census['metadataBytes'], {**ledger, 'remaining': remaining}, files)
    campaign_required = profile['campaignRemainingRequiredBytes'] + registry
    require(candidate.allocated_artifact_union(base.parent) == artifact_bytes, 'ARTIFACT_INVENTORY_DRIFT')
    require(lifecycle.physical(lifecycle.ENVELOPE_ROOT) == diagnostic_actual, 'DIAGNOSTIC_INVENTORY_DRIFT')
    require(retained_owner(base, lambda _: 'ABSENT')[0] == ledger, 'M4901_ORIGINAL_CHANGED_DURING_SCREEN')
    blockers = [*profile['blockers'], *metadata.blockers, 'SUCCESSOR_EXECUTABLE_LAYOUT_UNPROVED',
                'LIVE_SUCCESSOR_HANDOFF_UNIMPLEMENTED']
    if artifact['existingLayoutMarginBytes'] < 0:
        blockers.append('ARTIFACT_RESERVE_UNDER_CURRENT_PACKAGING')
    if metadata.total + grant > metadata.cap:
        blockers.append('AGGREGATE_METADATA_CAP')
    if not preflight['diskWholeAdmitted']:
        blockers.append('HOST_DISK_BELOW_R2_WHOLE_RELEASE_REFERENCE')
    receipt = {
        'admission': 'REFUSED', 'sourceRevisionSHA256': sha(revision_raw), 'baseCandidateSHA256': base.name,
        'handoffMock': evidence, 'roleCount': profile['remainingRoles'],
        'diagnostic': {'usedBytes': diagnostic_actual, 'reservedBytes': grant, 'additionalAttemptsConsumed': 0},
        'campaign': {'availableBytes': ledger['remaining']['campaign'], 'requiredBytes': campaign_required,
                     'marginBytes': ledger['remaining']['campaign'] - campaign_required,
                     'registryReferenceBytes': registry, 'attemptBytes': profile['campaignProducerObligation']['attemptPerRolePhysicalBytes']},
        'guardian': {'availableBytes': remaining['guardian'], 'requiredBytes': profile['guardianNetGeneralRequiredBytes'],
                     'marginBytes': profile['guardianNetMarginBytes'], 'activePeakBytes': profile['guardianObligation']['activePeakBytes']},
        'artifact': artifact,
        'metadata': {'currentBytes': metadata.actual, 'projectedWithGrantBytes': metadata.total + grant,
                     'capBytes': metadata.cap, 'sourceBlockers': list(metadata.blockers)},
        'diskR2WholeReleaseReference': {'freeBytes': preflight['actualFreeBytes'],
                                        'requiredBytes': preflight['requiredWholeFreeBytes'],
                                        'fits': preflight['diskWholeAdmitted']},
        'blockers': blockers, 'actorsStarted': False, 'candidateCreated': False,
    }
    return receipt, blob


if __name__ == '__main__':
    result, _ = assess()
    print(json.dumps(result, indent=2, sort_keys=True))
