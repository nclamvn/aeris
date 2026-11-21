"""Finite source-only closure. No candidate, APK, profile or evidence publisher."""
from pathlib import Path
import hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BASE_ID='b9a8bc16477948e9b4f7480ffa092a42b57c6f8f07116c79c52ce5266a16cb56'
BASE=ROOT/'evidence/nativejournal17/candidates'/BASE_ID
STAGE=HERE/'runtime/source/aeris_runtime'
GENERATED={'assets/product-input-closure.json','assets/pipeline-writer-pins.json'}
ADDITIONS={'member_pack.py','member_stage.py','storage_profile.py'}
ALLOWED={'guest_sync_h4.py','member_stage.py','monitor.py','emulator.py','measurement_h12.py','integrated_release.py','host_health.py','member_pack.py','sdk_shutdown05.py','startup_budget.py','storage_profile.py','power_worker.py','metadata_campaign.py','owned_output.py','product_runtime.py','metadata_budget.py','reconcile_h13.py','fresh_qualification.py','inventory.py','assets/release-plan-h13.json','assets/integrated-release.json'}|GENERATED
PIPELINE=ROOT/'planning/betasimrc02/g3pipeline09/source-manifest.json'
PIPELINE_SHA='2f51fdf0bb4190ab917c9b9ae61f086bdb6a6c13527926f407d570ab08027039'

