"""Joined G3 synthetic original-format replay. No live actors or priming credit."""
from pathlib import Path
from types import SimpleNamespace
import copy,hashlib,json,os,sys,tempfile,time,unittest,shutil,ast
from unittest.mock import patch
from contextlib import nullcontext
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
from aeris_runtime import g3_lifecycle as life,g3_retirement as retirement,g3_native as native
from aeris_runtime.metadata_budget import encoded
from aeris_runtime.resources import OwnedChild
from aeris_runtime.application09 import COLD_ABSENCE_SCRIPT
from aeris_runtime import g3_reboot as reboot
from aeris_runtime.product_runtime import WorkbenchRuntime
from aeris_runtime.integrated_release import roles,config
from aeris_runtime.metadata_budget import MetadataBudget
from aeris_runtime import metadata_campaign as campaign
from aeris_runtime.metadata_campaign import Escrow
from aeris_runtime.telemetry import CommittedTransportReader
from planning.betasimrc02.g3live import fixtures as fixture
from planning.betasimrc02.g3live.native.fixtures import make_native_capture,new_closed_generation,MockNativeLossTransport,FileBudget

class Budget(FileBudget):
 def __init__(self):self.failed=False;self.errors=[];self.used=0;self.leases={}
 def snapshot(self):return {'failed':self.failed,'inFlight':False,'leaseActors':self.leases}
 def operation(self,*args,**kw):return nullcontext()
 def append_json(self,owner,path,value,maximum=8192):return self.write(owner,path,encoded(value),append=True)
 def poison(self,error):self.failed=True
 def failure(self,error,**kw):self.failed=True;self.errors.append(str(error))
 def write(self,*a,**kw):
  self.used+=len(a[2])
  if self.used>100*2**20:raise ValueError('METADATA100M')
  return super().write(*a,**kw)
class Process:
 def __init__(self,pid,exit=None):self.pid=pid;self.args=['mock-owned',str(pid)];self.exit=exit
 def poll(self):return self.exit
 def terminate(self):self.exit=0
 def kill(self):self.exit=-9
 def wait(self,timeout=None):return self.exit
class Output:
 def __init__(self):self.released=False;self.thread=SimpleNamespace(is_alive=lambda:False)
 def close(self):self.released=True;return {'durablyDrained':True,'mockIO':True}
 def check(self):return None
class Writer:
 failure=observer_failure=inflight=None
 def begin_managed_close(self):return {'commandAdmissionClosed':True,'originalDataFrameDrained':True}
 def close(self):return {'closed':True,'failure':self.failure,'observerFailure':self.observer_failure,'allRoleThreadsStopped':True,'threadStopped':True}

