"""Independent real failure audit drain, not campaign admission qualification.

The component seed uses the original non-integrated mock budget path to model
an already-funded LIVE producer. It never returns a forged planner PASS.
Real Budget, AuditQueue, framing, lease accounting and filesystem execute.
Only queue-consumer scheduling and a targeted payload fsync are seams.
"""
from pathlib import Path
from unittest.mock import patch
import contextlib,hashlib,os,stat,struct,sys,tempfile,threading,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from aeris_runtime import metadata_budget as MB,metadata_campaign as MC,integrated_release as IR,host_health as H,inventory as _original_inventory

def typed_fixture_rows():
 """Prior genuine byte layouts only; never new physical observations."""
 raw=(ROOT/'evidence/betarc01/m3303/guardian/health-audit.bin').read_bytes();at=0;rows={}
 while at<len(raw):
  seq,kind,n=H.HEADER.unpack_from(raw,at);rows.setdefault(kind,raw[at+H.HEADER.size:at+H.HEADER.size+n]);at+=H.HEADER.size+n
 if set(rows)!={1,2,3}:raise AssertionError('typed prior fixture incomplete')
 return rows

class FailureDrain(unittest.TestCase):
 def funded_component(self):
  temp=tempfile.TemporaryDirectory(prefix='fixture-funded-',dir=HERE);self.addCleanup(temp.cleanup);repo=Path(temp.name);evidence=repo/'evidence/betarc01/unit';evidence.mkdir(parents=True)
  def current():return {'metadataBytes':sum(p.stat().st_blocks*512 for p in repo.rglob('*')if p.is_file())}
  b=MB.MetadataBudget(evidence/'metadata-budget',inventory=current,free=lambda:2**40,mock=True)
  # Explicit isolated existing-producer seed, not the declared21-role profile.
  with patch.object(IR,'enabled',return_value=False),patch.object(MC,'enabled',return_value=False):b.admit()
  return b
 def prepare(self,*,overflow=False,health=False):
  b=self.funded_component();h=H.HostHealth(b.evidence/'guardian',b,'guardian')if health else None
  q=h.audit if h is not None else H.AuditQueue(b,'guardian',b.evidence/'guardian');q.qa_health=h
  arrived=threading.Event();release=threading.Event();get=q.q.get;first=[True]
  def scheduled_get(*args,**kwargs):
   if first[0]:first[0]=False;arrived.set();self.assertTrue(release.wait(3))
   return get(*args,**kwargs)
  q.q.get=scheduled_get
  def finish():
   q.done.set();release.set()
   if q.thread.ident is not None:q.thread.join(8)
  self.addCleanup(finish);q.start();self.assertTrue(arrived.wait(3))
  payload=typed_fixture_rows();items=[(3,payload[3])]*412+[(1,payload[1])]*100 if overflow else[(3,payload[3])]*200
  original=[]
  for kind,raw in items:
   seq=q.submit(kind,raw);original.append(H.HEADER.pack(seq,kind,len(raw))+raw)
  primary=RuntimeError('original-acquisition-failure')
  if overflow:
   for kind in (1,2,3):
    with self.assertRaises(BaseException):q.submit(kind,payload[kind])
   original.extend(raw for _,_,raw in q.rejected);self.assertEqual(len(q.rejected),3);self.assertEqual(q.produced,515)
   primary=q.failure
  b.begin_failure_drain(primary);before=b.snapshot();q.done.set()
  return b,q,release,before,b''.join(original),primary
 def assert_conserved(self,b,q,before):
  after=b.snapshot();self.assertEqual(after['phase'],'FAILURE_DRAIN');self.assertFalse(after['closed']);self.assertIsNone(after.get('normalDrain'))
  self.assertEqual(after['remaining'],before['remaining']);self.assertEqual(after.get('normalReserve'),before.get('normalReserve'));self.assertEqual(after.get('normalCleanupReserve'),before.get('normalCleanupReserve'))
  self.assertEqual(after['closureRemaining'],before['closureRemaining']);self.assertEqual(after['closingOwners'],before['closingOwners'])
  self.assertIn(q.lease,after['inFlight']);self.assertEqual(after['leaseActors'],before['leaseActors'])
  spent=before['inFlight'][q.lease]['guardian']-after['inFlight'][q.lease]['guardian'];self.assertGreater(spent,0);self.assertEqual(spent,after['usedUpperBound']-before['usedUpperBound'])
  return after
 def test_pending_audit_exceeds_emergency_subcap_without_borrow_or_refund(self):
  b,q,release,before,raw,primary=self.prepare();self.assertGreater(len(raw),MB.CLOSING_OWNERS['guardian']);release.set();q.thread.join(8);self.assertFalse(q.thread.is_alive())
  self.assertEqual(q.path.read_bytes(),raw);self.assertEqual(q.committed,q.produced);self.assertEqual(q.digest.hexdigest(),hashlib.sha256(raw).hexdigest());self.assert_conserved(b,q,before)
  st=q.path.lstat();self.assertTrue(stat.S_ISREG(st.st_mode));self.assertEqual(st.st_nlink,1)
  state=b.state_path.read_bytes()
  with self.assertRaises(BaseException):b.failure_reserved_write(q,b'forged not pending original frame')
  self.assertEqual(b.state_path.read_bytes(),state);self.assertEqual(q.path.read_bytes(),raw)
 def test_maximum_queue_and_three_rejected_producers_keep_every_frame(self):
  b,q,release,before,raw,primary=self.prepare(overflow=True);self.assertGreater(len(raw),MB.CLOSING_OWNERS['guardian']);release.set();q.thread.join(8);self.assertFalse(q.thread.is_alive())
  self.assertEqual(q.path.read_bytes(),raw);self.assertEqual((q.committed,q.produced),(515,515));self.assertEqual(q.digest.hexdigest(),hashlib.sha256(raw).hexdigest());self.assert_conserved(b,q,before)
 def test_forged_identity_wrong_thread_and_failed_refund_cannot_grant_writes(self):
  b,q,release,before,raw,primary=self.prepare();clone=H.AuditQueue.__new__(H.AuditQueue);clone.__dict__.update(q.__dict__);snapshot=b.state_path.read_bytes()
  with self.assertRaisesRegex(ValueError,'NOT_ENROLLED'):b.failure_reserved_write(clone,raw[:10])
  with self.assertRaisesRegex(ValueError,'ORIGINAL_PENDING_BATCH'):b.failure_reserved_write(q,raw[:10])
  with patch.object(MB.os,'getpid',return_value=os.getpid()+1000000):
   with self.assertRaisesRegex(ValueError,'NOT_ENROLLED'):b.failure_reserved_write(q,raw[:10])
  with self.assertRaisesRegex(ValueError,'FAILED_LEASE_NO_REFUND'):b.release_lease(q.lease)
  with self.assertRaisesRegex(ValueError,'DRAIN_FAILURE_NO_NORMAL_IO'):b.reserve_lease({'guardian':1})
  self.assertEqual(b.state_path.read_bytes(),snapshot);release.set();q.thread.join(8);self.assertFalse(q.thread.is_alive());self.assertEqual(q.path.read_bytes(),raw);self.assert_conserved(b,q,before)
 def test_targeted_payload_fsync_failure_preserves_prefix_and_is_incomplete(self):
  b,q,release,before,raw,primary=self.prepare();fsync=MB.os.fsync;hit=[]
  def fault(fd):
   if q.path.exists()and os.fstat(fd).st_ino==q.path.stat().st_ino and not hit:hit.append(True);raise OSError('fixture-original-audit-fsync-failure')
   return fsync(fd)
  with patch.object(MB.os,'fsync',side_effect=fault):release.set();q.thread.join(8)
  self.assertFalse(q.thread.is_alive());self.assertTrue(hit);stored=q.path.read_bytes();self.assertTrue(raw.startswith(stored));self.assertLess(q.committed,q.produced)
  self.assertIsNotNone(q.failure);self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN');self.assertFalse(b.snapshot()['closed']);self.assertIn(q.lease,b.snapshot()['inFlight']);self.assertEqual(b.snapshot()['failed'],before['failed'])
  self.assertTrue(q.failure_reserved_io['IOOutcomeUnknown']);self.assertFalse(q.failure_reserved_io['durableCommitProven'])
 def test_real_hosthealth_failure_drain_max_queue_remains_failure_only(self):
  b,q,release,before,raw,primary=self.prepare(overflow=True,health=True);h=q.qa_health;release.set()
  result=h.drain_failure(primary)
  self.assertEqual(result['status'],'FAILURE_DRAINED_NOT_ACCEPTANCE');self.assertTrue(result['durablyDrained']);self.assertEqual(result['drainErrors'],[])
  self.assertEqual(q.path.read_bytes(),raw);self.assertEqual(result['producedAuditBytes'],len(raw));self.assertEqual(result['committedAuditBytes'],len(raw))
  self.assertEqual(result['audit']['originalProducerFailure'],'RuntimeError:HOST_AUDIT_QUEUE_FULL_LOSSLESS_REFUSAL');self.assertFalse(result['audit']['leaseReleased'])
  self.assertEqual(result['guardianRPCsDuringFailureDrain'],0);self.assertFalse(result['flightAcceptance']);self.assertFalse(result['authorityRestored']);self.assertFalse(result['failedLeaseRefunded'])
  # This is a quiescent byte-layout replay fixture, not new host acquisition:
  # no power process was started, and any semantic cold-replay failure remains
  # explicitly visible rather than replaced by a mocked positive proof.
  self.assertIsNone(result['powerHelper']['pid']);self.assertTrue(result['powerHelper']['physicalClosed'])
  if result['semanticPrefixFailure']is not None:self.assertIsNone(result['originalPrefixVerified'])
  with self.assertRaises(BaseException):h.close()
  self.assert_conserved(b,q,before)

if __name__=='__main__':unittest.main()
