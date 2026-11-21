"""Separately admitted read-only AP/backend boot context after old fault drain.
No Activity, companion, native observation fabrication, input writer or grant.
Old failed context stays failed; this is not physical preflight or retention.
"""
from pathlib import Path
import hashlib,json,time
from .rc01 import need
from .lifecycle import Context
from .mission16 import common_bindings
from .acceptance_rc01 import original_ref
from .launch import SimulationLauncher
from .telemetry import CommittedTransportReader
from .paths import repository

def old_fault(path,digest,manifest,candidate):
 p=Path(path).absolute();scope=repository()/'evidence/betarc01';need(p.is_relative_to(scope)and p.is_file()and not any(q.is_symlink()for q in[p,*p.parents])and p.stat().st_size<=32768,'READONLY_OLD_FAULT_SCOPE');raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==digest,'READONLY_OLD_FAULT_SHA');v=json.loads(raw);need(v.get('format')=='aeris-betarc01-root-old-ap-fault-acceptance'and v.get('version')==1 and v.get('status')=='ROOT_COLD_VERIFIED_OLD_AP_CONTEXT_FAILED_DRAINED'and v.get('candidateSHA256')==candidate and v.get('commonBindings')==common_bindings(manifest)and v.get('kind')=='AP_REBOOT'and v.get('allOldActorsClosed')is True and v.get('oldFailurePreserved')is True and v.get('authorityRestorable')is False,'READONLY_OLD_CONTEXT_COLD_PREREQUISITE');need(Context(**v['context']).value()==v['context'],'READONLY_OLD_CONTEXT_TYPED');refs=v.get('originalEvidence');need(type(refs)is list and 4<=len(refs)<=12 and {'fault-request','old-ap-stage','owner-terminal','guardian'}<=set(r['role']for r in refs),'READONLY_OLD_FAULT_ORIGINAL_ROLES');[original_ref(r,scope)for r in refs];return v

def check_probe(owner):
 owner.check_deadline();c=owner.case;need(c is not None and c.get('readOnlyBootProbeRC01')is True and owner.root.name in('r301','r302')and c['companion']is None and c['writer'].server is None and c['writer'].thread is None and c['writer'].inflight is None and c['native'].latest is None and c['device'].observer.process is None,'READONLY_NO_ACTOR_OR_COMMAND_INGRESS')
 if c['monitor']._never_started():owner.budget.require_real_actor();owner.health();need(owner.guardian.process.poll()is None,'READONLY_GUARDIAN_PREPARATION_ALIVE');owner.guardian.output.check()
 else:c['monitor'].check()
 for name in c['resources'].children:c['resources'].require_alive(name)
 state=c['root']/'raw/transport-state.json'
 if state.exists():
  raw=state.read_bytes();need(len(raw)<=65536,'READONLY_TRANSPORT_PROJECTION_BOUND');return c['reader'].advance(json.loads(raw))
 return False

def start_probe(owner,image,prior,digest):
 c=owner.case;need(owner.root.name in('r301','r302')and c is not None and not c['APStarted']and not c['resources'].children and c['companion']is None and c['native'].latest is None,'READONLY_ONE_FRESH_AP_CONTEXT');need(c['context']['boot']!=prior['context']['boot']and c['context']['run']!=prior['context']['run'],'READONLY_NO_OLD_BOOT_REUSE');c['readOnlyBootProbeRC01']=True;c['config']['wipeState']=False;c['config']['readOnlyBootProbeRC01']={'format':'aeris-readonly-ap-boot-probe-rc01','version':1,'context':dict(c['context']),'priorContext':prior['context'],'oldFaultSHA256':digest,'stateMode':'COLD_CONFIG_NO_EEPROM_OR_MISSION_RETENTION_CLAIM','oldStateUntouched':True,'authorityRestorable':False,'nativeActivityStarted':False};c['reader']=CommittedTransportReader(c['root']/'raw/transport-journal',c['context']);c['monitor'].start();launcher=SimulationLauncher(c['config'],c['root']/'simulation',image=image,query=c['device'].host_query,check_live=lambda:check_probe(owner),budget=owner.budget);c['launcher']=launcher;receipt=launcher(c['resources'],owner.campaign.deadline_ns);c['APStarted']=True;c['phase']='READ_ONLY_NEW_AP_OBSERVATION';owner.event('READ_ONLY_NEW_AP_CONTEXT_READY',{'priorContext':prior['context'],'newContext':c['context'],'actualAPLaunch':receipt,'controlAuthorityGranted':False,'nativeActivityStarted':False,'missionOrEEPROMRetentionProven':False});return receipt

