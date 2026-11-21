"""One finite canonical source assembly. No candidate, profile, actors or reports."""
from pathlib import Path
import ast,hashlib,json,os,struct,sys,zlib
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;STAGE=HERE/'runtime/source/aeris_runtime'
BASE=ROOT/'planning/betasimrc02/g0qualify12/source-manifest.json';BASE_SHA='5d7a81aa4c175d0924aecec18125b54b914f4e8c58e398eb724aa35b3b0c630d'
GENERATED={'assets/product-input-closure.json','assets/pipeline-writer-pins.json'}
NEW={'resource_model.py','obligation_reader.py','control_publications.py'}
ALLOWED={'metadata_budget.py','metadata_campaign.py','inventory.py','product_runtime.py','integrated_release.py','public_ui_workload.py','g3_reboot.py','raw_export.py','assets/integrated-release.json','assets/release-plan-h13.json'}|GENERATED|NEW
OBSOLETE=('planning/betasimrc02/g0qualify12/','planning/betasimrc02/g3boot08/','planning/betasimrc02/g3store10/','planning/betasimrc02/g3pipeline09/')
DATA_MANIFESTS={'planning/betasimrc02/g0qualify12/source-manifest.json','planning/betasimrc02/g3store10/source-manifest-revision01.json','planning/betasimrc02/g3pipeline09/source-manifest.json'}
def need(v,n):
 if not v:raise ValueError('UNIFIED_SOURCE_'+n)
