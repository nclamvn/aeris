"""Real console pump/lease/pack with one-byte OS reads, no real child actor."""
from pathlib import Path
from unittest.mock import patch
import hashlib,os,random,sys,threading,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
from aeris_runtime import owned_output as O,metadata_budget as B,member_pack as M
from . import test_member_stage as stage_fixture
from .independent_decoder import verify

class PipeChild:
 def __init__(self,raw):
  self.pid=935001;r,w=os.pipe();self.stdout=os.fdopen(r,'rb',buffering=0);self.errors=[]
  def writer():
   try:
    for at in range(0,len(raw),4096):os.write(w,raw[at:at+4096])
   except BrokenPipeError as error:self.errors.append(error)
   finally:os.close(w)
  self.thread=threading.Thread(target=writer);self.thread.start()

class ConsoleQA(unittest.TestCase):
 seed=stage_fixture.MemberStageQA.seed
 def setup_output(self,raw,normal=384*1024):
  b=self.seed(normal=normal);lease=b.reserve_lease({'guardian':516*1024});process=PipeChild(raw);b.bind_lease_child(lease,process.pid);read=os.read;calls=[]
  def one_byte(fd,n):
   if fd==process.stdout.fileno():calls.append(1);n=min(n,1)
   return read(fd,n)
  seam=patch.object(O.os,'read',side_effect=one_byte);seam.start();self.addCleanup(seam.stop)
  output=O.OwnedOutput(b,'guardian',process,{'stdout':b.evidence/'guardian/console.txt'},maximum_each=500*1024,lease=lease)
  def finish():
   output.thread.join(3);process.thread.join(3)
  self.addCleanup(finish);return b,output,process,calls
 def test_one_byte_full500k_normal_is_lossless_sealed_and_bounded(self):
  raw=(b'original console telemetry frame\n'*20000)[:500*1024];b,out,process,calls=self.setup_output(raw);self.assertTrue(out.done.wait(60));result=out.close(2)['stdout'];process.thread.join(2)
  self.assertEqual(len(calls),len(raw)+1);self.assertEqual(result['bytes'],len(raw));self.assertTrue(result['captureComplete']);self.assertTrue(out.released);self.assertFalse(out.console_buffer);self.assertFalse((b.evidence/'guardian/console.txt').exists())
  ref=result['logicalReference'];pack=b.evidence/'guardian/normal-evidence.pack';self.assertEqual(verify(pack.read_bytes()[:ref['physicalBytes']],ref,True),raw);self.assertLessEqual(ref['throughSequence'],19);self.assertLessEqual(b.snapshot()['normalProfileAllocatedBytes'],384*1024)
 def test_incompressible500k_profile_overflow_keeps_original_held_tail(self):
  raw=random.Random(32177).randbytes(500*1024);b,out,process,calls=self.setup_output(raw,normal=64*1024);self.assertTrue(out.done.wait(60));result=out.close_failed(2)['stdout'];process.thread.join(2)
  self.assertEqual(len(calls),len(raw)+1);self.assertTrue(result['captureComplete']);self.assertEqual(result['observedBytes'],len(raw));self.assertEqual(result['bytes'],len(raw));self.assertEqual(result['observedSHA256'],hashlib.sha256(raw).hexdigest());self.assertEqual(result['logicalSHA256'],hashlib.sha256(raw).hexdigest());self.assertFalse(out.released);self.assertFalse(result['normalCloseQualified']);self.assertEqual(result['pendingUncommittedBytes'],0)
  ref=b.member_reference('console.txt');pack=b.evidence/'guardian/normal-evidence.pack';self.assertEqual(verify(pack.read_bytes()[:ref['physicalBytes']],ref),raw);self.assertTrue(ref['failureOnly']);self.assertLessEqual(ref['throughSequence'],20);state=b.snapshot();self.assertEqual(state['phase'],'FAILURE_DRAIN');self.assertIn(out.lease,state['inFlight']);self.assertEqual(state['closureRemaining'],B.CLOSURE)
  with self.assertRaises(ValueError):M.verify_reference(pack.read_bytes()[:ref['physicalBytes']],ref,require_sealed=True)
 def test_fsync_uncertainty_exposes_pending_original_and_cannot_claim_normal(self):
  raw=random.Random(32178).randbytes(65536);fsync=B.os.fsync;hit=[]
  def fault(fd):
   try:
    # The first data-bearing encoded record, never ledger or empty prefix.
    path=b.evidence/'guardian/normal-evidence.pack'
    if path.exists()and os.fstat(fd).st_ino==path.stat().st_ino and path.stat().st_size>1024 and not hit:hit.append(True);raise OSError('fixture-console-fsync-uncertain')
   except NameError:pass
   return fsync(fd)
  with patch.object(B.os,'fsync',side_effect=fault):
   b,out,process,calls=self.setup_output(raw);self.assertTrue(out.done.wait(30))
  result=out.close_failed(2)['stdout'];process.thread.join(2);self.assertTrue(hit);self.assertFalse(result['captureComplete']);self.assertGreater(result['pendingUncommittedBytes'],0);self.assertFalse(result['normalCloseQualified']);self.assertFalse(out.released);self.assertEqual(b.snapshot()['phase'],'FAILURE_DRAIN');self.assertIn(out.lease,b.snapshot()['inFlight'])

if __name__=='__main__':unittest.main()
