"""Cold-boundary escrow: one lifetime metadata pool, one active runtime owner.

No hot write acquires this lock. Existing MetadataBudget remains the sole live
writer boundary. Only a source-verified, normally closed owner can transfer its
unspent pool; a crash, ambiguous commit or failed owner never releases credit.
"""
from pathlib import Path
from contextlib import contextmanager
import fcntl,hashlib,json,os,stat,shutil
import threading,time,weakref
import sys,types
from dataclasses import dataclass
from types import MappingProxyType
from .integrated_release import config,enabled,metadata_root,need,canonical

CONTROL=2**20
SNAPSHOT=16384
BLOCK=4096
# Public snapshot/CONTROL caps remain unchanged. This selected normal profile
# funds one final ledger version per future slot plus ONE active pending copy.
PROFILE_SNAPSHOT=8192
AUTHORITY_PER_ROLE=12*1024
HANDOFF_PER_ROLE=8*1024

STATE_ENCODING='AERIS_ESCROW_TYPED20'
ENCODED_STATE_BYTES=4096

def typed_states(plan):return plan.get('escrowStateEncoding')==STATE_ENCODING

def state_physical_bound(plan):return ENCODED_STATE_BYTES if typed_states(plan)else PROFILE_SNAPSHOT

def state_name(plan,index):return f"state-{index:04d}."+('esc20'if typed_states(plan)else'json')

def state_logical(raw,plan):
 if not typed_states(plan):return raw
 from .metadata_budget import OWNERS,CLOSING_OWNERS,CLOSURE
 from .escrow_codec import context,decode
 return decode(raw,context(plan,OWNERS,CLOSING_OWNERS,CLOSURE))

def state_wire(raw,plan):
 if not typed_states(plan):return raw
 from .metadata_budget import OWNERS,CLOSING_OWNERS,CLOSURE
 from .escrow_codec import context,encode
 return encode(raw,context(plan,OWNERS,CLOSING_OWNERS,CLOSURE))

@dataclass(frozen=True)
class ColdCut:
 """One process/thread-bound read result, never a serialized PASS permit."""
 data:object
 pid:int
 thread:int
 root:str
 role:str
 source_only:bool=False
 def __getitem__(self,key):return self.data[key]
 def get(self,key,default=None):return self.data.get(key,default)

_COLD_ISSUED={}

def _issue_cold(data,root,role,source_only):
 value=ColdCut(MappingProxyType(data),os.getpid(),threading.get_ident(),str(root),role,source_only)
 identity=id(value);digest=hashlib.sha256(repr(value.data).encode()).hexdigest()
 _COLD_ISSUED[identity]=(weakref.ref(value,lambda ref:_COLD_ISSUED.pop(identity,None)),digest)
 return value

def _require_issued_cold(value):
 row=_COLD_ISSUED.get(id(value))
 need(type(value)is ColdCut and row is not None and row[0]()is value and row[1]==hashlib.sha256(repr(value.data).encode()).hexdigest(),'COLD_CURRENT_UNALTERED_SOURCE_ISSUED_OBJECT')
 return value

