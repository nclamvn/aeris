"""Actual public Android journey. Root supplies simulator actors, never intents.
This driver contains no flight HTTP POST or shell MAVLink escape hatch.
"""
from aeris_runtime.public_ui_workload import PublicUIDriver,need
import json,re,time
from aeris_runtime.journey import checkpoint

def payload_lease_ready(s,prior_revision):
 camera=s.get('payloadCamera')or{};snapshot=(s.get('payloadAuthority')or{}).get('snapshot')or{};client=s.get('client')or{};flight=s.get('flight')or{};binding=s.get('binding')or{};at=snapshot.get('observedAtHostMonoMs');leases=snapshot.get('leases')or[]
 identities=[camera.get('deviceId'),flight.get('run'),(flight.get('request')or{}).get('boot'),binding.get('modelSha256'),binding.get('planSha256'),client.get('id'),client.get('instance')]
 if not all(type(v)is str and v for v in identities)or type(client.get('epoch'))is not int or client['epoch']<1:return False
 if not(type(camera.get('revision'))is int and camera['revision']>prior_revision and type(at)in(int,float)and snapshot.get('leaseCount',0)>0 and client.get('active')is True):return False
 return any(l.get('payloadId')==camera.get('deviceId')and l.get('flightRun')==flight.get('run')and l.get('flightBoot')==(flight.get('request')or{}).get('boot')and l.get('modelSha256')==binding.get('modelSha256')and l.get('planSha256')==binding.get('planSha256')and l.get('clientId')==client.get('id')and l.get('clientEpoch')==client.get('epoch')and l.get('clientInstance')==client.get('instance')and type(l.get('untilHostMonoMs'))in(int,float)and l['untilHostMonoMs']>at for l in leases)

