"""Stable owned cached emulator guardian; never AP, input, bootstrap, or aircraft control."""
from pathlib import Path
import argparse,hashlib,json,os,signal,socket,subprocess,time
from collections import deque
from .admission import DiskGuard
from .metadata_budget import CAP as METADATA_CAP
from .candidate import put,sha,CAP as ARTIFACT_CAP
from .campaign import Campaign
from .paths import repository
from .policy import case_budget,campaign_budget
from .monitor import host_power
from pilot.betaintegrated01.runtime.ap_stage import canonical

from .owned_output import OwnedOutput as _SDKOutputBase
from .metadata_budget import BoundedCapture
import threading,re

class SDKConsoleOutput(_SDKOutputBase):
 """Exact SDK pipe producer; a Guardian writer with child-output funding."""
 def __init__(self,budget,owner,process,paths,*,maximum_each=500*1024,lease=None):
  if owner!='guardian'or maximum_each!=500*1024 or paths!={'stdout':budget.evidence/'guardian/console.txt'}:raise ValueError('SDK_CONSOLE_FIXED_SOURCE_DOMAIN')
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
  self.failure_pending=None;self.failure_reserved_io=None;self.reserved_guardian=(owner=='guardian'and maximum_each==500*1024 and paths=={'stdout':budget.evidence/'guardian/console.txt'})
  self.profile_console=self.reserved_guardian and bool(budget.snapshot().get('storageProfile'));self.console_buffer=bytearray();self.console_failure_flushed=False;self.console_next_phase_poll=0.
  self.thread=threading.Thread(target=self._pump,name='aeris-owned-output',daemon=True)
  self.funding_owner='child_output'if self.reserved_guardian and self.profile_console else owner
  if self.reserved_guardian:budget.register_failure_producer(self)
  self.bootstrap_pending=True
  try:
   with budget.use_lease(lease):self.captures={name:BoundedCapture(budget,owner,path,maximum_each)for name,path in paths.items()}
  finally:self.bootstrap_pending=False
  self.thread.start()
 def close(self,timeout=2):
  with self.budget.use_lease(self.lease):return super().close(timeout)

def guardian_source_sha():
 """Hash the exact selected module after its origin and live predicate checks."""
 import sys
 from .writer_contract_adapter import original
 return hashlib.sha256(original(sys.modules[__name__],'emulator')).hexdigest()

STOP=False
FAILED_DISPOSAL=False
def fail_dispose(*args):
 global STOP,FAILED_DISPOSAL
 STOP=True;FAILED_DISPOSAL=True
def stop(*args):
 global STOP
 STOP=True

class PhaseTiming:
 """Bounded non-authority timing; no IO, guard samples, or cadence service."""
 def __init__(self,*,now=time.monotonic_ns,cpu=time.thread_time_ns):
  self.now=now;self.cpu=cpu;self.rows=deque(maxlen=128);self.total=0;self.iteration=0;self.active=None;self.last_active=None;self.first_failure=None
 def call(self,phase,fn,*args,**kwargs):
  start=self.now();cpu=self.cpu();self.active={'phase':phase,'iteration':self.iteration,'enteredHostNs':start};error=None
  try:return fn(*args,**kwargs)
  except BaseException as exc:
   error={'type':type(exc).__name__,'reason':str(exc)[:512]}
   if self.first_failure is None:self.first_failure={**self.active,**error}
   raise
  finally:
   end=self.now();row={**self.active,'exitedHostNs':end,'durationNs':end-start,'threadCPUDeltaNs':self.cpu()-cpu,'exception':error};self.rows.append(row);self.total+=1;self.last_active=row;self.active=None
 def snapshot(self):
  return {'format':'aeris-guardian-phase-timing','version':1,'scope':'NON_AUTHORITY_ORIGINAL_CALL_DURATIONS_NOT_GUARD_SAMPLES_OR_CAUSAL_ATTRIBUTION','maximumRows':128,'totalCompletedPhases':self.total,'olderTimingRowsOverwritten':max(0,self.total-len(self.rows)),'rows':list(self.rows),'latestActivePhase':self.active,'lastCompletedPhase':self.last_active,'firstPhaseFailure':self.first_failure,'cadenceOrGuardHistoryChanged':False}

