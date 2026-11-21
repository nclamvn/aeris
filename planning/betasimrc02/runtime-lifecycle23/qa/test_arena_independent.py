"""Real arena/control publishers with OS paths rebased; no candidate authority.
Eligibility/authority refs are explicit DATA for codec/publisher components.
This does not replace actual entry/capture or full source qualification.
"""
from pathlib import Path
from contextlib import contextmanager,ExitStack
from unittest.mock import patch
import copy,hashlib,importlib,json,os,sys,tempfile,unittest
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
sys.dont_write_bytecode=True;sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
P='planning.betasimrc02.runtime-lifecycle23.'
L=importlib.import_module(P+'lifecycle');D=importlib.import_module(P+'diagnostic_pack');F=importlib.import_module(P+'factored_control');R=importlib.import_module(P+'raw_arena');S=importlib.import_module(P+'funding_scope');TD=importlib.import_module(P+'typed_diagnostic')
def sha(raw):return hashlib.sha256(raw).hexdigest()
@contextmanager
def world():
 with tempfile.TemporaryDirectory(prefix='arena23-',dir=AREA/'qa')as name:
  home=Path(name);envelope=home/'diagnostics';envelope.mkdir();retained=envelope/'retained.bin';retained.write_bytes(b'R'*1048576)
  before=(sha(retained.read_bytes()),retained.stat().st_blocks*512);assert before[1]==1048576
  with ExitStack()as stack:
   for key,value in{'ROOT':home,'ENVELOPE_ROOT':envelope,'EVIDENCE':envelope/'cohort','TERMINAL':envelope/'terminal.bin','_ATTEMPT_BINDING':None,'_COHORT_BINDING':None,'_IO_LOCK_STATE':None,'_POISONED':set()}.items():stack.enter_context(patch.object(L,key,value))
   stack.enter_context(patch.dict(os.environ,{'AERIS_CANDIDATE_SHA256':'a'*64}))
   phase={'format':'aeris-runtimelifecycle23-preactor-source-eligibility','version':1,'supported':True,'fixedAdministrativeAllocationProfile140KiB':True,'typedDiagnostic4KiBProfile':True,'typedDiagnosticProfileSHA256':sha(Path(TD.__file__).read_bytes()),'reasons':[],'sourceSHA256':'e'*64,'requiredRootAndAdminFlags':['-I','-S','-B'],'offlineAuditExecutedByRuntime':False,'preactorEmittedBytes':8192,'preactorContainerBytes':32768,'runtimeRawBytes':131072,'runtimeFailureBytes':163840,'historyFailureBytes':32768,'knownOSWritersSourceChecked':True,'originalAuthorizationSchemaUnchanged':True,'actorAuthorityGranted':False,'wholeControlPhysicalBytes':8192,'globalAndRoleRaw128KiB':True}
   ctx=S.context('a'*64,'b'*64,'c'*64);ctx['common']={'adminSourceSHA256':'d'*64,'phaseEligibility':phase}
   L.arm_attempt('a'*64);L.initialize_cohort('a'*64);journal=D.Journal(L.EVIDENCE/'control.pack10',ctx)
   yield journal
   assert before==(sha(retained.read_bytes()),retained.stat().st_blocks*512),'RETAINED_FIXTURE_MUTATED'

def intent(j,role):
 s=j.cursor;v={'kind':'intent','version':1,'role':role,'candidate':j.context['candidateSHA256'],'argvSHA256':'f'*64,'argvSourceRef':{'path':F.authority_path(L.ROOT,role,'host'),'bytes':123,'sha256':'1'*64},'authorizationRef':{'path':F.authority_path(L.ROOT,role,'authorization'),'bytes':456,'sha256':'2'*64},'adminSourceSHA256':j.context['common']['adminSourceSHA256'],'maximumSeconds':600,'captureBoundBytes':131072,'phaseEligibility':j.context['common']['phaseEligibility'],'rawStart':{'stdout':s['stdout'],'stderr':s['stderr']},'startedHostNs':123456789}
 j.append('intent',F.canonical(v),role=role);a=R.Arena(j);a.ensure();return a,dict(v['rawStart'])
