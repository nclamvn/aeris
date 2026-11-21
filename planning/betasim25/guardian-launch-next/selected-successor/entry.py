"""Successor candidate selection and cold handoff admission."""

import argparse
from contextlib import contextmanager
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DIRECT = HERE.parent / 'direct-runtime'
sys.path.insert(0, str(DIRECT))
import archive_runtime as archive

SELECTED_SHA = '5ed47d79499dc66e4617545decf8cb6964d51c7af749efbac2e16637be72966d'
R2_MODULE = 'planning.betasimrc02.runtime-betasim25-repair02.entry'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


@contextmanager
def select(path, digest):
    """Select the pinned archive and retain the original signed native context."""
    require(digest == SELECTED_SHA, 'SUCCESSOR_EXACT_CANDIDATE_SHA')
    base, base_manifest, archive_manifest, members = archive.original_context(path, digest)
    from aeris_runtime import candidate

    existing = candidate.allocated_artifact_union(base.parent)
    reserve = candidate.r2_artifact_policy()['minimumRemainingReserveBytes']
    # The deployed ZIP is currently in planning, outside the counted union.
    # Do not count it twice if the caller places the verified copy inside it.
    stat = path.stat()
    inside = path.resolve().is_relative_to(base.parent)
    additional = 0 if inside else stat.st_blocks * 512
    require(0 < stat.st_blocks * 512 < archive.MAX_ARCHIVE
            and existing + additional + reserve <= candidate.CAP, 'SUCCESSOR_ARTIFACT_RESERVE')
    identity = {
        'candidateSHA256': digest,
        'baseCandidateSHA256': base.name,
        'nativeAPKSHA256': base_manifest['native']['APK_SHA256'],
        'baseGuardPlanSHA256': archive_manifest['guardPlanSHA256'],
        'selectedSourceSHA256': {**base_manifest['sourceSHA256'], **{
            key: value for key, value in archive_manifest['members'].items() if key.startswith('aeris_runtime/')
        }},
        'archiveAllocatedBytes': stat.st_blocks * 512,
        'artifactProjectionIncludingReserveBytes': existing + additional + reserve,
    }
    with archive.installed(path, members) as finder:
        yield base, base_manifest, archive_manifest, members, finder, identity


def observe_pid(pid):
    if type(pid) is not int or pid <= 1:
        raise ValueError('HANDOFF_INVALID_PRODUCER_PID')
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return 'ABSENT'
    except PermissionError:
        return 'PRESENT'
    return 'PRESENT'


@contextmanager
def six_lock_epoch(paths, expected, supervisor):
    require(len(paths) == len(expected) == 6, 'SUCCESSOR_EXACT_SIX_LOCKS')
    fence = supervisor.acquire(*paths, expected=expected)
    try:
        fence.check_ingress()
        require(fence.descriptor()['locks'] == expected, 'SUCCESSOR_LOCK_DESCRIPTOR_JOIN')
        yield fence
    finally:
        fence.close()


def guardian_admission(ledger):
    from aeris_runtime import guardian_allocation, handoff_registry, startup_budget, storage_profile

    balances = dict(ledger['remaining'])
    balances['campaign'] -= handoff_registry.REGISTRY_CHARGE
    guard = startup_budget.assess('fresh-install', remaining=balances, normal_holds=ledger['normalReserve'],
                                  cleanup_holds=ledger['normalCleanupReserve'])
    obligation = guard['guardianObligation']
    held = ledger['normalReserve']['guardian'] + ledger['normalCleanupReserve']['guardian']
    envelope = guardian_allocation.GuardianEnvelope(
        obligation['normalRemainingAllocatedBytes'], obligation['activePeakBytes'],
        storage_profile.CONSOLE_WINDOW, held, balances['guardian'])
    cut = envelope.cut()
    require(cut['requiredGeneralBytes'] == guard['guardianNetGeneralRequiredBytes'],
            'SUCCESSOR_GUARDIAN_SOURCE_MODEL_JOIN')
    # Attribute the gap to separately enforced obligations. Neither failed
    # producer reservations nor a hypothetical future compression ratio are cash.
    return cut, guard


