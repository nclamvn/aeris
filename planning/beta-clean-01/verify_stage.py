"""Measure the first polygon review package and funding under six locks."""

import importlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from identity import HERE, REPO, C0_SHA, c0, need, prior, selected
from package_stage import PACKAGE, build, inputs, verify, write_or_replay

CENSUS = REPO / 'planning/betasim25/guardian-launch-next/m5001-inventory/inventory_c0.py'
R2 = 'planning.betasimrc02.runtime-betasim25-repair02'
LAUNCH_PROOF = HERE / 'launch-rehearsal.json'


def checked_census(fence, parent, identity, seal_size):
    proc = subprocess.run([sys.executable, '-I', '-S', '-B', str(CENSUS), C0_SHA],
                          capture_output=True, timeout=55, **fence.spawn_kwargs())
    need(proc.returncode == 0, 'STAGE_CENSUS_CHILD:' + proc.stderr.decode()[-1800:])
    census = json.loads(proc.stdout)
    need(census['inheritedKernelLocks'] == 6 and census['c0SHA256'] == C0_SHA
         and census['slot'] == parent['firstSlot'] and census['runtimeAuthority'] is False
         and census['artifactIncludingReserveBytes'] == identity['artifactProjectionIncludingReserveBytes'] + seal_size
         and census['newSlotControlOriginals'] == 0 and census['avdPositiveGrowthBytes'] == 0,
         'STAGE_CENSUS_IDENTITY')
    return census


def rehearse_registry(fence, parent, ledger, escrow, source_sha, package_sha):
    from aeris_runtime import handoff_registry as registry

    descriptor = fence.descriptor()
    pid = descriptor['supervisorPID']
    slots = tuple(parent['roleSlots'].values())
    predecessor_raw = (REPO / 'evidence/betarc01/m4901/metadata-budget/metadata-ledger.json').read_bytes()
    need(json.loads(predecessor_raw) == ledger, 'STAGE_REGISTRY_PREDECESSOR_ORIGINAL')
    binding = {'source': source_sha, 'candidate': package_sha, 'slots': list(slots),
               'assetSHA256': C0_SHA, 'predecessorLedgerSHA256': c0.sha(predecessor_raw),
               'supervisor': {'pid': pid, 'start': registry.process_start(pid),
                              'locksSHA256': c0.sha(c0.canonical(descriptor['locks']))}}
    model = {'escrowSHA256': escrow, 'failedLeaseCreditBytes': 0}
    with TemporaryDirectory(prefix='bc01-registry-', dir=REPO) as temporary:
        root = Path(temporary) / 'registry'
        # Exercise the actual bounded IO component with the projected slots
        # in a temporary root. The live registry and its context are distinct.
        with patch.object(registry, 'NEW_SLOTS', slots):
            result, _ = registry._publish_registry_files(
                root, binding, model, source_sha, fence, lambda: c0.observe_namespaces(REPO, parent))
            prepared, head = registry._read_registry(root)
            need(head == result['registrySHA256'] and prepared['binding'] == binding
                 and prepared['actorAuthorityGranted'] is False, 'STAGE_REGISTRY_REPLAY')
            try:
                registry._publish_registry_files(root, binding, model, source_sha, fence, lambda: None)
            except ValueError as error:
                need('HANDOFF_NO_REPLAY_OR_RESTART' in str(error), 'STAGE_REGISTRY_RETRY_TEST')
            else:
                raise AssertionError('STAGE_REGISTRY_DUPLICATE_PUBLICATION')
        physical = sum(p.stat().st_blocks * 512 for p in (root, *root.iterdir()))
        need(physical <= registry.REGISTRY_CHARGE, 'STAGE_REGISTRY_PHYSICAL_CAP')
    return {'scope': 'TEMPORARY_REGISTRY_IO_WITH_PROJECTED_SLOTS', 'phasesReplayed': 3,
            'allocatedBytes': physical, 'prechargeBytes': registry.REGISTRY_CHARGE,
            'repeatPublicationRefused': True}