def feed(a,stream,raw):
 at=0
 while at<len(raw):
  ticket=a.reserve_read(stream,min(8192,len(raw)-at));part=raw[at:at+ticket.maximum];a.accept(ticket,part);at+=len(part)
def result(j,a,start,role,out,err=b'',failed=False):
 refs=a.references(start,{'stdout':out,'stderr':err})
 v={'runtimeFailureObserved':failed,'kind':'result','version':1,'role':role,'candidate':j.context['candidateSHA256'],'status':'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'if failed else'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE','rootPID':31337,'rootExit':-15 if failed else 0,'durationNs':1234,'wrapperFailure':'ORIGINAL_RAW_CAPTURE_128K_BOUND_INCOMPLETE_PREFIX'if failed else None,'originalCaptureComplete':not failed,'flightAcceptance':False,'raw':refs}
 raw=F.canonical(v);ref=j.append('result',raw,role=role,failure=failed);assert D.read_reference(ref,expected_path=j.path,expected_context=j.context)==raw
 return v

class IndependentArenaQA(unittest.TestCase):
 def test_all_prefixes_full_legal_global_quota_and_independent_geometry(self):
  for prefix in range(8):
   with self.subTest(prefix=prefix),world()as j:
    stdout=bytearray();stderr=bytearray()
    for role in F.ROLES[:prefix]:
     a,start=intent(j,role);body=b'{"status":"ok"}\n';feed(a,'stdout',body);stdout.extend(body);result(j,a,start,role,body)
    if prefix<7:
     role=F.ROLES[prefix];a,start=intent(j,role);remaining=131072-len(stdout);left=remaining//2;right=remaining-left
     # Incompressible bytes, zero bytes, opposite-end writes and interleaving.
     out=os.urandom(left);err=b'\0'*min(33,right)+os.urandom(max(0,right-33))
     feed(a,'stderr',err[:1]);feed(a,'stdout',out[:1]);feed(a,'stderr',err[1:]);feed(a,'stdout',out[1:]);stdout.extend(out);stderr.extend(err)
     self.assertEqual(a.capacity(),0)
     with self.assertRaisesRegex(ValueError,'QUOTA_EXHAUSTED_BEFORE_READ'):a.reserve_read('stdout',1)
     v=result(j,a,start,role,out,err,True);self.assertFalse(v['originalCaptureComplete'])
    raw=(L.EVIDENCE/'raw-arena.bin').read_bytes();self.assertEqual(len(raw),131072)
    # Independent geometry oracle, not the production read_range decoder.
    self.assertEqual(raw[:len(stdout)],bytes(stdout));self.assertEqual(raw[131072-len(stderr):][::-1]if stderr else b'',bytes(stderr))
    state=D.decode(j.path.read_bytes(),expected_context=j.context);self.assertTrue(D.verify_ranges(state))
    self.assertEqual(state['completed'],list(F.ROLES[:prefix]));self.assertLessEqual(j.path.stat().st_blocks*512,8192)
    self.assertLessEqual((L.EVIDENCE/'raw-arena.bin').stat().st_blocks*512,131072)
    self.assertLessEqual(L.physical(L.EVIDENCE),136*1024);self.assertLessEqual(L.physical(L.ENVELOPE_ROOT)+4096,L.LIMIT)
    if prefix<7:
     with self.assertRaisesRegex(ValueError,'ACTIVE_OR_FAILED_RESTART_STOP'):D.decode(j.path.read_bytes(),allow_active=False)
    else:self.assertEqual(D.decode(j.path.read_bytes(),allow_active=False)['completed'],list(F.ROLES))
 def test_zero_pending_partial_and_fsync_failures_cannot_be_resumed(self):
  for kind in('ZERO_PENDING','PARTIAL','FSYNC'):
   with self.subTest(kind=kind),world()as j:
    a,start=intent(j,F.ROLES[0]);ticket=a.reserve_read('stdout',8);arena=a.path
    if kind!='ZERO_PENDING':
     write=os.pwrite;sync=os.fsync;primary=OSError('INJECTED_ARENA_'+kind);seen=[]
     def own(fd):return arena.exists()and os.fstat(fd).st_ino==arena.stat().st_ino
     def partial(fd,raw,offset):
      if own(fd):
       if seen:raise primary
       seen.append(True);return write(fd,raw[:1],offset)
      return write(fd,raw,offset)
     def fsync(fd):
      if own(fd):raise primary
      return sync(fd)
     with patch.object(os,'pwrite',partial)if kind=='PARTIAL'else patch.object(os,'fsync',fsync):
      with self.assertRaises(OSError)as caught:a.accept(ticket,b'\0'*8)
     self.assertIs(caught.exception,primary);self.assertTrue(a.failed)
    self.assertEqual(j.cursor['stdout'],0);self.assertEqual(j.cursor['pending'],'stdout')
    with self.assertRaisesRegex(ValueError,'ACTIVE_OR_FAILED_RESTART_STOP'):D.decode(j.path.read_bytes(),allow_active=False)
    cold=D.Journal(j.path,j.context);other=R.Arena(cold)
    with self.assertRaises(ValueError):other.reserve_read('stderr',1)
    ref=F.range_ref(arena,j.context,'stdout',0,1,sha(b'\0'))
    with self.assertRaisesRegex(ValueError,'RANGE_WITHIN_COMMITTED_BYTES'):R.read_range(ref,path=arena,context=j.context,counts={'stdout':0,'stderr':0},arena_identity=(j.cursor['device'],j.cursor['inode']))
 def test_conflicting_valid_cursor_cells_and_prior_committed_mutation_refuse(self):
  with world()as j:
   a,start=intent(j,F.ROLES[0]);body=b'{"status":"ok"}\n';feed(a,'stdout',body);result(j,a,start,F.ROLES[0],body)
   original=j.path.read_bytes();left=dict(j.cursor);right=dict(left);right['childPID']+=1
   one=D._cell_pack(left,sha(F.canonical(j.context)),'0'*64);two=D._cell_pack(right,sha(F.canonical(j.context)),'0'*64)
   fork=original[:512]+one+two+original[1024:]
   with self.assertRaisesRegex(ValueError,'CURSOR_PREVIOUS_GENERATION_JOIN'):D.decode(fork,expected_context=j.context)
   # Control bytes are unchanged; only previously committed original raw changes.
   fd=os.open(a.path,os.O_RDWR)
   try:os.pwrite(fd,b'X',0);os.fsync(fd)
   finally:os.close(fd)
   self.assertEqual(j.path.read_bytes(),original)
   with self.assertRaisesRegex(ValueError,'EXACT_ORIGINAL_RANGE_SHA'):D.verify_ranges(D.decode(original,expected_context=j.context))
 def test_ticket_copy_foreign_context_alias_and_range_counter_forgery_refuse(self):
  with world()as j:
   a,start=intent(j,F.ROLES[0]);ticket=a.reserve_read('stderr',8)
   with self.assertRaisesRegex(ValueError,'EXACT_ADMITTED_OS_READ'):a.accept(copy.copy(ticket),b'a')
   a.accept(ticket,b'abc');ref=a.references(start,{'stdout':b'','stderr':b'abc'})['stderr'];counts={'stdout':0,'stderr':3};identity=(j.cursor['device'],j.cursor['inode'])
   for bad in({**ref,'offset':1},{**ref,'sourceContextSHA256':'0'*64},{**ref,'bytes':True}):
    with self.subTest(bad=bad),self.assertRaises(ValueError):R.read_range(bad,path=a.path,context=j.context,counts=counts,arena_identity=identity)
   self.assertEqual(R.read_range(ref,path=a.path,context=j.context,counts=counts,arena_identity=identity),b'abc')
   alias=L.EVIDENCE/'alias';os.link(a.path,alias)
   with self.assertRaisesRegex(ValueError,'DIAGNOSTIC_NO_HARDLINK|ORIGINAL_ARENA_GEOMETRY'):R.read_range(ref,path=a.path,context=j.context,counts=counts,arena_identity=identity)

if __name__=='__main__':unittest.main()
