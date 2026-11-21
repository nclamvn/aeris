"""Exact isolated successor: authorized host metadata101MiB plus identities.
No old source, history, quota other than central metadata, or actor is changed.
"""
from pathlib import Path
import hashlib,json,os,shutil,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BASE_ROOT=ROOT/'planning/betasimrc02/g3drain';BASE=BASE_ROOT/'runtime/source/aeris_runtime'
RECORD=BASE_ROOT/'derivation01.json';STAGE=HERE/'runtime/source/aeris_runtime'
SPEC='planning/betasimrc02/g3meta101/fresh-emulator-spec.json'
AUTH='evidence/betasim-g3-life/meta10107/metadata101-authorization01.json'
AUTH_SHA='e6bd43e9559cb223636e83c03cb2ac149e52be175c05d9a37ccb6b2bc4a9ee8b'
FAILED='evidence/betasim-g3-life/drain06/retained-slots01.json'
SEAL='evidence/betasim-g3-life/closed-diagnostics01.json'
GENERATED={'assets/integrated-release.json','assets/release-plan-h13.json','assets/product-input-closure.json','assets/pipeline-writer-pins.json'}
CHANGED={'metadata_budget.py','pipeline_contract.py','integrated_release.py','product_runtime.py','lifecycle.py','assets/resource-policy.json'}|GENERATED
INACTIVE={'planning/betasimrc02/g3drain/'+n for n in ('root.py','fresh.py','profile.py','fresh-emulator-spec.json','reader_contract.py','admission.py','history.py','lifecycle.py','bootstrap/admission.py','bootstrap/avd_gate.py','bootstrap/guarded_transport.py')}
def need(ok,name):
 if not ok:raise ValueError('META101_DERIVE_'+name)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def replace(raw,a,b):
 need(raw.count(a)==1,'EXACT_PREIMAGE:'+a.decode()[:70]);return raw.replace(a,b,1)
