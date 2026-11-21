"""Finite source derivation for a genuinely new reader-qualified campaign.
No old source, slot, candidate, profile, ledger or ENDURE mutation; no actors.
"""
from pathlib import Path
import datetime,hashlib,json,os,shutil,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BASE=ROOT/'planning/betasimrc02/g3gate/runtime/source/aeris_runtime'
STAGE=HERE/'runtime/source/aeris_runtime'
BASE_RECORD=ROOT/'planning/betasimrc02/g3gate/derivation02.json'
SPEC='planning/betasimrc02/g3reader/fresh-emulator-spec.json'
INACTIVE_READERS={
 'planning/betasimrc02/g3gate/root.py','planning/betasimrc02/g3gate/fresh.py',
 'planning/betasimrc02/g3live/admission.py','planning/betasimrc02/g3live/profile.py',
 'planning/betasimrc02/g3live/fresh-emulator-spec.json',
 'planning/betasimrc02/g3live/fresh/admission.py','planning/betasimrc02/g3live/fresh/avd_gate.py',
 'planning/betasimrc02/g3live/fresh/guarded_transport.py','planning/betasimrc02/g3live/fixtures.py',
 'planning/betasimrc02/g3live/native/fixtures.py','planning/betasimrc02/g3live/native/build_helper.py',
 'planning/betasimrc02/g3live/prepare.py','planning/betasimrc02/g3live/protect.py',
 'planning/betasimrc02/g3live/root.py','planning/betasimrc02/g3live/verify.py',
 'planning/betasimrc02/g3live/test_support/clock_original_fixture.py',
 'planning/betasimrc02/g3live/test_support/full_capture_fixture.py',
 'planning/betasimrc02/g3live/test_support/transport_fixture.py'}
CHANGED={'aeris_runtime/inventory.py','aeris_runtime/integrated_release.py',
 'aeris_runtime/product_runtime.py','aeris_runtime/assets/integrated-release.json',
 'aeris_runtime/assets/release-plan-h13.json','aeris_runtime/assets/product-input-closure.json',
 'aeris_runtime/assets/pipeline-writer-pins.json'}
def need(ok,name):
 if not ok:raise ValueError('READER_DERIVE_'+name)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def replace(raw,a,b):
 need(raw.count(a)==1,'EXACT_PATCH_PREIMAGE:'+a.decode()[:80]);return raw.replace(a,b,1)
def publish(p,raw):
 need(shutil.disk_usage(ROOT).free-len(raw)>=10*2**30+64*2**20,'DISK_FLOOR')
 need(not any(q.is_symlink()for q in[p,*p.parents]),'OUTPUT_ALIAS');p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():need(p.is_file()and p.stat().st_nlink==1 and p.read_bytes()==raw,'EXISTING_STAGE_DRIFT');return
 with p.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def new_release(old):
 v=json.loads(json.dumps(old));v['metadataRoot']='evidence/betarc01/release-g3-reader';v['profileHome']='.local/betaintegrated01/betasim-g3-reader';v['profileSpec']=SPEC
 for row in v['steps']:
  row['slot']=('m27'+row['slot'][3:])if row['slot'].startswith('m26')else('g6'+row['slot'][2:])
  row['run']='beta-rc01-rdr-'+row['id']
 need(len({x['slot']for x in v['steps']})==21,'NEW21_UNIQUE_SLOTS')
 for row in v['steps']:need(not(ROOT/'evidence/betarc01'/row['slot']).exists(),'NEW_SLOT_OCCUPIED:'+row['slot'])
 need(not(ROOT/v['profileHome']).exists(),'NEW_PROFILE_OCCUPIED')
 return v

