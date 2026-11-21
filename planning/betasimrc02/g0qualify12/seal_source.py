"""Finite source-only derivation; no candidate, profile, actor, or report writer."""
from pathlib import Path
import hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OLD=ROOT/'planning/betasimrc02/g3store10';STAGE=HERE/'runtime/source/aeris_runtime'
BASE=OLD/'source-manifest-revision01.json';BASE_SHA='f2584be6621e763b30c48ea0d842fb44a4e404f82f884f8da60c780b331d0bb0'
GENERATED={'assets/product-input-closure.json','assets/pipeline-writer-pins.json'}
CHANGES={'assets/integrated-release.json','assets/release-plan-h13.json','host_health.py','integrated_release.py','member_pack.py','metadata_budget.py','metadata_campaign.py','product_runtime.py'}
def need(v,n):
 if not v:raise ValueError('QUALIFY12_SOURCE_'+n)
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def put(p,b,prepared=False):
 need(not any(q.is_symlink()for q in[p,*p.parents]),'NO_ALIAS')
 if p.exists():
  if p.read_bytes()==b:return
  need(prepared and str(p.relative_to(STAGE))in GENERATED,'GENERATED_UNSEALED_ONLY')
 with p.open('wb'if p.exists()else'xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
def seal():
 need(not(HERE/'source-manifest.json').exists(),'ONE_FINITE_SEAL')
 raw=BASE.read_bytes();need(sha(raw)==BASE_SHA,'IMMUTABLE_BASE_MANIFEST');base=json.loads(raw)
 oldstage=OLD/'runtime/source';expected=base['sourceSHA256']
 need(len(expected)==186 and {str(p.relative_to(oldstage))for p in oldstage.rglob('*')if p.is_file()and'__pycache__'not in p.parts}==set(expected),'OLD186_MEMBERSHIP')
 for n,h in expected.items():need(sha((oldstage/n).read_bytes())==h,'OLD_SOURCE:'+n)
 prior=json.loads((oldstage/'aeris_runtime/assets/product-input-closure.json').read_bytes())
 for n,h in prior['pins'].items():need(sha((ROOT/n).read_bytes())==h,'OLD350_PIN:'+n)
 names={str(p.relative_to(STAGE))for p in STAGE.rglob('*')if p.is_file()and'__pycache__'not in p.parts};need({'aeris_runtime/'+n for n in names}==set(expected),'NEW186_MEMBERSHIP')
 changed={n for n in names if sha((STAGE/n).read_bytes())!=expected['aeris_runtime/'+n]};need(changed-GENERATED==CHANGES,'EXACT_EIGHT_OVERLAYS')
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True;sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 from aeris_runtime.product_inputs import discover
 from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract,metadata_cap_contract
 from aeris_runtime.metadata_budget import observer_envelope
 from aeris_runtime.dependencies import LEAVES
 from planning.betasimrc02.g3live.prepare import python_source_inputs
 entries=[n if n!='planning/betasimrc02/g3store10/root.py'else'planning/betasimrc02/g0qualify12/root.py'for n in prior['entrypoints']];need(len(entries)==8,'EIGHT_ENTRIES')
 seeds=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if'__pycache__'not in p.parts]+[n for n in entries if n.endswith('.py')]
 prefix=str(STAGE.relative_to(ROOT))+'/'
 required=[n for n in python_source_inputs(seeds)if not n.startswith(prefix)]
 helpers=[str(p.relative_to(ROOT))for p in HERE.glob('*.py')if p.name not in('seal_source.py','test_phase_entry.py')]+[str(p.relative_to(ROOT))for p in(HERE/'bootstrap').glob('*.py')]
 reads=[*prior['readInputs'],*required,*helpers,'delivery/TIP-G0-QUALIFY12.md','docs/ADR-G0-QUALIFY12.md',str(BASE.relative_to(ROOT)),'planning/betasimrc02/g0qualify12/fresh-emulator-spec.json']
 graph=discover(entries,list(dict.fromkeys(reads)));put(STAGE/'assets/product-input-closure.json',encode(graph),True)
 pins=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(STAGE),sites=sites(STAGE,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE')
 put(STAGE/'assets/pipeline-writer-pins.json',encode(pins),True)
 contract=require_closed_contract();cap=metadata_cap_contract()
 from aeris_runtime.integrated_release import config,roles
 v=config();need(all(not(ROOT/'evidence/betarc01'/r['slot']).exists()for r in roles(v).values())and not(ROOT/v['metadataRoot']).exists()and not(ROOT/v['profileHome']).exists(),'ALL_NEW_NAMESPACE_ABSENT')
 final={'aeris_runtime/'+n:sha((STAGE/n).read_bytes())for n in sorted(names)}
 result={'format':'aeris-qualify12-finite-source-preparation','version':1,'status':'CODE_MOCK_SOURCE_ONLY_NOT_FROZEN_CANDIDATE','baseManifest':str(BASE.relative_to(ROOT)),'baseManifestSHA256':BASE_SHA,'baseSourceFilesVerified':186,'baseProductPinsVerified':len(prior['pins']),'sourceFiles':186,'sourceSHA256':final,'changedFiles':sorted(changed|GENERATED),'productPins':len(graph['pins']),'productGraphSHA256':sha(encode(graph)),'sourceContract':contract,'metadataCapContract':cap,'newNamespaceSourceOnly':{'metadataRoot':v['metadataRoot'],'profileHome':v['profileHome'],'slots':[r['slot']for r in roles(v).values()]},'candidateCreated':False,'AndroidStarted':False,'SITLStarted':False,'oldSourceChanged':False,'preservedOriginals':base['preservedOriginals']}
 put(HERE/'source-manifest.json',encode(result));return result
if __name__=='__main__':
 r=seal();print(json.dumps({k:r[k]for k in('status','sourceFiles','changedFiles','productPins','sourceContract','metadataCapContract')}))
