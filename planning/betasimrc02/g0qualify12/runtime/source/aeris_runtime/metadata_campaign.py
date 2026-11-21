"""Cold-boundary escrow: one lifetime metadata pool, one active runtime owner.

No hot write acquires this lock. Existing MetadataBudget remains the sole live
writer boundary. Only a source-verified, normally closed owner can transfer its
unspent pool; a crash, ambiguous commit or failed owner never releases credit.
"""
from pathlib import Path
from contextlib import contextmanager
import fcntl,hashlib,json,os,stat,shutil
from .integrated_release import config,enabled,metadata_root,need,canonical

CONTROL=2**20
SNAPSHOT=16384
BLOCK=4096
# Public snapshot/CONTROL caps remain unchanged. This selected normal profile
# funds one final ledger version per future slot plus ONE active pending copy.
PROFILE_SNAPSHOT=8192
AUTHORITY_PER_ROLE=12*1024
HANDOFF_PER_ROLE=8*1024

def future_plan(plan,*,completed=0,snapshots=0,lock_present=False):
 from .metadata_budget import LEDGER
 count=len(plan['steps'])
 need(type(completed)is int and 0<=completed<=count,'ESCROW_FUTURE_COMPLETED')
 need(type(snapshots)is int and 0<=snapshots<=2*count+1,'ESCROW_FUTURE_SNAPSHOTS')
 need(type(lock_present)is bool,'ESCROW_FUTURE_LOCK')
 remaining=count-completed
 ledger=(remaining+1)*(LEDGER//2)if remaining else 0
 # Authority pairs stay fully funded, including the currently authorized role.
 # Their current actual bytes are never subtracted or refunded from history.
 control=(2*count+1-snapshots)*(PROFILE_SNAPSHOT+BLOCK)+(0 if lock_present else BLOCK)+remaining*(AUTHORITY_PER_ROLE+HANDOFF_PER_ROLE)
 need(control<=CONTROL,'ESCROW_SOURCE_CONTROL_PROFILE_FITS')
 return {'ledgerVersionBytes':ledger,'controlBytes':control,
  'futureLocalLedgers':remaining,'maximumActivePendingVersions':1 if remaining else 0,
  'normalStatePhysicalBytes':PROFILE_SNAPSHOT,'authorityPerRoleBytes':AUTHORITY_PER_ROLE,'eligibilityHandoffPerRoleBytes':HANDOFF_PER_ROLE,
  'ledgerHardGuardBytes':LEDGER,'controlHardGuardBytes':CONTROL}

def _read_fixed(path,maximum,tag):
 need(not any(q.is_symlink()for q in[path,*path.parents]),'ESCROW_'+tag+'_NO_ALIAS')
 with path.open('rb')as stream:
  before=os.fstat(stream.fileno())
  need(stat.S_ISREG(before.st_mode)and before.st_nlink==1 and before.st_size<=maximum and before.st_blocks*512<=maximum,'ESCROW_'+tag+'_PHYSICAL_BOUND')
  raw=stream.read(maximum+1);after=os.fstat(stream.fileno())
 key=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
 need(key(before)==key(after)and len(raw)==before.st_size,'ESCROW_'+tag+'_STABLE_ORIGINAL')
 return raw

def disk_guard(root,charge):
 need(shutil.disk_usage(root).free-charge>=10*2**30+256*2**20,'ESCROW_PER_WRITE_DISK_FLOOR')

class Escrow:
 def __init__(self,root,release,plan,*,mock=False):
  self.root=Path(root).absolute();self.release=release;self.plan=plan;self.mock=mock
  need(re.fullmatch('[a-f0-9]{64}',release)is not None,'ESCROW_RELEASE_SHA')
  need(not any(p.is_symlink()for p in[self.root,*self.root.parents]),'ESCROW_NO_ALIAS')
  self.plan_sha=hashlib.sha256(canonical(plan)).hexdigest()
 @contextmanager
 def locked(self):
  disk_guard(self.root.parent,2*BLOCK)
  self.created_root=not self.root.exists();self.root.mkdir(exist_ok=True)
  need(not any(p.is_symlink()for p in[self.root,*self.root.parents]),'ESCROW_NO_ALIAS')
  fd=os.open(self.root/'lock',os.O_RDWR|os.O_CREAT|getattr(os,'O_NOFOLLOW',0),0o600)
  try:
   st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size<=BLOCK and st.st_blocks*512<=BLOCK,'ESCROW_LOCK_IDENTITY')
   # Cold-boundary contention is refusal, never a wait on the input/Guardian path.
   fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   yield
  finally:os.close(fd)
 def read(self):
  need(not list(self.root.glob('intent-*')),'ESCROW_UNCERTAIN_PUBLICATION_NO_RETRY')
  names=sorted(self.root.glob('state-*.json'));need(len(names)<=2*len(self.plan['steps'])+1,'ESCROW_FINITE_SNAPSHOTS')
  previous='0'*64;state=None
  state_bound=PROFILE_SNAPSHOT if self.plan.get('storageProfile')=='SIM_BETA_STORAGE_V1'else SNAPSHOT
  for i,p in enumerate(names):
   need(p.name==f'state-{i:04d}.json'and not p.is_symlink(),'ESCROW_CONTIGUOUS_ORIGINALS')
   st=p.stat();need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size<=state_bound and st.st_blocks*512<=state_bound,'ESCROW_SNAPSHOT_BOUND')
   raw=p.read_bytes();v=json.loads(raw);need(canonical(v)==raw and v['previousSHA256']==previous and v['sequence']==i,'ESCROW_HASH_CHAIN')
   marker=self.root/f'committed-{i:04d}.json';need(marker.is_file()and not marker.is_symlink()and marker.stat().st_nlink==1 and marker.stat().st_size<=BLOCK and marker.stat().st_blocks*512<=BLOCK,'ESCROW_COMMIT_MARKER')
   need(json.loads(marker.read_bytes())=={'snapshotSHA256':hashlib.sha256(raw).hexdigest(),'sequence':i},'ESCROW_ORIGINAL_COMMIT_JOIN')
   need(v['release']==self.release and v['planSHA256']==self.plan_sha and v['mockOnly']is self.mock,'ESCROW_SOURCE_RELEASE')
   previous=hashlib.sha256(raw).hexdigest();state=v
  expected={'lock'}|{f'state-{i:04d}.json'for i in range(len(names))}|{f'committed-{i:04d}.json'for i in range(len(names))}
  need({p.name for p in self.root.iterdir()}==expected,'ESCROW_NO_UNREGISTERED_CONTROL_FILES')
  return state,previous,len(names)
 def save(self,state,previous,n):
  value={**state,'previousSHA256':previous,'sequence':n};raw=canonical(value)
  need(len(raw)<=PROFILE_SNAPSHOT and (n+1)*(PROFILE_SNAPSHOT+BLOCK)+BLOCK+len(self.plan['steps'])*(AUTHORITY_PER_ROLE+HANDOFF_PER_ROLE)<=CONTROL,'ESCROW_CONTROL_RESERVE')
  intent=self.root/f'intent-{n:04d}.json'
  disk_guard(self.root,PROFILE_SNAPSHOT+BLOCK)
  with intent.open('xb')as f:
   f.write(canonical({'snapshotSHA256':hashlib.sha256(raw).hexdigest(),'sequence':n}));f.flush();os.fsync(f.fileno());need(os.fstat(f.fileno()).st_blocks*512<=BLOCK,'ESCROW_MARKER_PHYSICAL_BOUND')
  fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
  with (self.root/f'state-{n:04d}.json').open('xb')as f:
   f.write(raw);f.flush();os.fsync(f.fileno());need(os.fstat(f.fileno()).st_blocks*512<=PROFILE_SNAPSHOT,'ESCROW_STATE_PHYSICAL_BOUND')
  fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
  os.rename(intent,self.root/f'committed-{n:04d}.json')
  fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
  return value
 def verify_closed_versions(self,state):
  from .metadata_budget import LEDGER,encoded
  count=state.get('completed');history=state.get('history')
  need(type(count)is int and 0<=count<=len(self.plan['steps'])and type(history)is list and len(history)==count,'ESCROW_CLOSED_HISTORY_SHAPE')
  for index,row in enumerate(history):
   slot=self.plan['steps'][index]['slot'];case=self.root.parent/slot
   need(type(row)is dict and set(row)=={'slot','terminalSHA256','ledgerSHA256'}and row['slot']==slot,'ESCROW_CLOSED_EXACT_ROLE')
   budget_root=case/'metadata-budget';pending=budget_root/'metadata-ledger.pending'
   need(not pending.exists()and not pending.is_symlink(),'ESCROW_CLOSED_NO_PENDING_VERSION')
   raw=_read_fixed(budget_root/'metadata-ledger.json',LEDGER//2,'CLOSED_LEDGER');local=json.loads(raw)
   need(hashlib.sha256(raw).hexdigest()==row['ledgerSHA256']and encoded(local)==raw,'ESCROW_CLOSED_LEDGER_SHA')
   need(local.get('closed')is True and local.get('phase')=='CLOSED'and not local.get('failed')and local.get('normalDrain')is None and not local.get('inFlight')and not local.get('leaseActors')and not local.get('normalReserve')and not local.get('normalCleanupReserve'),'ESCROW_CLOSED_NO_WRITER')
   need(local.get('sourceIdentity')==state['sourceIdentity']and local.get('releaseEscrow',{}).get('release')==self.release and local.get('releaseEscrow',{}).get('slot')==slot and local.get('releaseEscrow',{}).get('root')==str(self.root)and local.get('releaseEscrow',{}).get('planSHA256')==self.plan_sha,'ESCROW_CLOSED_SOURCE_JOIN')
   lock=budget_root/'metadata-ledger.lock';_read_fixed(lock,0,'CLOSED_LOCK')
   terminal=_read_fixed(case/'reports/owner-terminal.json',4096,'CLOSED_TERMINAL')
   need(hashlib.sha256(terminal).hexdigest()==row['terminalSHA256'],'ESCROW_CLOSED_TERMINAL_SHA')
  return count
 def claim(self,slot,current,identity):
  from .metadata_budget import OWNERS,CLOSURE,CLOSING_OWNERS,LEDGER,CAP
  from .integrated_release import roles
  from .startup_budget import require_budget
  names=[name for name,row in roles().items()if row['slot']==slot]
  need(len(names)==1,'ESCROW_DECLARED_STARTUP_ROLE')
  prior=self.read()[0]if self.root.exists()else None
  if prior is not None:need(prior['active']is None and self.plan['steps'][prior['completed']]['slot']==slot,'ESCROW_ACTIVE_OR_ORDER')
  require_budget(names[0],remaining=dict(OWNERS)if prior is None else prior['remaining'])
  with self.locked():
   state,previous,n=self.read();entry_charge=PROFILE_SNAPSHOT+BLOCK
   if state is not None:self.verify_closed_versions(state)
   if state is None:
    need(self.created_root,'ESCROW_EXISTING_EMPTY_ROOT_NOT_FRESH')
    need(slot==self.plan['steps'][0]['slot'],'ESCROW_MUST_BEGIN_WITH_INSTALL')
    # Include all remaining ledgers and control snapshots up front, not 60MiB
    # once per slot. No old evidence is deleted or excluded from live inventory.
    obligation=future_plan(self.plan);future=sum(OWNERS.values())+CLOSURE+obligation['ledgerVersionBytes']+obligation['controlBytes']
    need(type(current)is int and current>=0 and current+future<=CAP,'ESCROW_WHOLE_METADATA_ADMISSION')
    state=self.save(dict(release=self.release,planSHA256=self.plan_sha,mockOnly=self.mock,
     sourceIdentity=identity,remaining=dict(OWNERS),closureRemaining=CLOSURE,closingOwners=dict(CLOSING_OWNERS),
     completed=0,active=None,history=[],exportUsedBytes=0),previous,n)
    state,previous,n=self.read();entry_charge+=PROFILE_SNAPSHOT+2*BLOCK
   need(state['sourceIdentity']==identity and state['active']is None,'ESCROW_ACTIVE_OR_SOURCE_DRIFT')
   from .metadata_budget import require_normal_reserve
   require_normal_reserve(state['remaining'])
   at=state['completed'];need(at<len(self.plan['steps'])and self.plan['steps'][at]['slot']==slot,'ESCROW_ORDER_NO_RETRY')
   obligation=future_plan(self.plan,completed=at,snapshots=n+1,lock_present=True)
   future_other=obligation['ledgerVersionBytes']-LEDGER+obligation['controlBytes']
   need(current+entry_charge+sum(state['remaining'].values())+state['closureRemaining']+LEDGER+future_other<=CAP,'ESCROW_GLOBAL_CAP')
   state['active']={'slot':slot,'sourceIdentity':identity,'entryMetadataBytes':current,'ownerPID':os.getpid()}
   self.save(state,previous,n)
   return dict(remaining=state['remaining'],closureRemaining=state['closureRemaining'],closingOwners=state['closingOwners'],priorExportBytes=state['exportUsedBytes'],
    futureOtherBytes=future_other,entryChargeBytes=entry_charge,planSHA256=self.plan_sha,
    root=str(self.root),slot=slot,release=self.release)
 def commit_closed(self,slot,local,terminal_sha):
  from .metadata_budget import OWNERS,LEDGER,encoded
  with self.locked():
   state,previous,n=self.read();need(state is not None and state['active']is not None and state['active']['slot']==slot,'ESCROW_EXACT_ACTIVE')
   need(not local.get('normalCleanupReserve')and not local.get('normalReserve')and local.get('closed')is True and local.get('phase')=='CLOSED'and local.get('normalDrain')is None and not local.get('failed')and not local['inFlight']and not local['leaseActors'],'ESCROW_NO_LIVE_WRITER')
   completed_cap=local.get('normalDrainClosed')or{}
   need(completed_cap.get('release')==self.release and completed_cap.get('slot')==slot and completed_cap.get('sourceIdentity')==state['sourceIdentity'],'ESCROW_COMPLETED_NORMAL_CAPABILITY')
   need(local['sourceIdentity']==state['sourceIdentity']and local['releaseEscrow']['release']==self.release and
    local['releaseEscrow']['slot']==slot and local['releaseEscrow']['root']==str(self.root)and
    local['releaseEscrow']['planSHA256']==self.plan_sha,'ESCROW_LOCAL_SOURCE')
   need(set(local['remaining'])==set(OWNERS)and all(type(v)is int and 0<=v<=state['remaining'][k]for k,v in local['remaining'].items()),'ESCROW_NO_OWNER_REFUND')
   need(local['closureRemaining']==state['closureRemaining'],'ESCROW_NORMAL_MUST_NOT_SPEND_EMERGENCY_CLOSURE')
   need(set(local['closingOwners'])==set(state['closingOwners'])and all(type(v)is int and v==state['closingOwners'][k]for k,v in local['closingOwners'].items()),'ESCROW_CLOSING_OWNER_NO_REFUND')
   need(re.fullmatch('[a-f0-9]{64}',terminal_sha)is not None,'ESCROW_TERMINAL_SHA')
   exports=local.get('exports',{});need(local.get('campaignPriorExportBytes',state['exportUsedBytes'])==state['exportUsedBytes'],'ESCROW_EXPORT_HIGHWATER')
   need(all(x.get('closed')is True and type(x.get('reservedBytes'))is int and x['reservedBytes']>=0 for x in exports.values()),'ESCROW_EXPORTS_MUST_CLOSE')
   export_total=state['exportUsedBytes']+sum(x['reservedBytes']for x in exports.values())
   need(export_total<=192*2**20,'ESCROW_GLOBAL_EXPORT192_MIB')
   state['exportUsedBytes']=export_total
   state['remaining']=local['remaining'];state['closureRemaining']=local['closureRemaining'];state['closingOwners']=local['closingOwners']
   pending=self.root.parent/slot/'metadata-budget/metadata-ledger.pending';need(not pending.exists()and not pending.is_symlink(),'ESCROW_CLOSED_NO_PENDING_VERSION')
   ledger_raw=_read_fixed(self.root.parent/slot/'metadata-budget/metadata-ledger.json',LEDGER//2,'CLOSED_LEDGER')
   need(ledger_raw==encoded(local),'ESCROW_CLOSED_LOCAL_ORIGINAL')
   state['history'].append(dict(slot=slot,terminalSHA256=terminal_sha,ledgerSHA256=hashlib.sha256(ledger_raw).hexdigest()))
   state['completed']+=1;state['active']=None;self.save(state,previous,n)
   return dict(completed=state['completed'],total=len(self.plan['steps']),authorityRestored=False,flightAcceptance=False)

import re

def claim(budget,current):
 if not enabled():return None
 from .integrated_release import bound_candidate
 _,h,_=bound_candidate();v=config()
 need(budget.evidence.parent==metadata_root().parent,'ESCROW_OWNED_CASE_PARENT')
 return Escrow(metadata_root(),h,v).claim(budget.evidence.name,current,budget.source_identity())

def future_preview(slot,current):
 """Readonly mirror of claim admission; never creates a lock, ledger or slot."""
 from .metadata_budget import OWNERS,CLOSURE,LEDGER,CAP
 from .integrated_release import roles
 from .startup_budget import assess
 from .integrated_release import bound_candidate
 _,h,_=bound_candidate();v=config();root=metadata_root();e=Escrow(root,h,v)
 if root.exists():state,_,n=e.read()
 else:state,n=None,0
 if state is None:
  need(slot==v['steps'][0]['slot'],'ESCROW_INSTALL_FIRST')
  obligation=future_plan(v);future=sum(OWNERS.values())+CLOSURE+obligation['ledgerVersionBytes']+obligation['controlBytes']
 else:
  need(state['active']is None and v['steps'][state['completed']]['slot']==slot,'ESCROW_ACTIVE_OR_ORDER')
  e.verify_closed_versions(state)
  obligation=future_plan(v,completed=state['completed'],snapshots=n,lock_present=True)
  future=sum(state['remaining'].values())+state['closureRemaining']+obligation['ledgerVersionBytes']+obligation['controlBytes']
 from .metadata_budget import require_normal_reserve
 require_normal_reserve(dict(OWNERS)if state is None else state['remaining'])
 names=[name for name,row in roles().items()if row['slot']==slot];need(len(names)==1,'ESCROW_DECLARED_STARTUP_ROLE')
 startup=assess(names[0],remaining=dict(OWNERS)if state is None else state['remaining'])
 return {'futureBytes':future,'admitted':current+future<=CAP and startup['admitted'],'globalCapBytes':CAP,'actorsStarted':False,'startupBudget':startup}

def _finalize(owner):
 if not enabled():return None
 from .sdk_shutdown05 import normal_close
 need(owner.closed and owner.case is not None and owner.case['closed']is True,'ESCROW_NORMAL_CASE_CLOSE')
 normal_close(owner.root,owner.guardian_close_result['physicalClose'],owner.digest,owner.manifest,spec=owner.spec)
 path=owner.root/'reports/owner-terminal.json';raw=path.read_bytes();doc=json.loads(raw)
 need(doc.get('candidateSHA256')==owner.digest and doc.get('primaryFailure')is None and 'FAILED'not in doc.get('status','')and doc.get('authorityRestored',False)is False,'ESCROW_NORMAL_TERMINAL')
 if doc.get('expectedInterruption')is True:
  from .g3_lifecycle import verify_terminal
  verify_terminal(owner,doc)
 elif doc.get('readOnlyAPObservation')is True:
  from .g3_reboot import verify_terminal
  verify_terminal(owner,doc)
 budget=owner.budget
 with budget._locked():
  local=budget._state();budget._ready(local,True)
  need(local.get('phase')=='NORMAL_DRAIN'and not local['inFlight']and not local['leaseActors']and not local.get('failed')and getattr(owner,'failure',None)is None and getattr(owner,'guardian_close_failure',None)is None,'ESCROW_ALL_LOCAL_LEASES_CLOSED')
  cap=local.get('normalDrain')or{}
  need(local.get('rootPID')==os.getpid()and cap.get('rootPID')==os.getpid()and cap.get('release')==owner.digest and cap.get('slot')==owner.root.name and cap.get('sourceIdentity')==local['sourceIdentity'],'ESCROW_EXACT_NORMAL_ROOT_CAPABILITY')
  # Irreversible fence before transferring unused quotas. A failed global commit
  # leaves this owner closed and the global active step unresolved, without retry.
  budget._release_normal_reserve(local);local['closed']=True;local['phase']='CLOSED';local['normalDrainClosed']=local['normalDrain'];local['normalDrain']=None;budget._save(local)
 return Escrow(metadata_root(),owner.digest,config()).commit_closed(owner.root.name,local,hashlib.sha256(raw).hexdigest())


def finalize(owner):
 """A late failure never turns SDK exit0 into local/global normal acceptance."""
 try:return _finalize(owner)
 except BaseException as primary:
  budget=getattr(owner,'budget',None)
  if budget is not None:
   try:
    if budget.metadata_phase()=='CLOSED':primary.add_note('ESCROW_GLOBAL_COMMIT_FAILED_LOCAL_CLOSED_NO_REOPEN_OR_REFUND')
    else:budget.begin_failure_drain(primary)
   except BaseException as secondary:primary.add_note('ESCROW_FAILURE_REVOCATION_SECONDARY:'+type(secondary).__name__+':'+str(secondary)[:192])
  raise