def _query(argv,budget,root,*,maximum=256):
 with (budget.cleanup_operation({'guardian':maximum+128+12288})if budget.metadata_phase()=='NORMAL_DRAIN'else budget.operation({'guardian':maximum+128+12288})):return _query_reserved(argv,budget,root,maximum=maximum)
def _query_reserved(argv,budget,root,*,maximum=256):
 from .metadata_budget import capture_command
 value=capture_command(budget,'guardian',argv,deadline_ns=time.monotonic_ns()+2_000_000_000,stdout_limit=maximum,stderr_limit=128);out=value['stdout'];err=value['stderr'];path=Path(root)/'query-output.raw';offset=budget.member_size(path)
 budget.write('guardian',path,out+err,append=True,closing=budget.metadata_phase()!='LIVE')
 budget.append_json('guardian',Path(root)/'queries.jsonl',[time.monotonic_ns(),offset,len(out),len(err),hashlib.sha256(out+err).hexdigest()],maximum=256,closing=budget.metadata_phase()!='LIVE')
 if value['failure']is not None:raise value['failure']
 if err:raise RuntimeError('GUARDIAN_QUERY_STDERR')
 return out.decode()

ADB_EXECUTABLE_SHA256='1811e253b21b12cbfda7201ebaf86c10e7ddcb5c606a7a81f7c82b4c429c2d3b'
ADB_STARTUP_STDERR=b'* daemon not running; starting now at tcp:5037\n* daemon started successfully\n'
def prepare_adb_server(adb,budget,root,campaign):
 """One exact source-admitted daemon preparation; ordinary queries stay strict."""
 from .metadata_budget import MetadataBudget,capture_command
 if type(budget)is not MetadataBudget:raise ValueError('ADB_SETUP_EXACT_METADATA_BUDGET')
 if budget.mock is False:budget.fence.check_ingress()
 budget.require_real_actor();campaign.check()
 if type(adb)is not str or not Path(adb).is_absolute()or sha(adb)!=ADB_EXECUTABLE_SHA256:raise ValueError('ADB_SETUP_PINNED_EXECUTABLE_REQUIRED')
 root=Path(root);target=root/'adb-server-setup.json'
 if budget.member_exists(target):raise ValueError('ADB_SETUP_ONE_DISPATCH_NO_RETRY')
 # Raw+query journal+stage receipt+new parent fit this source-fixed claim.
 with budget.operation({'guardian':32768}):
  campaign.check();started=time.monotonic_ns();deadline=min(campaign.deadline_ns,started+2_000_000_000);argv=[adb,'start-server'];out=err=b'';code=None;complete=False;primary=None
  try:
   if deadline<=started:raise TimeoutError('ADB_SETUP_ORIGINAL_CAMPAIGN_DEADLINE')
   value=capture_command(budget,'guardian',argv,deadline_ns=deadline,stdout_limit=64,stderr_limit=128);out=value['stdout'];err=value['stderr'];code=value['exit'];complete=value['captureComplete'];primary=value['failure']
   if primary is None:
    if not complete or type(code)is not int or code!=0:raise RuntimeError('ADB_SETUP_INCOMPLETE_OR_EXIT')
    if time.monotonic_ns()>=deadline:raise TimeoutError('ADB_SETUP_ORIGINAL2S_FINAL_DEADLINE')
    if out:raise RuntimeError('ADB_SETUP_UNEXPECTED_STDOUT')
    if err not in(b'',ADB_STARTUP_STDERR):raise RuntimeError('ADB_SETUP_UNEXPECTED_STDERR')
  except BaseException as error:primary=primary or error
  ended=time.monotonic_ns();path=root/'query-output.raw';raw=out+err;refs=None
  try:
   offset=budget.member_size(path);published=budget.write('guardian',path,raw,append=True,closing=primary is not None)
   refs={name+'Ref':{'path':str(path),'offset':offset+extra,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}for name,data,extra in[('stdout',out,0),('stderr',err,len(out))]}
   if 'logicalReference'in published:
    for ref in refs.values():ref['path']=published['physicalPath']
    refs.update(queryLogicalReference=published['logicalReference'],queryLogicalPath=str(path),queryOffsetDomain='LOGICAL_MEMBER_BYTES')
   budget.append_json('guardian',root/'queries.jsonl',[ended,offset,len(out),len(err),hashlib.sha256(raw).hexdigest()],maximum=256,closing=primary is not None)
   receipt={'format':'aeris-adb-server-preparation','version':1,'argv':argv,'ADBExecutableSHA256':ADB_EXECUTABLE_SHA256,'startedHostNs':started,'finishedHostNs':ended,'deadlineHostNs':deadline,'exit':code,'captureComplete':complete,'failure':None if primary is None else type(primary).__name__+':'+str(primary)[:256],'serverPreparationComplete':primary is None,'warmObserved':primary is None and err==b'','deadlineScope':'COMMAND_POPEN_EOF_WAIT_CLEANUP','devicesQueryStillRequired':True,'acceptedStartupBanner':err==ADB_STARTUP_STDERR,'APStarted':False,'emulatorStarted':False,**refs}
   publication=budget.write_member_value('adb-server-setup.json',receipt,closing=primary is not None)
  except BaseException as storage:
   if primary is None:primary=storage
   else:primary.add_note('ADB_SETUP_STORAGE_SECONDARY:'+type(storage).__name__+':'+str(storage)[:192])
   fallback=None
   try:
    failed=root/'adb-server-setup.failed-prefix.raw';budget.write('guardian',failed,raw,closing=True);fallback={'path':str(failed),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
   except BaseException as secondary:primary.add_note('ADB_SETUP_RAW_PREFIX_UNDURABLE:'+type(secondary).__name__+':'+str(secondary)[:128])
   try:budget.failure(primary,detail={'stage':'adb-server-preparation','captureComplete':False,'ready':False,'failedPrefixRef':fallback,'storageSecondary':type(storage).__name__+':'+str(storage)[:192]})
   except BaseException as secondary:primary.add_note('ADB_SETUP_DIAGNOSTIC_UNDURABLE:'+type(secondary).__name__+':'+str(secondary)[:128])
   raise primary
  if primary is not None:raise primary
  from .storage_profile import encode_member_value
  body=encode_member_value('adb-server-setup.json',receipt)
  if 'logicalReference'in publication:
   from .member_pack import read_reference
   physical=budget.evidence/'guardian/normal-evidence.pack';reference=publication['logicalReference']
   expected={'profile':budget.snapshot()['storageProfile']['id'],'role':budget.snapshot()['storageProfile']['role'],'case':budget.evidence.name,'sourceSHA256':budget.snapshot()['sourceIdentity'],'owner':'guardian'}
   if publication.get('physicalPath')!=str(physical)or publication.get('logicalPath')!=str(target)or reference.get('context')!=expected or reference!=budget.member_reference('adb-server-setup.json')or read_reference(physical,reference,require_sealed=True)!=body:raise ValueError('ADB_SETUP_COMMITTED_ORIGINAL_MEMBER_JOIN')
   return {'path':str(physical),'logicalPath':str(target),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),'logicalReference':reference,'byteDomain':'EXACT_LOGICAL_MEMBER_ORIGINAL','devicesQueryStillRequired':True}
  if target.is_symlink()or not target.is_file()or target.read_bytes()!=body or publication.get('bytes')!=len(body)or publication.get('sha256')!=hashlib.sha256(body).hexdigest():raise ValueError('ADB_SETUP_COMMITTED_ORIGINAL_FILE_JOIN')
  return {'path':str(target),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),'byteDomain':'EXACT_STANDALONE_FILE_ORIGINAL','devicesQueryStillRequired':True}

