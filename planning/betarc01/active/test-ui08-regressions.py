"""Unchanged guard regressions; only explicit current finite-epoch expectations adapt."""
from pathlib import Path
import copy,importlib.util,signal,unittest
from unittest.mock import patch
B=Path(__file__).resolve().parent

def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
D=module('dualstack07_regression',B/'test-dualstack07.py');L=module('release13_regression',B/'test-release-plan-h13.py')
class CRegression(D.CRegression):pass
class AdmissionRegression(D.AdmissionRegression):pass
class ShutdownRegression(D.DualStack):
 def test_current_finite_roles_history(self):
  self.assertEqual(D.OLD.R.sdk_slots(),('m1701','m1702'));self.assertEqual(len(D.OLD.R.plan()['roles']),18);self.assertEqual(len(D.OLD.HS.history_roots(D.ROOT/'evidence/betarc01')),35)
  for n in('m1401','m1501','m1502','g107','m1105','m1601','m1602','g108','m1605'):
   with self.assertRaises(ValueError):D.OLD.R.role_for_slot(n)
class ReleaseRegression(L.ReleasePlan):
 def test_foreign_historical_slots_and_budget_discount_refused(self):
  for slot in('g106','g107','m1001','m901','m1106','other'):
   with self.assertRaises(ValueError):L.P.role_for_slot(slot)
  with self.assertRaises(ValueError):L.P.role('foreign')
  with self.assertRaisesRegex(ValueError,'REMAINING'):L.rc01.generation_forecast(0,L.P.slot('link-loss'),remaining_generations=0)
 def test_first_sdk_schema_rejects_wrong_candidate_boot_and_promoted_prior(self):
  prior={'scope':'CURRENT_FORENSIC_M1105_NORMAL_RAW_ANCHOR_NOT_QUALIFICATION','slot':'m1105','candidateSHA256':'9be2101b65340451f7e8642599201f68a4bb2508b8e3c398af9d7f6ca6e11b56','reportSHA256':'b'*64,'kernelBootUUID':'a741fb35-4aa8-413b-86ef-105e732bc107'};manifest={'native':{'APK_SHA256':'c'*64}}
  proof={'format':'aeris-h13-root-sdk-prerequisite','version':1,'status':prior['scope'],'candidateSHA256':'a'*64,'role':'sdk-first','slot':L.P.slot('sdk-first'),'selectedAPKSHA256':'c'*64,'priorSlot':prior['slot'],'priorCandidateSHA256':prior['candidateSHA256'],'priorReportSHA256':prior['reportSHA256'],'priorKernelBootUUID':prior['kernelBootUUID'],'priorWasMeasurement':False,'authorityRestorable':False}
  with patch.object(L.C,'prior_for_role',return_value=prior):
   self.assertEqual(L.C.require_sdk_prerequisite(proof,'sdk-first','a'*64,manifest),prior)
   for key,value in [('candidateSHA256','d'*64),('priorKernelBootUUID','foreign'),('priorWasMeasurement',True),('slot','m1001'),('status','QUALIFIED')]:
    v=copy.deepcopy(proof);v[key]=value
    with self.assertRaises(ValueError):L.C.require_sdk_prerequisite(v,'sdk-first','a'*64,manifest)
if __name__=='__main__':signal.alarm(90);unittest.main(verbosity=2)
