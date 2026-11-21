"""Genuine new-stage normal IO and failed lease fences; OS pipes only.
Existing funded component fixtures are not profile or Android admission.
"""
from pathlib import Path
from types import SimpleNamespace
import hashlib,os,sys,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE),str(HERE.parent/'runtime/source'),str(ROOT)]
sys.dont_write_bytecode=True;os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
import test_failure_drain as F
from aeris_runtime import metadata_budget as B,host_health as H,owned_output as O

class NormalComponents(unittest.TestCase):
 def funded(self):return F.FailureDrain.funded_component(self)
 def test_modules_are_new_isolated_source(self):
  stage=(HERE.parent/'runtime/source').resolve()
  for module in (B,H,O):self.assertTrue(Path(module.__file__).resolve().is_relative_to(stage))
 def test_real_audit_normal_close_returns_only_unused_lease(self):
  b=self.funded();before=b.snapshot()['remaining']['guardian']
  q=H.AuditQueue(b,'guardian',b.evidence/'guardian');q.start()
  raw=F.typed_fixture_rows()[1];frames=[]
  for _ in range(3):
   seq=q.submit(1,raw);frames.append(H.HEADER.pack(seq,1,len(raw))+raw)
  q.done.set();result=q.close();self.assertTrue(result['durablyDrained'])
  self.assertEqual(q.path.read_bytes(),b''.join(frames));self.assertNotIn(q.lease,b.snapshot()['inFlight'])
  self.assertEqual(result['sha256'],hashlib.sha256(b''.join(frames)).hexdigest())
  self.assertEqual(b.metadata_phase(),'LIVE');self.assertLess(b.snapshot()['remaining']['guardian'],before)
 def test_real_console_normal_pipe_is_complete_and_unused_returned(self):
  b=self.funded();lease=b.reserve_lease({'guardian':500*1024+16384});b.bind_lease_child(lease,12345)
  readfd,writefd=os.pipe();source=os.fdopen(readfd,'rb',buffering=0)
  self.addCleanup(lambda:None if source.closed else source.close())
  p=SimpleNamespace(pid=12345,stdout=source)
  out=O.OwnedOutput(b,'guardian',p,{'stdout':b.evidence/'guardian/console.txt'},lease=lease)
  with os.fdopen(writefd,'wb',buffering=0)as writer:writer.write(b'original healthy console\n')
  result=out.close();self.assertTrue(result['stdout']['captureComplete']);self.assertTrue(out.released)
  self.assertNotIn(lease,b.snapshot()['inFlight']);self.assertEqual(b.metadata_phase(),'LIVE')
 def test_failure_fence_prevents_direct_lease_return(self):
  b=self.funded();token=b.reserve_lease({'guardian':32768});b.begin_failure_drain(RuntimeError('original-failure'))
  before=b.state_path.read_bytes()
  with self.assertRaisesRegex(ValueError,'FAILED_LEASE_NO_REFUND'):b.release_lease(token)
  self.assertEqual(b.state_path.read_bytes(),before);self.assertIn(token,b.snapshot()['inFlight'])
 def test_temporary_operation_failure_keeps_original_lease_inert(self):
  b=self.funded();prior=b.snapshot()['remaining']['guardian']
  with b.operation({'guardian':32768})as token:b.begin_failure_drain(RuntimeError('original-operation-failure'))
  state=b.snapshot();self.assertEqual(state['inFlight'][token],{'guardian':32768})
  self.assertEqual(state['remaining']['guardian'],prior-32768);self.assertFalse(state['closed'])
 def test_inventory_phase_handoff_keeps_pending_original_frame(self):
  b=self.funded();q=H.AuditQueue(b,'guardian',b.evidence/'guardian')
  raw=F.typed_fixture_rows()[3];real=b.observe_inventory;seen=[]
  def fence(value):
   b.begin_failure_drain(RuntimeError('original-inventory-handoff'))
   seen.append(True);return real(value)
  with patch.object(b,'observe_inventory',side_effect=fence):
   q.start();n=q.submit(3,raw);q.done.set();closed=q.close()
  self.assertTrue(seen);self.assertIsNone(q.writer_failure)
  self.assertEqual(q.path.read_bytes(),H.HEADER.pack(n,3,len(raw))+raw)
  self.assertTrue(closed['failureDrain']);self.assertFalse(closed['normalCloseQualified'])
  self.assertIn(q.lease,b.snapshot()['inFlight'])

if __name__=='__main__':unittest.main()
