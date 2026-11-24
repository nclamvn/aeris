"""Polygon admission using a single process, a selected capsule and R2 originals."""

import importlib
import json
import os
from pathlib import Path
import shutil

from . import polygon_admission as scope
from .integrated_release import canonical, config, roles
from .paths import repository


def read_predecessor(base, manifest):
    from . import handoff_registry as registry
    from .member_pack import read_reference
    from .metadata_campaign import Escrow

    home = repository()
    case = home / 'evidence/betarc01/m4901'
    raw = registry._read(case / 'metadata-budget/metadata-ledger.json', 65536)
    ledger = json.loads(raw)
    scope.require(scope.sha(raw) == scope.LEDGER_SHA
                  and ledger['releaseEscrow']['release'] == base.name
                  and ledger['releaseEscrow']['slot'] == 'm4901'
                  and ledger['phase'] == 'FAILURE_DRAIN' and ledger['closed'] is False,
                  'EXACT_PREDECESSOR_LEDGER')
    path = 'aeris_runtime/assets/integrated-release.json'
    old_plan = registry._read(base / 'source' / path, 16384)
    scope.require(scope.sha(old_plan) == manifest['sourceSHA256'][path], 'EXACT_R2_PLAN')
    old_plan = json.loads(old_plan)
    active, head, count = Escrow(home / old_plan['metadataRoot'], base.name, old_plan).read()
    scope.require(head == scope.ESCROW_SHA and count == 2 and active['completed'] == 0
                  and active['active']['slot'] == 'm4901'
                  and active['active']['ownerPID'] == ledger['rootPID']
                  and active['remaining'] == ledger['releaseEscrow']['remaining']
                  and active['sourceIdentity'] == ledger['sourceIdentity'], 'EXACT_ACTIVE_ESCROW')
    record, registry_head = registry._read_registry(home / registry.REGISTRY_REL)
    lineage = ledger['handoffLineage']
    scope.require(registry_head == lineage['registrySHA256'] and record['epoch'] == lineage['epoch']
                  and record['binding']['source'] == ledger['sourceIdentity']
                  and record['binding']['candidate'] == base.name
                  and lineage['quarantine'] == registry.QUARANTINE, 'EXACT_R2_REGISTRY')
    pack = case / 'guardian/normal-evidence.pack'
    scope.require(scope.sha(registry._read(pack, 3 * 2**20)) ==
                  'e475bbf8292bcd8b9b62c320639028afb2d4902ef5c7f1d694060e1337059185', 'EXACT_GUARDIAN_PACK')
    launch = json.loads(read_reference(pack, ledger['logicalMemberRefs']['launch.json'], require_sealed=True))
    pids = {ledger['rootPID'], record['binding']['supervisor']['pid'], launch['guardianPID'], launch['pid']}
    for row in ledger['leaseActors'].values():
        pids.update(pid for pid in (row['parentPID'], row['childPID']) if pid is not None)
    scope.require(len(pids) == 5 and all(type(pid) is int and pid > 1 for pid in pids), 'ORIGINAL_PID_SET')
    for pid in pids:
        if prior_boot_source(pid,case/'metadata-budget/metadata-ledger.json',scope.LEDGER_SHA):continue
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            continue
        raise ValueError('POLYGON_PREDECESSOR_PID_PRESENT')
    from .failed_owner import predecessor
    return predecessor(base, manifest, (raw, head, sorted(pids)))


def observe_fresh_scope():
    from .inventory import _absence_original
    home = repository()
    ns = [scope.PROFILE, scope.ROOT, scope.REGISTRY,
          *('evidence/betarc01/' + row['slot'] for row in roles().values())]
    return {name: _absence_original(home / name) for name in ns}


