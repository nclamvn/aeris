"""Genuine profiled AuditQueue/Budget IO; no host/AP acquisition authority."""
from pathlib import Path
from unittest.mock import patch
import hashlib,json,os,queue,random,struct,sys,threading,time,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
from aeris_runtime import host_health as H,member_pack as M,power_worker as W,metadata_budget as B,owned_output as O,storage_profile as SP
from . import test_member_stage as stage_fixture
from . import test_console as console_fixture
from .stream_fixture import rows
from .independent_decoder import verify

class AuditWriterQA(unittest.TestCase):
 seed=stage_fixture.MemberStageQA.seed
 def payload(self,b,kind,frame):
  if kind!=3:return frame[7:]
  value=json.loads(frame[7:]);state=b.snapshot();value['counters'].update(metadataBytes=b.inventory()['metadataBytes'],metadataAccountingUpperBoundAtScan=state['usedUpperBound']+B.LEDGER,metadataAccountingWriteSequenceAtScan=state['writes'])
  return(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
 def queue(self):
  b=self.seed();instance=random.Random(910031).randbytes(16)
  b.write_member_value('power-helper-launch.json',{'format':'aeris-power-helper-launch','version':1,'pid':21001,'parentPID':21000,'instance':instance.hex(),'sourceSHA256':hashlib.sha256(Path(W.__file__).read_bytes()).hexdigest()})
  q=H.AuditQueue(b,'guardian',b.evidence/'guardian')
  def cleanup():
   q.done.set();q.flush_requested.set()
   if q.thread.ident is not None:q.thread.join(8)
  self.addCleanup(cleanup);return b,q
 def test_selected64_before_acquisition_and_funded_failed_tail_exact(self):
  b,q=self.queue();expected=[]
  for _,kind,raw in list(rows(30))[:64]:
   payload=self.payload(b,kind,raw);q.acquire(kind);seq=q.submit(kind,payload);expected.append(struct.pack('<IBH',seq,kind,len(payload))+payload)
  self.assertEqual(q.permits,0);before=b.snapshot()
  with self.assertRaisesRegex(ValueError,'ACQUISITION_CREDIT_EXHAUSTED'):q.acquire(1)
  primary=RuntimeError('fixture-credit-source-failure');q.freeze_credits();b.begin_failure_drain(primary);fenced=b.snapshot();q.done.set();q.start();q.thread.join(8);self.assertFalse(q.thread.is_alive());self.assertIsNone(q.writer_failure)
  closed=q.close();ref=q.last_member_ref;pack=b.evidence/'guardian/normal-evidence.pack';original=b''.join(expected)
  self.assertEqual(verify(pack.read_bytes()[:ref['physicalBytes']],ref),original);self.assertEqual((q.produced,q.committed),(64,64));self.assertEqual(q.digest.hexdigest(),hashlib.sha256(original).hexdigest());self.assertEqual(q.permits,0);self.assertFalse(q.pending_permits)
  after=b.snapshot();self.assertEqual(after['remaining'],fenced['remaining']);self.assertEqual(after['closingOwners'],fenced['closingOwners']);self.assertEqual(after['closureRemaining'],fenced['closureRemaining']);self.assertIn(q.lease,after['inFlight']);self.assertFalse(closed['normalCloseQualified']);self.assertFalse(closed['leaseReleased'])
  with self.assertRaises(ValueError):M.verify_reference(pack.read_bytes()[:ref['physicalBytes']],ref,require_sealed=True)
 def test_expired_enqueue_deadline_does_not_restart_coalescing_at_dequeue(self):
  b,q=self.queue();queued=time.monotonic();expected=[]
  for _,kind,raw in list(rows(1))[:3]:
   payload=self.payload(b,kind,raw);q.acquire(kind);seq=q.submit(kind,payload);expected.append(struct.pack('<IBH',seq,kind,len(payload))+payload)
  time.sleep(.3);started=time.monotonic();q.start()
  while q.committed<3 and q.writer_failure is None and time.monotonic()-started<1:time.sleep(.001)
  elapsed=time.monotonic()-started;self.assertIsNone(q.writer_failure);self.assertEqual(q.committed,3);self.assertLess(elapsed,.2,'already-expired first-enqueue deadline must flush without another250ms')
  q.close();ref=q.last_member_ref;raw=verify((b.evidence/'guardian/normal-evidence.pack').read_bytes()[:ref['physicalBytes']],ref,True);self.assertEqual(raw,b''.join(expected))
 def test_normal_encoded_overflow_freezes_permits_and_preserves_every_observed_row(self):
  b=self.seed(normal=8192);b.write_member_value('power-helper-launch.json',{'format':'fixture-not-semantic-launch','version':1});q=H.AuditQueue(b,'guardian',b.evidence/'guardian');self.addCleanup(lambda:(q.done.set(),q.thread.join(8)if q.thread.ident is not None else None));expected=[]
  for _,kind,frame in list(rows(30))[:64]:
   payload=self.payload(b,kind,frame);q.acquire(kind);seq=q.submit(kind,payload);expected.append(struct.pack('<IBH',seq,kind,len(payload))+payload)
  original_emit=q._emit;fence=[]
  def observed_emit(*args):
   result=original_emit(*args)
   if b.metadata_phase()=='FAILURE_DRAIN'and not fence:fence.append((q.permits,b.snapshot()))
   return result
  q._emit=observed_emit;q.done.set();q.start();q.thread.join(8);self.assertFalse(q.thread.is_alive());self.assertIsNone(q.writer_failure);self.assertTrue(fence);self.assertIsNotNone(q.failure);self.assertIn('STORAGE_PROFILE_NORMAL_ALLOCATED_EXHAUSTED',str(q.failure));self.assertTrue(q.credits_frozen);self.assertEqual(q.permits,fence[0][0])
  with self.assertRaises(ValueError):q.acquire(1)
  closed=q.close();ref=q.last_member_ref;pack=b.evidence/'guardian/normal-evidence.pack';self.assertEqual(verify(pack.read_bytes()[:ref['physicalBytes']],ref),b''.join(expected));self.assertTrue(ref['failureOnly']);self.assertFalse(closed['normalCloseQualified']);self.assertFalse(closed['leaseReleased']);after=b.snapshot()
  self.assertEqual(after['remaining'],fence[0][1]['remaining']);self.assertEqual(after['closureRemaining'],fence[0][1]['closureRemaining']);self.assertEqual(after['closingOwners'],fence[0][1]['closingOwners']);self.assertEqual((q.produced,q.committed),(64,64))
 def test_genuine_stream_writer_full330_and900_schedules_and_original_cold_semantics(self):
  """Virtual OS arrivals only; writer/permits/IO/guards use genuine methods.

  The40MiB external inventory baseline is an explicit mock-world input, not a
  measured host inventory or a positive real-campaign admission witness.
  """
  class Arrivals:
   def __init__(self,events,budget):self.events=iter(events);self.next=next(self.events,None);self.clock=0.;self.audit=None;self.budget=budget;self.original=[];self.waits=[]
   def now(self):return self.clock
   def get(self,real_queue,timeout):
    try:return real_queue.get_nowait()
    except queue.Empty:pass
    if self.next is None:self.audit.done.set();raise queue.Empty
    when,kind,frame=self.next;when=when/1e9
    if when>self.clock+timeout+1e-9:self.clock+=timeout;raise queue.Empty
    self.clock=max(self.clock,when);payload=frame[7:]
    if kind==3:
     value=json.loads(payload);state=self.budget.snapshot();actual=self.budget.inventory()['metadataBytes'];value['counters'].update(metadataBytes=actual,metadataAccountingUpperBoundAtScan=state['usedUpperBound']+B.LEDGER,metadataAccountingWriteSequenceAtScan=state['writes']);payload=(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
    self.audit.acquire(kind);seq=self.audit.submit(kind,payload);self.original.append(struct.pack('<IBH',seq,kind,len(payload))+payload);self.next=next(self.events,None);return real_queue.get_nowait()
  self.measurements=[]
  for duration,normal in ((330,120*1024),(900,384*1024)):
   with self.subTest(duration=duration):
    role='polygon'if duration==330 else'integrated';self.assertEqual(normal,SP.GUARDIAN_NORMAL_KIB[role]*1024)
    b=self.seed(normal=normal,baseline=40*2**20);state=b.snapshot();state['storageProfile']['role']=role;b._save(state);seed=910031+duration;instance=random.Random(seed).randbytes(16);expected_members={};retained=ROOT/'evidence/betarc01/m3302/guardian'
    def retained_json(name):
     original=(retained/name).read_bytes();value=json.loads(original);self.assertEqual(SP.encode_member_value(name,value),original);b.write_member_value(name,value);expected_members[name]=original
    for name in('adb-server-setup.json','admission.json','launch.json'):retained_json(name)
    launch={'format':'aeris-power-helper-launch','version':1,'pid':21001,'parentPID':21000,'instance':instance.hex(),'sourceSHA256':hashlib.sha256(Path(W.__file__).read_bytes()).hexdigest()};b.write_member_value('power-helper-launch.json',launch);expected_members['power-helper-launch.json']=SP.encode_member_value('power-helper-launch.json',launch)
    power_lease=b.reserve_lease({'guardian':16384})
    scheduler=Arrivals(rows(duration,seed=seed),b);q=H.AuditQueue(b,'guardian',b.evidence/'guardian',queue_scheduler=scheduler);scheduler.audit=q
    console=(retained/'console.txt').read_bytes();console_lease=b.reserve_lease({'guardian':516*1024});process=console_fixture.PipeChild(console);b.bind_lease_child(console_lease,process.pid);out=O.OwnedOutput(b,'guardian',process,{'stdout':b.evidence/'guardian/console.txt'},lease=console_lease);self.addCleanup(lambda:(out.thread.join(3),process.thread.join(3)))
    self.addCleanup(lambda q=q:(q.done.set(),q.thread.join(8)if q.thread.ident is not None else None));q.start();q.thread.join(30);self.assertFalse(q.thread.is_alive());self.assertIsNone(q.writer_failure);self.assertIsNone(q.failure)
    closed=q.close();self.assertTrue(out.done.wait(3));self.assertTrue(out.close(2)['stdout']['captureComplete']);b.release_lease(power_lease);expected_members['console.txt']=console;ref=q.last_member_ref;pack=b.evidence/'guardian/normal-evidence.pack';raw=verify(pack.read_bytes()[:ref['physicalBytes']],ref,True);self.assertEqual(raw,b''.join(scheduler.original));self.assertEqual(q.permits,64);self.assertFalse(q.pending_permits);expected_members['health-audit.bin']=raw
    for name in('query-output.raw','queries.jsonl'):
     original=(retained/name).read_bytes();b.write('guardian',b.evidence/'guardian'/name,original,append=True);b.seal_member(name);expected_members[name]=original
    for name in('guest-sync-h4.json','power-helper-close.json','phase-timing.json','closure.json'):retained_json(name)
    self.assertEqual(set(expected_members),set(M.MEMBERS))
    for name,original in expected_members.items():
     logical_ref=b.member_reference(name);self.assertEqual(verify(pack.read_bytes()[:logical_ref['physicalBytes']],logical_ref,True),original)
    self.assertLessEqual(b.snapshot()['normalProfileAllocatedBytes'],normal);self.assertFalse(b.snapshot()['inFlight']);self.assertFalse(b.snapshot().get('memberStageActive'))
    audit={**q.original_reference(),'bytes':len(raw),'throughSeq':q.committed,'sha256':hashlib.sha256(raw).hexdigest(),'durable':True};semantic=H.verify_audit_prefix(audit,'guardian',expected_root=b.evidence/'guardian');self.assertEqual(semantic['status'],'ORIGINAL_COMMITTED_PREFIX_VERIFIED')
    self.measurements.append({'seconds':duration,'rows':q.produced,'encodedPhysicalBytes':pack.stat().st_blocks*512,'actualNormalProfileCharge':b.snapshot()['normalProfileAllocatedBytes'],'roleNormalBudget':normal,'members':12,'scope':'genuine writer12member composition with retained JSON fixture, not new SDK/mission semantic acceptance'})

if __name__=='__main__':unittest.main()
