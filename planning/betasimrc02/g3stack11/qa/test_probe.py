"""Injected observational boundaries, not natural timeout reproductions."""
from collections import deque
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import hashlib,io,json,os,sys,tempfile,threading,time,unittest
from . import capture as C

class NoLock:
 def __enter__(self):raise AssertionError('observer acquired writer lock')
 def acquire(self,*a,**k):raise AssertionError('observer acquired writer lock')

def fake_queue(thread):
 trace=SimpleNamespace(stats={},active={},rows=deque(),total=0,first_failure=None,failure=None,lock=NoLock())
 return SimpleNamespace(thread=thread,budget=SimpleNamespace(evidence=C.HERE/'unit-case'),
  _stack11_role='unit-observer-only',_stack11_metrics={'_get':{},'_emit':{}},queue_scheduler=SimpleNamespace(clock=900.,next=None,original=[]),
  produced=3,committed=2,total_bytes=21,committed_bytes=14,q=SimpleNamespace(queue=deque([(3,b'unit')])),
  permits=63,acquiring={},pending_permits={3:object()},credits_frozen=False,done=threading.Event(),
  flush_requested=threading.Event(),failure=None,writer_failure=None,failure_pending=None,
  trace=trace,last_member_ref={'physicalBytes':128},lock=NoLock(),permit_lock=NoLock())

