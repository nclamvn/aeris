"""Finite 182-file source assembler; never publishes a candidate or starts actors.

Reviewed caller/core overlays are explicit source files, fingerprinted before
the generated input graph and writer closure are derived. The immutable base,
all previous slots and original provenance remain unchanged.
"""
from pathlib import Path
import hashlib,json,os,shutil,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
BASE_DIR=ROOT/'evidence/nativejournal17/candidates/730bef54185cae767769f4fc02980547224ac4f706f85261e9623e9be77ce177'
BASE=BASE_DIR/'source/aeris_runtime';STAGE=HERE/'runtime/source/aeris_runtime'
SPEC='planning/betasimrc02/g3drain/fresh-emulator-spec.json'
FAILED='evidence/betasim-g3-life/drain06/retained-slots01.json'
SEAL='evidence/betasim-g3-life/closed-diagnostics01.json'
AUTH='evidence/betasim-g3-reader/merge04/artifact40-authorization01.json'
OVERLAY_RECORD=HERE/'overlay-inputs01.json'
REFRESH_PREIMAGES={}
GENERATED={'aeris_runtime/assets/integrated-release.json','aeris_runtime/assets/release-plan-h13.json','aeris_runtime/assets/product-input-closure.json','aeris_runtime/assets/pipeline-writer-pins.json'}
ALLOWED_OVERLAYS={f'aeris_runtime/{name}.py'for name in('ack_observer','android','darwin_disk11','emulator','g3_lifecycle','g3_reboot','guest_sync_h4','host_health','integrated_release','inventory','io_broker','ipc_trace10','lifecycle','metadata_budget','metadata_campaign','monitor','native','once_store','power_worker','product_runtime','product_trace15','product_writer','sdk_shutdown05')}
INACTIVE={'planning/betasimrc02/g3life/'+name for name in('root.py','fresh.py','reader_contract.py','profile.py','admission.py','fresh-emulator-spec.json','bootstrap/admission.py','bootstrap/avd_gate.py','bootstrap/guarded_transport.py','history.py','lifecycle.py')}
def need(v,n):
 if not v:raise ValueError('DRAIN_DERIVE_'+n)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def publish(path,raw,*,preimage=None):
 need(shutil.disk_usage(ROOT).free-len(raw)>=10*2**30+64*2**20,'ORIGINAL_DISK_FLOOR')
 need(not any(p.is_symlink()for p in[path,*path.parents]),'OUTPUT_NO_ALIAS');path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists():
  need(path.is_file()and path.stat().st_nlink==1,'EXISTING_PREPARATION_REGULAR')
  actual=path.read_bytes()
  if actual==raw:return
  need((preimage is not None and actual==preimage and path.parent==STAGE/'assets')or REFRESH_PREIMAGES.get(str(path))==actual,'EXISTING_PREPARATION_DRIFT:'+str(path))
  fd=os.open(path,os.O_WRONLY|os.O_TRUNC|os.O_NOFOLLOW)
  with os.fdopen(fd,'wb')as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
 else:
  with path.open('xb')as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
 fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def base_inputs():
 manifest=json.loads((BASE_DIR/'candidate.json').read_bytes());mapping=manifest['sourceSHA256'];need(len(mapping)==182,'BASE_EXACT182')
 rows={}
 for name,h in mapping.items():
  need(name.startswith('aeris_runtime/')and '..'not in Path(name).parts,'BASE_RELATIVE')
  p=BASE/Path(*Path(name).parts[1:]);need(p.is_file()and not any(x.is_symlink()for x in[p,*p.parents]),'BASE_REGULAR')
  raw=p.read_bytes();need(sha(raw)==h,'IMMUTABLE_BASE_SHA:'+name);rows[name]=raw
 return manifest,rows
def release(base):
 v=json.loads(base);v['metadataRoot']='evidence/betarc01/release-g3-drain';v['profileHome']='.local/betaintegrated01/betasim-g3-drain';v['profileSpec']=SPEC
 for row in v['steps']:
  old=row['slot'];need(old.startswith(('m30','g9')),'BASE_SLOT_NAMESPACE')
  row['slot']=('m31'+old[3:])if old.startswith('m30')else('r7'+old[2:]);row['run']='beta-rc01-drain-'+row['id']
  need(not(ROOT/'evidence/betarc01'/row['slot']).exists(),'NEW_SLOT_OCCUPIED:'+row['slot'])
 need(len(v['steps'])==21 and len({r['slot']for r in v['steps']})==21,'FINITE21')
 need(not(ROOT/v['profileHome']).exists(),'NEW_PROFILE_OCCUPIED');return v
