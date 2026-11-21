"""Finite Boundary14 assembly: offline audit is never an actor dependency.
No candidate, profile, audit process, emulator, SDK or diagnostic publication.
"""
from pathlib import Path
import hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;STAGE=HERE/'runtime/source/aeris_runtime'
BASE=ROOT/'planning/betasimrc02/runtime-unified/source-manifest-revision01.json';BASE_SHA='b6654847f4ca69b2f772b7be0c214b61c0ee69fc524181a0d02a4d5282634c1e'
GENERATED={'assets/product-input-closure.json','assets/pipeline-writer-pins.json'}
NEW={'audit_receipt.py','receipt_codec.py','assets/runtime-boundary.json','assets/normal-workload-qualification.json'}
ALLOWED={'inventory.py','startup_budget.py','integrated_release.py','product_runtime.py','control_publications.py','assets/integrated-release.json','assets/release-plan-h13.json'}|GENERATED|NEW
HELPERS=('entry.py','history_phase.py','lifecycle.py','administrative.py','diagnostic_pack.py','reader_contract.py','fresh.py')
OFFLINE_ONLY={'planning/betasimrc02/g3gate/gate.py','planning/betasimrc02/g3gate/policy.json','planning/betasimrc02/g0qualify12/source-manifest.json','planning/betasimrc02/g3store10/source-manifest-revision01.json','planning/betasimrc02/g3pipeline09/source-manifest.json'}
def need(v,n):
 if not v:raise ValueError('BOUNDARY_SOURCE_'+n)