def run(owner,case,check):
 need(case['device'].APPLICATION_PACKAGE==owner.manifest['native']['package'],'EXACT_SELECTED_RESTART_PACKAGE')
 ui=PublicUIDriver(owner,case,check);case['uiDriver']=ui
 ui.bind_geometry();ui.observation()
 ui.tap('workspace')
 if case.get('missionKindRC01')=='corridor':ui.choose('sitl-kind','Corridor hành lang')
 ui.tap('sitl-fixture')
 ui.wait_ui(lambda o:o.get('currentView')=='plan'and o.get('modal')is False and o.get('workbenchBusy')is False and o.get('planSha256')is None,description='FIXTURE_MODEL_AND_MODAL')
 ui.checked('datum');ui.tap('compile')
 ui.wait_ui(lambda o:o.get('currentView')=='plan'and o.get('modal')is False and o.get('workbenchBusy')is False and type(o.get('planSha256'))is str and re.fullmatch('[a-f0-9]{64}',o['planSha256'])is not None,description='COMPILE_COMPLETED')
 ui.tap('workspace');saved_initial=ui.save_workspace();ui.tap('close-modal');ui.tap('next-preflight');ui.checked('consent');ui.tap('approve')
 if case['plannedSeconds']==760:ui.choose('video-measure-profile','Dài · tối đa 12 phút')
 ui.tap('b-activate');ui.checked('b-home');ui.tap('b-connect');ui.wait(lambda s:bool(s['flight']['run']),seconds=15,description='CONNECTED')
 ui.wait(lambda s:(s['flight'].get('navigationReadiness')or{}).get('phase')=='DISARMED_READ_ONLY_NAVIGATION_READINESS'and(s['flight'].get('navigationReadiness')or{}).get('ready')is True,seconds=60,poll_seconds=.5,description='DISARMED_READ_ONLY_NAVIGATION_READINESS')
 ui.tap('b-preflight');ui.wait(lambda s:s['flight']['preflight']and s['flight']['preflight']['ready'],seconds=10,description='TYPED_PREFLIGHT')
 ui.tap('b-grant');ui.tap('b-upload');ui.wait(lambda s:bool(s['flight']['live'].get('readback63')),seconds=10,description='MISSION_READBACK')
 checkpoint(owner,case,'DISARMED_MISSION_PREPARATION')
 ui.tap('b-discover');ui.tap('b-select')
 ui.wait(lambda s:s.get('payloadCamera')is not None,seconds=5,description='PAYLOAD_CAMERA_READBACK')
 # Root opens source browser ONCE only after durable DISARMED preparation,
 # with explicit auto-source=1. Selection/readback gives NO payload lease.
 # It may wait for a qualified camera, but must never retry a failed publisher.
 ui.tap('video-start');ui.target('video-measure',seconds=60);ui.tap('video-measure')
 ui.wait(lambda s:(s['flight'].get('videoReadiness')or{}).get('ready')is True,seconds=15,description='GENUINE_PUBLISHER_VIDEO_ADMISSION')
 checkpoint(owner,case,'VIDEO_READY_BEFORE_ARM',{'source':'GENUINE_PUBLISHER_OBSERVATION_NOT_ARM_AUTHORITY'})
 ui.tap('b-preflight');ui.tap('b-arm');ui.wait(lambda s:s['flight']['live']['stage']=='ARMED_HOME_REVIEW',seconds=10,description='POST_ARM_HOME')
 ui.tap('b-home-refresh');ui.checked('b-home-after');ui.tap('b-auto')
 ui.wait(lambda s:bool(s['flight']['live']['armed'])and(s['flight'].get('latestPosition')or{}).get('relativeHomeM',0)>=3,seconds=25,description='AIRBORNE_AUTO')
 checkpoint(owner,case,'AIRBORNE_CONTROL',{'requiresColdCRCCompletion':True})
 integrated_start=time.monotonic_ns()
 # Fault gates also need a genuine pre-fault payload lease to prove revocation.
 prior_payload_revision=ui.state()['payloadCamera']['revision'];ui.tap('b-payload-grant');lease_state=ui.wait(lambda q:payload_lease_ready(q,prior_payload_revision),seconds=5,description='COMMITTED_PAYLOAD_GRANT_AND_CURRENT_SOURCE_LEASE')
 if case.get('faultKindRC01'):
  ui.event('FAULT_PRIOR_CURRENT_PAYLOAD_LEASE',{'snapshot':lease_state['payloadAuthority']['snapshot'],'cameraRevision':lease_state['payloadCamera']['revision'],'sourceDurabilityOrder':'MAIN_SESSION_GRANT_CAMERA_REVISION_FOLLOWS_AWAITED_PAYLOAD_LEASE_OBSERVED','requiresColdOriginalWALJoin':True,'authorityRestored':False})
 if case.get('faultKindRC01')is not None:return interrupted(owner,case,ui,check)
 ui.tap('video-capture');before_camera=ui.state().get('payloadCamera');ui.tap('b-gimbal');command_state=ui.wait(lambda s:s.get('payloadCamera')is not None and s['payloadCamera']['revision']>before_camera['revision'],seconds=5,description='MOCK_GIMBAL_READBACK_DURING_VIDEO');need(command_state['payloadCamera']['source']=='MOCK_PAYLOAD_READBACK','MOCK_GIMBAL_NO_HARDWARE_CLAIM');ui.event('MOCK_GIMBAL_DURING_VIDEO',{'camera':command_state['payloadCamera'],'videoReadiness':command_state['flight']['videoReadiness'],'physicalExecutionProven':False});checkpoint(owner,case,'PAYLOAD_SERVICE',{'mockReadbackOnly':True,'physicalExecutionProven':False});ui.tap('b-hold');ui.wait(lambda s:(s['flight'].get('manual')or{}).get('phase')=='HELD',seconds=5,description='HELD')
 ui.tap('b-manual-grant');x,y,w=ui.right_pad();ui.pointer_event('DOWN',x,y)
 ui.wait(lambda s:(s['flight'].get('manual')or{}).get('phase')=='MANUAL',seconds=5,description='GENUINE_NEUTRAL_HANDSHAKE')
 if case['plannedSeconds']!=760:
  # One small genuine pitch excursion in the short gate, then neutral. This
  # is Android-injected touch, not a physical-Hera HID or tracking claim.
  before=ui.state()['flight'].get('latestPosition');moved_y=round(y-w*.22);ui.pointer_event('MOVE',x,moved_y);until=time.monotonic_ns()+1_500_000_000
  while time.monotonic_ns()<until:
   check();state=ui.state();need((state['flight'].get('manual')or{}).get('phase')=='MANUAL','SHORT_MANEUVER_AUTHORITY');time.sleep(.2)
  ui.pointer_event('MOVE',x,y);after=ui.state()['flight'].get('latestPosition');ui.event('GENUINE_ANDROID_SHORT_PITCH_EXCURSION',{'beforePosition':before,'afterPosition':after,'padCenter':[x,y],'actualMove':[x,moved_y],'seconds':1.5,'executionProven':False,'requiresColdOriginalRCAndFDMJoin':True})
 duration=5;start=time.monotonic_ns();end=start+duration*1_000_000_000
 # A genuine held pointer is sampled by Android at unchanged20Hz. This loop
 # neither invents samples nor refreshes a clock/authority from host time.
 while time.monotonic_ns()<end:
  check();native=ui.native();s=ui.state();m=s['flight'].get('manual')or{}
  need((s['flight'].get('videoReadiness')or{}).get('ready')is True and s.get('payloadCamera')is not None,'VIDEO_AND_PAYLOAD_SERVICE_CONTINUITY');need(m.get('phase')=='MANUAL'and m.get('failure')is None,'MANUAL_CONTINUITY');need(native['input']['failed']is False and native['input']['configured']is True,'NATIVE_INPUT_SOURCE_CONTINUITY');time.sleep(.5)
 ui.pointer_event('UP',x,y);ui.wait(lambda s:(s['flight'].get('manual')or{}).get('phase')=='HELD',seconds=5,description='RELEASE_TO_HOLD')
 ui.event('MANUAL_SOURCE_INTERVAL',{'startedHostNs':start,'endedHostNs':time.monotonic_ns(),'requiredDurationSeconds':duration,'source':'GENUINE_ANDROID_INJECTED_TOUCH_NOT_HERA_HID','inputRateHz':20,'freshnessMs':250,'leaseMs':200,'noHostGeneratedInputSamples':True,'payloadServiceObservedThroughout':True,'payloadCommandsDuringHeldInterval':0,'gimbalCommandBeforeHeldInterval':True})
 # The long test proves a continuous airborne/video/service interval, not a
 # 600-second held pointer. Public payload actions happen only after UP -> HELD.
 if case['plannedSeconds']==760:
  due=[200,400,590];done=[];end=integrated_start+600_000_000_000
  while time.monotonic_ns()<end:
   check();ui.native();state=ui.state();manual=state['flight'].get('manual')or{}
   need(manual.get('phase')=='HELD'and manual.get('failure')is None,'INTEGRATED_HELD_CONTINUITY')
   need(state['flight']['live'].get('armed')is True and (state['flight'].get('latestPosition')or{}).get('relativeHomeM',0)>=3,'INTEGRATED_AIRBORNE_CONTINUITY')
   need((state['flight'].get('videoReadiness')or{}).get('ready')is True and state.get('payloadCamera')is not None,'INTEGRATED_VIDEO_PAYLOAD_CONTINUITY')
   elapsed=(time.monotonic_ns()-integrated_start)/1e9
   if due and elapsed>=due[0]:
    checkpoint_second=due.pop(0);need(ui.pointer is False,'NO_PAYLOAD_TAP_DURING_POINTER');ui.tap('b-payload-grant');prior=ui.state()['payloadCamera']['revision'];ui.tap('b-gimbal')
    observed=ui.wait(lambda q:q.get('payloadCamera')is not None and q['payloadCamera']['revision']>prior,seconds=5,description='CHECKPOINT_EXPLICIT_PAYLOAD_GIMBAL_READBACK')
    need(observed['payloadCamera']['source']=='MOCK_PAYLOAD_READBACK'and observed['flight']['videoReadiness'].get('ready')is True,'CHECKPOINT_MOCK_GIMBAL_VIDEO');ui.tap('video-capture');done.append(checkpoint_second)
    ui.event('INTEGRATED_PAYLOAD_CHECKPOINT',{'scheduledSecond':checkpoint_second,'observedElapsedSeconds':elapsed,'camera':observed['payloadCamera'],'grant':'EXPLICIT_PUBLIC_UI','physicalExecutionProven':False,'syntheticCaptureRequested':True})
   time.sleep(.5)
  need(done==[200,400,590],'ALL_INTEGRATED_PAYLOAD_CHECKPOINTS')
  ui.event('INTEGRATED_AIRBORNE_VIDEO_PAYLOAD_INTERVAL',{'startedHostNs':integrated_start,'endedHostNs':time.monotonic_ns(),'requiredContinuousSeconds':600,'manualRequiredSeconds':duration,'payloadCheckpoints':done,'originalCRCAndVideoColdJoinRequired':True,'actualImages':0})
 # A fresh explicit AUTO action is distinct from manual motion authority.
 # The previous RC lease remains retired; no touch is held during this tap.
 ui.tap('b-manual-release')
 ui.wait(lambda s:s['flight']['completion']['complete']is True,seconds=65,description='ORIGINAL_AUTO_COMPLETION')
 ui.target('video-save',seconds=95);ui.tap('video-save');ui.tap('b-close');s=ui.wait(lambda s:bool(s['reviews']),seconds=8,description='DURABLE_REVIEW');need(s['reviews'][-1]['accepted']is True,'NOMINAL_REVIEW_ACCEPTED')
 # Qualified video is checked only after the genuine Root CRC interval and
 # closed-review join exists; querying earlier is not retried as if a PASS.
 until=time.monotonic_ns()+10_000_000_000
 while case.get('intervalProof')is None and time.monotonic_ns()<until:
  check();need(case.get('intervalError')is None,'ROOT_VIDEO_INTERVAL_FAILED');time.sleep(.05)
 need(case.get('intervalProof')is not None,'ROOT_VIDEO_INTERVAL_NOT_READY');ui.tap('beta-quality');qualification=ui.wait(lambda s:s.get('latestVideoQualification')is not None,seconds=10,description='VIDEO_QUALIFICATION_RESULT');need(qualification['latestVideoQualification'].get('status')=='PASS','ORIGINAL_VIDEO_QUALIFICATION_NOT_PASS')
 # Public replay must load verified bytes and expose its real play/pause state;
 # no host-side direct player call or fabricated display sample is used.
 ui.tap('review-replay-'+s['reviews'][-1]['run']);ui.tap('replay-play');ui.target('replay-pause');time.sleep(1);ui.tap('replay-pause');ui.target('replay-play');ui.event('PUBLIC_REVIEW_REPLAY_PLAY_PAUSE',{'run':s['reviews'][-1]['run'],'source':'GENUINE_ANDROID_UI_EVENTS','positionAccuracyIndependentlyAccepted':False})
 # Explicit native workspace commit, then real Android process death/reload.
 ui.tap('workspace');saved_final=ui.save_workspace();ui.tap('close-modal');old_pid=ui.probe.pid;old_epoch=ui.probe.process_epoch
 original_closed=ui.native(True)['input'];need(original_closed.get('closed')is True and original_closed.get('configured')is False and original_closed.get('pending')is False and original_closed.get('failed')is False and original_closed.get('journal',{}).get('durablyDrained')is True,'ORIGINAL_PRE_RESTART_INPUT_GENERATION_CLOSED');case['device'].command(['shell','am','force-stop',case['device'].APPLICATION_PACKAGE],deadline_ns=time.monotonic_ns()+10_000_000_000);transition=owner.planned_native_rollover(deadline_ns=time.monotonic_ns()+25_000_000_000);case['managementCommand']('NATIVE_ROLLOVER')
 ui.geometry=None;ui.last_native=None;ui.next_native=0;ui.bind_geometry();restored=ui.workspace_saved();need(restored['head']==saved_final['head']and restored['planSHA256']==saved_final['planSHA256']and restored['observation'].get('consent')is False,'NATIVE_WORKSPACE_RESTART_NO_AUTHORITY');post=ui.state();need(post['client'].get('active')is not True and post['flight'].get('authority')is None,'RESTART_NO_OPERATOR_OR_FLIGHT_AUTHORITY');need(ui.probe.pid!=old_pid and ui.probe.process_epoch!=old_epoch,'ACTUAL_NEW_ANDROID_PROCESS');ui.tap('nav-review');ui.native(True)
 checkpoint(owner,case,'REVIEW_RESTART',{'workspaceHead':restored['head'],'authorityRestored':False})
 ui.event('PUBLIC_ANDROID_JOURNEY_COMPLETE',{'review':s['reviews'][-1],'nativeObservationRef':ui.probe.last_ref,'workspaceInitial':{k:v for k,v in saved_initial.items()if k!='observation'},'workspaceFinal':{k:v for k,v in saved_final.items()if k!='observation'},'restart':transition,'manualIntervention':False})
 return{'status':'PUBLIC_ANDROID_UI_WORKLOAD_COMPLETED','manualIntervention':False,'nativeUI':True,'manualSeconds':duration,'integratedRequiredSeconds':600 if case['plannedSeconds']==760 else None,'reviewRun':s['reviews'][-1]['run'],'reviewAccepted':True,'androidWorkspacePersistenceAndRestart':True,'scope':'NOMINAL_'+case.get('missionKindRC01','polygon').upper()+'_WITH_MANUAL_HOLD_AUTO_VIDEO_PAYLOAD_RESTART','notCovered':['LINKDROP','AP_REBOOT','FULL_RAW_SAF_PENDING_HANDOFF']}

