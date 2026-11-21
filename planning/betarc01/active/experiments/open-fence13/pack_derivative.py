#!/usr/bin/env python3
"""Additive OPEN-FENCE13 derivative. The original selected candidate is read-only."""
from pathlib import Path
from contextlib import contextmanager
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
PARENT_SHA = '418e0c1edd044433e8fc63f6d2bd64b22bcfc423740fdeeeefed52e353a27110'
ARTIFACTS = ROOT/'evidence/nativejournal17/candidates'
PARENT = ARTIFACTS/PARENT_SHA
LABEL = 'open-fence13-diagnostic'
APPROVED_LOCAL = ('owner_fence13.py', 'pack_derivative.py', 'guest-fence13.sh', 'fence13.jar',
                  'verify_capture.py', 'AndroidFence13.java', 'LockProbe.java', 'build-probe.sh')
PREREQUISITES = (
    'evidence/betarc01/qa/METADATA10-G109-INDEPENDENT-COLD01.json',
    'evidence/betarc01/qa/OPEN-FENCE13-ORIGINAL01.json',
    'evidence/betarc01/g109/reports/owner-terminal.json',
    'evidence/betarc01/g109/reports/native17-enrolled-resume-h11.json',
    'evidence/betarc01/g109/reports/native-journal17-archive-proof.json',
    'evidence/betarc01/ROOT-LAUNCH-G109.json',
    'evidence/betarc01/g109/sessions/beta-rc01-native-metadata10/native-closed.tar',
    'evidence/betarc01/g109/sessions/beta-rc01-native-metadata10/android-api/command-stream.raw',
    'evidence/betarc01/g109/sessions/beta-rc01-native-metadata10/android-api/receipts/command.jsonl',
    'evidence/betarc01/g109/sessions/beta-rc01-native-metadata10/android-api/receipts/diagnostic.jsonl',
    'evidence/nativejournal17/emulator-spec.json',
)
ASSETS = ('aeris_runtime/assets/product-input-closure.json',
          'aeris_runtime/assets/pipeline-writer-pins.json')


def extra_inputs():
    return {str((HERE/name).relative_to(ROOT)) for name in APPROVED_LOCAL} | set(PREREQUISITES)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


@contextmanager
def staging(parent, product_inputs, contract):
    """Finite copy of the held Python package only, cleaned even on failure."""
    source = PARENT/'source'
    graph = parent['productInputClosure']
    new_graph = product_inputs.discover(graph['entrypoints'], set(graph['readInputs']) | extra_inputs())
    if new_graph['moduleInputs'] != graph['moduleInputs'] or any(
            new_graph['pins'].get(name) != value for name, value in graph['pins'].items()):
        raise ValueError('FENCE13_PARENT_GRAPH_BYTES_DRIFT')
    limit = 4*2**20
    members = parent['sourceSHA256']
    if (not 0 < len(members) <= 256
            or sum((source/name).stat().st_size for name in members) > limit
            or shutil.disk_usage(ROOT).free < 10*2**30+256*2**20+limit):
        raise ValueError('FENCE13_STAGING_BUDGET')
    with tempfile.TemporaryDirectory(prefix='open13-pack-', dir=HERE) as temp:
        stage = Path(temp)
        for logical, expected in members.items():
            old = source/logical
            raw = old.read_bytes()
            if digest(raw) != expected or old.stat().st_mode & 0o222:
                raise ValueError('FENCE13_SOURCE_IMMUTABLE')
            target = stage/logical
            target.parent.mkdir(parents=True, exist_ok=True)
            if logical not in ASSETS:
                target.write_bytes(raw)
                target.chmod(old.stat().st_mode & 0o777)
        (stage/ASSETS[0]).write_bytes(contract.encoded(new_graph))
        pins = json.loads((source/ASSETS[1]).read_bytes())
        pins['productInputClosure'] = new_graph
        pins['sourceSHA256'] = contract.source_pins(stage/'aeris_runtime')
        if contract.sites(stage/'aeris_runtime', include_source_sha=False) != pins['sites']:
            raise ValueError('FENCE13_EXISTING_PACKAGE_WRITER_SITES_DRIFT')
        (stage/ASSETS[1]).write_bytes(contract.encoded(pins))
        yield stage, new_graph


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('mode', choices=('describe', 'preview', 'freeze'))
    parser.add_argument('--qa-gate', type=Path)
    args = parser.parse_args()
    if (args.mode == 'describe') != (args.qa_gate is None):
        parser.error('preview and freeze require independent QA gate')
    os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT), AERIS_CANDIDATE_DIR=str(PARENT),
                      AERIS_CANDIDATE_SHA256=PARENT_SHA, PYTHONDONTWRITEBYTECODE='1')
    sys.path[:0] = [str(PARENT/'source'), str(ROOT)]
    from aeris_runtime import candidate, product_inputs, pipeline_contract
    parent = candidate.load(PARENT, PARENT_SHA)
    pipeline_contract.require_closed_contract()
    receipt = PARENT/'native-build-receipt.json'
    with staging(parent, product_inputs, pipeline_contract) as (stage, graph):
        held = {key: digest((stage/key).read_bytes()) for key in parent['sourceSHA256']}
        if args.mode == 'describe':
            output = {
                'scope': 'SOURCE_DESCRIPTION_NOT_INDEPENDENT_GATE_NOT_AUTHORIZATION',
                'parentSHA256': PARENT_SHA, 'sourceSHA256': held,
                'nativeBuildReceiptSHA256': digest(receipt.read_bytes()),
                'productSourceSHA256': graph['pins'],
            }
        else:
            # Original packer reads this staging package. Runtime imports remain
            # exact from the selected parent; only these two input locators differ.
            old_root, old_contract = candidate.PACKAGE_ROOT, product_inputs.CONTRACT
            candidate.PACKAGE_ROOT, product_inputs.CONTRACT = stage/'aeris_runtime', stage/ASSETS[0]
            try:
                output = candidate.freeze(ARTIFACTS, receipt, args.qa_gate, label=LABEL,
                                          preview_only=args.mode == 'preview')
            finally:
                candidate.PACKAGE_ROOT, product_inputs.CONTRACT = old_root, old_contract
    print(json.dumps(output, sort_keys=True))


if __name__ == '__main__':
    main()
