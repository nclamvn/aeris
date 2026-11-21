"""Actual administrative capture and publisher, with OS process/storage seams.

Only selected paths/context and the OS process are fixtures. Genuine selectors,
raw128K/container160K checks, Journal, lifecycle.write_new/fsync and final
disposition execute. Fixture history is not a new historical qualification.
"""
from pathlib import Path
from unittest.mock import patch
import contextlib,gzip,io,json,os,random,sys,tempfile,threading,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
from planning.betasimrc02.g0qualify12 import run_role as R,administrative as A,lifecycle as L,diagnostic_pack as P
from .diagnostic_decoder import decode
ORDER=list(P.ADMIN_BOUNDS)
CONTEXT={'format':'aeris-qualify12-diagnostic-context','version':1,'candidateSHA256':'a'*64,'profileSHA256':'b'*64,'roles':ORDER}

class FakeOSProcess:
 def __init__(self,out,err,code):
  self.pid=934001;self.code=code;self.done=False;self.signals=[];r,w=os.pipe();self.stdout=os.fdopen(r,'rb',buffering=0);r2,w2=os.pipe();self.stderr=os.fdopen(r2,'rb',buffering=0)
  def writer():
   try:
    for fd,raw in ((w,out),(w2,err)):
     for i in range(0,len(raw),777):os.write(fd,raw[i:i+777])
   finally:os.close(w);os.close(w2);self.done=True
  self.thread=threading.Thread(target=writer);self.thread.start()
 def poll(self):return self.code if self.done else None
 def wait(self,timeout=None):
  self.thread.join(timeout)
  if self.thread.is_alive():raise TimeoutError('fixture process stilllive')
  return self.code
 def send_signal(self,value):self.signals.append(value)

class AdminCaptureQA(unittest.TestCase):
 def run_capture(self,out,err=b'',code=0):
  tmp=tempfile.TemporaryDirectory(prefix='fixture-admin-',dir=HERE);self.addCleanup(tmp.cleanup);base=Path(tmp.name);envelope=base/'envelope';destination=envelope/'store10';destination.mkdir(parents=True)
  raw_paths={k:destination/('root-'+k+'.raw10')for k in('stdout','stderr')};patches=[patch.object(L,'ROOT',base),patch.object(L,'ENVELOPE_ROOT',envelope),patch.object(L,'EVIDENCE',destination),patch.object(A,'PACK',destination/'control.pack10'),patch.object(A,'RAW',raw_paths),patch.object(A,'context',return_value=CONTEXT)]
  for seam in patches:seam.start();self.addCleanup(seam.stop)
  from planning.betasimrc02.g0qualify12.history_phase import support_contract
  from aeris_runtime.product_inputs import CONTRACT
  eligibility=support_contract(json.loads(CONTRACT.read_bytes()));self.assertTrue(eligibility['supported'])
  argv=[sys.executable,'-I','-S','-B',str(ROOT/'planning/betasimrc02/g0qualify12/root.py')]
  journal=A.open_journal();intent={'kind':'intent','version':1,'role':ORDER[0],'candidate':'a'*64,'rawStart':A.offsets(),'scope':'OS-fixture-not-actor-authorization','phaseEligibility':eligibility,'argvSHA256':P.sha(P.canonical(argv))};journal.append('intent',P.canonical(intent),role=ORDER[0],encoded_limit=2048)
  sample=json.loads(gzip.decompress((ROOT/'evidence/betasim-g3-life/boot08/history-442122615119791/result.bundle.gz').read_bytes()));processes=[]
  def spawn(*args,**kwargs):
   A.history_append(ORDER[0],P.canonical(sample));process=FakeOSProcess(out,err,code);processes.append(process);return process
  result=R.capture_root(argv,role=ORDER[0],candidate='a'*64,maximum=600,raw_start=A.offsets(),spawn=spawn)
  self.assertEqual(len(processes),1);self.assertFalse(processes[0].thread.is_alive());self.assertEqual(processes[0].signals,[])
  self.assertEqual(raw_paths['stdout'].read_bytes()if raw_paths['stdout'].exists()else b'',out);self.assertEqual(raw_paths['stderr'].read_bytes()if raw_paths['stderr'].exists()else b'',err)
  self.assertTrue(result['originalCaptureComplete']);self.assertEqual(result['rootExit'],code)
  records=decode(A.PACK.read_bytes(),CONTEXT);self.assertEqual(json.loads(records[-1]['raw']),result)
  return result,records
 def test_normal_typed_output_uses_actual_durable_originals(self):
  raw=b'{"status":"FIXTURE_TYPED_NOT_FLIGHT"}\n';result,rows=self.run_capture(raw)
  self.assertEqual(result['status'],'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE');self.assertFalse(rows[-1]['failure']);self.assertEqual(result['raw']['stdout']['bytes'],len(raw))
 def test_traceback_nonzero_preserved_without_packaging_kill(self):
  err=(b'Traceback (most recent call last):\n'+b' fixture-primary-source-error '*70)[:1900];result,rows=self.run_capture(b'',err,1)
  self.assertEqual(result['status'],'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE');self.assertTrue(result['runtimeFailureObserved']);self.assertIsNone(result['wrapperFailure']);self.assertTrue(rows[-1]['failure']);self.assertEqual(result['raw']['stderr']['bytes'],len(err))
  with self.assertRaises(ValueError):A.progress(A.open_journal())
 def test_normal_profile_overflow_waits_for_natural_exit_keeps_all_raw(self):
  raw=P.canonical({'status':'FIXTURE_TYPED_NOT_FLIGHT','padding':random.Random(12).randbytes(1600).hex()});self.assertLess(len(raw),4096);result,rows=self.run_capture(raw)
  self.assertEqual(result['status'],'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE');self.assertEqual(result['wrapperFailure'],'NORMAL_SOURCE_ADMIN_PROFILE_BOUND');self.assertEqual(result['rootExit'],0);self.assertTrue(rows[-1]['failure'])

class AdminMainQA(unittest.TestCase):
 def test_real_inspection_main_uses_current_scope_without_writes_or_actor(self):
  output=io.StringIO()
  with patch.object(sys,'argv',[str(Path(R.__file__)),'--inspect-prefix-budget']),patch.object(sys,'path',list(sys.path)),patch.dict(os.environ,{},clear=False),patch.object(R.subprocess,'Popen',side_effect=AssertionError('actor forbidden')),patch.object(L,'write_new',side_effect=AssertionError('write forbidden')),contextlib.redirect_stdout(output):R.main()
  result=json.loads(output.getvalue());self.assertFalse(result['actorsAuthorized']);self.assertTrue(result['snapshotOnlyRuntimeGatesStillRequired']);self.assertEqual(result['hardEnvelopeBytes'],1152*1024);self.assertEqual(result['futurePhysicalBoundBytes'],236*1024)
 def test_wrong_scope_main_refuses_before_publisher_or_popen(self):
  with patch.object(sys,'argv',[str(Path(R.__file__)),'--inspect-prefix-budget']),patch.object(sys,'path',list(sys.path)),patch.object(R,'HERE',ROOT/'wrong-scope-not-created'),patch.object(A,'open_journal',side_effect=AssertionError('scope must precede journal')),patch.object(R.subprocess,'Popen',side_effect=AssertionError('actor forbidden')),patch.object(L,'write_new',side_effect=AssertionError('write forbidden')):
   with self.assertRaisesRegex(ValueError,'SINGLE_DIAGNOSTIC_SCOPE'):R.main()

if __name__=='__main__':unittest.main()
