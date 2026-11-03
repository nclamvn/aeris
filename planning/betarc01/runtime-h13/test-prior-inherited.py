"""Actual m902/G106 originals replay; mutation cases never alter old files."""
from pathlib import Path
import copy,os,sys,unittest
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3];sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'planning/betarc01/runtime-h13/source'),str(ROOT)];os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from aeris_runtime import measurement_h12 as M

class PriorTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.prior=M.prior_originals();cls.manifest=M.decode((ROOT/'evidence/nativejournal17/candidates'/cls.prior['lastVerifiedCandidateSHA256']/'candidate.json').read_bytes());cls.candidate='a'*64
  cls.proof={'format':'aeris-h12-root-measurement-prerequisite','version':1,'status':'ROOT_LAST_VERIFIED_M902_PLUS_FAILED_G106_CLOSED_NO_G106_BOOT_CLAIM','candidateSHA256':cls.candidate,'selectedAPKSHA256':cls.manifest['native']['APK_SHA256'],'authorityRestorable':False,**{k:cls.prior[k]for k in('lastVerifiedSlot','lastVerifiedCandidateSHA256','lastVerifiedReportSHA256','lastVerifiedKernelBootUUID','failedSlot','failedKernelBootUUIDCaptured')}}
 def test_actual_original_prior(self):
  p=M.require_prior(self.proof,self.manifest,self.candidate);self.assertEqual(p['lastVerifiedSlot'],'m902');self.assertFalse(p['failedKernelBootUUIDCaptured']);self.assertEqual(p['priorReconciliation']['reconciliation']['fileCount'],83)
 def test_wrong_prior_boot(self):
  v=copy.deepcopy(self.proof);v['lastVerifiedKernelBootUUID']='00000000-0000-0000-0000-000000000000'
  with self.assertRaisesRegex(ValueError,'EXACT_ROOT'):M.require_prior(v,self.manifest,self.candidate)
 def test_invented_failed_boot_field(self):
  v=copy.deepcopy(self.proof);v['failedKernelBootUUID']=v['lastVerifiedKernelBootUUID']
  with self.assertRaisesRegex(ValueError,'EXACT_ROOT'):M.require_prior(v,self.manifest,self.candidate)
 def test_foreign_native_before_actors(self):
  m=copy.deepcopy(self.manifest);m['native']['APK_SHA256']='0'*64
  with self.assertRaisesRegex(ValueError,'UNCHANGED_NATIVE'):M.require_prior(self.proof,m,self.candidate)
 def test_false_prior_candidate(self):
  v=copy.deepcopy(self.proof);v['lastVerifiedCandidateSHA256']='0'*64
  with self.assertRaisesRegex(ValueError,'EXACT_ROOT'):M.require_prior(v,self.manifest,self.candidate)
 def test_h13_foreign_slots_unadmitted(self):
  from aeris_runtime.mission16 import nominal_duration
  for slot in('m1001','g106','g108','m1106'):
   with self.assertRaises(ValueError):nominal_duration(slot,180)
 def test_cold_consumer_rejects_self_reported_prior(self):
  report=M.decode((ROOT/'evidence/betarc01/m902/reports/coldboot-h11.json').read_bytes());report.update(format='aeris-h12-status-only-observation',priorKernelBootUUID='00000000-0000-0000-0000-000000000000',priorBootScope='LAST_VERIFIED_M902_NOT_G106',failedG106BootCaptured=False)
  store=ROOT/'evidence/betarc01/m902/sessions/beta-rc01-sdk-reconcile02/android-api';owner=NS(root=ROOT/'evidence/betarc01/m1001',repo=ROOT,digest=report['candidateSHA256'],manifest=self.manifest,case={'device':NS(root=store)})
  with self.assertRaisesRegex(ValueError,'ACTUAL_PRIOR_BOOT_SCOPE'):M.verify_measurement(owner,{'statusOnlyH12':report})
 def test_h13_live_close_dispatch_requires_new_sdk_oracle(self):
  from aeris_runtime.product_runtime import WorkbenchRuntime
  from aeris_runtime import reconcile_h13
  from aeris_runtime.release_plan_h13 import sdk_slots
  for slot in sdk_slots():
   owner=WorkbenchRuntime.__new__(WorkbenchRuntime);owner.root=ROOT/'evidence/betarc01'/slot;proof={'sdkOnlyH13':{'MOCK':'INVALID'}};owner.case={'APStarted':False,'resources':NS(children={}),'companion':None,'maintenanceRC01':proof}
   with patch.object(reconcile_h13,'verify_sdk',side_effect=ValueError('H13_ORACLE_REFUSAL'))as verify:
    with self.assertRaisesRegex(ValueError,'H13_ORACLE_REFUSAL'):owner.close_sdk_only()
   verify.assert_called_once_with(owner,proof)
 def test_historical_measurement_not_live_close_scope(self):
  from aeris_runtime.product_runtime import WorkbenchRuntime
  owner=WorkbenchRuntime.__new__(WorkbenchRuntime);owner.root=ROOT/'evidence/betarc01/m1001'
  with self.assertRaisesRegex(ValueError,'FOREIGN_SLOT'):owner.close_sdk_only()

if __name__=='__main__':unittest.main()
