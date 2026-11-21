"""Independent real pipe/admin capture, with only the process OS boundary fake.

No actor is launched. Original capture/codec/fsync publisher execute against a
temporary fixture inside this QA directory, removed after each test.
"""
from pathlib import Path
from unittest.mock import patch
import base64,hashlib,json,os,sys,tempfile,threading,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from planning.betasimrc02.g3boot08 import run_role as R,lifecycle as L

class Peer:
 def __init__(self,out,err,code):
  self.pid=2**22+91;self.code=code;self.returncode=None;self.signals=[];self.threads=[]
  for name,raw in [('stdout',out),('stderr',err)]:
   rd,wr=os.pipe();setattr(self,name,os.fdopen(rd,'rb',buffering=0))
   def feed(fd=wr,data=raw):
    try:
     while data:
      n=os.write(fd,data[:4096]);data=data[n:]
    except BrokenPipeError:pass
    finally:os.close(fd)
   t=threading.Thread(target=feed);t.start();self.threads.append(t)
 def poll(self):
  if self.returncode is None and all(not t.is_alive()for t in self.threads):self.returncode=self.code
  return self.returncode
 def wait(self,timeout=None):
  for t in self.threads:t.join(timeout)
  if self.returncode is None:self.returncode=self.code
  return self.returncode
 def send_signal(self,sig):self.signals.append(sig);self.returncode=-int(sig)

class AdminCapture(unittest.TestCase):
 def capture(self,raw,*,stdout=b'',code=1):
  temp=tempfile.TemporaryDirectory(prefix='fixture-admin-',dir=HERE);self.addCleanup(temp.cleanup)
  repo=Path(temp.name);envelope=repo/'evidence/betasim-g3-life';evidence=envelope/'boot08';evidence.mkdir(parents=True)
  journal=evidence/'roles.ajz08';peer=Peer(stdout,raw,code)
  with patch.object(R,'JOURNAL',journal),patch.object(L,'ROOT',repo),patch.object(L,'ENVELOPE_ROOT',envelope),patch.object(L,'EVIDENCE',evidence):
   # Real durable intent plus raw/result writes, source bounds unchanged.
   R.append_record({'kind':'intent','role':'fresh-install','candidate':'a'*64,'argv':['fixture']},role_start=0,limit=R.NORMAL_ROLE_BYTES)
   result=R.capture_root(['fixture'],role='fresh-install',candidate='a'*64,role_start=0,maximum=600,spawn=lambda *a,**k:peer)
   frames=R.decode_records(journal.read_bytes())
  original={name:b''.join(base64.b64decode(v['data'])for v,_ in frames if v['kind']=='raw'and v['stream']==name)for name in ('stdout','stderr')}
  for name in original:self.assertEqual(result['raw'][name],{'bytes':len(original[name]),'sha256':hashlib.sha256(original[name]).hexdigest()})
  self.assertTrue(peer.stdout.closed and peer.stderr.closed)
  self.assertEqual(frames[-1][0],result);return result,peer,original,sum(n for _,n in frames)
 def test_original_1776_byte_traceback_and_nonzero_not_normal_packaging_kill(self):
  from planning.betasimrc02.g3meta101.run_role import existing_records
  raw=b''.join(base64.b64decode(v['data'])for v,_ in existing_records()if v['kind']=='raw'and v['stream']=='stderr')
  self.assertEqual(hashlib.sha256(raw).hexdigest(),'4598bad74ab4c14c51f6ad2e6cb20dbd3f5b4fc2d4a962694a16165c6020a192')
  result,peer,original,size=self.capture(raw)
  self.assertEqual(original['stderr'],raw);self.assertEqual(result['rootExit'],1)
  self.assertTrue(result['runtimeFailureObserved']);self.assertTrue(result['originalCaptureComplete'])
  self.assertIsNone(result['wrapperFailure']);self.assertEqual(peer.signals,[])
  self.assertEqual(result['status'],'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE');self.assertFalse(result['flightAcceptance'])
 def test_full_random_raw128k_retained_in_failure160k_without_signal(self):
  raw=os.urandom(R.RAW_CAPTURE_BYTES);result,peer,original,size=self.capture(raw)
  self.assertEqual(original['stderr'],raw);self.assertGreater(size,R.NORMAL_ROLE_BYTES);self.assertLessEqual(size,R.FAILURE_ROLE_BYTES)
  self.assertIsNone(result['wrapperFailure']);self.assertTrue(result['originalCaptureComplete']);self.assertEqual(peer.signals,[])
 def test_raw_overflow_preserves_exact_prefix_and_refuses_acceptance(self):
  raw=os.urandom(R.RAW_CAPTURE_BYTES+1);result,peer,original,size=self.capture(raw)
  self.assertEqual(original['stderr'],raw[:R.RAW_CAPTURE_BYTES]);self.assertFalse(result['originalCaptureComplete'])
  self.assertIn('RAW_CAPTURE_128K_BOUND',result['wrapperFailure']);self.assertFalse(result['flightAcceptance']);self.assertLessEqual(size,R.FAILURE_ROLE_BYTES)
 def test_typed_success_still_obeys_normal2k_final_bound(self):
  result,peer,original,size=self.capture(b'',stdout=b'{"status":"PASS_NOT_ACCEPTANCE"}\n',code=0)
  self.assertEqual(result['status'],'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE');self.assertLessEqual(size,R.NORMAL_ROLE_BYTES)
  self.assertEqual(peer.signals,[]);self.assertFalse(result['flightAcceptance'])
  large=json.dumps({'status':'PASS_NOT_ACCEPTANCE','diagnostic':base64.b64encode(os.urandom(2400)).decode()}).encode()
  result,peer,original,size=self.capture(b'',stdout=large,code=0)
  self.assertGreater(size,R.NORMAL_ROLE_BYTES);self.assertEqual(result['wrapperFailure'],'NORMAL_ADMIN_2K_PACKAGING_BOUND')
  self.assertEqual(result['status'],'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE');self.assertEqual(result['rootExit'],0)
  self.assertTrue(result['originalCaptureComplete']);self.assertEqual(peer.signals,[])

if __name__=='__main__':unittest.main()
