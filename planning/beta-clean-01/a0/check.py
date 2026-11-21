"""Run the real cold capacity cut, with no dispatch or ownership publication."""

import argparse
import importlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from polygon_capsule import BASE, ESCROW, FIRST, canonical, load, need, read_regular, sha
from identity import REPO, c0, prior, selected
from verify_stage import checked_census

R2 = 'planning.betasimrc02.runtime-betasim25-repair02'
BUNDLE = HERE / 'polygon-capsule.zip'
OLD_LEDGER = REPO / 'evidence/betarc01/m4901/metadata-budget/metadata-ledger.json'
LEDGER_SHA = '7ea4ea4ee8b1f5449eac3ff09a5d45d0d103e60565b6984a6c8c7a72fb91cfda'


def prepare_lineage(original, capsule_sha, role_plan_sha, escrow, registry_charge):
    """Return a compact proposal; original leases are verified via their digest."""
    need(sha(original) == LEDGER_SHA and escrow == ESCROW, 'LINEAGE_ORIGINAL_ANCHOR')
    ledger = json.loads(original)
    need(ledger['phase'] == 'FAILURE_DRAIN' and ledger['closed'] is False
         and ledger['mockOnly'] is False and ledger['releaseEscrow']['release'] == BASE
         and ledger['releaseEscrow']['slot'] == 'm4901', 'LINEAGE_FAILED_LEDGER_ORIGIN')
    old = ledger['handoffLineage']['quarantine']
    current = ledger['inFlight']
    need(not set(old) & set(current), 'LINEAGE_NO_DOUBLE_COUNT')
    quarantine = {**old, **current}
    need(len(quarantine) == 7, 'LINEAGE_ORIGINAL_LEASES')
    data = {'version': 3, 'candidateSHA256': capsule_sha, 'firstSlot': 'm5001',
            'rolePlanSHA256': role_plan_sha, 'predecessorLedgerSHA256': LEDGER_SHA,
            'predecessorEscrowSHA256': ESCROW, 'quarantineSHA256': sha(canonical(quarantine)),
            'quarantinedLeases': len(quarantine),
            'quarantinedBytes': sum(sum(row.values()) for row in quarantine.values()),
            'registryChargeBytes': registry_charge, 'refundBytes': 0, 'writerAuthority': False}
    need(len(canonical(data)) <= 768, 'LINEAGE_BOUNDED_RECEIPT')
    return data


def verify_prerequisites(source, parent):
    spec_raw = source['emulator-spec.json']
    spec = json.loads(spec_raw)
    index = source['avd-index.ini']
    need(spec_raw == c0.canonical(spec) and sha(spec_raw) == parent['derivedSpecSHA256']
         and sha(index) == parent['derivedAVDIndexSHA256']
         and spec['AVD'] == str(REPO / parent['avd'])
         and spec['ANDROID_USER_HOME'] == str(REPO / parent['profile'])
         and spec['prerequisites']['avdIndex'] == {'path': spec['AVD'].removesuffix('.avd') + '.ini',
                                                    'sha256': sha(index)}, 'SEALED_AVD_PREREQUISITES')
    config = json.loads(source['aeris_runtime/assets/integrated-release.json'])
    need(config['metadataRoot'] == parent['escrow'] and config['profileHome'] == parent['profile'],
         'SEALED_CONFIG_NAMESPACE')


