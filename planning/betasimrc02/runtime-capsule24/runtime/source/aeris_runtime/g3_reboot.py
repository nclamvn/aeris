"""Fresh source-held read-only reboot observation, one separately admitted owner.

No Activity, native input writer, flight grant or application MAVLink TX. The
old failed mission stays interrupted. CRC telemetry proves a new AP context;
physical process exit alone proves neither boot nor ground nor mission retention.
"""
from pathlib import Path
import hashlib,json,secrets,time
from .rc01 import need
from .lifecycle import Context
from .launch import SimulationLauncher
from .telemetry import CommittedTransportReader
from .release_plan_h13 import role_for_slot
from .reboot_rc01 import no_native_ingress
from .g3_lifecycle import file,ref,read,request_retirement,verify_retired_child
from .disposal import dispose_resources
from .product_runtime import require_normal_writer_close

def require_role(owner):
 name,row=role_for_slot(owner.root.name)
 need(name=='ap-observation'and row['driver']=='observe'and row['kind']=='ap-observation'and row['newGenerations']==0,'G3_READONLY_HELD_ROLE')
 return row

def check(owner):
 owner.check_deadline();c=owner.case;require_role(owner)
 need(c is not None and c.get('readOnlyBootProbeRC01')is True and c['companion']is None and c['writer'].server is None and c['writer'].thread is None and c['writer'].inflight is None and c['native'].latest is None and c['device'].observer.process is None,'G3_READONLY_NO_NATIVE_OR_COMMAND_INGRESS')
 if c['monitor']._never_started():owner.budget.require_real_actor();owner.health();need(owner.guardian.process.poll()is None,'G3_READONLY_GUARDIAN_ALIVE');owner.guardian.output.check()
 else:c['monitor'].check()
 for name,child in c['resources'].children.items():
  if child.process.poll()is not None and c.get('g3RetirementRequest')is not None:verify_retired_child(owner,c,name)
  else:c['resources'].require_alive(name)
 p=c['root']/'raw/transport-state.json'
 if p.exists():
  complete=c['reader'].advance(json.loads(file(c['root'],p)))
  if complete:no_native_ingress(c['reader'])
  return complete
 return False

def start(owner,image,prior,old_fault_sha,checkpoint_path,checkpoint_sha):
 c=owner.case;row=require_role(owner)
 need(c['context']['run']==row['run']and not c['APStarted']and not c['resources'].children and c['companion']is None and c['native'].latest is None,'G3_READONLY_ONE_CASE')
 need(c['context']['run']!=prior['context']['run']and c['context']['boot']!=prior['context']['boot'],'G3_READONLY_DISTINCT_CONTEXT')
 from .fresh_storage import anchor
 checkpoint=anchor(owner,checkpoint_path,checkpoint_sha)
 c['g3ReadOnlyPrior']=prior;c['g3ReadOnlyCheckpoint']=checkpoint;c['g3ReadOnlyOldFaultSHA']=old_fault_sha
 c['readOnlyBootProbeRC01']=True;c['config']['wipeState']=False
 c['config']['readOnlyBootProbeRC01']={'format':'aeris-readonly-ap-boot-probe-rc01','version':1,'context':dict(c['context']),'priorContext':prior['context'],'oldFaultSHA256':old_fault_sha,'stateMode':'COLD_CONFIG_NO_EEPROM_OR_MISSION_RETENTION_CLAIM','oldStateUntouched':True,'authorityRestorable':False,'nativeActivityStarted':False}
 c['reader']=CommittedTransportReader(c['root']/'raw/transport-journal',c['context']);c['monitor'].start()
 launcher=SimulationLauncher(c['config'],c['root']/'simulation',image=image,query=c['device'].host_query,check_live=lambda:check(owner),budget=owner.budget);c['launcher']=launcher
 receipt=launcher(c['resources'],owner.campaign.deadline_ns);c['APStarted']=True;c['phase']='READ_ONLY_NEW_AP_OBSERVATION'
 owner.event('G3_READONLY_NEW_AP_READY',{'oldFaultSHA256':old_fault_sha,'priorContext':prior['context'],'newContext':c['context'],'actualAPLaunch':receipt,'nativeActivityStarted':False,'flightAuthorityGranted':False})
 return receipt

