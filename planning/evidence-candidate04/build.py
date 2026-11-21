"""One successor ZIP; old capsules and failed owner remain read-only."""
from pathlib import Path
import hashlib,json,os,sys
from io import BytesIO
from difflib import SequenceMatcher
from tempfile import TemporaryDirectory
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED,ZIP_BZIP2
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=AREA/'runtime';OLD=REPO/'planning/beta-sim-integrated02';PATCH=REPO/'planning/evidence-writer03'
sys.path[:0]=[str(PATCH),str(OLD/'runtime-r2')]
from selected import originals,read as preimage,BASE_PATH,DIGEST
from polygon_capsule import parent_sources,load,use_selected,sha,canonical,BASE,PARENT,FIRST
SLOTS=('m5501','m5502','m5503','r931','m5504','r932','r933','m5505','r934','r935','m5506','m5507','r936','m5508','r937')
PREFIX='evidence-candidate04';PINS='aeris_runtime/assets/pipeline-writer-pins.json';PLAN='aeris_runtime/assets/release-plan-h13.json'

def publish(path,raw,mode=0o444):
 if path.exists():
  if path.read_bytes()!=raw:raise ValueError('SUCCESSOR_NO_OVERWRITE:'+str(path))
  return
 path.parent.mkdir(exist_ok=True,parents=True)
 fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,mode)
 with os.fdopen(fd,'wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())

def fingerprint(path):
 p=Path(path);s=p.lstat()
 if p.is_symlink()or not p.is_file()or s.st_nlink!=1:raise ValueError('HISTORY_REGULAR_ONE_LINK:'+str(p))
 return {'bytes':s.st_size,'mode':s.st_mode&511,'sha256':sha(p.read_bytes())}

def failed_proof(source):
 oldproof=json.loads(source['aeris_runtime/assets/failed-owner-proof.json'])
 case=REPO/'evidence/betarc01/m5401';ledger=case/'metadata-budget/metadata-ledger.json';raw=ledger.read_bytes();state=json.loads(raw)
 assert state['phase']=='FAILURE_DRAIN'and not state['closed']and state['failed']=='ValueError:MEMBER_NO_REATTACH_OR_UNCERTAIN_REUSE'
 q={**oldproof['quarantine'],**state['inFlight']};assert len(q)==14 and sum(sum(v.values())for v in q.values())==2285824
 paths=list(case.rglob('*'))+list(Path(state['releaseEscrow']['root']).rglob('*'))
 paths+=list((REPO/'evidence/betarc01/reports/beta-sim-integrated02-r2-ownership').rglob('*'))
 paths+=list((REPO/'evidence/betarc01/reports').glob('beta-sim-integrated02-r2-*'))
 paths=[p for p in paths if p.is_file()]
 # Root/controller stderr/stdout are originals, including the failed close traceback.
 capture=REPO/'evidence/betarc01/reports/beta-sim-integrated02-r2-supervisor.terminal'
 terminal=case/'reports/owner-terminal.json';capture_row=json.loads(capture.read_bytes())
 files={str(p.relative_to(REPO)):fingerprint(p)for p in paths}
 p={'candidateSHA256':DIGEST,'sourceIdentity':state['sourceIdentity'],'rootPID':state['rootPID'],'controllerPID':capture_row['controllerPID'],'files':files,'ledgerPath':str(ledger.relative_to(REPO)),'terminalPath':str(terminal.relative_to(REPO)),'captureTerminalPath':str(capture.relative_to(REPO)),'registryPath':'evidence/betarc01/reports/beta-sim-integrated02-r2-ownership','failedLedgerSHA256':sha(raw),'escrowSHA256':None,'sponsorLedgerSHA256':oldproof['failedLedgerSHA256'],'sponsorEscrowSHA256':oldproof['escrowSHA256'],'quarantinePrefix':oldproof['quarantine'],'quarantineCount':14,'quarantineBytes':2285824,'quarantineSHA256':sha(canonical(q)),'refundedBytes':0,'primaryFailure':'MEMBER_NO_REATTACH_OR_UNCERTAIN_REUSE'}
 # Use original typed escrow reader under R2 context, no writes or actor authority.
 with use_selected(OLD/'runtime-r2/polygon-capsule.zip',source):
  from aeris_runtime.metadata_campaign import Escrow
  cfg=json.loads(source['aeris_runtime/assets/integrated-release.json'])
  _,head,count=Escrow(Path(state['releaseEscrow']['root']),DIGEST,cfg).read();assert count==2
  p['escrowSHA256']=head
 return p

def build_source():
 base,old=originals();header,parent,_,_=parent_sources(BASE_PATH,base)
 with ZipFile(OLD/'runtime-r2/polygon-capsule.zip')as prior:policy=prior.read('policy.py')
 p=failed_proof(old);source=dict(old)
 # Old predecessor remains independently verifiable; no history fields rewritten.
 previous=source['aeris_runtime/failed_owner.py'].replace(b"assets/failed-owner-proof.json",b"assets/failed-owner-previous-proof.json").replace(b"assets/failed-owner-plan.json",b"assets/failed-owner-previous-plan.json")
 source['aeris_runtime/failed_owner_previous.py']=previous
 source['aeris_runtime/assets/failed-owner-previous-proof.json']=source['aeris_runtime/assets/failed-owner-proof.json']
 source['aeris_runtime/assets/failed-owner-previous-plan.json']=source['aeris_runtime/assets/failed-owner-plan.json']
 oldcfg=source['aeris_runtime/assets/integrated-release.json']
 # Namespace substitution is only for active source, never predecessor assets.
 for name,raw in list(source.items()):
  if name.endswith('.py')or name in ('emulator-spec.json','avd-index.ini'):
   if name.endswith('failed_owner_previous.py'):continue
   raw=raw.replace(b'beta-sim-integrated02-r2',PREFIX.encode()).replace(b'planning/beta-sim-integrated02/runtime-r2',b'planning/evidence-candidate04/runtime')
   source[name]=raw
 cfg=json.loads(oldcfg);cfg['metadataRoot']='evidence/betarc01/release-runtime-'+PREFIX;cfg['profileHome']='.local/betaintegrated01/betasim-runtime-'+PREFIX;cfg['profileSpec']='planning/evidence-candidate04/runtime/emulator-spec.json'
 oldslots=tuple(r['slot']for r in cfg['steps'])
 for step,slot in zip(cfg['steps'],SLOTS,strict=True):step.update(slot=slot,run=step['run'].replace('beta-sim-integrated02-r2',PREFIX))
 source['aeris_runtime/assets/integrated-release.json']=canonical(cfg)
 source['aeris_runtime/polygon_admission.py']=source['aeris_runtime/polygon_admission.py'].replace(repr(oldslots).encode(),repr(SLOTS).encode())
 t=source['aeris_runtime/raw_retention.py'].decode();import re
 t=re.sub(r'^ROLE_RUNS = .*$', 'ROLE_RUNS = '+repr({r['slot']:r['run']for r in cfg['steps']}),t,flags=re.M);source['aeris_runtime/raw_retention.py']=t.encode()
 # Prior active roots become explicitly retained, not available funds.
 t=source['aeris_runtime/inventory.py'];t=t.replace(b"'release-runtime-beta-sim-integrated02')",b"'release-runtime-beta-sim-integrated02','release-runtime-beta-sim-integrated02-r2')").replace(b"'m5301'}))",b"'m5301','m5401'}))");source['aeris_runtime/inventory.py']=t
 for file in (PATCH/'source').glob('*.py'):
  name='aeris_runtime/'+file.name
  # Do not add an unchanged base file to resolved without a corresponding delta.
  raw=file.read_bytes()
  try:before=preimage(name,old)
  except FileNotFoundError:before=None
  if name in old or raw!=before:source[name]=raw
 source['aeris_runtime/failed_owner.py']=(AREA/'failed_owner.py').read_bytes()
 source['aeris_runtime/assets/failed-owner-proof.json']=canonical(p)
 source['aeris_runtime/assets/failed-owner-plan.json']=oldcfg
 # Keep six lock guards: four source locks plus the actual immediate predecessor.
 t=source['aeris_runtime/admission_supervisor.py']
 old_locks=b"locks += [home / 'evidence/betarc01/m4901/metadata-budget/metadata-ledger.lock',\n              home / 'evidence/betarc01/release-runtime-betasim25-repair02/lock']"
 new_locks=b"locks += [home / 'evidence/betarc01/m5401/metadata-budget/metadata-ledger.lock',\n              home / 'evidence/betarc01/release-runtime-beta-sim-integrated02-r2/lock']"
 assert t.count(old_locks)==1;t=t.replace(old_locks,new_locks);source['aeris_runtime/admission_supervisor.py']=t
 # Count new source-owned startup reservations in the same owner pools.
 t=preimage('aeris_runtime/startup_budget.py',old).decode()
 t=t.replace("'producers':['Commands host queries']","'producers':['Commands host queries','RootIdentityQuery: two original ps receipts']")
 t=t.replace("peak['stream']=remaining['stream']", "peak['host_queries']=32768\n peak['command_receipts']+=4*16384\n peak['stream']=remaining['stream']")
 source['aeris_runtime/startup_budget.py']=t.encode()
 # R2 itself is now retained and charged with all original diagnostic bytes.
 t=source['aeris_runtime/launch_namespace.py'].decode();block="""    area=repo/'planning/beta-sim-integrated02/runtime-r2'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='a83f7c6983f7cf53bc44d9f5d7505489464458a968e8ee4066ea5c6e2c9c6cf2','EXACT_RETAINED_R2')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_R2_BOOTSTRAP');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/beta-sim-integrated02-r2-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False)
    require(sha(terminal)=='f201bbbb9e5c59f8daafc67fc96e3a4d5b07fa8a96c78613ca72b0dac1e750c9','RETAINED_R2_FAILURE_TERMINAL')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'integrated02-r2','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
"""
 assert t.count('    return result\n')==1;t=t.replace('    return result\n',block+'    return result\n');source['aeris_runtime/launch_namespace.py']=t.encode()
 spec=json.loads(source['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=sha(source['avd-index.ini']);source['emulator-spec.json']=canonical(spec)
 header={**header,'parent':PARENT,'scope':'BETA_SIM_INTEGRATED_G0_G4_15','diagnostic':{'additionalBytes':148*1024,'attempts':1,'slot':SLOTS[0]},'roles':[[n,s,760 if n=='integrated'else 180]for n,s in zip(FIRST,SLOTS,strict=True)]}
 return base,header,parent,source,policy,p

def bundle(header,parent,source,policy):
 changes={}
 for name,raw in source.items():
  before=parent.get(name)
  if before is None:
   f=BASE_PATH/'source'/name;before=f.read_bytes()if f.is_file()else b''
  if before==raw:continue
  a,b=before.splitlines(keepends=True),raw.splitlines(keepends=True)
  changes[name]=[[i,j,b''.join(b[k:l]).decode()]for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes()if tag!='equal']
 parts={'changes.json':canonical(changes),'policy.py':policy}
 manifest={**header,'bootstrap':{n:sha((HERE/n).read_bytes())for n in('polygon_capsule.py','launcher.py')},'members':{n:sha(v)for n,v in parts.items()},'resolved':{n:sha(v)for n,v in source.items()}}
 buf=BytesIO()
 with ZipFile(buf,'w',allowZip64=False)as z:
  z.writestr(ZipInfo('manifest.json'),canonical(manifest),compress_type=ZIP_DEFLATED,compresslevel=9)
  for n,v in sorted(parts.items()):z.writestr(ZipInfo(n),v,compress_type=ZIP_BZIP2,compresslevel=9)
 return buf.getvalue()

def prepare():
 HERE.mkdir(exist_ok=True)
 loader=(OLD/'runtime-r2/polygon_capsule.py').read_bytes()
 # Header selects exactly the new slots, unchanged finite catalogue and caps.
 import re
 loader=re.sub(rb'^SLOTS = .*$',('SLOTS = '+repr(SLOTS)).encode(),loader,flags=re.M)
 publish(HERE/'polygon_capsule.py',loader,0o644);publish(HERE/'launcher.py',(OLD/'runtime-r2/launcher.py').read_bytes(),0o644)
 sys.path.insert(0,str(HERE))
 # The same loader text is used by draft and all future subprocesses.
 import importlib.util
 sp=importlib.util.spec_from_file_location('successor_loader',HERE/'polygon_capsule.py');mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
 base,header,parent,source,policy,p=build_source()
 # policy role bindings are imported from the active bootstrap, not a cached R2 module.
 with mod.use_selected(HERE/'polygon-capsule.zip',source):
  from aeris_runtime.integrated_release import compatible_plan,config
  plan=compatible_plan();config()
 source[PLAN]=canonical(plan);header['rolePlan']=sha(canonical(plan['roles']));source[PINS]=b'{"draft":true}\n'
 with TemporaryDirectory(prefix='.draft-',dir=AREA)as tmp:
  path=Path(tmp)/'draft.zip';raw=bundle(header,parent,source,policy);publish(path,raw)
  _,resolved,_,_=mod.load(path,sha(raw),BASE_PATH,base)
  with mod.use_selected(path,resolved):
   from aeris_runtime.pipeline_contract import compact_writer_pins
   source[PINS]=compact_writer_pins()
 raw=bundle(header,parent,source,policy)
 return mod,base,header,source,raw,p

if __name__=='__main__':
 mod,base,header,source,raw,proof=prepare()
 # No seal before the artifact projection is measured. Keep the draft in memory.
 (AREA/'draft-shape.json').write_text(json.dumps({'sha256':sha(raw),'logicalBytes':len(raw),'deltaCount':len(json.loads(ZipFile(BytesIO(raw)).read('changes.json'))),'sourceCount':len(source),'failedOwnerSHA256':proof['failedLedgerSHA256'],'quarantineCount':14,'quarantineBytes':proof['quarantineBytes'],'sealed':False},indent=2)+'\n')
 print((AREA/'draft-shape.json').read_text())
