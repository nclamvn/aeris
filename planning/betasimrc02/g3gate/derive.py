"""Finite additive source derivation. Never mutates frozen inputs or starts actors.

Copies only the 182 source files explicitly held by the preceding G3LIVE gate.
The new derivation changes Inventory accounting and its two generated source
contracts. Packaging, independent QA and native qualification remain separate.
"""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import shutil
import sys

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'planning/betasimrc02/g3live/runtime/source/aeris_runtime'
STAGE=HERE/'runtime/source/aeris_runtime'
SOURCE_GATE=ROOT/'evidence/betasim-g3-live/source-gate03.json'
OLD_PRELUDE=b"p.name in('passive','qa','reports','before-hold02','release-rc02')"
NEW_PRELUDE=b"p.name in('passive','qa','reports','before-hold02','release-rc02','release-g3-live')"
OLD_WALK=b"  for root in(self.evidence,*retained_roots,self.planning,*preludes):\n"
NEW_WALK=(b"  # The exact companion-gate diagnostic tree is current metadata, never\n"
          b"  # a historical-storage discount or an uncharged external evidence pool.\n"
          b"  gate_metadata=repository()/'evidence/betasim-g3-gate'\n"
          b"  gate_roots=()\n"
          b"  if gate_metadata.exists()or gate_metadata.is_symlink():\n"
          b"   if any(q.is_symlink()for q in[gate_metadata,*gate_metadata.parents])or not gate_metadata.is_dir():raise ValueError('G3_GATE_METADATA_ROOT_TYPE')\n"
          b"   gate_roots=(gate_metadata,)\n"
          b"  for root in(self.evidence,*retained_roots,self.planning,*preludes,*gate_roots):\n")


def sha(raw):return hashlib.sha256(raw).hexdigest()
def encoded(value):return(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
def need(ok,reason):
    if not ok:raise ValueError('G3_DERIVE_'+reason)


def inventory_bytes(raw):
    need(raw.count(OLD_PRELUDE)==1 and raw.count(OLD_WALK)==1,'EXACT_INVENTORY_PREIMAGE')
    return raw.replace(OLD_PRELUDE,NEW_PRELUDE,1).replace(OLD_WALK,NEW_WALK,1)


def publish(path,raw,*,refine=False):
    need(shutil.disk_usage(ROOT).free-len(raw)>=10*2**30+64*2**20,'DISK_FLOOR')
    need(not any(p.is_symlink()for p in[path,*path.parents]),'OUTPUT_ALIAS')
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        need(path.is_file()and path.stat().st_nlink==1,'EXISTING_DERIVATION_TYPE')
        if path.read_bytes()==raw:return
        need(refine and path in {STAGE/'inventory.py',STAGE/'assets/product-input-closure.json',
             STAGE/'assets/pipeline-writer-pins.json'},'EXISTING_DERIVATION_NOT_EXACT:'+str(path.relative_to(ROOT)))
        temporary=path.with_name('.'+path.name+'.unsealed-refine')
        with temporary.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(temporary,path)
        fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
        return
    with path.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)