def observe(owner,prior,*,seconds=12):
 c=owner.case;end=time.monotonic_ns()+int(seconds*1e9)
 while time.monotonic_ns()<end:
  complete=check(owner);w=c['reader'].witness;h=w.h;p=w.p
  if complete and h is not None and p is not None and h['armed']is False and type(p.get('bootMs'))is int and p['bootMs']>=0 and all(0<=time.monotonic_ns()-q['hostNs']<=1_500_000_000 for q in(h,p)):
   observed=time.monotonic_ns()
   value={'observationHostNs':observed,'format':'aeris-betarc01-readonly-new-ap-observation','version':1,'candidateSHA256':owner.digest,'oldContext':prior['context'],'newContext':c['context'],'originalCRCHeartbeat':h,'originalCRCGlobalPositionWithBootMs':p,'observedActualAPBootMs':p['bootMs'],'committedTransportPrefix':dict(w.prefix),'actualAPLaunch':c['launcher'].receipt,'oldFailurePreserved':True,'nativeActivityStarted':False,'nativeInputSourceStarted':False,'flightAuthorityGranted':False,'MAVLinkApplicationTXBytes':0,'nativeConnectionEverSeen':False,'nativeRXEverSeen':False,'pendingForwardEverSeen':False,'stateMode':'COLD_CONFIG_NO_EEPROM_OR_MISSION_RETENTION_CLAIM','missionRetentionProven':False,'EEPROMRetentionProven':False,'physicalPreflightAccepted':False,'flightAcceptance':False,'authorityRestorable':False,'requiresIndependentOldNewStageAndClockReplay':True}
   owner.event('G3_READONLY_CRC_OBSERVED',{'observationSHA256':hashlib.sha256(__import__('aeris_runtime.metadata_budget',fromlist=['encoded']).encoded(value)).hexdigest(),'observationHostNs':observed})
   owner.write('read-only-new-ap-observation.json',value);return value
  time.sleep(.05)
 raise TimeoutError('G3_NEW_AP_ACTUAL_CRC_BOOT_OBSERVATION')

def replay_observation(owner,observation):
 c=owner.case;context=c['context'];need(observation['candidateSHA256']==owner.digest and observation['newContext']==context and observation['oldContext']==c['g3ReadOnlyPrior']['context'],'G3_READONLY_OBSERVATION_CONTEXT')
 need(context['run']!=observation['oldContext']['run']and context['boot']!=observation['oldContext']['boot'],'G3_READONLY_COLD_DISTINCT_CONTEXT')
 observed=observation.get('observationHostNs');need(type(observed)is int and all(type(q.get('hostNs'))is int and 0<=observed-q['hostNs']<=1_500_000_000 for q in(observation['originalCRCHeartbeat'],observation['originalCRCGlobalPositionWithBootMs'])),'G3_READONLY_COLD_FRESH1_5S')
 prefix=observation['committedTransportPrefix'];projection={'run':context['run'],'epoch':context['epoch'],'boot':context['boot'],'rawPrefixMeaning':'APPEND_EVENT_RETURNED_AFTER_ORIGINAL_FSYNC','rawJournalCommittedSequence':prefix['sequence'],'rawJournalCommittedHead':prefix['sha256']}
 r=CommittedTransportReader(c['root']/'raw/transport-journal',context)
 while not r.advance(projection):pass
 no_native_ingress(r);need(r.witness.h==observation['originalCRCHeartbeat']and r.witness.p==observation['originalCRCGlobalPositionWithBootMs'],'G3_READONLY_RAW_CRC_NOT_SUPPLIED_FIELDS')
 need(r.witness.h['armed']is False and r.witness.p['bootMs']==observation['observedActualAPBootMs'],'G3_READONLY_DISARMED_BOOT_CLOCK')
 launch=json.loads(file(c['root'],c['root']/'raw/ap-supervisor-launch.json'))
 need(all(launch[k]==context[k]for k in('run','epoch','boot'))and launch==c['launcher'].receipt['AP']and launch['APSHA256']==c['config']['APSHA256'],'G3_READONLY_ACTUAL_AP_SOURCE_LAUNCH')
 return r

