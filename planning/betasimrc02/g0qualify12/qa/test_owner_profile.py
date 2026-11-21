"""Actual writer boundaries for all14 owners across21 independent mock lives.

The cumulative oracle is NOT an Escrow handoff or mission acceptance proof.
Each mock lifetime remains separate and actor-disabled; the production Escrow
has its own cold-source/closed-ledger tests in test_entry.
"""
import unittest
from . import test_member_stage as fixture
B,I,P=fixture.B,fixture.I,fixture.P

class AllOwnerBoundaries(unittest.TestCase):
 def test_21_roles_all14_actual_funded_writers_and_cumulative_oracle(self):
  from aeris_runtime.startup_budget import assess
  totals={owner:0 for owner in B.OWNERS};seen=set()
  for name,row in I.roles().items():
   b=fixture.MemberStageQA.seed(self,normal=P.GUARDIAN_NORMAL_KIB[name]*1024)
   state=b.snapshot();state['storageProfile']['role']=name;b._save(state)
   before=b.snapshot();self.assertEqual(set(assess(name)['ownerCatalogue']),set(B.OWNERS))
   for owner in B.OWNERS:
    if owner=='guardian':b.write_member_value('launch.json',{'role':name,'kind':row['kind'],'mockBoundaryOnly':True});continue
    root=b.evidence;session=root/'sessions'/'mock-role';observer=root/'observer'/'mock-role'
    if owner in('dto','stream','commands','command_receipts','requests','barriers'):path=observer/(owner+'.bin')
    elif owner=='lifecycle':path=session/'lifecycle'/'state.json'
    elif owner=='host_queries':path=session/'host-queries'/'query-output.raw'
    elif owner=='child_output':path=session/'processes'/'ap.stdout.log'
    elif owner=='monitor':path=session/'resources'/'resource-close.json'
    elif owner=='campaign':path=root/'campaign-mock.json'
    elif owner=='audit':path=session/'audit-mock.json'
    else:path=root/'reports'/'mock-boundary.json'
    # Parent/namespace blocks are explicitly inside this original held fund.
    token=b.reserve_lease({owner:16384})
    with b.use_lease(token):b.write(owner,path,b'{"fixture":"source-domain-boundary"}\n')
    b.release_lease(token)
   after=b.snapshot();self.assertEqual(after['inFlight'],{})
   self.assertEqual(after['closureRemaining'],before['closureRemaining']);self.assertEqual(after['closingOwners'],before['closingOwners'])
   charged=0
   for owner in B.OWNERS:
    used=before['remaining'][owner]-after['remaining'][owner]
    self.assertGreater(used,0);totals[owner]+=used;charged+=used;seen.add(owner)
    self.assertLessEqual(totals[owner],B.OWNERS[owner])
   self.assertEqual(charged,after['usedUpperBound']-before['usedUpperBound'])
  self.assertEqual(len(seen),14);self.assertEqual(len(I.roles()),21)
 def test_unknown_owner_cross_domain_and_after_failure_refused(self):
  b=fixture.MemberStageQA.seed(self);before=b.snapshot()
  with self.assertRaises(ValueError):b.write('unknown',b.evidence/'guardian'/'x',b'bad')
  self.assertEqual(b.snapshot()['usedUpperBound'],before['usedUpperBound'])
  b=fixture.MemberStageQA.seed(self)
  with self.assertRaises(ValueError):b.write('dto',b.evidence/'guardian'/'x',b'bad')
  b=fixture.MemberStageQA.seed(self);b.begin_failure_drain(RuntimeError('original boundary failure'));before=b.snapshot()
  for owner in B.OWNERS:
   with self.assertRaises(ValueError):b.reserve_lease({owner:1})
  after=b.snapshot();self.assertEqual(after['inFlight'],before['inFlight']);self.assertEqual(after['remaining'],before['remaining']);self.assertEqual(after['closureRemaining'],before['closureRemaining'])

if __name__=='__main__':unittest.main()
