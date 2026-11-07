"""Refresh mutable source closure after budget amendment, without freezing actors.

Retains the existing runtime entrypoints. The new campaign's role/profile and
shared metadata adapters are intentionally not claimed as implemented by this
source-only gate. audit.py reports those missing runtime bindings as blockers.
"""
from pathlib import Path
import hashlib
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT/'planning/betaandroid01/runtime/source/aeris_runtime'
EVIDENCE = ROOT/'evidence/betasimrc01'
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
sys.path[:0] = [str(STAGE.parent), str(ROOT)]
from aeris_runtime.product_inputs import discover
from aeris_runtime.pipeline_contract import source_pins, sites, owners, health_contract, require_closed_contract
from aeris_runtime.metadata_budget import observer_envelope
from aeris_runtime.dependencies import LEAVES


def sha(raw): return hashlib.sha256(raw).hexdigest()
def enc(v): return (json.dumps(v, sort_keys=True, separators=(',', ':'))+'\n').encode()


def atomic(path, raw):
    pending = path.with_name('.'+path.name+'.rc01-pending')
    with pending.open('xb') as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())
    os.replace(pending, path)


def main():
    EVIDENCE.mkdir(exist_ok=True)
    ordinal = 1
    while (EVIDENCE/f'source-budget-gate{ordinal:02d}.json').exists(): ordinal += 1
    gate_path = EVIDENCE/f'source-budget-gate{ordinal:02d}.json'
    graph_path = STAGE/'assets/product-input-closure.json'
    pins_path = STAGE/'assets/pipeline-writer-pins.json'
    old = json.loads(graph_path.read_bytes())
    # These are source-held planning/read-only helpers. No runtime call is added.
    extra = [str(p.relative_to(ROOT)) for p in Path(__file__).parent.glob('*')
             if p.is_file() and p.suffix in ('.py', '.json', '.md')]
    extra += ['evidence/betasimrc01/artifact32-authorization01.json']
    graph = discover(old['entrypoints'], list(dict.fromkeys(old['readInputs']+extra)))
    before = {str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in (graph_path,pins_path)}
    for i,p in enumerate((graph_path,pins_path)):
        with (EVIDENCE/f'closure-preimage-r{ordinal:02d}-{i+1:02d}.json').open('xb') as f:
            f.write(p.read_bytes()); f.flush(); os.fsync(f.fileno())
    atomic(graph_path, enc(graph))
    pins = dict(format='aeris-positive-campaign-writer-contract',version=4,
                sourceSHA256=source_pins(STAGE),sites=sites(STAGE,include_source_sha=False),
                siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),
                envelope=observer_envelope(),
                frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},
                productInputClosure=graph,healthContract=health_contract(),
                metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE')
    atomic(pins_path, enc(pins))
    proof = require_closed_contract()
    full = {str(Path('aeris_runtime')/p.relative_to(STAGE)):sha(p.read_bytes())
            for p in sorted(STAGE.rglob('*')) if p.is_file() and
            p.suffix in ('.py','.json','.txt','.parm') and '__pycache__' not in p.parts}
    result = dict(format='aeris-betasimrc01-source-budget-gate',status='PASS',
                  sourceSHA256=full,productSourceSHA256=graph['pins'],proof=proof,
                  nativeBuildReceiptSHA256=sha((ROOT/'evidence/betaandroid01/fresh-native-build01.json').read_bytes()),
                  originalClosureBeforeSHA256=before,
                  scope='MUTABLE_SOURCE_AND_BUDGET_COHERENCE_ONLY_NOT_RELEASE_INTEGRATION',
                  newCampaignRuntimeBindingsImplemented=False,independentReviewer=False,
                  AndroidStarted=False,SITLStarted=False)
    with gate_path.open('x') as f:
        json.dump(result,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    print(json.dumps(dict(gate=str(gate_path.relative_to(ROOT)),sourceFiles=len(full),
                          productPins=len(graph['pins']),proof=proof,
                          newCampaignRuntimeBindingsImplemented=False)))


if __name__ == '__main__': main()
