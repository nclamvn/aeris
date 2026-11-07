"""Hold this integration's actual source/aliases. No candidate or actor mutation."""
from pathlib import Path
import ast,hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STAGE=ROOT/'planning/betasimrc02/g3live/runtime/source/aeris_runtime';E=ROOT/'evidence/betasim-g3-live'
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(STAGE.parent),str(ROOT)]
from aeris_runtime.product_inputs import discover
from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract,require_closed_contract
from aeris_runtime.metadata_budget import observer_envelope
from aeris_runtime.dependencies import LEAVES
sha=lambda b:hashlib.sha256(b).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def atomic(p,b):
 q=p.with_name('.'+p.name+'.rc02-pending')
 with q.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
 os.replace(q,p)
def python_source_inputs(seeds,*,repo=ROOT):
 """Hold static local Python imports, including cold/subprocess helpers.

 JS discover deliberately does not walk Python. These paths become readInputs
 in that same bounded graph; no asset or receipt is classified as source here.
 Candidate aeris_runtime modules are held by their own complete sourceSHA256,
 but their local planning imports are scanned as well. No files are executed.
 """
 repo=Path(repo).resolve();todo=list(seeds);seen=set();held=set()
 local_aliases={'receiver17':'planning/nativejournal17/receiver17.py'}
 def add_module(parts,*,required):
  relative='/'.join(parts);module=repo/(relative+'.py');package=repo/relative/'__init__.py'
  if module.is_file():todo.append(str(module.relative_to(repo)));return
  if package.is_file():todo.append(str(package.relative_to(repo)));return
  if(repo/relative).is_dir():return # namespace package; named child checked below
  if required:raise ValueError('RC02_LOCAL_PYTHON_IMPORT_MISSING:'+relative)
 while todo:
  name=todo.pop();p=repo/name
  if name in seen:continue
  if len(seen)>=1024:raise ValueError('RC02_LOCAL_PYTHON_SOURCE_BOUND1024')
  if p.suffix!='.py':continue
  if not p.is_relative_to(repo)or any(q.is_symlink()for q in[p,*p.parents])or not p.is_file()or p.stat().st_size>2**20:
   raise ValueError('RC02_LOCAL_PYTHON_SOURCE_SHAPE:'+name)
  seen.add(name)
  if name.startswith('planning/') and '/g3live/runtime/source/aeris_runtime/' not in name:held.add(name)
  package=list(Path(name).parent.parts)
  for node in ast.walk(ast.parse(p.read_bytes(),filename=name)):
   if isinstance(node,ast.Import):
    for alias in node.names:
     parts=alias.name.split('.')
     if parts[0]=='planning':add_module(parts,required=True)
     elif alias.name in local_aliases:todo.append(local_aliases[alias.name])
   elif isinstance(node,ast.ImportFrom):
    if node.level:
     # The entire candidate package (including mapped frozen leaf modules) is
     # already fingerprinted by sourceSHA256. Its physical staging prefix is
     # not a Python package named planning.betaandroid01.runtime.source.
     if '/source/aeris_runtime/'in name:continue
     if node.level>len(package):raise ValueError('RC02_LOCAL_PYTHON_RELATIVE_ESCAPE:'+name)
     parts=package[:len(package)-node.level+1]+(node.module.split('.')if node.module else[])
    else:parts=node.module.split('.')if node.module else[]
    if parts and parts[0]=='planning':
     add_module(parts,required=True)
     for alias in node.names:
      if alias.name!='*':add_module([*parts,alias.name],required=False)
    elif not node.level and node.module in local_aliases:todo.append(local_aliases[node.module])
 return sorted(held)

def require_python_graph(graph,seeds):
 """Generation-time fail-closed proof, retained as a focused regression seam."""
 required=python_source_inputs(seeds)
 for name in required:
  if name not in graph['readInputs']or graph['pins'].get(name)!=sha((ROOT/name).read_bytes()):
   raise ValueError('RC02_UNHELD_EXECUTABLE_PYTHON:'+name)
 return required