_HEALTH_CLIENTS={}
def observe_guardian(root,source_sha,*,now=time.monotonic_ns,budget=None):
 from .host_health import GuardianClient
 if budget is None:raise ValueError('GUARDIAN_OBSERVATION_EXPLICIT_BUDGET')
 key=(str(Path(root).resolve()),source_sha)
 if key not in _HEALTH_CLIENTS:
  if len(_HEALTH_CLIENTS)>=2:raise ValueError('GUARDIAN_CLIENT_INSTANCE_BOUND')
  _HEALTH_CLIENTS[key]=GuardianClient(root,source_sha,budget=budget)
 return _HEALTH_CLIENTS[key]()

def finalize_guardian(spec,root,budget,*,primary,child,output,health,server,guard,timing,startup_budget_capture,sdk_process_start,failed_disposal=False):
 """Original finalizer shared by actual run and OS-seam component tests.
 Failure always changes subsequent cleanup disposition; never grants actors.
 """
 if primary is None and budget.metadata_phase()=='FAILURE_DRAIN':
  primary=(health.failure if health is not None else None)or RuntimeError(str(budget.snapshot().get('failed')))
 adb=spec['ADB'];failure=None if primary is None else type(primary).__name__+':'+str(primary)
 from .cleanup import cleanup
 receipts={};pre_stop_failed=False;first_cleanup_failure=[None]
 def current_failure():
  if primary is not None:return primary
  original=budget.snapshot().get('failed');candidates=[health.failure if health is not None else None,first_cleanup_failure[0]]
  for value in candidates:
   if isinstance(value,BaseException)and type(value).__name__+':'+str(value)[:512]==original:return value
  return first_cleanup_failure[0]or candidates[0]or RuntimeError(str(original))
 def stop_emulator():
  if child is None:return
  receipt=receipts.setdefault('SDKStop',{'status':'NO_NORMAL_REQUEST','requestAttempts':0,'forcedDisposal':False,'SDKExit':None});deadline=time.monotonic_ns()+25_000_000_000;observed=[];stop_error=None
  def wait_owned(end):
   while child.poll()is None:
    if health is not None and budget.metadata_phase()!='FAILURE_DRAIN':
     try:health.closing_check()
     except BaseException as error:
      health.latch(error)
      if not observed:observed.append(error)
    remaining=(end-time.monotonic_ns())/1e9
    if remaining<=0:raise subprocess.TimeoutExpired(child.args,25)
    try:child.wait(timeout=min(.1,remaining))
    except subprocess.TimeoutExpired:pass
  normal=primary is None and not failed_disposal and not pre_stop_failed and budget.metadata_phase()!='FAILURE_DRAIN'
  try:
   if normal:
    if health is None or not health.managed_closing or len(health.threads)==3 and health.threads[2].is_alive():raise RuntimeError('OWNED_EMULATOR_RETAINED_INVENTORY_NOT_QUIESCED')
    from .sdk_shutdown05 import request_stop
    request_stop(child,sdk_process_start,spec,budget,root,health.closing_check,deadline,receipt,adb_sha=ADB_EXECUTABLE_SHA256)
    wait_owned(deadline);receipt['SDKExitObservedHostNs']=time.monotonic_ns()
    if receipt['SDKExitObservedHostNs']>=deadline:raise subprocess.TimeoutExpired(child.args,25)
    if observed:raise observed[0]
    if child.returncode!=0:raise RuntimeError('SDK_EXIT_NONZERO_NOT_NORMAL_CLOSURE:'+str(child.returncode))
   elif budget.metadata_phase()=='FAILURE_DRAIN':raise current_failure()
   else:raise RuntimeError('SDK_NORMAL_STOP_BLOCKED_BY_PRIOR_FAILURE')
  except BaseException as error:
   budget.begin_failure_drain(error);stop_error=error;receipt['forcedDisposal']=True;receipt['status']='FAILED_DISPOSAL_NOT_NORMAL';receipt['failure']=type(error).__name__+':'+str(error)[:256]
   try:
    if child.poll()is None:
     os.killpg(child.pid,signal.SIGTERM)
     try:wait_owned(deadline)
     except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);wait_owned(time.monotonic_ns()+10_000_000_000)
   except BaseException as secondary:error.add_note('SDK_DISPOSAL_SECONDARY:'+type(secondary).__name__+':'+str(secondary)[:192])
  finally:receipt['SDKExit']=child.poll();receipt.setdefault('SDKExitObservedHostNs',time.monotonic_ns())
  if stop_error is not None:raise stop_error
 if failed_disposal and primary is None:primary=RuntimeError('SIMULATOR_FAILED_PHYSICAL_DISPOSAL_NOT_ACCEPTANCE')
 if primary is not None:budget.begin_failure_drain(primary)
 def capture_close(label,operation):
  nonlocal pre_stop_failed
  try:receipts[label]=operation()
  except BaseException as error:
   cause=current_failure()if budget.metadata_phase()=='FAILURE_DRAIN'else error
   if first_cleanup_failure[0]is None:first_cleanup_failure[0]=cause
   budget.begin_failure_drain(cause);pre_stop_failed=True
   if cause is not error:
    cause.add_note('GUARDIAN_CLEANUP_SECONDARY:'+label+':'+type(error).__name__+':'+str(error)[:192]);raise cause from error
   raise
 ops=[]
 if child is not None and child.poll()is None and health is not None and primary is None and not failed_disposal:
  from .guest_sync_h4 import guardian_sync
  ops.append(('guarded-guest-sync-before-sdk-stop',lambda:capture_close('guestSyncH4',lambda:{'status':'SKIPPED_FAILURE_FENCE_NO_NEW_COMMAND','flightAcceptance':False}if budget.metadata_phase()=='FAILURE_DRAIN'else guardian_sync(adb,budget,root,health.check))))
 else:receipts['guestSyncH4']={'status':'SKIPPED_FAILED_OR_UNSTARTED_CONTEXT_NO_NEW_COMMAND','flightAcceptance':False}
 if server is not None:ops.append(('health-endpoint-drain-before-managed-closing',lambda:capture_close('healthEndpointDrain',server.close)))
 if health is not None:ops.append(('inventory-quiesce-before-owned-stop',lambda:capture_close('managedBefore',lambda:health.quiesce_failure(current_failure())if budget.metadata_phase()=='FAILURE_DRAIN'else health.begin_managed_close())))
 ops.append(('owned-emulator-stop',lambda:capture_close('SDKPhysicalStop',stop_emulator)))
 if output is not None:ops.append(('owned-emulator-output-close',lambda:capture_close('output',lambda:output.close_failed()if budget.metadata_phase()=='FAILURE_DRAIN'else output.close())))
 if health is not None:
  ops.append(('stable-final-owned-avd-census',lambda:capture_close('managedAfter',lambda:{'status':'NOT_RUN_FAILURE_NO_NORMAL_CENSUS','flightAcceptance':False}if budget.metadata_phase()=='FAILURE_DRAIN'else health.final_managed_census())))
  ops.append(('host-health-close',lambda:capture_close('health',lambda:health.drain_failure(current_failure())if budget.metadata_phase()=='FAILURE_DRAIN'else health.close())))
 primary=cleanup(primary,ops)
 if primary is None and budget.metadata_phase()=='FAILURE_DRAIN':primary=current_failure()
 if primary is not None:budget.begin_failure_drain(primary);failure=type(primary).__name__+':'+str(primary)
 if server is not None:
  try:receipts['ipcTrace']=server.flush_trace(budget)
  except BaseException as diagnostic_error:
   print(json.dumps({'secondaryDiagnosticFailure':type(diagnostic_error).__name__+':'+str(diagnostic_error)[:512],'originalFailure':failure,'ipcCapture':'INCOMPLETE','flightAcceptance':False}),flush=True)
   budget.begin_failure_drain(diagnostic_error)
   if primary is None:primary=diagnostic_error;failure=type(primary).__name__+':'+str(primary)
   else:primary.add_note('IPC10_SERVER_TRACE_SECONDARY:'+str(diagnostic_error)[:256])
 output_receipt=receipts.get('output');health_receipt=receipts.get('health')
 if budget.metadata_phase()!='FAILURE_DRAIN'and budget.snapshot().get('storageProfile'):
  for name in('queries.jsonl','query-output.raw'):
   if budget.member_exists(root/name):budget.seal_member(name)
 try:
  budget.write_member_value('closure.json',{'failure':failure,'exit':None if child is None else child.poll(),'hostNs':time.monotonic_ns(),'APStarted':False,'flightCommands':0,'ipcTraceRef':receipts.get('ipcTrace'),'cleanupNotes':[]if primary is None else[str(x)[:256]for x in getattr(primary,'__notes__',())[-8:]],'outputCapture':output_receipt,'health':health_receipt,'managedBefore':receipts.get('managedBefore'),'managedAfter':receipts.get('managedAfter'),'guestSyncH4':receipts.get('guestSyncH4'),'exceptionalPhysicalDisposal':failed_disposal or primary is not None,'APGroundProven':False,'flightAcceptance':False,'startupCaseBudget':startup_budget_capture(),'SDKStop':receipts.get('SDKStop'),'durablyDrained':primary is None and not failed_disposal and health_receipt is not None and health_receipt.get('durablyDrained')is True},closing=True)
 except BaseException as storage:
  if primary is None:raise
  primary.add_note('GUARDIAN_CLOSURE_DIAGNOSTIC_UNDURABLE:'+type(storage).__name__+':'+str(storage)[:256])
 try:
  diagnostic={**timing.snapshot(),'hostHealthTraces':None if health is None else{'acquisition':health.power_trace.snapshot(),'writer':health.audit.trace.snapshot(),'inventoryFault':getattr(health,'inventory_fault',None)},'guardianSourceSHA256':guardian_source_sha(),'originalFailure':failure,'originalGuardDiagnostic':None if guard is None else guard.diagnostic(),'startupCaseBudget':startup_budget_capture(),'closedHostNs':time.monotonic_ns(),'APStarted':False}
  budget.write_member_value('phase-timing.json',diagnostic,closing=True)
 except BaseException as diagnostic_error:print(json.dumps({'secondaryDiagnosticFailure':type(diagnostic_error).__name__+':'+str(diagnostic_error)[:512],'originalFailure':failure,'flightAcceptance':False}),flush=True)
 return {'primary':primary,'failure':failure,'receipts':receipts,'exitCode':1 if failure else 0}

