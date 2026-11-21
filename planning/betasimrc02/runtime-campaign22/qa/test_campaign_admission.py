"""Pure read-only audit DATA tests, not candidate/native or actor qualification."""
from pathlib import Path
import copy,importlib,sys,unittest
from unittest.mock import patch
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2];sys.path.insert(0,str(ROOT))
M=importlib.import_module('planning.betasimrc02.runtime-campaign22.campaign_admission')
S=importlib.import_module('planning.betasimrc02.runtime-campaign22.funding_scope')
REST=('polygon-1','archive-auto-first','polygon-2','polygon-3','corridor-1','archive-auto-second','corridor-2','corridor-3','archive-auto-third','link-loss','ap-reboot','ap-observation','native-restart','integrated')
IDS_REST=('polygon-1','archive-auto-first','polygon-2','polygon-3','corridor-1','archive-auto-second','corridor-2','corridor-3','archive-auto-third','link-loss','ap-reboot','ap-reboot-observation','app-restart','integrated-600')
def data():
 facts={'metadataCurrent':42962944,'metadataFuture':62783488,'metadataCap':M.CAP,'metadataModelAdmitted':True,'diagnosticActual':1048576,'diagnosticCap':M.DIAGNOSTIC_CAP,'diagnosticStable':True,'artifactCurrent':33353728,'artifactReserve':M.RESERVE,'artifactCap':M.ARTIFACT_CAP,'diskFree':40000000000,'diskRequired':35197598080,'baselineCatalogueCount':0,'sourceOnly':True,'baselinePrewriteDebitProved':False}
 raw={'actualGlobalRaw128KiBComparison':True,'actualPerRoleOffset128KiBComparison':True,'multiRoleRawScopeProved':False,'wholePhysicalSafeUpperBytes':None}
 return (M.PREFIX+REST,M.SOURCE_IDS+IDS_REST,S.funded_roles(),S.funded_roles(),S.scope_profile(),facts,raw,S.permission_provenance())
class CampaignAdmissionTests(unittest.TestCase):
 def test_fresh_true_does_not_grant_six_or_seven_role_goal(self):
  for goal,count in(('polygon',6),('corridor',7)):
   r=M._evaluate(goal,*data());self.assertTrue(r['freshCapacity']);self.assertFalse(r['wholeAdmitted']);self.assertEqual(len(r['missingRoles']),count-1)
   self.assertEqual(r['diagnostic']['prefixNecessaryLowerBytes'],144*1024);self.assertEqual(r['diagnostic']['prefixNecessaryDeficitBytes'],4096)
   self.assertEqual(r['metadata']['baselineNecessaryLowerBytes'],count*4096+8192);self.assertEqual(r['metadata']['headBeforeMissingBaselineAndNewInputsBytes'],16384)
   self.assertEqual(r['metadata']['necessaryDeficitBytes'],count*4096+8192-16384)
   self.assertIsNone(r['diagnostic']['safeWholeUpperBytes']);self.assertIsNone(r['metadata']['safePhysicalUpperBytes']);self.assertFalse(r['authorityGranted']);self.assertFalse(r['actorsStarted'])
 def test_one_guard_invokes_same_audit_and_refuses_no_permit(self):
  with patch.object(M,'_collect',return_value=data()):
   with self.assertRaises(M.WholeCampaignRefused)as caught:M.require_whole('polygon')
  self.assertTrue(caught.exception.report['freshCapacity']);self.assertFalse(caught.exception.report['wholeAdmitted'])
 def test_wrong_chain_unknown_goal_and_reused_admission_refuse(self):
  d=list(data());d[0]=tuple(x for x in d[0]if x!='unused-maintenance')+('extra',)
  with self.assertRaises(ValueError):M._evaluate('polygon',*d)
  with self.assertRaises(ValueError):M._evaluate('fresh-install',*data())
  d=list(data());d[5]={**d[5],'wholeAdmitted':True}
  with self.assertRaises(ValueError):M._evaluate('polygon',*d)
  d=list(data());d[-1]=copy.deepcopy(d[-1]);d[-1]['authorizationRef']=d[-1]['historical1152AuthorizationRef']
  with self.assertRaises(ValueError):M._evaluate('polygon',*d)
 def test_negative_bool_cap_and_uncertain_cut_do_not_get_capacity(self):
  for key,value in(('metadataCurrent',-1),('diagnosticActual',True),('diagnosticCap',1152*1024)):
   d=list(data());d[5]={**d[5],key:value}
   with self.assertRaises(ValueError):M._evaluate('polygon',*d)
  d=list(data());d[5]={**d[5],'diagnosticStable':False};r=M._evaluate('polygon',*d)
  self.assertFalse(r['freshCapacity']);self.assertFalse(r['wholeAdmitted']);self.assertIn('DIAGNOSTIC_ALLOCATION_CHANGED_DURING_COLD_CUT',r['blockers'])
if __name__=='__main__':unittest.main()