class JoinedG3(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(prefix='codex-tmp-g3-joined-20261107-',dir=HERE);self.addCleanup(self.t.cleanup);self.base=Path(self.t.name)
 def setup(self,kind='LINK_LOSS',*,recover=True,used=False,pending=False):
  selected=roles()['ap-observation'if kind=='AP_OBSERVATION'else kind.lower().replace('_','-')]
  owner=SimpleNamespace(root=(self.base/'evidence/betarc01'/selected['slot'])if getattr(self,'campaign_namespace',False)else self.base/('m2608'if kind=='AP_OBSERVATION'else kind.lower()),repo=ROOT,digest='a'*64,manifest={'native':{'APK_SHA256':'b'*64,'sourceSHA256':'c'*64,'package':'vn.rtr.aeris.betasim09'},'simulationOnly':True},budget=Budget(),closed=False)
  owner.root.mkdir(parents=True)
  def write(name,value,**kw):
   raw=encoded(value)
   if len(raw)>32768:raise ValueError('REPORT_SOURCE_BOUND32KiB:'+name)
   return owner.budget.write('external_task',owner.root/'reports'/name,raw)
  owner.write=write;owner.check=lambda:None;owner.close_interval=lambda:None
  c={'root':owner.root/'sessions/current','context':{'run':selected['run']if getattr(self,'campaign_namespace',False)or kind=='AP_OBSERVATION'else'beta-rc01-'+kind.lower().replace('_','-'),'epoch':'d'*32,'boot':'8'*32 if kind=='AP_OBSERVATION'else'e'*32,'operator':'ROOT-LAB','generation':'f'*32,'profileId':'WORKBENCH_SIM_V1'},'device':SimpleNamespace(APPLICATION_PACKAGE=owner.manifest['native']['package']),'g3Expected':{'kind':kind,'phase':'EXPECTED_FAULT_REQUESTED'},'writer':Writer(),'admissionRevoked':False,'plannedSeconds':180}
  owner.case=c;f=make_native_capture(owner,c,recover=recover,used=used,pending=pending);c['g3NativeTransport']=MockNativeLossTransport(f)
  q,airborne=fixture.raw(c,kind);c['config']={**q['config'],'APSHA256':'f'*64};(c['root']/'raw/run-config.json').write_bytes(encoded(c['config']));c['faultRC01']={'kind':kind,'nonce':'7'*32,'dispatched':True}
  request={'kind':kind,'nonce':'7'*32,'candidateSHA256':owner.digest,'context':c['context'],'requestHostNs':100,'airborneOriginal':airborne}
  dispatch={**request,'dispatched':True}
  if kind=='NATIVE_RESTART':
   stop=f.command(['shell','am','force-stop',f.native['package']],b'',start=100,end=110)
   c['faultRC01']['forceStopCommandRef']=stop;dispatch['forceStopCommandRef']=stop
  write('fault-original-request-rc01.json',request);write('fault-dispatch-rc01.json',dispatch)
  source,review=fixture.product(c,kind=kind);c['productSourceSeal']=source;c['managementCommand']=lambda action:{'data':{'result':source}}
  retire={'format':'aeris-g3-context-retirement-request','version':1,'kind':kind,**{k:c['context'][k]for k in('run','epoch','boot')},'candidateSHA256':owner.digest,'nonce':'7'*32,'requestedHostNs':10_009_000_000,'purpose':'REBOOT_AFTER_CAPTURE'if kind=='AP_REBOOT'else'CLOSE_READONLY_CONTEXT'if kind=='AP_OBSERVATION'else'CLOSE_INTERRUPTED_CONTEXT'}
  c['g3RetirementRequest']=retire;rp=c['root']/'product/reports/g3-retirement-request.json';rp.parent.mkdir(parents=True,exist_ok=True);rp.write_bytes(encoded(retire))
  ack=retirement.acknowledgement(retire,fixture.sha(encoded(retire)),10_010_000_000,10_011_000_000,frames=q['frames'],pending=q['pending'],clock_anchor=q['clockAnchor'],journal_anchor=q['mainAnchor'],clock_publication=q['publication'])
  result={**q['context'],'status':'HOST_CAPTURE_CLOSED_NOT_FLIGHT_ACCEPTANCE','frames':q['frames'],'commitAnchor':q['mainAnchor'],'clockCommitAnchor':q['clockAnchor'],'pendingUnadmittedRetained':True,'g3RetirementAck':ack}
  (c['root']/'raw/backend-result.json').write_bytes(encoded(result));(c['root']/'raw/ap-supervisor-launch.json').write_bytes(encoded({**q['context'],'APPID':321,'supervisorPID':320,'APSHA256':'f'*64}))
  (c['root']/'raw/clock-probe-console.txt').write_bytes(b'')
  footer={**q['context'],'error':None,'parentDrainFinished':True,'EOF':True,'APExit':0,'terminal':q['stage'],'clockCaptureCloseError':None,'clockProbePID':777,'clockProbeAliveBeforeStop':False,'clockProbeOwnedStopRequested':False,'clockProbeStopRequestedGuestNs':None,'clockProbeExitObservedGuestNs':1_020_000_000,'clockProbeExit':0,'clockProbeConsole':{'path':str(c['root']/'raw/clock-probe-console.txt'),'bytes':0,'maximumBytes':131072,'eof':True,'captureComplete':True,'failure':None,'originalRawDomain':True}}
  (c['root']/'raw/ap-supervisor-result.json').write_bytes(encoded(footer))
  if kind=='AP_REBOOT':
   close={'format':'aeris-betarc01-old-ap-reboot-fault-closure','version':1,'request':{**q['context'],'nonce':'7'*32,'action':'REBOOT_OWNED_AP'},'replacementStartedInOldContext':False,'oldClockFrameOrAuthorityReused':False,'requiresSeparatelyAdmittedNewContext':True,'originalStage':q['stage'],'oldAPPID':321,'oldAPExit':0,'g3RetirementAck':ack}
   (c['root']/'raw/ap-reboot-old-context-closed.json').write_bytes(encoded(close))
  if kind=='NATIVE_RESTART':native.capture_lost_producer(owner,c);native.require_lost_capture_boundary(owner,c)
  current=new_closed_generation(f)
  c['native']=SimpleNamespace(probe_generation=2,latest=current.snapshot,last_ref=current.observation,archived_lifecycles=[{'snapshot':f.snapshot}],closed_snapshot=current.snapshot,status=lambda **kw:current.snapshot,export_closed=lambda *a,**kw:{'export':current.export},close=lambda:{'closed':True,'mockIO':True})
  def command(args,**kw):c['device'].last_command_ref=f.command(args,b'',start=200,end=201);return b''
  c['device']._check_budget_actor=lambda:None;c['device'].budget=owner.budget;c['device']._export_private=lambda *a,**kw:current.export
  c['device'].command=command;c['device']._cold_absence=lambda deadline:f.command(['shell','sh','-c',COLD_ABSENCE_SCRIPT],b'ABSENT\n',start=210,end=211);c['device'].export17=lambda *a,**kw:current.export
  resources=SimpleNamespace(manifest={'simulationOnly':True},budget=owner.budget,closure=None,_completed_closure=None,children={},outputs={},scene_pipe=None)
  for n,pid in [('ap',501),('backend',502)]:
   p=Process(pid,0);resources.children[n]=OwnedChild(n,p,p.args,time.monotonic_ns()-1000,'','');resources.outputs[n]=Output()
  c['resources']=resources;proc=Process(503);c['companion']=SimpleNamespace(process=proc,started=time.monotonic_ns()-1000,wait=lambda deadline:0);c['monitor']=SimpleNamespace(close=lambda:{'durablyDrained':True,'mockIO':True})
  return owner,c,f,q
 def assert_closed(self,kind,**kw):
  owner,c,f,q=self.setup(kind,**kw);result=life.complete(owner,c,{'status':'PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED','manualIntervention':False})
  self.assertFalse(result['normalMissionAccepted']);self.assertFalse(result['APGroundProven']);self.assertFalse(owner.budget.failed);self.assertTrue(c['closed']);self.assertTrue(result['sourceVerificationPendingUntilSDKExit0'])
  owner.closed=True;owner.guardian_close_result={'normalSDKAndGuardianExitZero':True,'exceptional':False}
  doc=life.terminal(owner,result);self.assertEqual(owner.case['g3ColdVerified']['rawProof']['capture']['frames'],1);proof=life.verify_terminal(owner,doc);self.assertTrue(proof['sourceReplayVerified']);self.assertFalse(proof['normalMissionAccepted'])
  return owner,c,result
 def observer(self):
  o,c,f,q=self.setup('AP_OBSERVATION');shutil.rmtree(c['root']/'raw/transport-journal');(c['root']/'raw/transport-state.json').unlink()
  _,projection=fixture.transport.fixture(c['root'],context=c['context'])
  r=CommittedTransportReader(c['root']/'raw/transport-journal',c['context']);r.advance(projection)
  prior={'context':{**c['context'],'run':'prior-ap','boot':'9'*32}}
  c['g3ReadOnlyPrior']=prior;c['g3ReadOnlyCheckpoint']=f.checkpoint;c['readOnlyBootProbeRC01']=True;c['config']['readOnlyBootProbeRC01']={'source':'TEST_SCHEMA_ONLY'}
  c['config']['g3ControlRelativeRoot']='evidence/betarc01/m2608/sessions/'+c['context']['run']+'/product/reports'
  c['companion']=None;c['native'].latest=None;c['writer'].server=None;c['writer'].thread=None
  launch=json.loads((c['root']/'raw/ap-supervisor-launch.json').read_bytes());c['launcher']=SimpleNamespace(receipt={'AP':launch})
  obs={'format':'aeris-betarc01-readonly-new-ap-observation','version':1,'candidateSHA256':o.digest,'oldContext':prior['context'],'newContext':c['context'],'observationHostNs':10_009_000_000,'originalCRCHeartbeat':r.witness.h,'originalCRCGlobalPositionWithBootMs':r.witness.p,'observedActualAPBootMs':r.witness.p['bootMs'],'committedTransportPrefix':r.witness.prefix,'actualAPLaunch':c['launcher'].receipt}
  o.events=0
  with patch('aeris_runtime.product_runtime.time.monotonic_ns',return_value=10_010_000_000):
   WorkbenchRuntime.event(o,'G3_READONLY_CRC_OBSERVED',{'observationSHA256':fixture.sha(encoded(obs)),'observationHostNs':obs['observationHostNs']})
  o.write('read-only-new-ap-observation.json',obs)
  return o,c,obs
 def test_joined_readonly_new_ap_observation_after_sdk(self):
  o,c,obs=self.observer();closure=reboot.close(o,obs)
  self.assertTrue(closure['coldVerificationPendingUntilSDKExit0']);self.assertNotIn('g3ReadOnlyColdVerified',c)
  o.closed=True;o.guardian_close_result={'normalSDKAndGuardianExitZero':True,'exceptional':False}
  doc=reboot.terminal(o,closure);self.assertTrue(reboot.verify_terminal(o,doc)['sourceReplayVerified']);self.assertIsNone(c['companion']);self.assertIsNone(c['native'].latest)
 def test_observer_same_old_context_refused(self):
  o,c,obs=self.observer();obs['oldContext']=c['context'];c['g3ReadOnlyPrior']={'context':c['context']}
  with self.assertRaises(ValueError):reboot.replay_observation(o,obs)
 def test_observer_stale_crc_refused(self):
  o,c,obs=self.observer();obs['observationHostNs']=12_100_000_000
  with self.assertRaises(ValueError):reboot.replay_observation(o,obs)
 def test_heavy_cold_replay_cannot_run_before_sdk(self):
  o,c,_,_=self.setup()
  with self.assertRaises(ValueError):life.finish_cold(o,{})
  self.assertNotIn('g3ColdAttempted',c)
 def test_cold_failure_retains_normal_sdk_and_blocks_terminal(self):
  o,c,_,_=self.setup();pending=life.complete(o,c,{'status':'PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED','manualIntervention':False});o.closed=True;o.guardian_close_result={'normalSDKAndGuardianExitZero':True,'exceptional':False}
  p=c['root']/'raw/clock-journal/segment-000000.jsonl';p.write_bytes(p.read_bytes()[:-1]+b'X')
  with self.assertRaises(ValueError)as caught:life.terminal(o,pending)
  life.record_cold_failure(o,caught.exception)
  self.assertTrue(o.budget.failed);self.assertTrue(o.guardian_close_result['normalSDKAndGuardianExitZero']);self.assertFalse((o.root/'reports/owner-terminal.json').exists());self.assertFalse((o.root/'reports/native-storage-anchor-rc02.json').exists())
 def test_no_current_cold_ack_source_substitution(self):
  o,c,_,_=self.setup();pending=life.complete(o,c,{'status':'PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED','manualIntervention':False});o.closed=True;o.guardian_close_result={'normalSDKAndGuardianExitZero':True,'exceptional':False}
  c['g3ClosedNativeCapture']['snapshot']['pid']=9999
  with self.assertRaises(ValueError):life.terminal(o,pending)
  self.assertFalse((o.root/'reports/owner-terminal.json').exists())
 def real_escrow_context(self):
  from contextlib import ExitStack
  stack=ExitStack();shared=self.base/'evidence/betarc01/release-g3-live';shared.parent.mkdir(parents=True,exist_ok=True)
  original=Escrow
  stack.enter_context(patch.object(campaign,'Escrow',side_effect=lambda root,release,plan:original(root,release,plan,mock=True)))
  stack.enter_context(patch.object(campaign,'metadata_root',return_value=shared))
  stack.enter_context(patch('aeris_runtime.integrated_release.metadata_root',return_value=shared))
  stack.enter_context(patch('aeris_runtime.integrated_release.bound_candidate',return_value=(None,'a'*64,None)))
  return stack,original(shared,'a'*64,config(),mock=True)
 def admit_actual_budget(self,owner):
  b=MetadataBudget(owner.root/'metadata-budget',lambda:{'metadataBytes':20*2**20},mock=True,free=lambda:100*2**30);b.admit();owner.budget=b
  return b
 def advance_predecessors(self,escrow):
  for planned in config()['steps']:
   if planned['kind']=='link-loss':break
   scope=self.base/'evidence/betarc01'/planned['slot'];scope.mkdir(parents=True)
   b=MetadataBudget(scope/'metadata-budget',lambda:{'metadataBytes':20*2**20},mock=True,free=lambda:100*2**30);b.admit()
   b.write('external_task',scope/'reports/schema-fixture-only.json',encoded({'provenance':'SYNTHETIC_PREDECESSOR_NOT_PRODUCT_QUALIFICATION'}))
   with b._locked():state=b._state();state['closed']=True;b._save(state)
   escrow.commit_closed(planned['slot'],state,'b'*64)
 def test_real_budget_and_escrow_all_g3_then_g4_prerequisite(self):
  self.campaign_namespace=True;stack,escrow=self.real_escrow_context()
  with stack:
   self.advance_predecessors(escrow);last_ap=None
   for kind in('LINK_LOSS','AP_REBOOT','AP_OBSERVATION','NATIVE_RESTART'):
    if kind=='AP_OBSERVATION':
     # Prior owner is checked before this new owner claims the global ledger.
     terminal=last_ap.root/'reports/owner-terminal.json'
     with patch('aeris_runtime.paths.repository',return_value=self.base):
      prior=reboot.old_fault(terminal,fixture.sha(terminal.read_bytes()),last_ap.manifest,last_ap.digest)
     o,c,obs=self.observer();c['g3ReadOnlyPrior']=prior;obs['oldContext']=prior['context']
     o.write('read-only-new-ap-observation.json',obs)
     # The independent original event must bind this exact updated observation.
     detail=o.root/'reports/runtime-event-001-detail.json';journal=o.root/'reports/runtime-events.jsonl';detail.unlink();journal.unlink();o.events=0
     with patch('aeris_runtime.product_runtime.time.monotonic_ns',return_value=10_010_000_000):WorkbenchRuntime.event(o,'G3_READONLY_CRC_OBSERVED',{'observationSHA256':fixture.sha(encoded(obs)),'observationHostNs':obs['observationHostNs']})
     self.admit_actual_budget(o);closure=reboot.close(o,obs)
    else:
     o,c,_,_=self.setup(kind);self.admit_actual_budget(o);c['device'].budget=o.budget;c['device'].store.budget=o.budget
     closure=life.complete(o,c,{'status':'PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED','manualIntervention':False})
    o.closed=True;o.guardian_close_result={'normalSDKAndGuardianExitZero':True,'exceptional':False,'physicalClose':{'provenance':'MOCK_OWNED_SDK_EXIT0_NOT_REAL_SDK_PROOF'}};o.spec={}
    doc=reboot.terminal(o,closure)if kind=='AP_OBSERVATION'else life.terminal(o,closure)
    with patch('aeris_runtime.sdk_shutdown05.normal_close',return_value=o.guardian_close_result):result=campaign.finalize(o)
    self.assertTrue(o.budget.snapshot()['closed']);self.assertFalse(o.budget.snapshot()['failed']);self.assertFalse(result['authorityRestored'])
    if kind=='AP_REBOOT':last_ap=o
   state,_,_=escrow.read();self.assertEqual(state['completed'],20);self.assertIsNone(state['active']);self.assertEqual(config()['steps'][state['completed']]['kind'],'integrated')
   g4=self.base/'evidence/betarc01/g541';g4.mkdir();b=MetadataBudget(g4/'metadata-budget',lambda:{'metadataBytes':20*2**20},mock=True,free=lambda:100*2**30);b.admit()
   self.assertEqual(escrow.read()[0]['active']['slot'],'g541');self.assertFalse(b.snapshot()['failed'])
 def test_failed_g3_cold_cannot_transfer_real_escrow(self):
  self.campaign_namespace=True;stack,escrow=self.real_escrow_context()
  with stack:
   self.advance_predecessors(escrow);o,c,_,_=self.setup();self.admit_actual_budget(o);c['device'].budget=o.budget;c['device'].store.budget=o.budget
   closure=life.complete(o,c,{'status':'PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED','manualIntervention':False});o.closed=True;o.guardian_close_result={'normalSDKAndGuardianExitZero':True,'exceptional':False,'physicalClose':{}};o.spec={}
   p=c['root']/'raw/clock-journal/segment-000000.jsonl';p.write_bytes(p.read_bytes()[:-1]+b'X')
   with self.assertRaises(ValueError)as caught:life.terminal(o,closure)
   life.record_cold_failure(o,caught.exception)
   state,_,_=escrow.read();self.assertEqual(state['completed'],16);self.assertEqual(state['active']['slot'],'g531');self.assertTrue(o.budget.snapshot()['failed'])
   with self.assertRaises(ValueError):escrow.claim('g532',20*2**20,o.budget.source_identity())
 def test_source_plan_resolution_is_not_in_physics_or_ap_loop(self):
  for name in('backend.py','ap_supervisor.py'):
   tree=ast.parse((HERE/'runtime/source/aeris_runtime'/name).read_text())
   for loop in(n for n in ast.walk(tree)if isinstance(n,ast.While)):
    calls=[n.func.id for n in ast.walk(loop)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)]
    self.assertNotIn('control_path',calls,name)
 def test_supervisor_clock_console_error_blocks_full_capture(self):
  o,c,_,_=self.setup();p=c['root']/'raw/ap-supervisor-result.json';footer=json.loads(p.read_bytes());footer['error']='CLOCK_CONSOLE_EOF_JOIN_DEADLINE';p.write_bytes(encoded(footer))
  with self.assertRaises(ValueError):life.verify_complete_capture(o,c)
 def test_supervisor_terminal_substitution_blocks_full_capture(self):
  o,c,_,_=self.setup();p=c['root']/'raw/ap-supervisor-result.json';footer=json.loads(p.read_bytes());footer['terminal']['terminalSHA256']='f'*64;p.write_bytes(encoded(footer))
  with self.assertRaises(ValueError):life.verify_complete_capture(o,c)
 def test_clock_probe_nonzero_requires_source_owned_termination(self):
  o,c,_,_=self.setup();p=c['root']/'raw/ap-supervisor-result.json';original=json.loads(p.read_bytes())
  for exit in(-15,-9,1):
   v={**original,'clockProbeExit':exit};p.write_bytes(encoded(v))
   with self.assertRaises(ValueError):life.verify_complete_capture(o,c)
  owned={**original,'clockProbeExit':-15,'clockProbeAliveBeforeStop':True,'clockProbeOwnedStopRequested':True,'clockProbeStopRequestedGuestNs':1_019_000_000};p.write_bytes(encoded(owned))
  self.assertEqual(life.verify_complete_capture(o,c)['capture']['frames'],1)
 def test_joined_link_loss(self):self.assert_closed('LINK_LOSS')
 def test_joined_ap_reboot(self):self.assert_closed('AP_REBOOT')
 def test_joined_native_restart_unused_recovered(self):self.assert_closed('NATIVE_RESTART')
 def test_used_open_stays_unknown_and_blocks_new_producer(self):
  with self.assertRaises(ValueError):self.setup('NATIVE_RESTART',recover=False,used=True)
  self.assertFalse(list(self.base.rglob('native-journal17-after-migration.tar')))
 def test_native_pending_blocks_before_new_producer(self):
  with self.assertRaises(ValueError):self.setup('NATIVE_RESTART',recover=False,pending=True)
  self.assertFalse(list(self.base.rglob('native-journal17-after-migration.tar')))
 def test_source_refuses_concurrent_writer_failure(self):
  o,c,_,_=self.setup();c['writer'].failure='disk fault'
  with self.assertRaises(ValueError):life.verify_fault_source(o,c,{'status':'PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED','manualIntervention':False})
 def test_source_refuses_unknown_failure_not_expected_fault(self):
  o,c,_,_=self.setup();c['productSourceSeal'],_=fixture.product(c,kind='LINK_LOSS',failure='HOST_QUOTA_SCAN_FAIL')
  with self.assertRaises(ValueError):life.verify_fault_source(o,c,{'status':'PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED','manualIntervention':False})
 def test_reboot_nonce_substitution_refuses(self):
  o,c,_,_=self.setup('AP_REBOOT');p=c['root']/'raw/ap-reboot-old-context-closed.json';v=json.loads(p.read_bytes());v['request']['nonce']='8'*32;p.write_bytes(encoded(v))
  with self.assertRaises(ValueError):life.verify_fault_source(o,c,{'status':'PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED','manualIntervention':False})
 def test_sdk_nonzero_never_finalizes(self):
  o,c,_,_=self.setup();o.closed=True;o.guardian_close_result={'normalSDKAndGuardianExitZero':False,'exceptional':True}
  with self.assertRaises(ValueError):life.terminal(o,{})
  self.assertFalse((o.root/'reports/owner-terminal.json').exists())
 def test_real_frame_mutation_refuses(self):
  o,c,_,_=self.setup();p=c['root']/'raw/journal/segment-000000.jsonl';b=p.read_bytes();p.write_bytes(b.replace(b'800',b'801',1)if b'800'in b else b[:-1]+b'x')
  with self.assertRaises((ValueError,AssertionError,KeyError)):life.verify_complete_capture(o,c)
 def test_retirement_ack_clock_guard_unchanged(self):
  o,c,_,q=self.setup();p=c['root']/'raw/backend-result.json';rp=c['root']/'product/reports/g3-retirement-request.json'
  a=retirement.verify_ack(p,c['config'],request_path=rp,observed_guest_ns=1_014_000_000,now_guest_ns=1_015_000_000)
  self.assertEqual(a['completedFrames'],1)
  with self.assertRaises(ValueError):retirement.verify_ack(p,c['config'],request_path=rp,observed_guest_ns=1_014_000_000,now_guest_ns=1_400_000_000)
 def test_no_pending_servo_no_retirement_credit(self):
  o,c,_,q=self.setup()
  with self.assertRaises(ValueError):retirement.acknowledgement(c['g3RetirementRequest'],'a'*64,10_010_000_000,10_011_000_000,frames=1,pending=None,clock_anchor=q['clockAnchor'],journal_anchor=q['mainAnchor'],clock_publication=q['publication'])

if __name__=='__main__':unittest.main()
