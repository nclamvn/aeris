"""Actual caller orchestration with real Budget/writer/store/monitor methods.
Only OS worker/process facts and prior raw-proof lookup are mocked; no native
or SDK qualification, flight, physical hardware or product acceptance is claimed.
"""
from pathlib import Path
from types import SimpleNamespace
import contextlib,hashlib,json,os,shlex,sys,time,types,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
from .test_budget_phase import Fixture
from aeris_runtime import metadata_budget as mb,metadata_campaign as mc,product_runtime as pr
from aeris_runtime import fresh_contract,sdk_shutdown05,ipc_trace10,monitor,android
from aeris_runtime.native17 import AndroidDomain17
from aeris_runtime.once_reader import read_ref,read_receipts

class MockThread:
 def __init__(self):self.alive=True
 def is_alive(self):return self.alive
 def join(self,timeout=None):self.alive=False
class MockProcess:
 def __init__(self,pid):self.pid=pid;self.exit=None;self.signals=[]
 def poll(self):return self.exit
 def send_signal(self,sig):self.signals.append(sig);self.exit=0

def caller_fixture(test):
 """Reusable QA seam: actual methods, fake OS boundary and proof lookup only."""
 f=Fixture(test);b=f.budget();o=f.owner(b);o.repo=f.repo;o.closed=False;o.events=0;o.disk_observer=None;o.spec={}
 w=o.case['writer'];w.ending=False;w.managed_closing=False;w.server=SimpleNamespace(close=lambda:None);w.thread=MockThread()
 d=AndroidDomain17('/pinned/adb','emulator-5582',o.root/'sessions/mock/android-api',budget=b,observer_tag='AERIS_PRODUCT_STATUS')
 n=SimpleNamespace(latest=None,close=d.close_observer)
 m=monitor.ResourceMonitor(o.root/'sessions/mock/resources',180,SimpleNamespace(),inventory=None,power=monitor.host_power,guardian=None,budget=b)
 o.manifest['sourceSHA256']['aeris_runtime/monitor.py']=hashlib.sha256((HERE/'runtime/source/aeris_runtime/monitor.py').read_bytes()).hexdigest()
 o.case.update(context=w.context,device=d,native=n,monitor=m,phase='CREATED',closed=False,monitorClosed=False,maintenanceRC01={'mockPriorColdProofLookup':True})
 o.case['resources'].close_scene=lambda:None
 return f,b,o

