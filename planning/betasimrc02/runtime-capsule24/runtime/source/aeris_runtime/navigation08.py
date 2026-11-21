"""One outstanding durable navigation credit, not a flight/authority API.

Only preparation moves before the final ORIGINAL observation. All actual age,
actor, source, live, filesystem and command capture guards remain authoritative.
"""
from contextlib import contextmanager
import hashlib,os,threading,time
from .stage_trace import StageTrace
from .metadata_budget import encoded

def need(v,n):
 if not v:raise ValueError('NAVIGATION08_'+n)
class PreparedNavigation:
 def __init__(self,device,intent,binding,kind):
  need(getattr(device,'_navigation08',None)is None,'ONE_OUTSTANDING')
  need(type(intent)is str and 0<len(intent)<=160 and callable(binding)and kind in('tap','swipe'),'INTENT')
  need(device.store is not None and device.io_broker is None,'DIRECT_DEVICE_ONLY')
  self.device=device;self.intent=intent;self.binding_provider=binding;self.binding=encoded(binding());need(len(self.binding)<=2048,'BINDING_BOUND')
  self.kind=kind;self.pid=os.getpid();self.thread=threading.get_ident();self.root=str(device.root.absolute());self.adb=device.adb;self.serial=device.serial;self.cls=type(device);self.budget=device.budget;self.observer=device.observer;self.source=None;self.lease=None;self.spent=False;self.consumed=False;self.closed=False;self.releaseDisposition='NOT_ATTEMPTED';self.used=False;self.observation=None;self.trace=StageTrace();self.critical={};self.critical_failure=None;self.failure=None;self.created=device.now();device._navigation08=self
  try:
   with self.phase('prepare'):
    with self.phase('checks'):
     state=device._check_budget_actor();self.source=state['sourceIdentity']
     if device.live_check is not None:device.live_check()
    with device.budget.trace_stages(self.trace):
     self.lease=device.budget.reserve_lease({'commands':2*65+512+32768,'command_receipts':1280+8192,'external_task':32768+8192})
     # A global command count is spent once even if subsequent selection cancels.
     # Device command sequence is deliberately NOT assigned before nested target planning.
     with self.trace.span('quota_charge'):device.budget.tick('commands');self.spent=True
    self.prepared=device.now()
  except BaseException as primary:
   self.failure=primary;self.close(primary);raise
 @contextmanager
 def phase(self,name):
  codes={'prepare':'reserve','HTTP':'query','encode':'reply_encode','retention':'prefix_persist','checks':'health_read','prePopen':'popen'}
  begin=None;cost=None;failed=False
  try:begin=time.monotonic_ns();cost=time.thread_time_ns()
  except BaseException as error:self.critical_failure=type(error).__name__
  try:
   with self.trace.span(codes[name]):yield
  except BaseException:failed=True;raise
  finally:
   try:
    end=time.monotonic_ns();cpu=time.thread_time_ns()
    if begin is not None and cost is not None and 0<=begin<=end<2**63 and 0<=cpu-cost<2**63:self.critical[name]=[begin,end,end-begin,cpu-cost,threading.get_native_id(),failed]
    else:self.critical_failure='DIAGNOSTIC_CLOCK_UNKNOWN'
   except BaseException as error:self.critical_failure=type(error).__name__
 def validate(self,intent,binding):
  d=self.device;need(not self.closed and not self.consumed and d._navigation08 is self and self.pid==os.getpid()and self.thread==threading.get_ident()and self.cls is type(d)and self.budget is d.budget and self.observer is d.observer and self.root==str(d.root.absolute())and self.adb==d.adb and self.serial==d.serial and self.intent==intent and self.binding==encoded(binding)and self.binding==encoded(self.binding_provider()),'EXACT_SINGLE_USE_OWNER_INTENT_CONTEXT')
  need(self.spent and self.lease is not None,'DURABLE_CREDIT_REQUIRED')
  need(type(self.created)is int and self.created<=d.now(),'MONOTONIC_PREPARATION')
 def select(self,*,intent,binding,started,received,age,raw,args):
  import math,re
  self.validate(intent,binding);d=self.device
  need(self.observation is None and type(started)is int and type(received)is int and self.created<=started<=received<=d.now()and type(age)in(int,float)and math.isfinite(age)and 0<=age<=200 and type(raw)is bytes and 0<len(raw)<=65536,'ORIGINAL_FINITE_OBSERVATION')
  args=tuple(args);tap=len(args)==5 and args[:3]==('shell','input','tap')and all(type(x)is str and re.fullmatch('[0-9]{1,4}',x)for x in args[3:]);swipe=d.serial=='emulator-5582'and d.observer.tag=='AERIS_PRODUCT_STATUS'and len(args)==8 and args[:3]==('shell','input','swipe')and args[-1]=='250'and all(type(x)is str and re.fullmatch('[0-9]{1,4}',x)for x in args[3:7])
  need(tap if self.kind=='tap'else swipe,'EXACT_NAVIGATION_ARGUMENTS')
  bound=d._command_bound(list(args));need(type(bound)is int and 0<bound<=64,'ORIGINAL_DEVICE_OUTPUT_BOUND64');self.maximum_bytes=bound
  deadline=started+int((200-age)*1e6)
  self.observation={'startedHostNs':started,'receivedHostNs':received,'ageMs':age,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'absoluteDispatchDeadlineNs':deadline};self.args=args;self.deadline=deadline
  return deadline
 @contextmanager
 def retain(self):
  self.validate(self.intent,self.binding_provider())
  need(not self.used and not self.closed and self.observation is not None,'RETAIN_ONCE');self.used=True
  with self.budget.use_lease(self.lease),self.budget.trace_stages(self.trace):
   self.retaining=True
   try:yield
   finally:self.retaining=False
 def dispatch(self,args,*,intent,binding,deadline_ns):
  self.validate(intent,binding);need(getattr(self,'retaining',False)and getattr(self.budget.local,'claim',None)==self.lease,'ACTIVE_EXACT_LEASE_REQUIRED')
  need(self.used and self.observation is not None and tuple(args)==self.args and type(deadline_ns)is int and deadline_ns>0,'RETAINED_ORIGINAL_AND_EXACT_ARGUMENTS')
  d=self.device
  with self.phase('checks'):
   state=d._check_budget_actor();need(state['sourceIdentity']==self.source,'SAME_SOURCE_IDENTITY')
   if d.live_check is not None:d.live_check()
  # This token may only be consumed after the caller's fsynced original event.
  need(getattr(self,'retained',False),'ORIGINAL_EVENT_DURABLY_RETAINED')
  bound=d._command_bound(list(args));need(type(bound)is int and 0<bound<=64,'ORIGINAL_DEVICE_OUTPUT_BOUND64');maximum_bytes=min(self.maximum_bytes,bound)
  self.consumed=True
  return d._command(list(args),deadline_ns=deadline_ns,maximum_bytes=maximum_bytes,dispatch_deadline_ns=self.deadline,_navigation08=self)
 def snapshot(self):
  try:
   t=self.trace.snapshot();raw=encoded(t)
   if len(raw)>8192:t={'scope':'DIAGNOSTIC_NOT_RETAINED','totalCompleted':self.trace.total,'snapshotDataOmittedBecauseBound':True}
   result={'format':'aeris-navigation08-diagnostic','version':1,'intent':self.intent,'pid':self.pid,'thread':self.thread,'sourceIdentity':self.source,'lease':self.lease,'globalCommandCreditSpent':self.spent,'consumed':self.consumed,'cancelled':not self.consumed,'closed':self.closed,'byteLeaseRelease':self.releaseDisposition,'observation':self.observation,'failure':None if self.failure is None else type(self.failure).__name__+':'+str(self.failure)[:256],'timings':t,'criticalSpans':dict(self.critical),'criticalFields':['beginNs','endNs','wallNs','threadCPUNs','threadID','failed'],'criticalFailure':self.critical_failure,'stageMeanings':{'query':'FINAL_ORIGINAL_HTTP','health_read':'SOURCE_AND_LIVE_GUARDS','reply_encode':'ORIGINAL_HASH_AND_COMPRESSION','prefix_persist':'ORIGINAL_EVENT_RETENTION_FSYNC','reserve':'PRE_FINAL_HTTP_RESERVATION','quota_charge':'PRE_FINAL_HTTP_GLOBAL_COMMAND_CREDIT','disk_check':'ORIGINAL_COMMAND_ENSURE','popen':'ORIGINAL_FINAL_GUARD_AND_POPEN'},'timingAuthority':False,'wallMinusThreadCPU':'UNCLASSIFIED_NOT_IO_OR_GIL_OR_SCHEDULER_PROOF'}
   if len(encoded(result))>10000:result['timings']={'scope':'NOT_RETAINED_BOUND','timingAuthority':False}
   return result
  except BaseException as error:return {'format':'aeris-navigation08-diagnostic','timingAuthority':False,'diagnosticFailure':type(error).__name__,'globalCommandCreditSpent':self.spent,'consumed':self.consumed}
 def close(self,primary=None):
  need(self.pid==os.getpid()and self.thread==threading.get_ident(),'OWNER_ONLY_CLOSE')
  if self.closed:return
  self.failure=primary or self.failure;self.closed=True;self.device._navigation08=None
  try:
   if self.lease is not None:self.budget.release_lease(self.lease)
   self.releaseDisposition='RELEASED_UNUSED_BYTES_ONLY'
  except BaseException as secondary:
   self.releaseDisposition='FAILED_OR_UNKNOWN';self.failure=primary if primary is not None else secondary
   if primary is None:raise
   primary.add_note('NAVIGATION08_BYTE_RELEASE_SECONDARY:'+str(secondary)[:256])
  finally:self.device.navigation08_diagnostic=self.snapshot()
@contextmanager
def prepare(device,intent,binding,kind='tap'):
 credit=PreparedNavigation(device,intent,binding,kind);primary=None
 try:yield credit
 except BaseException as error:primary=error;raise
 finally:credit.close(primary)

def export_into(value,device):
 """Optional cold diagnostic only; retain the existing original32KiB boundary."""
 try:
  diagnostic=getattr(device,'navigation08_diagnostic',None)
  if diagnostic is not None and len(encoded({**value,'lastNavigationDiagnostic':diagnostic}))<=32768:return {**value,'lastNavigationDiagnostic':diagnostic}
 except BaseException:pass
 return value
