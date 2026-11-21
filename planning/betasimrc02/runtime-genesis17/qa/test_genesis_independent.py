"""Independent cold publication faults; filesystem fixtures, never actors.
No fixture creates the cohort. Existing envelope bytes remain charged.
"""
from pathlib import Path
from unittest.mock import patch
import base64,hashlib,importlib,json,os,random,threading,unittest
F=importlib.import_module('planning.betasimrc02.runtime-genesis17.qa.test_genesis_publisher')
L,A,D,S=F.L,F.A,F.D,F.S
R=importlib.import_module('planning.betasimrc02.runtime-genesis17.reader_contract')

class GenesisIndependent(unittest.TestCase):
 def fixture(self):return F.PublisherTests().fixture()
 def test_foreign_directory_alias_and_terminal_primary_are_separate(self):
  for shape in('foreign','symlink','raw-symlink'):
   with self.subTest(shape=shape),self.fixture()as(root,home):
    target=root/'foreign';target.mkdir();(target/'untouched').write_bytes(b'original')
    if shape=='symlink':home.symlink_to(target,target_is_directory=True)
    else:
     home.mkdir()
     if shape=='raw-symlink':(home/'root-stdout.raw10').symlink_to(target/'untouched')
    with self.assertRaises(ValueError)as caught:L.initialize_cohort('a'*64)
    primary=caught.exception;self.assertIsNone(L._COHORT_BINDING)
    if shape!='foreign':
     # The unchanged envelope-wide alias guard has precedence over terminal
     # availability. Unsafe envelope => explicitly no persistence, no retry.
     with self.assertRaisesRegex(ValueError,'DIAGNOSTIC_ALIAS'):A.final_failure_once(primary)
     self.assertFalse(L.TERMINAL.exists());self.assertEqual(L._ATTEMPT_BINDING[-1],'CONSUMED')
     with self.assertRaises(ValueError):A.final_failure_once(primary)
     self.assertEqual((target/'untouched').read_bytes(),b'original');continue
    result=A.final_failure_once(primary)
    self.assertTrue(L.TERMINAL.is_file());terminal=json.loads(L.TERMINAL.read_bytes())
    self.assertEqual(terminal['failure']['observedSHA256'],A.source_failure(primary)['observedSHA256'])
    self.assertNotIn('originalRawPreserved',result);self.assertFalse(result['flightAcceptance']);self.assertEqual((target/'untouched').read_bytes(),b'original')
    with self.assertRaises(ValueError):A.final_failure_once(primary)
 def test_mkdir_and_both_directory_fsync_faults_leave_no_writer_grant(self):
  for stage in('mkdir','child-fsync','parent-fsync'):
   with self.subTest(stage=stage),self.fixture()as(root,home):
    primary=OSError('QA_ORIGINAL_'+stage);real_mkdir=os.mkdir;real_sync=os.fsync
    def mkdir(path,*a,**kw):
     if stage=='mkdir'and Path(path)==home:raise primary
     return real_mkdir(path,*a,**kw)
    def sync(fd):
     target=home if stage=='child-fsync'else L.ENVELOPE_ROOT
     if stage!='mkdir'and target.exists()and os.fstat(fd).st_ino==target.stat().st_ino:raise primary
     return real_sync(fd)
    with patch.object(L.os,'mkdir',side_effect=mkdir),patch.object(L.os,'fsync',side_effect=sync):
     with self.assertRaises(OSError)as caught:L.initialize_cohort('a'*64)
    self.assertIs(caught.exception,primary);self.assertIsNone(L._COHORT_BINDING)
    self.assertEqual(home.exists(),stage!='mkdir')
    with self.assertRaises((ValueError,FileNotFoundError)):L.write_new(A.RAW['stdout'],b'not-granted')
    result=A.final_failure_once(primary);self.assertTrue(L.TERMINAL.is_file())
    terminal=json.loads(L.TERMINAL.read_bytes());self.assertEqual(base64.b64decode(terminal['failure']['prefixBase64']),str(primary).encode())
    self.assertEqual(result['rawPreservationClaim'],'ONLY_FILE_BYTES_IN_REFERENCES_NO_UNOBSERVED_STREAM_CLAIM')
 def test_concurrent_genesis_has_one_exclusive_owner_and_no_cold_adoption(self):
  with self.fixture()as(root,home):
   barrier=threading.Barrier(2);wins=[];errors=[]
   def contender():
    barrier.wait(timeout=5)
    try:
     L.arm_attempt('a'*64)
     proof=L.initialize_cohort('a'*64);wins.append(proof)
    except (ValueError,BlockingIOError)as error:errors.append(error)
   # Reset only the component fixture's main-thread lifetime: both contenders
   # invoke the real one-use arming function, never fabricate a grant tuple.
   with patch.object(L,'_ATTEMPT_BINDING',None):
    jobs=[threading.Thread(target=contender)for _ in range(2)]
    for job in jobs:job.start()
    for job in jobs:job.join(5);self.assertFalse(job.is_alive())
   self.assertEqual(len(wins),1);self.assertEqual(len(errors),1);self.assertFalse(A.RAW['stdout'].exists())
   with self.assertRaises(ValueError):L.write_new(A.RAW['stdout'],b'wrong-thread',expected_offset=0)
   with patch.object(L,'_COHORT_BINDING',None):
    with self.assertRaises(ValueError):L.initialize_cohort('a'*64)
   self.assertFalse(L.TERMINAL.exists())
 def test_full_raw_alignment_and_near_bound_pack_fit_unchanged_failure140(self):
  rng=random.Random(170091);raw=rng.randbytes(131072)
  for split in(0,1,65535,65536,131072):
   with self.subTest(split=split),self.fixture()as(root,home):
    self.assertFalse(home.exists());L.initialize_cohort('a'*64)
    R._verify_loaded(L,L.__name__,Path(L.__file__),Path(L.__file__).read_bytes())
    context=S.context('a'*64,'b'*64,'c'*64);journal=D.Journal(A.PACK,context,publish=L.write_new)
    intent=D.canonical({'fixtureOriginal':base64.b64encode(rng.randbytes(1500)).decode()});journal.append('intent',intent,role='fresh-install')
    start=A.offsets()
    for key,body in(('stdout',raw[:split]),('stderr',raw[split:])):
     # First one-byte write then bounded regular chunks tests fixed-offset
     # allocation without multiplying fsync into an artificial workload.
     offset=0
     while offset<len(body):
      chunk=body[offset:offset+(1 if offset==0 else 8192)]
      A.append_raw(key,chunk,start=start,role_encoded_bytes=2048,expected_offset=offset);offset+=len(chunk)
    result=D.canonical({'near4KFixtureOriginal':base64.b64encode(rng.randbytes(3000)).decode()});self.assertGreater(len(result),4000);self.assertLessEqual(len(result),4096)
    journal.append('result',result,role='fresh-install',failure=True)
    decoded=D.decode(A.PACK.read_bytes(),expected_context=context);self.assertEqual([row['raw']for row in decoded['rows'][1:]],[intent,result])
    bodies=[path.read_bytes()if path.exists()else b''for path in A.RAW.values()];self.assertEqual(b''.join(bodies),raw);self.assertEqual(sum(path.stat().st_blocks*512 for path in A.RAW.values()if path.exists()),132*1024 if split in(1,65535)else 128*1024)
    self.assertLessEqual(L.physical(home),140*1024)
    terminal={'candidateSHA256':'a'*64,'flightAcceptance':False,'fixture':base64.b64encode(rng.randbytes(4800)).decode()};A.final_record_once(terminal)
    self.assertEqual(L.TERMINAL.stat().st_blocks*512,8192);self.assertLessEqual(L.physical(L.ENVELOPE_ROOT),1024000+148*1024)
    self.assertEqual(hashlib.sha256(b''.join(bodies)).digest(),hashlib.sha256(raw).digest())
 def test_replaced_raw_path_is_never_labeled_verified_original(self):
  with self.fixture()as(root,home):
   L.initialize_cohort('a'*64);path=A.RAW['stdout'];L.write_new(path,b'original-owned-bytes',expected_offset=0)
   old_inode=path.stat().st_ino;real=os.pread;hits=[];backup=home/'retained-original-fixture'
   def read(fd,size,offset):
    body=real(fd,size,offset)
    if not hits and size==131073 and os.fstat(fd).st_ino==old_inode:
     hits.append(True);path.rename(backup);path.write_bytes(b'foreign-replacement')
    return body
   primary=ValueError('ORIGINAL_PRIMARY_BEFORE_RAW_INSPECTION')
   with patch.object(A.os,'pread',side_effect=read):result=A.final_failure_once(primary)
   self.assertEqual(len(hits),1);self.assertEqual(result['declaredRawFiles']['stdout']['status'],'UNSAFE_OR_UNCERTAIN_NOT_READ')
   value=json.loads(L.TERMINAL.read_bytes());self.assertEqual(base64.b64decode(value['failure']['prefixBase64']),b'ORIGINAL_PRIMARY_BEFORE_RAW_INSPECTION')
   self.assertEqual(backup.read_bytes(),b'original-owned-bytes');self.assertEqual(path.read_bytes(),b'foreign-replacement')
   R._verify_loaded(L,L.__name__,Path(L.__file__),Path(L.__file__).read_bytes())
 def test_terminal_fsync_uncertainty_preserves_original_primary_and_bytes_no_retry(self):
  with self.fixture()as(root,home):
   primary=ValueError('PRIMARY_SOURCE_PREDICATE');secondary=OSError('TERMINAL_FSYNC_UNCERTAIN');real=os.fsync
   def sync(fd):
    if L.TERMINAL.exists()and os.fstat(fd).st_ino==L.TERMINAL.stat().st_ino:raise secondary
    return real(fd)
   with patch.object(L.os,'fsync',side_effect=sync):
    with self.assertRaises(OSError)as caught:A.final_failure_once(primary)
   self.assertIs(caught.exception,secondary);before=L.TERMINAL.read_bytes();value=json.loads(before)
   self.assertEqual(base64.b64decode(value['failure']['prefixBase64']),b'PRIMARY_SOURCE_PREDICATE');self.assertFalse(home.exists())
   with self.assertRaises(ValueError):A.final_failure_once(primary)
   self.assertEqual(L.TERMINAL.read_bytes(),before)

if __name__=='__main__':unittest.main()