def seal_overlays():
 manifest,base=base_inputs();rows={}
 observed={str(Path('aeris_runtime')/p.relative_to(STAGE))for p in STAGE.rglob('*')if p.is_file()and '__pycache__'not in p.parts}
 need(observed==set(base),'FINITE_PREPARED182')
 for name,raw in base.items():
  if name in GENERATED:continue
  p=STAGE/Path(*Path(name).parts[1:]);new=p.read_bytes()
  if new!=raw:
   need(name in ALLOWED_OVERLAYS,'UNDECLARED_OVERLAY:'+name);rows[name]={'baseSHA256':sha(raw),'derivedSHA256':sha(new)}
 need({'aeris_runtime/metadata_budget.py','aeris_runtime/metadata_campaign.py'}<=set(rows),'CORE_OVERLAYS_REQUIRED')
 value={'format':'aeris-drain06-reviewed-finite-overlays','version':1,'baseCandidateSHA256':BASE_DIR.name,'sourceFiles':182,'overlays':rows,'noActors':True,'numericGuardChangesAuthorized':False}
 publish(OVERLAY_RECORD,enc(value));return value
def generate():
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
 manifest,base=base_inputs();record=json.loads(OVERLAY_RECORD.read_bytes());overlays=record['overlays']
 need(record['baseCandidateSHA256']==BASE_DIR.name and set(overlays)<=ALLOWED_OVERLAYS,'EXACT_OVERLAY_SCOPE')
 for name,raw in base.items():
  if name in GENERATED:continue
  path=STAGE/Path(*Path(name).parts[1:]);new=path.read_bytes()
  expected=overlays[name]['derivedSHA256']if name in overlays else sha(raw)
  need(sha(new)==expected and(name not in overlays or overlays[name]['baseSHA256']==sha(raw)),'REVIEWED_OVERLAY_SHA:'+name)
 v=release(base['aeris_runtime/assets/integrated-release.json']);publish(STAGE/'assets/integrated-release.json',enc(v))
 sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 from aeris_runtime.integrated_release import compatible_plan
 publish(STAGE/'assets/release-plan-h13.json',enc(compatible_plan()))
 from aeris_runtime.product_inputs import discover
 from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract
 from aeris_runtime.metadata_budget import observer_envelope
 from aeris_runtime.dependencies import LEAVES
 from planning.betasimrc02.g3live.prepare import python_source_inputs
 old=json.loads(base['aeris_runtime/assets/product-input-closure.json'])
 superseded={'planning/betasimrc02/g3life/root.py','planning/betasimrc02/g3life/fresh.py'}
 entries=[n for n in old['entrypoints']if n not in superseded]+['planning/betasimrc02/g3drain/root.py','planning/betasimrc02/g3drain/fresh.py'];need(len(entries)==8,'ENTRY_BOUND8')
 reads=[n for n in old['readInputs']if n not in INACTIVE]+[SPEC,'planning/betasimrc02/g3drain/reader_contract.py']
 seeds=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if '__pycache__'not in p.parts]+[n for n in entries if n.endswith('.py')]+['planning/betasimrc02/runtime/archive.py','planning/betasimrc02/g3live/owner.py','planning/betasimrc02/g3live/reboot_owner.py','planning/betasimrc02/g3live/scenario.py','planning/nativejournal17/runtime/scenario-native-only17.py']
 prefix=str(STAGE.relative_to(ROOT))+'/'
 required=[n for n in python_source_inputs(seeds)if not n.startswith(prefix)];need(not(INACTIVE&set(required)),'INACTIVE_ACTUAL_IMPORT')
 reads+=required+[FAILED,SEAL,AUTH,str(OVERLAY_RECORD.relative_to(ROOT)),'planning/betasimrc02/g3drain/history.py','planning/betasimrc02/g3drain/lifecycle.py'];graph=discover(entries,list(dict.fromkeys(reads)))
 for name in required:need(graph['pins'].get(name)==sha((ROOT/name).read_bytes()),'ACTUAL_PYTHON_IMPORT_HELD:'+name)
 publish(STAGE/'assets/product-input-closure.json',enc(graph),preimage=base['aeris_runtime/assets/product-input-closure.json'])
 pins=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(STAGE),sites=sites(STAGE,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE')
 publish(STAGE/'assets/pipeline-writer-pins.json',enc(pins),preimage=base['aeris_runtime/assets/pipeline-writer-pins.json']);proof=require_closed_contract()
 actual={str(Path('aeris_runtime')/p.relative_to(STAGE)):sha(p.read_bytes())for p in STAGE.rglob('*')if p.is_file()and '__pycache__'not in p.parts}
 need(set(actual)==set(base),'FINITE_OUTPUT182');changed={n for n,h in actual.items()if h!=manifest['sourceSHA256'][n]};need(changed==set(overlays)|GENERATED,'EXACT_REVIEWED_DERIVATIONS')
 for name,raw in base.items():need((BASE/Path(*Path(name).parts[1:])).read_bytes()==raw,'BASE_UNCHANGED')
 from planning.betasimrc02.g3drain.root import preserved_failed_slot
 retained=preserved_failed_slot(graph)
 return {'format':'aeris-drain06-finite-campaign-derivation','version':1,'sourceFiles':182,'baseCandidateSHA256':BASE_DIR.name,'sourceSHA256':actual,'baseSourceSHA256':manifest['sourceSHA256'],'changedFiles':sorted(changed),'reviewedOverlaysSHA256':sha(OVERLAY_RECORD.read_bytes()),'productSourceSHA256':graph['pins'],'readInputs':len(graph['readInputs']),'entrypoints':entries,'campaign':v,'sourceContract':proof,'preservedRetainedSlots':retained,'allActualPriorMetadataRetained':True,'newDiagnosticRoot':'evidence/betasim-g3-life/drain06','originalDiagnosticEnvelopeBytes':2**20,'candidateCreated':False,'AndroidStarted':False,'SITLStarted':False,'numericGuardsChanged':False}
if __name__=='__main__':
 if sys.argv[1:]==['--seal-overlays']:print(json.dumps(seal_overlays()))
 else:
  refresh=sys.argv[1:]==['--refresh-external-correction']
  need(not sys.argv[1:]or refresh,'NO_OTHER_ARGUMENTS')
  if refresh:
   prior_raw=(HERE/'derivation01.json').read_bytes();prior=json.loads(prior_raw)
   for name,h in prior['sourceSHA256'].items():need(sha((HERE/'runtime/source'/name).read_bytes())==h,'PRECORRECTION_RUNTIME_UNCHANGED')
   from planning.betasimrc02.g3drain import lifecycle
   evidence=lifecycle.EVIDENCE/'source-correction01.json';need(not evidence.exists(),'ONE_REVIEWED_EXTERNAL_CORRECTION_ONLY')
   lifecycle.write_new(evidence,enc({'format':'aeris-drain06-preseal-source-correction','version':1,'round':1,'reason':'EXPECT_ORIGINAL_IMMUTABLE_CLOSED_SEAL_FORMAT_NOT_RENAMED_NAMESPACE','previousDerivationSHA256':sha(prior_raw),'previousDerivation':prior,'sourceChanged':'planning/betasimrc02/g3drain/lifecycle.py','oldHistoryRewritten':False,'actorsStarted':False}))
   for rel in ('assets/product-input-closure.json','assets/pipeline-writer-pins.json'):REFRESH_PREIMAGES[str(STAGE/rel)]=(STAGE/rel).read_bytes()
   REFRESH_PREIMAGES[str(HERE/'derivation01.json')]=prior_raw
   seal_overlays()  # core/caller overlay bytes must still be exactly identical
  result=generate();publish(HERE/'derivation01.json',enc(result));print(json.dumps({'sourceFiles':result['sourceFiles'],'changedFiles':result['changedFiles'],'readInputs':result['readInputs'],'sourceContract':result['sourceContract']}))