def handoff(owner,case,raw_reference,check):
 from aeris_runtime.saf_receiver import verify_recipient,decode
 import base64,hashlib
 ui=case['uiDriver'];probe=case['native'];device=case['device'];need(device.budget.mock is False,'ACTUAL_SAF_REQUIRES_NONMOCK_OWNER')
 q,*_=ui.get('/api/raw-status');need(q.get('ok')is True and q['result'].get('ready')is True,'ROOT_CLOSED_RAW_READY');parts=q['result']['parts'];need(len(parts)<=8,'JOINT_SAF_DOCUMENT_BOUND')
 def saved(stream,index,previous):
  until=time.monotonic_ns()+15_000_000_000
  while time.monotonic_ns()<until:
   check();status=ui.native(True);exp=status['exportBudget']
   if exp.get('successCount',0)>previous:
    cap=probe.saf_document(stream,index);return cap
   time.sleep(1)
  raise TimeoutError('PUBLIC_UI_SAF_SUCCESS_NOT_OBSERVED_NO_RETRY')
 initial=ui.native(True)['exportBudget'].get('successCount',0);ui.tap('beta-export-raw');ui.save_dialog();manifest_cap=saved('manifest',-1,initial)
 # Obtain the bare immutable manifest bytes from its genuine SAF URI.
 # No host-source archive or summary is substituted for recipient bytes.
 with device.open_saf_document(manifest_cap,deadline_ns=time.monotonic_ns()+30_000_000_000,check=check)as source:
  chunks=[];size=0
  while True:
   b=source.read(65536)
   if not b:break
   size+=len(b);need(size<=32*1024*1024,'ACTUAL_MANIFEST_DOCUMENT32M');chunks.append(b)
  document=b''.join(chunks)
 original=document;need(hashlib.sha256(original).hexdigest()==raw_reference['manifestSHA256'],'ACTUAL_DOCUMENT_MANIFEST_SHA');manifest=decode(original);need(manifest.get('format')=='aeris-betasim-closed-raw-manifest'and manifest.get('authorityRestorable')is False,'ACTUAL_MANIFEST_SCOPE')
 caps={}
 for part in parts:
  stream=part['stream'];index=part['index'];previous=ui.native(True)['exportBudget'].get('successCount',0);ui.tap('raw-part-'+stream+'-'+str(index));ui.save_dialog();caps[(stream,index)]=saved(stream,index,previous)
 def opener(stream,index):
  cap=caps[(stream,index)]
  return lambda:device.open_saf_document(cap,deadline_ns=time.monotonic_ns()+60_000_000_000,check=check)
 result=verify_recipient(original,manifest_sha=raw_reference['manifestSHA256'],expected_context=case['context'],expected_candidate=owner.digest,bundle_openers=[opener('bundle',p['index'])for p in manifest['bundle']['parts']],native_openers=[opener('native-closed-files',p['index'])for p in manifest['nativeStream']['parts']])
 from aeris_runtime.once_reader import read_receipts
 expected={('manifest',-1)}|set(caps);rows=[r for r in read_receipts(device.store.root,'diagnostic')if r.get('format')=='aeris-native-saf-recipient-stream'and r.get('nativeManifestSHA256')==raw_reference['manifestSHA256']]
 need(len(rows)==len(expected)and {(r['stream'],r['index'])for r in rows}==expected and all(r.get('completeOriginalStream')is True and r.get('bothOriginalPipeEOF')is True and r.get('failure')is None and r.get('exit')==0 for r in rows),'ORIGINAL_NATIVE_URI_COMMAND_COMPLETENESS_JOIN')
 result.update(actualSAFOrigin='VERIFIED_GENUINE_NATIVE_IMMUTABLE_URI_RECEIPTS_AND_ORIGINAL_ADB_CONTENT_STREAMS',actualSAFBytesVerified=True,originalSAFStreamCount=len(rows),packageDocumentSHA256=hashlib.sha256(document).hexdigest(),executionEvidenceVerified=False)
 owner.write('recipient-independent-byte-verification.json',result);return {'status':'SAF_FULL_RAW_BYTES_EXPORTED_RECEIVER_VERIFIED','receiver':result,'manualIntervention':False,'fullRawRequiresSeparateFlightAndSignatureAcceptance':True}

