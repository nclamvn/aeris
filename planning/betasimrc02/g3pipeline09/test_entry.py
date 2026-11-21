"""Genuine source/bootstrap refusal. Only actor/profile boundary sentinels.
Synthetic owner identity is not a qualified candidate or Android observation.
"""
from pathlib import Path
import json,os,sys,tempfile,time,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
import aeris_runtime
if Path(aeris_runtime.__file__).resolve()!=HERE/'runtime/source/aeris_runtime/__init__.py':raise RuntimeError('ENTRY_TEST_WRONG_RUNTIME_ORIGIN')
class BeforeActors(unittest.TestCase):
 def test_genuine_workbench_budget_refusal_precedes_all_io_or_actors(self):
  from aeris_runtime import product_runtime as P,startup_budget
  from aeris_runtime.metadata_budget import MetadataBudget
  from aeris_runtime.campaign import Campaign
  # Genuine source model and source contract execute; no model/admission stub.
  report=startup_budget.assess('fresh-install');self.assertIs(report['admitted'],False)
  base=ROOT/'evidence/nativejournal17/candidates/b9a8bc16477948e9b4f7480ffa092a42b57c6f8f07116c79c52ce5266a16cb56'
  with tempfile.TemporaryDirectory(prefix='codex-tmp-pipeline09-entry-20261109-',dir=HERE)as tmp:
   owner=object.__new__(P.WorkbenchRuntime);owner.root=Path(tmp)/'m3301';owner.repo=ROOT;owner.manifest=json.loads((base/'candidate.json').read_bytes());owner.budget=None;owner.parent=os.getppid();owner.owner_deadline=time.monotonic_ns()+30*10**9;owner.campaign=None;owner.planned_seconds=180
   with patch.object(P,'capture_avd_baseline',side_effect=AssertionError('BASELINE_BEFORE_BUDGET'))as baseline,patch.object(P.DiagnosticJob,'start',side_effect=AssertionError('ACTOR_BEFORE_BUDGET'))as actor,patch.object(MetadataBudget,'admit',side_effect=AssertionError('LEDGER_BEFORE_BUDGET'))as ledger,patch.object(Campaign,'create',side_effect=AssertionError('CAMPAIGN_BEFORE_BUDGET'))as campaign:
    with self.assertRaisesRegex(ValueError,'PIPELINE_STARTUP_BUDGET_REFUSED'):owner.bootstrap()
    baseline.assert_not_called();actor.assert_not_called();ledger.assert_not_called();campaign.assert_not_called()
   self.assertFalse(owner.root.exists())
 def test_original_guardian_cause_is_an_exact_ref_and_rejects_wrong_candidate(self):
  from aeris_runtime.product_runtime import WorkbenchRuntime
  import hashlib
  original=ROOT/'evidence/betarc01/m3303/guardian/failure.json';raw=original.read_bytes()
  with tempfile.TemporaryDirectory(prefix='codex-tmp-pipeline09-cause-20261109-',dir=HERE)as tmp:
   owner=object.__new__(WorkbenchRuntime);owner.root=Path(tmp);owner.digest='b9a8bc16477948e9b4f7480ffa092a42b57c6f8f07116c79c52ce5266a16cb56';p=owner.root/'guardian/failure.json';p.parent.mkdir();p.write_bytes(raw)
   result=owner.original_guardian_failure();self.assertEqual(result['ref']['sha256'],hashlib.sha256(raw).hexdigest());self.assertEqual(result['ref']['bytes'],len(raw));self.assertFalse(result['flightAcceptance'])
   value=json.loads(raw);value['startupCaseBudget']['candidateSHA256']='0'*64;p.write_text(json.dumps(value))
   with self.assertRaisesRegex(RuntimeError,'ORIGINAL_GUARDIAN_FAILURE_TYPED_JOIN'):owner.original_guardian_failure()
   p.unlink();self.assertIsNone(owner.original_guardian_failure())
 def test_administrative_forecast_exact_boundary_keeps_original_bounds(self):
  from planning.betasimrc02.g3boot08 import run_role as W,lifecycle as L
  from aeris_runtime.integrated_release import roles
  order=list(roles());q=W.prefix_budget(order,order[-1],allocated=0,journal_bytes=0);required=q['futurePhysicalUpperBoundBytes'];edge=L.LIMIT-required
  self.assertTrue(W.prefix_budget(order,order[-1],allocated=edge,journal_bytes=0)['admitted'])
  self.assertFalse(W.prefix_budget(order,order[-1],allocated=edge+1,journal_bytes=0)['admitted'])
  self.assertEqual((q['hardEnvelopeBytes'],q['normalRoleCompressedBytes'],q['oneFailureRoleBytes'],q['oneHistoryFailureAllowanceBytes'],q['originalTotalRawCaptureBytes']),(1152*1024,2048,160*1024,32768,131072))
if __name__=='__main__':unittest.main()