def close(owner,observation):
 c=owner.case;require_role(owner);need(not c.get('g3ProbeCloseAttempted'),'G3_READONLY_CLOSE_ONCE');c['g3ProbeCloseAttempted']=True
 c['faultRC01']={'kind':'AP_OBSERVATION','nonce':secrets.token_hex(16),'dispatched':True};request_retirement(owner,c)
 end=time.monotonic_ns()+15_000_000_000
 while not(c['root']/'raw/backend-result.json').exists():
  check(owner);need(time.monotonic_ns()<end,'G3_READONLY_CAPTURE_CLOSE15S');time.sleep(.02)
 c['admissionRevoked']=True;c['phase']='READ_ONLY_AP_CLOSING'
 disposal=dispose_resources(c['resources'],primary_failure='READONLY_AP_CONTEXT_COMPLETE_NOT_MISSION',admission_revoked=True,deadline_ns=time.monotonic_ns()+30_000_000_000)
 need(disposal['errors']==[]and disposal['status']=='SIMULATOR_PHYSICALLY_DISPOSED_MISSION_FAILED','G3_READONLY_OWNED_DISPOSAL')
 c['normalDrainBoundary']=c['writer'].begin_close();native=c['native'].close();owner.budget.begin_normal_drain(owner)
 writer=c['writer'].close();require_normal_writer_close(c['writer'],writer);monitor=c['monitor'].close();need(monitor['durablyDrained']is True,'G3_READONLY_MONITOR_NORMAL_DRAIN')
 c['closed']=True;c['monitorClosed']=True;c['phase']='READ_ONLY_AP_MANAGED_CLOSED'
 report={'format':'aeris-g3-readonly-ap-case-closure','version':1,'status':'READONLY_NEW_AP_CLOSED_NOT_FLIGHT','candidateSHA256':owner.digest,'context':c['context'],'observationRef':ref(owner.root,owner.root/'reports/read-only-new-ap-observation.json'),'stageColdVerificationPending':True,'coldVerificationPendingUntilSDKExit0':True,'simulatorDisposal':disposal,'writer':writer,'nativeObserver':native,'monitor':monitor,'nativeActivityStarted':False,'normalMissionAccepted':False,'APGroundProven':False,'authorityRestorable':False,'flightAcceptance':False}
 owner.write('g3-readonly-ap-capture-closure.json',report)
 c['g3ReadOnlyPendingClosure']=report
 owner.write('native-storage-anchor-rc02.json',{**c['g3ReadOnlyCheckpoint'],'readOnlyObservationNativeDataNotReverified':True,'readOnlyObservationClosureRef':ref(owner.root,owner.root/'reports/g3-readonly-ap-capture-closure.json'),'authorityRestorable':False})
 return report

def terminal(owner,closure):
 need(owner.closed and owner.guardian_close_result.get('normalSDKAndGuardianExitZero')is True and owner.guardian_close_result.get('exceptional')is False,'G3_READONLY_SDK_EXIT0')
 state=owner.budget.snapshot();need(not state['failed']and not state['inFlight']and not state['leaseActors'],'G3_READONLY_NO_LIVE_LEASES')
 finish_cold(owner,closure)
 value={'format':'aeris-g3-readonly-owner-terminal','version':1,'status':'READ_ONLY_AP_OBSERVATION_CLOSED_AWAITING_ROOT_ACCEPTANCE','candidateSHA256':owner.digest,'primaryFailure':None,'readOnlyAPObservation':True,'normalMissionAccepted':False,'allActorsClosed':True,'authorityRestored':False,'closureRef':ref(owner.root,owner.root/'reports/g3-readonly-ap-closure.json'),'flightAcceptance':False}
 owner.write('owner-terminal.json',value,closing=True);return value

