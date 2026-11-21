"""Read the selected ZIP and census m5001 in a fenced preactor process."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys
import time
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'c0-successor'))
import qualify_c0 as prior
import c0

C0_SHA = '76bd76b5afca50ef0f0e82d3e71df2415fec838e487855bab64c1572554d2cc7'


@contextmanager
def selected():
    path = prior.DIRECT / 'successor-runtime.zip'
    with prior.select(path, prior.SELECTED_SHA) as (base, manifest, zipped, _, finder, identity):
        value = prior.source_document(base, manifest, identity)
        seal_bytes = c0.read_seal(prior.SEAL, C0_SHA, value)
        sources = prior.Sources(base, manifest['sourceSHA256'], zipped['members'], finder)
        seal = prior.WriterSeal((prior.PIPELINE / 'writer-seal.json').read_bytes(), prior.WRITER_SEAL_SHA)
        with prior.installed(sources, seal) as pipeline:
            yield base, manifest, value, identity, seal_bytes, finder, pipeline


class Absence:
    def __init__(self, value):
        self.value = value
        self.slot = value['firstSlot']
        self.path = str(prior.ROOT / value['avd'])
        self.observed_ns = time.monotonic_ns()
        self.original = c0.observe_namespaces(prior.ROOT, value)

    def check(self):
        c0.need(self.original == c0.observe_namespaces(prior.ROOT, self.value), 'C0_INVENTORY_ABSENCE_DRIFT')
        return self

    def as_dict(self):
        return {'candidateC0SHA256': C0_SHA, 'slot': self.slot, 'path': self.path,
                'observedHostNs': self.observed_ns, 'currentAllocatedBytes': 0,
                'actorAuthorityGranted': False}


def inventory_class(base, manifest, first_slot):
    """Adapt the two admission inputs of the original census in an isolated module."""
    from aeris_runtime.handoff_registry import _read

    name = 'aeris_runtime/inventory.py'
    path = base / 'source' / name
    raw = _read(path, 128 * 1024)
    c0.need(c0.sha(raw) == manifest['sourceSHA256'][name], 'C0_INVENTORY_ORIGINAL_SHA')
    edits = (
        (b"type(avd_baseline)is FreshAVDAbsenceProof else None",
         b"type(avd_baseline) is C0Absence else None"),
        (b"self.evidence.name not in NOMINAL_SLOTS):",
         b"self.evidence.name != C0FirstSlot):"),
        (b"self.selected_input_names=tuple(safe(x)for x in selected['pins']);",
         b"self.selected_input_names=tuple(safe(x)for x in (*selected['pins'], *C0SourceInputs));"),
    )
    for before, after in edits:
        c0.need(raw.count(before) == 1, 'C0_INVENTORY_EXACT_ORIGINAL_SOURCE')
        raw = raw.replace(before, after, 1)
    module = ModuleType('aeris_runtime._m5001_inventory')
    module.C0Absence = Absence
    module.C0FirstSlot = first_slot
    module.C0SourceInputs = tuple(str(p.relative_to(prior.ROOT)) for p in (
        Path(__file__).resolve(), HERE / 'inspect_c0.py', HERE / 'guardian_windows.py'))
    # Inventory also defines a dataclass for the historical proof, which looks
    # up its defining module at construction time.
    sys.modules[module.__name__] = module
    try:
        exec(compile(raw, str(path) + '#m5001', 'exec', dont_inherit=True), vars(module))
    finally:
        del sys.modules[module.__name__]
    return module.Inventory, c0.sha(raw)


def census(base, manifest, value, identity, seal_bytes):
    from aeris_runtime.fence_component import InheritedFence

    fence = InheritedFence.from_environment()
    try:
        fence.check_ingress()
        c0.need(len(fence.descriptor['lockFDs']) == 6, 'C0_INVENTORY_EXACT_SIX_LOCKS')
        proof = Absence(value)
        inventory, source_sha = inventory_class(base, manifest, proof.slot)
        # The frozen constructor derives the existing artifact union from
        # this directory. The successor identity comes from the C0 seal.
        key = 'AERIS_CANDIDATE_DIR'
        previous = os.environ.get(key)
        os.environ[key] = str(base)
        try:
            source = inventory(prior.ROOT / 'evidence/betarc01' / proof.slot,
                               prior.ROOT / 'planning/betarc01', proof.path, proof,
                               artifact_root=base.parent, preview=True)
        finally:
            if previous is None:
                del os.environ[key]
            else:
                os.environ[key] = previous
        target = str(prior.ROOT / 'evidence/betarc01' / proof.slot / 'metadata-budget/metadata-ledger.json')
        original = source.cold_control_snapshot((target,))
        c0.need(original['metadataOriginals'] == {} and original['AVDPositiveGrowthBytes'] == 0
                and original['preActorFutureAVDObservation']['slot'] == proof.slot,
                'C0_INVENTORY_ABSENT_CONTROL_AND_AVD')
        zip_and_c0 = identity['archiveAllocatedBytes'] + seal_bytes
        current = original['artifactBytes'] + zip_and_c0
        reserve = identity['artifactProjectionIncludingReserveBytes'] - identity['archiveAllocatedBytes'] - original['artifactBytes']
        c0.need(reserve >= 5 * 2**20 and current + reserve <= value['artifactCapBytes'],
                'C0_INVENTORY_EXACT_ARTIFACT_ADMISSION')
        c0.need(c0.read_seal(prior.SEAL, C0_SHA, value) == seal_bytes,
                'C0_INVENTORY_SEAL_CHANGED')
        archive = prior.DIRECT / 'successor-runtime.zip'
        c0.need(c0.sha(archive.read_bytes()) == value['archiveSHA256']
                and archive.stat().st_blocks * 512 == identity['archiveAllocatedBytes'],
                'C0_INVENTORY_ARCHIVE_CHANGED')
        proof.check()
        fence.check_ingress()
        return {'c0SHA256': C0_SHA, 'slot': proof.slot, 'inheritedKernelLocks': 6,
                'inventorySourceSHA256': source_sha, 'sourceInputs': list(source.selected_input_names[-3:]),
                'absentNamespaces': len(proof.original), 'currentMetadataBytes': original['metadataBytes'],
                'originalArtifactBytes': original['artifactBytes'], 'currentArtifactBytes': current,
                'artifactIncludingReserveBytes': current + reserve, 'newSlotControlOriginals': 0,
                'avdPositiveGrowthBytes': original['AVDPositiveGrowthBytes'], 'runtimeAuthority': False}
    finally:
        fence.close()


if __name__ == '__main__':
    c0.need(sys.argv[1:] == [C0_SHA], 'C0_CHILD_EXPECTED_DIGEST')
    with selected() as (base, manifest, value, identity, size, finder, pipeline):
        proof = pipeline.require_closed_contract()
        result = census(base, manifest, value, identity, size)
        result['verifiedZIPModules'] = finder.receipt()
        result['writerSealSHA256'] = proof['sourcePinsSHA256']
    print(json.dumps(result, indent=2, sort_keys=True))
