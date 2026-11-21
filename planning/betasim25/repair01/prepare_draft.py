"""Finite R1 composition only. Never seals, publishes C0/registry, or starts actors.

The output is explicitly DRAFT: source closure and independent composition QA
remain gates. Existing source, candidate, escrow and failure originals are read-only.
"""
from pathlib import Path
import ast, hashlib, importlib, json, os, shutil, subprocess, sys

ROOT=Path(__file__).resolve().parents[3]
PREP=Path(__file__).resolve().parent
OLD='planning/betasimrc02/runtime-betasim25'
NEW=OLD+'-repair01'
BASE=ROOT/OLD
HERE=ROOT/NEW
PKG=HERE/'runtime/source/aeris_runtime'
BASE_C0='19493346618306db86024d017840d586c92f48fa50a251181bcbf1b4f687a8f3'
HELPERS=('entry.py','entry_delta.py','driver_loader.py','funding_scope.py','history_phase.py','lifecycle.py','administrative.py','diagnostic_pack.py','reader_contract.py','fresh.py','bootstrap/admission.py','bootstrap/avd_gate.py','bootstrap/guarded_transport.py','typed_diagnostic.py','profile_contract.py','campaign_admission.py','raw_arena.py','factored_control.py')
GENERATED={'assets/product-input-closure.json','assets/pipeline-writer-pins.json'}

