"""One finite compatible194-source preparation, no candidate or actors.
Default closes source assets only; --seal publishes the exclusive manifest after
focused mock acceptance. Every old C0/source/input is read-only and verified.
"""
from pathlib import Path
import hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;STAGE=HERE/'runtime/source/aeris_runtime'
ANCESTOR_CANDIDATE_ID='5d4831928aa13d20351619ba470c4f9693e2da38272025b3c1965ecc2851fcdb'
BASE_AREA=ROOT/'planning/betasimrc02/runtime-lifecycle23'
NATIVE_BASE_AREA=ROOT/'planning/betasimrc02/runtime-budget20'
GENERATED={'assets/product-input-closure.json','assets/pipeline-writer-pins.json'}
ALLOWED={'assets/integrated-release.json','assets/release-plan-h13.json','assets/runtime-boundary.json','control_publications.py','integrated_release.py','release_plan_h13.py','product_runtime.py','preview10.py','inventory.py','metadata_budget.py','metadata_campaign.py','resource_model.py','startup_budget.py','storage_profile.py','campaign.py'}|GENERATED
HELPERS=('entry.py','entry_delta.py','driver_loader.py','funding_scope.py','history_phase.py','lifecycle.py','administrative.py','diagnostic_pack.py','reader_contract.py','fresh.py','bootstrap/admission.py','bootstrap/avd_gate.py','bootstrap/guarded_transport.py','typed_diagnostic.py','profile_contract.py','campaign_admission.py','raw_arena.py','factored_control.py')
def need(v,n):
 if not v:raise ValueError('LIFECYCLE23_ASSEMBLY_'+n)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def write(p,raw):
 need(not any(x.is_symlink()for x in[p,*p.parents]),'NO_ALIAS')
 if p.is_file()and p.read_bytes()==raw:return
 with p.open('wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
def derive_profile_spec():
 """Actual pre-seal derivation uses the same attested callbacks as runtime."""
 import ast,importlib,inspect,types
 sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 reader=importlib.import_module('planning.betasimrc02.runtime-capsule24.reader_contract');reader_path=HERE/'reader_contract.py';raw=reader_path.read_bytes()
 def codes(code):
  out={}
  for c in code.co_consts:
   if type(c)is types.CodeType:out[c.co_qualname,c.co_firstlineno]=c;out.update(codes(c))
  return out
 expected=codes(compile(raw,str(reader_path),'exec',dont_inherit=True))
 for name in('_verify_loaded','_authored_functions','_code_map','need'):
  fn=vars(reader).get(name);need(inspect.isfunction(fn)and fn.__globals__ is vars(reader)and expected.get((fn.__qualname__,fn.__code__.co_firstlineno))==fn.__code__,'ACTUAL_PROFILE_READER')
 need(type(reader)is types.ModuleType,'ACTUAL_PROFILE_READER_MODULE')
 need(all(vars(reader).get(k)is v for k,v in{'Path':Path,'ast':ast,'inspect':inspect,'types':types,'sys':sys}.items()),'ACTUAL_PROFILE_READER_STDLIB')
 reader._verify_loaded(reader,reader.__name__,reader_path,raw)
 entry=importlib.import_module('planning.betasimrc02.runtime-capsule24.entry');entry_path=HERE/'entry.py';reader._verify_loaded(entry,entry.__name__,entry_path,entry_path.read_bytes())
 for node in ast.parse(entry_path.read_bytes()).body:
  if isinstance(node,ast.FunctionDef):need(vars(entry)[node.name].__globals__ is vars(entry),'ACTUAL_ASSEMBLER_CONTROLLER')
 names=('entry.py','reader_contract.py','profile_contract.py','bootstrap/avd_gate.py')
 graph={'pins':{str((HERE/n).relative_to(ROOT)):sha((HERE/n).read_bytes())for n in names}}
 need(graph['pins'][str((HERE/'profile_contract.py').relative_to(ROOT))]=='29b3efe33a26ec66bddf8f4c02a86a3a998f8097a22c97efbf8b4ff39c1c645b','EXACT_APPROVED_PROFILE_CONTRACT')
 contract,gate=entry.profile_bound_modules(graph)
 original=(NATIVE_BASE_AREA/'fresh-emulator-spec.json').read_bytes();base=json.loads(original)
 old_graph=json.loads((NATIVE_BASE_AREA/'runtime/source/aeris_runtime/assets/product-input-closure.json').read_bytes())
 need(old_graph['pins'][str((NATIVE_BASE_AREA/'fresh-emulator-spec.json').relative_to(ROOT))]==sha(original),'IMMUTABLE_BASE_PROFILE_SPEC')
 expected_native={k:v['sha256']for k,v in base['prerequisites'].items()if k!='avdIndex'}
 need(entry.PROFILE_NATIVE_PINS==expected_native,'IMMUTABLE_NATIVE_PREREQUISITES')
 spec=contract.derive_spec(base,ROOT,gate);entry.profile_validate_data(spec,graph)
 return spec

def prepare(*,seal=False):
 baseline_raw=(BASE_AREA/'source-manifest.json').read_bytes();baseline=json.loads(baseline_raw)
 rows=baseline['sourceSHA256'];need(len(rows)==194,'BASE194')
 base_c0=ROOT/'evidence/nativejournal17/candidates'/ANCESTOR_CANDIDATE_ID;manifest_raw=(base_c0/'candidate.json').read_bytes();manifest=json.loads(manifest_raw)
 need(manifest_raw==enc(manifest)and sha(manifest_raw[:-1])==ANCESTOR_CANDIDATE_ID,'BASE_CANDIDATE_CANONICAL_ID')
 need(manifest['sourceSHA256']==rows,'BASE_SOURCE_AND_CANDIDATE_EQUAL')
 for n,h in manifest['sourceSHA256'].items():need(sha((base_c0/'source'/n).read_bytes())==h,'BASE_CANDIDATE_SOURCE:'+n)
 for n,h in manifest['retainedObjects'].items():need(sha((base_c0/n).read_bytes())==h,'BASE_CANDIDATE_RETAINED:'+n)
 for n,h in rows.items():need(sha((BASE_AREA/'runtime/source'/n).read_bytes())==h,'OLD_SOURCE_UNCHANGED:'+n)
 prior_raw=(BASE_AREA/'runtime/source/aeris_runtime/assets/product-input-closure.json').read_bytes();prior=json.loads(prior_raw)
 need(sha(prior_raw)==baseline['productGraphSHA256'],'BASE_PRODUCT_GRAPH')
 for n,h in prior['pins'].items():need(sha((ROOT/n).read_bytes())==h,'OLD_INPUT_UNCHANGED:'+n)
 for n,h in baseline['helpers'].items():need(sha((ROOT/n).read_bytes())==h,'OLD_HELPER_UNCHANGED:'+n)
 names={str(p.relative_to(STAGE))for p in STAGE.rglob('*')if p.is_file()and'__pycache__'not in p.parts}
 need({'aeris_runtime/'+n for n in names}==set(rows),'FINITE194')
 changed={n for n in names if 'aeris_runtime/'+n not in rows or sha((STAGE/n).read_bytes())!=rows['aeris_runtime/'+n]}
 need(changed<=ALLOWED,'ONLY_DECLARED_EDITS:'+repr(sorted(changed-ALLOWED)))
 need(sha((STAGE/'preview10.py').read_bytes())==rows['aeris_runtime/preview10.py'],'UNCHANGED_LIFECYCLE23_PREVIEW')
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True;sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 from aeris_runtime.integrated_release import compatible_plan
 write(STAGE/'assets/release-plan-h13.json',enc(compatible_plan()))
 derived=derive_profile_spec();write(HERE/'fresh-emulator-spec.json',enc(derived))
 from aeris_runtime.product_inputs import discover
 from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract,metadata_cap_contract
 from aeris_runtime.metadata_budget import observer_envelope
 from aeris_runtime.dependencies import LEAVES
 from aeris_runtime.integrated_release import config,roles
 from aeris_runtime.release_plan_h13 import FUNDED_EXECUTION_ROLES
 from planning.betasimrc02.g3live.prepare import python_source_inputs
 from importlib import import_module
 scope=import_module('planning.betasimrc02.runtime-capsule24.funding_scope');need(FUNDED_EXECUTION_ROLES==scope.funded_roles(),'ONE_SOURCE_FUNDED_SCOPE_CONSISTENCY')
 lifecycle=import_module('planning.betasimrc02.runtime-capsule24.lifecycle')
 need(scope.DIAGNOSTIC_CAP==lifecycle.LIMIT==1164*1024,'EXACT_AUTHORIZED_DIAGNOSTIC_AMENDMENT')
 permission=scope.permission_provenance();need(permission['authorizationRef']=={'path':'delivery/TIP-RUNTIME-CAMPAIGN22.md','sha256':sha((ROOT/'delivery/TIP-RUNTIME-CAMPAIGN22.md').read_bytes())}and permission['oldBytes']==1152*1024 and permission['additionalBytes']==12*1024,'SOURCE_HELD_PERMISSION')
 v=config()
 for row in roles().values():need(not(ROOT/'evidence/betarc01'/row['slot']).exists(),'NEW_UNUSED_SLOT')
 for n in(v['profileHome'],v['metadataRoot']):need(not(ROOT/n).exists(),'NEW_UNUSED_NAMESPACE')
 helpers=[str((HERE/n).relative_to(ROOT))for n in HELPERS]
 entries=[n.replace('planning/betasimrc02/runtime-lifecycle23/','planning/betasimrc02/runtime-capsule24/')for n in prior['entrypoints']]
 seeds=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if'__pycache__'not in p.parts]+helpers;prefix=str(STAGE.relative_to(ROOT))+'/'
 required=[n for n in python_source_inputs(seeds)if not n.startswith(prefix)]
 need(not any(n.startswith('planning/betasimrc02/runtime-lifecycle23/')for n in required),'NO_OLD_ACTIVE_HELPERS')
 policy=json.loads((STAGE/'assets/runtime-boundary.json').read_bytes());reads=[n for n in prior['readInputs']if not n.startswith('planning/betasimrc02/runtime-lifecycle23/')and n not in('delivery/TIP-RUNTIME-CAMPAIGN22.md','delivery/TIP-RUNTIME-LIFECYCLE23.md','docs/ADR-RUNTIME-LIFECYCLE23.md')]
 reads+=required+helpers+list(policy['retainedFailedControlFiles'])+['delivery/TIP-RUNTIME-CAMPAIGN22.md','delivery/TIP-RUNTIME-CAPSULE24.md','docs/ADR-RUNTIME-CAPSULE24.md',str((HERE/'fresh-emulator-spec.json').relative_to(ROOT))]
 graph=discover(entries,list(dict.fromkeys(reads)));need(not set(graph['pins'])&set(policy['auditOnlyInputs']),'OFFLINE_AUDIT_REMAINS_OFFLINE')
 policy['activeRuntimeInputSetSHA256']=sha(enc(sorted(graph['pins'])));write(STAGE/'assets/runtime-boundary.json',enc(policy))
 graph=discover(entries,list(dict.fromkeys(reads)));write(STAGE/'assets/product-input-closure.json',enc(graph))
 pins=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(STAGE),sites=sites(STAGE,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE');write(STAGE/'assets/pipeline-writer-pins.json',enc(pins))
 changed={n for n in names if sha((STAGE/n).read_bytes())!=rows['aeris_runtime/'+n]};need(changed<=ALLOWED,'ONLY_FINAL_DECLARED_EDITS')
 contract=require_closed_contract();cap=metadata_cap_contract();result={'format':'aeris-runtime-capsule24-compatible-source','version':1,'status':'CODE_MOCK_SOURCE_ONLY_NOT_ACTOR_QUALIFICATION','baseSourceArea':'planning/betasimrc02/runtime-lifecycle23','baseSourceHadCandidate':True,'candidateAncestorSHA256':ANCESTOR_CANDIDATE_ID,'baseCandidateManifestSHA256':sha(manifest_raw),'baseCandidateReferencesVerified':len(manifest['sourceSHA256'])+len(manifest['retainedObjects']),'baseSourceFilesVerified':194,'baseSourceManifestSHA256':sha(baseline_raw),'preparationSourceSHA256':sha(Path(__file__).read_bytes()),'addedCodecFiles':0,'addedHelperCodecs':['raw_arena.py','factored_control.py'],'baseInputPinsVerified':len(prior['pins']),'sourceFiles':len(names),'sourceSHA256':{'aeris_runtime/'+n:sha((STAGE/n).read_bytes())for n in sorted(names)},'changedFiles':sorted(changed|GENERATED),'helpers':{n:sha((ROOT/n).read_bytes())for n in helpers},'productPins':len(graph['pins']),'productGraphSHA256':sha(enc(graph)),'sourceContract':contract,'metadataCapContract':cap,'fundedRoles':list(FUNDED_EXECUTION_ROLES),'full21MissionFunded':False,'diagnosticScope':scope.scope_profile(),'diagnosticPermission':permission,'wholeObjectiveAdmission':'SEPARATE_ACTUAL_SOURCE_CUT_REQUIRED_BEFORE_CANDIDATE','reusedASOFReceipt':policy['offlineReceiptRef'],'previewRepairAncestorSHA256':rows['aeris_runtime/preview10.py'],'activePreviewSHA256':sha((STAGE/'preview10.py').read_bytes()),'oldSourceChanged':False,'candidateCreated':False,'AndroidStarted':False,'documentationReferences':{n:sha((ROOT/n).read_bytes())for n in('delivery/TIP-RUNTIME-CAMPAIGN22.md','delivery/TIP-RUNTIME-CAPSULE24.md','docs/ADR-RUNTIME-CAPSULE24.md')}}
 if seal:
  path=HERE/'source-manifest.json';need(not path.exists(),'ONE_EXCLUSIVE_SEAL')
  with path.open('xb')as f:f.write(enc(result));f.flush();os.fsync(f.fileno())
 return result
if __name__=='__main__':
 value=prepare(seal='--seal'in sys.argv);print(json.dumps({k:value[k]for k in('status','sourceFiles','productPins','changedFiles','sourceContract','metadataCapContract','fundedRoles')},sort_keys=True))