def original_gate(base):
    """Run the historical read-only cut with its own candidate identity."""
    previous = sys.argv
    try:
        sys.argv = [R2_MODULE, '--candidate', str(base)]
        entry = importlib.import_module(R2_MODULE)
        entry.owned_no_old_engines()
        return entry.admission__whole_release('fresh-install')
    finally:
        sys.argv = previous


def actual_cold_cut(base, read_only_checks=None):
    from aeris_runtime.fence_component import SupervisorFence, observe_lock
    from aeris_runtime.handoff_registry import _asset, _originals

    paths = archive.prior.original_paths()
    expected = archive.prior.check_original_lock_identities(paths, observe_lock)
    with six_lock_epoch(paths, expected, SupervisorFence) as fence:
        # Both the first four historical locks and the failed R2 pair are held
        # across PID verification, ledger replay and the complete admission cut.
        prior_asset, _ = _asset()
        _originals(prior_asset)
        ledger, escrow, pids = archive.prior.retained_owner(base, observe_pid)
        quarantine = {**ledger['handoffLineage']['quarantine'], **ledger['inFlight']}
        cut, guard = guardian_admission(ledger)
        observations = {} if read_only_checks is None else read_only_checks(cut, guard)
        product = original_gate(base)
        fence.check_ingress()
        require(archive.prior.retained_owner(base, observe_pid) == (ledger, escrow, pids)
                and archive.prior.check_original_lock_identities(paths, observe_lock) == expected,
                'SUCCESSOR_COLD_CUT_DRIFT')
        reasons = list(guard['blockers'])
        if not product['metadataSourceInventoryAdmitted']:
            reasons.append('ORIGINAL_METADATA_SOURCE_INVENTORY_REFUSED')
        if not product['diskWholeAdmitted']:
            reasons.append('ORIGINAL_DISK_ADMISSION_REFUSED')
        # The R2 product graph is the archive's base, not an authorization for
        # the changed module set or an unused successor registry/case epoch.
        reasons.append('SUCCESSOR_LIVE_PRODUCT_CLOSURE_AND_REGISTRY_UNSEALED')
        return {**observations, 'status': 'REFUSED', 'blockers': reasons,
                'guardian': cut, 'lockedOriginals': len(expected), 'm4901EscrowSHA256': escrow,
                'producerObservation': 'ABSENT_AT_BOTH_BOUNDARIES', 'm4901ProducerPIDs': sorted(pids),
                'quarantinedBytes': sum(sum(row.values()) for row in quarantine.values()),
                'quarantinedLeases': len(quarantine), 'registryPublished': False,
                'originalReadOnlyAdmission': {key: product[key] for key in (
                    'actualFreeBytes', 'requiredWholeFreeBytes', 'diskWholeAdmitted',
                    'metadataSourceInventoryAdmitted', 'metadataInventoryFailure')},
                'androidSITLStarted': False}


def inspect(path, digest, *, mock):
    with select(path, digest) as (base, base_manifest, manifest, members, finder, identity):
        if mock:
            ledger, handoff = archive.mock_six_lock_handoff(path, digest, members, base)
            cut, guard = guardian_admission(ledger)
            count = archive.mock_guardian_bootstrap(base_manifest, manifest['members'])
            report = {'status': 'REFUSED', 'guardian': cut, 'mockHandoff': handoff,
                      'mockGuardianBootstrapTests': count, 'blockers': guard['blockers'],
                      'androidSITLStarted': False}
        else:
            report = actual_cold_cut(base)
        loaded = finder.receipt()
        require(all(identity['selectedSourceSHA256'][key] == digest for key, digest in loaded.items()),
                'SUCCESSOR_SELECTED_LOADED_SOURCE_DRIFT')
        return {**report, 'candidate': {key: value for key, value in identity.items() if key != 'selectedSourceSHA256'},
                'verifiedArchivePythonModules': len(loaded),
                'verifiedFrozenPythonModules': len(finder.frozen_origins(base, base_manifest['sourceSHA256']))}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--candidate-sha', required=True)
    parser.add_argument('--mock', action='store_true')
    args = parser.parse_args()
    print(json.dumps(inspect(args.candidate.absolute(), args.candidate_sha, mock=args.mock), indent=2, sort_keys=True))
    return 2  # A successful observation is still refused admission.


if __name__ == '__main__':
    raise SystemExit(main())
