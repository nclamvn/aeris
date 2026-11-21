"""Expected-interruption lifecycle; original evidence, never nominal flight seal.

This path does not call fail_case for an expected, verified scenario. Any actual
writer, monitor, clock, quota or disposal failure still takes the existing
failed-owner path and leaves shared escrow fenced. OPEN is never renamed CLOSED.
"""
from pathlib import Path
import hashlib,json,re,time,signal,os
from .metadata_budget import encoded
from .product_seal import original_rows
from .telemetry import CommittedTransportReader
from .product_runtime import require_normal_writer_close
from .disposal import dispose_resources,stop_owned
from .resources import OwnedChild
from .integrated_release import step
KINDS={'link-loss':'LINK_LOSS','ap-reboot':'AP_REBOOT','native-restart':'NATIVE_RESTART'}

def need(v,n):
 if not v:raise ValueError('G3_'+n)
def file(root,path,maximum=65536):
 p=Path(path).absolute();r=Path(root).absolute()
 need(p.is_relative_to(r)and not any(x.is_symlink()for x in[p,*p.parents])and p.is_file()and p.stat().st_size<=maximum and p.stat().st_nlink==1,'ORIGINAL_FILE_SCOPE_BOUND')
 return p.read_bytes()
def ref(root,path,maximum=65536):
 raw=file(root,path,maximum);return {'path':str(Path(path).relative_to(root)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def read(root,reference,maximum=65536):
 need(type(reference)is dict and set(reference)=={'path','bytes','sha256'}and type(reference['path'])is str,'REF_SCHEMA')
 p=Path(reference['path']);need(not p.is_absolute()and '..'not in p.parts,'REF_RELATIVE')
 raw=file(root,Path(root)/p,maximum);need(len(raw)==reference['bytes']and hashlib.sha256(raw).hexdigest()==reference['sha256'],'REF_SHA')
 return raw

def begin(owner,case):
 from .fault_rc01 import selected_fault,airborne
 role,kind=selected_fault(owner.root.name)
 need(role['run']==case['context']['run']and not case.get('g3Expected'),'EXACT_ONCE_CURRENT_ROLE')
 need(case['phase']=='ROOT_AP_READY'and not case['admissionRevoked'],'ACTIVE_ADMISSION')
 now=time.monotonic_ns();airborne(case,now)
 case['g3Expected']={'kind':kind,'phase':'EXPECTED_FAULT_REQUESTED','startedHostNs':now,'authorityRestorable':False}
 owner.write('g3-expectation.json',{'format':'aeris-g3-source-held-expectation','version':1,'candidateSHA256':owner.digest,'context':case['context'],**case['g3Expected']})
 return case['g3Expected']

def request_retirement(owner,case):
 from .g3_retirement import read_request
 f=case['faultRC01'];need(f.get('dispatched')is True or f.get('dispatchingG3')is True,'ORIGINAL_FAULT_DISPATCH_REQUIRED')
 path=case['root']/'product/reports/g3-retirement-request.json'
 if case.get('g3RetirementRequest')is not None:
  request,h=read_request(path,case['config']);need(request==case['g3RetirementRequest'],'NO_CHANGED_OR_DUPLICATE_RETIREMENT');return request
 request={'format':'aeris-g3-context-retirement-request','version':1,'kind':f['kind'],**{k:case['context'][k]for k in('run','epoch','boot')},'candidateSHA256':owner.digest,'nonce':f['nonce'],'requestedHostNs':time.monotonic_ns(),'purpose':'REBOOT_AFTER_CAPTURE'if f['kind']=='AP_REBOOT'else'CLOSE_READONLY_CONTEXT'if f['kind']=='AP_OBSERVATION'else'CLOSE_INTERRUPTED_CONTEXT'}
 need(not path.exists(),'RETIREMENT_NO_RESEND');owner.budget.write('external_task',path,encoded(request));case['g3RetirementRequest']=request
 return request

def replay_transport(case):
 projection=json.loads(file(case['root'],case['root']/'raw/transport-state.json'))
 reader=CommittedTransportReader(case['root']/'raw/transport-journal',case['context'])
 while not reader.advance(projection):pass
 need(reader.witness.prefix=={'sequence':reader.seq,'sha256':reader.head}and reader.frames>0,'COMPLETE_CRC_TRANSPORT_PREFIX')
 need(not reader.forward_unknown and reader.forward_intent is None,'NO_AMBIGUOUS_NATIVE_SEND')
 return reader

def verify_reboot_effect(owner,case,request):
 from .foundation.ap_stage09 import verify_stage
 p=case['root']/'raw/ap-reboot-old-context-closed.json';raw=file(case['root'],p);q=json.loads(raw)
 need(q.get('format')=='aeris-betarc01-old-ap-reboot-fault-closure'and q.get('version')==1,'ACTUAL_OLD_AP_CLOSURE')
 r=q['request'];need(all(r[k]==case['context'][k]for k in('run','epoch','boot'))and r['nonce']==request['nonce']and r['action']=='REBOOT_OWNED_AP','REBOOT_EFFECT_ORIGINAL_REQUEST')
 need(q['replacementStartedInOldContext']is False and q['oldClockFrameOrAuthorityReused']is False and q['requiresSeparatelyAdmittedNewContext']is True,'OLD_CONTEXT_NOT_REPLACEMENT')
 stage=q['originalStage'];proof=verify_stage(case['root']/'raw/ap-stage',*map(case['context'].get,('run','epoch','boot')),terminal_sha256=stage['terminalSHA256'])
 launch=json.loads(file(case['root'],case['root']/'raw/ap-supervisor-launch.json'))
 need(launch['APPID']==q['oldAPPID']and launch['APSHA256']==case['config']['APSHA256']and q['oldAPExit']==stage['apExit']and stage['pipeEOF']is True and stage['byteSequenceComplete']is True,'ACTUAL_AP_PID_STAGE_EOF')
 need(q.get('g3RetirementAck')is not None,'BACKEND_DRAIN_BEFORE_AP_RETIREMENT')
 return {'originalClosure':ref(case['root'],p),'stage':proof,'oldAPPID':q['oldAPPID'],'oldAPExit':q['oldAPExit'],'replacementStarted':False}

def verify_fault_effect(owner,case,reader):
 request=json.loads(file(owner.root,owner.root/'reports/fault-original-request-rc01.json'))
 dispatch=json.loads(file(owner.root,owner.root/'reports/fault-dispatch-rc01.json'))
 need(request['kind']==case['g3Expected']['kind']and request['context']==case['context']and request['candidateSHA256']==owner.digest and dispatch=={**request,'dispatched':True,**({'forceStopCommandRef':case['faultRC01']['forceStopCommandRef']}if request['kind']=='NATIVE_RESTART'else{})},'ORIGINAL_REQUEST_DISPATCH_JOIN')
 verify_airborne_original(case,request)
 kind=request['kind']
 prefix=request['airborneOriginal']['committedPrefix']
 if kind=='LINK_LOSS':
  need(reader.cut_requested is not None and reader.cut_requested['nonce']==request['nonce']and reader.cut_accepted and reader.cut_closed_ref is not None,'ACTUAL_CUT_REQUEST_ACCEPTED_CLOSED')
  need(prefix['sequence']<reader.cut_request_ref['sequence'],'AIRBORNE_PREFIX_STRICTLY_BEFORE_CUT')
  effect={'cutRequested':reader.cut_request_ref,'cutAccepted':reader.cut_accepted_ref,'cutClosed':reader.cut_closed_ref}
 elif kind=='AP_REBOOT':effect=verify_reboot_effect(owner,case,request)
 else:
  from .status15_reader import command
  row,_,args,out=command(case['device'].store.root,case['faultRC01']['forceStopCommandRef'])
  need(args==['am','force-stop',owner.manifest['native']['package']]and out==b''and row['startedHostNs']>=request['requestHostNs'],'EXACT_NATIVE_FORCESTOP_ORIGINAL')
  need(reader.failure_closed_ref is not None or reader.cut_closed_ref is not None,'ACTUAL_NATIVE_PATH_FENCED')
  effect={'forceStopCommandRef':case['faultRC01']['forceStopCommandRef'],'nativeFence':reader.failure_closed_ref or reader.cut_closed_ref}
 return request,effect

def verify_fault_source(owner,case,scenario):
 need(scenario.get('status')=='PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED'and scenario.get('manualIntervention')is False,'EXPECTED_SCENARIO_ONLY')
 need(case['writer'].failure is None and case['writer'].observer_failure is None and case['writer'].inflight is None,'HEALTHY_WRITER_NO_FAILURE_WAIVER')
 source=case['productSourceSeal'];context=case['context'];short={k:context[k]for k in('run','epoch','boot','operator','generation')};closed=source['product'];product=case['root']/'product'
 need(source.get('format')=='aeris-betasim-product-source-seal'and source.get('authorityRestorable')is False and closed.get('closed')is True and closed.get('context')==short and closed.get('owner',{}).get('phase')=='CLOSED'and closed['owner'].get('owner')is None,'GENUINE_CLOSED_SOURCE_OWNER')
 wal,records,walhead=original_rows(product/'journal/workspace.jsonl','hash','previousHash','seq')
 reviews=[x['data']for x in records if x['kind']=='BETA_FLIGHT_REVIEW'and x['data'].get('run')==context['run']and x['data'].get('boot')==context['boot']]
 need(len(reviews)==1,'EXACT_CURRENT_INTERRUPTED_REVIEW');review=reviews[0]
 need(review.get('accepted')is False and review.get('authorityRestorable')is False and review.get('actualImages')==0,'INTERRUPTED_NOT_NOMINAL_OR_REAL_PHOTO')
 payload=[x['data']for x in records if x['kind']=='PAYLOAD_AUTHORITY_INVALIDATED'and x['data'].get('pre',{}).get('flightRun')==context['run']and x['data']['pre'].get('flightBoot')==context['boot']]
 need(any(x['pre'].get('leaseCount',0)>0 and x['post'].get('leaseCount')==0 and x['post'].get('leases')==[]and x.get('authorityRestored')is False for x in payload),'ORIGINAL_PRIOR_PAYLOAD_LEASE_REVOKED')
 def segments(receipt,pattern):
  items=receipt['segments'];need(1<=len(items)<=8,'CLOSED_SEGMENT_BOUND');paths=[]
  for item in items:
   need(item.get('closed')is True and re.fullmatch(pattern,item['file'])is not None,'EXACT_CLOSED_SOURCE_SEGMENT');p=product/item['file'];need(len(file(product,p,8*2**20))==item['storedBytes'],'SEGMENT_EXACT_BYTES');paths.append(p)
  raw,rows,head=original_rows(paths,'sha256','previous','n',zero='');need(receipt['head']==head and receipt['records']==len(rows),'SEGMENT_ORIGINAL_HEAD')
  return raw,rows,head
 flight,rows,head=segments(review['flightClose']['journal'],r'journal/flight-[a-f0-9-]{36}-s[0-9]{2}\.ajz01')
 need(rows[-1]['kind']=='LINK_CLOSE','ACTUAL_INTERRUPTED_LINK_CLOSE')
 failure=rows[-1]['data'].get('failure');kind=case['g3Expected']['kind']
 expected_failures={'ROOT_UNEXPECTED_EOF_NO_RECONNECT','ROOT_TCP:read ECONNRESET','ROOT_TCP:socket hang up','ROOT_HARD_HEARTBEAT_3000MS'}
 need(failure in expected_failures or kind=='NATIVE_RESTART'and failure is None,'EXPECTED_LINK_FAILURE_NOT_GUARD_OR_CORRUPTION')
 first=[x['data']for x in rows if x['kind']=='ROOT_WIRE_FIRST_FAILURE12']
 need((failure is None and not first)or(len(first)==1 and first[0]['reason']==failure),'EXACT_FIRST_LINK_FAILURE')
 need(len([x for x in rows if x['kind']=='ROOT_WIRE_SESSION'and x['data']['context']['context']==short])==1,'EXACT_ROOT_WIRE_SESSION')
 events,events_rows,eventhead=segments(closed['journal'],r'journal/product-events-[a-f0-9-]{36}-s[0-9]{2}\.ajz01')
 revokes=[x['data']for x in events_rows if x['kind']=='FLIGHT_REVOKE_RECORDED']
 need(revokes,'ORIGINAL_FLIGHT_REVOCATION_REQUIRED');last_revoke=revokes[-1]
 need(last_revoke.get('completed')is True and last_revoke.get('authorityRestorable')is False and last_revoke.get('kind')==('CLIENT_LOST'if kind=='NATIVE_RESTART'else'AP_CONTEXT_LOST')and last_revoke.get('cleanup')in('NO_OLD_CONTEXT_TX_ROOT_RECONCILIATION_REQUIRED','PRIVATE_PRIOR_INPUT_PAIR_THEN_HEARTBEAT_STOP')and last_revoke.get('error')is None,'ORIGINAL_FLIGHT_REVOCATION_COMPLETED')
 need(not any(x['kind']=='PRODUCT_ACTION_FAILED'or x['kind']=='FLIGHT_REVOKE_RECORDED'and(x['data'].get('kind')=='HOST_FAULT'or x['data'].get('error'))for x in events_rows),'CONCURRENT_GUARD_OR_SOURCE_FAILURE_NOT_EXPECTED')
 invalidations=[x for x in records if x['kind']=='PAYLOAD_AUTHORITY_INVALIDATED'and x['data'].get('pre',{}).get('flightRun')==context['run']and x['data']['pre'].get('flightBoot')==context['boot']]
 first_revoke=next(x for x in invalidations if x['data']['pre'].get('leaseCount',0)>0 and x['data']['post'].get('leaseCount')==0)
 need(all(x['data']['post'].get('leaseCount')==0 and x['data']['post'].get('leases')==[]for x in invalidations if x['seq']>=first_revoke['seq'])and not any(x['kind']=='PAYLOAD_LEASE_OBSERVED'and x['seq']>first_revoke['seq']for x in records),'NO_REGRANT_OR_LATER_PAYLOAD_AUTHORITY')
 ownername=closed['ownerJournal'];need(re.fullmatch(r'journal/product-owner-[a-f0-9]{16}\.jsonl',ownername)is not None,'OWNER_JOURNAL_PATH')
 ownraw,owners,_=original_rows(product/ownername,sequence_key='sequence');proof=owners[-1]['body']['proof']
 need(owners[-1]['kind']=='PROVIDER_CLOSED'and proof['context']==short and proof['authorityRevoked']is True and proof['providerClosed']is True and proof['durablyDrained']is True and proof['missionSHA256']==review['missionSHA256']==closed['owner']['missionSHA256'],'SOURCE_PROVIDER_CLOSE_CONTEXT')
 reader=replay_transport(case);request,effect=verify_fault_effect(owner,case,reader)
 return {'format':'aeris-g3-original-interrupted-source-proof','version':1,'status':'EXPECTED_INTERRUPTION_ORIGINALS_VERIFIED_NOT_NOMINAL','candidateSHA256':owner.digest,'context':context,'kind':request['kind'],'requestNonce':request['nonce'],'effect':effect,'workspaceSHA256':hashlib.sha256(wal).hexdigest(),'workspaceHead':walhead,'flightSHA256':hashlib.sha256(flight).hexdigest(),'flightHead':head,'productEventsSHA256':hashlib.sha256(events).hexdigest(),'ownerSHA256':hashlib.sha256(ownraw).hexdigest(),'missionSHA256':review['missionSHA256'],'transportPrefix':{'sequence':reader.seq,'sha256':reader.head},'authorityRevoked':True,'interruptedReviewPreserved':True,'normalMissionAccepted':False,'flightAcceptance':False,'authorityRestorable':False}

def retire_capture(owner,case):
 request_retirement(owner,case);end=time.monotonic_ns()+15_000_000_000
 while time.monotonic_ns()<end:
  owner.check()
  result_path=case['root']/'raw/backend-result.json'
  if result_path.exists():
   result=json.loads(file(case['root'],result_path,262144));ack=result.get('g3RetirementAck')
   need(result['status']=='HOST_CAPTURE_CLOSED_NOT_FLIGHT_ACCEPTANCE'and ack is not None and ack['request']==case['g3RetirementRequest'],'ORIGINAL_HEALTHY_RETIRED_BACKEND')
   return result
  time.sleep(.02)
 raise TimeoutError('G3_BACKEND_CAPTURE_RETIREMENT15S')

def complete(owner,case,scenario):
 need(case.get('g3Expected')is not None and not case.get('g3CloseAttempted'),'EXPLICIT_ONCE_EXPECTED_CLOSE');case['g3CloseAttempted']=True
 # The source companion seals its actual interrupted review/journals, not a
 # nominal product acceptance; it is then stopped before any simulator disposal.
 case['productSourceSeal']=case['managementCommand']('SEAL_PRODUCT')['data']['result']
 owner.write('g3-product-source-seal.json',case['productSourceSeal'])
 if case['g3Expected']['kind']=='NATIVE_RESTART':
  from .g3_native import capture_final_interrupted
  capture_final_interrupted(owner,case)
 else:
  from .g3_native_capture import capture_closed
  capture_closed(owner,case)
 capture=retire_capture(owner,case)
 boundary=case['writer'].begin_managed_close();need(boundary['commandAdmissionClosed']is True and boundary['originalDataFrameDrained']is True,'ORIGINAL_WRITER200MS')
 case['admissionRevoked']=True;case['phase']='EXPECTED_INTERRUPTION_CLOSING';case['normalDrainBoundary']=boundary;case['g3DrainScenario']=scenario;case['g3DrainCapture']=capture;native_close=case['native'].close();owner.budget.begin_normal_drain(owner)
 job=case['companion'];need(job is not None,'SOURCE_COMPANION')
 physical=stop_owned(OwnedChild('product',job.process,list(job.process.args),job.started,'',''),deadline_ns=time.monotonic_ns()+25_000_000_000,mock=owner.budget.mock);job.wait(time.monotonic_ns()+5_000_000_000)
 disposal=dispose_resources(case['resources'],primary_failure='EXPECTED_'+case['g3Expected']['kind'],admission_revoked=True,deadline_ns=time.monotonic_ns()+30_000_000_000)
 need(disposal['status']=='SIMULATOR_PHYSICALLY_DISPOSED_MISSION_FAILED'and disposal['errors']==[]and disposal['sourceManagedDrainAccepted']is False,'FULL_OWNED_DISPOSAL_NO_FAKE_GROUND')
 owner.close_interval();writer=case['writer'].close();require_normal_writer_close(case['writer'],writer);monitor=case['monitor'].close();need(monitor.get('durablyDrained')is True,'NORMAL_MONITOR_DRAIN')
 ledger=owner.budget.snapshot();need(not ledger['failed']and not ledger['inFlight'],'HEALTHY_LEDGER_NO_PENDING_WRITE')
 case['monitorClosed']=True;case['closed']=True;case['phase']='EXPECTED_INTERRUPTION_MANAGED_CLOSED'
 result={'format':'aeris-g3-managed-interruption-closure','version':1,'status':'EXPECTED_INTERRUPTION_MANAGED_CLOSED_NOT_MISSION_PASS','candidateSHA256':owner.digest,'context':case['context'],'caseRoot':str(case['root'].relative_to(owner.root)),'plannedSeconds':case['plannedSeconds'],'configRef':ref(case['root'],case['root']/'raw/run-config.json'),'sourceSealRef':ref(owner.root,owner.root/'reports/g3-product-source-seal.json'),'sourceVerificationPendingUntilSDKExit0':True,'nativeProofPendingUntilSDKExit0':True,'physicalCompanion':physical,'simulatorDisposal':disposal,'writer':writer,'nativeObserver':native_close,'monitor':monitor,'backendCaptureRef':ref(case['root'],case['root']/'raw/backend-result.json',262144),'normalMissionAccepted':False,'APGroundProven':False,'authorityRestorable':False,'flightAcceptance':False}
 owner.write('g3-interruption-capture-closure.json',result)
 case['g3PendingClosure']=result;case['g3Scenario']=scenario
 case['g3Expected'].update(phase='MANAGED_CLOSED_AWAITING_SDK_AND_COLD_REPLAY')
 return result

def terminal(owner,closure):
 need(owner.closed and owner.guardian_close_result.get('normalSDKAndGuardianExitZero')is True and owner.guardian_close_result.get('exceptional')is False,'SDK_EXIT0_NOT_EXCEPTIONAL')
 ledger=owner.budget.snapshot();need(not ledger['failed']and not ledger['inFlight']and not ledger['leaseActors'],'ALL_OWNER_LEASES_CLOSED_AFTER_SDK')
 cold=finish_cold(owner,closure)
 value={'format':'aeris-g3-owner-terminal','version':1,'status':'EXPECTED_INTERRUPTION_CLOSED_AWAITING_ROOT_ACCEPTANCE','candidateSHA256':owner.digest,'primaryFailure':None,'expectedInterruption':True,'normalMissionAccepted':False,'normalCompletedClosureClaimed':False,'allActorsClosed':True,'authorityRevoked':True,'authorityRestored':False,'interruptedReviewPreserved':True,'closureRef':ref(owner.root,owner.root/'reports/g3-interruption-closure.json'),'flightAcceptance':False}
 owner.write('owner-terminal.json',value,closing=True)
 return value

def verify_retired_child(owner,case,name):
 """Live expected-exit gate only; cold full replay still required to accept.

This neither hides a child error nor turns a process exit into ground proof.
 It accepts only the once source-bound retirement request and normal capture ACK.
 """
 from .g3_retirement import read_request,acknowledgement
 request,h=read_request(case['root']/'product/reports/g3-retirement-request.json',case['config'])
 need(request==case['g3RetirementRequest']and name in('ap','backend'),'EXPLICIT_RETIRED_CHILD')
 result=json.loads(file(case['root'],case['root']/'raw/backend-result.json',262144));a=result['g3RetirementAck']
 expected=acknowledgement(request,h,a['observedHostNs'],a['finishedHostNs'],frames=a['completedFrames'],pending=a['pendingUnadmitted'],clock_anchor=a['clockAnchor'],journal_anchor=a['journalAnchor'],clock_publication=a['clockPublication'])
 need(a==expected and result['status']=='HOST_CAPTURE_CLOSED_NOT_FLIGHT_ACCEPTANCE'and result['frames']==a['completedFrames']and result['clockCommitAnchor']==a['clockAnchor'],'RETIRED_CHILD_NOT_GUARD_FAILURE')
 child=case['resources'].children[name];need(type(child.process.poll())is int,'ACTUAL_RETIRED_POPEN')
 case['resources'].outputs[name].check()
 if name=='backend':need(child.process.poll()==0,'BACKEND_CAPTURE_EXIT0')
 else:
  # The complete stage/clock journal is independently read after physical close.
  # Here require the actual supervisor's own matching run/boot/PID receipt.
  launch=json.loads(file(case['root'],case['root']/'raw/ap-supervisor-launch.json'))
  need(launch['supervisorPID']>0 and all(launch[k]==case['context'][k]for k in('run','epoch','boot'))and launch['APSHA256']==case['config']['APSHA256'],'RETIRED_AP_OWNED_CONTEXT')
  stage=json.loads(file(case['root'],case['root']/'raw/ap-stage/terminal.json'))
  need(all(stage[k]==case['context'][k]for k in('run','epoch','boot'))and stage['pipeEOF']is True and stage['byteSequenceComplete']is True,'RETIRED_AP_ORIGINAL_STAGE_EOF')
 return True

def verify_airborne_original(case,request):
 a=request['airborneOriginal'];prefix=a['committedPrefix']
 need(type(prefix)is dict and set(prefix)=={'sequence','sha256'}and type(prefix['sequence'])is int and prefix['sequence']>=0,'AIRBORNE_PREFIX_SHAPE')
 projection={'run':case['context']['run'],'epoch':case['context']['epoch'],'boot':case['context']['boot'],'rawPrefixMeaning':'APPEND_EVENT_RETURNED_AFTER_ORIGINAL_FSYNC','rawJournalCommittedSequence':prefix['sequence'],'rawJournalCommittedHead':prefix['sha256']}
 r=CommittedTransportReader(case['root']/'raw/transport-journal',case['context'])
 while not r.advance(projection):pass
 need(r.cut_request_ref is None and r.eof_ref is None and r.failure_closed_ref is None and r.cut_closed_ref is None,'AIRBORNE_PREFIX_BEFORE_ANY_FAULT_EFFECT')
 need(r.witness.h==a['heartbeat']and r.witness.p==a['position']and r.witness.h['armed']is True and r.witness.p['relativeAltitudeMm']>=3000,'ACTUAL_CRC_AIRBORNE_SOURCE')
 need(all(0<=request['requestHostNs']-q['hostNs']<=1_500_000_000 for q in(r.witness.h,r.witness.p)),'AIRBORNE_OLD_CONTEXT_FRESH1_5S')
 return prefix

def record_cold_failure(owner,error):
 """No actor restart/disposal or normal SDK receipt rewrite after cold failure."""
 need(owner.closed and owner.case is not None and owner.case.get('closed')is True and owner.guardian_close_result.get('normalSDKAndGuardianExitZero')is True and owner.guardian_close_result.get('exceptional')is False,'COLD_FAILURE_ALREADY_PHYSICALLY_CLOSED')
 owner.budget.poison(error)
 owner.budget.failure(error,detail={'G3ColdFailure':True,'normalSDKReceiptRetained':True,'escrowAdvanceAuthorized':False})
 owner.case['g3ColdFailed']=True
 # The existing metadata-budget failure journal owns the closing reserve;
 # no new report domain or success terminal is created after a failed replay.

def finish_cold(owner,pending):
 """Expensive original replay only after every actor and normal SDK exit0.

 No source/frame decode or TAR scan belongs on the live input/monitor path.
 The resulting original-byte digest is bound to this owner, not reusable credit.
 """
 case=owner.case
 need(owner.closed and owner.guardian_close_result.get('normalSDKAndGuardianExitZero')is True and owner.guardian_close_result.get('exceptional')is False,'COLD_AFTER_NORMAL_SDK_EXIT0')
 need(not case.get('g3ColdAttempted'),'ONE_COLD_REPLAY_NO_RETRY');case['g3ColdAttempted']=True
 need(all(type(c.process.poll())is int for c in case['resources'].children.values()),'COLD_NO_LIVE_CASE_ACTOR')
 source=verify_fault_source(owner,case,case['g3Scenario']);raw=verify_complete_capture(owner,case)
 if case['g3Expected']['kind']=='NATIVE_RESTART':
  from .g3_native import finish_captured_interrupted
  native=finish_captured_interrupted(owner,case)
  need(native.get('completeG3NativeClosure')is True and native.get('unknownHasPendingIntent')is False,'COMPLETE_NATIVE_LOSS_AND_CURRENT_CLOSED')
 else:
  from .g3_native_capture import finish_closed
  native=finish_closed(owner,case)
 need(native['status']=='INTERRUPTED_NATIVE_ORIGINALS_VERIFIED_NOT_NORMAL_CLOSE'and native['authorityRestorable']is False and native['archiveAuthorized']is False,'COLD_NATIVE_ORIGINALS')
 case['g3NativeProof']=native;owner.write('g3-native-closure-proof.json',native)
 result={**pending,'nativeProofRef':ref(owner.root,owner.root/'reports/g3-native-closure-proof.json'),'nativeProofPendingUntilSDKExit0':False,'sourceProof':source,'rawProof':raw,'sourceVerificationPendingUntilSDKExit0':False}
 owner.write('g3-interruption-closure.json',result)
 checkpoint={**case['storageAnchorRC02'],'registryHead':native['registryHead'],'nativeTARSHA256':native['nativeExport']['sha256'],'unknownGenerations':native['unknownGenerations'],'g3NativeOriginalCheckpoint':case['storageAnchorRC02'],'g3NativeProofRef':native.get('nativeProofRef'),'g3NativeCaptureRef':native.get('captureRef'),'g3InterruptionClosureRef':ref(owner.root,owner.root/'reports/g3-interruption-closure.json'),'authorityRestorable':False}
 owner.write('native-storage-anchor-rc02.json',checkpoint)
 case['g3ColdVerified']={'closureRef':ref(owner.root,owner.root/'reports/g3-interruption-closure.json'),'sourceProof':source,'rawProof':raw}
 case['g3Expected']['phase']='COLD_ORIGINALS_VERIFIED_AWAITING_ESCROW'
 return result

def verify_terminal(owner,doc):
 """Commit guard uses the just-produced cold seal after SDK exit0.

 Replay is not repeated on the finalizer stack. No actor is allowed to survive
 between cold verification and the existing final ledger fence.
 """
 need(doc.get('format')=='aeris-g3-owner-terminal'and doc.get('expectedInterruption')is True and doc.get('normalMissionAccepted')is False and doc.get('normalCompletedClosureClaimed')is False and doc.get('allActorsClosed')is True and doc.get('authorityRestored')is False,'EXPECTED_TERMINAL_SCHEMA')
 need(owner.closed and owner.guardian_close_result.get('normalSDKAndGuardianExitZero')is True,'COLD_TERMINAL_SDK_EXIT0')
 case=owner.case;verified=case.get('g3ColdVerified');need(verified is not None and doc['closureRef']==verified['closureRef'],'SAME_OWNER_COLD_REPLAY_SEAL')
 saved=json.loads(read(owner.root,doc['closureRef']))
 need(saved['candidateSHA256']==owner.digest and saved['context']==case['context']and saved['sourceProof']==verified['sourceProof']and saved['rawProof']==verified['rawProof']and saved['normalMissionAccepted']is False and saved['APGroundProven']is False and saved['sourceVerificationPendingUntilSDKExit0']is False,'COLD_TERMINAL_EXACT_SEAL')
 need(json.loads(read(owner.root,saved['nativeProofRef']))==case['g3NativeProof'],'COLD_NATIVE_PROOF_UNCHANGED')
 need(saved['writer']['failure']is None and saved['writer']['observerFailure']is None and saved['writer']['allRoleThreadsStopped']is True and saved['monitor']['durablyDrained']is True and saved['simulatorDisposal']['errors']==[],'NORMAL_LOCAL_CLOSURE_NOT_FAILURE')
 need(all(type(child.process.poll())is int for child in case['resources'].children.values()),'NO_LIVE_SIMULATOR_CHILD')
 state=owner.budget.snapshot();need(not state['failed']and not state['inFlight']and not state['leaseActors'],'NO_FAILED_LEDGER_OR_LIVE_LEASE')
 return {'expectedInterruption':True,'normalMissionAccepted':False,'sourceReplayVerified':True,'authorityRestorable':False}


def verify_complete_capture(owner,case):
 from .audit.verify_capture import verify_capture
 from .g3_clock import verify_publication_original
 raw=case['root']/'raw';result=json.loads(file(case['root'],raw/'backend-result.json',262144));terminal=file(case['root'],raw/'ap-stage/terminal.json',8192)
 need(result['status']=='HOST_CAPTURE_CLOSED_NOT_FLIGHT_ACCEPTANCE'and all(result[k]==case['context'][k]for k in('run','epoch','boot')),'COLD_NORMAL_BACKEND_CAPTURE')
 supervisor=json.loads(file(case['root'],raw/'ap-supervisor-result.json',32768));stage=json.loads(terminal)
 need(all(supervisor[k]==case['context'][k]for k in('run','epoch','boot'))and supervisor['error']is None and supervisor['parentDrainFinished']is True and supervisor['EOF']is True and supervisor['APExit']==stage['apExit']and supervisor['terminal']['terminalSHA256']==hashlib.sha256(terminal).hexdigest()and supervisor['clockCaptureCloseError']is None,'COLD_AP_SUPERVISOR_ORIGINAL_DRAIN_NO_ERROR')
 need(type(supervisor['clockProbePID'])is int and supervisor['clockProbePID']>0 and type(supervisor['clockProbeExitObservedGuestNs'])is int and supervisor['clockProbeExitObservedGuestNs']>0,'COLD_CLOCK_PROBE_ACTUAL_PROCESS')
 if supervisor['clockProbeOwnedStopRequested']is True:
  need(supervisor['clockProbeAliveBeforeStop']is True and type(supervisor['clockProbeStopRequestedGuestNs'])is int and 0<supervisor['clockProbeStopRequestedGuestNs']<=supervisor['clockProbeExitObservedGuestNs']and supervisor['clockProbeExit']in(0,-signal.SIGTERM),'COLD_CLOCK_PROBE_SOURCE_OWNED_TERMINATION')
 else:need(supervisor['clockProbeOwnedStopRequested']is False and supervisor['clockProbeAliveBeforeStop']is False and supervisor['clockProbeStopRequestedGuestNs']is None and supervisor['clockProbeExit']==0,'COLD_CLOCK_PROBE_UNOWNED_NONZERO_EXIT')
 console=supervisor['clockProbeConsole'];console_raw=file(case['root'],raw/'clock-probe-console.txt',131072)
 need(console['path']in(str(raw/'clock-probe-console.txt'),'/evidence/clock-probe-console.txt')and console['bytes']==len(console_raw)and console['maximumBytes']==131072 and console['eof']is True and console['captureComplete']is True and console['failure']is None and console['originalRawDomain']is True,'COLD_CLOCK_PROBE_ORIGINAL_CONSOLE_DRAIN')
 proof=verify_capture(raw,*map(case['context'].get,('run','epoch','boot')),expected_host_anchor=result['commitAnchor'],expected_stage_anchor=hashlib.sha256(terminal).hexdigest(),expected_clock_anchor=result['clockCommitAnchor'],source_amendment=case['config']['externalRecordingPolicy']['amendmentSHA256'],maximum_seconds=case['plannedSeconds'])
 need(proof['status']=='EXACT_ADMITTED_FRAME_AND_ORIGINAL_MODEL_BYTES_PASS'and proof['frames']==result['frames']==proof['APCoveredFrames'],'ALL_ADMITTED_FRAMES_NO_DROP')
 from .g3_retirement import read_request,acknowledgement
 request,request_sha=read_request(case['root']/'product/reports/g3-retirement-request.json',case['config'])
 ack=result['g3RetirementAck'];expected=acknowledgement(request,request_sha,ack['observedHostNs'],ack['finishedHostNs'],frames=result['frames'],pending=json.loads(file(case['root'],raw/'pending-servo.json')),clock_anchor=result['clockCommitAnchor'],journal_anchor=result['commitAnchor'],clock_publication=ack['clockPublication'])
 need(ack==expected and request==case['g3RetirementRequest'],'COLD_RETIREMENT_REQUEST_ACK_ANCHORS_PENDING_FRAMES')
 clock=verify_publication_original(raw,case['context'],ack['clockPublication'],expected_anchor=result['clockCommitAnchor'],source_amendment=case['config']['externalRecordingPolicy']['amendmentSHA256'],maximum_seconds=case['plannedSeconds'],observed_host_ns=ack['observedHostNs'])
 return {'capture':proof,'retirementClock':clock,'backendOriginalRef':ref(case['root'],raw/'backend-result.json',262144),'APStageTerminalRef':ref(case['root'],raw/'ap-stage/terminal.json',8192),'APSupervisorOriginalRef':ref(case['root'],raw/'ap-supervisor-result.json',32768),'clockProbeOriginalRef':ref(case['root'],raw/'clock-probe-console.txt',131072),'flightAcceptance':False}

def normal_drain_interruption(owner):
 """Fence productive ingress from original fault evidence, not journal health.
 The native private journal remains unqualified until finish_cold after SDK0.
 """
 from .release_plan_h13 import role_for_slot
 from .product_writer import ProductWriter
 name,role=role_for_slot(owner.root.name);c=owner.case
 kinds={'link-loss':'LINK_LOSS','ap-reboot':'AP_REBOOT','native-restart':'NATIVE_RESTART'}
 need(role['driver']=='owner'and role['kind']in kinds and c.get('g3Expected',{}).get('kind')==kinds[role['kind']],'DRAIN_EXPECTED_HELD_G3_ROLE')
 need(c.get('g3CloseAttempted')is True and c.get('admissionRevoked')is True and c.get('phase')=='EXPECTED_INTERRUPTION_CLOSING','DRAIN_EXPECTED_ORIGINAL_CLOSE_PHASE')
 w=c['writer'];boundary=c.get('normalDrainBoundary')
 need(type(w)is ProductWriter and w.budget is owner.budget and w.managed_closing is True and w.ending is True and w.inflight is None and w.active_data_frame is None and w.failure is None and w.observer_failure is None and type(boundary)is dict and boundary.get('commandAdmissionClosed')is True and boundary.get('originalDataFrameDrained')is True and boundary.get('inflight')is None,'DRAIN_EXPECTED_ORIGINAL_WRITER_BOUNDARY')
 # No complete transport/native-journal/private-TAR replay is moved here.
 # This is an ingress fence; finish_cold still owns all acceptance afterward.
 from .telemetry import CommittedTransportReader
 from .g3_retirement import read_request
 from .resources import OwnedResources,OwnedChild
 from .diagnostic_job import DiagnosticJob
 reader=c['reader']
 need(type(reader)is CommittedTransportReader and reader.root==c['root']/'raw/transport-journal'and reader.context==c['context']and reader.frames>0 and reader.forward_unknown is False and reader.forward_intent is None and not reader.forward_pending['toAP']and not reader.forward_pending['toNative'],'DRAIN_EXPECTED_ORIGINAL_TRANSPORT_FENCE')
 kind=c['g3Expected']['kind']
 need((reader.cut_closed_ref is not None and reader.cut_accepted is True)if kind=='LINK_LOSS'else(reader.failure_closed_ref is not None or reader.cut_closed_ref is not None or kind=='AP_REBOOT'),'DRAIN_EXPECTED_NATIVE_PATH_CLOSED')
 request,request_sha=read_request(c['root']/'product/reports/g3-retirement-request.json',c['config'])
 need(request==c.get('g3RetirementRequest')and request['candidateSHA256']==owner.digest and request['kind']==kind and all(request[k]==c['context'][k]for k in('run','epoch','boot')),'DRAIN_EXPECTED_ORIGINAL_RETIREMENT_REQUEST')
 need(type(c['resources'])is OwnedResources and type(c['companion'])is DiagnosticJob and c['companion'].process is not None and c['companion'].process.poll()is None,'DRAIN_EXPECTED_OWNED_PRODUCER_OBJECTS')
 capture=json.loads(file(c['root'],c['root']/'raw/backend-result.json',262144))
 need(capture==c.get('g3DrainCapture')and capture.get('status')=='HOST_CAPTURE_CLOSED_NOT_FLIGHT_ACCEPTANCE'and capture.get('g3RetirementAck',{}).get('request')==request,'DRAIN_EXPECTED_ORIGINAL_CAPTURE_CLOSED')
 seal=c['productSourceSeal'];closed=seal.get('product',{});short={k:c['context'][k]for k in('run','epoch','boot','operator','generation')}
 need(seal.get('format')=='aeris-betasim-product-source-seal'and seal.get('authorityRestorable')is False and closed.get('closed')is True and closed.get('context')==short and closed.get('owner',{}).get('phase')=='CLOSED'and closed['owner'].get('owner')is None,'DRAIN_EXPECTED_PRODUCT_SOURCE_SEALED')
 return {'productiveIngressRevoked':True,'originalFaultPathFenced':True,'privateJournalHealthClaimed':False,'privateJournalVerificationDeferredUntilAfterSDKExit0':True,'normalMissionAccepted':False,'flightAcceptance':False,'authorityRestored':False}