def product_graph(old):
 """Actual G3 Python/JS readers, no duplicate staging or old entry imports."""
 entries=['planning/betarc01/runtime/product-companion-rc01.mjs',
  'planning/betaandroid02/runtime/native.py','planning/betaandroid02/runtime/sdk.py',
  'planning/betasimrc02/g3live/root.py','planning/betasimrc02/g3live/owner.py',
  'planning/betasimrc02/g3live/reboot_owner.py',
  'planning/betarc01/node_alias_h9/verified-loader.mjs']
 extra=[str(p.relative_to(ROOT))for p in HERE.rglob('*')if p.is_file()and p.suffix in('.py','.mjs','.java','.sh','.json')and not p.is_relative_to(STAGE)and '__pycache__'not in p.parts and not any(x.startswith('codex-tmp-')for x in p.parts)and not p.name.startswith('test_')]
 if(HERE/'native/native-g3.jar').is_file():extra.append(str((HERE/'native/native-g3.jar').relative_to(ROOT)))
 # Superseded code stays physically present and pinned by the old package;
 # this graph must describe the new candidate's actual reader paths only.
 inactive={'planning/betasimrc02/admission.py','planning/betasimrc02/profile.py',
  'planning/betasimrc02/fresh-emulator-spec.json',
  'planning/betasimrc02/runtime/root.py','planning/betasimrc02/runtime/owner.py',
  'planning/betasimrc02/runtime/scenario.py','planning/betasimrc02/runtime/fresh.py'}
 active_reads=[n for n in old['readInputs']if not n.startswith('evidence/betarc01/')
  and not n.startswith('planning/betaandroid01/runtime/source/aeris_runtime/')
  and not n.startswith('planning/betasimrc02/fresh/')
  and not n.startswith('planning/betasimrc02/g3/') and n not in inactive]
 seeds=[n for n in entries+extra if n.endswith('.py')]
 seeds+=[str(p.relative_to(ROOT))for p in STAGE.rglob('*.py')if'__pycache__'not in p.parts]
 extra+=python_source_inputs(seeds)
 graph=discover(entries,list(dict.fromkeys(active_reads+extra)))
 require_python_graph(graph,seeds)
 return graph

def main():
 old=json.loads((STAGE/'assets/product-input-closure.json').read_bytes())
 # Old forensic attempts are not a source of fresh-profile state. Keep their
 # bytes in protected history, but do not bind this runtime to their receipts.
 graph=product_graph(old)
 n=1
 while(E/f'source-gate{n:02d}.json').exists():n+=1
 before={}
 for name in('assets/product-input-closure.json','assets/pipeline-writer-pins.json'):
  p=STAGE/name;before[name]=sha(p.read_bytes())
  with(E/f'closure-{n:02d}-{p.name}.preimage').open('xb')as f:f.write(p.read_bytes())
 atomic(STAGE/'assets/product-input-closure.json',enc(graph))
 pin=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(STAGE),
  sites=sites(STAGE,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),
  envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},
  productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE')
 atomic(STAGE/'assets/pipeline-writer-pins.json',enc(pin));proof=require_closed_contract()
 full={str(Path('aeris_runtime')/p.relative_to(STAGE)):sha(p.read_bytes())for p in sorted(STAGE.rglob('*'))if p.is_file()and p.suffix in('.py','.json','.txt','.parm')and'__pycache__'not in p.parts}
 helper_outputs=['planning/betasimrc02/g3live/native/native-g3.jar','planning/betasimrc02/g3live/native/helper-build.json']
 report=dict(format='aeris-g3-source-integration-gate',status='PASS',sourceSHA256=full,
  productSourceSHA256=graph['pins'],baseAPKBuildReceiptSHA256=sha((ROOT/'evidence/betaandroid01/fresh-native-build01.json').read_bytes()),
  proof=proof,beforeSHA256=before,scope='SOURCE_AND_MOCK_INTEGRATION_NOT_ANDROID_ACCEPTANCE',
  nativeHelperBuildStatus='BUILT_ARTIFACTS_HELD_BUILD_AND_ANDROID_QUALIFICATION_SEPARATE'if all((ROOT/n).is_file()for n in helper_outputs)else'NOT_CHECKED_MISSING_BUILD_OUTPUTS',
  runtimeRequiredUnbuiltInputs=[name for name in helper_outputs if not(ROOT/name).is_file()],
  runtimeAdmission=False,newCandidateCreated=False,newSignatureCreated=False,
  independentReviewer=False,AndroidStarted=False,SITLStarted=False)
 path=E/f'source-gate{n:02d}.json'
 with path.open('x')as f:json.dump(report,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(dict(gate=str(path.relative_to(ROOT)),sourceFiles=len(full),readInputs=len(graph['readInputs']),pins=len(graph['pins']),proof=proof)))
if __name__=='__main__':main()
