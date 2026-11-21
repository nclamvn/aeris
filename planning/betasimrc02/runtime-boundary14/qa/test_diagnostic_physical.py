"""Actual host-filesystem/publisher profile; no candidate/Android qualification.

Only storage locations, a helper-SHA graph and OS process pipes are fixtures.
Actual loaded helper verification, intent construction, capture, fsync, journal
and physical bounds execute. The retained receipt and normal terminals are fixture DATA, not a
fresh historical audit, mission acceptance or execution-authority claim.
"""
from pathlib import Path
from contextlib import contextmanager,ExitStack
from unittest.mock import patch
import gzip,hashlib,importlib,json,os,random,sys,tempfile,threading,unittest
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[2]
sys.path[:0]=[str(BASE/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
E=importlib.import_module('planning.betasimrc02.runtime-boundary14.entry')
A=importlib.import_module('planning.betasimrc02.runtime-boundary14.administrative')
L=importlib.import_module('planning.betasimrc02.runtime-boundary14.lifecycle')
H=importlib.import_module('planning.betasimrc02.runtime-boundary14.history_phase')
import aeris_runtime.product_inputs as INPUT
sys.path.insert(0,str(HERE))
from test_receipt_independent import fixture_receipt
def sha(raw):return hashlib.sha256(raw).hexdigest()

class PipeProcess:
 def __init__(self,out,err,code):
  self.pid=993501;self.code=code;self.signals=[];self.errors=[];self.threads=[]
  for label,body in(('stdout',out),('stderr',err)):
   r,w=os.pipe();setattr(self,label,os.fdopen(r,'rb',buffering=0))
   def write(fd=w,raw=body):
    try:
     for at in range(0,len(raw),4096):os.write(fd,raw[at:at+4096])
    except BaseException as error:self.errors.append(error)
    finally:os.close(fd)
   t=threading.Thread(target=write,name='qa-os-'+label);self.threads.append(t);t.start()
 def poll(self):return self.code if not any(t.is_alive()for t in self.threads)else None
 def wait(self,timeout=None):
  for t in self.threads:t.join(timeout)
  if any(t.is_alive()for t in self.threads):raise TimeoutError('QA_PIPE_WRITER_NOT_CLOSED')
  return self.code
 def send_signal(self,sig):self.signals.append(sig)

class DiagnosticPhysicalQA(unittest.TestCase):
 @contextmanager
 def fixture(self):
  with tempfile.TemporaryDirectory(prefix='physical-profile-',dir=HERE)as name,ExitStack()as s:
   root=Path(name);envelope=root/'diagnostics';home=envelope/'run';home.mkdir(parents=True)
   names=('history_phase.py','entry.py','lifecycle.py','administrative.py','reader_contract.py');graph={'pins':{str((BASE/n).relative_to(ROOT)):sha((BASE/n).read_bytes())for n in names}};contract=root/'fixture-helper-graph.json';contract.write_text(json.dumps(graph))
   for obj,key,value in((L,'ROOT',root),(L,'ENVELOPE_ROOT',envelope),(L,'EVIDENCE',home),(L,'_POISONED',set()),(A,'PACK',home/'control.pack10'),(A,'RAW',{k:home/('root-'+k+'.raw10')for k in('stdout','stderr')}),(INPUT,'CONTRACT',contract)):
    s.enter_context(patch.object(obj,key,value))
   s.enter_context(patch.dict(os.environ,{'AERIS_CANDIDATE_SHA256':'a'*64}))
   # Genuine near-cap prior physical allocation in this temporary OS fixture.
   # It is never an actual old evidence file or a historical discount.
   prior=envelope/'retained-before.bin';target=L.LIMIT-176*1024
   fd=os.open(prior,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
   try:os.ftruncate(fd,target);os.pwrite(fd,b'P'*target,0);os.fsync(fd)
   finally:os.close(fd)
   self.assertEqual(prior.stat().st_blocks*512,target)
   L.write_new(home/'offline-audit-receipt.json',A.canonical(fixture_receipt()))
   yield root,home
 def terminal(self,role):
  candidate='a'*64
  if role=='fresh-install':value={'format':'aeris-fresh-bootstrap-terminal','status':'FRESH_GENESIS_COLD_CLOSED_NOT_G1_NOT_FLIGHT','candidateSHA256':candidate,'normalExitZero':True,'activityStarted':False,'APStarted':False,'flightAcceptance':False,'authorityRestorable':False}
  elif role.startswith('sdk-'):value={'status':'FRESH_SDK_COLD_CLOSED_NOT_FLIGHT','role':role,'boot':'12345678-abcd-1234-abcd-123456789abc'}
  elif 'archive'in role or 'maintenance'in role:value={'format':'aeris-fresh-archive-owner-terminal','version':1,'status':'NATIVE_MAINTENANCE_CLOSED_AWAITING_ROOT_REVIEW','candidateSHA256':candidate,'primaryFailure':None,'normalCompletedClosureClaimed':False,'maintenanceClosed':True,'originalPrivateBytesConserved':True,'activityStarted':False,'APStarted':False,'flightAcceptance':False,'authorityRestorable':False}
  elif role in('link-loss','ap-reboot','native-restart','ap-observation'):value={'format':'aeris-fixture-shaped-fault-terminal-not-qualification','status':'CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE','candidateSHA256':candidate,'expectedInterruption':True,'authorityRestored':False,'flightAcceptance':False,'closureRef':{'path':'reports/closed.json','bytes':65536,'sha256':hashlib.sha256(role.encode()).hexdigest()}}
  else:value={'status':'NATIVE_ONLY_CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE'if role=='native-gate'else'CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE','evidence':str(ROOT/'evidence/betarc01'/('r'+str(400+list(A.context()['roles']).index(role))))}
  return(json.dumps(value)+'\n').encode()
 def capture(self,role,out,err=b'',code=0,*,one_byte=False):
  proof=H.support_contract(json.loads(INPUT.CONTRACT.read_bytes()));self.assertTrue(proof['supported'],proof['reasons']);argv=[sys.executable,'-I','-S','-B',str(BASE/'entry.py'),'--mode','owned'];start=A.offsets();maximum=1200 if role=='integrated' else 600
  intent=E.dispatch_intent(argv,role=role,candidate='a'*64,host_ref={'fixtureOSBoundary':True},authorization_ref={'fixtureNotAuthority':True},source_sha=sha((BASE/'entry.py').read_bytes()),maximum=maximum,source_eligibility=proof,raw_start=start);A.open_journal().append('intent',A.canonical(intent),role=role,encoded_limit=2048)
  processes=[];fds=set();read=os.read
  def spawn(*args,**kwargs):
   p=PipeProcess(out,err,code);processes.append(p);fds.update((p.stdout.fileno(),p.stderr.fileno()));return p
  def tiny(fd,n):return read(fd,min(n,1))if one_byte and fd in fds else read(fd,n)
  with patch.object(E.os,'read',side_effect=tiny):result=E.supervisor_capture_root(argv,role=role,candidate='a'*64,maximum=maximum,raw_start=start,spawn=spawn)
  self.assertEqual(len(processes),1);self.assertFalse(processes[0].errors);self.assertFalse(processes[0].signals);self.assertTrue(result['originalCaptureComplete']);self.assertEqual(result['rootExit'],code)
  for k,raw in(('stdout',out),('stderr',err)):
   path=A.RAW[k];actual=path.read_bytes()[start[k]:]if path.exists()else b'';self.assertEqual(actual,raw);self.assertEqual(result['raw'][k]['sha256'],sha(raw))
  self.assertLessEqual(len(A.canonical(result)),4096)
  return result
 def test_real_fixed_offset_boundaries_two_raws_and_one_random4k_frame(self):
  rng=random.Random(13001)
  for offsets in((0,0),(1,1),(4095,4095),(1,4095),(4095,1)):
   for split in(0,1,4095,4096,4097,65535,65536,65537,131071,131072):
    with self.subTest(offsets=offsets,split=split),self.fixture():
     for (key,path),n in zip(A.RAW.items(),offsets):L.write_new(path,rng.randbytes(n),expected_offset=0)
     before=sum(p.stat().st_blocks*512 for p in A.RAW.values());expected={}
     for key,n in(('stdout',split),('stderr',131072-split)):
      path=A.RAW[key];prefix=path.read_bytes();raw=rng.randbytes(n);L.write_new(path,raw,append=True,expected_offset=len(prefix));expected[key]=prefix+raw;self.assertEqual(path.read_bytes(),expected[key])
     raw_growth=sum(p.stat().st_blocks*512 for p in A.RAW.values())-before;self.assertLessEqual(raw_growth,132*1024)
     j=A.open_journal();role=A.context()['roles'][0];j.append('intent',b'fixture-prefix',role=role);prior=A.PACK.stat().st_blocks*512;raw=rng.randbytes(4096);ref=j.append('result',raw,role=role,failure=True);frame_growth=A.PACK.stat().st_blocks*512-prior
     self.assertEqual(A.read(ref),raw);self.assertLessEqual(frame_growth,8192);self.assertLessEqual(raw_growth+frame_growth,140*1024)
 def test_actual_capture_one_byte_and_full128k_both_streams(self):
  rng=random.Random(13002)
  # Exhaustive1-byte full128K would force131072fsyncs; this finite matrix
  # checks512one-byte reads and separate unchanged full128K OS-pipe capture.
  for left,right,one in((257,255,True),(65537,65535,False)):
   with self.subTest(one_byte=one),self.fixture():
    result=self.capture(A.context()['roles'][0],rng.randbytes(left),rng.randbytes(right),1,one_byte=one)
    self.assertEqual(sum(result['raw'][k]['bytes']for k in A.RAW),left+right);self.assertIsNone(result['wrapperFailure']);self.assertEqual(result['status'],'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE');self.assertLessEqual(L.physical(L.ENVELOPE_ROOT)-(L.LIMIT-176*1024),140*1024+16*1024)
 def test_all21_normal_prefixes_receipt_full128k_failure_final_fit176(self):
  order=list(A.context()['roles']);rng=random.Random(13003)
  for failure_index in range(21):
   with self.subTest(failure_index=failure_index),self.fixture():
    for role in order[:failure_index]:self.assertEqual(self.capture(role,self.terminal(role))['status'],'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE')
    self.capture(order[failure_index],rng.randbytes(65535),rng.randbytes(65537),1);A.final_failure_once('FIXTURE_FINAL_NOT_FLIGHT');self.assertLessEqual(L.physical(L.ENVELOPE_ROOT)-(L.LIMIT-176*1024),176*1024)
    with self.assertRaises(ValueError):A.progress(A.open_journal())
    with self.assertRaises(ValueError):A.final_failure_once('FORBIDDEN_SECOND_FINAL')
 def test_partial_fsync_and_foreign_tail_poison_without_second_append(self):
  for mode in('partial','fsync'):
   with self.subTest(mode=mode),self.fixture():
    path=A.RAW['stderr'];prefix=b'original-prefix';L.write_new(path,prefix,expected_offset=0);pwrite=os.pwrite;fsync=os.fsync;hits=[];primary=OSError('fixture '+mode+' uncertain')
    def target(fd):return path.exists()and os.fstat(fd).st_ino==path.stat().st_ino
    def short(fd,body,offset):
     if mode=='partial'and target(fd):
      if hits:raise primary
      hits.append(1);return pwrite(fd,body[:3],offset)
     return pwrite(fd,body,offset)
    def uncertain(fd):
     if mode=='fsync'and target(fd)and not hits:hits.append(1);raise primary
     return fsync(fd)
    with patch.object(L.os,'pwrite',side_effect=short),patch.object(L.os,'fsync',side_effect=uncertain):
     with self.assertRaises(OSError)as got:L.write_new(path,b'observed-suffix',append=True,expected_offset=len(prefix))
    self.assertIs(got.exception,primary);saved=path.read_bytes();self.assertTrue(saved.startswith(prefix));self.assertIn(str(path),L._POISONED)
    with self.assertRaisesRegex(ValueError,'POISONED'):L.write_new(path,b'no-retry',append=True,expected_offset=len(saved))
    self.assertEqual(path.read_bytes(),saved);final=A.final_failure_once(primary);self.assertFalse(final['flightAcceptance']);self.assertFalse(final['resultAppendRetried']);self.assertEqual(path.read_bytes(),saved)
  with self.fixture():
   path=A.RAW['stderr'];L.write_new(path,b'original-plus-foreign-tail',expected_offset=0);saved=path.read_bytes()
   with self.assertRaisesRegex(ValueError,'UNKNOWN_TAIL'):L.write_new(path,b'new',append=True,expected_offset=8)
   self.assertEqual(path.read_bytes(),saved);alias=path.parent/'alias';os.link(path,alias)
   with self.assertRaises(ValueError):L.write_new(path,b'new',append=True,expected_offset=len(saved))
   self.assertEqual(path.read_bytes(),saved)

if __name__=='__main__':unittest.main()
