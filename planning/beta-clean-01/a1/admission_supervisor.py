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
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            continue
        raise ValueError('POLYGON_PREDECESSOR_PID_PRESENT')
    return raw, head, sorted(pids)


def observe_fresh_scope():
    from .inventory import _absence_original
    home = repository()
    ns = [scope.PROFILE, scope.ROOT, scope.REGISTRY,
          *('evidence/betarc01/' + row['slot'] for row in roles().values())]
    return {name: _absence_original(home / name) for name in ns}


def inspect(digest, base, manifest, seal, source, allocation, policy, reread, *, writer_consumer=None):
    from . import handoff_registry as registry
    from .candidate import allocated_artifact_union, r2_artifact_policy
    from .fence_component import SupervisorFence, observe_lock
    from .inventory import Inventory, observe_fresh_avd_absence
    from .metadata_campaign import _read_cut
    from .monitor import host_power
    from .policy import case_budget
    from .resource_model import project_funding
    from .startup_budget import assess

    home = repository()
    role = scope.ROLES[0]
    assets, asset_sha = registry._asset()
    locks = [Path(r['path']) for r in assets['locks']]
    locks += [home / 'evidence/betarc01/m4901/metadata-budget/metadata-ledger.lock',
              home / 'evidence/betarc01/release-runtime-betasim25-repair02/lock']
    identities = [observe_lock(p) for p in locks]
    scope.require(identities[:4] == assets['locks'] and len({(r['dev'], r['ino']) for r in identities}) == 6,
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
        selected = scope.Selection(digest, source_sha, spec_path, scope.sha(spec),
                seal['resolved']['aeris_runtime/assets/release-plan-h13.json'], source_pins,
                seal['resolved']['aeris_runtime/admission_supervisor.py'], asset_sha, fence, os.getpid())
        with scope.select(selected):
            namespace = observe_fresh_scope()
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

            def recheck_originals(*, allowed_created=()):
                fence.check_ingress()
                scope.require(registry._asset() == (assets, asset_sha) and
                              [observe_lock(p) for p in locks] == identities and
                              read_predecessor(base, manifest) == old
                              and allocated_artifact_union(base.parent) == usage
                              and original_diagnostics.physical(original_diagnostics.ENVELOPE_ROOT) == diagnostics
                              and reread(), 'ORIGINAL_OR_SELECTED_INPUT_CHANGED')
                from .inventory import _absence_original
                if scope.PROFILE not in allowed_created:
                    proof.check()
                for path, original in namespace.items():
                    if path not in allowed_created:
                        observed = _absence_original(home / path)
                        # An owned case creation changes the shared ancestor's
                        # timestamps. Compare the inode and mode of that
                        # ancestor, and still require the entire tail absent.
                        if allowed_created:
                            observed = observed[0], observed[1][:4], observed[2]
                            original = original[0], original[1][:4], original[2]
                        scope.require(observed == original, 'FRESH_NAMESPACE_DRIFT')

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
            transfer = None
            if not blockers:
                writer = scope.AdmissionWriter(role, inventory, cold, owner, lineage, recheck,
                                               lambda: recheck_originals(allowed_created=(scope.REGISTRY,)),
                                               lambda: recheck_originals(allowed_created=(
                                                   scope.REGISTRY, scope.PROFILE, scope.ROOT,
                                                   'evidence/betarc01/' + proof.slot)))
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
