"""Exercise and seal the successor C0 before any ownership publication."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PIPELINE = HERE.parent / 'pipeline-successor'
ROOT = HERE.parents[3]
SEAL = HERE / 'candidate-c0.json'
sys.path[:0] = [str(HERE), str(PIPELINE)]

import c0
from funding import allocation
from qualify import (DIRECT, SELECTED_SHA, WRITER_SEAL_SHA, Sources, WriterSeal,
                     archive, guardian_admission, installed, select)
from entry import observe_pid, original_gate, six_lock_epoch


def source_document(base, manifest, identity):
    from aeris_runtime import integrated_release, handoff_registry

    plan = integrated_release.config()
    spec_path = plan['profileSpec']
    spec_raw = handoff_registry._read(ROOT / spec_path, 65536)
    c0.need(c0.sha(spec_raw) == manifest['productInputClosure']['pins'][spec_path],
            'C0_BASE_PROFILE_SPEC_SHA')
    spec = json.loads(spec_raw)
    index = handoff_registry._read(Path(spec['prerequisites']['avdIndex']['path']), 4096)
    inputs = (HERE / 'c0.py', HERE / 'funding.py', Path(__file__).resolve(),
              PIPELINE / 'qualify.py', PIPELINE / 'source_boundary.py',
              HERE.parent / 'selected-successor' / 'entry.py', DIRECT / 'archive_runtime.py')
    pins = {p.relative_to(ROOT).as_posix(): c0.sha(p.read_bytes()) for p in inputs}
    value = c0.document(identity, plan, integrated_release.roles(plan), spec, index, pins, WRITER_SEAL_SHA)
    c0.need(value['baseCandidateSHA256'] == base.name, 'C0_BASE_CANDIDATE_CONTEXT')
    return value


def observe_successor(base, value, identity, digest):
    from aeris_runtime.fence_component import SupervisorFence, observe_lock
    from aeris_runtime.handoff_registry import _asset, _originals

    paths = archive.prior.original_paths()
    expected = archive.prior.check_original_lock_identities(paths, observe_lock)
    with six_lock_epoch(paths, expected, SupervisorFence) as fence:
        _originals(_asset()[0])
        ledger, escrow, pids = archive.prior.retained_owner(base, observe_pid)
        c0.need(escrow == value['predecessorEscrowSHA256'], 'C0_PREDECESSOR_ESCROW')
        ns = c0.observe_namespaces(ROOT, value)
        size = c0.read_seal(SEAL, digest, value)
        product = original_gate(base)
        _, startup = guardian_admission(ledger)
        funds = allocation(ledger, startup)
        fence.check_ingress()
        c0.need(archive.prior.retained_owner(base, observe_pid) == (ledger, escrow, pids)
                and archive.prior.check_original_lock_identities(paths, observe_lock) == expected
                and c0.observe_namespaces(ROOT, value) == ns
                and c0.read_seal(SEAL, digest, value) == size, 'C0_ORIGINAL_OR_NAMESPACE_DRIFT')
    artifact = identity['artifactProjectionIncludingReserveBytes'] + size
    blockers = ['SUCCESSOR_OPERATIONAL_LOADER_AND_INVENTORY_NOT_QUALIFIED']
    if funds['sourceDeficitBytes']:
        blockers.insert(0, 'SOURCE_PROFILE_REMAINING_GUARDIAN_AND_ACTIVE_PEAK')
    if artifact > value['artifactCapBytes']:
        blockers.append('C0_ARTIFACT_AND_RESERVE_CAP')
    if not product['diskWholeAdmitted']:
        blockers.append('SUCCESSOR_DISK_ADMISSION')
    return {'status': 'REFUSED', 'blockers': blockers,
            'candidateC0SHA256': digest, 'firstSlot': value['firstSlot'], 'checkedAbsentNamespaces': len(ns),
            'c0AllocatedBytes': size, 'artifactIncludingMinimumReserveBytes': artifact,
            'diskFreeBytes': product['actualFreeBytes'], 'diskRequiredBytes': product['requiredWholeFreeBytes'],
            'lockedOriginals': len(expected), 'm4901EscrowSHA256': escrow,
            'm4901ProducerPIDsAbsentAtBothBoundaries': sorted(pids),
            'm4901QuarantinedLeases': len(ledger['inFlight']) + len(ledger['handoffLineage']['quarantine']),
            'guardian': funds, 'registryPublished': False, 'SITLStarted': False}


def run(mode, digest):
    path = DIRECT / 'successor-runtime.zip'
    with select(path, SELECTED_SHA) as (base, manifest, zipped, members, finder, identity):
        sources = Sources(base, manifest['sourceSHA256'], zipped['members'], finder)
        seal = WriterSeal((PIPELINE / 'writer-seal.json').read_bytes(), WRITER_SEAL_SHA)
        with installed(sources, seal) as pipeline:
            value = source_document(base, manifest, identity)
            proof = pipeline.require_closed_contract()
            if mode == 'inspect':
                return {**observe_successor(base, value, identity, digest), 'pipelineSourceContract': proof}

            ledger, handoff = archive.mock_six_lock_handoff(path, SELECTED_SHA, members, base)
            _, startup = guardian_admission(ledger)
            funds = allocation(ledger, startup)
            absent = c0.observe_namespaces(ROOT, value)
            raw = c0.canonical(value)
            c0.need(len(raw) <= c0.BLOCK and identity['artifactProjectionIncludingReserveBytes'] + c0.BLOCK
                    <= value['artifactCapBytes'], 'C0_ARTIFACT_AND_RESERVE_CAP')
            expected = c0.sha(raw)
            if mode == 'seal':
                c0.need(c0.observe_namespaces(ROOT, value) == absent, 'C0_NAMESPACE_DRIFT_BEFORE_SEAL')
                c0.need(c0.write_seal(SEAL, value) == expected
                        and c0.read_seal(SEAL, expected, value) == c0.BLOCK, 'C0_EXCLUSIVE_PUBLICATION')
            return {'status': 'C0_PREACTOR_SEALED' if mode == 'seal' else 'MOCK_COMPLETE',
                    'candidateC0SHA256': expected, 'firstSlot': value['firstSlot'],
                    'checkedAbsentNamespaces': len(absent), 'c0LogicalBytes': len(raw),
                    'pipelineSourceContract': proof, 'mockHandoff': handoff, 'guardian': funds,
                    'registryPublished': False, 'SITLStarted': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('mode', choices=('mock', 'seal', 'inspect'))
    parser.add_argument('--c0-sha')
    args = parser.parse_args()
    if (args.mode == 'inspect') != (args.c0_sha is not None):
        parser.error('inspect requires the expected --c0-sha')
    result = run(args.mode, args.c0_sha)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 2 if result['status'] == 'REFUSED' else 0


if __name__ == '__main__':
    raise SystemExit(main())
