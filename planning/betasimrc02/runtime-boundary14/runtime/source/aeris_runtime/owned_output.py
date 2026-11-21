"""Bounded owned pipes; failed diagnostic tails use existing emergency domains."""
import os,selectors,threading,hashlib,re,time
from pathlib import Path
from .metadata_budget import BoundedCapture
class OwnedOutput:
 def __init__(self,budget,owner,process,paths,*,maximum_each=500*1024,lease=None):
  self.lease=lease;self.released=False;self.budget=budget;self.owner=owner;self.process=process;self.paths=paths;self.maximum=maximum_each;self.failure=None;self.eof=set();self.done=threading.Event();self.captures={};self.emergency={};self.normal_digests={n:hashlib.sha256()for n in paths};self.observed={n:0 for n in paths};self.observed_digests={n:hashlib.sha256()for n in paths};self.normal_refusals={};self.uncertain=set();self.failure_root=None
  if lease is None:raise ValueError('OWNED_OUTPUT_PREDISPATCH_LEASE_REQUIRED')
  if owner=='external_task'and maximum_each==16384 and set(paths)=={'stdout','stderr'}:
   prefixes={Path(p).parent for p in paths.values()}
   if len(prefixes)!=1:raise ValueError('DIAGNOSTIC_FAILURE_FIXED_PREFIX')
   prefix=next(iter(prefixes));pid=process.pid
   if prefix.parent!=budget.evidence/'diagnostics'or(prefix.name!='guardian-process'and re.fullmatch(r'product-[A-Za-z0-9_-]{1,64}',prefix.name)is None)or any(Path(p)!=prefix/n for n,p in paths.items())or type(pid)is not int or not 0<pid<2**31:raise ValueError('DIAGNOSTIC_FAILURE_FIXED_SOURCE_PATH')
   row=budget.snapshot()['leaseActors'].get(lease,{})
   if row.get('parentPID')!=os.getpid()or row.get('childPID')!=pid:raise ValueError('DIAGNOSTIC_FAILURE_ORIGINAL_PID_LEASE')
   self.failure_pid=pid;self.failure_root=budget.evidence/'observer'/('diagnostic-'+str(pid))
   if self.failure_root.exists()or self.failure_root.is_symlink():raise ValueError('DIAGNOSTIC_FAILURE_NO_REUSE')
  with budget.use_lease(lease):self.captures={name:BoundedCapture(budget,owner,path,maximum_each)for name,path in paths.items()}
  self.failure_pending=None;self.failure_reserved_io=None;self.reserved_guardian=(owner=='guardian'and maximum_each==500*1024 and paths=={'stdout':budget.evidence/'guardian/console.txt'})
  self.profile_console=self.reserved_guardian and bool(budget.snapshot().get('storageProfile'));self.console_buffer=bytearray();self.console_failure_flushed=False;self.console_next_phase_poll=0.
  self.thread=threading.Thread(target=self._pump,name='aeris-owned-output',daemon=True)
  if self.reserved_guardian:budget.register_failure_producer(self)
  self.thread.start()
 def failure_reserved_request(self,raw):
  pending=self.failure_pending;c=self.captures.get('stdout')
  if self.budget.metadata_phase()!='FAILURE_DRAIN'or not self.reserved_guardian or self.thread.ident!=threading.get_ident()or type(pending)is not tuple or pending[0]is not raw or c is None or pending[1]!=c.bytes or pending[2]!=self.observed['stdout']or c.bytes+len(raw)>self.maximum:raise ValueError('FAILURE_CONSOLE_ORIGINAL_PENDING_CHUNK')
  return {'offset':pending[1],'ticket':pending[2]}
 def _feed_reserved_guardian(self,name,raw):
  c=self.captures[name];room=self.maximum-c.bytes;piece=raw[:max(0,room)]
  self.failure_pending=(piece,c.bytes,self.observed[name])
  try:
   if piece:
    self.budget.failure_reserved_write(self,piece);c.bytes+=len(piece);self.normal_digests[name].update(piece)
   if len(piece)!=len(raw):c.failure='CAPTURE_OVERFLOW_FAILED_PREFIX';raise ValueError(c.failure)
  finally:self.failure_pending=None
 def _pump(self):
  with self.budget.use_lease(self.lease):return self._pump_reserved()
 def _failure_scope(self):
  row=self.budget.snapshot()['leaseActors'].get(self.lease,{})
  if self.failure_root is None or self.process.pid!=self.failure_pid or row.get('parentPID')!=os.getpid()or row.get('childPID')!=self.failure_pid:raise ValueError('DIAGNOSTIC_FAILURE_PID_OR_LEASE_DRIFT')
 def _normal_prefix(self,name):
  c=self.captures[name];path=Path(c.path);extra={}
  if self.reserved_guardian and self.budget.snapshot().get('storageProfile'):
   from .member_pack import read_reference
   reference=self.budget.member_reference('console.txt');physical=path.parent/'normal-evidence.pack';raw=read_reference(physical,reference)
   extra={'physicalPath':str(physical.relative_to(self.budget.evidence)),'logicalPath':str(path.relative_to(self.budget.evidence)),'logicalReference':reference,'storageLayout':'LOGICAL_MEMBER_PACK_V2'}
  else:raw=path.read_bytes()
  verified=len(raw)>=c.bytes and hashlib.sha256(raw[:c.bytes]).hexdigest()==self.normal_digests[name].hexdigest()
  return {**extra,'path':extra.get('physicalPath',str(path.relative_to(self.budget.evidence))),'bytes':c.bytes,'sha256':self.normal_digests[name].hexdigest(),'verified':verified,'observedFileBytes':len(raw),'uncertainExtraBytes':max(0,len(raw)-c.bytes)}
 def _feed_emergency(self,name,raw):
  self._failure_scope();c=self.captures[name]
  if name not in self.emergency:
   prefix=self._normal_prefix(name)
   if not prefix['verified']or prefix['uncertainExtraBytes']:self.uncertain.add(name)
   self.emergency[name]=BoundedCapture(self.budget,'stream',self.failure_root/(name+'.raw'),self.maximum-c.bytes,closing=True)
  self.emergency[name].feed(raw)
 def _feed(self,name,raw):
  if self.profile_console and len(raw)>32768-len(self.console_buffer):raise ValueError('CONSOLE_PROFILE_ORIGINAL_READ_CHUNK_BOUND')
  self.observed[name]+=len(raw);self.observed_digests[name].update(raw)
  if self.profile_console:
   self.console_buffer.extend(raw);self._flush_console();return
  return self._feed_counted(name,raw)
 def _flush_console(self,*,final=False):
  while len(self.console_buffer)>=32768 or final and self.console_buffer:
   piece=bytes(self.console_buffer[:32768])
   self._feed_counted('stdout',piece)
   # Retain the original pending bytes on partial/unknown IO; clear only after
   # the exact encoded record has durably committed.
   del self.console_buffer[:len(piece)]
 def _feed_counted(self,name,raw):
  if self.reserved_guardian and self.budget.metadata_phase()=='FAILURE_DRAIN':return self._feed_reserved_guardian(name,raw)
  if self.failure_root is not None and self.budget.metadata_phase()=='FAILURE_DRAIN':return self._feed_emergency(name,raw)
  try:self.captures[name].feed(raw);self.normal_digests[name].update(raw)
  except BaseException as primary:
   if self.reserved_guardian and str(primary)in('DRAIN_FAILURE_NO_NORMAL_IO','STORAGE_PROFILE_NORMAL_ALLOCATED_EXHAUSTED')and self.budget.metadata_phase()=='FAILURE_DRAIN':
    prefix=self._normal_prefix(name)
    if prefix['verified']and prefix['uncertainExtraBytes']==0:
     self.normal_refusals[name]=str(primary);self.captures[name].failure=None
     return self._feed_reserved_guardian(name,raw)
   if self.reserved_guardian:self.uncertain.add(name)
   if self.failure_root is None or self.budget.metadata_phase()!='FAILURE_DRAIN':raise
   self.normal_refusals[name]=type(primary).__name__+':'+str(primary)[:192];prefix=self._normal_prefix(name)
   clean_phase_refusal=str(primary)=='DRAIN_FAILURE_NO_NORMAL_IO'and prefix['verified']and prefix['uncertainExtraBytes']==0
   if not clean_phase_refusal:self.uncertain.add(name);self.failure=type(primary).__name__+':'+str(primary)[:256]
   # Keep the original just-read bytes even if the ordinary sink was refused.
   # A partial/unsynced ordinary write remains separately disclosed, never
   # promoted to a verified prefix or counted twice in the logical capture.
   self._feed_emergency(name,raw)
 def _pump_reserved(self):
  selector=None
  try:
   selector=selectors.DefaultSelector()
   for name in self.paths:
    stream=getattr(self.process,name)
    if stream is None:raise ValueError('OWNED_OUTPUT_PIPE_REQUIRED')
    os.set_blocking(stream.fileno(),False);selector.register(stream,selectors.EVENT_READ,name)
   while selector.get_map():
    if self.profile_console and not self.console_failure_flushed and time.monotonic()>=self.console_next_phase_poll:
     self.console_next_phase_poll=time.monotonic()+.05
     if self.budget.metadata_phase()=='FAILURE_DRAIN':self.console_failure_flushed=True;self._flush_console(final=True)
    for key,_ in selector.select(.05):
     raw=os.read(key.fileobj.fileno(),32768-len(self.console_buffer)if self.profile_console else 65536)
     if not raw:
      if self.profile_console:self._flush_console(final=True)
      self.eof.add(key.data);selector.unregister(key.fileobj);continue
     self._feed(key.data,raw)
  except BaseException as e:
   self.failure=type(e).__name__+':'+str(e)
   try:self.budget.failure(e,detail={'owner':self.owner,'captureIncomplete':True,'childOwnershipRetained':True})
   except BaseException:pass
  finally:
   operations=([('selector',selector.close)]if selector is not None else[])+[(name,getattr(self.process,name).close)for name in self.paths]
   for name,operation in operations:
    try:operation()
    except BaseException as close_error:
     secondary='CLOSE_SECONDARY:'+name+':'+type(close_error).__name__+':'+str(close_error)[:256]
     self.failure=secondary if self.failure is None else self.failure+';'+secondary
   self.done.set()
 def check(self):
  if self.failure:raise RuntimeError('OWNED_OUTPUT_FAILED:'+self.failure)
 def failed_snapshot(self):
  result={}
  for name,c in self.captures.items():
   prefix=self._normal_prefix(name);suffix=self.emergency.get(name);ref=None
   digest=self.normal_digests[name].copy();captured=c.bytes
   if suffix is not None:
    raw=Path(suffix.path).read_bytes();digest.update(raw);captured+=suffix.bytes;ref={'path':str(Path(suffix.path).relative_to(self.budget.evidence)),'bytes':suffix.bytes,'sha256':hashlib.sha256(raw).hexdigest()}
   complete=name in self.eof and self.failure is None and name not in self.uncertain and prefix['verified']and captured==self.observed[name]and digest.hexdigest()==self.observed_digests[name].hexdigest()
   if self.reserved_guardian:complete=complete and c.failure is None and self.failure_reserved_io is None and not self.console_buffer
   result[name]={'captureLayout':'ORIGINAL_PREFIX_AND_HELD_LEASE_FAILURE_DRAIN'if self.reserved_guardian else'VERIFIED_NORMAL_PREFIX_AND_EMERGENCY_SUFFIX','bytes':captured,'captureComplete':complete,'failure':self.failure or c.failure,'normalPrefixRef':prefix,'emergencySuffixRef':ref,'normalWriteRefusal':self.normal_refusals.get(name),'observedBytes':self.observed[name],'observedSHA256':self.observed_digests[name].hexdigest(),'logicalSHA256':digest.hexdigest(),'uncertainNormalIO':name in self.uncertain,**({'reservedFailureIO':self.failure_reserved_io,'pendingUncommittedBytes':len(self.console_buffer),'pendingUncommittedSHA256':hashlib.sha256(self.console_buffer).hexdigest(),'leaseReleased':self.released,'releaseBeforeFailureFence':self.released,'normalCloseQualified':False}if self.reserved_guardian else{})}
  return result
 def close_failed(self,timeout=2):
  self.thread.join(timeout)
  if self.thread.is_alive():raise RuntimeError('OWNED_OUTPUT_EOF_JOIN_DEADLINE')
  # Physical EOF never refunds an unresolved failed lifetime's original lease.
  return self.failed_snapshot()
 def close(self,timeout=2):
  if self.reserved_guardian and self.budget.metadata_phase()=='FAILURE_DRAIN':return self.close_failed(timeout)
  self.thread.join(timeout)
  if self.budget.metadata_phase()=='FAILURE_DRAIN':return self.close_failed(timeout)
  result={name:capture.finish(name in self.eof)for name,capture in self.captures.items()}
  if self.thread.is_alive():raise RuntimeError('OWNED_OUTPUT_EOF_JOIN_DEADLINE')
  self.check()
  if not all(row['captureComplete']for row in result.values()):raise RuntimeError('OWNED_OUTPUT_INCOMPLETE')
  if not self.released:
   try:self.budget.release_lease(self.lease);self.released=True
   except ValueError as fence:
    if str(fence)!='FAILED_LEASE_NO_REFUND'or self.budget.metadata_phase()!='FAILURE_DRAIN':raise
    return self.close_failed(timeout)
  if self.budget.metadata_phase()=='FAILURE_DRAIN':return self.close_failed(timeout)
  return result
