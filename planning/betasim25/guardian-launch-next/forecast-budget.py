"""Reproduce a capacity screen from R2 originals and the successor source.

Run with python3 -I -S -B. Stdout is a planning receipt. The sole temporary
write is an APFS measurement of the changed source file in this directory.
"""

import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R2_MODULES = 'planning.betasimrc02.runtime-betasim25-repair02'
CASE = ROOT / 'evidence/betarc01/m4901'
KIB = 1024
MIB = 1024 * KIB
DIAGNOSTIC_GRANT = 148 * KIB
BASELINE_RECEIPT = HERE.parent / 'repair02/r2-compact-runtime-verification.json'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def capacity(available, required):
    return {'availableBytes': available, 'requiredBytes': required,
            'marginBytes': available - required, 'fits': required <= available}


def measure_apfs(source, raw, artifact_root):
    from aeris_runtime.artifact_storage import aligned, charged_bytes, is_compressed, MINIMUM_FREE

    if sys.platform != 'darwin' or shutil.disk_usage(HERE).free < MINIMUM_FREE + MIB:
        return {'performed': False, 'reason': 'DARWIN_AND_DISK_HEADROOM_REQUIRED'}
    with tempfile.TemporaryDirectory(prefix='codex-tmp-guardian-budget-', dir=HERE) as temp:
        copy = Path(temp) / source.name
        subprocess.run(
            ['/usr/bin/ditto', '--hfsCompression', '--noclone', '--noextattr', '--noqtn',
             str(source), str(copy)], check=True, capture_output=True, timeout=5,
            env={'TMPDIR': temp, 'DITTOABORT': '1'},
        )
        copy.chmod(0o444)
        require(copy.read_bytes() == raw, 'APFS_PROBE_PLAINTEXT_MISMATCH')
        info = copy.lstat()
        charged = charged_bytes(copy, info)
        return {'performed': True, 'sameVolume': info.st_dev == artifact_root.stat().st_dev,
                'compressed': is_compressed(info), 'chargedBytes': charged,
                'ordinaryPrechargeBytes': aligned(len(raw)), 'plaintextSHA256': sha(raw)}


def package_forecast(candidate, base, revision, manifest, artifact_bytes):
    from aeris_runtime.artifact_storage import aligned, COMPRESSIBLE

    change, = revision['sourceReplacements']
    pin = revision['sourceReplacements'][change]
    source = HERE / 'source' / change
    replacement = source.read_bytes()
    require(sha(replacement) == pin['sha256'] and
            manifest['sourceSHA256'][change] == pin['previousSHA256'], 'OVERLAY_PIN_MISMATCH')
    payload = {name: (base / 'source' / name).read_bytes() for name in manifest['sourceSHA256']}
    payload[change] = replacement
    pins = {name: sha(raw) for name, raw in payload.items()}
    qa = {
        'status': 'UNQUALIFIED_SIZE_MODEL', 'nativeQualified': False, 'flightAccepted': False,
        'scope': 'GUARDIAN_NEXT_PACKAGING_FORECAST', 'testSourceSHA256': sha((HERE / 'test_startup.py').read_bytes()),
        'sourceSHA256Digest': sha(candidate.canonical(pins)),
        'productSourceSHA256Digest': sha(candidate.canonical(manifest['productSourceSHA256'])),
        'nativeBuildReceiptSHA256': manifest['native']['buildReceiptSHA256'],
    }
    extras = {name: (base / name).read_bytes() for name in manifest['retainedObjects']}
    extras['qa-gate.json'] = candidate.canonical(qa) + b'\n'
    unique = {sha(raw): raw for raw in (*payload.values(), *extras.values())}
    origins, reuse = candidate.immutable_object_plan(base.parent, unique)
    require(all(sha(extras[name]) in origins for name in extras if name != 'qa-gate.json'),
            'EXISTING_NATIVE_OBJECTS_NOT_REUSABLE')
    objects = {digest: aligned(len(raw)) for digest, raw in unique.items() if digest not in origins}
    probe = measure_apfs(source, replacement, base.parent)
    reserve = candidate.r2_artifact_policy()['minimumRemainingReserveBytes']
    available = candidate.CAP - reserve - artifact_bytes
    model = {**manifest, 'sourceSHA256': pins, 'immutableObjectReuse': reuse,
             'retainedObjects': {name: sha(raw) for name, raw in extras.items()},
             'qaGateSHA256': sha(extras['qa-gate.json'])}
    inherited = {name: row for name, row in manifest['compressedSourceObjects'].items() if name != change}
    model['compressedSourceObjects'] = inherited
    # Reuse the R2 compact layout to size the files. The modeled label/QA and
    # removed R2-only grant deliberately cannot pass the frozen publication gate.
    model.pop('artifactReserveDecisionSHA256')
    model['externalFrozenSHA256'] = {name: digest for name, digest in manifest['externalFrozenSHA256'].items()
                                    if name != candidate.R2_RESERVE_DECISION}
    namespace = {'candidate', *(str(Path('source', name).parent) for name in payload), 'source'}

    def layout(obj_bytes, compressed):
        model['compressedSourceObjects'] = compressed
        compact = candidate.compact_manifest(model)
        compact['label'] = 'guardian-launch-next-size-model'
        manifest_bytes = len(candidate.canonical(compact) + b'\n')
        overhead = aligned(manifest_bytes) + aligned(65) + len(namespace) * 4096
        return {**capacity(available, sum(obj_bytes.values()) + overhead),
                'newObjectBytes': sum(obj_bytes.values()), 'namespaceBytes': overhead,
                'compactManifestLogicalBytes': manifest_bytes, 'directoryCount': len(namespace)}

    ordinary = layout(objects, inherited)
    trial = None
    if (probe['performed'] and probe['sameVolume'] and probe['compressed'] and pin['sha256'] in objects
            and probe['chargedBytes'] < objects[pin['sha256']]):
        trial = layout({**objects, pin['sha256']: probe['chargedBytes']}, {
            **inherited, change: {'sha256': pin['sha256'], 'chargedBytes': probe['chargedBytes']},
        })
    return {'existingBytes': artifact_bytes, 'capBytes': candidate.CAP,
            'minimumReserveBytes': reserve,
            'unchangedSourceObjects': len(pins) - 1, 'reusedObjectCount': len(origins),
            'baselineCompactLayout': ordinary, 'measuredCompressionLayout': trial, 'probe': probe,
            'patchPathOnR2CompressionAllowlist': change in COMPRESSIBLE,
            'scope': 'OVERLAY_ONLY_MODEL_EXCLUDES_UNSEALED_SUCCESSOR_CONTROL_AND_HANDOFF_INPUTS',
            'publicationContract': 'R2_APPROVAL_ALREADY_CONSUMED_SUCCESSOR_NOT_SEALED'}


