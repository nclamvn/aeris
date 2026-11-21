"""Rich-buffer source path/ordering proof only; no Android, AP or actor grant."""
from pathlib import Path
from unittest.mock import patch
import importlib,json,os,sys,threading,time,types,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_drain_core as D
M=D.M
MC=D.MC
P=importlib.import_module(D.package.__name__+'.product_runtime')
T=importlib.import_module(D.package.__name__+'.ipc_trace10')
W=importlib.import_module(D.package.__name__+'.product_trace15')
R=importlib.import_module(D.package.__name__+'.release_plan_h13')

def owner_for(budget):
 owner=P.WorkbenchRuntime.__new__(P.WorkbenchRuntime);owner.budget=budget;owner.root=budget.evidence;owner.digest=D.CID;owner.guardian=None;owner.disk_observer=None;owner.case=None;owner.closed=False;owner.failure=None;owner.rootPID=os.getpid();owner.parent=os.getppid();owner.check_metrics=types.SimpleNamespace(snapshot=lambda:{'scope':'COMPONENT_SOURCE_DATA_NOT_RUNTIME_QUALIFICATION'})
 with budget._locked():
  state=budget._state();state['releaseEscrow']={'release':D.CID};budget._save(state)
 budget.prepare_diagnostic_tail(owner)
 return owner

def binding(budget):
 state=budget.snapshot()
 return {'budgetSourceIdentity':state['sourceIdentity'],'budgetRoot':state['budgetRoot'],'evidenceRoot':state['evidenceRoot'],'instance':'a'*32,'pid':12345}