class WholeCallerFlow(unittest.TestCase):
 def test_real_maintenance_writer_monitor_oncestore_close_uses_regular_pools(self):
  f,b,o=caller_fixture(self);before=b.snapshot()
  with patch.object(fresh_contract,'verify_fresh_cold_close',return_value={'mockPriorRawProofOnly':True}):result=o.close_maintenance()
  self.assertEqual(b.metadata_phase(),'NORMAL_DRAIN');self.assertTrue(o.case['closed']);self.assertTrue(o.case['writer'].closed)
  self.assertEqual(result['monitorDisposition'],'NOT_STARTED_NO_ACTOR')
  self.assertEqual(b.snapshot()['closureRemaining'],before['closureRemaining']);self.assertEqual(b.snapshot()['closingOwners'],before['closingOwners'])
  self.assertLess(b.snapshot()['normalReserve']['lifecycle'],before['normalReserve']['lifecycle'])
  rows=read_receipts(o.case['device'].root,'close');self.assertEqual(len(rows),1);self.assertTrue(rows[0]['captureComplete'])
 def test_live_component_ack_close_never_implicitly_grants_normal_phase(self):
  f,b,o=caller_fixture(self);before=b.snapshot();o.case['device'].close_observer()
  self.assertEqual(b.metadata_phase(),'LIVE');self.assertEqual(b.snapshot()['closureRemaining'],before['closureRemaining'])
  self.assertEqual(b.snapshot()['closingOwners'],before['closingOwners'])
 def test_normal_terminal_paths_use_prefunded_reserve_with_live_pools_empty(self):
  f,b,o=caller_fixture(self);c=o.case;c['admissionRevoked']=True;c['normalDrainBoundary']=c['writer'].begin_managed_close();b.begin_normal_drain(o)
  with b._locked():
   state=b._state();state['remaining']['monitor']=0;state['remaining']['command_receipts']=0;b._save(state)
  before=b.snapshot();c['device'].close_observer();receipt=c['monitor'].close();self.assertEqual(receipt['disposition'],'NOT_STARTED_NO_ACTOR')
  after=b.snapshot();self.assertLess(after['normalReserve']['monitor'],before['normalReserve']['monitor']);self.assertLess(after['normalReserve']['command_receipts'],before['normalReserve']['command_receipts'])
  self.assertEqual(after['closureRemaining'],before['closureRemaining']);self.assertEqual(after['closingOwners'],before['closingOwners'])
 def test_failure_enters_phase_before_owner_error_and_no_normal_regrant(self):
  f,b,o=caller_fixture(self)
  try:raise RuntimeError('original-before-shutdown')
  except RuntimeError as original:o.persist_owner_error('original trace')
  self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN');self.assertTrue(o.case['admissionRevoked'])
  self.assertEqual((o.root/'reports/owner-error.txt').read_bytes(),b'original trace')
  self.assertLess(b.snapshot()['closureRemaining'],mb.CLOSURE)
  with self.assertRaises(ValueError):b.begin_normal_drain(o)
 def test_verified_writer_trace_skip_does_not_flush_or_overwrite(self):
  f,b,o=caller_fixture(self)
  with patch.object(fresh_contract,'verify_fresh_cold_close',return_value={}):o.close_maintenance()
  w=o.case['writer'];path=o.root/'reports/product-writer-stage15.bin';raw=path.read_bytes();state=b.snapshot()
  b.begin_failure_drain(RuntimeError('later-ipc-failure'))
  with patch.object(w.stage_trace,'flush',side_effect=AssertionError('second flush forbidden')):receipt=w.verified_closed_receipt()
  self.assertEqual(path.read_bytes(),raw);self.assertTrue(receipt['closed']);self.assertEqual(b.snapshot()['writes'],state['writes']+0)
  with self.assertRaisesRegex(RuntimeError,'NO_SECOND_FLUSH'):w.stage_trace.flush=type(w.stage_trace).flush.__get__(w.stage_trace);w.stage_trace.flush(b)
 def test_verified_ipc_skip_retains_original_bytes_and_still_rejects_second_flush(self):
  f,b,o=caller_fixture(self)
  with patch.object(fresh_contract,'verify_fresh_cold_close',return_value={}):o.close_maintenance()
  ring=ipc_trace10.TraceRing('client',{'instance':'x','pid':123},'/fixture/health.sock',('x',),candidate=f.h)
  path=o.root/'reports/hosthealth-ipc-client.bin';ring.flush(b,path);original=path.read_bytes();b.begin_failure_drain(RuntimeError('later-disk-failure'))
  with patch.dict(ipc_trace10._rings,{'fixture':ring},clear=True):ipc_trace10.flush_clients(b,path,verify_already=True)
  self.assertEqual(path.read_bytes(),original)
  with self.assertRaisesRegex(RuntimeError,'NO_SECOND_FLUSH'):ring.flush(b,path)
 def run_commit_failure(self,after_commit):
  f,b,o=caller_fixture(self)
  with patch.object(fresh_contract,'verify_fresh_cold_close',return_value={}):o.close_maintenance()
  b.release_lease(o.guardian.lease);o.guardian.lease=None;o.closed=True;o.guardian_close_result={'normalSDKAndGuardianExitZero':True,'physicalClose':{'exit':0},'exceptional':False}
  original=mc.Escrow.commit_closed
  def commit(escrow,*args):
   if after_commit:original(escrow,*args)
   raise OSError('commit-return-uncertain'if after_commit else'commit-before-publication')
  from planning.betasimrc02.g3meta101 import lifecycle as diag
  records=[]
  def bounded_fixture_publish(path,raw):
   path=f.repo/'diagnostic'/Path(path).name;path.parent.mkdir(exist_ok=True)
   with path.open('xb')as stream:stream.write(raw)
   records.append(json.loads(raw));return {'path':str(path.relative_to(f.repo)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
  with patch.object(sdk_shutdown05,'normal_close',return_value={'mockOriginalSDKProofLookup':True}),patch.object(mc.Escrow,'commit_closed',commit),patch.object(diag,'write_new',side_effect=bounded_fixture_publish):
   try:o.write('owner-terminal.json',{'status':'MOCK_NORMAL_RAW_PROOF_REQUIRED','candidateSHA256':f.h,'primaryFailure':None,'authorityRestored':False},closing=True)
   except OSError as original_error:
    before_ledger=b.state_path.read_bytes();before_terminal=(o.root/'reports/owner-terminal.json').read_bytes()
    o.persist_owner_error('commit trace');o.fail_case(original_error)
   else:self.fail('commit exception was hidden')
  self.assertEqual(b.metadata_phase(),'CLOSED');self.assertEqual(b.state_path.read_bytes(),before_ledger);self.assertEqual((o.root/'reports/owner-terminal.json').read_bytes(),before_terminal)
  self.assertEqual(len(records),1);self.assertEqual(records[0]['escrowCommitDisposition'],'SOURCE_VERIFIED_COMMITTED'if after_commit else'SOURCE_VERIFIED_ACTIVE')
  self.assertFalse(records[0]['retroactiveRevocationClaimed'])
  state=mc.Escrow(f.release_root,f.h,f.plan).read()[0]
  self.assertEqual(state['completed'],1 if after_commit else 0);self.assertEqual(state['active']is None,after_commit)
 def test_actual_owner_finalize_commit_failure_does_not_reopen_closed(self):self.run_commit_failure(False)
 def test_actual_owner_finalize_after_durable_commit_keeps_committed_witness(self):self.run_commit_failure(True)

class RootReadinessConformance(unittest.TestCase):
 def test_exact_uncertain_root_dispatch_readonly_confirmation_keeps_live_budget(self):
  f,b,o=caller_fixture(self);d=o.case['device'];clock=[100000000];commands=[];uid_calls=0;boot='5a4f9893-e61c-4b4b-b489-f7c803e89743'
  d.now=lambda:clock[0]
  def command(device,args,*,deadline_ns,maximum_bytes):
   nonlocal uid_calls
   args=list(args);commands.append(args);started=clock[0];clock[0]+=1000000;device.sequence+=1;failure=None;err=b'';code=0
   if args==['root']:out=b'';err=b'adb: unable to connect for root: closed\n';code=1;failure='RuntimeError:ANDROID_COMMAND_EXIT:1'
   elif args==['wait-for-device']:out=b''
   elif args==['shell','sh','-c',android.ANDROID_READY_SCRIPT]:out=b'BOOT:1\nPM:package:/system/framework/framework-res.apk\nANDROID_READY\n'
   elif args==['shell','id','-u']:uid_calls+=1;out=b'2000\n'if uid_calls==1 else b'0\n'
   elif args==['shell','cat','/proc/sys/kernel/random/boot_id']:out=(boot+'\n').encode()
   else:raise AssertionError(args)
   argv=[device.adb,'-s',device.serial,*(['shell',shlex.join(args[1:])]if args[0]=='shell'else args)]
   row={'format':'aeris-command','version':3,'sequence':device.sequence,'argvRef':device.store.command_bytes(android.canonical(argv)),'startedHostNs':started,'endedHostNs':clock[0],'exit':code,'stdoutRef':device.store.command_bytes(out),'stderrRef':device.store.command_bytes(err),'captureComplete':True,'failure':failure}
   device.last_command_ref=device.store.receipt('command-%05d.json'%device.sequence,row)
   if failure:raise RuntimeError('ANDROID_COMMAND_EXIT:1')
   return out
  d.command=types.MethodType(command,d);d.wait_owned_ready(deadline_ns=clock[0]+60000000000);ref=d.prepare_content_reader(deadline_ns=clock[0]+30000000000)
  proof=json.loads(read_ref(d.root,ref));self.assertEqual(len(commands),8);self.assertEqual(commands.count(['root']),1);self.assertTrue(proof['actualUID0']);self.assertTrue(proof['originalRootCommandFailed']);self.assertFalse(proof['originalRootCommandAcceptedAsSuccess']);self.assertFalse(proof['rootResent']);self.assertEqual(b.metadata_phase(),'LIVE');self.assertEqual(b.snapshot()['closureRemaining'],mb.CLOSURE)

if __name__=='__main__':unittest.main()
