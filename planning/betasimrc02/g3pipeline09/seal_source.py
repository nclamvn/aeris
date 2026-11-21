"""Finite source-only closure. No candidate, APK, profile or evidence publisher."""
from pathlib import Path
import hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BASE_ID='b9a8bc16477948e9b4f7480ffa092a42b57c6f8f07116c79c52ce5266a16cb56'
BASE=ROOT/'evidence/nativejournal17/candidates'/BASE_ID
STAGE=HERE/'runtime/source/aeris_runtime'
GENERATED={'assets/product-input-closure.json','assets/pipeline-writer-pins.json'}
ALLOWED={'startup_budget.py','metadata_budget.py','metadata_campaign.py','host_health.py','emulator.py','owned_output.py','power_worker.py','product_runtime.py'}|GENERATED

def need(ok,name):
 if not ok:raise ValueError('PIPELINE09_SOURCE_'+name)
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
 need(not(HERE/'source-manifest.json').exists(),'ONE_FINITE_SOURCE_SEAL_NO_RETRY')
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
 raw=(BASE/'candidate.json').read_bytes();manifest=json.loads(raw)
 need(sha(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode())==BASE_ID and len(manifest['sourceSHA256'])==182,'BASE_CANDIDATE')
 for name,h in manifest['sourceSHA256'].items():need(sha((BASE/'source'/name).read_bytes())==h,'OLD_SOURCE_UNCHANGED:'+name)
 preservation=preservation_snapshot(manifest)
 names={str(p.relative_to(STAGE))for p in STAGE.rglob('*')if p.is_file()and '__pycache__'not in p.parts}
 base_names={str(Path(*Path(n).parts[1:]))for n in manifest['sourceSHA256']}
 need(names==base_names|{'startup_budget.py'},'EXACT182_PLUS_ONE_SOURCE')
 changed={n for n in names if n not in base_names or sha((STAGE/n).read_bytes())!=manifest['sourceSHA256']['aeris_runtime/'+n]}
 need(changed-GENERATED<=ALLOWED and 'startup_budget.py'in changed,'DECLARED_OVERLAYS_ONLY')
 sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 from aeris_runtime.product_inputs import discover
 from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract,metadata_cap_contract
 from aeris_runtime.metadata_budget import observer_envelope
 from aeris_runtime.dependencies import LEAVES
 from planning.betasimrc02.g3live.prepare import python_source_inputs
 prior=manifest['productInputClosure'];entries=[n for n in prior['entrypoints']if n!='planning/betasimrc02/g3boot08/root.py']+['planning/betasimrc02/g3pipeline09/entry.py'];need(len(entries)==8,'UNCHANGED_EIGHT_ENTRY_BOUND')
 seeds=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if '__pycache__'not in p.parts]+[n for n in entries if n.endswith('.py')]
 prefix=str(STAGE.relative_to(ROOT))+'/'
 required=[n for n in python_source_inputs(seeds)if not n.startswith(prefix)]
 reads=[*prior['readInputs'],*required,'planning/betasimrc02/g3pipeline09/admission.py','delivery/TIP-PIPELINE09.md',str((BASE/'candidate.json').relative_to(ROOT)),'evidence/betarc01/m3303/avd-baseline.json','planning/betasimrc02/g3boot08/run_role.py','planning/betasimrc02/g3boot08/lifecycle.py']
 graph=discover(entries,list(dict.fromkeys(reads)))
 put(STAGE/'assets/product-input-closure.json',encode(graph),prepared=True)
 pins=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(STAGE),sites=sites(STAGE,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE')
 put(STAGE/'assets/pipeline-writer-pins.json',encode(pins),prepared=True)
 contract=require_closed_contract();cap=metadata_cap_contract()
 final={str(Path('aeris_runtime')/n):sha((STAGE/n).read_bytes())for n in sorted(names)}
 need(len(final)==183,'FINITE183')
 result={'format':'aeris-pipeline09-finite-source-preparation','version':1,'status':'CODE_MOCK_SOURCE_ONLY_NOT_A_FROZEN_CANDIDATE','baseCandidateSHA256':BASE_ID,'baseManifestSHA256':sha(raw),'baseSourceFilesVerified':182,'preservedOriginals':preservation,'sourceSHA256':final,'sourceFiles':183,'changedFiles':sorted(n for n in names if n not in base_names or final['aeris_runtime/'+n]!=manifest['sourceSHA256']['aeris_runtime/'+n]),'productPins':len(graph['pins']),'productGraphSHA256':sha(encode(graph)),'sourceContract':contract,'metadataCapContract':cap,'newNamespaceOrProfileAllocated':False,'candidateCreated':False,'AndroidStarted':False,'SITLStarted':False,'oldSourceChanged':False}
 put(HERE/'source-manifest.json',encode(result));return result
if __name__=='__main__':
 r=seal();print(json.dumps({k:r[k]for k in('status','sourceFiles','changedFiles','productPins','sourceContract','metadataCapContract')}))
