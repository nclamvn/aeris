"""Actual isolated Budget/OnceStore/Android flow, synthetic OS pipe boundary.

No actor, Guardian, admission waiver, old-ledger mutation, or write PASS stub.
The package namespace reads only six finite overlays and original dependencies.
"""
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
import importlib,os,sys,tempfile,threading,time,types,unittest,hashlib
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
CID='19493346618306db86024d017840d586c92f48fa50a251181bcbf1b4f687a8f3'
ORIGINAL=ROOT/'evidence/nativejournal17/candidates'/CID/'source/aeris_runtime'
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path.insert(0,str(ROOT))
package=types.ModuleType('drain_component_runtime');package.__path__=[str(HERE/'core'),str(ORIGINAL)];sys.modules[package.__name__]=package
M=importlib.import_module(package.__name__+'.metadata_budget')
S=importlib.import_module(package.__name__+'.once_store')
A=importlib.import_module(package.__name__+'.android')
N=importlib.import_module(package.__name__+'.native')
B=importlib.import_module(package.__name__+'.io_broker')
IR=importlib.import_module(package.__name__+'.integrated_release')
MC=importlib.import_module(package.__name__+'.metadata_campaign')
I=importlib.import_module(package.__name__+'.inventory')

@contextmanager
def funded():
 with tempfile.TemporaryDirectory(prefix='drain-fixture-',dir=HERE)as tmp:
  case=Path(tmp)/'evidence/betarc01/m4701';case.mkdir(parents=True)
  def inventory():return {'metadataBytes':sum(p.stat().st_blocks*512 for p in Path(tmp).rglob('*')if p.is_file())}
  budget=M.MetadataBudget(case/'metadata-budget',inventory,free=lambda:2**40,mock=True)
  with patch.object(IR,'enabled',return_value=False),patch.object(MC,'enabled',return_value=False):budget.admit()
  device=A.AndroidDevice('/synthetic/adb','emulator-5582',case/'sessions/test/android-api',budget=budget)
  # Actual runtime creates this namespace during earlier PID/bootstrap commands,
  # before its first DTO read. Retain and charge that preparation explicitly.
  budget.prepare_directory('commands',device.root)
  yield budget,device

class PipeProcess:
 """Explicit synthetic OS capture only; this never creates a subprocess."""
 output=b''
 def __init__(self,argv,**kwargs):
  self.args=argv;self.pid=999999;self.returncode=None
  out_r,out_w=os.pipe();err_r,err_w=os.pipe()
  self.stdout=os.fdopen(out_r,'rb',buffering=0);self.stderr=os.fdopen(err_r,'rb',buffering=0)
  def writer():
   try:
    view=memoryview(type(self).output)
    while view:view=view[os.write(out_w,view):]
   finally:os.close(out_w);os.close(err_w);self.returncode=0
  self.thread=threading.Thread(target=writer,name='synthetic-capture-pipe');self.thread.start()
 def poll(self):return self.returncode
 def wait(self,timeout=None):
  self.thread.join(timeout)
  if self.thread.is_alive():raise TimeoutError('SYNTHETIC_CAPTURE_THREAD')
  return self.returncode
 def terminate(self):self.returncode=-15
 def kill(self):self.returncode=-9

class BrokerPipeProcess(PipeProcess):
 def __init__(self,argv,**kwargs):
  super().__init__(argv,**kwargs);self.unused_stdin_read,write=os.pipe();self.stdin=os.fdopen(write,'wb',buffering=0)

