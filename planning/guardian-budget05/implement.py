"""Produce only a new unsealed overlay. All preimages remain unchanged."""
from selected import AREA,original,read
_,source=original();(AREA/'source').mkdir(exist_ok=True)
def get(n):return read('aeris_runtime/'+n+'.py',source).decode()
def put(n,t):compile(t,n,'exec');(AREA/'source'/(n+'.py')).write_text(t)
def exact(t,a,b):
 if t.count(a)!=1:raise ValueError('PREIMAGE:'+a[:100])
 return t.replace(a,b)
t=get('emulator');t=exact(t,"console_lease=budget.reserve_lease({'guardian':500*1024+16384})","console_lease=budget.reserve_lease({'child_output':500*1024+16384})");put('emulator',t)
t=get('member_stage');t=exact(t,'from .storage_profile import encode_member_value','from .storage_profile import encode_member_value,MEMBER_LOGICAL_CAP')
t=exact(t,"  self.funding=132*1024 if self.maximum>4096 else 8*1024", "  self.maximum=min(self.maximum,MEMBER_LOGICAL_CAP[name]);self.funding=((self.maximum+4095)//4096)*4096+4096\n  self.funding_owner='lifecycle'if name in('closure.json','phase-timing.json')else'guardian'")
t=exact(t,"budget.reserve_lease({'guardian':self.funding})","budget.reserve_lease({self.funding_owner:self.funding})");put('member_stage',t)
t=get('owned_output');t=exact(t,"  if self.reserved_guardian:budget.register_failure_producer(self)","  self.funding_owner='child_output'if self.reserved_guardian and self.profile_console else owner\n  if self.reserved_guardian:budget.register_failure_producer(self)")
t=exact(t,"  result={name:capture.finish(name in self.eof)for name,capture in self.captures.items()}","  with self.budget.use_lease(self.lease):result={name:capture.finish(name in self.eof)for name,capture in self.captures.items()}")
t=exact(t,"  with budget.use_lease(lease):self.captures={name:BoundedCapture(budget,owner,path,maximum_each)for name,path in paths.items()}\n",'')
t=exact(t,"  self.thread.start()","  self.bootstrap_pending=True\n  try:\n   with budget.use_lease(lease):self.captures={name:BoundedCapture(budget,owner,path,maximum_each)for name,path in paths.items()}\n  finally:self.bootstrap_pending=False\n  self.thread.start()")
put('owned_output',t)
t=get('host_health');t=exact(t,"self.last_member_ref=None;self.permit_lock", "self.funding_owner='monitor'if self.profiled else owner;self.last_member_ref=None;self.permit_lock")
t=exact(t,"reserve_lease({self.owner:AUDIT_WINDOW if self.profiled else AUDIT_LEASE[self.owner]})","reserve_lease({self.funding_owner:AUDIT_WINDOW if self.profiled else AUDIT_LEASE[self.owner]})")
t=exact(t,"if self.profiled and self.budget.metadata_phase()!='FAILURE_DRAIN':self.last_member_ref=self.budget.seal_member('health-audit.bin')", "if self.profiled and self.budget.metadata_phase()!='FAILURE_DRAIN':\n   with self.budget.use_lease(self.lease):self.last_member_ref=self.budget.seal_member('health-audit.bin')")
put('host_health',t)
t=get('metadata_budget')
# Fund source objects at their original lease, never an owner/path grant.
t=exact(t,"maximum=producer.maximum;child=None;kind='member-stage'", "maximum=producer.maximum;child=None;kind='member-stage'") if False else t
needle="  with self._locked():\n   state=self._state();row=state['leaseActors'].get(lease)"
insert="""  funding_owner=('child_output'if kind=='console'and self.snapshot().get('storageProfile')else'monitor'if kind=='audit'and owner=='guardian'and self.snapshot().get('storageProfile')else'lifecycle'if kind=='member-stage'and producer.name in('closure.json','phase-timing.json')else owner)
  if getattr(producer,'funding_owner',owner)!=funding_owner:raise ValueError('SOURCE_FIXED_FUNDING_OWNER')
"""
t=exact(t,needle,insert+needle)
t=exact(t,"or owner not in funded:raise ValueError('FAILURE_RESERVED_ORIGINAL_LIVE_FUNDED_LEASE')", "or funding_owner not in funded:raise ValueError('FAILURE_RESERVED_ORIGINAL_LIVE_FUNDED_LEASE')")
t=exact(t,"'source':state['sourceIdentity'],'kind':kind,'lastTicket':None", "'source':state['sourceIdentity'],'kind':kind,'fundingOwner':funding_owner,'lastTicket':None")
t=exact(t,"or owner not in state['inFlight'].get(cap['lease'],{}):raise ValueError('FAILURE_RESERVED_SCOPE_OR_LEASE_DRIFT')", "or cap.get('fundingOwner',owner)not in state['inFlight'].get(cap['lease'],{}):raise ValueError('FAILURE_RESERVED_SCOPE_OR_LEASE_DRIFT')")
# Audit enrolment/credits bind the financial owner, without changing logical owner.
t=exact(t,"or 'guardian'not in state['inFlight'].get(producer.lease,{}):raise ValueError('AUDIT_PUBLICATION_ORIGINAL_HELD_LEASE')", "or producer.funding_owner!='monitor'or cap.get('fundingOwner')!='monitor'or 'monitor'not in state['inFlight'].get(producer.lease,{}):raise ValueError('AUDIT_PUBLICATION_ORIGINAL_HELD_LEASE')")
t=t.replace("balance=state['inFlight'].get(producer.lease,{}).get('guardian')","balance=state['inFlight'].get(producer.lease,{}).get(producer.funding_owner)")
t=exact(t,"if state['remaining']['guardian']<need:","if state['remaining'][producer.funding_owner]<need:")
t=exact(t,"state['remaining']['guardian']-=need;state['inFlight'][producer.lease]['guardian']+=need", "state['remaining'][producer.funding_owner]-=need;state['inFlight'][producer.lease][producer.funding_owner]+=need")
# Stage's only two terminal members are lifecycle diagnostics. Other stages unchanged.
t=exact(t,"pool.get(owner,-1)<charge:raise ValueError('MEMBER_STAGE_ORIGINAL_BALANCE')", "cap.get('fundingOwner')!=stage.funding_owner or pool.get(stage.funding_owner,-1)<charge:raise ValueError('MEMBER_STAGE_ORIGINAL_BALANCE')")
t=exact(t,"pool[owner]-=charge;state['usedUpperBound']+=charge;return\n  token=getattr(self.local,'claim',None)","pool[stage.funding_owner]-=charge;state['usedUpperBound']+=charge\n   state.setdefault('memberFundingDebits',{}).setdefault(stage.name,{}).setdefault(stage.funding_owner,0);state['memberFundingDebits'][stage.name][stage.funding_owner]+=charge;return\n  if publication is not None and Path(path).name in('console.txt','health-audit.bin'):\n   self._spend_member_producer(state,Path(path),charge,closing);return\n  token=getattr(self.local,'claim',None)")
# A fixed source producer is required for cross-member charges, including seal.
pos=t.index(' def _spend(self,')
helper=''' def _spend_member_producer(self,state,path,charge,closing):
  from .owned_output import OwnedOutput
  from .host_health import AuditQueue
  lease=getattr(self.local,'claim',None);kind='console'if path.name=='console.txt'else'audit';billed='child_output'if kind=='console'else'monitor'
  found=[cap for cap in self._failure_producers.values()if cap['kind']==kind and cap['owner']=='guardian'and cap['lease']==lease]
  if len(found)!=1:raise ValueError('MEMBER_FUNDING_EXACT_SOURCE_REQUIRED')
  cap=found[0];producer=cap['producer']();row=state['leaseActors'].get(lease,{})
  if cap['fundingOwner']!=billed or cap['source']!=state['sourceIdentity']or cap['parent']!=os.getpid()or cap['path']!=path or producer is None or producer.budget is not self or producer.funding_owner!=billed or row.get('parentPID')!=os.getpid()or row.get('childPID')!=cap['child']:raise ValueError('MEMBER_FUNDING_SOURCE_OR_LEASE_DRIFT')
  if kind=='console':
   if type(producer)is not OwnedOutput or producer.process.pid!=cap['child']:raise ValueError('CONSOLE_FUNDING_ORIGINAL_CHILD')
  elif type(producer)is not AuditQueue:raise ValueError('AUDIT_FUNDING_ORIGINAL_PRODUCER')
  bootstrap=(kind=='console'and getattr(producer,'bootstrap_pending',False)is True and producer.thread.ident is None and not producer.captures and self.local.member_publication[1]==b'')
  if producer.thread.ident!=threading.get_ident()and not bootstrap and self.local.member_publication[1]!=b'':raise ValueError('MEMBER_FUNDING_PARENT_SEAL_ONLY')
  if not bootstrap and producer.thread.ident!=threading.get_ident()and(producer.thread.is_alive()or (kind=='console'and 'stdout'not in producer.eof)or(kind=='audit'and(not producer.done.is_set()or producer.committed!=producer.produced))):raise ValueError('MEMBER_FUNDING_WRITER_OR_VERIFIED_EOF_ONLY')
  pool=state['inFlight'].get(lease,{})
  if pool.get(billed,-1)<charge:raise ValueError('MEMBER_FUNDING_ORIGINAL_BALANCE')
  if closing and state['phase']=='NORMAL_DRAIN':
   self._normal_close_billing(state,'guardian',path)
   if state['normalLogicalRemaining'].get('guardian',-1)<charge:raise ValueError('MEMBER_FUNDING_NORMAL_LOGICAL_CAP')
   state['normalLogicalRemaining']['guardian']-=charge
  pool[billed]-=charge;state['usedUpperBound']+=charge
  state.setdefault('memberFundingDebits',{}).setdefault(path.name,{}).setdefault(billed,0);state['memberFundingDebits'][path.name][billed]+=charge
'''
t=t[:pos]+helper+t[pos:]
t=exact(t,"pool[billed]-=charge;state['usedUpperBound']+=charge;return","pool[billed]-=charge;state['usedUpperBound']+=charge\n   if publication is not None and Path(path).name in('console.txt','health-audit.bin','closure.json','phase-timing.json'):\n    state.setdefault('memberFundingDebits',{}).setdefault(Path(path).name,{}).setdefault(billed,0);state['memberFundingDebits'][Path(path).name][billed]+=charge\n   return")
put('metadata_budget',t)
t=get('storage_profile')
t=t.replace("'audit':96,'console':516,",'').replace("'audit':96,",'')
t=exact(t,"'primed-admission':{'normalClose':136,'cleanup':64,'power':16,'recordStaging':132}","'primed-admission':{'normalClose':136,'cleanup':64,'power':16,'recordStaging':12}")
t=exact(t,"'final-records-after-producers-closed':{'normalClose':136,'cleanup':64,'recordStaging':132}","'final-records-after-producers-closed':{'normalClose':136,'cleanup':64}")
t=exact(t,'peak==860*KIB','peak==248*KIB')
t=exact(t,"'guardianActivePeakBytes':peak", "'guardianActivePeakBytes':peak,'fundingPurposeByMember':{'console.txt':'child_output','health-audit.bin':'monitor','closure.json':'lifecycle','phase-timing.json':'lifecycle'},'otherOwnerSourceHoldsBytes':{'child_output':CONSOLE_WINDOW,'monitor':AUDIT_WINDOW,'lifecycle':132*KIB}")
put('storage_profile',t)
t=get('startup_budget')
t=exact(t,"peak['stream']=remaining['stream']", "peak['child_output']+=profile['otherOwnerSourceHoldsBytes']['child_output']\n peak['monitor']+=profile['otherOwnerSourceHoldsBytes']['monitor']\n peak['lifecycle']+=profile['otherOwnerSourceHoldsBytes']['lifecycle']\n peak['stream']=remaining['stream']")
t=t.replace("'OwnedResources AP/backend stdout/stderr'","'OwnedResources AP/backend and source-bound SDK console stdout/stderr'").replace("'ResourceMonitor audit/power/terminal'","'ResourceMonitor and Guardian host audit, plus power/terminal'")
t=t.replace('phase peak868KiB','Guardian control peak248KiB; producer-purpose holds counted separately')
put('startup_budget',t)