def sha(b):return hashlib.sha256(b).hexdigest()
def encoded(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def put(p,b,generated=False):
 need(not any(q.is_symlink()for q in[p,*p.parents]),'NO_ALIAS')
 if p.exists():
  if p.read_bytes()==b:return
  need(generated and str(p.relative_to(STAGE))in GENERATED,'GENERATED_UNSEALED_ONLY')
 with p.open('wb'if p.exists()else'xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
def seal(*,revision=False,audit_bound=False):
 target=HERE/('source-manifest-audit-bound.json'if audit_bound else'source-manifest-revision01.json'if revision else'source-manifest.json')
 need(not target.exists(),'EXCLUSIVE_BOUNDARY_SEAL')
 initial=None
 if audit_bound:
  ready=HERE/'source-manifest-revision01.json';ready_raw=ready.read_bytes();need(sha(ready_raw)=='c4a30da62c3d47c8372a04bac883a20179af23dae26f026c220c79926f828ea7','FROZEN_CODE_MOCK_REVISION');ready_value=json.loads(ready_raw)
  for name,h in ready_value['sourceSHA256'].items():
   if name not in{'aeris_runtime/assets/runtime-boundary.json','aeris_runtime/assets/product-input-closure.json','aeris_runtime/assets/pipeline-writer-pins.json'}:need(sha((HERE/'runtime/source'/name).read_bytes())==h,'DATA_BINDING_NO_CODE_CHANGE:'+name)
  ready_graph_raw=(HERE/'revisions/pre-audit-data/product-input-closure.json').read_bytes();need(sha(ready_graph_raw)==ready_value['productGraphSHA256'],'FROZEN_PRE_DATA_GRAPH');ready_graph=json.loads(ready_graph_raw)
  for name,h in ready_graph['pins'].items():need(sha((ROOT/name).read_bytes())==h,'DATA_BINDING_CURRENT_ACTIVE_INPUT_UNCHANGED:'+name)
 if revision:
  initial_raw=(HERE/'source-manifest.json').read_bytes();need(sha(initial_raw)=='8b20d7faa0c18dc29115b057291c6579e1fa50a51713cd1234645678c8885ac3','INITIAL_SEAL_RETAINED');initial=json.loads(initial_raw)
  initial_graph=json.loads((HERE/'revisions/initial/product-input-closure.json').read_bytes())
  need(sha(encoded(initial_graph))==initial['productGraphSHA256'],'INITIAL_GRAPH_PREIMAGE')
  for name in('entry.py','diagnostic_pack.py','administrative.py'):
   need(sha((HERE/'revisions/initial'/name).read_bytes())==initial_graph['pins'][str((HERE/name).relative_to(ROOT))],'INITIAL_HELPER_PREIMAGE:'+name)
  for name in('product-input-closure.json','pipeline-writer-pins.json','runtime-boundary.json'):
   need(sha((HERE/'revisions/initial'/name).read_bytes())==initial['sourceSHA256']['aeris_runtime/assets/'+name],'INITIAL_GENERATED_PREIMAGE:'+name)
 raw=BASE.read_bytes();need(sha(raw)==BASE_SHA,'PRESERVED_BASE_MANIFEST');base=json.loads(raw);old=BASE.parent/'runtime/source'
 for n,h in base['sourceSHA256'].items():need(sha((old/n).read_bytes())==h,'PRESERVED_BASE_SOURCE:'+n)
 prior=json.loads((old/'aeris_runtime/assets/product-input-closure.json').read_bytes())
 for n,h in prior['pins'].items():need(sha((ROOT/n).read_bytes())==h,'PRESERVED_BASE_INPUT:'+n)
 names={str(p.relative_to(STAGE))for p in STAGE.rglob('*')if p.is_file()and'__pycache__'not in p.parts};need(names=={n.removeprefix('aeris_runtime/')for n in base['sourceSHA256']}|NEW,'EXACT189_PLUS4')
 changed={n for n in names if n in NEW or sha((STAGE/n).read_bytes())!=base['sourceSHA256']['aeris_runtime/'+n]};need(changed<=ALLOWED,'DECLARED_EDITS:'+repr(sorted(changed-ALLOWED)))
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True;sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 from aeris_runtime.product_inputs import discover
 from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract,metadata_cap_contract
 from aeris_runtime.metadata_budget import observer_envelope
 from aeris_runtime.dependencies import LEAVES
 from planning.betasimrc02.g3live.prepare import python_source_inputs
 policy=json.loads((STAGE/'assets/runtime-boundary.json').read_bytes());retired=set(policy['auditOnlyInputs']);need(len(retired)==33,'EXACT_AUDIT33')
 helper_names=[str((HERE/n).relative_to(ROOT))for n in HELPERS]+[str(p.relative_to(ROOT))for p in sorted((HERE/'bootstrap').glob('*.py'))]
 entries=[n.replace('planning/betasimrc02/runtime-unified/','planning/betasimrc02/runtime-boundary14/')for n in prior['entrypoints']];need(len(entries)==8,'EIGHT_ENTRY_BOUND')
 seeds=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if'__pycache__'not in p.parts]+helper_names
 prefix=str(STAGE.relative_to(ROOT))+'/'
 required=[n for n in python_source_inputs(seeds)if not n.startswith(prefix)]
 need(not(set(required)&(retired|OFFLINE_ONLY)),'NO_OFFLINE_IMPORTS')
 reads=[]
 for n in prior['readInputs']:
  if n in retired|OFFLINE_ONLY:continue
  if n.startswith('planning/betasimrc02/runtime-unified/'):continue
  if n in('delivery/TIP-RUNTIME-INTEGRATED13.md','docs/ADR-RUNTIME-INTEGRATED13.md'):continue
  reads.append(n)
 reads+=required+helper_names+['delivery/TIP-RUNTIME-BOUNDARY14.md','docs/ADR-RUNTIME-BOUNDARY14.md',str((HERE/'fresh-emulator-spec.json').relative_to(ROOT))]
 # Optional late-bound receipt is an explicit runtime input, never an audit tool.
 if policy.get('offlineReceiptRef')is not None:reads.append(policy['offlineReceiptRef']['path'])
 graph=discover(entries,list(dict.fromkeys(reads)))
 need(not(set(graph['pins'])&(retired|OFFLINE_ONLY)),'NO_ACTOR_OFFLINE_DEPENDENCIES')
 # Names-only identity avoids a digest self-cycle while binding the full graph.
 policy['activeRuntimeInputSetSHA256']=sha(encoded(sorted(graph['pins'])))
 policy['offlineProducerRef']={'path':str((HERE/'offline_audit.py').relative_to(ROOT)),'sha256':sha((HERE/'offline_audit.py').read_bytes())}
 boundary=STAGE/'assets/runtime-boundary.json'
 with boundary.open('wb')as f:f.write(encoded(policy));f.flush();os.fsync(f.fileno())
 graph=discover(entries,list(dict.fromkeys(reads)));put(STAGE/'assets/product-input-closure.json',encoded(graph),True)
 pins=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(STAGE),sites=sites(STAGE,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE');put(STAGE/'assets/pipeline-writer-pins.json',encoded(pins),True)
 contract=require_closed_contract();cap=metadata_cap_contract()
 result={'format':'aeris-boundary14-finite-canonical-source','version':1,'status':'SOURCE_CODE_MOCK_NOT_ACTOR_QUALIFICATION','baseManifest':str(BASE.relative_to(ROOT)),'baseManifestSHA256':BASE_SHA,'baseSourceFilesVerified':len(base['sourceSHA256']),'baseProductPinsVerified':len(prior['pins']),'sourceFiles':len(names),'sourceSHA256':{'aeris_runtime/'+n:sha((STAGE/n).read_bytes())for n in sorted(names)},'changedFiles':sorted(changed|GENERATED),'productPins':len(graph['pins']),'productGraphSHA256':sha(encoded(graph)),'sourceContract':contract,'metadataCapContract':cap,'offlineAuditOnlyInputs':sorted(retired),'offlineCurrentReadInputsRemoved':sorted(OFFLINE_ONLY),'activeRuntimeInputSetSHA256':policy['activeRuntimeInputSetSHA256'],'offlineReceiptPrepared':policy.get('offlineReceiptRef')is not None,'historicalCompleteness':'NOT_FRESHLY_CHECKED_SOURCE_ONLY','oldSourceChanged':False,'candidateCreated':False,'AndroidStarted':False,'SITLStarted':False}
 if audit_bound:result.update(supersedesManifest={'path':str((HERE/'source-manifest-revision01.json').relative_to(ROOT)),'sha256':'c4a30da62c3d47c8372a04bac883a20179af23dae26f026c220c79926f828ea7'},dataOnlyBinding='FRESH_AS_OF_RECEIPT_NO_CODE_CHANGE',initialSealStillMatchesWorkingStage=False)
 if revision:result.update(supersedesManifest={'path':str((HERE/'source-manifest.json').relative_to(ROOT)),'sha256':'8b20d7faa0c18dc29115b057291c6579e1fa50a51713cd1234645678c8885ac3'},groupedCorrection='ONE_LOCKED_DIAGNOSTIC_PUBLICATION_CUT_RECEIPT_NORMAL_PENDING_FAILURE_FINAL',initialSealStillMatchesWorkingStage=False)
 put(target,encoded(result));return result
if __name__=='__main__':
 r=seal(revision='--revision'in sys.argv,audit_bound='--audit-bound'in sys.argv);print(json.dumps({k:r[k]for k in('status','sourceFiles','productPins','changedFiles','sourceContract','metadataCapContract')}))
