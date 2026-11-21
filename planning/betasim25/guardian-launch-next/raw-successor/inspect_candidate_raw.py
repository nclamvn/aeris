"""Observe the original m4901-to-C0 handoff and the new overlay before actors."""

import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate_raw import HERE, PACKAGE, C0_SHA, c0, execute, prior, read_overlay, selected

BASELINE = HERE.parent / 'm5001-inventory' / 'inventory_c0.py'
MOCK = HERE / 'mock-receipt.json'


def inspect(digest):
    evidence = MOCK.read_bytes()
    mock = json.loads(evidence)
    c0.need(mock['status'] == 'PASS_MOCK' and mock['candidateOverlaySHA256'] == digest,
            'RAW_COLD_EXACT_PRIOR_MOCK')
    with selected() as (base, manifest, value, identity, seal_bytes, finder, pipeline):
        from aeris_runtime.fence_component import SupervisorFence, observe_lock
        from aeris_runtime.handoff_registry import _asset, _originals

        pipeline.require_closed_contract()
        archive = prior.archive
        locks = archive.prior.original_paths()
        original_locks = archive.prior.check_original_lock_identities(locks, observe_lock)
        with prior.six_lock_epoch(locks, original_locks, SupervisorFence) as fence:
            _originals(_asset()[0])
            ledger, escrow, pids = archive.prior.retained_owner(base, prior.observe_pid)
            c0.need(escrow == value['predecessorEscrowSHA256'], 'RAW_COLD_M4901_ESCROW')
            absent = c0.observe_namespaces(prior.ROOT, value)
            overlay = read_overlay(PACKAGE, digest, base, manifest, value)
            sources, seal, binding, allocated = overlay
            with execute(PACKAGE, sources, finder, base, manifest, seal) as (new, source_finder):
                new_contract = new.require_closed_contract()
                from aeris_runtime import inventory, metadata_budget, product_runtime, raw_retention
                c0.need(source_finder.receipt() == mock['loadedSourceSHA256'] == binding['modulesSHA256']
                        and new_contract['sourcePinsSHA256'] == mock['overlayWriterSealSHA256']
                        and inventory.Inventory and metadata_budget.MetadataBudget
                        and product_runtime.WorkbenchRuntime and len(raw_retention.ROLE_RUNS) == 21,
                        'RAW_COLD_VERIFIED_OVERLAY_SOURCE')
            child = subprocess.run([sys.executable, '-I', '-S', '-B', str(BASELINE), C0_SHA],
                                   capture_output=True, timeout=55, **fence.spawn_kwargs())
            c0.need(child.returncode == 0, 'RAW_COLD_C0_CHILD:' + child.stderr.decode()[-1800:])
            census = json.loads(child.stdout)
            c0.need(census['inheritedKernelLocks'] == 6 and census['c0SHA256'] == C0_SHA
                    and census['slot'] == value['firstSlot'], 'RAW_COLD_CENSUS_IDENTITY')
            product = prior.original_gate(base)
            _, startup = prior.guardian_admission(ledger)
            funding = prior.allocation(ledger, startup)
            fence.check_ingress()
            _originals(_asset()[0])
            c0.need(archive.prior.retained_owner(base, prior.observe_pid) == (ledger, escrow, pids)
                    and archive.prior.check_original_lock_identities(locks, observe_lock) == original_locks
                    and c0.observe_namespaces(prior.ROOT, value) == absent
                    and c0.read_seal(prior.SEAL, C0_SHA, value) == seal_bytes
                    and read_overlay(PACKAGE, digest, base, manifest, value) == overlay
                    and MOCK.read_bytes() == evidence, 'RAW_COLD_ORIGINALS_OR_SOURCE_DRIFT')
    cap = value['artifactCapBytes']
    projected = census['artifactIncludingReserveBytes'] + allocated
    return {'status': 'REFUSED', 'candidateOverlaySHA256': digest, 'parentC0SHA256': C0_SHA,
            'candidateOverlayAllocatedBytes': allocated, 'firstSlot': value['firstSlot'],
            'm4901EscrowSHA256': escrow, 'm4901ProducerPIDsAbsentAtBothBoundaries': sorted(pids),
            'checkedAbsentNamespaces': len(absent), 'inheritedKernelLocks': 6,
            'verifiedZIPOverlaySourceSHA256': binding['modulesSHA256'], 'c0Inventory': census,
            'mockReceiptSHA256': c0.sha(evidence), 'artifactCapBytes': cap,
            'artifactIncludingC0OverlayAndReserveBytes': projected,
            'artifactDeficitBytes': max(0, projected - cap),
            'guardianSerialDeficitBytes': funding['serialWindowDeficitBytes'],
            'freeDiskBytes': product['actualFreeBytes'], 'requiredDiskBytes': product['requiredWholeFreeBytes'],
            'diskAdmitted': product['diskWholeAdmitted'],
            'actorAuthorityGranted': False, 'productionBudgetCreditBytes': 0,
            'registryPublished': False, 'SITLStarted': False}


if __name__ == '__main__':
    c0.need(len(sys.argv) == 2, 'RAW_COLD_EXPECTED_OVERLAY_SHA')
    print(json.dumps(inspect(sys.argv[1]), indent=2, sort_keys=True))
    raise SystemExit(2)
