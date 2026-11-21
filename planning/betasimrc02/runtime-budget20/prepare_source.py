"""One finite compatible194-source preparation, no candidate or actors.
Default closes source assets only; --seal publishes the exclusive manifest after
focused mock acceptance. Every old C0/source/input is read-only and verified.
"""
from pathlib import Path
import hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;STAGE=HERE/'runtime/source/aeris_runtime'
BASE_ID='e91bfcc3e377fb18a23f389cf07301e0144884ae8bd177c14a2ca61b69ff5939';BASE=ROOT/'evidence/nativejournal17/candidates'/BASE_ID
BASE_AREA=ROOT/'planning/betasimrc02/runtime-inventory19'
GENERATED={'assets/product-input-closure.json','assets/pipeline-writer-pins.json'}
ALLOWED={'assets/integrated-release.json','assets/release-plan-h13.json','assets/runtime-boundary.json','control_publications.py','integrated_release.py','release_plan_h13.py','product_runtime.py','preview10.py','metadata_campaign.py','resource_model.py','escrow_codec.py'}|GENERATED
HELPERS=('entry.py','entry_delta.py','driver_loader.py','funding_scope.py','history_phase.py','lifecycle.py','administrative.py','diagnostic_pack.py','reader_contract.py','fresh.py','bootstrap/admission.py','bootstrap/avd_gate.py','bootstrap/guarded_transport.py','typed_diagnostic.py')
def need(v,n):
 if not v:raise ValueError('BUDGET20_ASSEMBLY_'+n)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def write(p,raw):
 need(not any(x.is_symlink()for x in[p,*p.parents]),'NO_ALIAS')
 with p.open('wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
def prepare(*,seal=False):
 baseline_raw=(BASE_AREA/'source-manifest.json').read_bytes();baseline=json.loads(baseline_raw)
 rows=baseline['sourceSHA256'];need(len(rows)==193,'BASE193')
 for n,h in rows.items():need(sha((BASE_AREA/'runtime/source'/n).read_bytes())==h,'OLD_SOURCE_UNCHANGED:'+n)
 prior_raw=(BASE_AREA/'runtime/source/aeris_runtime/assets/product-input-closure.json').read_bytes();prior=json.loads(prior_raw)
 need(sha(prior_raw)==baseline['productGraphSHA256'],'BASE_PRODUCT_GRAPH')
 for n,h in prior['pins'].items():need(sha((ROOT/n).read_bytes())==h,'OLD_INPUT_UNCHANGED:'+n)
 for n,h in baseline['helpers'].items():need(sha((ROOT/n).read_bytes())==h,'OLD_HELPER_UNCHANGED:'+n)
 names={str(p.relative_to(STAGE))for p in STAGE.rglob('*')if p.is_file()and'__pycache__'not in p.parts}
 need({'aeris_runtime/'+n for n in names}==set(rows)|{'aeris_runtime/escrow_codec.py'},'FINITE194')
 changed={n for n in names if 'aeris_runtime/'+n not in rows or sha((STAGE/n).read_bytes())!=rows['aeris_runtime/'+n]}
 need(changed<=ALLOWED,'ONLY_DECLARED_EDITS:'+repr(sorted(changed-ALLOWED)))
 need(sha((STAGE/'preview10.py').read_bytes())=='bfd0e83f2062cfaff23eb7be656851c15d7de152fb269538d3bff64c1a3c8c84','EXACT_APPROVED_PREVIEW_PATCH')
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True;sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 from aeris_runtime.product_inputs import discover
 from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract,metadata_cap_contract
 from aeris_runtime.metadata_budget import observer_envelope
 from aeris_runtime.dependencies import LEAVES
 from aeris_runtime.integrated_release import config,roles
 from aeris_runtime.release_plan_h13 import FUNDED_EXECUTION_ROLES
 from planning.betasimrc02.g3live.prepare import python_source_inputs
 from importlib import import_module
 scope=import_module('planning.betasimrc02.runtime-budget20.funding_scope');need(FUNDED_EXECUTION_ROLES==scope.funded_roles(),'ONE_SOURCE_FUNDED_SCOPE_CONSISTENCY')
 v=config()
 for row in roles().values():need(not(ROOT/'evidence/betarc01'/row['slot']).exists(),'NEW_UNUSED_SLOT')
 for n in(v['profileHome'],v['metadataRoot']):need(not(ROOT/n).exists(),'NEW_UNUSED_NAMESPACE')
 helpers=[str((HERE/n).relative_to(ROOT))for n in HELPERS]
 entries=[n.replace('planning/betasimrc02/runtime-inventory19/','planning/betasimrc02/runtime-budget20/')for n in prior['entrypoints']]
 seeds=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if'__pycache__'not in p.parts]+helpers;prefix=str(STAGE.relative_to(ROOT))+'/'
 required=[n for n in python_source_inputs(seeds)if not n.startswith(prefix)]
 need(not any(n.startswith('planning/betasimrc02/runtime-inventory19/')for n in required),'NO_OLD_ACTIVE_HELPERS')
 policy=json.loads((STAGE/'assets/runtime-boundary.json').read_bytes());reads=[n for n in prior['readInputs']if not n.startswith('planning/betasimrc02/runtime-inventory19/')and n not in('delivery/TIP-RUNTIME-INVENTORY19.md','docs/ADR-RUNTIME-INVENTORY19.md')]
 reads+=required+helpers+list(policy['retainedFailedControlFiles'])+['delivery/TIP-RUNTIME-BUDGET20.md',str((HERE/'fresh-emulator-spec.json').relative_to(ROOT))]
 graph=discover(entries,list(dict.fromkeys(reads)));need(not set(graph['pins'])&set(policy['auditOnlyInputs']),'OFFLINE_AUDIT_REMAINS_OFFLINE')
 policy['activeRuntimeInputSetSHA256']=sha(enc(sorted(graph['pins'])));write(STAGE/'assets/runtime-boundary.json',enc(policy))
 graph=discover(entries,list(dict.fromkeys(reads)));write(STAGE/'assets/product-input-closure.json',enc(graph))
 pins=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(STAGE),sites=sites(STAGE,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE');write(STAGE/'assets/pipeline-writer-pins.json',enc(pins))
 contract=require_closed_contract();cap=metadata_cap_contract();result={'format':'aeris-runtime-budget20-compatible-source','version':1,'status':'CODE_MOCK_SOURCE_ONLY_NOT_ACTOR_QUALIFICATION','baseCandidateSHA256':BASE_ID,'baseSourceFilesVerified':193,'baseSourceManifestSHA256':sha(baseline_raw),'addedCodecFiles':1,'baseInputPinsVerified':len(prior['pins']),'sourceFiles':len(names),'sourceSHA256':{'aeris_runtime/'+n:sha((STAGE/n).read_bytes())for n in sorted(names)},'changedFiles':sorted(changed|GENERATED),'helpers':{n:sha((ROOT/n).read_bytes())for n in helpers},'productPins':len(graph['pins']),'productGraphSHA256':sha(enc(graph)),'sourceContract':contract,'metadataCapContract':cap,'fundedRoles':list(FUNDED_EXECUTION_ROLES),'full21MissionFunded':False,'diagnosticScope':scope.scope_profile(),'reusedASOFReceipt':policy['offlineReceiptRef'],'previewRepairSHA256':'bfd0e83f2062cfaff23eb7be656851c15d7de152fb269538d3bff64c1a3c8c84','oldSourceChanged':False,'candidateCreated':False,'AndroidStarted':False,'documentationReferences':{n:sha((ROOT/n).read_bytes())for n in('delivery/TIP-RUNTIME-BUDGET20.md','docs/ADR-RUNTIME-BUDGET20.md')}}
 if seal:
  path=HERE/'source-manifest.json';need(not path.exists(),'ONE_EXCLUSIVE_SEAL')
  with path.open('xb')as f:f.write(enc(result));f.flush();os.fsync(f.fileno())
 return result
if __name__=='__main__':
 value=prepare(seal='--seal'in sys.argv);print(json.dumps({k:value[k]for k in('status','sourceFiles','productPins','changedFiles','sourceContract','metadataCapContract','fundedRoles')},sort_keys=True))