def check(digest):
    # The historical C0 reader here validates provenance and the independent
    # census. The selected bytes are resolved only from the new ZIP and R2.
    with selected() as (base, manifest, parent, identity, seal_size, _, pipeline):
        pipeline.require_closed_contract()
        seal, source, policy_raw, allocation = load(BUNDLE, digest, base, manifest)
        verify_prerequisites(source, parent)
        policy = ModuleType('a0_verified_policy')
        exec(compile(policy_raw, str(BUNDLE) + '!/policy.py', 'exec', dont_inherit=True), vars(policy))

        from aeris_runtime.candidate import allocated_artifact_union, r2_artifact_policy
        from aeris_runtime.fence_component import SupervisorFence, observe_lock
        from aeris_runtime.handoff_registry import _asset, _originals, REGISTRY_CHARGE
        from aeris_runtime.integrated_release import config
        from aeris_runtime.metadata_campaign import future_plan
        from aeris_runtime.monitor import host_power
        from aeris_runtime.policy import case_budget
        from aeris_runtime.resource_model import campaign_producer_obligation, project_funding

        lifecycle = importlib.import_module(R2 + '.lifecycle')
        bounds = importlib.import_module(R2 + '.factored_control')
        lifecycle.verify_retained_history()
        handoff = prior.archive.prior
        paths = handoff.original_paths()
        originals = handoff.check_original_lock_identities(paths, observe_lock)
        with prior.six_lock_epoch(paths, originals, SupervisorFence) as fence:
            _originals(_asset()[0])
            previous = handoff.retained_owner(base, prior.observe_pid)
            ledger, escrow, absent_pids = previous
            absent = c0.observe_namespaces(REPO, parent)
            original, _ = read_regular(OLD_LEDGER, 65536, immutable=False)
            need(json.loads(original) == ledger, 'LEDGER_BYTES_MATCH_COLD_REPLAY')
            proposal = prepare_lineage(original, digest, seal['rolePlan'], escrow, REGISTRY_CHARGE)

            reader = subprocess.run([sys.executable, '-I', '-S', '-B', str(HERE / 'read_selected.py'),
                                     digest, '--inherited'], capture_output=True, timeout=25,
                                    **fence.spawn_kwargs())
            need(reader.returncode == 0, 'CAPSULE_READER_FAILED:' + reader.stderr.decode()[-1600:])
            selection = json.loads(reader.stdout)
            need(selection['candidateSHA256'] == digest and selection['rolePlanSHA256'] == seal['rolePlan']
                 and selection['inheritedKernelLocks'] == 6 and selection['authorityGranted'] is False
                 and selection['resolvedMembers'] == len(source)
                 and all(seal['resolved'][k] == v for k, v in selection['exercisedImports'].items()),
                 'COLD_EXECUTED_CAPSULE_SOURCE_JOIN')
            census = checked_census(fence, parent, identity, seal_size)
            total_artifact = allocated_artifact_union(base.parent)
            need(census['originalArtifactBytes'] == total_artifact
                 and r2_artifact_policy()['minimumRemainingReserveBytes'] == policy.RESERVE,
                 'ARTIFACT_UNION_AND_POLICY_JOIN')
            diagnostic_actual = lifecycle.physical(lifecycle.ENVELOPE_ROOT)
            diagnostic_bound = bounds.bounds()['wholePhysicalMaximumBytes']
            plan = future_plan(config(), completed=0, snapshots=0, lock_present=False)
            _, startup = prior.guardian_admission(ledger)
            power = host_power()
            actual_free = shutil.disk_usage(REPO).free
            declared = json.loads(source['aeris_runtime/assets/release-plan-h13.json'])['roles']
            # Canonical JSON sorts keys, so derive order from the held source
            # program rather than inferring it from object serialization.
            entries = config()['steps']
            from aeris_runtime.integrated_release import ALIASES
            role_names = [ALIASES.get(row['id'], row['id']) for row in entries]
            declared = {key: declared[key] for key in role_names}
            result = policy.admit_capacity(declared=declared, short=case_budget(maximum_seconds=180),
                long=case_budget(maximum_seconds=760), free=actual_free, power=power,
                existing_artifact=total_artifact, capsule_allocated=allocation,
                historical_review_allocation=identity['archiveAllocatedBytes'] + seal_size,
                metadata_actual=census['currentMetadataBytes'], ledger=ledger, profile=startup,
                campaign_need=campaign_producer_obligation(remaining_roles=len(FIRST))['requiredCampaignBytes'],
                registry_charge=REGISTRY_CHARGE, future_files=plan['ledgerVersionBytes'] + plan['controlBytes'],
                project_funding=project_funding, diagnostics_old=lifecycle.LIMIT,
                diagnostics_used=diagnostic_actual, diagnostic_bound=diagnostic_bound)
            fence.check_ingress()
            _originals(_asset()[0])
            lifecycle.verify_retained_history()
            need(previous == handoff.retained_owner(base, prior.observe_pid)
                 and c0.observe_namespaces(REPO, parent) == absent
                 and handoff.check_original_lock_identities(paths, observe_lock) == originals
                 and lifecycle.physical(lifecycle.ENVELOPE_ROOT) == diagnostic_actual
                 and allocated_artifact_union(base.parent) == total_artifact
                 and load(BUNDLE, digest, base, manifest) == (seal, source, policy_raw, allocation),
                 'COLD_INPUTS_CHANGED')
            # End-boundary disk/power can only tighten the same cut.
            free_end = shutil.disk_usage(REPO).free
            power_end = host_power()
            result['disk']['freeBytes'] = min(actual_free, free_end)
            if result['disk']['freeBytes'] < result['disk']['stageRequiredBytes']:
                result['capacityBlockers'].append('DISK_STAGE')
            if not (power_end['AC'] or power_end['batteryPercent'] >= 30):
                result['capacityBlockers'].append('POWER')
            result['capacityBlockers'] = list(dict.fromkeys(result['capacityBlockers']))
            result['capacityAdmitted'] = not result['capacityBlockers']
    live_blockers = ['LIVE_R3_CANDIDATE_LOADER_AND_TYPED_WRITER_UNQUALIFIED',
                     'R2_EXECUTION_INGRESS_REQUIRES_21_ROLE_CUT',
                     'DIAGNOSTIC_GRANT_NOT_ACTIVATED']
    return {'status': 'CAPACITY_VERIFIED_WRITER_REFUSED' if result['capacityAdmitted'] else 'CAPACITY_REFUSED',
            'liveAdmission': 'REFUSED', 'liveBlockers': live_blockers, 'candidateSHA256': digest,
            'firstSlot': seal['roles'][0][1], 'capacity': result, 'predecessorLineageProposal': proposal,
            'sourceSelection': selection,
            'lineageProposalBytes': len(canonical(proposal)), 'locksHeld': len(originals),
            'producerPIDsAbsent': sorted(absent_pids), 'checkedFreshNamespaces': len(absent),
            'power': {k: power_end[k] for k in ('AC', 'batteryPercent')},
            'registryPublished': False, 'diagnosticGrantConsumed': False, 'actorsStarted': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--sha256', required=True)
    args = parser.parse_args()
    print(json.dumps(check(args.sha256), indent=2, sort_keys=True))
    return 2  # A passed capacity cut still cannot authorize actor ingress.


if __name__ == '__main__':
    raise SystemExit(main())
