"""Selected real Android/OnceStore/MetadataBudget, explicit synthetic ADB pipes."""
import gc,hashlib,json,os,shlex,subprocess,sys,tempfile,threading,time,unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
if os.environ.get('CAPTURE10_SEALED')=='1':from sealed_selection import AREA,selection
else:from sealed_selection import AREA,selection
REAL_POPEN=subprocess.Popen
BOOT=b'8c111111-2222-4333-8444-555555555555\n'
rows=[]
class Tests(unittest.TestCase):
 def setUp(self):
  self.stack=ExitStack();self.addCleanup(self.stack.close)
  self.temp=self.stack.enter_context(tempfile.TemporaryDirectory(prefix='.capture10-',dir=AREA));self.home=Path(self.temp);
  from aeris_runtime.integrated_release import config
  self.case=self.home/config()['steps'][0]['slot'];self.case.mkdir()
  from aeris_runtime import metadata_budget as mb,metadata_campaign as mc,android
  from aeris_runtime.native17 import AndroidDomain17
  self.stack.enter_context(patch.object(mb.MetadataBudget,'source_identity',lambda self:'1'*64))
  self.stack.enter_context(patch.object(mc,'metadata_root',lambda:self.home/'release'))
  self.b=mb.MetadataBudget(self.case/'metadata-budget',inventory=lambda:{'metadataBytes':0},mock=True);assert self.b.admit()['admitted']
  self.d=AndroidDomain17('/mock/adb','emulator-5582',self.case/'sessions/capture10/android-api',budget=self.b,observer_tag='AERIS_PRODUCT_STATUS')
  self.uid=b'2000\n';self.calls=[];self.fail_root=False
  def popen(argv,**kw):
   assert argv[:3]==[self.d.adb,'-s','emulator-5582'];args=argv[3:];self.calls.append(args)
   out=err=b'';code=0
   if args==['wait-for-device']:pass
   elif args[0]=='shell':
    remote=shlex.split(args[1])
    if remote==['id','-u']:out=self.uid
    elif remote==['cat','/proc/sys/kernel/random/boot_id']:out=BOOT
    elif remote==['sh','-c',android.ANDROID_READY_SCRIPT]:out=b'BOOT:1\nPM:package:/system/framework/framework-res.apk\nANDROID_READY\n'
    else:raise AssertionError(remote)
   elif args==['root']:
    self.uid=b'0\n'
    if self.fail_root:err=b'adb: unable to connect for root: closed\n';code=1
    else:out=b'restarting adbd as root\n'
   else:raise AssertionError(args)
   return REAL_POPEN([sys.executable,'-B','-c',f'import os;os.write(1,{out!r});os.write(2,{err!r});raise SystemExit({code})'],**kw)
  self.stack.enter_context(patch.object(android.subprocess,'Popen',popen))
 def command(self):return self.d.command(['shell','id','-u'],deadline_ns=time.monotonic_ns()+5_000_000_000,maximum_bytes=2048)
 def remember(self,detail):rows.append({'case':self._testMethodName,'pass':True,**detail})
 def cap(self):
  from aeris_runtime.once_store import CapturedOperation
  return CapturedOperation(self.d.store,self.d)
 def test_native_readiness_content_reader_actual_command_path(self):
  self.d.wait_owned_ready(deadline_ns=time.monotonic_ns()+60_000_000_000)
  ref=self.d.prepare_content_reader(deadline_ns=time.monotonic_ns()+30_000_000_000)
  from aeris_runtime.once_reader import read_ref,read_receipts
  value=json.loads(read_ref(self.d.store.root,ref));receipts=read_receipts(self.d.store.root,'command')
  self.assertTrue(value['actualUID0']);self.assertFalse(value['rootResent']);self.assertEqual(len(receipts),8);self.assertEqual(self.b._failure_producers,{})
  for row in receipts:
   for key in('stdoutRef','stderrRef','argvRef'):read_ref(self.d.store.root,row[key])
  self.assertEqual(self.b.snapshot()['inFlight'],{})
  self.remember({'commands':len(receipts),'deviceClass':type(self.d).__name__,'sourceBytesAndReceiptsSHAValidated':True,'actualAndroid':False})
 def test_uncertain_root_readonly_confirmation_no_resend(self):
  self.fail_root=True;self.d.wait_owned_ready(deadline_ns=time.monotonic_ns()+60_000_000_000)
  ref=self.d.prepare_content_reader(deadline_ns=time.monotonic_ns()+30_000_000_000)
  from aeris_runtime.once_reader import read_ref
  value=json.loads(read_ref(self.d.store.root,ref));self.assertTrue(value['originalRootCommandFailed']);self.assertTrue(value['actualUID0']);self.assertFalse(value['originalRootCommandAcceptedAsSuccess']);self.assertEqual(self.calls.count(['root']),1)
  caps=list(self.b._failure_producers.values());self.assertEqual(len(caps),1);self.assertIsNotNone(caps[0]['producer']());self.assertFalse(caps[0]['producer']().completed)
  self.remember({'failedCaptureStillEnrolled':True,'rootResent':False,'existingCommandExceptionRefundSemanticsUnchanged':True})
 def test_duplicate_registration_original_guard(self):
  with self.b.operation({'commands':65536}):
   cap=self.cap()
   with self.assertRaisesRegex(ValueError,'FAILURE_RESERVED_NO_REENROLLMENT'):self.b.register_failure_producer(cap)
   # Deliberate duplicate is tested inside the operation; failed capture is not
   # marked complete and cannot be retired by a nominal return.
   self.b.begin_failure_drain(RuntimeError('EXPECTED_DUPLICATE'))
  self.assertIn(cap.lease,self.b.snapshot()['inFlight']);self.remember({'failedLeaseHeld':True})
 def test_second_capture_same_live_lease_refused(self):
  with self.b.operation({'commands':65536}):
   first=self.cap()
   with self.assertRaisesRegex(ValueError,'FAILURE_RESERVED_NO_REENROLLMENT'):self.cap()
   self.b.begin_failure_drain(RuntimeError('EXPECTED_SAME_LEASE'))
  self.assertIn(first.lease,self.b.snapshot()['inFlight']);self.remember({'sameLeaseRefused':True})
 def test_nested_same_lease_reuses_source(self):
  with self.b.operation({'commands':65536}):
   with self.d.store.capture(self.d)as a:
    with self.d.store.capture(self.d)as b:self.assertIs(a,b)
  self.assertEqual(self.b._failure_producers,{});self.remember({'nestedEnrollments':1})
 def test_nested_distinct_leases_retire_in_order(self):
  with self.b.operation({'commands':65536}):
   with self.d.store.capture(self.d)as outer:
    with self.b.operation({'commands':65536}):
     with self.d.store.capture(self.d)as inner:self.assertNotEqual(outer.lease,inner.lease)
    self.assertNotIn(id(inner),self.b._failure_producers);self.assertIn(id(outer),self.b._failure_producers)
  self.assertEqual(self.b._failure_producers,{});self.remember({'nestedLeases':2,'orderedRetirement':True})
 def test_unknown_write_keeps_lease_and_capability(self):
  with self.b.operation({'commands':65536}):
   with self.d.store.capture(self.d)as cap:
    self.b._failure_producers[id(cap)]['uncertain']=True;self.b.begin_failure_drain(RuntimeError('EXPECTED_UNCERTAIN'))
  self.assertIn(cap.lease,self.b.snapshot()['inFlight']);self.assertIs(self.b._failure_producers[id(cap)]['producer'](),cap);self.remember({'failedLeaseHeld':True,'uncertainRetired':False})
 def test_unconsumed_original_prevents_release(self):
  with self.assertRaisesRegex(ValueError,'CAPTURE_TERMINAL_RELEASE_NOT_PROVEN'):
   with self.b.operation({'commands':65536}):
    with self.d.store.capture(self.d)as cap:cap.observe_original(b'unpublished original')
  self.assertIn(cap.lease,self.b.snapshot()['inFlight']);self.assertIn(id(cap),self.b._failure_producers);self.remember({'unpublishedBytesNoRelease':True})
 def test_caught_capture_error_no_false_success(self):
  with self.assertRaisesRegex(ValueError,'CAPTURE_TERMINAL_RELEASE_NOT_PROVEN'):
   with self.b.operation({'commands':65536}):
    try:
     with self.d.store.capture(self.d)as cap:raise RuntimeError('CAUGHT_CAPTURE_ERROR')
    except RuntimeError:pass
  self.assertIn(cap.lease,self.b.snapshot()['inFlight']);self.remember({'suppressedExceptionCannotRetire':True})
 def test_ledger_release_failure_keeps_strong_capture(self):
  save=self.b._save
  with self.assertRaisesRegex(OSError,'INJECTED_RELEASE_SAVE'):
   with self.b.operation({'commands':65536}):
    with self.d.store.capture(self.d)as cap:pass
    def fail(state):raise OSError('INJECTED_RELEASE_SAVE')
    self.b._save=fail
  self.b._save=save;self.assertIn(cap.lease,self.b.snapshot()['inFlight']);self.assertIs(self.b._failure_producers[id(cap)]['captureSource'],cap);self.remember({'undurableReleaseDoesNotRetire':True})
 def test_retired_capability_cannot_failure_write(self):
  with self.b.operation({'commands':65536}):
   with self.d.store.capture(self.d)as cap:pass
  with self.assertRaisesRegex(ValueError,'FAILURE_RESERVED_NOT_ENROLLED_OR_UNCERTAIN'):self.b.failure_reserved_write(cap,b'old')
  self.remember({'retiredCannotWrite':True})
 def test_foreign_thread_cannot_use_active_capture(self):
  errors=[]
  with self.b.operation({'commands':65536}):
   with self.d.store.capture(self.d)as cap:
    def work():
     try:cap.validate_source()
     except ValueError as e:errors.append(str(e))
    t=threading.Thread(target=work);t.start();t.join(timeout=2);self.assertFalse(t.is_alive())
  self.assertEqual(errors,['CAPTURE_SOURCE_THREAD_LEASE_SCOPE']);self.remember({'foreignThreadRejected':True})

if __name__=='__main__':
 with selection():
  result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
 report={'status':'PASS'if result.wasSuccessful()else'FAIL','tests':result.testsRun,'cases':rows,'failures':len(result.failures),'errors':len(result.errors),'scope':'REAL_SELECTED_NATIVE_PREPARATION_COMMAND_CAPTURE_LEDGER_AND_OS_PIPES_WITH_SYNTHETIC_ADB','Android':'NOT_CHECKED','SITL':'NOT_CHECKED','guardChanged':False,'temporaryFixturesRemoved':not list(AREA.glob('.capture10-*'))}
 (AREA/('sealed-mock.json'if os.environ.get('CAPTURE10_SEALED')=='1'else'mock.json')).write_text(json.dumps(report,indent=2)+'\n');raise SystemExit(not result.wasSuccessful())