def no_native_ingress(reader):
 need(not reader.native_connection_seen and not reader.native_bytes_seen and not reader.pending_forward_seen and not reader.forward_unknown and reader.forward_intent is None and not any(reader.forward_pending.values()),'READONLY_ORIGINAL_NATIVE_CONNECTION_RX_FORWARD_MUST_BE_ABSENT')
 need(reader.witness.prefix=={'sequence':reader.seq,'sha256':reader.head},'READONLY_COMPLETE_COMMITTED_PREFIX')
 return dict(reader.witness.prefix)

def observe_probe(owner,prior,*,seconds=12):
 c=owner.case;end=time.monotonic_ns()+int(seconds*1e9)
 while time.monotonic_ns()<end:
  complete=check_probe(owner);w=c['reader'].witness;h=w.h;p=w.p
  if complete:no_native_ingress(c['reader'])
  if complete and h is not None and p is not None and h.get('armed')is False and type(p.get('bootMs'))is int and p['bootMs']>=0 and all(0<=time.monotonic_ns()-q['hostNs']<=1_500_000_000 for q in(h,p))and c['reader'].frames>0:
   actual={'format':'aeris-betarc01-readonly-new-ap-observation','version':1,'candidateSHA256':owner.digest,'oldContext':prior['context'],'newContext':dict(c['context']),'originalCRCHeartbeat':dict(h),'originalCRCGlobalPositionWithBootMs':dict(p),'observedActualAPBootMs':p['bootMs'],'committedTransportPrefix':dict(w.prefix),'actualAPLaunch':c['launcher'].receipt,'oldFailurePreserved':True,'nativeActivityStarted':False,'nativeInputSourceStarted':False,'MAVLinkApplicationTXBytes':0,'nativeIngressAbsenceMeaning':'COMPLETE_COMMITTED_PREFIX_NO_CONNECTION_RX_PENDING_OR_FORWARD','nativeConnectionEverSeen':False,'nativeRXEverSeen':False,'pendingForwardEverSeen':False,'flightAuthorityGranted':False,'physicalPreflightAccepted':False,'missionRetentionProven':False,'EEPROMRetentionProven':False,'stateMode':'COLD_CONFIG_NO_EEPROM_OR_MISSION_RETENTION_CLAIM','observedAPBootTimes':dict(w.boot_by_id),'bootClockRegressionClaimed':False,'requiresIndependentOldNewStageAndClockReplay':True,'flightAcceptance':False};owner.write('read-only-new-ap-observation.json',actual);return actual
  time.sleep(.1)
 raise TimeoutError('READONLY_ACTUAL_NEW_AP_CRC_HEARTBEAT_AND_BOOTCLOCK_REQUIRED_NOT_PID_OR_LABEL')