def inspect(digest, base, manifest, seal, source, allocation, policy, reread, *, writer_consumer=None, writer_preflight=None, launcher, requested_role=None):
    from . import handoff_registry as registry
    from .candidate import allocated_artifact_union, r2_artifact_policy
    from launcher import current_artifact_union as allocated_artifact_union
    from .fence_component import SupervisorFence, observe_lock
    from .inventory import Inventory, observe_fresh_avd_absence
    from .metadata_campaign import _read_cut
    from .monitor import host_power
    from .policy import case_budget
    from .resource_model import project_funding
    from .startup_budget import assess

    home = repository()
    role = scope.require_role(requested_role or scope.ROLES[0])
    assets, asset_sha = registry._asset()
    from .failed_owner import fence_contract
    identities = fence_contract()['locks']
    locks = [Path(r['path']) for r in identities]
    scope.require(identities[:4] == __import__('launcher').current_locks(assets['locks']) and len({(r['dev'], r['ino']) for r in identities}) == 6,
                  'EXACT_PREDECESSOR_FENCE')
    fence = SupervisorFence.acquire(*locks, expected=identities)
    try:
        fence.check_ingress()
        registry._originals(assets)
        old = read_predecessor(base, manifest)
        ledger_raw, head, pids = old
        # Derive the selected source identity once from the verified union. Its
        # context is carried through Inventory, control and writer validation.
        source_pins = scope.sha(canonical({**manifest['sourceSHA256'], **seal['resolved']}))
        source_sha = scope.sha(canonical({'candidate': digest, 'pins': source_pins}))
        spec_path = config()['profileSpec']
        spec = source['emulator-spec.json']
        scope.require(registry._read(home / spec_path, 65536) == spec
                      and json.loads(spec)['AVD'] == str(home / scope.PROFILE / 'avd/aeris-beta-m1.avd'),
                      'EXACT_PROFILE_SOURCE')
        from .pipeline_contract import require_closed_contract
        writer_pins = require_closed_contract()['sourcePinsSHA256']
        selected = scope.Selection(digest, source_sha, spec_path, scope.sha(spec),
                seal['resolved']['aeris_runtime/assets/release-plan-h13.json'], source_pins,
                seal['resolved']['aeris_runtime/admission_supervisor.py'],
                seal['resolved']['aeris_runtime/selected_history.py'], fence, os.getpid(),
                writer_pins, allocation + policy.RESERVE, str(launcher))
        with scope.select(selected):
            if role != scope.ROLES[0]:
                from .runtime_zip import continue_writer
                return continue_writer(role, base, ledger_raw, head, policy, reread, writer_preflight, writer_consumer)
            from .launch_namespace import LaunchNamespace
            namespace = LaunchNamespace(home, role)
            owner, lineage = scope.cold_owner(ledger_raw, head, registry.REGISTRY_CHARGE)
            proof = observe_fresh_avd_absence()
            inventory = Inventory(home / 'evidence/betarc01' / proof.slot, home / 'planning/betarc01',
                                  proof.path, proof, artifact_root=base.parent, preview=True)
            cold = _read_cut(inventory, role, handoff_owner=owner, registry_future=registry.REGISTRY_CHARGE)
            usage = allocated_artifact_union(base.parent)
            scope.require(r2_artifact_policy()['minimumRemainingReserveBytes'] == policy.RESERVE,
                          'ORIGINAL_ARTIFACT_RESERVE')
            original_diagnostics = importlib.import_module(
                'planning.betasimrc02.runtime-betasim25-repair02.lifecycle')
            diagnostic_bound = importlib.import_module(
                'planning.betasimrc02.runtime-betasim25-repair02.factored_control').bounds()['wholePhysicalMaximumBytes']
            original_diagnostics.verify_retained_history()
            diagnostics = original_diagnostics.physical(original_diagnostics.ENVELOPE_ROOT)
            forecast = assess(role, remaining=owner['remaining'], normal_holds=owner['normalReserve'],
                              cleanup_holds=owner['normalCleanupReserve'])
            cut = cold['cut']
            funded = project_funding(cut.actual, owner, cut.future + diagnostic_bound)
            disk = policy.disk_requirements(case_budget(maximum_seconds=180),
                                            case_budget(maximum_seconds=760), roles())
            power = host_power()
            free = shutil.disk_usage(home).free

            def recheck_originals():
                fence.check_ingress()
                scope.require(registry._asset() == (assets, asset_sha) and
                              [observe_lock(p) for p in locks] == identities and
                              read_predecessor(base, manifest) == old
                              and allocated_artifact_union(base.parent) == usage
                              and original_diagnostics.physical(original_diagnostics.ENVELOPE_ROOT) == diagnostics
                              and reread(), 'ORIGINAL_OR_SELECTED_INPUT_CHANGED')
                if not namespace.profile_recorded:
                    proof.check()
                namespace.revalidate()

            def recheck():
                recheck_originals()
                scope.require(shutil.disk_usage(home).free >= disk['stageRequiredBytes'], 'CURRENT_DISK')
                power_now = host_power()
                scope.require(power_now['AC'] or power_now['batteryPercent'] >= 30, 'CURRENT_POWER')

            recheck_originals()
            power_end = host_power()
            free = min(free, shutil.disk_usage(home).free)
            artifact = usage + allocation + policy.RESERVE
            # Cold authority data follows only from the exact original
            # cut. Funding a new producer never refunds failed leases.
            blockers = []
            if not cut.admitted or not funded.admitted:
                blockers.append('METADATA')
            if not forecast['admitted']:
                blockers.extend(forecast['blockers'])
            if free < disk['stageRequiredBytes']:
                blockers.append('DISK')
            if any(not (p['AC'] or p['batteryPercent'] >= 30) for p in (power, power_end)):
                blockers.append('POWER')
            if artifact > policy.ARTIFACT_CAP:
                blockers.append('ARTIFACT')
            if diagnostics != original_diagnostics.LIMIT or diagnostic_bound != scope.DIAGNOSTIC_BYTES:
                blockers.append('DIAGNOSTIC')
            if policy.DIAGNOSTIC_AUTHORIZED is not True:
                blockers.append('DIAGNOSTIC_GRANT_NOT_ACTIVATED')
            transfer = None
            if not blockers:
                def registry_created():
                    namespace.registry_created()
                    recheck_originals()

                writer = scope.AdmissionWriter(role, inventory, cold, owner, lineage, recheck,
                                               registry_created, recheck_originals)
                writer.namespace = namespace
                def accept_writer(selected_cut, balances, old_lineage):
                    scope.require(selected_cut is cold and dict(balances) == owner
                                  and old_lineage == lineage, 'CURRENT_CONSUMER_SAME_CUT')
                    return {'candidateSHA256': digest, 'role': role, 'slot': proof.slot,
                            'sourceIdentity': source_sha, 'pid': os.getpid(),
                            'inventoryCutSHA256': selected_cut['filesystemCut'].identity,
                            'diagnosticBoundBytes': diagnostic_bound,
                            'failedLeaseCreditBytes': 0}
                if writer_consumer is None:
                    transfer = writer.consume(role, accept_writer)
                else:
                    scope.require(callable(writer_preflight), 'WRITER_PREFLIGHT_REQUIRED')
                    writer_preflight(role)
                    return writer.publish_and_consume(role, home / scope.REGISTRY, ledger_raw, writer_consumer)
            return {'candidateSHA256': digest, 'selectedRoles': list(scope.ROLES),
                    'status': 'ADMISSION_SCREEN_PASSED' if not blockers else 'REFUSED',
                    'blockers': blockers, 'writerHandoffInProcess': transfer,
                    'inventoryCutSHA256': cold['filesystemCut'].identity,
                    'metadataProjectedBytes': funded.total, 'artifactProjectedBytes': artifact,
                    'diskRequiredBytes': disk['stageRequiredBytes'], 'diskFreeBytes': free,
                    'power': {'AC': power_end['AC'], 'batteryPercent': power_end['batteryPercent']},
                    'locksHeld': len(identities), 'retainedPIDsAbsent': pids,
                    'lineage': lineage, 'registryPublished': False, 'actorAuthorityGranted': False}
    finally:
        fence.close()

