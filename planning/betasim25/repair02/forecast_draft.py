"""Read-only physical projection for R2 using the existing packager model."""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
STAGE = ROOT / 'planning/betasimrc02/runtime-betasim25-repair02/runtime/source'
PACKAGE = STAGE / 'aeris_runtime'
ARTIFACT = ROOT / 'evidence/nativejournal17/candidates'
R1 = ARTIFACT / 'bf9139b37d36a773cf4403f6f392b4035a5554a37a615e541d354042629ea9f3'
RESERVE = 5 * 2**20


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def aligned(size):
    return ((size + 4095) // 4096) * 4096


def forecast():
    sys.path[:0] = [str(STAGE), str(ROOT)]
    os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
    from aeris_runtime.candidate import CAP, allocated_artifact_union, immutable_object_plan
    from pilot.betaintegrated01.runtime.ap_stage import canonical

    original = json.loads((R1 / 'candidate.json').read_bytes())
    payload = {str(p.relative_to(STAGE)): p.read_bytes() for p in sorted(PACKAGE.rglob('*'))
               if p.is_file() and p.suffix in ('.py', '.json', '.txt', '.parm') and '__pycache__' not in p.parts}
    pins = {name: sha(raw) for name, raw in payload.items()}
    graph = json.loads((PACKAGE / 'assets/product-input-closure.json').read_bytes())
    native_receipt = (R1 / 'native-build-receipt.json').read_bytes()
    qa_data = canonical({'sourceSHA256': pins, 'productSourceSHA256': graph['pins'],
                         'nativeBuildReceiptSHA256': sha(native_receipt),
                         'status': 'UNQUALIFIED_FIXTURE_DATA'}) + b'\n'
    extras = {name: (R1 / name).read_bytes() for name in
              ('native.apk', 'native-inputs.tar.gz', 'native-build-receipt.json')}
    extras['qa-gate.json'] = qa_data
    unique = {sha(raw): raw for raw in (*payload.values(), *extras.values())}
    origins, reuse = immutable_object_plan(ARTIFACT, unique)
    # Reserve consent from R1 is absent in this projection. The copied candidate
    # is not actually publishable by the unchanged R1-only freeze policy.
    manifest = {**original, 'label': 'betasim25-repair02', 'sourceSHA256': pins,
                'productSourceSHA256': graph['pins'], 'productInputClosure': graph,
                'retainedObjects': {name: sha(raw) for name, raw in extras.items()},
                'qaGateSHA256': sha(qa_data), 'immutableObjectReuse': reuse}
    manifest.pop('artifactReserveDecisionSHA256', None)
    frozen = dict(manifest['externalFrozenSHA256'])
    frozen.pop('planning/betasim25/repair01/ARTIFACT-RESERVE-DECISION.json', None)
    manifest['externalFrozenSHA256'] = frozen
    raw_manifest = canonical(manifest)
    target = ARTIFACT / sha(raw_manifest)
    if target.exists():
        raise ValueError('R2_FORECAST_UNEXPECTED_TARGET')
    paths = [target / 'candidate.json', target / 'candidate.sha256',
             *(target / 'source' / name for name in payload), *(target / name for name in extras),
             *(ARTIFACT / 'objects' / name for name in unique)]
    directories = set()
    for path in paths:
        for parent in path.parents:
            if parent == ARTIFACT:
                break
            if not parent.exists():
                directories.add(parent)
    source_objects = {name: {'sha256': pins[name], 'logicalBytes': len(raw),
                             'physicalBoundBytes': aligned(len(raw))}
                      for name, raw in payload.items() if pins[name] not in origins}
    additional = sum(aligned(len(raw)) for digest, raw in unique.items() if digest not in origins)
    manifest_bound = aligned(len(raw_manifest) + 1)
    namespace_bound = manifest_bound + aligned(65) + 4096 * len(directories)
    held = allocated_artifact_union(ARTIFACT)
    remainder = CAP - held - RESERVE
    return {'format': 'aeris-r2-existing-format-projection-data', 'version': 1,
            'status': 'SOURCE_ONLY_NO_PUBLICATION_NO_ACTORS', 'existingArtifactBytes': held,
            'artifactCapBytes': CAP, 'minimumRemainingReserveBytes': RESERVE,
            'availableAdditionalBytes': remainder, 'newSourceObjectBounds': source_objects,
            'newObjectPhysicalBoundBytes': additional, 'QADataLogicalBytes': len(qa_data),
            'manifestPhysicalBoundBytes': manifest_bound, 'candidateNamespacePhysicalBoundBytes': namespace_bound,
            'directoryPrechargeCount': len(directories), 'additionalPhysicalBoundBytes': additional + namespace_bound,
            'deficitBytes': max(0, additional + namespace_bound - remainder),
            'artifactProjectionAdmitted': additional + namespace_bound <= remainder,
            'sourceGraphSHA256': sha((PACKAGE / 'assets/product-input-closure.json').read_bytes()),
            'sourceFiles': len(pins), 'qaStatusFabricated': False, 'candidateCreated': False,
            'interpretation': 'Existing 4 KiB object and directory precharge with unqualified QA DATA. Excludes unknown future handoff inputs and any additional QA envelope. This is not freeze or runtime admission.'}


if __name__ == '__main__':
    print(json.dumps(forecast(), sort_keys=True))