def run(spec,root,campaign_clock,inventory,*,seconds,budget=None):
 global STOP,FAILED_DISPOSAL
 from .metadata_budget import MetadataBudget
 from .owned_output import OwnedOutput
 budget=budget or MetadataBudget.attach(os.environ['AERIS_METADATA_BUDGET'])
 if type(budget)is not MetadataBudget:raise ValueError('EXACT_GUARDIAN_METADATA_BUDGET')
 # Real attach must already validate inherited descriptors before its mkdir.
 # A supplied real budget must also prove current liveness before startup.
 if budget.mock is False:budget.fence.check_ingress()
 budget.require_real_actor()
 budget.claim_guardian_pack()
 from .mission16 import nominal_duration
 root=Path(root);seconds=nominal_duration(root.parent.name,seconds)
 if root.exists():raise ValueError('GUARDIAN_FRESH_ROOT')
 campaign=Campaign(campaign_clock,budget=budget);repo=repository();guard=None;health=None;server=None;child=None;output=None;failure=None;primary=None;started=time.monotonic_ns();timing=PhaseTiming();owner_pid=os.getppid();b=None;budget_read_started=None;budget_read_finished=None;budget_comparison_reached=False;sdk_process_start=None
 def startup_budget_capture():
  # Cold diagnostic of the original evaluation, never a new query or grant.
  status='NOT_REACHED'if budget_read_started is None and b is None else'NOT_CAPTURED'
  if b is not None and budget_comparison_reached and budget_read_started is not None and budget_read_finished is not None:status='STARTUP_ADMITTED'if b['admitted']is True else'STARTUP_REFUSED'
  return {'format':'aeris-guardian-startup-case-budget-capture','version':1,'status':status,'selectedSeconds':seconds,'readCalculationBracketStartedHostNs':budget_read_started,'readCalculationBracketFinishedHostNs':budget_read_finished,'actualFreeBytes':None if b is None else b['actualFreeBytes'],'requiredFreeBytes':None if b is None else b['requiredFreeBytes'],'admitted':None if b is None else b['admitted'],'comparisonReached':budget_comparison_reached,'candidateSHA256':os.environ.get('AERIS_CANDIDATE_SHA256'),'guardianModule':'aeris_runtime/emulator.py','policyModule':'aeris_runtime/policy.py','policyOrigin':None if b is None else b['policyOrigin'],'observationScope':'SAME_ORIGINAL_STARTUP_EVALUATION_NOT_CURRENT_FREE_OR_EXACT_SYSCALL_TIME','additionalFreeQueries':0,'authority':False}
 try:
  timing.call('startup_campaign_check',campaign.check)
  try:budget_read_started=time.monotonic_ns()
  except BaseException:pass
  b=case_budget(__import__('shutil').disk_usage(repo).free,seconds)
  try:budget_read_finished=time.monotonic_ns()
  except BaseException:pass
  budget_comparison_reached=True
  if b['admitted']is not True:raise ValueError('EMULATOR_EXACT_SELECTED_CASE_BUDGET')
  argv=spec['argv'];avd=Path(spec['AVD']);sdk=Path(spec['SDK']);adb=spec['ADB']
  if argv[:5]!=[str(sdk/'emulator/emulator'),'-avd','aeris-beta-m1','-port','5582'] or '-wipe-data'in argv:raise ValueError('CACHED_OWNED_EMULATOR_ARGV')
  for name,fact in spec['prerequisites'].items():
   if sha(fact['path'])!=fact['sha256']:raise ValueError('CACHED_PREREQUISITE:'+name)
  if sha(avd/'config.ini')!=spec['AVDConfigSHA256']:raise ValueError('AVD_CONFIGURATION_SHA')
  adb_preparation=timing.call('adb_server_prepare',prepare_adb_server,adb,budget,root,campaign)
  if 'emulator-5582' in timing.call('adb_devices_query',_query,[adb,'devices'],budget,root,maximum=4096):raise RuntimeError('EMULATOR_ALREADY_PRESENT')
  for port in (5582,5583):
   with socket.socket() as s:s.bind(('127.0.0.1',port))
  from .host_health import HostHealth,HealthServer,source_sha,budget_binding
  import secrets
  health=HostHealth(root,budget,'guardian',inventory=inventory,check_inventory=_caps);ready=timing.call('real_health_prime',health.start);guard=health.disk;prime=ready['actualPrime'];p=ready['power'];timing.call('primed_campaign_check',campaign.check);barrier=health.barrier();timing.call('admission_write',budget.write_member_value,'admission.json',{'ADBServerPreparation':adb_preparation,'capacity':b,'power':p,'actualPrime':prime,'healthBarrier':barrier,'sourceSHA256':guardian_source_sha(),'absoluteCampaignDeadlineNs':campaign.deadline_ns,'APStarted':False})
  console_lease=budget.reserve_lease({'child_output':500*1024+16384});env={**os.environ,'ANDROID_AVD_HOME':str(avd.parent),'ANDROID_USER_HOME':spec['ANDROID_USER_HOME'],'ANDROID_HOME':str(sdk),'ANDROID_SDK_ROOT':str(sdk)};env.pop('AERIS_INHERITED_FENCE_V1',None);health.check();health.barrier()
  if budget.mock is False:budget.fence.check_ingress()
  # SDK owns AVD, not shared metadata. Guardian retains the old OFDs through stop.
  child=subprocess.Popen(argv,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True);budget.bind_lease_child(console_lease,child.pid);output=SDKConsoleOutput(budget,'guardian',child,{'stdout':root/'console.txt'},maximum_each=500*1024,lease=console_lease)
  process_start=_query(['ps','-p',str(os.getpid()),'-o','lstart='],budget,root,maximum=128).strip()
  sdk_process_start=_query(['ps','-p',str(child.pid),'-o','lstart='],budget,root,maximum=128).strip()
  binding={**budget_binding(budget),'version':1,'instance':secrets.token_hex(16),'pid':os.getpid(),'processStart':process_start,'guardianSourceSHA256':guardian_source_sha(),'healthSourceSHA256':source_sha()}
  budget.write_member_value('launch.json',{'pid':child.pid,'processStart':sdk_process_start,'guardianPID':os.getpid(),'guardianProcessStart':process_start,'guardianSourceSHA256':guardian_source_sha(),'healthBinding':binding,'argv':argv,'ADBExecutableSHA256':ADB_EXECUTABLE_SHA256,'startedHostNs':started,'originalCampaignDeadlineNs':campaign.deadline_ns})
  health.check();health.barrier();server=HealthServer(root,health,binding);server.start()
  tick=0
  while not STOP:
   if budget.mock is False:budget.fence.check_ingress()
   if os.getppid()!=owner_pid:
    FAILED_DISPOSAL=True;raise RuntimeError('RUNTIME_OWNER_DIED_SIMULATOR_DISPOSAL')
   timing.iteration=tick+1;timing.call('health_read',health.check);timing.call('campaign_check',campaign.check);output.check()
   if server.failure or not server.thread.is_alive():raise RuntimeError('HOST_HEALTH_ENDPOINT_DEAD')
   if timing.call('child_poll',child.poll)is not None:raise RuntimeError('OWNED_EMULATOR_EXIT')
   tick+=1
   timing.call('sleep',time.sleep,.5)
 except BaseException as e:
  primary=e;failure=type(e).__name__+':'+str(e);budget.begin_failure_drain(e)
  try:budget.write('guardian',root/'failure.json',canonical({'failure':failure[:2048],'hostNs':time.monotonic_ns(),'APStarted':False,'startupCaseBudget':startup_budget_capture()})+b'\n',closing=True)
  except BaseException as storage:e.add_note('GUARDIAN_FAILURE_DIAGNOSTIC_UNDURABLE:'+str(storage))
 finally:
  final=finalize_guardian(spec,root,budget,primary=primary,child=child,output=output,health=health,server=server,guard=guard,timing=timing,startup_budget_capture=startup_budget_capture,sdk_process_start=sdk_process_start,failed_disposal=FAILED_DISPOSAL)
  failure=final['failure'];primary=final['primary']
 return 1 if failure else 0

