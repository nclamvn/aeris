"""Source-specific evidence producers; these never confer actor authority."""
from pathlib import Path
import base64,hashlib,os,threading,time
from .metadata_budget import MetadataBudget,encoded

class _Publication:
 def validate_source(self):
  if self.parent!=os.getpid()or self.thread!=threading.get_ident()or self.pending is not None:
   raise ValueError('EVIDENCE_ORIGINAL_PRODUCER_SCOPE')
 def _publish(self,raw):
  if type(raw)is not bytes or len(raw)>self.maximum or self.pending is not None:raise ValueError('EVIDENCE_ONE_BOUNDED_PUBLICATION')
  self.pending=raw
  try:
   if self.budget.metadata_phase()=='FAILURE_DRAIN':return self.budget.failure_reserved_write(self,raw)
   with self.budget.use_lease(self.lease):return self.budget.write(self.owner,self.path,raw)
  finally:self.pending=None
 def failure_reserved_request(self,raw):
  if self.parent!=os.getpid()or self.thread!=threading.get_ident()or raw is not self.pending or self.budget.metadata_phase()!='FAILURE_DRAIN':raise ValueError('EVIDENCE_EXACT_PENDING_FAILURE_BYTES')
  if self.path.exists()or self.path.is_symlink():raise ValueError('EVIDENCE_NO_RECEIPT_REUSE')
  return {'offset':0,'ticket':1,'append':False}

class RootIdentityQuery(_Publication):
 """Kernel identity proof before trusting the Guardian endpoint."""
 def __init__(self,client,budget):
  from .host_health import GuardianClient
  if type(client)is not GuardianClient or type(budget)is not MetadataBudget or client.root!=budget.evidence/'guardian':raise ValueError('ROOT_IDENTITY_EXACT_CLIENT_CASE')
  self.client=client;self.budget=budget;self.parent=os.getpid();self.thread=threading.get_ident();self.owner='host_queries';self.maximum=4096;self.pending=None
  with budget._locked():
   state=budget._state();budget._ready(state)
   if state['rootPID']!=self.parent or state['phase']!='LIVE':raise ValueError('ROOT_IDENTITY_LIVE_ROOT_NO_REUSE')
   self.ordinal=state.get('rootIdentityQueries',0)+1
   if self.ordinal>2:raise ValueError('ROOT_IDENTITY_SOURCE2_CLIENT_BOUND')
   self.path=budget.evidence/'sessions/root-guardian/host-queries'/('identity-%02d.json'%self.ordinal)
   if self.path.exists()or self.path.is_symlink():raise ValueError('ROOT_IDENTITY_LIVE_ROOT_NO_REUSE')
   self.lease=budget.reserve_lease({'host_queries':32768});state=budget._state();state['rootIdentityQueries']=self.ordinal;budget._save(state)
  budget.register_failure_producer(self)
 def validate_source(self):
  super().validate_source()
  from .host_health import GuardianClient
  if type(self.client)is not GuardianClient or self.client.root!=self.budget.evidence/'guardian'or self.ordinal not in(1,2)or self.path!=self.budget.evidence/'sessions/root-guardian/host-queries'/('identity-%02d.json'%self.ordinal):raise ValueError('ROOT_IDENTITY_SOURCE_DRIFT')
 def child_pid(self):return None
 def run(self):
  from .metadata_budget import capture_command
  self.validate_source();b=self.client.binding;argv=['ps','-p',str(b['pid']),'-o','lstart='];started=time.monotonic_ns();value=None;primary=None
  try:
   with self.budget.use_lease(self.lease):value=capture_command(self.budget,self.owner,argv,deadline_ns=started+2_000_000_000,stdout_limit=128,stderr_limit=128)
   primary=value['failure']
   if primary is None and value['stderr']:primary=RuntimeError('GUARDIAN_QUERY_STDERR')
  except BaseException as error:primary=error
  if primary is not None:self.budget.begin_failure_drain(primary)
  out=b''if value is None else value['stdout'];err=b''if value is None else value['stderr']
  row={'format':'aeris-root-guardian-identity-query','version':1,'rootPID':self.parent,'guardianPID':b['pid'],'guardianProcessStart':b['processStart'],'budgetSourceIdentity':b['budgetSourceIdentity'],'argv':argv,'startedHostNs':started,'finishedHostNs':time.monotonic_ns(),'stdoutBase64':base64.b64encode(out).decode(),'stderrBase64':base64.b64encode(err).decode(),'stdoutSHA256':hashlib.sha256(out).hexdigest(),'stderrSHA256':hashlib.sha256(err).hexdigest(),'exit':None if value is None else value['exit'],'captureComplete':False if value is None else value['captureComplete'],'failure':None if primary is None else type(primary).__name__+':'+str(primary)[:256],'authority':False}
  try:self._publish(encoded(row))
  except BaseException as storage:
   if primary is None:raise
   primary.add_note('ROOT_IDENTITY_EVIDENCE_UNDURABLE:'+type(storage).__name__+':'+str(storage)[:192]);raise primary from storage
  if primary is not None:raise primary
  self.budget.release_lease(self.lease);return out.decode()

class DiagnosticCloseReceipt(_Publication):
 """Reserve the failed disposition receipt before capture, using regular funds."""
 def __init__(self,job):
  from .diagnostic_job import DiagnosticJob
  if type(job)is not DiagnosticJob or job.process is None or job.lease is None:raise ValueError('DIAGNOSTIC_RECEIPT_EXACT_SPAWNED_JOB')
  self.job=job;self.budget=job.budget;self.parent=os.getpid();self.thread=threading.get_ident();self.owner='command_receipts';self.maximum=4096;self.pending=None;self.lease=job.lease
  self.path=self.budget.evidence/'observer'/('diagnostic-'+str(job.process.pid))/'close.json'
  self.budget.register_failure_producer(self)
 def child_pid(self):return self.job.process.pid
 def validate_source(self):
  super().validate_source()
  if self.job.budget is not self.budget or self.job.lease!=self.lease or self.path!=self.budget.evidence/'observer'/('diagnostic-'+str(self.child_pid()))/'close.json':raise ValueError('DIAGNOSTIC_RECEIPT_SOURCE_DRIFT')
 def publish(self,value,path):
  self.validate_source()
  if Path(path)!=self.path or self.budget.metadata_phase()!='FAILURE_DRAIN'or value.get('pid')!=self.child_pid()or self.job.process.poll()!=value.get('exit')or value.get('normalCloseQualified')is not False or value.get('leaseReleased')is not False or value.get('pendingLease')!=self.lease or value.get('noAuthorityDischarge')is not True:raise ValueError('DIAGNOSTIC_RECEIPT_ACTUAL_FAILED_DISPOSITION')
  return self._publish(encoded(value))