def finish_cold(owner,closure):
 c=owner.case;need(owner.closed and owner.guardian_close_result.get('normalSDKAndGuardianExitZero')is True,'G3_READONLY_COLD_AFTER_SDK_EXIT0')
 need(not c.get('g3ReadOnlyColdAttempted'),'G3_READONLY_ONE_COLD_REPLAY');c['g3ReadOnlyColdAttempted']=True
 need(all(type(x.process.poll())is int for x in c['resources'].children.values()),'G3_READONLY_NO_CASE_ACTORS')
 observation=json.loads(read(owner.root,closure['observationRef']));replay_observation(owner,observation)
 from .product_runtime import event_original_files
 from .metadata_budget import encoded
 event_original_files(owner.root,owner.digest,budget=owner.budget)
 matches=[]
 for line in file(owner.root,owner.root/'reports/runtime-events.jsonl',1048576).splitlines():
  row=json.loads(line)
  if row['kind']=='G3_READONLY_CRC_OBSERVED':
   original=row['detailRef'];stream=file(owner.root,owner.root/original['path'],65536);body=stream[original['offset']:original['offset']+original['bytes']]
   need(len(body)==original['bytes']and hashlib.sha256(body).hexdigest()==original['sha256'],'G3_READONLY_EVENT_DETAIL_ORIGINAL_RANGE')
   detail=json.loads(body)
   if detail['detail']=={'observationSHA256':hashlib.sha256(encoded(observation)).hexdigest(),'observationHostNs':observation['observationHostNs']}and detail['context']==c['context']and 0<=row['hostNs']-observation['observationHostNs']<=200_000_000:matches.append(row)
 need(len(matches)==1,'G3_READONLY_ORIGINAL_OBSERVATION_EVENT')
 r=CommittedTransportReader(c['root']/'raw/transport-journal',c['context']);projection=json.loads(file(c['root'],c['root']/'raw/transport-state.json'))
 while not r.advance(projection):pass
 no_native_ingress(r)
 from .g3_lifecycle import verify_complete_capture
 from .foundation.ap_stage09 import verify_stage
 stage=verify_stage(c['root']/'raw/ap-stage',*map(c['context'].get,('run','epoch','boot')))
 complete={**closure,'stage':stage,'stageColdVerificationPending':False,'rawProof':verify_complete_capture(owner,c),'coldVerificationPendingUntilSDKExit0':False}
 owner.write('g3-readonly-ap-closure.json',complete);c['g3ReadOnlyColdVerified']=ref(owner.root,owner.root/'reports/g3-readonly-ap-closure.json')
 return complete

def verify_terminal(owner,doc):
 c=owner.case;need(doc.get('format')=='aeris-g3-readonly-owner-terminal'and doc.get('readOnlyAPObservation')is True and doc.get('normalMissionAccepted')is False,'G3_READONLY_TERMINAL')
 need(doc['closureRef']==c.get('g3ReadOnlyColdVerified')and owner.closed and owner.guardian_close_result.get('normalSDKAndGuardianExitZero')is True,'G3_READONLY_SAME_OWNER_COLD_SEAL')
 closure=json.loads(read(owner.root,doc['closureRef']))
 need(closure['candidateSHA256']==owner.digest and closure['context']==c['context']and closure['simulatorDisposal']['errors']==[]and closure['monitor']['durablyDrained']is True and closure['coldVerificationPendingUntilSDKExit0']is False,'G3_READONLY_CLOSE_PROOF')
 need(all(type(x.process.poll())is int for x in c['resources'].children.values()),'G3_READONLY_ALL_OWNED_ACTORS_CLOSED')
 return {'sourceReplayVerified':True,'nativeActivityStarted':False,'normalMissionAccepted':False,'authorityRestorable':False}