class ProbeUnitTests(unittest.TestCase):
 def test_injected_join_timeout_observes_all_threads_progress_and_forwards_30_8(self):
  stop=threading.Event();subject=threading.Thread(target=stop.wait,name='stack11-unit-subject');subject.start()
  self.addCleanup(lambda:(stop.set(),subject.join(1)))
  probe=C.Probe('unit-not-natural-timeout');q=fake_queue(subject);probe.queues.append(q)
  original=threading.Thread.join;calls=[];base=time.monotonic_ns()
  def join(thread,timeout=None):
   if thread is subject:calls.append(timeout);return None # Explicit injected timeout boundary.
   return original(thread,timeout)
  def clock():return base+(21_000_000_000 if threading.current_thread().name=='stack11-progress'else 0)
  with patch.object(C.time,'monotonic_ns',side_effect=clock):probe.join(join,subject,30)
  self.assertEqual(calls,[30]);self.assertEqual(len(probe.captures),1)
  captured=probe.captures[0];self.assertTrue(captured['allPythonThreadStacksCaptured'])
  self.assertIn(subject.ident,{row['threadID']for row in captured['threadStacks']})
  labels=[x['label']for x in probe.events]
  self.assertEqual(set(labels),{'join30-progress-10','join30-progress-20','join30-enter'})
  self.assertLess(labels.index('join30-progress-10'),labels.index('join30-progress-20'))
  self.assertEqual(captured['queues'][0]['pendingPermits'],1)
  probe.join(join,subject,8);self.assertEqual(calls,[30,8])
  self.assertEqual(len(probe.captures),1,'cleanup join8 must not create a natural timeout capture')
 def test_failure_snapshot_precedes_original_cleanup(self):
  order=[];probe=C.Probe('unit-failure-order');original=probe.observation
  def observed(*a,**k):order.append('capture');return original(*a,**k)
  probe.observation=observed
  class Injected(unittest.TestCase):
   def runTest(self):
    self.addCleanup(lambda:order.append('cleanup'));self.fail('injected unit assertion; no natural timeout')
  result=C.Result(probe);Injected().run(result)
  self.assertEqual(order,['capture','cleanup']);self.assertEqual(len(result.failures),1)
  self.assertTrue(probe.captures[0]['allPythonThreadStacksCaptured'])
 def test_lockfree_snapshot_does_not_take_any_writer_lock(self):
  probe=C.Probe('unit-lockfree');thread=threading.current_thread();q=fake_queue(thread)
  q.budget.snapshot=lambda:(_ for _ in()).throw(AssertionError('observer read locked ledger'))
  state=probe.state(q);self.assertEqual((state['produced'],state['committed']),(3,2))
  self.assertEqual(state['virtualClock']['hex'],(900.).hex())
 def test_source_manifest_and_tamper_refusal_without_old_file_mutation(self):
  with tempfile.TemporaryDirectory(prefix='unit-source-',dir=C.HERE)as tmp:
   base=Path(tmp);source=base/'runtime/source/aeris_runtime';(source/'assets').mkdir(parents=True);(base/'qa').mkdir()
   data=b'unit source only\n';pins=b'{}\n';(source/'unit.py').write_bytes(data);(source/'assets/pipeline-writer-pins.json').write_bytes(pins)
   (base/'qa/test_audit_writer.py').write_bytes(b'unit');(base/'qa/stream_fixture.py').write_bytes(b'unit')
   manifest=json.dumps({'sourceSHA256':{'aeris_runtime/unit.py':hashlib.sha256(data).hexdigest()}},sort_keys=True).encode();(base/'source-manifest-revision01.json').write_bytes(manifest)
   with patch.object(C,'BASE',base),patch.object(C,'MANIFEST_SHA',hashlib.sha256(manifest).hexdigest()),patch.object(C,'PINS_SHA',hashlib.sha256(pins).hexdigest()),patch.object(C,'TEST_SHA',hashlib.sha256(b'unit').hexdigest()),patch.object(C,'FIXTURE_SHA',hashlib.sha256(b'unit').hexdigest()):
    self.assertEqual(C.source_identity()['verifiedSourceFiles'],1)
    (source/'unit.py').write_bytes(b'tampered')
    with self.assertRaisesRegex(ValueError,'SOURCE_PIN'):C.source_identity()
    (source/'unit.py').write_bytes(data);(source/'assets/pipeline-writer-pins.json').write_bytes(b'bad pins')
    with self.assertRaisesRegex(ValueError,'FROZEN_PINS_SHA'):C.source_identity()
 def test_held_original_test_and_fixture_tamper_refused(self):
  with tempfile.TemporaryDirectory(prefix='unit-source-',dir=C.HERE)as tmp:
   base=Path(tmp);source=base/'runtime/source/aeris_runtime';(source/'assets').mkdir(parents=True);(base/'qa').mkdir()
   pins=b'unit pins';(source/'assets/pipeline-writer-pins.json').write_bytes(pins)
   test=base/'qa/test_audit_writer.py';fixture=base/'qa/stream_fixture.py';test.write_bytes(b'held test');fixture.write_bytes(b'held fixture')
   manifest=b'{"sourceSHA256":{}}';(base/'source-manifest-revision01.json').write_bytes(manifest)
   with patch.object(C,'BASE',base),patch.object(C,'MANIFEST_SHA',hashlib.sha256(manifest).hexdigest()),patch.object(C,'PINS_SHA',hashlib.sha256(pins).hexdigest()),patch.object(C,'TEST_SHA',hashlib.sha256(b'held test').hexdigest()),patch.object(C,'FIXTURE_SHA',hashlib.sha256(b'held fixture').hexdigest()):
    self.assertEqual(C.source_identity()['verifiedSourceFiles'],0)
    test.write_bytes(b'tampered test')
    with self.assertRaisesRegex(ValueError,'FROZEN_TEST_SHA'):C.source_identity()
    test.write_bytes(b'held test');fixture.write_bytes(b'tampered fixture')
    with self.assertRaisesRegex(ValueError,'FROZEN_FIXTURE_SHA'):C.source_identity()
 def test_identity_drift_never_returns_exit_zero(self):
  from planning.betasimrc02.g3store10.qa import test_audit_writer as fixture
  class Injected:
   def __init__(self,*a):pass
   def run(self,result):result.testsRun=1
  output=io.StringIO()
  with patch.object(C,'source_identity',side_effect=[{'unitOnly':'before'},{'unitOnly':'after'}]),patch.object(fixture,'AuditWriterQA',Injected),patch('sys.stdout',output):code=C.run('unit-post-run-source-drift')
  value=json.loads(output.getvalue());self.assertTrue(value['testPassed']);self.assertFalse(value['sourcePreserved']);self.assertEqual(code,1)
 def test_original_failure_text_cannot_exceed_capture_stdout_bound(self):
  from planning.betasimrc02.g3store10.qa import test_audit_writer as fixture
  class Injected:
   def __init__(self,*a):pass
   def run(self,result):result.testsRun=1;result.failures=[(self,'x'*100000)]
  output=io.StringIO()
  with patch.object(C,'source_identity',return_value={'unitOnly':True}),patch.object(fixture,'AuditWriterQA',Injected),patch('sys.stdout',output):C.run('unit-output-bound')
  raw=output.getvalue().encode();self.assertLessEqual(len(raw),C.MAX_STDOUT)
  value=json.loads(raw);self.assertFalse(value['testPassed']);self.assertFalse(value['captureComplete'])
 def test_fixture_stdout_stderr_are_bounded_captured_not_mixed_with_json(self):
  from planning.betasimrc02.g3store10.qa import test_audit_writer as fixture
  class Injected:
   def __init__(self,*a):pass
   def run(self,result):
    result.testsRun=1;sys.stdout.write('fixture stdout\n');sys.stderr.write('fixture stderr'*10000)
  output=io.StringIO();errors=io.StringIO()
  with patch.object(C,'source_identity',return_value={'unitOnly':True}),patch.object(fixture,'AuditWriterQA',Injected),patch('sys.stdout',output),patch('sys.stderr',errors):C.run('unit-stderr-bound')
  value=json.loads(output.getvalue());self.assertEqual(errors.getvalue(),'')
  self.assertEqual(value['fixtureIO']['stderr']['observedBytes'],len(('fixture stderr'*10000).encode()))
  self.assertLessEqual(value['fixtureIO']['stderr']['retainedPrefixBytes'],4096);self.assertFalse(value['captureComplete'])

if __name__=='__main__':unittest.main()