def forecast():
    revision_raw = (HERE / 'source-revision.json').read_bytes()
    revision = json.loads(revision_raw)
    base = ROOT / revision['baseCandidatePath']
    base_sha = revision['baseCandidateSHA256']
    sys.path[:0] = [str(base / 'source'), str(ROOT)]
    os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT), AERIS_CANDIDATE_DIR=str(base),
                      AERIS_CANDIDATE_SHA256=base_sha)
    from aeris_runtime import candidate, metadata_budget, metadata_campaign, resource_model, startup_budget
    from aeris_runtime.handoff_registry import REGISTRY_CHARGE
    from aeris_runtime.integrated_release import config, metadata_root
    from aeris_runtime.inventory import Inventory

    manifest = candidate.load(base, base_sha)
    guard_pin = manifest['sourceSHA256']['aeris_runtime/assets/integrated-release.json']
    require(guard_pin == revision['baseGuardPlanSHA256'], 'BASE_GUARD_PLAN_PIN_MISMATCH')
    receipt = read_json(BASELINE_RECEIPT)
    ledger_path = CASE / 'metadata-budget/metadata-ledger.json'
    ledger_raw = ledger_path.read_bytes()
    require(sha(ledger_raw) == receipt['ledgerSHA256'] and receipt['candidateSHA256'] == base_sha,
            'M4901_LEDGER_NOT_ORIGINAL')
    ledger = json.loads(ledger_raw)
    plan = config()
    state, head, snapshots = metadata_campaign.Escrow(metadata_root(), base_sha, plan).read()
    require(head == receipt['activeEscrowHeadSHA256'] and snapshots == receipt['escrowSnapshots']
            and state['active']['slot'] == CASE.name and state['completed'] == 0
            and ledger['phase'] == 'FAILURE_DRAIN' and ledger['closed'] is False,
            'M4901_FAILED_OWNERSHIP_CHANGED')
    baseline = CASE / 'avd-baseline.json'
    inventory = Inventory(CASE, ROOT / 'planning/betarc01', read_json(baseline)['path'], baseline,
                          artifact_root=base.parent)()
    artifact = package_forecast(candidate, base, revision, manifest, inventory['artifactBytes'])

    life = importlib.import_module(R2_MODULES + '.lifecycle')
    scope = importlib.import_module(R2_MODULES + '.funding_scope').scope_profile()
    life.verify_retained_history()
    diagnostic_actual = life.physical(life.ENVELOPE_ROOT)
    diagnostic_bound = scope['sourceControlBound']['wholePhysicalMaximumBytes']
    require(diagnostic_actual == life.LIMIT == scope['diagnosticCapBytes']
            and diagnostic_bound == DIAGNOSTIC_GRANT and scope['maximumReservedCohorts'] == 3,
            'DIAGNOSTIC_ORIGINAL_SCOPE_CHANGED')
    diagnostic = {**capacity(life.LIMIT + DIAGNOSTIC_GRANT - diagnostic_actual, diagnostic_bound),
                  'existingBytes': diagnostic_actual, 'originalCapBytes': life.LIMIT,
                  'authorizedAdditionalBytes': DIAGNOSTIC_GRANT, 'authorizedAdditionalAttempts': 1,
                  'newMaximumBytes': life.LIMIT + DIAGNOSTIC_GRANT,
                  'controlRawTerminalBytes': [scope['controlTypedProfileBytes'], scope['cohortRawHardBytes'],
                                              scope['terminalTypedProfileBytes']],
                  'sourceRevisionSHA256': sha(revision_raw), 'authorizedAdditionalAttemptConsumed': False,
                  'successorCandidateSHA256': None, 'successorSlot': None}
    remaining = dict(ledger['remaining'])
    remaining['campaign'] -= REGISTRY_CHARGE
    obligations = startup_budget.assess('fresh-install', remaining=remaining,
                                       normal_holds=ledger['normalReserve'],
                                       cleanup_holds=ledger['normalCleanupReserve'])
    require(obligations['remainingRoleNames'] == scope['roles']
            and obligations['remainingRoles'] == scope['sourceControlBound']['roles'], 'SCOPE_ROLES_CHANGED')
    campaign = {**capacity(ledger['remaining']['campaign'], obligations['campaignRemainingRequiredBytes'] + REGISTRY_CHARGE),
                'producerRequiredBytes': obligations['campaignRemainingRequiredBytes'],
                'registryReferenceBytes': REGISTRY_CHARGE, 'registryStatus': 'R2_LAYOUT_REFERENCE'}
    guardian = {**capacity(remaining['guardian'], obligations['guardianNetGeneralRequiredBytes']),
                'grossRequiredBytes': obligations['guardianGrossRequiredBytes'],
                'samePurposeNormalBytes': ledger['normalReserve']['guardian'],
                'samePurposeCleanupBytes': ledger['normalCleanupReserve']['guardian']}

    future = metadata_campaign.future_plan(plan)
    future_files = future['ledgerVersionBytes'] + future['controlBytes'] + REGISTRY_CHARGE
    # Registry moves from available campaign money to the prospective file
    # reservation. Existing holds and quarantines stay in resource_model.
    cut = resource_model.project_funding(inventory['metadataBytes'], {**ledger, 'remaining': remaining}, future_files)
    metadata = {**capacity(metadata_budget.CAP, cut.total + diagnostic_bound), 'currentInventoryBytes': cut.actual,
                'generalRemainingBytes': cut.owner_remaining, 'heldBytes': cut.owner_held,
                'emergencyRemainingBytes': cut.emergency,
                'futureFilesBytes': future_files, 'futureDiagnosticBytes': diagnostic_bound,
                'existingDiagnosticsIncludedInInventory': True, 'sourceBlockers': list(cut.blockers),
                'scope': 'R2_INVENTORY_AND_KNOWN_SUCCESSOR_OBLIGATIONS'}
    entry = importlib.import_module(R2_MODULES + '.entry')
    preflight = entry.admission__whole_release('fresh-install')
    disk = capacity(preflight['actualFreeBytes'], preflight['requiredWholeFreeBytes'])
    require(ledger_path.read_bytes() == ledger_raw and
            metadata_campaign.Escrow(metadata_root(), base_sha, plan).read()[1] == head and
            life.physical(life.ENVELOPE_ROOT) == diagnostic_actual and
            candidate.allocated_artifact_union(base.parent) == artifact['existingBytes'], 'CAPACITY_INPUT_DRIFT')
    blockers = [*obligations['blockers'], *cut.blockers, 'SUCCESSOR_CANDIDATE_AND_HANDOFF_UNSEALED']
    if not artifact['baselineCompactLayout']['fits']:
        blockers.append('ARTIFACT_RESERVE_UNDER_CURRENT_PACKAGING')
    if not metadata['fits']:
        blockers.append('AGGREGATE_METADATA_CAP')
    if not disk['fits']:
        blockers.append('HOST_DISK_BELOW_R2_WHOLE_RELEASE_REFERENCE')
    return {'format': 'aeris-guardian-successor-capacity-screen', 'version': 1, 'admission': 'REFUSED',
            'baseCandidateSHA256': base_sha, 'baseGuardPlanSHA256': guard_pin,
            'originalLedgerSHA256': sha(ledger_raw), 'originalEscrowHeadSHA256': head,
            'completedRoles': state['completed'], 'plannedRoles': obligations['remainingRoles'],
            'diagnostic': diagnostic, 'campaign': campaign, 'guardian': guardian,
            'artifact': artifact, 'metadata': metadata, 'diskR2WholeReleaseReference': disk,
            'currentRuntimePreflightFailure': preflight['metadataInventoryFailure'],
            'blockers': blockers,
            'candidateCreated': False, 'actorAuthorityGranted': False, 'actorsStarted': False}


if __name__ == '__main__':
    print(json.dumps(forecast(), ensure_ascii=False, indent=2, sort_keys=True))