def _caps(v):
 if any(type(v.get(k))is not int or not 0<=v[k]<=limit for k,limit in {'metadataBytes':METADATA_CAP,'exportBytes':192*2**20,'AVDPositiveGrowthBytes':512*2**20,'artifactBytes':ARTIFACT_CAP,'taskAllocatedBytes':campaign_budget()['taskHardPeakBytes']}.items()):raise RuntimeError('SHARED_ORIGINAL_CAP')

def main():
 from .inventory import Inventory
 from .entry import module_origin_receipt
 from .candidate import load
 candidate=os.environ['AERIS_CANDIDATE_DIR'];load(candidate,os.environ['AERIS_CANDIDATE_SHA256']);module_origin_receipt(candidate)
 p=argparse.ArgumentParser();p.add_argument('--spec',required=True);p.add_argument('--root',required=True);p.add_argument('--campaign',required=True);p.add_argument('--evidence',required=True);p.add_argument('--planning',required=True);p.add_argument('--avd-baseline',required=True);p.add_argument('--artifact-root');p.add_argument('--seconds',required=True,type=int,choices=(180,760));a=p.parse_args();spec=json.loads(Path(a.spec).read_bytes());signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop);signal.signal(signal.SIGUSR1,fail_dispose);raise SystemExit(run(spec,a.root,a.campaign,Inventory(a.evidence,a.planning,spec['AVD'],a.avd_baseline,artifact_root=a.artifact_root),seconds=a.seconds))
if __name__=='__main__':main()
