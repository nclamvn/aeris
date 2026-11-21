"""Explicit late-bound receipt DATA assembly, never an audit or actor runner.
Run only after Contractor approves the real offline audit/publication. Current
code/helper hashes remain fixed; original pre-binding assets are preserved.
"""
from pathlib import Path
import hashlib,importlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;STAGE=HERE/'runtime/source/aeris_runtime'
READY_SHA='c4a30da62c3d47c8372a04bac883a20179af23dae26f026c220c79926f828ea7'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,n):
 if not v:raise ValueError('BOUNDARY_AUDIT_DATA_'+n)
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def bind():
 need(not(HERE/'source-manifest-audit-bound.json').exists(),'ONE_DATA_BINDING_NO_RETRY')
 ready_raw=(HERE/'source-manifest-revision01.json').read_bytes();need(sha(ready_raw)==READY_SHA,'SOURCE_READY_REVISION');ready=json.loads(ready_raw)
 for name,h in ready['sourceSHA256'].items():need(sha((HERE/'runtime/source'/name).read_bytes())==h,'UNCHANGED_READY_SOURCE:'+name)
 graph_raw=(STAGE/'assets/product-input-closure.json').read_bytes();need(sha(graph_raw)==ready['productGraphSHA256'],'UNCHANGED_READY_GRAPH');graph=json.loads(graph_raw)
 for name,h in graph['pins'].items():need(sha((ROOT/name).read_bytes())==h,'UNCHANGED_CURRENT_INPUT:'+name)
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True;sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 L=importlib.import_module('planning.betasimrc02.runtime-boundary14.lifecycle')
 from aeris_runtime import audit_receipt as R,receipt_codec
 from aeris_runtime.obligation_reader import read_original
 policy=R.boundary_contract();need(policy['offlineReceiptRef']is None,'EXPLICIT_UNBOUND_TO_BOUND_DATA_ONLY')
 fixed=L.EVIDENCE/'offline-audit-receipt.json'
 with L.locked():
  before=L.physical(L.ENVELOPE_ROOT);need(before<=L.LIMIT,'ORIGINAL_SHARED_CAP')
  original=read_original(ROOT,str(fixed.relative_to(ROOT)),maximum_logical=4096,maximum_physical=4096);value=R.decode_receipt(original.raw)
  need(value.get('producerRole')=='OFFLINE_ONLY_NO_ACTORS'and value.get('producerSHA256')==policy['offlineProducerRef']['sha256']==sha((HERE/'offline_audit.py').read_bytes()),'ORIGINAL_TOOL_AND_BOUND_PRODUCER')
  need(value.get('decoderSHA256')==sha(Path(receipt_codec.__file__).read_bytes()),'BOUND_ORIGINAL_DECODER')
  need(original.physical==4096 and L.physical(L.ENVELOPE_ROOT)==before,'SAME_ORIGINAL_PHYSICAL_CUT')
  ref={'path':str(fixed.relative_to(ROOT)),'bytes':len(original.raw),'sha256':original.sha256}
 for name in('runtime-boundary.json','product-input-closure.json','pipeline-writer-pins.json'):
  path=HERE/'revisions/pre-audit-data'/name;path.parent.mkdir(parents=True,exist_ok=True)
  raw=(STAGE/'assets'/name).read_bytes();need(sha(raw)==ready['sourceSHA256']['aeris_runtime/assets/'+name],'EXACT_DATA_PREIMAGE:'+name)
  with path.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
 policy['offlineReceiptRef']=ref
 with (STAGE/'assets/runtime-boundary.json').open('wb')as f:f.write(canonical(policy));f.flush();os.fsync(f.fileno())
 S=importlib.import_module('planning.betasimrc02.runtime-boundary14.seal_source');result=S.seal(audit_bound=True)
 manifest=HERE/'source-manifest-audit-bound.json';return {'status':'AS_OF_RECEIPT_DATA_BOUND_CODE_UNCHANGED_NOT_ACTOR_AUTHORITY','manifest':str(manifest.relative_to(ROOT)),'sha256':sha(manifest.read_bytes()),'sourceFiles':result['sourceFiles'],'productPins':result['productPins'],'receiptRef':ref,'actorsAuthorized':False}
if __name__=='__main__':print(json.dumps(bind(),sort_keys=True))
