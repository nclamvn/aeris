"""Independent real atomic-writer fault boundaries, not actor qualification.

Only exact IO/commit boundaries are injected. Budget, writer thread, source
capabilities, original row framing and physical files remain genuine. Every
case is an already-funded mock-only lifetime, not a forged planner PASS.
"""
import copy,hashlib,json,os,threading,unittest
from unittest.mock import patch
from .core_fixture import B,H,M,seed,queue
from .independent_decoder import decode,verify

class AtomicIndependentQA(unittest.TestCase):
 def run_queue(self,q):
  q.done.set();q.start();q.thread.join(8);self.assertFalse(q.thread.is_alive())
 def assert_fault(self,b,q,primary,original):
  self.assertIs(q.writer_failure,primary);self.assertEqual(q.committed,0);self.assertEqual(q.permits,60);self.assertFalse(b._audit_funding_tickets);self.assertEqual(b.snapshot()['phase'],'FAILURE_DRAIN');self.assertIn(q.lease,b.snapshot()['inFlight']);self.assertFalse(b.snapshot()['closed'])
 def test_precharge_refusal_produces_no_new_payload_or_locator(self):
  b=seed(self);q,original=queue(self,b);save=b._save;hit=[];primary=OSError('independent precharge failure');prefix=[]
  def fault(state):
   if q.failure_pending is not None and q.failure_pending[2]>0 and state.get('logicalMemberRefs',{}).get('health-audit.bin',{}).get('logicalBytes',0)==0 and not hit:
    hit.append(True);prefix.append((b.evidence/'guardian/normal-evidence.pack').read_bytes());raise primary
   return save(state)
  with patch.object(b,'_save',side_effect=fault):self.run_queue(q)
  self.assertTrue(hit);self.assert_fault(b,q,primary,original);self.assertEqual((b.evidence/'guardian/normal-evidence.pack').read_bytes(),prefix[0]);self.assertEqual(b.snapshot()['logicalMemberRefs']['health-audit.bin']['logicalBytes'],0)
 def test_partial_payload_and_fsync_uncertainty_never_publish_commit(self):
  for mode in('partial','fsync'):
   with self.subTest(mode=mode):
    b=seed(self);q,original=queue(self,b);write=B.os.write;fsync=B.os.fsync;hits=[];primary=OSError('independent '+mode+' uncertainty')
    def target(fd):
     path=b.evidence/'guardian/normal-evidence.pack'
     return q.failure_pending is not None and q.failure_pending[2]>0 and path.exists()and os.fstat(fd).st_ino==path.stat().st_ino
    def short(fd,raw):
     if mode=='partial'and target(fd):
      if hits:raise primary
      hits.append(True);return write(fd,raw[:7])
     return write(fd,raw)
    def uncertain(fd):
     if mode=='fsync'and target(fd)and not hits:hits.append(True);raise primary
     return fsync(fd)
    with patch.object(B.os,'write',side_effect=short),patch.object(B.os,'fsync',side_effect=uncertain):self.run_queue(q)
    self.assertTrue(hits);self.assert_fault(b,q,primary,original);self.assertEqual(b.snapshot()['logicalMemberRefs']['health-audit.bin']['logicalBytes'],0);self.assertEqual(b._member_encoder.pending[0],'UNCERTAIN')
    if mode=='partial':
     with self.assertRaises(ValueError):decode((b.evidence/'guardian/normal-evidence.pack').read_bytes(),b._member_encoder.context)
    else:self.assertEqual(decode((b.evidence/'guardian/normal-evidence.pack').read_bytes(),b._member_encoder.context)['members']['health-audit.bin']['bytes'],original)
 def test_postsave_before_or_after_durable_publish_keeps_primary_no_replay(self):
  for persisted in(False,True):
   for reason in('independent post-save failure','STORAGE_PROFILE_NORMAL_ALLOCATED_EXHAUSTED'):
    with self.subTest(persisted=persisted,reason=reason):
     b=seed(self);q,original=queue(self,b);save=b._save;hit=[];primary=ValueError(reason)
     def fault(state):
      if state.get('logicalMemberRefs',{}).get('health-audit.bin',{}).get('logicalBytes')==len(original)and not hit:
       hit.append(True)
       if persisted:save(state)
       raise primary
      return save(state)
     with patch.object(b,'_save',side_effect=fault):self.run_queue(q)
     self.assertTrue(hit);self.assert_fault(b,q,primary,original);self.assertEqual(b._member_encoder.pending[0],'UNCERTAIN');parsed=decode((b.evidence/'guardian/normal-evidence.pack').read_bytes(),b._member_encoder.context);self.assertEqual(parsed['members']['health-audit.bin']['bytes'],original)
     self.assertEqual(b.snapshot()['logicalMemberRefs']['health-audit.bin']['logicalBytes'],len(original)if persisted else 0)
 def test_postcommit_memory_error_cannot_duplicate_rows_or_mint_ticket(self):
  b=seed(self);q,original=queue(self,b);commit=M.Encoder.commit;hit=[];primary=RuntimeError('independent memory-after-commit failure')
  def fault(encoder,token):
   matching=encoder.pending is not None and encoder.pending[2]==original
   result=commit(encoder,token)
   if matching and not hit:hit.append(True);raise primary
   return result
  with patch.object(M.Encoder,'commit',fault):self.run_queue(q)
  self.assertTrue(hit);self.assert_fault(b,q,primary,original);ref=b.snapshot()['logicalMemberRefs']['health-audit.bin'];physical=(b.evidence/'guardian/normal-evidence.pack').read_bytes();self.assertEqual(verify(physical[:ref['physicalBytes']],ref),original);self.assertEqual(decode(physical,b._member_encoder.context)['members']['health-audit.bin']['bytes'],original)
 def test_ticket_wrong_identity_fields_refuse_without_spending_or_saves(self):
  b=seed(self);q,original=queue(self,b);consume=b.replenished_audit_window;seen=[]
  def observed(producer,*,ticket=None):
   seen.append(ticket);before=b.state_path.read_bytes()
   for field,value in(('source','f'*64),('root','/wrong'),('pid',os.getpid()+100000),('thread',threading.get_ident()+100000),('lease','foreign'),('first',ticket.last+1),('last',ticket.last+1),('offset',ticket.offset+1)):
    old=getattr(ticket,field);setattr(ticket,field,value)
    try:
     with self.subTest(field=field):
      with self.assertRaises(ValueError):consume(producer,ticket=ticket)
      self.assertEqual(b.state_path.read_bytes(),before)
    finally:setattr(ticket,field,old)
   old=producer.path;producer.path=b.evidence/'guardian/wrong-audit.bin'
   try:
    with self.assertRaises(ValueError):consume(producer,ticket=ticket)
    self.assertEqual(b.state_path.read_bytes(),before)
   finally:producer.path=old
   old=producer.budget;producer.budget=object()
   try:
    with self.assertRaises(ValueError):consume(producer,ticket=ticket)
    self.assertEqual(b.state_path.read_bytes(),before)
   finally:producer.budget=old
   errors=[]
   def foreign_thread():
    try:consume(producer,ticket=ticket)
    except BaseException as error:errors.append(error)
   thread=threading.Thread(target=foreign_thread);thread.start();thread.join(1);self.assertFalse(thread.is_alive());self.assertEqual(len(errors),1);self.assertIsInstance(errors[0],ValueError);self.assertEqual(b.state_path.read_bytes(),before)
   return consume(producer,ticket=ticket)
  with patch.object(b,'replenished_audit_window',side_effect=observed):self.run_queue(q)
  self.assertEqual(len(seen),1);self.assertIsNone(q.writer_failure);self.assertIsNone(q.failure);self.assertEqual(q.permits,64)
 def test_phase_flip_after_ticket_consumption_never_returns_permits(self):
  b=seed(self);q,original=queue(self,b);consume=b.replenished_audit_window;primary=RuntimeError('independent fence after consume');cut=[]
  def fence(producer,*,ticket=None):
   result=consume(producer,ticket=ticket);cut.append(q.permits);b.begin_failure_drain(primary);return result
  with patch.object(b,'replenished_audit_window',side_effect=fence):self.run_queue(q)
  self.assertEqual(q.committed,4);self.assertTrue(cut);self.assertEqual(q.permits,cut[0]);self.assertTrue(q.credits_frozen);self.assertFalse(b._audit_funding_tickets);self.assertEqual(b.snapshot()['phase'],'FAILURE_DRAIN')
 def test_real_competing_fence_cannot_overwrite_atomic_poststate_or_deadlock(self):
  b=seed(self);q,original=queue(self,b);write=b._write;consume=b.replenished_audit_window;attempted=threading.Event();finished=threading.Event();threads=[];primary=RuntimeError('independent concurrent original fence');errors=[]
  def phase():
   attempted.set()
   try:b.begin_failure_drain(primary)
   except BaseException as error:errors.append(error)
   finally:finished.set()
  def after_payload(*args,**kwargs):
   result=write(*args,**kwargs)
   if q.failure_pending is not None and q.failure_pending[2]>0 and not threads:
    thread=threading.Thread(target=phase,name='atomic-independent-fence');threads.append(thread);thread.start();self.assertTrue(attempted.wait(1));self.assertFalse(finished.is_set(),'competing failure writer must wait for atomic lock')
   return result
  def before_consume(producer,*,ticket=None):
   self.assertTrue(finished.wait(1),'no lock cycle after atomic publication releases');return consume(producer,ticket=ticket)
  with patch.object(b,'_write',side_effect=after_payload),patch.object(b,'replenished_audit_window',side_effect=before_consume):self.run_queue(q)
  for thread in threads:thread.join(1);self.assertFalse(thread.is_alive())
  self.assertTrue(threads);self.assertFalse(errors);self.assertEqual(q.committed,4);self.assertEqual(q.permits,60);self.assertTrue(q.credits_frozen);state=b.snapshot();self.assertEqual(state['phase'],'FAILURE_DRAIN');self.assertEqual(state['failed'],'RuntimeError:'+str(primary));ref=state['logicalMemberRefs']['health-audit.bin'];physical=(b.evidence/'guardian/normal-evidence.pack').read_bytes();self.assertEqual(verify(physical[:ref['physicalBytes']],ref),original)
 def test_writer_identity_drift_refuses_before_initial_payload(self):
  for field,value in(('path','wrong-path'),('root','wrong-root'),('owner','monitor'),('source','f'*64)):
   with self.subTest(field=field):
    b=seed(self);q,original=queue(self,b)
    if field=='source':state=b.snapshot();state['sourceIdentity']=value;b._save(state)
    elif field=='path':q.path=b.evidence/'guardian/wrong.bin'
    elif field=='root':q.root=b.evidence/'wrong-root'
    else:setattr(q,field,value)
    self.run_queue(q);self.assertIsNotNone(q.writer_failure);self.assertEqual(q.committed,0);self.assertEqual(q.permits,60);self.assertFalse((b.evidence/'guardian/normal-evidence.pack').exists());self.assertFalse(b.snapshot().get('logicalMemberRefs'));self.assertFalse(b._audit_funding_tickets)

if __name__=='__main__':unittest.main()