def need(ok,name):
 if not ok:raise ValueError('STORE10_SOURCE_'+name)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def encode(value):return(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
def put(path,raw,*,prepared=False):
 need(not any(p.is_symlink()for p in[path,*path.parents]),'OUTPUT_NO_ALIAS')
 if path.exists():
  if path.read_bytes()==raw:return
  need(prepared and path.parent==STAGE/'assets'and path.name in('product-input-closure.json','pipeline-writer-pins.json'),'UNSEALED_GENERATED_ONLY')
 with path.open('wb'if path.exists()else'xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
def preservation_snapshot(manifest):
 expected=manifest['productSourceSHA256'];need(expected==manifest['productInputClosure']['pins']and len(expected)==328,'OLD_PRODUCT328')
 for name,h in expected.items():
  p=ROOT/name;need(not any(q.is_symlink()for q in[p,*p.parents])and p.is_file()and sha(p.read_bytes())==h,'OLD_PRODUCT_PIN:'+name)
 result={'oldProductPinsVerified':len(expected),'oldProductPinsMapSHA256':sha(encode(expected)),'domains':{}}
 for name in('m3301','m3302','m3303','release-g3-boot08'):
  root=ROOT/'evidence/betarc01'/name;need(root.is_dir()and not root.is_symlink(),'PRESERVED_DOMAIN')
  rows={}
  for p in root.rglob('*'):
   need(not p.is_symlink(),'PRESERVED_DOMAIN_ALIAS')
   if p.is_file():rows[str(p.relative_to(ROOT))]=sha(p.read_bytes())
  need(rows,'PRESERVED_DOMAIN_NONEMPTY');result['domains'][name]={'files':len(rows),'exactPathSHAMapSHA256':sha(encode(rows))}
 return result

def seal():
 need(not(HERE/'source-manifest-revision01.json').exists(),'ONE_AUTHORIZED_REVISION_NO_RETRY')
 first_raw=(HERE/'source-manifest.json').read_bytes();first=json.loads(first_raw)
 need(sha(first_raw)=='b72a9896a9dc8c67d2e6427a4a2af49f844dfca606854ed863026c819c2b866e','EXACT_FIRST_PRESEAL')
 for name,h in first['sourceSHA256'].items():
  q=HERE/'runtime/source'/name
  if name=='aeris_runtime/inventory.py':
   before=(HERE/'preseal-revision01'/name).read_bytes();need(sha(before)==h,'INVENTORY_PREIMAGE')
   expected=before.replace(b"shared_names={s['slot']for s in config()['steps']}if enabled()else set()",b"shared_names=({s['slot']for s in config()['steps']}|{'m3301','m3302','m3303'})if enabled()else set()")
   need(q.read_bytes()==expected and expected!=before,'EXACT_THREE_RETAINED_METADATA_CORRECTION')
  else:need(sha(q.read_bytes())==h,'NO_OTHER_SOURCE_CORRECTION:'+name)
 for name in GENERATED:need(sha((HERE/'preseal-revision01/aeris_runtime'/name).read_bytes())==first['sourceSHA256']['aeris_runtime/'+name],'GENERATED_PREIMAGE')
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
 raw=(BASE/'candidate.json').read_bytes();manifest=json.loads(raw)
 need(sha(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode())==BASE_ID and len(manifest['sourceSHA256'])==182,'BASE_CANDIDATE')
 for name,h in manifest['sourceSHA256'].items():need(sha((BASE/'source'/name).read_bytes())==h,'OLD_SOURCE_UNCHANGED:'+name)
 preservation=preservation_snapshot(manifest)
 need(sha(PIPELINE.read_bytes())==PIPELINE_SHA,'PIPELINE09_MANIFEST_UNCHANGED')
 prior_source=json.loads(PIPELINE.read_bytes());oldstage=PIPELINE.parent/'runtime/source'
 actual={str(q.relative_to(oldstage))for q in oldstage.rglob('*')if q.is_file()}
 need(actual==set(prior_source['sourceSHA256'])and len(actual)==183,'BASE183_MEMBERSHIP')
 for name,h in prior_source['sourceSHA256'].items():need(sha((oldstage/name).read_bytes())==h,'PIPELINE09_SOURCE_UNCHANGED:'+name)
 need(preservation==prior_source['preservedOriginals'],'OLD_DOMAINS_EXACT_SAME_AS_PIPELINE09')
 names={str(p.relative_to(STAGE))for p in STAGE.rglob('*')if p.is_file()and '__pycache__'not in p.parts}
 base_names={str(Path(*Path(n).parts[1:]))for n in prior_source['sourceSHA256']}
 need(names==base_names|ADDITIONS,'EXACT183_PLUS_THREE_SOURCE')
 changed={n for n in names if n not in base_names or sha((STAGE/n).read_bytes())!=prior_source['sourceSHA256']['aeris_runtime/'+n]}
 need(changed-GENERATED==ALLOWED-GENERATED,'EXACT_DECLARED_OVERLAYS_ONLY')
 sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 from aeris_runtime.product_inputs import discover
 from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract,metadata_cap_contract
 from aeris_runtime.metadata_budget import observer_envelope
 from aeris_runtime.dependencies import LEAVES
 from planning.betasimrc02.g3live.prepare import python_source_inputs
 prior=json.loads((oldstage/'aeris_runtime/assets/product-input-closure.json').read_bytes());entries=[n for n in prior['entrypoints']if n!='planning/betasimrc02/g3pipeline09/entry.py']+['planning/betasimrc02/g3store10/root.py'];need(len(entries)==8,'UNCHANGED_EIGHT_ENTRY_BOUND')
 seeds=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if '__pycache__'not in p.parts]+[n for n in entries if n.endswith('.py')]
 prefix=str(STAGE.relative_to(ROOT))+'/'
 required=[n for n in python_source_inputs(seeds)if not n.startswith(prefix)]
 reads=[*prior['readInputs'],*required,'planning/betasimrc02/g3store10/admission.py','delivery/TIP-STORE10.md','docs/ADR-STORE10-STORAGE-PROFILE.md',str(PIPELINE.relative_to(ROOT)),'planning/betasimrc02/g3store10/fresh-emulator-spec.json','planning/betasimrc02/g3store10/run_role.py',str((BASE/'candidate.json').relative_to(ROOT)),'evidence/betarc01/m3303/avd-baseline.json','planning/betasimrc02/g3boot08/run_role.py','planning/betasimrc02/g3boot08/lifecycle.py']
 graph=discover(entries,list(dict.fromkeys(reads)))
 put(STAGE/'assets/product-input-closure.json',encode(graph),prepared=True)
 pins=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(STAGE),sites=sites(STAGE,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE')
 put(STAGE/'assets/pipeline-writer-pins.json',encode(pins),prepared=True)
 contract=require_closed_contract();cap=metadata_cap_contract()
 final={str(Path('aeris_runtime')/n):sha((STAGE/n).read_bytes())for n in sorted(names)}
 need(len(final)==186,'FINITE186')
 result={'format':'aeris-store10-finite-source-preparation','version':1,'status':'CODE_MOCK_SOURCE_ONLY_NOT_A_FROZEN_CANDIDATE','baseCandidateSHA256':BASE_ID,'baseManifestSHA256':sha(raw),'baseSourceFilesVerified':183,'basePipelineManifestSHA256':PIPELINE_SHA,'preservedOriginals':preservation,'sourceSHA256':final,'sourceFiles':186,'changedFiles':sorted(n for n in names if n not in base_names or final['aeris_runtime/'+n]!=prior_source['sourceSHA256']['aeris_runtime/'+n]),'productPins':len(graph['pins']),'productGraphSHA256':sha(encode(graph)),'sourceContract':contract,'metadataCapContract':cap,'newNamespaceSourceOnly':{'prefix':'m34/r0','metadataRoot':'evidence/betarc01/release-g3-store10','profileHome':'.local/betaintegrated01/betasim-g3-store10'},'newNamespaceOrProfileAllocated':False,'candidateCreated':False,'AndroidStarted':False,'SITLStarted':False,'oldSourceChanged':False}
 result['supersedes']={'path':str((HERE/'source-manifest.json').relative_to(ROOT)),'sha256':sha(first_raw),'reason':'RETAIN_M3301_M3302_M3303_IN_CURRENT_SHARED_METADATA_AFTER_NAMESPACE_CHANGE','initialNumericAdmissionInvalidated':True,'oldSourceCandidateENDUREChanged':False,'prepackageCorrectionRound':2}
 put(HERE/'source-manifest-revision01.json',encode(result));return result
if __name__=='__main__':
 r=seal();print(json.dumps({k:r[k]for k in('status','sourceFiles','changedFiles','productPins','sourceContract','metadataCapContract')}))
