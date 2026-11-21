"""Actual publisher/cold-cut tests; OS-result fixtures are NOT SDK acceptance."""
from pathlib import Path
from types import SimpleNamespace
from contextlib import contextmanager,ExitStack
from unittest.mock import patch
import hashlib,importlib,json,os,random,sys,tempfile,unittest
HERE=Path(__file__).parent;AREA=HERE.parent;ROOT=AREA.parents[2]
BASE=AREA/'runtime/source'
sys.path[:0]=[str(BASE),str(ROOT)]
S=importlib.import_module('planning.betasimrc02.runtime-loader16.funding_scope')
A=importlib.import_module('planning.betasimrc02.runtime-loader16.administrative')
D=importlib.import_module('planning.betasimrc02.runtime-loader16.diagnostic_pack')
L=importlib.import_module('planning.betasimrc02.runtime-loader16.lifecycle')
R=importlib.import_module('planning.betasimrc02.runtime-loader16.reader_contract')
E=importlib.import_module('planning.betasimrc02.runtime-loader16.entry_delta')
from aeris_runtime.integrated_release import roles,PACKAGE_ROOT
from aeris_runtime.audit_receipt import boundary_contract
def sha(raw):return hashlib.sha256(raw).hexdigest()

class FundingTests(unittest.TestCase):
 @contextmanager
 def fixture(self):
  with tempfile.TemporaryDirectory(prefix='scope-pub-',dir=HERE)as name,ExitStack()as stack:
   root=Path(name);envelope=root/'evidence/betasim-g3-life';home=envelope/'runtime-loader16';home.mkdir(parents=True)
   receipt=boundary_contract()['offlineReceiptRef'];original=(ROOT/receipt['path']).read_bytes();old=root/receipt['path'];old.parent.mkdir(parents=True);old.write_bytes(original)
   prior=envelope/'retained-prior.bin';pad=1019904-old.stat().st_blocks*512
   fd=os.open(prior,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600)
   try:os.ftruncate(fd,pad);os.pwrite(fd,b'P'*pad,0);os.fsync(fd)
   finally:os.close(fd)
   for obj,key,value in((L,'ROOT',root),(L,'ENVELOPE_ROOT',envelope),(L,'EVIDENCE',home),(L,'_POISONED',set()),(A,'PACK',home/'control.pack10'),(A,'RAW',{key:home/('root-'+key+'.raw10')for key in('stdout','stderr')})):
    stack.enter_context(patch.object(obj,key,value))
   stack.enter_context(patch.dict(os.environ,{'AERIS_CANDIDATE_SHA256':'a'*64,'AERIS_REPOSITORY_ROOT':str(ROOT)}))
   self.assertEqual(L.physical(envelope),1019904)
   yield root,home
 def intent(self,root,role):
  selected=roles()[role];source=sha(E.controller_source().read_bytes());reports=root/'evidence/betarc01/reports';reports.mkdir(parents=True,exist_ok=True)
  host={'format':'aeris-runtimeloader16-root-host-qualification','version':1,'candidateSHA256':'a'*64,'role':role,'slot':selected['slot'],'adminSourceSHA256':source,'selectedModuleOriginVerified':True,'status':'SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED','automaticRetry':False,'authorityRestorable':False,'flightAcceptance':False,'admission':{'diskWholeAdmitted':True,'artifactWholeAdmitted':True,'metadataSourceInventoryAdmitted':True},'dispatchInput':{'role':role,'candidate':'a'*64}}
  path=reports/('runtimeloader16-'+role+'-host01.json');raw=A.canonical(host);path.write_bytes(raw);href={'path':str(path),'bytes':len(raw),'sha256':sha(raw)}
  auth={'format':'aeris-h13-root-role-execution-authorization','version':1,'status':'ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE','candidateSHA256':'a'*64,'role':role,'slot':selected['slot'],'rolePlanSHA256':sha((PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()),'userResumedActualExecution':True,'automaticRetry':False,'authorityRestorable':False,'hostQualificationRef':href}
  path=reports/('runtimeloader16-'+role+'-authorization01.json');raw=A.canonical(auth);path.write_bytes(raw);aref={'path':str(path),'bytes':len(raw),'sha256':sha(raw)}
  argv=E.supervisor_build_argv(SimpleNamespace(role=role,candidate='a'*64),selected,root/'evidence/nativejournal17/candidates'/('a'*64),aref)
  value={'kind':'intent','version':1,'role':role,'candidate':'a'*64,'argvSHA256':sha(A.canonical(argv)),'argvSourceRef':href,'authorizationRef':aref,'adminSourceSHA256':source,'maximumSeconds':600,'captureBoundBytes':131072,'phaseEligibility':{},'rawStart':A.offsets(),'startedHostNs':123456789}
  return A.open_journal().append('intent',A.canonical(value),role=role,encoded_limit=2048)
 def result(self,role,out=b'',err=b'',failed=False):
  start=A.offsets()
  for key,raw in(('stdout',out),('stderr',err)):
   for at in range(0,len(raw),4096):A.append_raw(key,raw[at:at+4096],start=start,role_encoded_bytes=0,expected_offset=start[key]+at)
  value={'kind':'result','version':1,'role':role,'candidate':'a'*64,'status':'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'if failed else'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE','runtimeFailureObserved':failed,'rootPID':993501,'rootExit':1 if failed else 0,'durationNs':12345678,'wrapperFailure':None,'originalCaptureComplete':True,'flightAcceptance':False,'raw':A.raw_reference(start,{'stdout':out,'stderr':err})}
  raw=A.failure_result_bytes(value);A.open_journal().append('result',raw,role=role,failure=failed)
 def cut(self):return D.administrative_cut(allocated=L.physical(L.ENVELOPE_ROOT))
 def test_math_scope_and_raw_context_bound(self):
  p=S.initial_funding(1019904);self.assertTrue(p['admitted']);self.assertEqual(p['projectedBytes'],1152*1024)
  self.assertFalse(S.initial_funding(1019905)['admitted'])
  self.assertLessEqual(len(S.canonical(S.context('a'*64,'b'*64,'c'*64)))+64,512)
  for role in('native-gate','polygon','unused-maintenance','integrated','ap-observation'):
   with self.assertRaisesRegex(ValueError,'NOT_FUNDED'):S.require_funded_role(role)
   with self.assertRaises(ValueError):E.before_supervisor('fresh-install',role)
 def test_normal_three_role_publication_cold_replay_then_stop(self):
  with self.fixture()as(root,home):
   self.assertEqual(self.cut()['futureBytes'],156*1024)
   for role in S.funded_roles():
    self.intent(root,role);cut=self.cut();self.assertTrue(cut['capacityAdmitted']);self.assertEqual(cut['phase'],'PENDING_INTENT_MATERIALIZED_NOT_AUTHORITY')
    self.result(role);cut=self.cut();self.assertTrue(cut['capacityAdmitted'])
   self.assertTrue(cut['cohortComplete']);self.assertFalse(cut['admitted']);self.assertEqual(cut['futureBytes'],8192)
   self.assertEqual(A.progress(A.open_journal()),list(S.funded_roles()))
   A.final_record_once({'format':'MOCK_COHORT_RESULT_NOT_SDK_ACCEPTANCE','candidateSHA256':'a'*64,'flightAcceptance':False})
   self.assertLessEqual(L.physical(L.ENVELOPE_ROOT),L.LIMIT)
 def test_failure_every_role_retains_full128k_and_final_within_cap(self):
  rng=random.Random(150031)
  for index in range(3):
   with self.subTest(failure=index),self.fixture()as(root,home):
    for role in S.funded_roles()[:index]:self.intent(root,role);self.result(role)
    role=S.funded_roles()[index];self.intent(root,role);left=rng.randbytes(65535);right=rng.randbytes(65537);self.result(role,left,right,True)
    self.assertEqual(A.RAW['stdout'].read_bytes(),left);self.assertEqual(A.RAW['stderr'].read_bytes(),right)
    cut=self.cut();self.assertFalse(cut['admitted']);self.assertTrue(cut['capacityAdmitted']);self.assertEqual(cut['oldEvidenceCreditBytes'],0)
    A.final_failure_once('MOCK_OS_FAILURE_NO_SDK_ACCEPTANCE');self.assertLessEqual(L.physical(L.ENVELOPE_ROOT),L.LIMIT)
    with self.assertRaises(ValueError):A.progress(A.open_journal())
    with self.assertRaises(ValueError):A.final_failure_once('NO_RETRY')
 def test_scope_widening_and_unknown_tail_stop_before_more_publication(self):
  with self.fixture()as(root,home):
   journal=A.open_journal()
   with self.assertRaises(ValueError):journal.append('intent',b'outside',role='native-gate')
   with self.assertRaises(ValueError):journal.append('history',b'outside',role='fresh-install')
   self.assertFalse(A.PACK.exists())
   self.intent(root,'fresh-install');L.write_new(A.RAW['stderr'],b'unknown-output',expected_offset=0)
   cut=self.cut();self.assertFalse(cut['admitted']);self.assertIn('PENDING_OUTPUT_UNCONFIRMED_STOP',cut['blockers'])
   raw=A.PACK.read_bytes();A.PACK.write_bytes(raw[:-1])
   with self.assertRaises(ValueError):self.cut()
 def test_partial_write_preserves_primary_prefix_and_poison(self):
  with self.fixture()as(root,home):
   path=A.RAW['stderr'];L.write_new(path,b'original-',expected_offset=0)
   real=os.pwrite;hits=[];primary=OSError('mock-OS-partial-uncertain')
   def partial(fd,raw,offset):
    if os.fstat(fd).st_ino==path.stat().st_ino:
     if hits:raise primary
     hits.append(1);return real(fd,raw[:3],offset)
    return real(fd,raw,offset)
   with patch.object(L.os,'pwrite',side_effect=partial):
    with self.assertRaises(OSError)as caught:L.write_new(path,b'observed-tail',append=True,expected_offset=9)
   self.assertIs(caught.exception,primary);saved=path.read_bytes();self.assertTrue(saved.startswith(b'original-'))
   with self.assertRaisesRegex(ValueError,'POISONED'):L.write_new(path,b'retry',append=True,expected_offset=len(saved))
   self.assertEqual(path.read_bytes(),saved)
   with self.assertRaises(ValueError):self.cut()

if __name__=='__main__':unittest.main()