def transformed(name,raw):
 if name=='aeris_runtime/integrated_release.py':
  raw=replace(raw,b"v['metadataRoot']=='evidence/betarc01/release-g3-live'",b"v['metadataRoot']=='evidence/betarc01/release-g3-reader'")
  raw=replace(raw,b"v['profileHome']=='.local/betaintegrated01/betasim-g3-live'",b"v['profileHome']=='.local/betaintegrated01/betasim-g3-reader'")
 elif name=='aeris_runtime/product_runtime.py':
  raw=replace(raw,b'from planning.betasimrc02.g3live.fresh.guarded_transport import start_guardian',b'from planning.betasimrc02.g3reader.bootstrap.guarded_transport import start_guardian')
 elif name=='aeris_runtime/inventory.py':
  # Failed m2601 is an explicit current prelude, NOT a historical discount.
  raw=replace(raw,b"'release-rc02','release-g3-live')",b"'release-rc02','release-g3-live','release-g3-reader','m2601')")
  old=b"  for root in(self.evidence,*retained_roots,self.planning,*preludes,*gate_roots):\n"
  new=(b"  reader_metadata=repository()/'evidence/betasim-g3-reader'\n"
       b"  if reader_metadata.exists()or reader_metadata.is_symlink():\n"
       b"   if any(q.is_symlink()for q in[reader_metadata,*reader_metadata.parents])or not reader_metadata.is_dir():raise ValueError('READER_METADATA_ROOT_TYPE')\n"
       b"   gate_roots=(*gate_roots,reader_metadata)\n"+old)
  raw=replace(raw,old,new)
 return raw