def verify_cold_inventory(inventory):
 """Bind the two executing scan methods to the selected held Python source."""
 from .inventory import Inventory
 need(type(inventory)is Inventory,'COLD_EXACT_SELECTED_INVENTORY')
 need(not any(name in inventory.__dict__ for name in('__call__','cold_control_snapshot')),'COLD_NO_INSTANCE_SCAN_OVERRIDE')
 module=sys.modules[Inventory.__module__];source=Path(module.__file__)
 compiled=compile(module.__loader__.get_data(str(source)),str(source),'exec',dont_inherit=True)
 classes=[c for c in compiled.co_consts if type(c)is types.CodeType and c.co_name=='Inventory']
 need(len(classes)==1,'COLD_HELD_INVENTORY_CLASS')
 for name in('__call__','cold_control_snapshot'):
  expected=[c for c in classes[0].co_consts if type(c)is types.CodeType and c.co_name==name]
  method=getattr(inventory,name)
  need(len(expected)==1 and type(method)is types.MethodType and method.__self__ is inventory and method.__func__ is getattr(Inventory,name),'COLD_ORIGINAL_BOUND_SCAN')
  function=method.__func__
  need(function.__code__==expected[0]and function.__globals__ is vars(module)and function.__defaults__ is None and function.__kwdefaults__ is None and function.__closure__ is None,'COLD_HELD_EXECUTING_SCAN_SOURCE')
 helper=getattr(module,'artifact_read_owner',None);expected=[c for c in compiled.co_consts if type(c)is types.CodeType and c.co_name=='artifact_read_owner']
 need(len(expected)==1 and type(helper)is types.FunctionType and helper.__code__==expected[0]and helper.__globals__ is vars(module)and helper.__defaults__ is None,'COLD_HELD_ARTIFACT_OWNER_CLASSIFIER')
 if getattr(inventory,'freshAVDAbsence',None)is not None:
  proof=inventory.freshAVDAbsence;kind=getattr(module,'FreshAVDAbsenceProof',None)
  need(type(proof)is kind,'COLD_EXACT_SOURCE_FUTURE_ABSENCE_CLASS')
  declared=[c for c in compiled.co_consts if type(c)is types.CodeType and c.co_name=='FreshAVDAbsenceProof']
  need(len(declared)==1,'COLD_FUTURE_ABSENCE_HELD_CLASS')
  for name in('check','as_dict'):
   expected=[c for c in declared[0].co_consts if type(c)is types.CodeType and c.co_name==name]
   method=getattr(proof,name)
   need(len(expected)==1 and type(method)is types.MethodType and method.__func__ is getattr(kind,name)and method.__self__ is proof and method.__func__.__code__==expected[0]and method.__func__.__globals__ is vars(module),'COLD_FUTURE_ABSENCE_EXECUTING_METHOD')
  for name in('_absence_original','observe_fresh_avd_absence'):
   helper=getattr(module,name,None);expected=[c for c in compiled.co_consts if type(c)is types.CodeType and c.co_name==name]
   need(len(expected)==1 and type(helper)is types.FunctionType and helper.__code__==expected[0]and helper.__globals__ is vars(module),'COLD_FUTURE_ABSENCE_EXECUTING_SOURCE')
 return True

def future_plan(plan,*,completed=0,snapshots=0,lock_present=False,authority_hold_blocks=None):
 from .resource_model import campaign_file_future
 need(len(plan['steps'])==15 or len(plan['steps'])==6 and plan.get('qualificationScope')=='SHORT_NATIVE_SITL_QUALIFICATION_V1','ESCROW_EXACT_SELECTED_ROLE_CATALOGUE')
 return campaign_file_future(role_count=len(plan['steps']),completed=completed,snapshots=snapshots,lock_present=lock_present,authority_hold_blocks=authority_hold_blocks,state_encoding=STATE_ENCODING if typed_states(plan)else'JSON8K')