def main(argv=None):
 """Original read-only probe owner, called by the one Root CLI only after gates."""
 import argparse,os,signal,sys,traceback
 p=argparse.ArgumentParser(allow_abbrev=False);p.add_argument('--candidate',required=True);p.add_argument('--candidate-sha',required=True);p.add_argument('--spec',required=True);p.add_argument('--image',required=True);p.add_argument('--run',required=True);p.add_argument('--campaign-slot',choices=('r301','r302'),required=True);p.add_argument('--old-fault',required=True);p.add_argument('--old-fault-sha',required=True);p.add_argument('--inspect',action='store_true');a=p.parse_args(argv);R=repository();candidate=Path(a.candidate).resolve();os.environ.update(AERIS_REPOSITORY_ROOT=str(R),AERIS_CANDIDATE_DIR=str(candidate),AERIS_CANDIDATE_SHA256=a.candidate_sha,PYTHONDONTWRITEBYTECODE='1');sys.path[:0]=[str(candidate/'source'),str(R)]
 from aeris_runtime.candidate import load
 from aeris_runtime.entry import module_origin_receipt
 from aeris_runtime.product_inputs import validate
 from aeris_runtime.product_runtime import WorkbenchRuntime
 from aeris_runtime.preview10 import preview
 from aeris_runtime.reboot_rc01 import old_fault,start_probe,observe_probe,check_probe
 from aeris_runtime.rc01 import need
 from aeris_runtime.release_plan_h13 import role_for_slot,require_execution
 role_name,planned=role_for_slot(a.campaign_slot);need(planned['driver']=='observe'and planned['kind']=='ap-observation'and a.run==planned['run']and planned['newGenerations']==0,'READONLY_EXACT_PLAN_ROLE_NO_NATIVE_GENERATION')
 if not a.inspect:require_execution(role_name,a.candidate_sha,os.environ.get('AERIS_H13_EXECUTION_AUTH'),os.environ.get('AERIS_H13_EXECUTION_SHA'))
 m=load(candidate,a.candidate_sha);module_origin_receipt(candidate);graph=validate(m['productInputClosure']);entry=Path(__file__).resolve();need(entry==candidate/'source/aeris_runtime/reboot_rc01.py'and m['sourceSHA256'].get('aeris_runtime/reboot_rc01.py')==hashlib.sha256(entry.read_bytes()).hexdigest(),'READONLY_EXACT_SELECTED_MODULE_ENTRY');forecast=preview(candidate,a.candidate_sha,R/'evidence/betarc01'/a.campaign_slot,R/'planning/betarc01',Path(a.spec),seconds=180);need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'READONLY_FRESH_ADMISSION')
 if a.inspect:print(json.dumps({'status':'READONLY_SOURCE_INSPECTED_NO_ACTORS','forecast':forecast,'actualBootObservationAccepted':False}));raise SystemExit(0)
 prior=old_fault(a.old_fault,a.old_fault_sha,m,a.candidate_sha);owner=WorkbenchRuntime(candidate,a.candidate_sha,evidence=R/'evidence/betarc01'/a.campaign_slot,planning=R/'planning/betarc01',spec=a.spec,seconds=180);owner.root.mkdir(exist_ok=False);stopped=False
 class ProbeDiagnosticComplete(RuntimeError):pass
 def stop(sig,frame):
  nonlocal stopped
  stopped=True
 signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
 try:
  owner.bootstrap();case=owner.create_case(a.run,seconds=180);need(not stopped,'READONLY_TERMINATED');start_probe(owner,a.image,prior,a.old_fault_sha);observation=observe_probe(owner,prior);need(not stopped,'READONLY_TERMINATED');owner.write('read-only-probe-observed-before-close.json',{'status':'ACTUAL_NEW_CONTEXT_CRC_BOOT_OBSERVED_AWAITING_INDEPENDENT_COLD_REPLAY','observation':observation,'nativeActivityStarted':False,'flightAcceptance':False});raise ProbeDiagnosticComplete('READ_ONLY_NEW_AP_BOOT_OBSERVATION_COMPLETE_NOT_FLIGHT')
 except BaseException as error:
  try:owner.revoke_failure_ingress()
  except BaseException as secondary:error.add_note('PROBE_REVOKE_SECONDARY:'+str(secondary))
  if owner.budget is not None:
   try:owner.persist_owner_error(traceback.format_exc())
   except BaseException as secondary:error.add_note('PROBE_TRACE_SECONDARY:'+str(secondary))
   try:owner.fail_case(error)
   except BaseException as secondary:error.add_note('PROBE_DISPOSAL_SECONDARY:'+str(secondary))
  try:
   if not owner.closed:owner.close_guardian(failed=True)
  except BaseException as secondary:error.add_note('PROBE_GUARDIAN_SECONDARY:'+str(secondary))
  print(json.dumps({'status':'READ_ONLY_PROBE_DIAGNOSTIC_CLOSED_NOT_FLIGHT_ACCEPTANCE'if isinstance(error,ProbeDiagnosticComplete)else'READ_ONLY_PROBE_FAILED_PRESERVED','error':str(error),'notes':getattr(error,'__notes__',[]),'requiresIndependentOldNewRawClockReplay':True}));raise SystemExit(0 if isinstance(error,ProbeDiagnosticComplete)else 1)
