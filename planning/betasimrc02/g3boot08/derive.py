"""Finite BOOT08 successor of the immutable attempted META101 candidate.
Only declared startup/failure-close repairs, identities and bound assets change.
No actors, APK creation, evidence publication or old-byte mutation.
"""
from pathlib import Path
import ast,hashlib,json,os,shutil,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BASE_ID='e5f114f0379935dd4828e94425cd60bf2a4fd8749f6778d67015730272f2b2b2'
BASE_CANDIDATE=ROOT/'evidence/nativejournal17/candidates'/BASE_ID
BASE=BASE_CANDIDATE/'source/aeris_runtime';RECORD=BASE_CANDIDATE/'candidate.json'
RECORD_SHA='cd3559cbca2c2b9d75594eae3b7160a6cef99dcd373de51cbd0a447f670b8ad2'
STAGE=HERE/'runtime/source/aeris_runtime';SPEC='planning/betasimrc02/g3boot08/fresh-emulator-spec.json'
FINAL='evidence/betasim-g3-life/meta10107/final-verification01.json'
FINAL_SHA='f828fa5d8feff50d7d755a4242e200acd3b3d4ae60f3a1c02b6d42659b846ffd'
DIAG_AUTH='evidence/betasim-g3-life/boot08/diagnostic1152-authorization01.json'
DIAG_AUTH_SHA='7f14da2e66e0d81c707f11c57f96a62af0d5ce2c11ef2d297a00c9fe9969098a'
CORE={'inventory.py','product_runtime.py','diagnostic_job.py','owned_output.py'}
GENERATED={'assets/release-plan-h13.json','assets/product-input-closure.json','assets/pipeline-writer-pins.json'}
CHANGED=CORE|GENERATED|{'assets/integrated-release.json','integrated_release.py'}
INACTIVE={'planning/betasimrc02/g3meta101/'+n for n in('root.py','fresh.py','profile.py','fresh-emulator-spec.json','reader_contract.py','admission.py','history.py','lifecycle.py','bootstrap/admission.py','bootstrap/avd_gate.py','bootstrap/guarded_transport.py')}
def need(ok,name):
 if not ok:raise ValueError('BOOT08_DERIVE_'+name)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def publish(path,raw,*,prepared=False):
 need(shutil.disk_usage(ROOT).free-len(raw)>=10*2**30+64*2**20,'ORIGINAL_DISK_FLOOR')
 need(not any(p.is_symlink()for p in[path,*path.parents]),'OUTPUT_NO_ALIAS');path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists():
  need(path.is_file()and path.stat().st_nlink==1,'OUTPUT_REGULAR')
  if path.read_bytes()==raw:return
  need(prepared or(REPAIR and path==HERE/'derivation01.json'),'PREPARATION_DRIFT:'+str(path))
  # Only explicitly staged unsealed generated bootstrap assets can be finalized.
  need((path.is_relative_to(STAGE)and str(path.relative_to(STAGE))in GENERATED)or(REPAIR and path==HERE/'derivation01.json'),'PREPARED_GENERATED_ASSET_ONLY')
 with path.open('wb'if path.exists()else'xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
REPAIR=False
DIAG_REPAIR=False
FIELD_REPAIR=False
PREVIOUS_DERIVATION_SHA=None
def generate():
 need(REPAIR or not(HERE/'derivation01.json').exists(),'DERIVATION_FINALIZED_NO_AUTOMATIC_RETRY')
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
 need(sha(RECORD.read_bytes())==RECORD_SHA and sha((ROOT/FINAL).read_bytes())==FINAL_SHA,'IMMUTABLE_BASE_AND_FAILURE_RECORD')
 need(sha((ROOT/DIAG_AUTH).read_bytes())==DIAG_AUTH_SHA,'SOURCE_HELD_DIAGNOSTIC1152_AUTH')
 m=json.loads(RECORD.read_bytes());mapping=m['sourceSHA256'];need(len(mapping)==182,'BASE182');base={}
 for name,h in mapping.items():
  need(name.startswith('aeris_runtime/')and '..'not in Path(name).parts,'BASE_RELATIVE')
  rel=str(Path(*Path(name).parts[1:]));path=BASE/rel;need(path.is_file()and not any(q.is_symlink()for q in[path,*path.parents]),'BASE_REGULAR')
  raw=path.read_bytes();need(sha(raw)==h,'BASE_SHA:'+name);base[rel]=raw
 for name,raw in base.items():
  path=STAGE/name
  if name in CORE:need(path.is_file()and path.stat().st_nlink==1,'FINITE_EXPLICIT_CORE_OVERLAY');ast.parse(path.read_bytes());continue
  if name in GENERATED or name=='assets/integrated-release.json':continue
  if name=='integrated_release.py':raw=raw.replace(b'release-g3-meta101',b'release-g3-boot08').replace(b'betasim-g3-meta101',b'betasim-g3-boot08')
  publish(path,raw)
 value=json.loads((STAGE/'assets/integrated-release.json').read_bytes())
 need(value['metadataRoot']=='evidence/betarc01/release-g3-boot08'and value['profileHome']=='.local/betaintegrated01/betasim-g3-boot08'and value['profileSpec']==SPEC,'NEW_NAMESPACE')
 need(value['metadataCapBytes']==101*2**20 and value['artifactCapBytes']==40*2**20 and len(value['steps'])==21,'GUARDS_CAPS')
 for row in value['steps']:need(not(ROOT/'evidence/betarc01'/row['slot']).exists(),'NEW_UNUSED_SLOT')
 need(not(ROOT/value['profileHome']).exists(),'NEW_UNUSED_PROFILE')
 sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 from aeris_runtime.integrated_release import compatible_plan
 publish(STAGE/'assets/release-plan-h13.json',enc(compatible_plan()),prepared=True)
 from aeris_runtime.product_inputs import discover
 from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract,metadata_cap_contract
 from aeris_runtime.metadata_budget import observer_envelope
 from aeris_runtime.dependencies import LEAVES
 from planning.betasimrc02.g3live.prepare import python_source_inputs
 prior=json.loads(base['assets/product-input-closure.json']);superseded={'planning/betasimrc02/g3meta101/root.py','planning/betasimrc02/g3meta101/fresh.py'}
 entries=[n for n in prior['entrypoints']if n not in superseded]+['planning/betasimrc02/g3boot08/root.py','planning/betasimrc02/g3boot08/fresh.py'];need(len(entries)==8,'FINITE8_ENTRIES')
 reads=[n for n in prior['readInputs']if n not in INACTIVE]+[SPEC,'planning/betasimrc02/g3boot08/reader_contract.py']
 seeds=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if '__pycache__'not in p.parts]+[n for n in entries if n.endswith('.py')]+['planning/betasimrc02/runtime/archive.py','planning/betasimrc02/g3live/owner.py','planning/betasimrc02/g3live/reboot_owner.py','planning/betasimrc02/g3live/scenario.py','planning/nativejournal17/runtime/scenario-native-only17.py']
 prefix=str(STAGE.relative_to(ROOT))+'/'
 required=[n for n in python_source_inputs(seeds)if not n.startswith(prefix)];need(not(INACTIVE&set(required)),'INACTIVE_RUNTIME_IMPORT')
 reads+=required+[FINAL,DIAG_AUTH,str(RECORD.relative_to(ROOT)),'planning/betasimrc02/g3boot08/history.py','planning/betasimrc02/g3boot08/lifecycle.py'];graph=discover(entries,list(dict.fromkeys(reads)))
 for name in required:need(graph['pins'].get(name)==sha((ROOT/name).read_bytes()),'IMPORT_HELD:'+name)
 publish(STAGE/'assets/product-input-closure.json',enc(graph),prepared=True)
 pins=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(STAGE),sites=sites(STAGE,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE')
 publish(STAGE/'assets/pipeline-writer-pins.json',enc(pins),prepared=True);proof=require_closed_contract();cap=metadata_cap_contract()
 actual={str(Path('aeris_runtime')/p.relative_to(STAGE)):sha(p.read_bytes())for p in STAGE.rglob('*')if p.is_file()and '__pycache__'not in p.parts}
 need(set(actual)==set(mapping),'FINITE182_OUTPUT');changed={str(Path(*Path(n).parts[1:]))for n,h in actual.items()if h!=mapping[n]};need(changed==CHANGED,'DECLARED_CORE_NAMESPACE_ASSETS_ONLY:'+str(changed))
 for name,raw in base.items():need((BASE/name).read_bytes()==raw,'IMMUTABLE_BASE_UNCHANGED')
 return {'format':'aeris-boot08-isolated-finite-derivation','version':1,'baseCandidateSHA256':BASE_ID,'baseManifestSHA256':RECORD_SHA,'baseSourceSHA256':mapping,'sourceFiles':182,'sourceSHA256':actual,'changedFiles':sorted(changed),'productSourceSHA256':graph['pins'],'readInputs':len(graph['readInputs']),'sourceContract':proof,'metadataCapContract':cap,'campaign':value,'failurePreservationRef':{'path':FINAL,'sha256':FINAL_SHA},'diagnosticEnvelopeStillBytes':1152*1024,'diagnosticEnvelopeAuthorization':{'path':DIAG_AUTH,'sha256':DIAG_AUTH_SHA},'newDiagnosticRootQuotaBytes':0,'authorizedDiagnosticEnvelopeIncreaseBytes':128*1024,'candidateCreated':False,'AndroidStarted':False,'SITLStarted':False,'presealCorrection':None if not REPAIR else{'round':2 if DIAG_REPAIR else 1,'reason':'USER_AUTHORIZED_DIAGNOSTIC1152_ONLY'if DIAG_REPAIR else'NEW_PROFILE_INDEX_DIGEST_REGENERATION_ONLY','previousDerivationSHA256':PREVIOUS_DERIVATION_SHA,'oldRecord':'planning/betasimrc02/g3boot08/derivation-envelope-preimage01.json'if FIELD_REPAIR else'planning/betasimrc02/g3boot08/derivation-preseal02.json'if DIAG_REPAIR else'planning/betasimrc02/g3boot08/derivation-preseal01.json'}}
if __name__=='__main__':
 need(sys.argv[1:]in([],['--repair-index'],['--amend-diagnostic1152'],['--finalize-envelope-fields']),'NO_ARGUMENTS')
 if sys.argv[1:]:
  REPAIR=True;FIELD_REPAIR=sys.argv[1:]==['--finalize-envelope-fields'];DIAG_REPAIR=FIELD_REPAIR or sys.argv[1:]==['--amend-diagnostic1152']
  old=(HERE/'derivation01.json').read_bytes();prior=json.loads(old);PREVIOUS_DERIVATION_SHA=sha(old)
  for name,h in prior['sourceSHA256'].items():need(sha((STAGE.parent/name).read_bytes())==h,'REPAIR_ALL182_PREIMAGE')
  publish(HERE/('derivation-envelope-preimage01.json'if FIELD_REPAIR else'derivation-preseal02.json'if DIAG_REPAIR else'derivation-preseal01.json'),old)
  if not DIAG_REPAIR:
   sys.path[:0]=[str(ROOT),str(STAGE.parent)]
   from planning.betasimrc02.g3boot08.bootstrap.avd_gate import expected_index
   spec_path=ROOT/SPEC;value=json.loads(spec_path.read_bytes())
   need(value['prerequisites']['avdIndex']['sha256']=='ede344e2460fcfc95b834eba4d2ea695c75ddade0dfd4b51e29323413ca64700','ORIGINAL_INDEX_PREIMAGE')
   value['prerequisites']['avdIndex']['sha256']=sha(expected_index(ROOT));spec_path.write_bytes(enc(value))
 result=generate();publish(HERE/'derivation01.json',enc(result));print(json.dumps({k:result[k]for k in('sourceFiles','changedFiles','readInputs','sourceContract','metadataCapContract')}))
