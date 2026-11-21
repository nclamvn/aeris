"""Publisher/resource mocks, not Android or execution authority qualification."""
from pathlib import Path
from contextlib import contextmanager,ExitStack
from unittest.mock import patch
import base64,hashlib,importlib,json,os,random,sys,tempfile,threading,unittest
HERE=Path(__file__).parent;AREA=HERE.parent;ROOT=AREA.parents[2]
sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
P='planning.betasimrc02.runtime-genesis17.'
L=importlib.import_module(P+'lifecycle');A=importlib.import_module(P+'administrative');D=importlib.import_module(P+'diagnostic_pack');S=importlib.import_module(P+'funding_scope')
class PublisherTests(unittest.TestCase):
 @contextmanager
 def fixture(self):
  with tempfile.TemporaryDirectory(prefix='genesis-pub-',dir=HERE)as name,ExitStack()as stack:
   root=Path(name);envelope=root/'evidence/betasim-g3-life';envelope.mkdir(parents=True);home=envelope/'runtime-genesis17'
   old=envelope/'retained.bin';old.write_bytes(b'P'*1024000)
   for obj,key,value in((L,'ROOT',root),(L,'ENVELOPE_ROOT',envelope),(L,'EVIDENCE',home),(L,'TERMINAL',envelope/'runtime-genesis17-terminal.json'),(L,'_COHORT_BINDING',None),(L,'_ATTEMPT_BINDING',None),(L,'_POISONED',set()),(A,'PACK',home/'control.pack10'),(A,'RAW',{k:home/('root-'+k+'.raw10')for k in('stdout','stderr')})):
    stack.enter_context(patch.object(obj,key,value))
   stack.enter_context(patch.dict(os.environ,{'AERIS_CANDIDATE_SHA256':'a'*64}))
   self.assertEqual(L.physical(envelope),1024000);self.assertFalse(home.exists())
   L.arm_attempt('a'*64) # Explicit publisher-only funded mock lifetime, not actor qualification.
   yield root,home
 def terminal(self,extra=None):
  return {'candidateSHA256':'a'*64,'flightAcceptance':False,'status':'MOCK_FAILURE_NOT_ACCEPTANCE',**(extra or{})}
 def test_absent_genesis_normal_requires_explicit_binding(self):
  with self.fixture()as(root,home):
   with self.assertRaises((ValueError,FileNotFoundError)):L.write_new(A.RAW['stdout'],b'not-yet')
   self.assertFalse(home.exists());proof=L.initialize_cohort('a'*64);self.assertTrue(proof['genesisDurable'])
   L.write_new(A.RAW['stdout'],b'original',expected_offset=0)
   with self.assertRaises(ValueError):L.initialize_cohort('a'*64)
   # A cold restart must never adopt a directory as a fresh writer grant.
   with patch.object(L,'_COHORT_BINDING',None):
    with self.assertRaises(ValueError):L.write_new(A.RAW['stdout'],b'retry',append=True,expected_offset=8)
   self.assertEqual(A.RAW['stdout'].read_bytes(),b'original')
 def test_terminal_without_genesis_and_no_retry(self):
  with self.fixture()as(root,home):
   A.final_record_once(self.terminal());self.assertFalse(home.exists());self.assertTrue(L.TERMINAL.is_file())
   with self.assertRaises(ValueError):A.final_record_once(self.terminal())
   with self.assertRaises(ValueError):L.initialize_cohort('a'*64)
   self.assertLessEqual(L.physical(L.ENVELOPE_ROOT),L.LIMIT)
 def test_mkdir_fsync_uncertainty_remains_inert_and_terminal_available(self):
  with self.fixture()as(root,home):
   primary=OSError('source-mkdir-fsync-uncertain');real=os.fsync
   def fail(fd):
    if home.exists()and os.fstat(fd).st_ino==home.stat().st_ino:raise primary
    return real(fd)
   with patch.object(L.os,'fsync',side_effect=fail):
    with self.assertRaises(OSError)as caught:L.initialize_cohort('a'*64)
   self.assertIs(caught.exception,primary);self.assertIsNone(L._COHORT_BINDING)
   with self.assertRaises(ValueError):L.initialize_cohort('a'*64)
   A.final_record_once(self.terminal({'failure':A.source_failure(primary)}));self.assertTrue(L.TERMINAL.exists())
 def test_full_entropy_failure_physical140_plus_terminal8(self):
  with self.fixture()as(root,home):
   L.initialize_cohort('a'*64);rng=random.Random(17004);ctx=S.context('a'*64,'b'*64,'c'*64)
   # Deliberately near-bound codec DATA, not fabricated H13/OS acceptance.
   journal=D.Journal(A.PACK,ctx,publish=L.write_new)
   intent=D.canonical({'framingFixture':base64.b64encode(rng.randbytes(2500)).decode()})
   # The source bound rejects oversized intent before any pack bytes.
   with self.assertRaises(ValueError):journal.append('intent',intent,role='fresh-install')
   self.assertFalse(A.PACK.exists())
   intent=D.canonical({'framingFixture':base64.b64encode(rng.randbytes(1500)).decode()});journal.append('intent',intent,role='fresh-install')
   raw=rng.randbytes(131072);start=A.offsets()
   for key,body in(('stdout',raw[:1]),('stderr',raw[1:])):
    for at in range(0,len(body),4096):A.append_raw(key,body[at:at+4096],start=start,role_encoded_bytes=2048,expected_offset=at)
   result=D.canonical({'failureFramingFixture':base64.b64encode(rng.randbytes(3000)).decode()});self.assertLessEqual(len(result),4096)
   journal.append('result',result,role='fresh-install',failure=True)
   self.assertEqual(D.decode(A.PACK.read_bytes(),expected_context=ctx)['rows'][-1]['raw'],result)
   self.assertEqual(A.RAW['stdout'].read_bytes()+A.RAW['stderr'].read_bytes(),raw)
   self.assertEqual(L.physical(home),140*1024)
   terminal=self.terminal({'encodingFixture':base64.b64encode(rng.randbytes(4800)).decode()});A.final_record_once(terminal)
   self.assertEqual(L.TERMINAL.stat().st_blocks*512,8192)
   self.assertEqual(L.physical(L.ENVELOPE_ROOT),1024000+148*1024);self.assertLessEqual(L.physical(L.ENVELOPE_ROOT),L.LIMIT)
 def test_primary_predicate_not_str_and_partial_terminal_poison(self):
  class Evil(ValueError):
   def __str__(self):raise AssertionError('must not format custom exception')
  with self.fixture()as(root,home):
   primary=Evil('ORIGINAL_SOURCE_PREDICATE');p=A.source_failure(primary)
   self.assertEqual(base64.b64decode(p['prefixBase64']),b'ORIGINAL_SOURCE_PREDICATE');self.assertTrue(p['primitiveArgumentCaptured'])
   real=os.pwrite;calls=[];uncertain=OSError('partial-terminal-uncertain')
   def partial(fd,raw,offset):
    if calls:raise uncertain
    calls.append(1);return real(fd,raw[:7],offset)
   with patch.object(L.os,'pwrite',side_effect=partial):
    with self.assertRaises(OSError)as caught:A.final_record_once(self.terminal({'failure':p}))
   self.assertIs(caught.exception,uncertain);before=L.TERMINAL.read_bytes()
   with self.assertRaises(ValueError):A.final_record_once(self.terminal())
   self.assertEqual(L.TERMINAL.read_bytes(),before)
 def test_funding_exclusive_peak_and_unknown_member_refusal(self):
  self.assertEqual(S.funded_roles(),('fresh-install',));p=S.initial_funding(1024000)
  self.assertTrue(p['admitted']);self.assertEqual(p['futurePhysicalBytes'],148*1024)
  self.assertFalse(S.initial_funding(L.LIMIT-148*1024+1)['admitted'])
  with self.fixture()as(root,home):
   L.initialize_cohort('a'*64)
   with self.assertRaises(ValueError):L.write_new(home/'foreign.json',b'not source-owned')
   with self.assertRaises(ValueError):L.write_terminal('b'*64,D.canonical(self.terminal()))
if __name__=='__main__':unittest.main()