def verify_stage():
    proof_raw = LAUNCH_PROOF.read_bytes()
    proof = json.loads(proof_raw)
    with selected() as (base, manifest, parent, identity, seal_size, _, pipeline):
        from aeris_runtime.fence_component import SupervisorFence, observe_lock
        from aeris_runtime.handoff_registry import _asset, _originals
        from aeris_runtime.monitor import host_power
        from aeris_runtime.policy import case_budget

        pipeline.require_closed_contract()
        data, binding = inputs(base, manifest, parent, proof)
        blob = build(data)
        size = write_or_replay(blob)
        stored = PACKAGE.read_bytes()
        need(verify(stored, data) == binding, 'STAGE_PACKAGE_BINDING')
        # Verify rejection of a changed manifest even when its ZIP CRC is valid.
        try:
            verify(build({**data, 'manifest.json': c0.canonical({**binding, 'actorAuthorityGranted': True})}), data)
        except ValueError as error:
            need('STAGE_PACKAGE_MEMBER_DRIFT:manifest.json' in str(error), 'STAGE_BAD_PACKAGE_TEST')
        else:
            raise AssertionError('STAGE_MODIFIED_MANIFEST_ACCEPTED')
        lifecycle = importlib.import_module(R2 + '.lifecycle')
        control = importlib.import_module(R2 + '.factored_control')
        handoff = prior.archive.prior
        locks = handoff.original_paths()
        expected = handoff.check_original_lock_identities(locks, observe_lock)
        with prior.six_lock_epoch(locks, expected, SupervisorFence) as fence:
            _originals(_asset()[0])
            before = handoff.retained_owner(base, prior.observe_pid)
            ledger, escrow, pids = before
            need(escrow == parent['predecessorEscrowSHA256'], 'STAGE_PREDECESSOR_ESCROW')
            absent = c0.observe_namespaces(REPO, parent)
            census = checked_census(fence, parent, identity, seal_size)
            full = prior.original_gate(base)
            _, startup = prior.guardian_admission(ledger)
            guardian = prior.allocation(ledger, startup)
            power = host_power()
            diagnostic_actual = lifecycle.physical(lifecycle.ENVELOPE_ROOT)
            diagnostic_future = control.bounds()['wholePhysicalMaximumBytes']
            need(diagnostic_actual == lifecycle.LIMIT and diagnostic_future == 148 * 1024,
                 'STAGE_DIAGNOSTIC_PHYSICAL_CONSERVATION')
            replay = ModuleType('stage_from_package')
            with ZipFile(BytesIO(stored)) as archive:
                exec(compile(archive.read('stage.py'), str(PACKAGE) + '!/stage.py', 'exec'), vars(replay))
            projected = replay.budget(
                roles=binding['roles'], full=full, short=case_budget(maximum_seconds=180),
                long=case_budget(maximum_seconds=760), ledger=ledger, startup=startup,
                guardian=guardian, census=census, diagnostics=diagnostic_future, artifact_delta=size)
            registry_fixture = rehearse_registry(fence, parent, ledger, escrow,
                                               proof['rolePlanSHA256'], c0.sha(stored))
            fence.check_ingress()
            _originals(_asset()[0])
            need(handoff.retained_owner(base, prior.observe_pid) == before
                 and handoff.check_original_lock_identities(locks, observe_lock) == expected
                 and c0.observe_namespaces(REPO, parent) == absent
                 and c0.read_seal(prior.SEAL, C0_SHA, parent) == seal_size
                 and inputs(base, manifest, parent, proof) == (data, binding)
                 and LAUNCH_PROOF.read_bytes() == proof_raw
                 and PACKAGE.read_bytes() == stored and PACKAGE.stat().st_blocks * 512 == size,
                 'STAGE_SOURCE_OR_ORIGINAL_DRIFT')
    blockers = ['LIVE_EXECUTION_REQUIRES_WHOLE_CAMPAIGN_GATE',
                'SUCCESSOR_PRODUCT_PACKAGE_AND_WRITER_HANDOFF_PENDING',
                'DIAGNOSTIC_ENVELOPE_UNBOUND']
    if projected['disk']['marginBytes'] < 0:
        blockers.append('STAGE_DISK_BELOW_REQUIREMENT')
    if projected['artifact']['minimumDeficitBytes']:
        blockers.append('ARTIFACT_MINIMUM_DEFICIT')
    if power['batteryPercent'] < 30 and not power['AC']:
        blockers.append('POWER_BELOW_ENTRY_REQUIREMENT')
    blockers.extend(name for name in ('guardian', 'campaign') if projected[name]['marginBytes'] < 0)
    blockers.extend(projected['metadata']['blockers'])
    return {'status': 'REFUSED', 'packageSHA256': c0.sha(stored), 'packageBytes': len(stored),
            'packageManifestSHA256': c0.sha(data['manifest.json']),
            'binding': binding, 'projection': projected, 'blockers': blockers,
            'registryRehearsal': registry_fixture,
            'locksHeld': len(expected), 'producerPIDsAbsent': sorted(pids),
            'diagnosticExistingBytes': diagnostic_actual,
            'power': {key: power[key] for key in ('AC', 'batteryPercent')},
            'wholeRuntimeDiskAdmitted': full['diskWholeAdmitted'],
            'r2MetadataInventoryFailure': full['metadataInventoryFailure'],
            'candidateSealed': False, 'registryPublished': False,
            'APKInstalled': False, 'SITLStarted': False}


if __name__ == '__main__':
    print(json.dumps(verify_stage(), sort_keys=True, indent=2))
    raise SystemExit(2)