class ExpectedInterruption(RuntimeError):pass

def interrupted(owner,case,ui,check):
 from aeris_runtime.fault_rc01 import request
 kind=case['faultKindRC01'];before=ui.state();run=before['flight']['run'];owner.begin_expected_fault();
 if kind=='native-restart':
  from aeris_runtime.g3_native import prime_producer_identity
  prime_producer_identity(owner,case)
 need(before['flight'].get('authority')is not None,'FAULT_PRIOR_ACTUAL_FLIGHT_AUTHORITY');original=request(owner,case)
 if kind=='native-restart':
  from aeris_runtime.g3_native import capture_lost_producer,require_lost_capture_boundary
  capture_lost_producer(owner,case)
  require_lost_capture_boundary(owner,case)
  ui.wait(lambda q:q['flight'].get('authority')is None and q.get('payloadAuthority',{}).get('snapshot',{}).get('leaseCount')==0,seconds=8,description='ORIGINAL_CLIENT_LOSS_REVOCATION_BEFORE_NEW_GENERATION',observe_native=False)
  old_pid=ui.probe.pid;old_epoch=ui.probe.process_epoch;transition=owner.planned_native_rollover(deadline_ns=time.monotonic_ns()+25_000_000_000);case['managementCommand']('NATIVE_ROLLOVER');ui.geometry=None;ui.last_native=None;ui.next_native=0;ui.bind_geometry();ui.observation();native=ui.native(True);state=ui.state();need(native['pid']!=old_pid and native['processEpoch']!=old_epoch and native['input']['configured']is False and native['input']['pending']is False and state['flight'].get('authority')is None and state['client'].get('active')is not True,'FAULT_REAL_NEW_NATIVE_IDENTITY_WITHOUT_RIGHTS');ui.event('FAULT_NATIVE_RESTART_OBSERVED',{'transition':transition,'newPID':native['pid'],'newProcessEpoch':native['processEpoch'],'originalNativeRef':ui.probe.last_ref,'priorInputOutcome':'UNKNOWN_UNTIL_COLD_REPLAY','authorityRestored':False})
 else:
  state=ui.wait(lambda q:q['flight'].get('authority')is None and ((q.get('payloadAuthority')or{}).get('snapshot')or{}).get('leaseCount')==0,seconds=12,description='FAULT_ACTUAL_REVOCATION',observe_native=False);need(state['flight'].get('authority')is None and state.get('payloadAuthority',{}).get('snapshot',{}).get('leaseCount')==0,'FAULT_NO_FLIGHT_OR_PAYLOAD_AUTHORITY');ui.event('FAULT_LINK_OR_AP_REVOCATION_OBSERVED',{'kind':kind,'originalRequest':original,'flight':state['flight'],'payloadCamera':state.get('payloadCamera'),'actualAPRebootStillRequiresColdPIDStageProof':kind=='ap-reboot','authorityRestored':False})
 # Any review must remain explicitly incomplete. Do not use an older review
 # or a successful command receipt as proof this interrupted mission finished.
 latest=ui.state();reviews=[r for r in latest.get('reviews',[])if r.get('run')==run]
 if not reviews:
  ui.tap('beta-faults')
  if kind=='native-restart':
   # New UI observation consent can close a genuinely grounded interruption;
   # it cannot revive the retired flight owner, input grant or old clock.
   ui.tap('b-activate');ui.wait(lambda q:q['flight'].get('interruptedClosable')is True,seconds=65,description='FRESH_GROUND_AFTER_ORIGINAL_AP_GCS_FAILSAFE',observe_native=False);ui.tap('b-close-interrupted')
  else:ui.tap('b-abort')
  latest=ui.wait(lambda q:any(r.get('run')==run for r in q.get('reviews',[])),seconds=10,description='FAULT_DURABLE_INTERRUPTED_REVIEW',observe_native=False);reviews=[r for r in latest.get('reviews',[])if r.get('run')==run]
 need(len(reviews)==1 and reviews[0].get('accepted')is False,'FAULT_REVIEW_NOT_NOMINAL_ACCEPTANCE');owner.write('fault-source-observation-rc01.json',{'format':'aeris-betarc01-observed-interrupted-case','version':1,'kind':kind,'request':original,'review':reviews[0],'authorityRestored':False,'normalCompletedClosureClaimed':False,'requiresColdActualFaultProof':True,'requiresIndependentOriginalRawAndNativeReplay':True,'flightAcceptance':False})
 # CloseForReview is a public native/UI action; observe its actual drained source.
 ui.wait(lambda q:True,seconds=1,description='INTERRUPTED_UI_REVIEW_PRESENT',observe_native=False)
 end=time.monotonic_ns()+10_000_000_000
 while time.monotonic_ns()<end:
  current=ui.native(True)['input']
  if current.get('closed')is True and current.get('pending')is False and current.get('configured')is False and current.get('failed')is False:break
  check();time.sleep(.1)
 else:raise TimeoutError('G3_CURRENT_NATIVE_CLOSE_NOT_OBSERVED')
 return {'status':'PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED','manualIntervention':False,'kind':kind,'reviewRun':run,'normalMissionAccepted':False,'authorityRestorable':False}
