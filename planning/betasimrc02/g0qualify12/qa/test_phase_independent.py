"""Independent preactor fencing; closed-history/source gate are explicit fixtures.

The real session, Python audit hook, marker writer, fsync and formatter execute.
Only the already-closed history/source proof and OS output sink are fixtures.
These tests grant no candidate, original-history or actor qualification.
"""
from pathlib import Path
import hashlib,io,json,os,subprocess,sys,tempfile,unittest
from unittest.mock import patch
from planning.betasimrc02.g0qualify12 import history_phase as P
from .core_fixture import B

class PhaseIndependentQA(unittest.TestCase):
 def test_actual_nine_file_eligibility_before_and_after_enter_without_source_stub(self):
  # This proves only this helper's source eligibility. Final full-graph and
  # candidate/actor admission remain separate gates, not fixture conclusions.
  graph={'pins':{str((P.HERE/name).relative_to(P.ROOT)):hashlib.sha256((P.HERE/name).read_bytes()).hexdigest()for name in('history_phase.py','root.py','history.py','lifecycle.py','administrative.py','run_role.py','admission.py','reader_contract.py','profile.py')}}
  old_owner=P._OWNER_PID;old_active=P._ACTIVE;P._OWNER_PID=None;P._ACTIVE=None;s=None
  try:
   self.assertTrue(P.support_contract(graph)['supported'])
   s=P._Session('fresh-install','a'*64).enter();self.assertTrue(P.support_contract(graph)['supported']);s.bind(graph);s.begin_history(s.role);self.assertTrue(P.support_contract(graph)['supported'])
   old_thread=s.thread;s.thread+=1
   try:self.assertFalse(P.support_contract(graph)['supported'])
   finally:s.thread=old_thread
   with patch.object(P,'MARKER_BYTES',8192):self.assertFalse(P.support_contract(graph)['supported'])
   self.assertTrue(P.support_contract(graph)['supported'])
  finally:
   if s is not None:s.audit_active=False;s.restore()
   P._OWNER_PID=old_owner;P._ACTIVE=old_active
 def fixture(self):
  home=Path(tempfile.mkdtemp(prefix='qualify12-phase-',dir=Path(__file__).parent))
  self.addCleanup(__import__('shutil').rmtree,home)
  root_patch=patch.object(P,'ROOT',home);root_patch.start();self.addCleanup(root_patch.stop)
  old_owner=P._OWNER_PID;P._OWNER_PID=None
  s=P._Session('fresh-install','a'*64)
  sink=io.BytesIO();s.original_err=io.TextIOWrapper(sink,encoding='utf-8');s.err=P._Capture(s,'stderr',s.original_err)
  s.enter()
  def close():
   s.audit_active=False;s.restore();P._ACTIVE=None;P._OWNER_PID=old_owner
  self.addCleanup(close)
  return s,home,sink
 def test_real_audit_hook_refuses_before_fork_or_profile_mkdir(self):
  s,home,sink=self.fixture()
  with patch.object(subprocess,'_fork_exec',side_effect=AssertionError('OS spawn boundary reached'))as spawned:
   with self.assertRaisesRegex(ValueError,'PREACTOR_RUNTIME_PROCESS_FORBIDDEN'):
    subprocess.Popen([sys.executable,'-c','raise SystemExit(0)'])
   spawned.assert_not_called()
  with self.assertRaisesRegex(ValueError,'PROFILE_CREATION_BEFORE_HANDOFF'):(home/'.local').mkdir()
  self.assertFalse((home/'.local').exists())
  s.phase='CONSUMED'
  with self.assertRaisesRegex(ValueError,'HISTORY_REENTRY_AFTER_HANDOFF'):
   s._audit('subprocess.Popen',(sys.executable,[sys.executable,'-I','-B',str(P.HERE/'history.py'),'--child'],None,None))
 def test_genuine_marker_fsync_success_and_uncertainty_fence(self):
  # The fixture is explicitly a closed-history state, not a forged source PASS.
  import aeris_runtime.pipeline_contract as C
  for fail in(False,True):
   with self.subTest(failed_consumed_fsync=fail):
    s,home,sink=self.fixture();s.graph={'pins':{}};s.phase='HISTORY_CLOSED';s.history_ref={'fixtureClosedHistory':True};s.retirement={'fixtureNoProcess':True}
    handoff,consumed=s.marker_paths();fsync=P.os.fsync;primary=OSError('independent consumed fsync uncertainty');hits=[]
    def actual_fsync(fd):
     if fail and consumed.exists()and os.fstat(fd).st_ino==consumed.stat().st_ino and not hits:hits.append(True);raise primary
     return fsync(fd)
    with patch.object(C,'require_closed_contract',return_value={'sourcePinsSHA256':'f'*64}),patch.object(P.os,'fsync',side_effect=actual_fsync):
     if fail:
      with self.assertRaises(OSError)as got:s.consume()
      self.assertIs(got.exception,primary);self.assertEqual(s.phase,'PUBLISHING_HANDOFF')
      with self.assertRaisesRegex(ValueError,'DURABLE_HANDOFF_BEFORE_RUNTIME'):P.require_consumed(s.role,s.candidate)
     else:
      result=s.consume();self.assertEqual(s.phase,'CONSUMED');self.assertEqual(P.require_consumed(s.role,s.candidate),result)
    self.assertTrue(handoff.exists());self.assertTrue(consumed.exists());self.assertLessEqual(handoff.stat().st_blocks*512,4096);self.assertLessEqual(consumed.stat().st_blocks*512,4096)
    self.assertFalse((home/'.local').exists())
    s.audit_active=False;s.restore();P._ACTIVE=None;P._OWNER_PID=None
 def test_oversized_python_and_hostile_exception_keep_bounded_provenance(self):
  s,home,sink=self.fixture();original=('ứng'*3000).encode('utf-8')
  with self.assertRaisesRegex(ValueError,'PREACTOR_OUTPUT_UNSUPPORTED'):s.out.write(original)
  class Hostile(RuntimeError):
   def __str__(self):raise AssertionError('exception str must not run')
  code=s.fail(Hostile('ữ'*100000));self.assertEqual(code,70)
  raw=sink.getvalue();self.assertLessEqual(len(raw),8192);value=json.loads(raw)
  capture=value['capturedPythonOutput'];self.assertEqual(capture['observedBytes'],len(original));self.assertEqual(capture['observedSHA256'],hashlib.sha256(original).hexdigest());self.assertFalse(capture['prefixComplete']);self.assertFalse(value['actorsAuthorized']);self.assertFalse(value['runtimeHandoffReached']);self.assertFalse(value['cause']['prefixIsComplete'])
  with patch.object(P,'canonical',side_effect=AssertionError('JSON formatter unavailable')):fallback=P._fallback(s)
  self.assertLessEqual(len(fallback),8192);self.assertEqual(json.loads(fallback)['capturedPythonOutput'],capture)
 def test_original_root_gate_failure_and_formatter_failure_are_bounded_before_actors(self):
  # Executes the genuine Root callback. Its nonexistent candidate fails the
  # original gate naturally; no source/candidate/admission PASS is fabricated.
  from planning.betasimrc02.g0qualify12 import root as R
  home=Path(tempfile.mkdtemp(prefix='qualify12-outer-',dir=Path(__file__).parent));self.addCleanup(__import__('shutil').rmtree,home)
  sink=io.BytesIO();stream=io.TextIOWrapper(sink,encoding='utf-8');old_owner=P._OWNER_PID;old_active=P._ACTIVE;old_path=list(sys.path);old_dont=sys.dont_write_bytecode;P._OWNER_PID=None;P._ACTIVE=None;calls=[]
  def fail_formatter(session,error):
   calls.append(error);session.err.write(b'formatter-diagnostic');raise RuntimeError('injected formatter failure')
  try:
   with patch.dict(os.environ),patch.object(sys,'argv',['root.py','--candidate',str(home/'absent-candidate'),'--candidate-sha','a'*64,'--role','fresh-install']),patch.object(sys,'stderr',stream),patch.object(P._Session,'fail',fail_formatter),patch.object(subprocess,'_fork_exec',side_effect=AssertionError('No OS process may start'))as spawned:
    result=P.run_root(R._main);spawned.assert_not_called()
   self.assertEqual(result,71);self.assertEqual(len(calls),1);self.assertIsInstance(calls[0],BaseException)
   raw=sink.getvalue();self.assertLessEqual(len(raw),8192);value=json.loads(raw);self.assertEqual(value['format'],'aeris-qualify12-preactor-handler-uncertain');self.assertFalse(value['actorsAuthorized']);self.assertFalse(value['runtimeHandoffReached'])
   capture=value['capturedPythonOutput'];self.assertEqual(capture['observedBytes'],20);self.assertEqual(capture['observedSHA256'],hashlib.sha256(b'formatter-diagnostic').hexdigest());self.assertTrue(capture['prefixComplete']);self.assertFalse((home/'absent-candidate').exists())
  finally:
   if P._ACTIVE is not None:P._ACTIVE.audit_active=False;P._ACTIVE.restore()
   P._OWNER_PID=old_owner;P._ACTIVE=old_active;sys.path[:]=old_path;sys.dont_write_bytecode=old_dont

if __name__=='__main__':unittest.main()