def preserve_unsealed():
    """One authorized refinement of our own unsealed stage, with exact preimages."""
    old=HERE/'derivation01.json'
    need(old.is_file()and not (HERE/'derivation02.json').exists(),'ONE_UNSEALED_REFINEMENT')
    value=json.loads(old.read_bytes())
    for name,digest in value['sourceSHA256'].items():
        need(sha((STAGE/Path(*Path(name).parts[1:])).read_bytes())==digest,
             'UNSEALED_PREIMAGE_DRIFT:'+name)
    folder=ROOT/'evidence/betasim-g3-gate/bootstrap-preimage01'
    need(not folder.exists(),'UNSEALED_PREIMAGE_ALREADY_RECORDED')
    values={'derivation01.json':old.read_bytes()}
    for name in ('inventory.py','assets/product-input-closure.json','assets/pipeline-writer-pins.json'):
        values[name.replace('/','--')]=(STAGE/name).read_bytes()
    current=sum(p.lstat().st_blocks*512 for p in folder.parent.rglob('*')if p.is_file())
    need(current+sum(((len(b)+4095)//4096)*4096 for b in values.values())+8192<=2*2**20,
         'PREIMAGE_GATE_DIAGNOSTIC_CAP')
    folder.mkdir()
    for name,raw in values.items():publish(folder/name,raw)
    return {str((folder/n).relative_to(ROOT)):sha(raw)for n,raw in values.items()}


def generate(*,refine=False):
    os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
    sys.dont_write_bytecode=True
    preimages=preserve_unsealed()if refine else {}
    base_gate=json.loads(SOURCE_GATE.read_bytes());base_map=base_gate['sourceSHA256']
    need(len(base_map)==182,'FINITE_BASE182')
    base_bytes={}
    for name,digest in base_map.items():
        parts=Path(name).parts
        need(parts[0]=='aeris_runtime'and '..'not in parts and not Path(name).is_absolute(),
             'BASE_RELATIVE_SOURCE')
        path=BASE/Path(*parts[1:])
        need(not any(p.is_symlink()for p in[path,*path.parents])and path.is_file(),
             'BASE_REGULAR_SOURCE')
        raw=path.read_bytes();need(sha(raw)==digest,'FROZEN_BASE_DRIFT:'+name)
        base_bytes[name]=raw
    # Publish unchanged finite sources and the explicitly derived Inventory.
    # Generated assets are created once from the actual new closure below.
    generated={'aeris_runtime/assets/product-input-closure.json',
               'aeris_runtime/assets/pipeline-writer-pins.json'}
    for name,raw in base_bytes.items():
        if name in generated:continue
        if name=='aeris_runtime/inventory.py':raw=inventory_bytes(raw)
        publish(STAGE/Path(*Path(name).parts[1:]),raw,refine=refine)
    # These imports see only the new package in this fresh Python process.
    sys.path[:0]=[str(STAGE.parent),str(ROOT)]
    from aeris_runtime.product_inputs import discover
    from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract
    from aeris_runtime.metadata_budget import observer_envelope
    from aeris_runtime.dependencies import LEAVES
    from planning.betasimrc02.g3live.prepare import python_source_inputs
    old=json.loads(base_bytes['aeris_runtime/assets/product-input-closure.json'])
    entries=[n for n in old['entrypoints']if n!='planning/betasimrc02/g3live/root.py']
    entries+=['planning/betasimrc02/g3gate/root.py','planning/betasimrc02/g3gate/fresh.py']
    need(len(entries)==8,'ORIGINAL_ENTRY_BOUND8')
    reads=list(old['readInputs'])+[
        'planning/betasimrc02/g3gate/root.py','planning/betasimrc02/g3gate/fresh.py',
        'planning/betasimrc02/g3gate/gate.py','planning/betasimrc02/g3gate/policy.json']
    seeds=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if'__pycache__'not in p.parts]
    seeds+=['planning/betasimrc02/g3gate/root.py','planning/betasimrc02/g3gate/fresh.py']
    # The preceding scanner recognizes its own original staging prefix. This
    # new package is already held as an exact complete candidate source map;
    # its physical source path must not become a second external runtime copy.
    current_prefix=str(STAGE.relative_to(ROOT))+'/'
    required=[n for n in python_source_inputs(seeds)if not n.startswith(current_prefix)]
    reads+=required
    graph=discover(entries,list(dict.fromkeys(reads)))
    for name in required:
        need(name in graph['readInputs']and graph['pins'].get(name)==sha((ROOT/name).read_bytes()),
             'UNHELD_EXTERNAL_PYTHON:'+name)
    publish(STAGE/'assets/product-input-closure.json',encoded(graph),refine=refine)
    pin=dict(format='aeris-positive-campaign-writer-contract',version=4,
        sourceSHA256=source_pins(STAGE),sites=sites(STAGE,include_source_sha=False),
        siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),
        envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},
        productInputClosure=graph,healthContract=health_contract(),
        metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE')
    publish(STAGE/'assets/pipeline-writer-pins.json',encoded(pin),refine=refine)
    proof=require_closed_contract()
    derived={str(Path('aeris_runtime')/p.relative_to(STAGE)):sha(p.read_bytes())for p in sorted(STAGE.rglob('*'))if p.is_file()and'__pycache__'not in p.parts}
    need(set(derived)==set(base_map),'EXACT_FINITE_OUTPUT_SET')
    changed=[n for n in derived if derived[n]!=base_map[n]]
    need(set(changed)==generated|{'aeris_runtime/inventory.py'},'ONLY_THREE_DERIVED_FILES')
    for name,raw in base_bytes.items():
        need((BASE/Path(*Path(name).parts[1:])).read_bytes()==raw,'BASE_CHANGED_DURING_DERIVATION')
    preparation=sum(p.lstat().st_blocks*512 for p in STAGE.rglob('*')if p.is_file())
    return {'format':'aeris-g3-additive-live-bootstrap-derivation','version':1,
        'baseSourceGateSHA256':sha(SOURCE_GATE.read_bytes()),'baseSourceSHA256':base_map,
        'sourceSHA256':derived,'productSourceSHA256':graph['pins'],'changedFiles':sorted(changed),
        'baseFiles':len(base_map),'derivedFiles':len(derived),'baseLogicalBytes':sum(map(len,base_bytes.values())),
        'newEntryPoints':graph['entrypoints'],'productReadInputs':len(graph['readInputs']),
        'sourceContract':proof,'historicalGateSourceSHA256':graph['pins']['planning/betasimrc02/g3gate/gate.py'],
        'historicalPolicySHA256':graph['pins']['planning/betasimrc02/g3gate/policy.json'],
        'nativeBuildReceiptSHA256':sha((ROOT/'evidence/betaandroid01/fresh-native-build01.json').read_bytes()),
        'independentQAGate':False,'candidateCreated':False,'AndroidStarted':False,'SITLStarted':False,
        'guardsChanged':False,'allNewGateDiagnosticsCountedAsCurrentMetadata':True,
        'allOriginalReleaseSlotsAndOrderPreserved':True,'frozenBaseBytesChanged':False,
        'unsealedRefinementPreimages':preimages,
        'packagingPreparationAllocatedBytes':preparation,
        'packagingPreparationLogicalBytes':sum(p.stat().st_size for p in STAGE.rglob('*')if p.is_file()),
        'preparationAccounting':'FINITE_SOURCE_FOR_PACKAGING_ALREADY_IN_ACTUAL_FREE_NO_CREDIT_OR_DEDUCTION_NOT_ACTIVE_EXTERNAL_WRITER',
        'candidatePayloadAccounting':'ALL182_FILES_CHARGED_TO_CUMULATIVE_ARTIFACT_POOL_WHEN_PACKAGED'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--refine-unsealed',action='store_true')
    args=parser.parse_args()
    result=generate(refine=args.refine_unsealed)
    destination=HERE/('derivation02.json'if args.refine_unsealed else'derivation01.json')
    publish(destination,encoded(result))
    print(json.dumps({'report':str(destination.relative_to(ROOT)),
        'derivedFiles':result['derivedFiles'],'changedFiles':result['changedFiles'],
        'sourceContract':result['sourceContract'],'candidateCreated':False,'AndroidStarted':False}))
