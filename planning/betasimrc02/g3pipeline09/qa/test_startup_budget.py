"""Source-model tests, not actual Android or admitted-profile evidence."""
from pathlib import Path
import os,sys,tempfile,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)]
sys.dont_write_bytecode=True;os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from aeris_runtime import startup_budget as S,metadata_budget as B,metadata_campaign as C,integrated_release as I

class StartupBudget(unittest.TestCase):
 def test_all21_have_source_calculated_conditional_refusal(self):
  roles=I.roles();self.assertEqual(len(roles),21)
  for name in roles:
   with self.subTest(role=name):
    r=S.assess(name)
    self.assertEqual(r['admitted'],not r['blockers']);self.assertFalse(r['admitted'])
    self.assertFalse(r['actorsAuthorized']);self.assertFalse(r['authorityRestorable'])
    self.assertEqual(r['metadataCapBytes'],101*2**20)
    self.assertEqual(r['ownerCaps'],B.OWNERS);self.assertEqual(r['emergencySubcaps'],B.CLOSING_OWNERS)
    self.assertIn('COARSE',r['modelCoverage'])
 def test_third_start_reproduces_per_owner_concurrency_shortfall(self):
  remaining=dict(B.OWNERS);remaining['guardian']=2826240
  r=S.assess('sdk-second',remaining=remaining)
  self.assertEqual(r['guardianProvedConcurrentLeaseLowerBoundBytes'],2846720)
  self.assertEqual(r['guardianProvedConcurrentLeaseLowerBoundBytes']-remaining['guardian'],20480)
  self.assertIn('STARTUP_SIMULTANEOUS_OWNER:guardian',r['blockers'])
  self.assertEqual(r['guardianAuditFrameMaxBytes'],dict(disk=67,normalPower=313,inventory=1031))
  self.assertEqual(r['guardianPerRoleDeclaredWriterComponents']['auditPermittedLogicalUpperBound'],2030051)
 def test_preparation_and_live_claims_are_distinct_phases(self):
  r=S.assess('fresh-install');p=r['guardianStartupPhaseUpperBoundBytes']
  self.assertEqual(r['knownConcurrentStartupClaimsBytes']['guardian'],max(p.values()))
  self.assertFalse(r['knownConcurrentStartupIsLowerBound'])
  self.assertLess(p['preparation'],r['guardianProvedConcurrentLeaseLowerBoundBytes'])
 def test_last_role_cannot_get_green_from_unproved_small_receipts(self):
  r=S.assess('integrated')
  self.assertEqual(r['remainingRoles'],1);self.assertFalse(r['admitted'])
  self.assertGreater(r['knownConcurrentStartupClaimsBytes']['guardian'],B.OWNERS['guardian'])
 def test_remaining_and_foreign_role_are_typed(self):
  with self.assertRaisesRegex(ValueError,'FOREIGN_ROLE'):S.assess('not-a-role')
  for bad in (None,True,'3145728',-1,B.OWNERS['guardian']+1):
   with self.subTest(value=bad):
    v=dict(B.OWNERS);v['guardian']=bad
    with self.assertRaisesRegex(ValueError,'REMAINING_SCHEMA'):S.assess('fresh-install',remaining=v)
 def test_zero_pool_is_refusal_without_spawning_or_writes(self):
  with patch('subprocess.Popen',side_effect=AssertionError('NO_ACTOR')):
   r=S.assess('fresh-install',remaining={k:0 for k in B.OWNERS})
  self.assertFalse(r['admitted'])
  with self.assertRaisesRegex(ValueError,'PIPELINE_STARTUP_BUDGET_REFUSED'):
   S.require_budget('fresh-install',remaining={k:0 for k in B.OWNERS})
 def test_escrow_refuses_before_lock_or_directory(self):
  with tempfile.TemporaryDirectory(prefix='fixture-escrow-',dir=HERE)as t:
   root=Path(t)/'not-created'
   escrow=C.Escrow(root,'a'*64,I.config(),mock=True)
   with patch.object(escrow,'locked',side_effect=AssertionError('NO_LOCK_OR_PUBLICATION')):
    with self.assertRaisesRegex(ValueError,'PIPELINE_STARTUP_BUDGET_REFUSED'):
     escrow.claim(I.roles()['fresh-install']['slot'],0,'b'*64)
   self.assertFalse(root.exists())

if __name__=='__main__':unittest.main()