class DrainCore(unittest.TestCase):
 def test_actual_android_131073_prefix_uses_original_lease_not_emergency(self):
  with funded()as(budget,device):
   original=device.store.command_bytes;before=budget.snapshot();tokens=[]
   def concurrent_failure(raw,**kwargs):
    if not tokens:
     tokens.append(budget.local.claim);budget.begin_failure_drain(RuntimeError('SYNTHETIC_GUARDIAN_FAILURE_AFTER_OS_READ'))
    return original(raw,**kwargs)
   PipeProcess.output=b'x'*131073
   with patch.object(A.subprocess,'Popen',PipeProcess),patch.object(device.store,'command_bytes',side_effect=concurrent_failure):
    with self.assertRaisesRegex(ValueError,'OVERSIZED_PREFIX_RETAINED_INCOMPLETE'):
     device.command(['exec-out','uiautomator','dump','/dev/tty'],deadline_ns=time.monotonic_ns()+5_000_000_000)
   state=budget.snapshot();path=device.store.root/'command-stream.raw';raw=path.read_bytes()
   self.assertEqual(raw[:131073],PipeProcess.output)
   self.assertEqual(state['closureRemaining'],before['closureRemaining'])
   self.assertEqual(state['closingOwners']['commands'],before['closingOwners']['commands'])
   self.assertIn(tokens[0],state['inFlight']);self.assertEqual(state['phase'],'FAILURE_DRAIN')
   receipts=device.store.receipts('command');self.assertEqual(len(receipts),1)
   self.assertFalse(receipts[0]['captureComplete'])
   ref=receipts[0]['stdoutRef'];self.assertEqual(ref['bytes'],131073)
   self.assertEqual(ref['sha256'],hashlib.sha256(PipeProcess.output).hexdigest())
   with self.assertRaisesRegex(ValueError,'FAILED_LEASE_NO_REFUND'):budget.release_lease(tokens[0])
 def test_unenrolled_or_wrong_source_operation_cannot_obtain_drain(self):
  with funded()as(budget,device):
   with self.assertRaisesRegex(ValueError,'ORIGINAL_OPERATION_REQUIRED'):
    S.CapturedOperation(device.store,device)
   with budget.operation({'commands':32768}):
    with self.assertRaisesRegex(ValueError,'EXACT_SOURCE_PRODUCER'):
     S.CapturedOperation(device.store,types.SimpleNamespace(device=device))
 def test_same_operation_held_prefix_and_receipt_spend_exact_regular_pool(self):
  with funded()as(budget,device):
   with budget.operation({'commands':200000,'command_receipts':16384})as token,device.store.capture(device)as capture:
    before=budget.snapshot();budget.begin_failure_drain(RuntimeError('SYNTHETIC_FAILURE'))
    device.store.observe_original(b'x'*131073)
    ref=device.store.command_bytes(b'x'*131073)
    device.store.receipt('command-00001.json',{'captureComplete':False,'stdoutRef':ref,'flightAcceptance':False})
    after=budget.snapshot()
    self.assertEqual(before['closureRemaining'],after['closureRemaining'])
    self.assertLess(after['inFlight'][token]['commands'],before['inFlight'][token]['commands'])
    self.assertLess(after['inFlight'][token]['command_receipts'],before['inFlight'][token]['command_receipts'])
    with self.assertRaisesRegex(ValueError,'EXACT_PENDING_ORIGINAL'):
     budget.failure_reserved_write(capture,b'unobserved-arbitrary-data')
    with self.assertRaisesRegex(ValueError,'FINITE_OUTPUT_DOMAIN'):
     capture.write('commands',device.store.root/'other.raw',b'x',append=True)
    with self.assertRaisesRegex(ValueError,'NOT_OBSERVED_OR_REPLAYED'):
     device.store.command_bytes(b'x'*131073)
   self.assertIn(token,budget.snapshot()['inFlight'])
 def test_actual_native_status_failed_socket_prefix_uses_held_request_lease(self):
  with funded()as(budget,device):
   def exchange(request,end,timing):
    from drain_component_runtime.status15_wire import request_bytes
    channel.sent_prefix=bytearray(request_bytes(request));channel.last_prefix=b'q'*18441
    raise ValueError('SYNTHETIC_SOCKET_CAPTURE_INCOMPLETE')
   channel=types.SimpleNamespace(active=True,closed=False,failure=None,
      sent_prefix=bytearray(),last_prefix=b'',sequence=1,open_ref={'scope':'SYNTHETIC_OS_SOCKET_DATA'},exchange=exchange)
   device.status_socket=channel
   device.observer=types.SimpleNamespace(busy=threading.Lock(),expect_native_marker=lambda nonce:{'nonce':nonce,'scope':'OS_LOG_SUBSCRIPTION_DATA'})
   bridge=N.NativeBridge(device,'f'*64);before=budget.snapshot()
   with patch.object(A.subprocess,'Popen',PipeProcess):
    with self.assertRaisesRegex(ValueError,'SOCKET_CAPTURE_INCOMPLETE'):
     bridge.request('STATUS',deadline_ns=time.monotonic_ns()+5_000_000_000)
   after=budget.snapshot();raw=(device.store.root/'command-stream.raw').read_bytes()
   self.assertTrue(raw.endswith(b'q'*18441))
   # Native's existing minimal4KiB metadata.failure record is an emergency
   # publication; the18KiB captured prefix and receipt use their held lease.
   self.assertEqual(before['closureRemaining']-after['closureRemaining'],4096)
   for owner in('commands','command_receipts'):
    self.assertEqual(after['closingOwners'][owner],before['closingOwners'][owner])
   proof=device.store.receipts('diagnostic')[0]
   self.assertFalse(proof['acceptanceEvidence']);self.assertEqual(proof['prefixRef']['bytes'],18441)
   self.assertTrue(after['inFlight']);self.assertEqual(bridge.requests,0)
 def test_actual_dto_after_read_failure_consumes_only_predispatch_counter(self):
  with funded()as(budget,device):
   original=device.store.blob;before=budget.snapshot();seen=[]
   def fail_after_read(raw,**kwargs):
    seen.append(budget.snapshot()['counters']['dtoSnapshots'])
    budget.begin_failure_drain(RuntimeError('SYNTHETIC_FAILURE_AFTER_DTO_READ'))
    return original(raw,**kwargs)
   PipeProcess.output=b'd'*16384
   with patch.object(A.subprocess,'Popen',PipeProcess),patch.object(device.store,'blob',side_effect=fail_after_read):
    with self.assertRaisesRegex(RuntimeError,'GLOBAL_FAILURE_AFTER_CAPTURE_NOT_COMMAND_ACCEPTANCE'):
     device.command(['shell','run-as',device.APPLICATION_PACKAGE,'cat','files/runtime/current.json'],deadline_ns=time.monotonic_ns()+5_000_000_000)
   after=budget.snapshot();self.assertEqual(seen,[before['counters']['dtoSnapshots']+1])
   self.assertEqual(after['counters']['dtoSnapshots'],before['counters']['dtoSnapshots']+1)
   self.assertEqual(after['closureRemaining'],before['closureRemaining'])
   path=device.store.root/'objects'/hashlib.sha256(PipeProcess.output).hexdigest()
   self.assertEqual(path.read_bytes(),PipeProcess.output)
   receipt=device.store.receipts('command')[0]
   self.assertTrue(receipt['captureComplete']) # transport finished; role failed.
   self.assertIn('GLOBAL_FAILURE_AFTER_CAPTURE',receipt['failure'])
 def test_actual_broker_start_prefix_keeps_original_bound_child_lease(self):
  with funded()as(budget,device):
   broker=B.DeviceIOBroker(device);before=budget.snapshot();original=device.store.command_bytes;calls=[]
   def failed_owner(raw,**kwargs):
    if not calls:budget.begin_failure_drain(RuntimeError('SYNTHETIC_FAILURE_AFTER_BROKER_PREFIX'))
    calls.append(bytes(raw));return original(raw,**kwargs)
   BrokerPipeProcess.output=b'WRONG_READY\n'
   try:
    with patch.object(B.subprocess,'Popen',BrokerPipeProcess),patch.object(device.store,'command_bytes',side_effect=failed_owner):
     with self.assertRaisesRegex(ValueError,'BROKER_START_EXACT_READY'):
      broker.start(time.monotonic_ns()+5_000_000_000)
    after=budget.snapshot();self.assertEqual(before['closureRemaining'],after['closureRemaining'])
    self.assertEqual(after['leaseActors'][broker.lease]['childPID'],broker.process.pid)
    self.assertEqual(calls[0],BrokerPipeProcess.output)
    self.assertEqual((device.store.root/'command-stream.raw').read_bytes(),BrokerPipeProcess.output)
    self.assertIn(broker.lease,after['inFlight'])
    receipt=device.store.receipts('diagnostic')[0];self.assertFalse(receipt['ready'])
   finally:
    if broker.selector is not None:broker.selector.close()
    if broker.process is not None:
     for name in('stdin','stdout','stderr'):
      stream=getattr(broker.process,name)
      if not stream.closed:stream.close()
     os.close(broker.process.unused_stdin_read);broker.process.thread.join(timeout=1)
 def test_payload_fsync_uncertainty_is_sticky_and_never_refunds_or_retries(self):
  with funded()as(budget,device):
   with budget.operation({'commands':200000,'command_receipts':16384})as token,device.store.capture(device)as capture:
    device.store.observe_original(b'z'*131073);budget.begin_failure_drain(RuntimeError('SYNTHETIC_PRIMARY'))
    fsync=M.os.fsync;target=device.store.root/'command-stream.raw';faults=[]
    def fail_payload(fd):
     st=os.fstat(fd)
     if target.exists()and(st.st_dev,st.st_ino)==(target.stat().st_dev,target.stat().st_ino):
      faults.append(True);raise OSError('SYNTHETIC_PAYLOAD_FSYNC_UNKNOWN')
     return fsync(fd)
    with patch.object(M.os,'fsync',side_effect=fail_payload):
     with self.assertRaisesRegex(OSError,'PAYLOAD_FSYNC_UNKNOWN'):device.store.command_bytes(b'z'*131073)
    self.assertTrue(faults);self.assertFalse(capture.failure_reserved_io['durableCommitProven'])
    held=budget.snapshot()['inFlight'][token].copy();size=target.stat().st_size
    device.store.observe_original(b'newly-observed-fixture-data')
    with self.assertRaisesRegex(ValueError,'UNCERTAIN'):device.store.command_bytes(b'newly-observed-fixture-data')
    self.assertEqual(target.stat().st_size,size);self.assertEqual(budget.snapshot()['inFlight'][token],held)
   self.assertIn(token,budget.snapshot()['inFlight'])
 def test_ledger_headroom_refuses_before_android_dispatch(self):
  with funded()as(budget,device):
   with budget._locked():
    state=budget._state();state['fixturePadding']='x'*(65536-M.FAILURE_ENTRY_BYTES-M.FAILURE_STATE_GROWTH_BYTES-len(M.encoded(state))-40)
    budget._save(state)
   with patch.object(A.subprocess,'Popen',side_effect=AssertionError('DISPATCH_MUST_NOT_OCCUR'))as actor:
    with self.assertRaisesRegex(ValueError,'PRE_DISPATCH_FAILURE_HEADROOM_INCOMPLETE'):
     device.command(['exec-out','uiautomator','dump','/dev/tty'],deadline_ns=time.monotonic_ns()+5_000_000_000)
    self.assertEqual(actor.call_count,0)
 def test_generic_failure_fallback_rechecks_utf8_encoded_bound(self):
  with funded()as(budget,device):
   before=list(budget.root.glob('failure-*'))
   with self.assertRaisesRegex(ValueError,'FAILURE_RECORD_SOURCE4KiB_INCOMPLETE'):
    budget.failure(RuntimeError('\0'*1024))
   self.assertEqual(before,list(budget.root.glob('failure-*')))
   self.assertEqual(budget.metadata_phase(),'FAILURE_DRAIN')

if __name__=='__main__':unittest.main()
