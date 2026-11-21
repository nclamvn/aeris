from selected import AREA,originals,read
_,s=originals()
def get(n):return read('aeris_runtime/'+n,s).decode()
def save(n,t):(AREA/'source'/n).write_text(t)
t=get('metadata_budget.py')
t=t.replace('self._member_encoder=None;','self._member_encoder=None;self._member_writer_nonce=None;')
pos=t.index(' def reserve_lease(')
t=t[:pos]+''' def reserve_diagnostic(self,job):
  from .diagnostic_job import DiagnosticJob
  if type(job)is not DiagnosticJob or job.budget is not self or job.process is not None or job.lease is not None or job.prefix.parent!=self.evidence/'diagnostics':raise ValueError('DIAGNOSTIC_ORIGINAL_PREDISPATCH_JOB')
  name=job.prefix.name
  if name!='guardian-process'and re.fullmatch(r'product-[A-Za-z0-9_-]{1,64}',name)is None:raise ValueError('DIAGNOSTIC_FIXED_SOURCE_ROLE')
  token=self.reserve_lease({'external_task':2*16384+16384,'command_receipts':16384})
  with self._locked():
   state=self._state();self._ready(state);row=state['leaseActors'][token]
   if row['parentPID']!=state['rootPID']or row['childPID']is not None:raise ValueError('DIAGNOSTIC_ROOT_BEFORE_SPAWN_ONLY')
   row['evidenceRole']='guardian'if name=='guardian-process'else'companion';self._save(state)
  return token
''' +t[pos:]
pos=t.index(' def _member_write(')
t=t[:pos]+''' def claim_guardian_pack(self):
  """One enrolled child and one budget instance; never reconstruct an encoder."""
  deadline=time.monotonic_ns()+2_000_000_000
  while True:
   with self._locked(deadline):
    state=self._state();self._ready(state)
    if not state.get('storageProfile'):return None
    pending=any(row.get('evidenceRole')=='guardian'and row.get('parentPID')==os.getppid()==state['rootPID']and row.get('childPID')is None for row in state['leaseActors'].values())
    if not pending or time.monotonic_ns()>=deadline:break
   time.sleep(.001)
  with self._locked(deadline):
   state=self._state();self._ready(state)
   actors=[(key,row)for key,row in state['leaseActors'].items()if row.get('evidenceRole')=='guardian'and row.get('parentPID')==state['rootPID']==os.getppid()and row.get('childPID')==os.getpid()and key in state['inFlight']]
   if os.getpid()==state['rootPID']or len(actors)!=1:raise ValueError('MEMBER_ENROLLED_GUARDIAN_CHILD_ONLY')
   if state.get('memberPackWriter')is not None or (self.evidence/'guardian/normal-evidence.pack').exists():raise ValueError('MEMBER_NO_REATTACH_OR_UNCERTAIN_REUSE')
   self._member_writer_nonce=secrets.token_hex(16)
   state['memberPackWriter']={'pid':os.getpid(),'parentPID':os.getppid(),'lease':actors[0][0],'sourceIdentity':state['sourceIdentity'],'instance':self._member_writer_nonce}
   self._save(state);return dict(state['memberPackWriter'])
 def _check_member_writer(self,state):
  cap=state.get('memberPackWriter')or{};row=state['leaseActors'].get(cap.get('lease'),{})
  if (self._member_writer_nonce is None or cap.get('instance')!=self._member_writer_nonce or cap.get('pid')!=os.getpid()or cap.get('parentPID')!=os.getppid()or cap.get('sourceIdentity')!=state['sourceIdentity']or row.get('childPID')!=os.getpid()or row.get('parentPID')!=state['rootPID']or row.get('evidenceRole')!='guardian'or cap.get('lease')not in state['inFlight']):raise ValueError('MEMBER_SINGLE_GUARDIAN_WRITER_REQUIRED')
''' +t[pos:]
t=t.replace("state=self._state();self._ready(state,closing);profile=state.get('storageProfile')","state=self._state();self._ready(state,closing);profile=state.get('storageProfile')\n   self._check_member_writer(state)")
t=t.replace("if name not in APPEND_MEMBERS or self._member_encoder is None:raise", "self._check_member_writer(state)\n   if name not in APPEND_MEMBERS or self._member_encoder is None:raise")
t=t.replace("self._failure_reserved_validate(state,owner,path,raw)","if path==self.evidence/'guardian/normal-evidence.pack'and state.get('storageProfile'):\n     self._check_member_writer(state)\n     if owner!='guardian'or getattr(self.local,'member_publication',None)is None:raise ValueError('MEMBER_PHYSICAL_PUBLICATION_ONLY')\n    self._failure_reserved_validate(state,owner,path,raw)")
# New exact source producers retain original predispatch funded claims, not emergency funds.
t=t.replace('from .once_store import CapturedOperation','from .once_store import CapturedOperation\n  from .evidence_ownership import RootIdentityQuery,DiagnosticCloseReceipt')
t=t.replace("else:raise ValueError('FAILURE_RESERVED_EXACT_SOURCE_PRODUCER')", "elif type(producer)in(RootIdentityQuery,DiagnosticCloseReceipt):\n   producer.validate_source();owner=producer.owner;path=producer.path;lease=producer.lease;maximum=producer.maximum;child=producer.child_pid();kind='root-identity'if type(producer)is RootIdentityQuery else'diagnostic-close'\n  else:raise ValueError('FAILURE_RESERVED_EXACT_SOURCE_PRODUCER')",1)
needle="elif type(producer)is CapturedOperation:request=CapturedOperation.failure_reserved_request(producer,raw)"
t=t.replace(needle,needle+"\n  elif type(producer)in(RootIdentityQuery,DiagnosticCloseReceipt):request=producer.failure_reserved_request(raw)")
save('metadata_budget.py',t)
t=get('emulator.py').replace("budget.require_real_actor()\n from .mission16", "budget.require_real_actor()\n budget.claim_guardian_pack()\n from .mission16")
save('emulator.py',t)
t=get('host_health.py').replace("from .emulator import _query\n   actual=_query(['ps','-p',str(self.binding['pid']),'-o','lstart='],budget,self.root,maximum=128).strip()", "from .evidence_ownership import RootIdentityQuery\n   actual=RootIdentityQuery(self,budget).run().strip()")
t=t.replace('profile = selected_profile(case)','profile = selected_profile(case, mock_budget=budget if allow_mock and budget.mock else None)')
save('host_health.py',t)
t=get('diagnostic_job.py').replace("self.budget.reserve_lease({'external_task':2*16384+16384})","self.budget.reserve_diagnostic(self)")
t=t.replace('self.budget.bind_lease_child(self.lease,self.process.pid)',"self.budget.bind_lease_child(self.lease,self.process.pid)\n   from .evidence_ownership import DiagnosticCloseReceipt\n   self.close_receipt=DiagnosticCloseReceipt(self)")
t=t.replace("ref=self.budget.append_json('command_receipts',path,value,maximum=4096,closing=True)","ref=self.close_receipt.publish(value,path)")
save('diagnostic_job.py',t)
