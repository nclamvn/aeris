"""Explicit bounded Root companion stdout/stderr; never owns flight authority."""
from pathlib import Path
import os,subprocess,time
from .metadata_budget import MetadataBudget,encoded
from .owned_output import OwnedOutput
_REAL_POPEN=subprocess.Popen
class DiagnosticJob:
 def __init__(self,budget,prefix,*,spawn=subprocess.Popen):
  if type(budget)is not MetadataBudget:raise ValueError('DIAGNOSTIC_EXACT_BUDGET')
  self.budget=budget;self.prefix=Path(prefix);self.spawn=spawn;self.process=None;self.output=None;self.lease=None;self.result=None;self.start_failure=None
 def _mark_failed(self,primary):
  try:self.budget.begin_failure_drain(primary)
  except BaseException as secondary:primary.add_note('DIAGNOSTIC_FAILURE_FENCE_SECONDARY:'+type(secondary).__name__+':'+str(secondary)[:192])
 def _uncaptured(self,reason):
  # No observer exists to prove pipe EOF, retained prefix, unknown IO or bytes
  # still buffered in the actual child's pipes. Zero retained is not complete.
  return {'format':'aeris-diagnostic-unavailable-capture','version':1,
   'captureComplete':False,'captureInitialized':self.output is not None,
   'reason':reason,'originalPipeBytesKnown':False,'IOOutcomeUnknown':True,
   'stdout':{'captureComplete':False,'EOFProven':False,'retainedPrefixKnown':False,'bytesRetained':None,'sha256':None},
   'stderr':{'captureComplete':False,'EOFProven':False,'retainedPrefixKnown':False,'bytesRetained':None,'sha256':None}}
 def start(self,argv):
  if self.process is not None:raise ValueError('DIAGNOSTIC_ONE_START')
  if self.budget.mock is False:self.budget.fence.check_ingress()
  if self.spawn is _REAL_POPEN:self.budget.require_real_actor()
  if type(argv)is not list or not all(type(v)is str for v in argv)or len(encoded(argv))>4096:raise ValueError('DIAGNOSTIC_ARGV4KiB')
  self.budget.tick('diagnosticChildren');self.lease=self.budget.reserve_diagnostic(self);self.started=time.monotonic_ns()
  try:
   spawn_args={'stdout':subprocess.PIPE,'stderr':subprocess.PIPE,'start_new_session':True}
   if self.budget.mock is False:spawn_args.update(self.budget.fence.spawn_kwargs(environment=os.environ))
   self.process=self.spawn(argv,**spawn_args)
  except BaseException as primary:
   try:self.budget.release_lease(self.lease);self.lease=None
   except BaseException as secondary:primary.add_note('DIAGNOSTIC_UNSPAWNED_RESERVATION_RETAINED:'+type(secondary).__name__+':'+str(secondary)[:192])
   raise
  # Retain the actual Popen and lease even if EOF/IO prevents PID enrollment or
  # capture construction. Physical wait is not evidence that pipes were read.
  try:
   self.budget.bind_lease_child(self.lease,self.process.pid)
   from .evidence_ownership import DiagnosticCloseReceipt
   self.close_receipt=DiagnosticCloseReceipt(self)
   self.output=OwnedOutput(self.budget,'external_task',self.process,{'stdout':self.prefix/'stdout','stderr':self.prefix/'stderr'},maximum_each=16384,lease=self.lease)
   with self.budget.use_lease(self.lease):self.budget.append_json('external_task',self.prefix/'launch.json',{'format':'aeris-diagnostic-child','version':3,'pid':self.process.pid,'argv':argv,'startedHostNs':self.started,'noAuthorityDischarge':True},maximum=8192)
  except BaseException as primary:
   self.start_failure=primary;self._mark_failed(primary);raise
  return self.process.pid
 def wait(self,deadline_ns):
  if getattr(self,'wait_failure',None)is not None:raise self.wait_failure
  if self.result is not None:return self.result
  if self.process is None:raise ValueError('DIAGNOSTIC_NOT_STARTED')
  seconds=(deadline_ns-time.monotonic_ns())/1e9
  if seconds<=0:
   secondary=TimeoutError('DIAGNOSTIC_OWNER_RETAINED_DEADLINE')
   if self.start_failure is None:raise secondary
   self.start_failure.add_note('DIAGNOSTIC_OWNED_PROCESS_EXIT_UNPROVEN:DEADLINE');self.wait_failure=self.start_failure;raise self.start_failure from secondary
  try:code=self.process.wait(timeout=seconds)
  except BaseException as secondary:
   if self.start_failure is None:raise
   self.start_failure.add_note('DIAGNOSTIC_OWNED_PROCESS_EXIT_UNPROVEN:'+type(secondary).__name__+':'+str(secondary)[:192]);self.wait_failure=self.start_failure;raise self.start_failure from secondary
  capture_error=self.start_failure
  if code!=0 and self.start_failure is None and self.budget.metadata_phase()not in ('FAILURE_DRAIN','CLOSED'):self._mark_failed(RuntimeError('DIAGNOSTIC_CHILD_EXIT_NONZERO:'+str(code)))
  failed=self.start_failure is not None or self.budget.metadata_phase()=='FAILURE_DRAIN' or self.output is None
  if self.output is None:
   capture_error=capture_error or RuntimeError('DIAGNOSTIC_CAPTURE_NOT_INITIALIZED')
   if self.start_failure is None:self._mark_failed(capture_error)
  if not failed:
   try:
    if self.budget.mock is False:self.budget.fence.check_ingress()
    capture=self.output.close()
   except BaseException as primary:self._mark_failed(primary);failed=True;capture_error=primary
  if failed:
   if self.output is None:capture=self._uncaptured('POST_SPAWN_CAPTURE_NOT_INITIALIZED')
   else:
    try:capture=self.output.close_failed()
    except BaseException as primary:
     capture_error=capture_error or primary
     try:capture=self.output.failed_snapshot()
     except BaseException as secondary:
      capture_error.add_note('DIAGNOSTIC_CAPTURE_SNAPSHOT_UNAVAILABLE:'+type(secondary).__name__+':'+str(secondary)[:192]);capture=self._uncaptured('FAILED_CAPTURE_SNAPSHOT_UNAVAILABLE')
   value={'format':'aeris-diagnostic-child-failed-close','version':1,'pid':self.process.pid,'exit':code,'startedHostNs':self.started,'finishedHostNs':time.monotonic_ns(),'capture':capture,'captureFailure':None if capture_error is None else type(capture_error).__name__+':'+str(capture_error)[:192],'failureDrain':True,'normalCloseQualified':False,'leaseReleased':False,'pendingLease':self.lease,'noAuthorityDischarge':True}
   if self.output is None or capture.get('format')=='aeris-diagnostic-unavailable-capture':value['ownedProcessDisposition']={'actualPID':self.process.pid,'waitReturnedExit':code,'exitObserved':type(code)is int,'signalsSentByWait':False,'allDescendantsGone':False,'stdoutEOFProven':False,'stderrEOFProven':False}
   path=(self.output.failure_root if self.output is not None else self.budget.evidence/'observer'/('diagnostic-'+str(self.process.pid)))/'close.json'
   if len(encoded(value))>4096:raise ValueError('DIAGNOSTIC_FAILED_CLOSE_SOURCE4KiB')
   try:ref=self.close_receipt.publish(value,path)
   except BaseException as storage:
    primary=capture_error or storage
    if primary is not storage:primary.add_note('DIAGNOSTIC_FAILED_RECEIPT_UNDURABLE:'+type(storage).__name__+':'+str(storage)[:192])
    self.wait_failure=primary;raise primary from storage
   self.failure_receipt_ref={'path':str(path.relative_to(self.budget.evidence)),'bytes':ref['bytes'],'sha256':ref['sha256']};self.result={**value,'failureReceiptRef':self.failure_receipt_ref};return self.result
  self.lease=None;value={'format':'aeris-diagnostic-child-close','version':3,'pid':self.process.pid,'exit':code,'startedHostNs':self.started,'finishedHostNs':time.monotonic_ns(),'capture':capture,'noAuthorityDischarge':True}
  try:self.budget.append_json('external_task',self.prefix/'close.json',value,maximum=4096)
  except BaseException as primary:self.wait_failure=primary;raise
  self.result=value;return self.result