REFRESH_PREIMAGES={}
def publish(p,raw):
 need(shutil.disk_usage(ROOT).free-len(raw)>=10*2**30+64*2**20,'ORIGINAL_DISK_FLOOR')
 need(not any(x.is_symlink()for x in[p,*p.parents]),'NO_OUTPUT_ALIAS');p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():
  need(p.is_file()and p.stat().st_nlink==1,'PREPARATION_REGULAR:'+str(p))
  old=p.read_bytes()
  if old==raw:return
  need(REFRESH_PREIMAGES.get(str(p))==sha(old),'PREPARATION_DRIFT:'+str(p))
  with p.open('wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
  return
 with p.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def transformed(name,raw):
 if name=='metadata_budget.py':return replace(raw,b'CAP=100*MIB',b'CAP=101*MIB')
 if name=='pipeline_contract.py':return replace(raw,b'cap!=100*2**20',b'cap!=101*2**20')
 if name=='integrated_release.py':
  raw=replace(raw,b"release-g3-drain'and v['profileHome']=='.local/betaintegrated01/betasim-g3-drain'",b"release-g3-meta101'and v['profileHome']=='.local/betaintegrated01/betasim-g3-meta101'")
  return replace(raw,b"v['metadataCapBytes']==100*2**20",b"v['metadataCapBytes']==101*2**20")
 if name=='product_runtime.py':
  raw=replace(raw,b'from planning.betasimrc02.g3drain.bootstrap.guarded_transport import start_guardian',b'from planning.betasimrc02.g3meta101.bootstrap.guarded_transport import start_guardian')
  return replace(raw,b'from planning.betasimrc02.g3drain.lifecycle import EVIDENCE,write_new',b'from planning.betasimrc02.g3meta101.lifecycle import EVIDENCE,write_new')
 if name=='lifecycle.py':return replace(raw,b'GLOBAL_HOST_METADATA100MiB_PROOF_ADMISSION',b'GLOBAL_HOST_METADATA101MiB_PROOF_ADMISSION')
 if name=='assets/resource-policy.json':
  v=json.loads(raw);delta=2**20
  need(v['campaign']['globalMetadataCapBytes']==100*2**20,'BASE_METADATA100')
  v['campaign']['globalMetadataCapBytes']+=delta;v['campaign']['taskHardPeakBytes']+=delta
  for case in v['cases'].values():
   b=case['budget'];need(b['categories']['globalMetadata']==100*2**20,'BASE_CASE_METADATA100')
   b['categories']['globalMetadata']+=delta;b['taskHardPeakBytes']+=delta;b['requiredFreeBytes']+=delta
  v['metadata101Amendment']={'authorizationPath':AUTH,'authorizationSHA256':AUTH_SHA,'oldMetadataCapBytes':100*2**20,'metadataCapBytes':101*2**20,'allOtherGuardsUnchanged':True,'newDiagnosticQuotaBytes':0,'allRetainedPoolsAndEvidenceCounted':True}
  return enc(v)
 return raw
def release(raw):
 v=json.loads(raw);need(v['metadataCapBytes']==100*2**20,'BASE_RELEASE_CAP100');v['metadataCapBytes']=101*2**20
 v.update(metadataRoot='evidence/betarc01/release-g3-meta101',profileHome='.local/betaintegrated01/betasim-g3-meta101',profileSpec=SPEC)
 for row in v['steps']:
  old=row['slot'];need(old.startswith(('m31','r7')),'BASE_ROLE_NAMESPACE')
  row['slot']=('m32'+old[3:])if old.startswith('m31')else('r8'+old[2:]);row['run']='beta-rc01-meta101-'+row['id']
  need(not(ROOT/'evidence/betarc01'/row['slot']).exists(),'NEW_SLOT_OCCUPIED')
 need(len(v['steps'])==21 and len({s['slot']for s in v['steps']})==21,'EXACT21')
 need(not(ROOT/v['profileHome']).exists(),'NEW_PROFILE_OCCUPIED');return v
def generate():
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
 need(sha((ROOT/AUTH).read_bytes())==AUTH_SHA,'SOURCE_HELD_AUTHORIZATION')
 record=json.loads(RECORD.read_bytes());mapping=record['sourceSHA256'];need(len(mapping)==182,'BASE182');base={}
 for name,h in mapping.items():
  need(name.startswith('aeris_runtime/')and '..'not in Path(name).parts,'BASE_RELATIVE')
  p=BASE/Path(*Path(name).parts[1:]);need(p.is_file()and not any(x.is_symlink()for x in[p,*p.parents]),'BASE_REGULAR')
  raw=p.read_bytes();need(sha(raw)==h,'SEALED_BASE_SHA:'+name);relative=str(Path(*Path(name).parts[1:]));base[relative]=raw
 for name,raw in base.items():
  if name not in GENERATED:publish(STAGE/name,transformed(name,raw))
 value=release(base['assets/integrated-release.json']);publish(STAGE/'assets/integrated-release.json',enc(value))
 sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 from aeris_runtime.integrated_release import compatible_plan
 publish(STAGE/'assets/release-plan-h13.json',enc(compatible_plan()))
 from aeris_runtime.product_inputs import discover
 from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract,metadata_cap_contract
 from aeris_runtime.metadata_budget import observer_envelope
 from aeris_runtime.dependencies import LEAVES
 from planning.betasimrc02.g3live.prepare import python_source_inputs
 prior=json.loads(base['assets/product-input-closure.json']);superseded={'planning/betasimrc02/g3drain/root.py','planning/betasimrc02/g3drain/fresh.py'}
 entries=[n for n in prior['entrypoints']if n not in superseded]+['planning/betasimrc02/g3meta101/root.py','planning/betasimrc02/g3meta101/fresh.py'];need(len(entries)==8,'ENTRY_BOUND8')
 reads=[n for n in prior['readInputs']if n not in INACTIVE]+[SPEC,'planning/betasimrc02/g3meta101/reader_contract.py']
 seeds=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if '__pycache__'not in p.parts]+[n for n in entries if n.endswith('.py')]+['planning/betasimrc02/runtime/archive.py','planning/betasimrc02/g3live/owner.py','planning/betasimrc02/g3live/reboot_owner.py','planning/betasimrc02/g3live/scenario.py','planning/nativejournal17/runtime/scenario-native-only17.py']
 prefix=str(STAGE.relative_to(ROOT))+'/'
 required=[n for n in python_source_inputs(seeds)if not n.startswith(prefix)];need(not(INACTIVE&set(required)),'INACTIVE_RUNTIME_IMPORT')
 reads+=required+[AUTH,FAILED,SEAL,'planning/betasimrc02/g3meta101/history.py','planning/betasimrc02/g3meta101/lifecycle.py'];graph=discover(entries,list(dict.fromkeys(reads)))
 for name in required:need(graph['pins'].get(name)==sha((ROOT/name).read_bytes()),'IMPORT_HELD:'+name)
 publish(STAGE/'assets/product-input-closure.json',enc(graph))
 pins=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(STAGE),sites=sites(STAGE,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE')
 publish(STAGE/'assets/pipeline-writer-pins.json',enc(pins));proof=require_closed_contract();cap=metadata_cap_contract()
 actual={str(Path('aeris_runtime')/p.relative_to(STAGE)):sha(p.read_bytes())for p in STAGE.rglob('*')if p.is_file()and '__pycache__'not in p.parts}
 need(set(actual)==set(mapping),'FINITE182_OUTPUT');changed={str(Path(*Path(n).parts[1:]))for n,h in actual.items()if h!=mapping[n]};need(changed==CHANGED,'ONLY_CAP_NAMESPACE_AND_BOUND_ASSETS')
 for name,raw in base.items():need((BASE/name).read_bytes()==raw,'BASE_UNCHANGED')
 return {'format':'aeris-meta101-isolated-finite-derivation','version':1,'sourceFiles':182,'baseDerivation':str(RECORD.relative_to(ROOT)),'baseDerivationSHA256':sha(RECORD.read_bytes()),'sourceSHA256':actual,'baseSourceSHA256':mapping,'changedFiles':sorted(changed),'productSourceSHA256':graph['pins'],'readInputs':len(graph['readInputs']),'sourceContract':proof,'metadataCapContract':cap,'campaign':value,'metadataAuthorizationSHA256':AUTH_SHA,'onlyAuthorizedNumericCapChange':{'fromBytes':100*2**20,'toBytes':101*2**20},'diagnosticEnvelopeStillBytes':2**20,'newDiagnosticQuotaBytes':0,'candidateCreated':False,'AndroidStarted':False,'SITLStarted':False}
if __name__=='__main__':
 sys.path.insert(0,str(ROOT))
 need(sys.argv[1:]in([],["--refresh-storage"]),'NO_OTHER_ARGUMENTS')
 if sys.argv[1:]:
  old=(HERE/'derivation01.json').read_bytes();record=json.loads(old)
  for name,h in record['sourceSHA256'].items():
   path=STAGE.parent/name;need(sha(path.read_bytes())==h,'REFRESH_OLD_EXACT:'+name)
  allowed=['assets/product-input-closure.json','assets/pipeline-writer-pins.json']
  REFRESH_PREIMAGES.update({str(STAGE/n):sha((STAGE/n).read_bytes())for n in allowed});REFRESH_PREIMAGES[str(HERE/'derivation01.json')]=sha(old)
  from planning.betasimrc02.g3meta101.lifecycle import EVIDENCE,write_new
  receipt={'format':'aeris-meta101-preseal-storage-amendment','version':1,'oldDerivationSHA256':sha(old),'oldGeneratedSHA256':{n:sha((STAGE/n).read_bytes())for n in allowed},'historySourceSHA256':sha((HERE/'history.py').read_bytes()),'scope':'LOSSLESS_ADMIN_STORAGE_ONLY_NO_GUARD_OR_ACTOR_CHANGE','oldDRAINUnchanged':True,'correctionRound':1}
  write_new(EVIDENCE/'storage-preimage01.json',enc(receipt))
 result=generate();publish(HERE/'derivation01.json',enc(result));print(json.dumps({'sourceFiles':result['sourceFiles'],'changedFiles':result['changedFiles'],'readInputs':result['readInputs'],'sourceContract':result['sourceContract'],'metadataCapContract':result['metadataCapContract']}))