def sha(b):return hashlib.sha256(b).hexdigest()
def encoded(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def put(p,b,generated=False):
 need(not any(q.is_symlink()for q in[p,*p.parents]),'NO_ALIAS')
 if p.exists():
  if p.read_bytes()==b:return
  need(generated and str(p.relative_to(STAGE))in GENERATED,'GENERATED_UNSEALED_ONLY')
 with p.open('wb'if p.exists()else'xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
def observed_history_modules():
 # Independent finite decoding of retained ORIGINAL bytes; never imports any
 # obsolete wrapper. This is a last-executed census, not future acceptance.
 p=ROOT/'evidence/betasim-g3-life/qualify12/control.pack10';raw=p.read_bytes();head=struct.Struct('<4sBBBBQIII32sB3x');at=0;dictionaries={}
 while at<len(raw):
  magic,version,kind,codec,flags,seq,size,length,crc,digest,role=head.unpack_from(raw,at);at+=64;body=raw[at:at+length];at+=length
  need(magic==b'AD10'and version==1 and codec in(0,1,2)and zlib.crc32(body)==crc,'OLD_CENSUS_FRAME')
  if codec==2:continue
  if codec:
   d=zlib.decompressobj(-15,zdict=dictionaries[kind])if dictionaries.get(kind)else zlib.decompressobj(-15);plain=d.decompress(body,size+1);need(d.eof and not d.unused_data and not d.unconsumed_tail,'OLD_CENSUS_EOF')
  else:plain=body
  need(len(plain)==size and hashlib.sha256(plain).digest()==digest,'OLD_CENSUS_SHA');dictionaries[kind]=plain[-32768:]
  if kind==2:
   value=json.loads(plain);rows=value['result']['readonlyAdapter']['oldRuntimeOrigins'];need(len(rows)==28,'OLD_EXECUTED28')
   for row in rows.values():need(sha((ROOT/row['path']).read_bytes())==row['sha256'],'OLD_EXECUTED_SOURCE')
   return rows
 raise ValueError('UNIFIED_SOURCE_OLD_CENSUS_MISSING')
def seal():
 need((HERE/'source-manifest.json').is_file()and not(HERE/'source-manifest-revision01.json').exists(),'ONE_AUTHORIZED_PROFILE_REVISION')
 base_raw=BASE.read_bytes();need(sha(base_raw)==BASE_SHA,'G0_MANIFEST_FROZEN');base=json.loads(base_raw);old=BASE.parent/'runtime/source'
 for n,h in base['sourceSHA256'].items():need(sha((old/n).read_bytes())==h,'G0_SOURCE_FROZEN:'+n)
 prior=json.loads((old/'aeris_runtime/assets/product-input-closure.json').read_bytes())
 for n,h in prior['pins'].items():need(sha((ROOT/n).read_bytes())==h,'G0_INPUT_FROZEN:'+n)
 names={str(p.relative_to(STAGE))for p in STAGE.rglob('*')if p.is_file()and'__pycache__'not in p.parts};need(names=={n.removeprefix('aeris_runtime/')for n in base['sourceSHA256']}|NEW,'EXACT186_PLUS3')
 changed={n for n in names if n in NEW or sha((STAGE/n).read_bytes())!=base['sourceSHA256']['aeris_runtime/'+n]};need(changed<=ALLOWED,'ONLY_DECLARED_CANONICAL_EDITS')
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True;sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 from aeris_runtime.product_inputs import discover
 from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract,metadata_cap_contract
 from aeris_runtime.metadata_budget import observer_envelope
 from aeris_runtime.dependencies import LEAVES
 from planning.betasimrc02.g3live.prepare import python_source_inputs
 entries=[n for n in prior['entrypoints']if n not in('planning/betasimrc02/g0qualify12/root.py','planning/betasimrc02/g3boot08/fresh.py')]+['planning/betasimrc02/runtime-unified/entry.py','planning/betasimrc02/runtime-unified/fresh.py'];need(len(entries)==8,'EIGHT_ENTRY_BOUND')
 helpers=[str(p.relative_to(ROOT))for p in HERE.glob('*.py')if p.name in('entry.py','history_phase.py','history.py','lifecycle.py','administrative.py','diagnostic_pack.py','reader_contract.py','fresh.py')]+[str(p.relative_to(ROOT))for p in(HERE/'bootstrap').glob('*.py')]
 seeds=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if'__pycache__'not in p.parts]+helpers+['planning/betasimrc02/g3gate/gate.py']
 prefix=str(STAGE.relative_to(ROOT))+'/'
 required=[n for n in python_source_inputs(seeds)if not n.startswith(prefix)]
 need(not any(any(n.startswith(prefix)for prefix in OBSOLETE)for n in required),'NO_OBSOLETE_WRAPPER_IMPORTS_IN_CURRENT_PROCESS_GRAPH')
 census=observed_history_modules();executed=[row['path']for row in census.values()]
 reads=[n for n in prior['readInputs']if not any(n.startswith(prefix)for prefix in OBSOLETE)or n in DATA_MANIFESTS]
 reads+=required+helpers+executed+list(DATA_MANIFESTS)+['delivery/TIP-RUNTIME-INTEGRATED13.md','docs/ADR-RUNTIME-INTEGRATED13.md','planning/betasimrc02/runtime-unified/fresh-emulator-spec.json']
 # These actual old contracts are parsed by executed require_closed_contract /
 # product_inputs.validate; their old modules remain functional, not data-only.
 reads += ['planning/betasimrc02/g3live/runtime/source/aeris_runtime/assets/'+n for n in('pipeline-writer-pins.json','product-input-closure.json','resource-policy.json','integrated-release.json','release-plan-h13.json')]
 graph=discover(entries,list(dict.fromkeys(reads)));put(STAGE/'assets/product-input-closure.json',encoded(graph),True)
 pins=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(STAGE),sites=sites(STAGE,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE');put(STAGE/'assets/pipeline-writer-pins.json',encoded(pins),True)
 contract=require_closed_contract();cap=metadata_cap_contract()
 result={'format':'aeris-unified-finite-canonical-source','version':1,'status':'SOURCE_CODE_MOCK_NOT_ACTOR_QUALIFICATION','baseManifest':str(BASE.relative_to(ROOT)),'baseManifestSHA256':BASE_SHA,'baseSourceFilesVerified':186,'baseProductPinsVerified':368,'sourceFiles':len(names),'sourceSHA256':{'aeris_runtime/'+n:sha((STAGE/n).read_bytes())for n in sorted(names)},'changedFiles':sorted(changed|GENERATED),'productPins':len(graph['pins']),'productGraphSHA256':sha(encoded(graph)),'sourceContract':contract,'metadataCapContract':cap,'historicalExecutedModuleCensus':census,'obsoleteWrappersNotImported':True,'historicalDataManifestRefs':sorted(DATA_MANIFESTS),'oldSourceChanged':False,'candidateCreated':False,'AndroidStarted':False,'SITLStarted':False}
 result['supersedes']={'path':str((HERE/'source-manifest.json').relative_to(ROOT)),'sha256':sha((HERE/'source-manifest.json').read_bytes()),'reason':'AUTHORIZED_SOURCE_ENFORCED_140K_PHYSICAL_FAILURE_PROFILE_AFTER_INDEPENDENT_PUBLISHER_PROOF'}
 put(HERE/'source-manifest-revision01.json',encoded(result));return result
if __name__=='__main__':
 r=seal();print(json.dumps({k:r[k]for k in('status','sourceFiles','productPins','changedFiles','sourceContract','metadataCapContract')}))