def generate():
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
 value=json.loads(BASE_RECORD.read_bytes());mapping=value['sourceSHA256'];need(len(mapping)==182,'BASE182')
 base={}
 for name,h in mapping.items():
  need(name.startswith('aeris_runtime/')and'..'not in Path(name).parts,'BASE_RELATIVE')
  p=BASE/Path(*Path(name).parts[1:]);need(not any(q.is_symlink()for q in[p,*p.parents])and p.is_file(),'BASE_REGULAR')
  b=p.read_bytes();need(sha(b)==h,'BASE_SHA:'+name);base[name]=b
 generated={'aeris_runtime/assets/integrated-release.json','aeris_runtime/assets/release-plan-h13.json',
  'aeris_runtime/assets/product-input-closure.json','aeris_runtime/assets/pipeline-writer-pins.json'}
 release=new_release(json.loads(base['aeris_runtime/assets/integrated-release.json']))
 for name,b in base.items():
  if name not in generated:publish(STAGE/Path(*Path(name).parts[1:]),transformed(name,b))
 publish(STAGE/'assets/integrated-release.json',enc(release))
 sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 from aeris_runtime.integrated_release import compatible_plan,config
 publish(STAGE/'assets/release-plan-h13.json',enc(compatible_plan()))
 from aeris_runtime.product_inputs import discover
 from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract
 from aeris_runtime.metadata_budget import observer_envelope
 from aeris_runtime.dependencies import LEAVES
 from planning.betasimrc02.g3live.prepare import python_source_inputs
 old=json.loads(base['aeris_runtime/assets/product-input-closure.json'])
 superseded={'planning/betasimrc02/g3gate/root.py','planning/betasimrc02/g3gate/fresh.py'}
 entries=[n for n in old['entrypoints']if n not in superseded]+['planning/betasimrc02/g3reader/root.py','planning/betasimrc02/g3reader/fresh.py']
 need(len(entries)==8,'ENTRY_BOUND8')
 reads=[n for n in old['readInputs']if n not in superseded]+[SPEC,'planning/betasimrc02/g3reader/root.py','planning/betasimrc02/g3reader/fresh.py','planning/betasimrc02/g3reader/reader_contract.py']
 seeds=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if'__pycache__'not in p.parts]+[n for n in entries if n.endswith('.py')]+['planning/betasimrc02/runtime/archive.py','planning/betasimrc02/g3live/owner.py','planning/betasimrc02/g3live/reboot_owner.py','planning/betasimrc02/g3live/scenario.py','planning/nativejournal17/runtime/scenario-native-only17.py']
 prefix=str(STAGE.relative_to(ROOT))+'/'
 required=[n for n in python_source_inputs(seeds)if not n.startswith(prefix)]
 need(not(INACTIVE_READERS&set(required)),'INACTIVE_LIST_HAS_ACTUAL_PYTHON_IMPORT')
 removed=sorted(set(reads)&INACTIVE_READERS)
 reads=[n for n in reads if n not in INACTIVE_READERS]
 reads+=required+['evidence/betasim-g3-gate/failure-readback01.json'];graph=discover(entries,list(dict.fromkeys(reads)))
 for name in required:need(graph['pins'].get(name)==sha((ROOT/name).read_bytes()),'UNHELD_PYTHON:'+name)
 publish(STAGE/'assets/product-input-closure.json',enc(graph))
 pins=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(STAGE),
  sites=sites(STAGE,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',
  owners=owners(),envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},
  productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE')
 publish(STAGE/'assets/pipeline-writer-pins.json',enc(pins));proof=require_closed_contract()
 actual={str(Path('aeris_runtime')/p.relative_to(STAGE)):sha(p.read_bytes())for p in sorted(STAGE.rglob('*'))if p.is_file()and'__pycache__'not in p.parts}
 need(set(actual)==set(mapping),'FINITE_OUTPUT_SET');changed={n for n in actual if actual[n]!=mapping[n]};need(changed==CHANGED,'EXACT_SEVEN_DERIVATIONS')
 for name,b in base.items():need((BASE/Path(*Path(name).parts[1:])).read_bytes()==b,'BASE_CHANGED')
 # Bind actual failed-slot originals, never adopt/reset their state.
 prior=json.loads((ROOT/'evidence/betasim-g3-gate/failure-readback01.json').read_bytes())
 for name,row in prior['slotFiles'].items():need(sha((ROOT/name).read_bytes())==row['sha256'],'FAILED_SLOT_DRIFT:'+name)
 return {'format':'aeris-g3reader-finite-campaign-derivation','version':1,'sourceSHA256':actual,
  'baseSourceSHA256':mapping,'baseRecordSHA256':sha(BASE_RECORD.read_bytes()),'productSourceSHA256':graph['pins'],
  'sourceContract':proof,'changedFiles':sorted(changed),'sourceFiles':len(actual),'entrypoints':entries,
  'readInputs':len(graph['readInputs']),'campaign':release,'inactiveFormerReadersRemoved':removed,'inactiveRemovalReason':'EXPLICIT_REPLACED_ENTRY_OR_PREPARATION_TEST_SOURCE_NOT_IN_ACTUAL_IMPORT_OR_DECLARED_DYNAMIC_DRIVER_CLOSURE','actualPythonImportClosure':required,'failedSlotPreservationRef':'evidence/betasim-g3-gate/failure-readback01.json',
  'failedSlotPreservationSHA256':sha((ROOT/'evidence/betasim-g3-gate/failure-readback01.json').read_bytes()),
  'nativeBuildReceiptSHA256':sha((ROOT/'evidence/betaandroid01/fresh-native-build01.json').read_bytes()),
  'packagingPreparationAllocatedBytes':sum(p.stat().st_blocks*512 for p in STAGE.rglob('*')if p.is_file()),
  'preparationAccounting':'FINITE_PACKAGING_SOURCE_ALREADY_IN_ACTUAL_FREE_NO_QUOTA_CREDIT',
  'guardsChanged':False,'baseSourceChanged':False,'oldSlotChanged':False,'candidateCreated':False,'AndroidStarted':False,'SITLStarted':False}
if __name__=='__main__':
 result=generate();publish(HERE/'derivation01.json',enc(result));print(json.dumps({'sourceFiles':result['sourceFiles'],'changedFiles':result['changedFiles'],'sourceContract':result['sourceContract'],'readInputs':result['readInputs']}))