def _read_cut(inventory,role_name,*,expected_current=None,handoff_owner=None,registry_future=0,registry_permit=None,supervisor_binding=None):
 """The sole source-bound cold projection: preview/claim/restart use this cut.

No lock or ledger is created. This API is deliberately unavailable to live
Guardian/input paths; the original Budget consumes only the compact held sum.
"""
 from .inventory import Inventory
 from .paths import repository
 from .control_publications import context_from_selected,authority_obligations,observe_authority
 from .resource_model import Catalogue,Obligation,Observation,snapshot
 from .obligation_reader import collect_cut,snapshot_from_cut,exact_json
 from .metadata_budget import LEDGER,OWNERS,CLOSURE,CLOSING_OWNERS
 need(type(inventory)is Inventory,'COLD_EXACT_SELECTED_INVENTORY')
 source_only=inventory.preview and os.environ.get('AERIS_CANDIDATE_SHA256')=='0'*64
 if supervisor_binding is not None:
  need(inventory.preview is True and not source_only and registry_permit is None
       and registry_future == 0,'COLD_SUPERVISOR_READONLY_CUT_ONLY')
 if source_only:
  from .control_publications import context_from_source_preview
  context=context_from_source_preview(role_name,inventory)
 else:context=context_from_selected(role_name)
 plan=config();home=repository();release=metadata_root()
 verify_cold_inventory(inventory)
 e=Escrow(release,context.candidate,plan)
 if release.exists():state,previous,n=e.read()
 else:state,previous,n=None,'0'*64,0
 if state is None:
  need(not release.exists(),'COLD_EXISTING_EMPTY_RELEASE_NOT_FRESH');at=0
 else:
  need(state['active']is None,'COLD_ACTIVE_OR_FAILED_OWNERSHIP_NO_RETRY')
  at=e.verify_closed_versions(state)
  need(state['sourceIdentity']==context.source,'COLD_ESCROW_SOURCE_JOIN')
 need((at<len(context.roles) and context.roles[at][0]==role_name)or(at==len(context.roles) and context.roles[-1][0]==role_name),'COLD_NEXT_DECLARED_ROLE')
 if supervisor_binding is not None:
  need(at > 0 and previous == supervisor_binding[1],'COLD_SUPERVISOR_PREFIX_CHANGED')
 selected=context.roles[min(at,len(context.roles)-1)];root_rel=release.relative_to(home).as_posix()
 obligations=list(authority_obligations(context))
 for index in range(2*len(context.roles)+1):
  obligations.append(Obligation(f'state:{index}','metadata',state_physical_bound(plan),f'{root_rel}/'+state_name(plan,index),'escrow-state'))
  obligations.append(Obligation(f'commit:{index}','metadata',BLOCK,f'{root_rel}/committed-{index:04d}.json','escrow-commit'))
 obligations.append(Obligation('escrow-lock','metadata',BLOCK,f'{root_rel}/lock','escrow-lock'))
 for role,slot in context.roles:
  obligations.append(Obligation('ledger:'+slot,'metadata',LEDGER//2,f'evidence/betarc01/{slot}/metadata-budget/metadata-ledger.json','local-ledger',role,slot))
 obligations.append(Obligation('ledger-pending-window','metadata',LEDGER//2 if at<len(context.roles) else 0,f'evidence/betarc01/{selected[1]}/metadata-budget/metadata-ledger.pending','pending-window',*selected))
 extra=()
 if registry_permit is not None or supervisor_binding is not None:
  from .handoff_registry import registry_obligations,REGISTRY_REL,_read_registry
  if registry_permit is not None:
   registry_permit.check()
  if registry_permit is not None:
   REGISTRY_REL=registry_permit.registry.relative_to(home).as_posix()
   _, registry_head=_read_registry(registry_permit.registry, selected_slots=registry_permit.slots)
  else:_, registry_head=_read_registry(home/REGISTRY_REL)
  if supervisor_binding is not None:
   need(registry_head == supervisor_binding[0],'COLD_SUPERVISOR_REGISTRY_CHANGED')
  extra=registry_obligations(REGISTRY_REL);obligations.extend(extra)
 catalogue=Catalogue(context.source,context.roles,tuple(obligations),context.candidate)
 paths=tuple(str(home/o.path)for o in obligations)
 fs=collect_cut(home,tuple((o,o.maximum)for o in obligations),lambda:inventory.cold_control_snapshot(paths),source=context.source)
 if supervisor_binding is not None:
  committed = fs.original(REGISTRY_REL+'/COMMITTED.json')
  sealed = fs.original(REGISTRY_REL+'/SEALED.json')
  prepared = fs.original(REGISTRY_REL+'/PREPARED.json')
  need(committed is not None and sealed is not None and prepared is not None
       and committed.sha256 == supervisor_binding[0]
       and exact_json(committed)['sealedSHA256'] == sealed.sha256
       and exact_json(sealed)['preparedSHA256'] == prepared.sha256,
       'COLD_SUPERVISOR_INVENTORY_REGISTRY_CHANGED')
 observations=list(observe_authority(fs,context,root=home,completed=at));by_id={o.identity:o for o in obligations}
 def row(o,status,original,reason=''):
  return Observation(o.identity,status,0 if original is None else original.physical,0 if original is None else len(original.raw),''if original is None else original.sha256,reason,context.source,o.role,o.slot,fs.identity)
 for index in range(2*len(context.roles)+1):
  so=by_id[f'state:{index}'];mo=by_id[f'commit:{index}'];original=fs.original(so.path);marker=fs.original(mo.path)
  if index>=n:
   observations.extend((row(so,'UNPUBLISHED'if original is None else'INVALID',original,'UNEXPECTED_FUTURE_CHECKPOINT'),row(mo,'UNPUBLISHED'if marker is None else'INVALID',marker,'UNEXPECTED_FUTURE_MARKER')));continue
  need(original is not None and marker is not None,'COLD_ESCROW_ORIGINAL_MISSING')
  logical=state_logical(original.raw,plan);value=json.loads(logical);need(canonical(value)==logical,'COLD_STATE_CANONICAL');logical_sha=hashlib.sha256(logical).hexdigest();mark=exact_json(marker)
  need(value['sequence']==index and value['release']==context.candidate and value['planSHA256']==e.plan_sha and value['sourceIdentity']==context.source,'COLD_ESCROW_CUT_JOIN')
  need(mark=={'snapshotSHA256':logical_sha,'sequence':index},'COLD_MARKER_CUT_JOIN')
  if index==n-1:need(logical_sha==previous and value==state,'COLD_ESCROW_CHANGED_BEFORE_INVENTORY')
  observations.extend((row(so,'PUBLISHED',original),row(mo,'PUBLISHED',marker)))
 lock=by_id['escrow-lock'];original=fs.original(lock.path)
 if n:
  need(original is not None and original.raw==b'','COLD_ESCROW_LOCK_ORIGINAL')
  observations.append(row(lock,'PUBLISHED',original))
 else:observations.append(row(lock,'UNPUBLISHED'if original is None else'INVALID',original,'UNEXPECTED_RELEASE_LOCK'))
 for index,(role,slot)in enumerate(context.roles):
  o=by_id['ledger:'+slot];original=fs.original(o.path)
  if index<at:
   need(original is not None and original.sha256==state['history'][index]['ledgerSHA256'],'COLD_CLOSED_LEDGER_CUT_JOIN')
   observations.append(row(o,'PUBLISHED',original))
  else:observations.append(row(o,'UNPUBLISHED'if original is None else'INVALID',original,'UNEXPECTED_UNCLAIMED_LOCAL_LEDGER'))
 o=by_id['ledger-pending-window'];original=fs.original(o.path)
 observations.append(row(o,'UNPUBLISHED'if original is None else'UNCERTAIN',original,'PENDING_LEDGER_NO_RETRY'))
 owner=handoff_owner if state is None else {'remaining':state['remaining'],'closureRemaining':state['closureRemaining'],'closingOwners':state['closingOwners'],'phase':'LIVE'}
 if handoff_owner is not None and state is not None:
  # Predecessor's unresolved token is retained as unavailable historical money,
  # never attached as an actor/lease of a new local ledger.
  owner['inFlight']=handoff_owner['inFlight']
 for o in extra:
  original=fs.original(o.path);need(original is not None,'COLD_HANDOFF_REGISTRY_ORIGINAL_REQUIRED')
  observations.append(row(o,'PUBLISHED',original))
 cut=snapshot_from_cut(catalogue,fs,owner,tuple(observations),expected_current=expected_current)
 if registry_future:
  # Explicit prepublication only: the registry is charged once from campaign
  # and its whole finite allocation is still future at this cut.
  from .resource_model import project_funding
  projected=project_funding(cut.actual,owner,cut.future+registry_future)
  from dataclasses import replace
  cut=replace(projected,blockers=tuple(dict.fromkeys((*cut.blockers,*projected.blockers))),obligations=cut.obligations,inventory_cut_id=fs.identity)
 holds={identity:amount for identity,_,amount in cut.obligations}
 authority=[]
 for role,slot in context.roles:
  authority.append([holds[o.identity]//BLOCK for o in authority_obligations(context)if o.role==role])
 future=future_plan(plan,completed=at,snapshots=n,lock_present=bool(n),authority_hold_blocks=authority)
 need(cut.future-registry_future==future['ledgerVersionBytes']+future['controlBytes'],'COLD_CATALOGUE_AND_LIFECYCLE_PLAN_AGREE')
 data={'cut':cut,'filesystemCut':fs,'catalogue':catalogue,'observations':tuple(observations),'futurePlan':future,
  'authorityHoldBlocks':authority,'completed':at,'snapshots':n,'state':state,'currentBytes':fs.metadata_bytes,
  'futureBytes':cut.total-cut.actual,'admitted':cut.admitted,'sourceIdentity':context.source,'candidateSHA256':context.candidate,
  'stateSHA256':previous,'planSHA256':e.plan_sha,'sourceOnly':source_only,'complete':at==len(context.roles),'actorsStarted':False,'fundingOwner':owner}
 if supervisor_binding is not None:
  return MappingProxyType(data)
 return _issue_cold(data,release,role_name,source_only)

def read_supervisor_cut(inventory, role_name, fence):
 """Read the successor budget while the supervisor holds the predecessor fence."""
 from .handoff_registry import observe_supervisor_prefix
 from .inventory import Inventory
 need(type(inventory) is Inventory and inventory.preview is True,
      'COLD_SUPERVISOR_EXACT_PREVIEW_INVENTORY')
 owner, binding = observe_supervisor_prefix(inventory.evidence/'metadata-budget',
                                            role_name, fence)
 result = _read_cut(inventory, role_name, handoff_owner=owner,
                    supervisor_binding=binding)
 fence.check_ingress()
 return result

def read_cut(inventory,role_name,*,expected_current=None):
 from .handoff_registry import configured,attach_handoff_epoch,funding_owner,source_projection_owner,REGISTRY_CHARGE
 if not configured():return _read_cut(inventory,role_name,expected_current=expected_current)
 if inventory.preview and os.environ.get('AERIS_CANDIDATE_SHA256')=='0'*64:
  # The source-only catalogue cannot be consumed by Escrow.claim (which
  # requires source_only=False and a current genuine inherited permit).
  return _read_cut(inventory,role_name,expected_current=expected_current,handoff_owner=source_projection_owner(),registry_future=REGISTRY_CHARGE)
 root=inventory.evidence/'metadata-budget'
 _,permit=attach_handoff_epoch(root)
 return _read_cut(inventory,role_name,expected_current=expected_current,handoff_owner=funding_owner(permit),registry_permit=permit)

def attach_handoff_epoch(root):
 from .handoff_registry import attach_handoff_epoch as attach
 return attach(root)

def _read_fixed(path,maximum,tag):
 need(not any(q.is_symlink()for q in[path,*path.parents]),'ESCROW_'+tag+'_NO_ALIAS')
 with path.open('rb')as stream:
  before=os.fstat(stream.fileno())
  need(stat.S_ISREG(before.st_mode)and before.st_nlink==1 and before.st_size<=maximum and before.st_blocks*512<=maximum,'ESCROW_'+tag+'_PHYSICAL_BOUND')
  raw=stream.read(maximum+1);after=os.fstat(stream.fileno())
 key=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
 need(key(before)==key(after)and len(raw)==before.st_size,'ESCROW_'+tag+'_STABLE_ORIGINAL')
 return raw

def _write_new_checked(path,raw,maximum):
 """Exclusive cold publication: no commit can rely on a merely attempted write."""
 from .metadata_budget import MetadataBudget
 with path.open('x+b')as f:
  MetadataBudget._write_all(f,raw);f.flush();os.fsync(f.fileno())
  before=os.fstat(f.fileno());durable=os.pread(f.fileno(),maximum+1,0);after=os.fstat(f.fileno())
  key=lambda v:(v.st_dev,v.st_ino,v.st_mode,v.st_nlink,v.st_size,v.st_blocks,v.st_mtime_ns,v.st_ctime_ns)
  need(stat.S_ISREG(before.st_mode)and before.st_nlink==1 and before.st_size==len(raw)and before.st_blocks*512<=maximum and durable==raw,'ESCROW_EXACT_FSYNCED_PUBLICATION')
  need(key(before)==key(after)==key(path.lstat())and not path.is_symlink(),'ESCROW_PUBLICATION_IDENTITY')
 return durable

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
  names=sorted(self.root.glob('state-*.'+('esc20'if typed_states(self.plan)else'json')));need(len(names)<=2*len(self.plan['steps'])+1,'ESCROW_FINITE_SNAPSHOTS')
  previous='0'*64;state=None
  state_bound=state_physical_bound(self.plan) if self.plan.get('storageProfile')=='SIM_BETA_STORAGE_V1'else SNAPSHOT
  for i,p in enumerate(names):
   need(p.name==state_name(self.plan,i)and not p.is_symlink(),'ESCROW_CONTIGUOUS_ORIGINALS')
   st=p.stat();need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size<=state_bound and st.st_blocks*512<=state_bound,'ESCROW_SNAPSHOT_BOUND')
   wire=p.read_bytes();raw=state_logical(wire,self.plan);need(len(raw)<=PROFILE_SNAPSHOT,'ESCROW_LOGICAL8K');v=json.loads(raw);need(canonical(v)==raw and v['previousSHA256']==previous and v['sequence']==i,'ESCROW_HASH_CHAIN')
   marker=self.root/f'committed-{i:04d}.json';need(marker.is_file()and not marker.is_symlink()and marker.stat().st_nlink==1 and marker.stat().st_size<=BLOCK and marker.stat().st_blocks*512<=BLOCK,'ESCROW_COMMIT_MARKER')
   need(json.loads(marker.read_bytes())=={'snapshotSHA256':hashlib.sha256(raw).hexdigest(),'sequence':i},'ESCROW_ORIGINAL_COMMIT_JOIN')
   need(v['release']==self.release and v['planSHA256']==self.plan_sha and v['mockOnly']is self.mock,'ESCROW_SOURCE_RELEASE')
   previous=hashlib.sha256(raw).hexdigest();state=v
  expected={'lock'}|{state_name(self.plan,i)for i in range(len(names))}|{f'committed-{i:04d}.json'for i in range(len(names))}
  need({p.name for p in self.root.iterdir()}==expected,'ESCROW_NO_UNREGISTERED_CONTROL_FILES')
  return state,previous,len(names)
 def save(self,state,previous,n):
  value={**state,'previousSHA256':previous,'sequence':n};raw=canonical(value);wire=state_wire(raw,self.plan);physical_bound=state_physical_bound(self.plan)
  need(len(raw)<=PROFILE_SNAPSHOT and (n+1)*(physical_bound+BLOCK)+BLOCK+len(self.plan['steps'])*(AUTHORITY_PER_ROLE+HANDOFF_PER_ROLE)<=CONTROL,'ESCROW_CONTROL_RESERVE')
  intent=self.root/f'intent-{n:04d}.json'
  disk_guard(self.root,physical_bound+BLOCK)
  _write_new_checked(intent,canonical({'snapshotSHA256':hashlib.sha256(raw).hexdigest(),'sequence':n}),BLOCK)
  fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
  durable=_write_new_checked(self.root/state_name(self.plan,n),wire,physical_bound)
  need(state_logical(durable,self.plan)==raw,'ESCROW_DURABLE_LOGICAL_ORIGINAL')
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
 def claim(self,slot,current,identity,*,inventory=None,cold_cut=None,deadline_ns=None,handoff=None):
  from .metadata_budget import OWNERS,CLOSURE,CLOSING_OWNERS,LEDGER,CAP
  from .integrated_release import roles
  from .startup_budget import require_budget
  from .resource_model import project_funding
  names=[name for name,row in roles().items()if row['slot']==slot]
  need(len(names)==1,'ESCROW_DECLARED_STARTUP_ROLE')
  authority=None
  from .handoff_registry import configured
  if not self.mock and configured():
   from .handoff_registry import require_permit
   require_permit(handoff,self.root.parent/slot/'metadata-budget')
  if handoff is not None:
   from .handoff_registry import require_permit
   require_permit(handoff,self.root.parent/slot/'metadata-budget')
  if not self.mock:
   from .paths import repository
   from .obligation_reader import snapshot_from_cut,recheck_cut_originals
   cold=cold_cut if cold_cut is not None else read_cut(inventory,names[0],expected_current=current)
   _require_issued_cold(cold)
   need(type(cold)is ColdCut and cold.pid==os.getpid()and cold.thread==threading.get_ident()and cold.root==str(self.root)and cold.role==names[0]and cold.source_only is False,'ESCROW_EXACT_PROCESS_COLD_CUT')
   need(cold['sourceIdentity']==identity and cold['candidateSHA256']==self.release and cold['planSHA256']==self.plan_sha and cold['currentBytes']==current,'ESCROW_COLD_SOURCE_ROLE_CURRENT')
   selected_state=cold['state'];owner=cold.get('fundingOwner')
   if handoff is not None:handoff.check()
   check=snapshot_from_cut(cold['catalogue'],cold['filesystemCut'],owner,cold['observations'],expected_current=current)
   need(check==cold['cut']and check.admitted,'ESCROW_COLD_RECOMPUTED_MODEL')
   recheck_cut_originals(repository(),cold['catalogue'],cold['filesystemCut'])
   authority=cold['authorityHoldBlocks']
   if deadline_ns is not None:
    need(type(deadline_ns)is int,'ESCROW_TYPED_ENTRY_DEADLINE')
    if time.monotonic_ns()>=deadline_ns:raise TimeoutError('PUBLICATION_TOTAL_DEADLINE')
  prior=self.read()[0]if self.root.exists()else None
  if prior is not None:need(prior['completed']<15,'ESCROW_COMPLETE_NO_ACTOR_REENTRY')
  if prior is not None:need(prior['active']is None and self.plan['steps'][prior['completed']]['slot']==slot,'ESCROW_ACTIVE_OR_ORDER')
  initial=dict(OWNERS)
  if handoff is not None:
   model=handoff.owner_state();initial={k:model['remaining'][k]+model['normalReserve'].get(k,0)+model['normalCleanupReserve'].get(k,0)for k in model['remaining']}
  require_budget(names[0],remaining=initial if prior is None else prior['remaining'])
  if handoff is not None:handoff.revalidate_cold()
  with self.locked():
   state,previous,n=self.read();state_bound=state_physical_bound(self.plan);entry_charge=state_bound+BLOCK
   if not self.mock:
    need(n==cold['snapshots']and previous==cold['stateSHA256']and state==cold['state'],'ESCROW_PREFIX_CHANGED_BEFORE_CLAIM')
   if state is not None:self.verify_closed_versions(state)
   if state is None:
    need(self.created_root,'ESCROW_EXISTING_EMPTY_ROOT_NOT_FRESH')
    need(slot==self.plan['steps'][0]['slot'],'ESCROW_MUST_BEGIN_WITH_INSTALL')
    # Include all remaining ledgers and control snapshots up front, not 60MiB
    # once per slot. No old evidence is deleted or excluded from live inventory.
    obligation=future_plan(self.plan,authority_hold_blocks=authority)
    owner=None if handoff is None else handoff.owner_state()
    need(project_funding(current,owner,obligation['ledgerVersionBytes']+obligation['controlBytes']).capacity_fits,'ESCROW_WHOLE_METADATA_ADMISSION')
    if handoff is not None and hasattr(handoff, 'transfer'):
     handoff.transfer.namespace.record_directory('escrow', self.root)
    state=self.save(dict(release=self.release,planSHA256=self.plan_sha,mockOnly=self.mock,
     sourceIdentity=identity,remaining=initial,closureRemaining=CLOSURE if handoff is None else handoff.model['emergencyRemaining'],closingOwners=dict(CLOSING_OWNERS)if handoff is None else dict(handoff.model['closingSubcaps']),
     completed=0,active=None,history=[],exportUsedBytes=0 if handoff is None else handoff.old.get('campaignPriorExportBytes',0)),previous,n)
    state,previous,n=self.read();entry_charge+=state_bound+2*BLOCK
   need(state['sourceIdentity']==identity and state['active']is None,'ESCROW_ACTIVE_OR_SOURCE_DRIFT')
   from .metadata_budget import require_normal_reserve
   require_normal_reserve(state['remaining'])
   at=state['completed'];need(at<len(self.plan['steps'])and self.plan['steps'][at]['slot']==slot,'ESCROW_ORDER_NO_RETRY')
   obligation=future_plan(self.plan,completed=at,snapshots=n+1,lock_present=True,authority_hold_blocks=authority)
   future_other=obligation['ledgerVersionBytes']-LEDGER+obligation['controlBytes']
   owner={'remaining':state['remaining'],'closureRemaining':state['closureRemaining'],'closingOwners':state['closingOwners'],'phase':'LIVE'}
   if handoff is not None:owner['inFlight']=handoff.model['quarantine'];handoff.revalidate_cold()
   need(project_funding(current+entry_charge,owner,LEDGER+future_other).capacity_fits,'ESCROW_GLOBAL_CAP')
   state['active']={'slot':slot,'sourceIdentity':identity,'entryMetadataBytes':current,'ownerPID':os.getpid()}
   self.save(state,previous,n)
   return dict(remaining=state['remaining'],closureRemaining=state['closureRemaining'],closingOwners=state['closingOwners'],priorExportBytes=state['exportUsedBytes'],
    futureOtherBytes=future_other,entryChargeBytes=entry_charge,planSHA256=self.plan_sha,
    root=str(self.root),slot=slot,release=self.release,
    unifiedColdCut=None if self.mock else {'version':1,'inventoryCutSHA256':cold['filesystemCut'].identity,'sourceIdentity':identity,'role':names[0],'pid':os.getpid(),'authorityHoldBlocks':authority,'futureOtherBytes':future_other})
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
   from .resource_model import live_projection
   need(live_projection(local).capacity_fits,'ESCROW_NORMAL_CLOSE_SHARED_PROJECTION')
   cold=local['releaseEscrow'].get('unifiedColdCut')
   if cold is not None:
    need(cold['sourceIdentity']==state['sourceIdentity'],'ESCROW_NORMAL_CLOSE_COLD_SOURCE')
    obligation=future_plan(self.plan,completed=state['completed'],snapshots=n,lock_present=True,authority_hold_blocks=cold['authorityHoldBlocks'])
    need(local['campaignFutureOtherBytes']==obligation['ledgerVersionBytes']-LEDGER+obligation['controlBytes']==cold['futureOtherBytes'],'ESCROW_NORMAL_CLOSE_SAME_LIFECYCLE_OBLIGATIONS')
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


def mock_future_preview(budget,current):
 """Existing mock-only Escrow, same source model and genuine file publications.
 Never selected by a nonmock Budget or turned into actor authority.
 """
 need(budget.mock is True,'MOCK_ESCROW_REQUIRES_MOCK_BUDGET')
 from .metadata_budget import OWNERS
 from .resource_model import project_funding
 from .startup_budget import assess
 from .integrated_release import roles
 plan=config();name=next((n for n,r in roles().items()if r['slot']==budget.evidence.name),None)
 need(name is not None,'MOCK_ESCROW_EXACT_DECLARED_ROLE')
 escrow=Escrow(metadata_root(),'0'*64,plan,mock=True)
 state,_,count=escrow.read()if escrow.root.exists()else(None,'0'*64,0)
 if state is not None:need(state['active']is None,'MOCK_ESCROW_ACTIVE_NO_RETRY')
 completed=0 if state is None else escrow.verify_closed_versions(state)
 obligation=future_plan(plan,completed=completed,snapshots=count,lock_present=bool(count))
 owner=None if state is None else {'remaining':state['remaining'],'closureRemaining':state['closureRemaining'],'closingOwners':state['closingOwners'],'phase':'LIVE'}
 cut=project_funding(current,owner,obligation['ledgerVersionBytes']+obligation['controlBytes'])
 startup=assess(name,remaining=dict(OWNERS)if state is None else state['remaining'])
 return {'futureBytes':cut.total-cut.actual,'admitted':cut.admitted and startup['admitted'],'globalCapBytes':cut.cap,
  'actorsStarted':False,'startupBudget':startup,'coldCut':None,'mockProjection':cut,'mockOnly':True}

def claim(budget,current,*,cold_cut=None):
 if not enabled():return None
 from .integrated_release import bound_candidate
 h='0'*64 if budget.mock else bound_candidate()[1];v=config()
 need(budget.evidence.parent==metadata_root().parent,'ESCROW_OWNED_CASE_PARENT')
 return Escrow(metadata_root(),h,v,mock=budget.mock).claim(budget.evidence.name,current,budget.source_identity(),inventory=budget.inventory,cold_cut=cold_cut,deadline_ns=getattr(getattr(budget.local,'publication',None),'deadline',None),handoff=getattr(budget,'handoff',None))

def future_preview(slot,current,*,inventory=None,cold_cut=None):
 """Readonly source cut; claim consumes this same typed observation once."""
 from .integrated_release import roles
 from .startup_budget import assess
 names=[name for name,row in roles().items()if row['slot']==slot]
 need(len(names)==1,'ESCROW_DECLARED_STARTUP_ROLE')
 cold=read_cut(inventory,names[0],expected_current=current)if cold_cut is None else cold_cut
 _require_issued_cold(cold)
 need(type(cold)is ColdCut and cold.pid==os.getpid()and cold.thread==threading.get_ident()and cold.root==str(metadata_root())and cold.role==names[0]and cold['currentBytes']==current,'PREVIEW_EXACT_CURRENT_PROCESS_COLD_CUT')
 state=cold['state']
 from .metadata_budget import OWNERS,require_normal_reserve
 remaining=dict(OWNERS)if state is None else state['remaining']
 owner=cold.get('fundingOwner')
 if state is None and owner is not None:
  remaining={k:owner['remaining'][k]+owner.get('normalReserve',{}).get(k,0)+owner.get('normalCleanupReserve',{}).get(k,0)for k in owner['remaining']}
 require_normal_reserve(remaining)
 startup=assess(names[0],remaining=remaining)
 return {'futureBytes':cold['futureBytes'],'admitted':cold['admitted']and startup['admitted'],
  'globalCapBytes':cold['cut'].cap,'actorsStarted':False,'startupBudget':startup,'coldCut':cold}


def verify_completed_prefix(role_name,candidate):
 """Cold, noncreating normal handoff; not an actor or fresh-success permit."""
 from .control_publications import context_from_selected
 context=context_from_selected(role_name);need(context.candidate==candidate,'PREFIX_CURRENT_BOUND_CANDIDATE')
 plan=config();root=metadata_root();escrow=Escrow(root,candidate,plan)
 index=[name for name,_ in context.roles].index(role_name)
 if not root.exists():
  need(index==0 and not root.is_symlink(),'PREFIX_FIRST_ROLE_WITH_ABSENT_RELEASE')
  count=0;previous='0'*64;identity=context.source
 else:
  state,previous,_=escrow.read();need(state is not None and state['active']is None,'PREFIX_UNCERTAIN_OR_ACTIVE_NO_RETRY')
  count=escrow.verify_closed_versions(state);need(count==index and state['sourceIdentity']==context.source,'PREFIX_EXACT_NEXT_ROLE_AND_SOURCE')
  identity=state['sourceIdentity']
  from .metadata_budget import LEDGER
  for row in state['history']:
   local=json.loads(_read_fixed(root.parent/row['slot']/'metadata-budget/metadata-ledger.json',LEDGER//2,'PREFIX_LOCAL'))
   pid=local['rootPID']
   try:os.kill(pid,0)
   except ProcessLookupError:pass
   else:raise ValueError('ESCROW_PREFIX_OLD_ROOT_PID_STILL_PRESENT')
 return {'format':'aeris-source-verified-normal-cold-prefix','version':1,'completed':count,'nextRole':role_name,
  'candidateSHA256':candidate,'sourceIdentity':identity,'planSHA256':escrow.plan_sha,'stateSHA256':previous,
  'actorsAuthorized':False,'authorityRestorable':False,'failedOwnerRefundBytes':0}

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
