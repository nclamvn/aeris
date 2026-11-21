"""Independent actual model/Escrow/bootstrap refusal, not a runtime green.
Source contracts and capacity model remain genuine; only forbidden actor and
profile/baseline boundaries are sentinels. No candidate/profile/slot is created.
"""
from pathlib import Path
from unittest.mock import patch
import hashlib,json,os,subprocess,sys,tempfile,time,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from aeris_runtime import startup_budget as S,metadata_budget as MB,metadata_campaign as MC,integrated_release as IR,product_runtime as PR
from aeris_runtime.candidate import load
from aeris_runtime.diagnostic_job import DiagnosticJob
from aeris_runtime.darwin_disk11 import HostDiskObserver
BASE='b9a8bc16477948e9b4f7480ffa092a42b57c6f8f07116c79c52ce5266a16cb56'

class PreactorBudget(unittest.TestCase):
 def test_all21_and_last_role_refuse_with_quantified_coverage_and_fixed_caps(self):
  order=list(IR.roles());self.assertEqual(len(order),21);v=S.assess(order[0])
  # Independent fixed-source byte oracle from original typed frame formats:
  # disk67, normal power313, inventory1031, local limits4200/421.
  self.assertEqual(v['guardianPerRoleDeclaredWriterComponents']['auditPermittedLogicalUpperBound'],2030051)
  self.assertEqual(v['guardianAuditFrameMaxBytes'],{'disk':67,'normalPower':313,'inventory':1031})
  self.assertEqual(v['guardianProvedConcurrentLeaseLowerBoundBytes'],2846720)
  self.assertEqual((v['ownerCaps']['guardian'],v['metadataCapBytes'],v['emergencyBytes']),(3145728,105906176,1048576))
  self.assertEqual(v['remainingRoles'],21);self.assertFalse(v['admitted']);self.assertTrue(v['blockers']);self.assertFalse(v['actorsAuthorized']);self.assertFalse(v['physicsSecondsIsGuardianLifetimeBound'])
  self.assertFalse(v['knownConcurrentStartupIsLowerBound']);self.assertIn('COARSE',v['startupBoundScope']);self.assertFalse(v['declaredEnvelopeIsActualUsageOrMinimum'])
  last=S.assess(order[-1]);self.assertEqual(last['remainingRoles'],1);self.assertFalse(last['admitted']);self.assertTrue(last['blockers'])
 def test_unknown_role_and_untrusted_balances_do_not_become_permission(self):
  role=next(iter(IR.roles()))
  with self.assertRaisesRegex(ValueError,'FOREIGN_ROLE'):S.assess('unknown')
  for bad in (True,-1,MB.OWNERS['guardian']+1):
   with self.subTest(balance=bad),self.assertRaisesRegex(ValueError,'REMAINING_SCHEMA'):S.assess(role,remaining={**MB.OWNERS,'guardian':bad})
 def test_real_escrow_claim_refuses_before_lock_root_or_any_child(self):
  temp=tempfile.TemporaryDirectory(prefix='fixture-preactor-',dir=HERE);self.addCleanup(temp.cleanup);root=Path(temp.name)/'never-created-release';plan=IR.config();slot=plan['steps'][0]['slot']
  e=MC.Escrow(root,BASE,plan,mock=True)
  with patch.object(subprocess,'Popen',side_effect=AssertionError('actor forbidden'))as popen:
   with self.assertRaisesRegex(ValueError,'PIPELINE_STARTUP_BUDGET_REFUSED'):e.claim(slot,0,'a'*64)
   popen.assert_not_called()
  self.assertFalse(root.exists())
 def test_actual_bootstrap_stops_before_baseline_budget_profile_and_children(self):
  selected=ROOT/'evidence/nativejournal17/candidates'/BASE;manifest=load(selected,BASE)
  # The signed retained candidate is an original input, never a qualification
  # of this changed source. Genuine source-closure and artifact contracts run.
  rows=IR.roles()
  for name in ('native-gate','integrated'):
   slot=rows[name]['slot'];scope=ROOT/'evidence/betarc01'/slot;self.assertFalse(scope.exists())
   owner=PR.WorkbenchRuntime.__new__(PR.WorkbenchRuntime);owner.manifest=manifest;owner.repo=ROOT;owner.root=scope;owner.budget=None;owner.campaign=None;owner.parent=os.getppid();owner.owner_deadline=time.monotonic_ns()+1800*10**9;owner.planned_seconds=rows[name]['seconds']
   with self.subTest(role=name),patch.object(PR,'capture_avd_baseline',side_effect=AssertionError('baseline/profile forbidden'))as baseline,patch.object(DiagnosticJob,'start',side_effect=AssertionError('Guardian actor forbidden'))as guardian,patch.object(HostDiskObserver,'start',side_effect=AssertionError('observer forbidden'))as observer,patch.object(subprocess,'Popen',side_effect=AssertionError('actor forbidden'))as popen:
    with self.assertRaisesRegex(ValueError,'PIPELINE_STARTUP_BUDGET_REFUSED'):owner.bootstrap()
    baseline.assert_not_called();guardian.assert_not_called();observer.assert_not_called();popen.assert_not_called()
   self.assertIsNone(owner.budget);self.assertFalse(scope.exists())

if __name__=='__main__':unittest.main()
