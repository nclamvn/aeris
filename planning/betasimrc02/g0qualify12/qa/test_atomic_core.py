"""Genuine new writer/ledger tests; no product actors or qualification grant."""
import copy,hashlib,json,threading,unittest
from unittest.mock import patch
from .core_fixture import B,H,M,seed,queue,trace_saves

class AtomicCoreTests(unittest.TestCase):
 def test_normal_batch_two_saves_and_one_use_source_bound_ticket(self):
  b=seed(self);q,original=queue(self,b);tickets=[];consume=b.replenished_audit_window
  def observed(producer,*,ticket=None):
   tickets.append(ticket)
   with self.assertRaisesRegex(ValueError,'EXACT_ONCE'):consume(producer,ticket=copy.copy(ticket))
   result=consume(producer,ticket=ticket)
   with self.assertRaisesRegex(ValueError,'EXACT_ONCE'):consume(producer,ticket=ticket)
   return result
  b.replenished_audit_window=observed;q.done.set();q.start();q.thread.join(8)
  self.assertFalse(q.thread.is_alive());self.assertIsNone(q.writer_failure);self.assertIsNone(q.failure)
  self.assertEqual(len(tickets),1);self.assertTrue(tickets[0].used)
  self.assertEqual(trace_saves(q),6) # constructor2 + initial2 + one real batch2
  self.assertEqual((q.produced,q.committed,q.permits),(4,4,64));self.assertFalse(q.pending_permits)
  ref=q.last_member_ref;pack=b.evidence/'guardian/normal-evidence.pack'
  self.assertEqual(M.verify_reference(pack.read_bytes()[:ref['physicalBytes']],ref),original)
 def test_preview_is_pure_copy_and_uncertain_token_cannot_commit(self):
  context={'profile':M.PROFILE,'owner':'guardian','role':'integrated','case':'m3501','sourceSHA256':'a'*64}
  e=M.Encoder(context);t,raw=e.prepare('health-audit.bin',b'original')
  proposed=e.preview_reference(t);self.assertEqual(e.sequence,0);self.assertFalse(e.physical);self.assertFalse(e.members)
  proposed['context']['case']='forged';self.assertEqual(e.preview_reference(t)['context']['case'],'m3501')
  e.abandon_uncertain(t)
  for token in(t,'UNCERTAIN',object()):
   with self.assertRaises(ValueError):e.preview_reference(token)
   with self.assertRaises(ValueError):e.commit(token)
 def test_post_locator_save_fault_preserves_primary_and_no_memory_commit(self):
  b=seed(self);q,original=queue(self,b);save=b._save;hit=[];primary=OSError('injected-joint-post-save-uncertain')
  def failed(state):
   ref=state.get('logicalMemberRefs',{}).get('health-audit.bin',{})
   if ref.get('logicalBytes')==len(original)and not hit:hit.append(True);raise primary
   return save(state)
  b._save=failed;q.done.set();q.start();q.thread.join(8)
  self.assertFalse(q.thread.is_alive());self.assertTrue(hit);self.assertIs(q.writer_failure,primary)
  self.assertEqual((q.committed,q.committed_bytes),(0,0));self.assertNotEqual(q.permits,64)
  self.assertFalse(b._audit_funding_tickets);self.assertEqual(b.snapshot()['phase'],'FAILURE_DRAIN')
  self.assertEqual(b._member_encoder.pending[0],'UNCERTAIN')
  pack=b.evidence/'guardian/normal-evidence.pack';decoded=M.decode(pack.read_bytes())
  self.assertEqual(decoded['members']['health-audit.bin']['raw'],original)
  self.assertIn(q.lease,b.snapshot()['inFlight'])
 def test_refill_denial_durably_fences_valid_prefix_without_returning_permits(self):
  b=seed(self);q,original=queue(self,b);consume=[];write=b._write
  def starved(*a,**k):
   result=write(*a,**k)
   if q.failure_pending is not None and q.failure_pending[2]>0:
    state=b._state();state['remaining']['guardian']=0;b._save(state)
   return result
  b._write=starved;q.done.set();q.start();q.thread.join(8)
  self.assertFalse(q.thread.is_alive());self.assertIsNone(q.writer_failure)
  self.assertIn('PRE_ACQUISITION_FUNDING',str(q.failure));self.assertTrue(q.credits_frozen)
  self.assertEqual((q.committed,q.permits),(4,60));self.assertFalse(b._audit_funding_tickets)
  state=b.snapshot();self.assertEqual(state['phase'],'FAILURE_DRAIN');self.assertIn(q.lease,state['inFlight'])
  ref=state['logicalMemberRefs']['health-audit.bin'];pack=b.evidence/'guardian/normal-evidence.pack'
  self.assertEqual(M.verify_reference(pack.read_bytes()[:ref['physicalBytes']],ref),original)
 def test_matching_refusal_text_after_payload_cannot_cancel_or_retry(self):
  b=seed(self);q,original=queue(self,b);save=b._save;hit=[];primary=ValueError('STORAGE_PROFILE_NORMAL_ALLOCATED_EXHAUSTED')
  def failed(state):
   ref=state.get('logicalMemberRefs',{}).get('health-audit.bin',{})
   if ref.get('logicalBytes')==len(original)and not hit:hit.append(True);raise primary
   return save(state)
  b._save=failed;q.done.set();q.start();q.thread.join(8)
  self.assertFalse(q.thread.is_alive());self.assertIs(q.writer_failure,primary)
  self.assertTrue(b.uncertain_member_publication());self.assertFalse(b._audit_funding_tickets)
  self.assertEqual((q.committed,q.permits),(0,60))
  decoded=M.decode((b.evidence/'guardian/normal-evidence.pack').read_bytes())
  self.assertEqual(decoded['members']['health-audit.bin']['raw'],original)
 def test_managed_phase_transition_revalidates_original_normal_actor(self):
  b=seed(self);q,original=queue(self,b);consume=b.replenished_audit_window;checks=[]
  def transitioned(producer,*,ticket=None):
   state=b.snapshot();self.assertEqual(ticket.phase,'LIVE')
   # Explicit existing mock normal-grant schema; actual _normal_actor and
   # original path/phase checks execute. This cannot authorize an actor.
   state['phase']='NORMAL_DRAIN';state['normalDrain']={'rootPID':state['rootPID'],'sourceIdentity':state['sourceIdentity'],'slot':b.evidence.name,'release':state.get('releaseEscrow',{}).get('release'),'enrolled':{}};b._save(state)
   self.assertTrue(b._normal_actor(b.snapshot()));checks.append(True)
   return consume(producer,ticket=ticket)
  b.replenished_audit_window=transitioned;q.done.set();q.start();q.thread.join(8)
  self.assertFalse(q.thread.is_alive());self.assertIsNone(q.failure);self.assertIsNone(q.writer_failure)
  self.assertEqual(checks,[True]);self.assertEqual(q.permits,64);self.assertFalse(q.pending_permits)
  with self.assertRaisesRegex(ValueError,'NO_NEW_ACTOR'):b.require_real_actor()

if __name__=='__main__':unittest.main()