def need(value,reason):
 if not value:raise ValueError('R1_DRAFT_'+reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def replace(raw):
 return raw.replace(OLD.encode(),NEW.encode()).replace(b'planning.betasimrc02.runtime-betasim25',b'planning.betasimrc02.runtime-betasim25-repair01').replace(b'.local/betaintegrated01/betasim-runtime-betasim25',b'.local/betaintegrated01/betasim-runtime-betasim25-repair01')
def put(name,raw):
 path=HERE/name
 need(not any(p.is_symlink()for p in(path,*path.parents)),'NO_SYMLINK')
 path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists():need(path.read_bytes()==raw,'NO_DRAFT_OVERWRITE:'+name);return
 with path.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
def revise(name,raw):
 """Only owned draft output, never old/source/evidence paths."""
 path=HERE/name;need(path.is_relative_to(HERE)and path.is_file()and not path.is_symlink(),'OWNED_DRAFT')
 with path.open('wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())

def entry_source(raw):
 text=raw.decode()
 text=text.replace("'betasim25-' + args.role", "'betasim25-repair01-' + args.role")
 # No old generic profile may stand in for the selected absent future AVD.
 a=text.index("        old=json.loads((ROOT/'planning/betaandroid01/runtime/fresh-emulator-spec.json')")
 b=text.index("        result=read_cut(inventory,role_name)",a)
 text=text[:a]+'''        if not before:os.environ.update(AERIS_CANDIDATE_DIR=str(ROOT/'evidence/nativejournal17/candidates'/('0'*64)),AERIS_CANDIDATE_SHA256='0'*64)
        from aeris_runtime.inventory import observe_fresh_avd_absence
        proof=observe_fresh_avd_absence()
        inventory=Inventory(ROOT/'evidence/betarc01'/slot,ROOT/'planning/betarc01',proof.path,proof,artifact_root=ROOT/'evidence/nativejournal17/candidates',preview=True)
'''+text[b:]
 # Acquire before any supervisor journal/control namespace creation. Actual
 # registry publication stays behind all original whole-objective guards.
 marker='    journal = A.open_journal()\n    completed = A.progress(journal)'
 need(text.count(marker)==1,'SUPERVISOR_EARLY_SEAM')
 text=text.replace(marker,"    from .early_epoch import acquire_supervisor\n    if not args.inspect_prefix_budget:acquire_supervisor()\n"+marker)
 marker='    L.arm_attempt(args.candidate)'
 need(text.count(marker)==1,'REGISTRY_BEFORE_FIRST_PUBLICATION')
 text=text.replace(marker,"    from .early_epoch import prepare_registry\n    prepare_registry(args.role)\n"+marker)
 marker='    process = spawn(argv, cwd=ROOT, env=child_environment(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)'
 need(text.count(marker)==1,'ROOT_FD_PROPAGATION_SEAM')
 text=text.replace(marker,"    from .early_epoch import root_spawn_kwargs\n    process = spawn(argv, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **root_spawn_kwargs(role, child_environment()))")
 marker='    from .history_phase import run_root\n    return run_root(owned__main)'
 need(text.count(marker)==1,'OWNED_ATTACH_BEFORE_HISTORY_IO')
 text=text.replace(marker,"    from .early_epoch import attach_owned\n    attach_owned()\n"+marker)
 # Close liveness only after the original synchronous supervisor has drained
 # its owned Root. Children keep inherited locks if supervision dies earlier.
 text=text.replace('if __name__==\'__main__\':raise SystemExit(main())',"if __name__=='__main__':\n    try:raise SystemExit(main())\n    finally:\n        from .early_epoch import close_supervisor\n        close_supervisor()")
 return text.encode()

EARLY='''"""Early current-epoch ingress. Draft composition, no standalone execution."""
from pathlib import Path
import os,sys
_supervisor=None
_owned=None
def acquire_supervisor():
 global _supervisor
 if _supervisor is not None:raise ValueError('R1_ONE_SUPERVISOR_FENCE')
 from aeris_runtime.handoff_registry import _asset
 from aeris_runtime.fence_component import SupervisorFence
 asset,_=_asset();locks=asset['locks']
 _supervisor=SupervisorFence.acquire(locks[0]['path'],locks[1]['path'],expected=locks)
 return _supervisor
def prepare_registry(role):
 from aeris_runtime.handoff_registry import publish_registry,REGISTRY_REL
 from aeris_runtime.inventory import Inventory,observe_fresh_avd_absence
 from aeris_runtime.integrated_release import roles
 from aeris_runtime.paths import repository
 if _supervisor is None:raise ValueError('R1_MISSING_SUPERVISOR_BEFORE_PUBLICATION')
 _supervisor.check_ingress();home=repository()
 if role=='fresh-install':
  if (home/REGISTRY_REL).exists():raise ValueError('R1_REGISTRY_ALREADY_PRESENT_NO_RETRY')
  proof=observe_fresh_avd_absence()
  inventory=Inventory(home/'evidence/betarc01'/roles()[role]['slot'],home/'planning/betarc01',proof.path,proof,artifact_root=home/'evidence/nativejournal17/candidates',preview=True)
  return publish_registry(_supervisor,inventory)
 return None
def root_spawn_kwargs(role,environment):
 from aeris_runtime.handoff_registry import supervisor_spawn_kwargs
 from aeris_runtime.integrated_release import roles
 from aeris_runtime.paths import repository
 if _supervisor is None:raise ValueError('R1_ROOT_SPAWN_WITHOUT_SUPERVISOR_FENCE')
 root=repository()/'evidence/betarc01'/roles()[role]['slot']/'metadata-budget'
 return supervisor_spawn_kwargs(_supervisor,environment,root=root)
def attach_owned():
 global _owned
 from aeris_runtime.metadata_campaign import attach_handoff_epoch
 from aeris_runtime.integrated_release import roles
 from aeris_runtime.paths import repository
 args=sys.argv[1:];indexes=[i for i,x in enumerate(args)if x=='--role']
 if len(indexes)!=1 or indexes[0]+1>=len(args):raise ValueError('R1_EXACT_OWNED_ROLE')
 role=args[indexes[0]+1];row=roles().get(role)
 if row is None:raise ValueError('R1_FOREIGN_OWNED_ROLE')
 _owned=attach_handoff_epoch(repository()/'evidence/betarc01'/row['slot']/'metadata-budget')
 return _owned
def selected_avd_data(role):
 from aeris_runtime.integrated_release import config,roles
 from aeris_runtime.inventory import observe_fresh_avd_absence,observe_avd_baseline
 from aeris_runtime.paths import repository
 from .entry import profile_data_screen
 if role not in roles():raise ValueError('R1_FOREIGN_AVD_ROLE')
 spec=profile_data_screen()['spec'];home=repository()/config()['profileHome'];avd=Path(spec['AVD']).absolute()
 if avd!=home/'avd/aeris-beta-m1.avd' or any(p.is_symlink() for p in(avd,*avd.parents)):raise ValueError('R1_EXACT_SELECTED_AVD_PATH')
 if not avd.exists():
  if role!='fresh-install':raise ValueError('R1_SUBSEQUENT_ROLE_AVD_MISSING_NO_WAIVER')
  proof=observe_fresh_avd_absence();return proof.path,proof
 if not avd.is_dir():raise ValueError('R1_SELECTED_AVD_NOT_DIRECTORY')
 baseline,_=observe_avd_baseline(avd)
 return avd,baseline

def check_ingress():
 if _supervisor is not None:return _supervisor.check_ingress()
 if _owned is None:raise ValueError('R1_NO_CURRENT_EPOCH_INGRESS')
 _owned[0].check_ingress();return _owned[1].check(ingress=True)
def close_supervisor():
 global _supervisor
 if _supervisor is not None:_supervisor.close();_supervisor=None
'''

def compose():
 need(shutil.disk_usage(ROOT).free>=10*2**30,'DISK_FLOOR')
 need(not HERE.exists(),'ONE_NEW_DRAFT_NO_REWRITE')
 manifest=json.loads((BASE/'source-manifest.json').read_bytes())
 need(len(manifest['sourceSHA256'])==194,'BASE194')
 for name,digest in manifest['sourceSHA256'].items():
  raw=(BASE/'runtime/source'/name).read_bytes();need(sha(raw)==digest,'FROZEN_BASE_SOURCE:'+name)
 for name,digest in manifest['helpers'].items():need(sha((ROOT/name).read_bytes())==digest,'FROZEN_HELPER:'+name)
 for slot in [f'm480{i}'for i in range(1,9)]+[f'r{i}'for i in range(860,873)]:need(not(ROOT/'evidence/betarc01'/slot).exists(),'UNUSED_SLOT:'+slot)
 for name in manifest['sourceSHA256']:put('runtime/source/'+name,replace((BASE/'runtime/source'/name).read_bytes()))
 for name in HELPERS:put(name,replace((BASE/name).read_bytes()))
 overlays={p.name:p for p in(PREP/'core').glob('*.py')}
 overlays.update({n:PREP/'ownership'/n for n in('metadata_campaign.py','resource_model.py','pipeline_contract.py','inventory.py','integrated_release.py','control_publications.py','handoff_registry.py')})
 overlays.update({n:PREP/'propagation'/n for n in('diagnostic_job.py','resources.py','emulator.py')})
 overlays.update({n:PREP/n for n in('fence_component.py','handoff_model.py')})
 for name,path in overlays.items():
  target='runtime/source/aeris_runtime/'+name;raw=replace(path.read_bytes())
  if (HERE/target).exists():revise(target,raw)
  else:put(target,raw)
 put('runtime/source/aeris_runtime/assets/owner-handoff.json',(PREP/'ownership/assets/owner-handoff.json').read_bytes())
 revise('entry.py',entry_source((HERE/'entry.py').read_bytes()))
 put('early_epoch.py',EARLY.encode())
 # Node imports are resolved against their original source owner, never the
 # unrelated new template directory. The owned writer requester is the new one.
 import re
 node=(PREP/'propagation/node/companion.mjs').read_text()
 origin=ROOT/'planning/betasimrc02/runtime/companion.mjs'
 def relative_import(m):
  value=m.group(2)
  if not value.startswith('.')or value=='./node-fence.mjs':return m.group(0)
  target=(origin.parent/value).resolve()
  return m.group(1)+os.path.relpath(target,HERE/'node')+m.group(3)
 node=re.sub(r"(from\s*['\"])([^'\"]+)(['\"])",relative_import,node)
 put('node/companion.mjs',node.encode());put('node/node-fence.mjs',(PREP/'propagation/node/node-fence.mjs').read_bytes())
 for name in('product_inputs.py','node_alias_h9.py'):
  path=PKG/name;text=path.read_text().replace('planning/betasimrc02/runtime/companion.mjs',NEW+'/node/companion.mjs')
  revise('runtime/source/aeris_runtime/'+name,text.encode())
 v=json.loads((PKG/'assets/integrated-release.json').read_bytes())
 v.update(metadataRoot='evidence/betarc01/release-runtime-betasim25-repair01',profileHome='.local/betaintegrated01/betasim-runtime-betasim25-repair01',profileSpec=NEW+'/fresh-emulator-spec.json')
 for row in v['steps']:
  old=row['slot'];row['slot']='m48'+old[3:]if old.startswith('m47')else'r'+str(int(old[1:])+20)
  row['run']=row['run'].replace('betasim25-','betasim25-repair01-')
 revise('runtime/source/aeris_runtime/assets/integrated-release.json',enc(v))
 # Only paths, names and namespace are new. Approved generator29b itself is
 # inherited byte-for-byte and is verified later through the real reader API.
 sys.path[:0]=[str(PKG.parent),str(ROOT)];os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
 area='.'.join(Path(NEW).parts)
 gate=importlib.import_module(area+'.bootstrap.avd_gate');contract=importlib.import_module(area+'.profile_contract')
 spec=contract.derive_spec(json.loads((BASE/'fresh-emulator-spec.json').read_bytes()),ROOT,gate)
 put('fresh-emulator-spec.json',enc(spec))
 from aeris_runtime.integrated_release import compatible_plan
 revise('runtime/source/aeris_runtime/assets/release-plan-h13.json',enc(compatible_plan()))
 return close_graph(overlays)

def normalize_owned_draft():
 for path in HERE.rglob('*.py'):
  text=path.read_text().replace('planning.betasimrc02.runtime-betasim25.', 'planning.betasimrc02.runtime-betasim25-repair01.').replace("'planning.betasimrc02.runtime-betasim25'", "'planning.betasimrc02.runtime-betasim25-repair01'").replace("'betasim25-'", "'betasim25-repair01-'").replace("'.local/betaintegrated01/betasim-runtime-betasim25'", "'.local/betaintegrated01/betasim-runtime-betasim25-repair01'")
  revise(str(path.relative_to(HERE)),text.encode())
 # Carry the first failed cohort as immutable originals, not reusable runway.
 path=HERE/'lifecycle.py';text=path.read_text();tree=ast.parse(text)
 node=next(n for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='RETAINED_HISTORY'for t in n.targets))
 history=ast.literal_eval(node.value)
 import stat
 envelope=ROOT/'evidence/betasim-g3-life'
 for current in envelope.rglob('*'):
  need(not current.is_symlink(),'DIAGNOSTIC_NO_SYMLINK')
  if current.is_file():
   st=current.stat();raw=current.read_bytes();name=str(current.relative_to(envelope))
   row={'sha256':sha(raw),'bytes':len(raw),'physicalBytes':st.st_blocks*512,'mode':stat.S_IMODE(st.st_mode)}
   need(name not in history or history[name]==row,'RETAINED_DIAGNOSTIC_DRIFT:'+name)
   history[name]=row
 need(len(history)==114 and sum(v['physicalBytes']for v in history.values())==1343488,'EXACT_OLD_FAILED_COHORT_CUT')
 lines=text.splitlines(keepends=True);lines[node.lineno-1:node.end_lineno]=['RETAINED_HISTORY = '+repr(history)+'\n'];text=''.join(lines)
 text=text.replace("EVIDENCE = ENVELOPE_ROOT / 'runtime-betasim25'","EVIDENCE = ENVELOPE_ROOT / 'runtime-betasim25-repair01'").replace("TERMINAL = ENVELOPE_ROOT / 'runtime-betasim25-terminal.json'","TERMINAL = ENVELOPE_ROOT / 'runtime-betasim25-repair01-terminal.json'").replace('or rel==COHORT_NAMES[0]','or rel==EVIDENCE.name')
 if 'check_ingress()\n    path=Path(path)' not in text:
  text=text.replace('def _write_exact(path,raw,*,append,expected_offset,terminal):\n', 'def _write_exact(path,raw,*,append,expected_offset,terminal):\n    from .early_epoch import check_ingress\n    check_ingress()\n')
 revise('lifecycle.py',text.encode())
 path=HERE/'funding_scope.py';text=path.read_text().replace("'wholeMilestoneFuturePhysicalBytes':3*proof['wholePhysicalMaximumBytes']","'wholeMilestoneFuturePhysicalBytes':2*proof['wholePhysicalMaximumBytes']");revise('funding_scope.py',text.encode())
 path=HERE/'entry.py';text=path.read_text()
 marker='        result=read_cut(inventory,role_name);'
 if marker in text:
  text=text.replace(marker,"        from aeris_runtime.handoff_registry import REGISTRY_REL,REGISTRY_CHARGE,source_projection_owner\n        if not (ROOT/REGISTRY_REL).exists():\n            from aeris_runtime.metadata_campaign import _read_cut\n            result=_read_cut(inventory,role_name,handoff_owner=source_projection_owner(),registry_future=REGISTRY_CHARGE)\n        else:result=read_cut(inventory,role_name)\n        ")
 if 'def profile_provision():\n    from .early_epoch' not in text:text=text.replace('def profile_provision():\n', 'def profile_provision():\n    from .early_epoch import check_ingress\n    check_ingress()\n')
 old="        from aeris_runtime.inventory import observe_fresh_avd_absence\n        proof=observe_fresh_avd_absence()\n        inventory=Inventory(ROOT/'evidence/betarc01'/slot,ROOT/'planning/betarc01',proof.path,proof,artifact_root=ROOT/'evidence/nativejournal17/candidates',preview=True)"
 new="        from .early_epoch import selected_avd_data\n        avd,baseline=selected_avd_data(role_name)\n        inventory=Inventory(ROOT/'evidence/betarc01'/slot,ROOT/'planning/betarc01',avd,baseline,artifact_root=ROOT/'evidence/nativejournal17/candidates',preview=True)"
 if old in text:text=text.replace(old,new)
 revise('entry.py',text.encode())
 path=HERE/'history_phase.py';text=path.read_text()
 if 'def _publish(self, path, value):\n        from .early_epoch' not in text:text=text.replace('    def _publish(self, path, value):\n', '    def _publish(self, path, value):\n        from .early_epoch import check_ingress\n        check_ingress()\n')
 revise('history_phase.py',text.encode())
 path=HERE/'diagnostic_pack.py';text=path.read_text()
 if 'def future_cohort_names():' not in text:
  position=text.index('def administrative_cut(')
  helper="""def future_cohort_names():
 names=L.COHORT_NAMES;current=L.EVIDENCE.name
 need(type(names)is tuple and len(names)==3 and len(set(names))==3 and current in names,'SOURCE_COHORT_CATALOGUE')
 index=names.index(current)
 for previous in names[:index]:
  need(previous+'-terminal.json' in L.RETAINED_HISTORY and any(n.startswith(previous+'/')for n in L.RETAINED_HISTORY),'PREVIOUS_COHORT_EXACT_RETAINED_ORIGINALS')
 for reserved in names[index+1:]:
  need(not(L.ENVELOPE_ROOT/reserved).exists()and not(L.ENVELOPE_ROOT/(reserved+'-terminal.json')).exists(),'RESERVED_COHORT_ALREADY_MATERIALIZED')
 return names[index+1:]

"""
  text=text[:position]+helper+text[position:]
 text=text.replace('future=remaining_control_raw+max(0,4096-final)+2*148*1024','future=remaining_control_raw+max(0,4096-final)+len(future_cohort_names())*148*1024')
 revise('diagnostic_pack.py',text.encode())

def apply_reviewed_patch(filename,allowed):
 patch=PREP/filename
 lines=patch.read_text().splitlines()
 before={line[6:] for line in lines if line.startswith('--- a/')}
 after={line[6:] for line in lines if line.startswith('+++ b/')}
 need(before==after==allowed,'REVIEWED_PATCH_EXACT_FILES:'+filename)
 for name in allowed:
  path=HERE/name
  need(path.is_file() and not any(p.is_symlink() for p in (path,*path.parents)),
       'REVIEWED_PATCH_NO_ALIAS:'+filename)
 args=['git','apply','-p1']
 applied=subprocess.run([*args,'--reverse','--check',str(patch)],cwd=HERE,capture_output=True)
 if applied.returncode:
  subprocess.run([*args,'--check',str(patch)],cwd=HERE,check=True)
  subprocess.run([*args,str(patch)],cwd=HERE,check=True)

def close_graph(overlays=()):
 normalize_owned_draft()
 apply_reviewed_patch('supervisor-cut.patch',{'entry.py','early_epoch.py',
  'runtime/source/aeris_runtime/handoff_registry.py','runtime/source/aeris_runtime/metadata_campaign.py'})
 apply_reviewed_patch('artifact-reserve.patch',{'entry.py','campaign_admission.py',
  'runtime/source/aeris_runtime/candidate.py'})
 # Re-derive after namespace normalization through the unchanged generator29b.
 area='.'.join(Path(NEW).parts)
 gate=importlib.import_module(area+'.bootstrap.avd_gate');contract=importlib.import_module(area+'.profile_contract')
 spec=contract.derive_spec(json.loads((BASE/'fresh-emulator-spec.json').read_bytes()),ROOT,gate)
 revise('fresh-emulator-spec.json',enc(spec))
 # All new helper/policy source is included explicitly; graph construction
 # walks real JS imports and source-held Python references, without actors.
 oldgraph=json.loads((BASE/'runtime/source/aeris_runtime/assets/product-input-closure.json').read_bytes())
 from aeris_runtime.product_inputs import discover
 from planning.betasimrc02.g3live.prepare import python_source_inputs
 helper_names=(*HELPERS,'early_epoch.py','node/companion.mjs','node/node-fence.mjs')
 helpers=[NEW+'/'+n for n in helper_names]
 seeds=[str(p.relative_to(ROOT))for p in PKG.rglob('*.py')]+[x for x in helpers if x.endswith('.py')]
 required=[x for x in python_source_inputs(seeds)if not x.startswith(str(PKG.relative_to(ROOT))+'/')]
 reads=[x.replace(OLD+'/',NEW+'/')for x in oldgraph['readInputs']]+required+helpers+[NEW+'/fresh-emulator-spec.json',str((PREP/'ARTIFACT-RESERVE-DECISION.json').relative_to(ROOT))]
 entries=[x.replace(OLD+'/',NEW+'/')for x in oldgraph['entrypoints']]
 from aeris_runtime.product_inputs import discover
 graph=discover(entries,list(dict.fromkeys(reads)))
 policy=json.loads((PKG/'assets/runtime-boundary.json').read_bytes());policy['activeRuntimeInputSetSHA256']=sha(enc(sorted(graph['pins'])))
 revise('runtime/source/aeris_runtime/assets/runtime-boundary.json',enc(policy))
 graph=discover(entries,list(dict.fromkeys(reads)));revise('runtime/source/aeris_runtime/assets/product-input-closure.json',enc(graph))
 from aeris_runtime.pipeline_contract import source_pins,sites,owners,health_contract
 from aeris_runtime.metadata_budget import observer_envelope
 from aeris_runtime.dependencies import LEAVES
 pins=dict(format='aeris-positive-campaign-writer-contract',version=4,sourceSHA256=source_pins(PKG),sites=sites(PKG,include_source_sha=False),siteFileHashBinding='SOURCE_SHA256_BY_EXACT_LOGICAL_MODULE',owners=owners(),envelope=observer_envelope(),frozenLeafSHA256={n:sha((ROOT/n).read_bytes())for n in LEAVES},productInputClosure=graph,healthContract=health_contract(),metadataBoundary='EXPLICIT_PREWRITE_HOOK_OR_PARENT_BOUNDED_PIPE')
 revise('runtime/source/aeris_runtime/assets/pipeline-writer-pins.json',enc(pins))
 return {'status':'DRAFT_SOURCE_COMPOSITION_NOT_SEALED_NOT_QA_NOT_CANDIDATE','sourceFiles':len(list(PKG.rglob('*.py')))+len(list(PKG.rglob('*.json')))+len(list(PKG.rglob('*.txt')))+len(list(PKG.rglob('*.parm'))),'productPins':len(graph['pins']),'helpers':len(helper_names),'overlays':sorted(overlays),'actorsStarted':False}

if __name__=='__main__':
 sys.dont_write_bytecode=True
 if '--finish-owned-draft' in sys.argv:
  sys.path[:0]=[str(PKG.parent),str(ROOT)];os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
  result=close_graph()
 else:result=compose()
 print(json.dumps(result,sort_keys=True))