class TailCore(unittest.TestCase):
 def test_actual_binary_producer_enroll_before_capture_and_regular_spend(self):
  with D.funded()as(budget,device):
   owner=owner_for(budget);budget.prepare_directory('external_task',budget.evidence/'reports')
   trace=T.TraceRing('client',binding(budget),budget.evidence/'guardian/health.sock',(1,2),candidate=D.CID,budget=budget)
   context={'run':R.role_for_slot(budget.evidence.name)[1]['run']}
   writer=W.WriterTrace(context,budget=budget)
   before=budget.snapshot();budget.begin_failure_drain(RuntimeError('SYNTHETIC_PRIMARY'))
   trace.flush(budget,budget.evidence/'reports/hosthealth-ipc-client.bin');writer.flush(budget)
   owner.persist_owner_error('synthetic already observed traceback')
   after=budget.snapshot();token=after['diagnosticTail']['lease']
   self.assertEqual(after['closureRemaining'],before['closureRemaining'])
   self.assertLess(after['inFlight'][token]['lifecycle'],M.DIAGNOSTIC_TAIL_BYTES)
   self.assertEqual(after['remaining']['lifecycle'],before['remaining']['lifecycle'])
   self.assertTrue(trace.flushed);self.assertTrue(writer.flushed)
   with self.assertRaisesRegex(RuntimeError,'NO_SECOND_FLUSH'):trace.flush(budget,budget.evidence/'reports/hosthealth-ipc-client.bin')
 def test_no_enrollment_after_capture_failure_or_foreign_binding(self):
  with D.funded()as(budget,device):
   owner_for(budget)
   foreign={**binding(budget),'evidenceRoot':'/other/case'}
   with self.assertRaisesRegex(ValueError,'EXACT_SOURCE_CASE_ENDPOINT'):
    T.TraceRing('client',foreign,budget.evidence/'guardian/health.sock',(1,2),candidate=D.CID,budget=budget)
   trace=T.TraceRing('client',binding(budget),budget.evidence/'guardian/health.sock',(1,2),candidate=D.CID)
   active=trace.begin('a'*32,'SYNTHETIC_OS_CALL');trace.finish(active,RuntimeError('SYNTHETIC_FAILURE'))
   with self.assertRaisesRegex(ValueError,'BEFORE_FIRST_OBSERVATION'):budget.enroll_diagnostic_producer(trace)
   budget.begin_failure_drain(RuntimeError('SYNTHETIC_GLOBAL_FAILURE'))
   with self.assertRaisesRegex(ValueError,'DRAIN_LOCAL_FAILURE_STICKY|DRAIN_FAILURE_NO_NORMAL_IO'):
    T.TraceRing('client',binding(budget),budget.evidence/'guardian/health.sock',(1,2),candidate=D.CID,budget=budget)
 def test_inflight_ring_is_not_exported_or_retried(self):
  with D.funded()as(budget,device):
   owner_for(budget);trace=T.TraceRing('client',binding(budget),budget.evidence/'guardian/health.sock',(1,2),candidate=D.CID,budget=budget)
   slot=trace.begin('a'*32,'SYNTHETIC_INFLIGHT');budget.begin_failure_drain(RuntimeError('SYNTHETIC_PRIMARY'))
   path=budget.evidence/'reports/hosthealth-ipc-client.bin'
   try:
    with self.assertRaisesRegex(RuntimeError,'INFLIGHT_MUST_JOIN_BEFORE_EXPORT'):trace.flush(budget,path)
    self.assertFalse(path.exists());self.assertFalse(trace.flushed)
   finally:trace.finish(slot,RuntimeError('FIXTURE_END_ONLY_NOT_RETRY'))
 def test_actual_fail_case_joins_captured_workers_before_one_export(self):
  with D.funded()as(budget,device):
   owner=owner_for(budget);budget.prepare_directory('external_task',budget.evidence/'reports')
   ring=T.client_ring(binding(budget),budget.evidence/'guardian/health.sock',(1,2),budget=budget)
   started=threading.Event();stop=threading.Event();joined=[]
   def capture():
    slot=ring.begin('b'*32,'SYNTHETIC_INFLIGHT_OS_REQUEST');slot.mark('begin');started.set();stop.wait(2);slot.mark('exchange_end');ring.finish(slot,RuntimeError('SYNTHETIC_REVOKED_REQUEST'))
   thread=threading.Thread(target=capture);thread.start();self.assertTrue(started.wait(1))
   def close_writer():
    thread.join(1)
    if thread.is_alive():raise RuntimeError('FIXTURE_WORKER_DID_NOT_JOIN')
    joined.append(True);return {'scope':'NO_PRODUCT_WRITER_IN_THIS_COMPONENT'}
   writer=types.SimpleNamespace(begin_close=stop.set,closed=False,stage_trace=types.SimpleNamespace(flushed=False),close=close_writer)
   resources=types.SimpleNamespace(manifest={'simulationOnly':True},children={},outputs={},closure=None,_completed_closure=None,budget=budget,scene_pipe=None)
   owner.case={'writer':writer,'uiDriver':None,'companion':None,'resources':resources,'native':types.SimpleNamespace(close=lambda:None),'monitor':types.SimpleNamespace(close_failed=lambda error:None),'device':device,'APStarted':False}
   try:
    result=owner.fail_case(RuntimeError('SYNTHETIC_PRIMARY'))
    self.assertTrue(joined);self.assertFalse(thread.is_alive());self.assertTrue(ring.flushed,result['secondaryErrors'])
    terminal=json.loads((budget.evidence/'reports/owner-terminal.json').read_bytes())
    self.assertFalse(terminal['flightAcceptance']);self.assertFalse(terminal['normalCompletedClosureClaimed'])
    self.assertEqual(result['primaryFailure'],'SYNTHETIC_PRIMARY')
    with self.assertRaisesRegex(RuntimeError,'DRAIN_SEALED'):ring.begin('c'*32,'NO_POST_CLOSE_NETWORK_QUERY')
   finally:
    stop.set();thread.join(1)
    with T._registry_lock:T._rings.clear()
 def test_late_finalization_fault_after_normal_tail_release_never_refills_or_overwrites(self):
  with D.funded()as(budget,device):
   owner=owner_for(budget);owner.closed=True;owner.guardian_close_result={'normalSDKAndGuardianExitZero':True}
   # Explicit ALREADY_CLOSED_PRODUCERS_DATA: no normal SDK/flight qualification
   # is inferred. The actual release + late-fault control flow is exercised.
   with budget._locked():
    state=budget._state();state['phase']='NORMAL_DRAIN';state['normalDrain']={'rootPID':os.getpid(),'slot':budget.evidence.name,'release':D.CID,'sourceIdentity':state['sourceIdentity'],'grantedHostNs':time.monotonic_ns(),'enrolled':{},'chargedBytesByOwner':{},'logicalBytesByOwner':{}};budget._save(state)
   terminal=budget.evidence/'reports/owner-terminal.json'
   raw=M.encoded({'status':'SYNTHETIC_NORMAL_FILE_DATA_NOT_ACCEPTANCE','flightAcceptance':False,'normalCompletedClosureClaimed':True})
   budget.write('closure',terminal,raw,closing=True);before=budget.snapshot();token=before['diagnosticTail']['lease']
   with patch.object(MC,'finalize',side_effect=OSError('SYNTHETIC_FINALIZATION_AFTER_RELEASE')):
    with self.assertRaisesRegex(OSError,'FINALIZATION_AFTER_RELEASE'):owner._finalize_after_tail()
   after=budget.snapshot();self.assertEqual(terminal.read_bytes(),raw)
   self.assertEqual(after['phase'],'FAILURE_DRAIN');self.assertTrue(after['diagnosticTail']['released'])
   self.assertNotIn(token,after['inFlight'])
   self.assertEqual(after['remaining']['lifecycle'],before['remaining']['lifecycle']+M.DIAGNOSTIC_TAIL_BYTES)
   self.assertEqual(before['closureRemaining']-after['closureRemaining'],4096)
   records=list(budget.root.glob('failure-*'));self.assertEqual(len(records),1)
   record=json.loads(records[0].read_bytes());self.assertFalse(record['detail']['normalAcceptanceClaimed'])
   self.assertFalse(record['detail']['diagnosticTailRefilled'])

if __name__=='__main__':unittest.main()