def old_fault(path,digest,manifest,candidate):
 """Cold preceding G3 AP owner, already committed in the one release escrow.

 An owner terminal alone grants no new actor permission. This verifier requires
 the exact prior held slot and original global escrow commitment, then replays
 the AP capture and interrupted source bytes again in this separate cold owner.
 """
 from types import SimpleNamespace
 from .paths import repository
 from .integrated_release import config,metadata_root
 from .metadata_campaign import Escrow
 from .g3_lifecycle import verify_complete_capture,verify_fault_source
 from .release_plan_h13 import role
 role_ap=role('ap-reboot');scope=repository()/'evidence/betarc01'/role_ap['slot'];p=Path(path).absolute()
 need(p==scope/'reports/owner-terminal.json','G3_PRIOR_EXACT_AP_OWNER_TERMINAL')
 raw=file(scope,p);need(hashlib.sha256(raw).hexdigest()==digest,'G3_PRIOR_TERMINAL_SHA');doc=json.loads(raw)
 need(doc.get('format')=='aeris-g3-owner-terminal'and doc.get('expectedInterruption')is True and doc.get('candidateSHA256')==candidate and doc.get('normalMissionAccepted')is False,'G3_PRIOR_TYPED_EXPECTED_TERMINAL')
 state,_,_=Escrow(metadata_root(),candidate,config()).read()
 need(state is not None and state['active']is None and state['history']and state['history'][-1]['slot']==role_ap['slot']and state['history'][-1]['terminalSHA256']==digest,'G3_PRIOR_RELEASE_ESCROW_ORIGINAL_COMMIT')
 closure=json.loads(read(scope,doc['closureRef']));context=closure['context'];need(Context(**context).value()==context and context['run']==role_ap['run']and closure['normalMissionAccepted']is False and closure['sourceVerificationPendingUntilSDKExit0']is False,'G3_PRIOR_CONTEXT_AND_COLD_SCOPE')
 relative=Path(closure['caseRoot']);need(not relative.is_absolute()and'..'not in relative.parts,'G3_PRIOR_CASE_SCOPE');case_root=scope/relative
 cfg=json.loads(read(case_root,closure['configRef']));source=json.loads(read(scope,closure['sourceSealRef']))
 ack=json.loads(file(case_root,case_root/'raw/backend-result.json',262144))['g3RetirementAck']
 case={'root':case_root,'context':context,'config':cfg,'plannedSeconds':closure['plannedSeconds'],'productSourceSeal':source,'g3RetirementRequest':ack['request'],'g3Expected':{'kind':'AP_REBOOT'},'writer':SimpleNamespace(failure=None,observer_failure=None,inflight=None)}
 previous=SimpleNamespace(root=scope,digest=candidate,manifest=manifest,case=case)
 need(verify_fault_source(previous,case,{'status':'PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED','manualIntervention':False})==closure['sourceProof'],'G3_PRIOR_COLD_SOURCE_REPLAY')
 need(verify_complete_capture(previous,case)==closure['rawProof'],'G3_PRIOR_COLD_FULL_FRAME_CLOCK_REPLAY')
 need(closure['simulatorDisposal']['errors']==[]and closure['monitor']['durablyDrained']is True and closure['writer']['failure']is None,'G3_PRIOR_NORMAL_PHYSICAL_CLOSURE')
 return {'format':'aeris-g3-prior-ap-cold-proof','candidateSHA256':candidate,'context':context,'sourceClosureRef':doc['closureRef'],'priorTerminalSHA256':digest,'oldFailurePreserved':True,'authorityRestorable':False,'flightAcceptance':False}


def normal_drain_observation(owner):
 """Replay positive read-only probe provenance; absence flags alone never grant."""
 from .product_writer import ProductWriter
 from .product_native09 import ProductNativeProbe09
 from .native17 import AndroidDomain17
 from .resources import OwnedResources
 row=require_role(owner);c=owner.case
 need(c.get('readOnlyBootProbeRC01')is True and c.get('g3ProbeCloseAttempted')is True and c.get('admissionRevoked')is True and c.get('phase')=='READ_ONLY_AP_CLOSING','DRAIN_READONLY_SOURCE_PHASE')
 w=c['writer'];n=c['native'];d=c['device']
 need(type(w)is ProductWriter and w.budget is owner.budget and w.server is None and w.thread is None and w.sequence==0 and w.inflight is None and w.active_data_frame is None and w.ending is True,'DRAIN_READONLY_WRITER_NEVER_STARTED')
 need(type(n)is ProductNativeProbe09 and type(d)is AndroidDomain17 and n.device is d and n.manifest==owner.manifest and n.latest is None and n.requests==0 and n.pid is None and n.process_epoch is None and n.application_domain_ref is None and d.observer.process is None and d.observer.thread is None,'DRAIN_READONLY_NATIVE_NEVER_STARTED')
 need(type(c['resources'])is OwnedResources and c['companion']is None and c['APStarted']is True and bool(c['resources'].children),'DRAIN_READONLY_OWNED_PROBE_REQUIRED')
 for name,child in c['resources'].children.items():
  need(child.process.poll()is not None,'DRAIN_READONLY_PROBE_STILL_LIVE');verify_retired_child(owner,c,name)
 r=c['reader'];need(type(r)is CommittedTransportReader and r.root==c['root']/'raw/transport-journal'and r.context==c['context'],'DRAIN_READONLY_ORIGINAL_READER');no_native_ingress(r)
 observation=json.loads(file(owner.root,owner.root/'reports/read-only-new-ap-observation.json'));need(observation['candidateSHA256']==owner.digest and observation['newContext']==c['context']and observation['nativeActivityStarted']is False and observation['nativeInputSourceStarted']is False and observation['flightAuthorityGranted']is False,'DRAIN_READONLY_OBSERVATION_SCOPE')
 return {'sourceReadOnlyProbeVerified':True,'productiveNativeInputNeverStarted':True,'allProbeProcessesStopped':True,'authorityRestored':False}
