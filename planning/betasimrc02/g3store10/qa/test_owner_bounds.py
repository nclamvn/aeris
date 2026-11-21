"""Actual14-pool accounting and Escrow anti-credit boundaries.

Bounded source-shaped accounting fixtures, not a21-mission completion proof.
Mock-only depletion/CLOSED seeds grant no real actor or normal-flight authority.
"""
from pathlib import Path
import hashlib,os,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
from aeris_runtime import metadata_budget as B,metadata_campaign as C
from . import test_member_stage as fixture
PATHS={'dto':'sessions/check/android-api/dto.json','stream':'sessions/check/android-api/ack-stream.raw','commands':'sessions/check/android-api/command-stream.raw','command_receipts':'sessions/check/android-api/receipts/command.jsonl','requests':'sessions/check/android-api/request.jsonl','barriers':'sessions/check/android-api/barrier.jsonl','lifecycle':'sessions/check/product/state/fixture.json','host_queries':'sessions/check/host-queries/fixture.json','child_output':'sessions/check/processes/ap.stdout.log','monitor':'sessions/check/resources/fixture.json','guardian':'guardian/pool-fixture.json','campaign':'attempts/fixture.json','audit':'sessions/check/audit-fixture.json','external_task':'reports/pool-fixture.json'}

class OwnerBoundsQA(unittest.TestCase):
 seed=fixture.MemberStageQA.seed
 def test_all14_real_predispatch_write_and_physical_conservation(self):
  self.assertEqual(set(PATHS),set(B.OWNERS));b=self.seed();initial=b.snapshot();consumed={owner:0 for owner in PATHS}
  for owner,name in PATHS.items():
   with self.subTest(owner=owner):
    path=b.evidence/name;raw=b'bounded owner accounting fixture\n';before=b.snapshot();expected=4096+sum(4096 for p in path.parents if not p.exists())
    with b.operation({owner:16384}):b.write(owner,path,raw)
    after=b.snapshot();self.assertEqual(path.read_bytes(),raw);self.assertFalse(after['inFlight']);self.assertFalse(after['leaseActors']);self.assertEqual(after['usedUpperBound']-before['usedUpperBound'],expected);self.assertEqual(before['remaining'][owner]-after['remaining'][owner],expected);consumed[owner]+=expected
    self.assertLessEqual(path.stat().st_blocks*512,expected)
    for other in PATHS:
     if other!=owner:self.assertEqual(after['remaining'][other],before['remaining'][other])
    self.assertEqual(after['closingOwners'],initial['closingOwners']);self.assertEqual(after['closureRemaining'],initial['closureRemaining']);self.assertEqual(after['normalReserve'],initial['normalReserve']);self.assertEqual(after['normalCleanupReserve'],initial['normalCleanupReserve'])
    for invalid in(after['remaining'][owner]+1,True):
     unchanged=b.state_path.read_bytes()
     with self.assertRaises(ValueError):
      with b.operation({owner:invalid}):self.fail('owner overclaim acquired dispatch credit')
     self.assertEqual(b.state_path.read_bytes(),unchanged)
  final=b.snapshot();self.assertEqual(final['usedUpperBound']-initial['usedUpperBound'],sum(consumed.values()));self.assertEqual(sum(initial['remaining'].values())-sum(final['remaining'].values()),sum(consumed.values()))
  for claims in ({'unknown-owner':1},{'dto':True},{'dto':-1},{'dto':B.OWNERS['dto']+1}):
   with self.assertRaises(ValueError):
    with b.operation(claims):self.fail('invalid claim acquired dispatch credit')
 def test_each_depleted_pool_fails_before_file_without_cross_borrow(self):
  for owner,name in PATHS.items():
   with self.subTest(owner=owner):
    b=self.seed();state=b.snapshot();state['remaining'][owner]=0;b._save(state);before=b.snapshot();target=b.evidence/name
    with self.assertRaises(ValueError):b.write(owner,target,b'quota must refuse')
    self.assertFalse(target.exists());after=b.snapshot();self.assertEqual(after['phase'],'FAILURE_DRAIN');self.assertEqual(after['remaining'],before['remaining']);self.assertEqual(after['normalReserve'],before['normalReserve']);self.assertEqual(after['normalCleanupReserve'],before['normalCleanupReserve']);self.assertEqual(after['closureRemaining'],before['closureRemaining']);self.assertEqual(after['closingOwners'],before['closingOwners'])
 def test_original_escrow_refuses_every_owner_refund_before_commit(self):
  tmp=tempfile.TemporaryDirectory(prefix='fixture-owner-escrow-',dir=HERE);self.addCleanup(tmp.cleanup);base=Path(tmp.name);plan={'steps':[{'slot':f'm{3401+i:04d}'}for i in range(21)]};e=C.Escrow(base/'release','a'*64,plan,mock=True)
  initial={'release':'a'*64,'planSHA256':e.plan_sha,'mockOnly':True,'sourceIdentity':'b'*64,'remaining':dict(B.OWNERS),'closureRemaining':B.CLOSURE,'closingOwners':dict(B.CLOSING_OWNERS),'completed':0,'active':{'slot':'m3401'},'history':[],'exportUsedBytes':0}
  with e.locked():e.save(initial,'0'*64,0)
  original={p.name:p.read_bytes()for p in e.root.iterdir()if p.is_file()}
  for owner in B.OWNERS:
   local={'normalCleanupReserve':{},'normalReserve':{},'closed':True,'phase':'CLOSED','normalDrain':None,'failed':None,'inFlight':{},'leaseActors':{},'normalDrainClosed':{'release':'a'*64,'slot':'m3401','sourceIdentity':'b'*64},'sourceIdentity':'b'*64,'releaseEscrow':{'release':'a'*64,'slot':'m3401','root':str(e.root),'planSHA256':e.plan_sha},'remaining':{**B.OWNERS,owner:B.OWNERS[owner]+1},'closureRemaining':B.CLOSURE,'closingOwners':dict(B.CLOSING_OWNERS)}
   with self.subTest(owner=owner):
    with self.assertRaisesRegex(ValueError,'NO_OWNER_REFUND'):e.commit_closed('m3401',local,'c'*64)
    self.assertEqual({p.name:p.read_bytes()for p in e.root.iterdir()if p.is_file()},original)

if __name__=='__main__':unittest.main()