def host_entry(path, digest, base_path, base, data, allocated, policy, launcher, writer_authorization, on_received, requested_role):
    seal, source, _, _ = data
    from .pipeline_contract import require_closed_contract
    from polygon_capsule import BASE, FIRST, load, need
    from aeris_runtime.product_runtime import WorkbenchRuntime

    from aeris_runtime.avd_gate import verify_selected_spec
    require_closed_contract()
    REPO = repository()
    spec = REPO / config()['profileSpec']
    planning = REPO / 'planning/betarc01'
    runtimes = {}
    declared = roles()
    for name in FIRST:
        plan = declared[name]
        runtime = WorkbenchRuntime(path, digest, evidence=REPO / 'evidence/betarc01' / plan['slot'],
                                   planning=planning, spec=spec, seconds=plan['seconds'])
        need(runtime.manifest['candidateCapsule'] == {'sha256': digest, 'baseSHA256': BASE,
                                                    'apkSHA256': seal['apk']}, 'ZIP_RUNTIME_MANIFEST')
        runtimes[name] = runtime
    verify_selected_spec(runtimes[FIRST[0]])
    from aeris_runtime.launch_namespace import retained_campaigns
    retained = retained_campaigns()
    retained_artifacts = sum(row['artifactBytes'] for row in retained)
    need(policy.ARTIFACT_CAP == 40 * 2**20 + 404 * 1024
         and policy.DIAGNOSTIC_GRANT == 148 * 1024, 'A8_AUTHORIZED_BUDGET')


    def preflight(role):
        from aeris_runtime.history_bridge import preflight
        preflight(runtimes[role], role, writer_authorization)

    def consume(permit):
        from aeris_runtime.history_bridge import receive
        runtime = runtimes[permit.role]
        audit = receive(runtime, permit.role, permit, writer_authorization)
        if permit.role == FIRST[0]:
            permit.transfer.namespace.audit_consumed(audit)
        return on_received(runtime, permit, audit)

    result = inspect(digest, base_path, base, seal, source, allocated + retained_artifacts, policy,
                   lambda: load(path, digest, base_path, base) == data,
                   writer_consumer=None if writer_authorization is None else consume,
                   writer_preflight=None if writer_authorization is None else preflight, launcher=launcher, requested_role=requested_role)
    if isinstance(result, dict):
        result['retainedCampaigns'] = retained
        result['artifactCapBytes'] = policy.ARTIFACT_CAP
        result['requiredDiagnosticBytes'] = policy.DIAGNOSTIC_GRANT
        result['newDiagnosticGrantBytes'] = policy.DIAGNOSTIC_GRANT if policy.DIAGNOSTIC_AUTHORIZED else 0
        result['artifactReserveBytes'] = policy.RESERVE
    return result

from polygon_capsule import prior_boot_source
