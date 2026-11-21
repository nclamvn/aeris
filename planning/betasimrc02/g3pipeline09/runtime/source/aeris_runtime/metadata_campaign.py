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
   st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and st.st_nlink==1,'ESCROW_LOCK_IDENTITY')
   # Cold-boundary contention is refusal, never a wait on the input/Guardian path.
   fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   yield
  finally:os.close(fd)
 def read(self):
  need(not list(self.root.glob('intent-*')),'ESCROW_UNCERTAIN_PUBLICATION_NO_RETRY')
  names=sorted(self.root.glob('state-*.json'));need(len(names)<=2*len(self.plan['steps'])+1,'ESCROW_FINITE_SNAPSHOTS')
  previous='0'*64;state=None
  for i,p in enumerate(names):
   need(p.name==f'state-{i:04d}.json'and not p.is_symlink(),'ESCROW_CONTIGUOUS_ORIGINALS')
   st=p.stat();need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size<=SNAPSHOT,'ESCROW_SNAPSHOT_BOUND')
   raw=p.read_bytes();v=json.loads(raw);need(canonical(v)==raw and v['previousSHA256']==previous and v['sequence']==i,'ESCROW_HASH_CHAIN')
   marker=self.root/f'committed-{i:04d}.json';need(marker.is_file()and not marker.is_symlink()and marker.stat().st_nlink==1 and marker.stat().st_size<=BLOCK,'ESCROW_COMMIT_MARKER')
   need(json.loads(marker.read_bytes())=={'snapshotSHA256':hashlib.sha256(raw).hexdigest(),'sequence':i},'ESCROW_ORIGINAL_COMMIT_JOIN')
   need(v['release']==self.release and v['planSHA256']==self.plan_sha and v['mockOnly']is self.mock,'ESCROW_SOURCE_RELEASE')
   previous=hashlib.sha256(raw).hexdigest();state=v
  expected={'lock'}|{f'state-{i:04d}.json'for i in range(len(names))}|{f'committed-{i:04d}.json'for i in range(len(names))}
  need({p.name for p in self.root.iterdir()}==expected,'ESCROW_NO_UNREGISTERED_CONTROL_FILES')
  return state,previous,len(names)
 def save(self,state,previous,n):
  value={**state,'previousSHA256':previous,'sequence':n};raw=canonical(value)
  need(len(raw)<=SNAPSHOT and (n+1)*(SNAPSHOT+BLOCK)+BLOCK<=CONTROL,'ESCROW_CONTROL_RESERVE')
  intent=self.root/f'intent-{n:04d}.json'
  disk_guard(self.root,SNAPSHOT+BLOCK)
  with intent.open('xb')as f:
   f.write(canonical({'snapshotSHA256':hashlib.sha256(raw).hexdigest(),'sequence':n}));f.flush();os.fsync(f.fileno())
  fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
  with (self.root/f'state-{n:04d}.json').open('xb')as f:
   f.write(raw);f.flush();os.fsync(f.fileno())
  fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
  os.rename(intent,self.root/f'committed-{n:04d}.json')
  fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
  return value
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
   state,previous,n=self.read();entry_charge=SNAPSHOT+BLOCK
   if state is None:
    need(self.created_root,'ESCROW_EXISTING_EMPTY_ROOT_NOT_FRESH')
    need(slot==self.plan['steps'][0]['slot'],'ESCROW_MUST_BEGIN_WITH_INSTALL')
    # Include all remaining ledgers and control snapshots up front, not 60MiB
    # once per slot. No old evidence is deleted or excluded from live inventory.
    future=sum(OWNERS.values())+CLOSURE+len(self.plan['steps'])*LEDGER+CONTROL
    need(type(current)is int and current>=0 and current+future<=CAP,'ESCROW_WHOLE_METADATA_ADMISSION')
    state=self.save(dict(release=self.release,planSHA256=self.plan_sha,mockOnly=self.mock,
     sourceIdentity=identity,remaining=dict(OWNERS),closureRemaining=CLOSURE,closingOwners=dict(CLOSING_OWNERS),
     completed=0,active=None,history=[],exportUsedBytes=0),previous,n)
    state,previous,n=self.read();entry_charge+=SNAPSHOT+2*BLOCK
   need(state['sourceIdentity']==identity and state['active']is None,'ESCROW_ACTIVE_OR_SOURCE_DRIFT')
   from .metadata_budget import require_normal_reserve
   require_normal_reserve(state['remaining'])
   at=state['completed'];need(at<len(self.plan['steps'])and self.plan['steps'][at]['slot']==slot,'ESCROW_ORDER_NO_RETRY')
   future_other=(len(self.plan['steps'])-at-1)*LEDGER+CONTROL-(n+1)*(SNAPSHOT+BLOCK)-BLOCK
   need(current+entry_charge+sum(state['remaining'].values())+state['closureRemaining']+LEDGER+future_other<=CAP,'ESCROW_GLOBAL_CAP')
   state['active']={'slot':slot,'sourceIdentity':identity,'entryMetadataBytes':current,'ownerPID':os.getpid()}
   self.save(state,previous,n)
   return dict(remaining=state['remaining'],closureRemaining=state['closureRemaining'],closingOwners=state['closingOwners'],priorExportBytes=state['exportUsedBytes'],
    futureOtherBytes=future_other,entryChargeBytes=entry_charge,planSHA256=self.plan_sha,
    root=str(self.root),slot=slot,release=self.release)
 def commit_closed(self,slot,local,terminal_sha):
  from .metadata_budget import OWNERS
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
   state['history'].append(dict(slot=slot,terminalSHA256=terminal_sha,ledgerSHA256=hashlib.sha256(canonical(local)).hexdigest()))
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
  future=sum(OWNERS.values())+CLOSURE+len(v['steps'])*LEDGER+CONTROL
 else:
  need(state['active']is None and v['steps'][state['completed']]['slot']==slot,'ESCROW_ACTIVE_OR_ORDER')
  future=sum(state['remaining'].values())+state['closureRemaining']+(len(v['steps'])-state['completed'])*LEDGER+CONTROL-n*(SNAPSHOT+BLOCK)-BLOCK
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
