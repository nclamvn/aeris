"""Campaign22 source/mock scope: no candidate, publication, profile or actors."""
from pathlib import Path
import hashlib,importlib,json,os,sys,unittest
from unittest.mock import patch
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
sys.dont_write_bytecode=True;sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(ROOT/'evidence/nativejournal17/candidates'/('0'*64)),AERIS_CANDIDATE_SHA256='0'*64)
P='planning.betasimrc02.runtime-campaign22.'
S=importlib.import_module(P+'funding_scope');L=importlib.import_module(P+'lifecycle');D=importlib.import_module(P+'diagnostic_pack');E=importlib.import_module(P+'entry')
from aeris_runtime import release_plan_h13 as R
class ScopeTests(unittest.TestCase):
 def test_exact_amendment_and_separate_source_permission(self):
  self.assertEqual(S.DIAGNOSTIC_CAP,L.LIMIT);self.assertEqual(L.LIMIT,1164*1024)
  v=S.permission_provenance();self.assertEqual(v['oldBytes']+v['additionalBytes'],v['newBytes']);self.assertEqual(v['additionalBytes'],12288)
  self.assertEqual(v['authorizationRef']['path'],'delivery/TIP-RUNTIME-CAMPAIGN22.md');self.assertEqual(v['authorizationRef']['sha256'],hashlib.sha256((ROOT/v['authorizationRef']['path']).read_bytes()).hexdigest())
  self.assertIn('diagnostic1152-',v['historical1152AuthorizationRef']['path']);self.assertNotEqual(v['authorizationRef'],v['historical1152AuthorizationRef']);self.assertFalse(v['liveAuthorizationFileCreated'])
  with self.assertRaisesRegex(ValueError,'EXACT_ENVELOPE'):D.full_campaign_budget(allocated=0,cap=1152*1024)
  self.assertFalse(D.full_campaign_budget(allocated=0,cap=1164*1024)['admitted']) # Unknown eligibility cannot become zero.
 def test_capacity_exact_boundary_and_wrong_types(self):
  needed=140*1024;cut=L.LIMIT-needed
  self.assertEqual(S.scope_profile()['futurePhysicalBytes'],needed);self.assertTrue(S.initial_funding(cut)['admitted'])
  self.assertFalse(S.initial_funding(cut+1)['admitted']);self.assertTrue(S.initial_funding(cut-1)['admitted'])
  for v in(True,-1,L.LIMIT+1):
   with self.assertRaises(ValueError):S.initial_funding(v)
 def test_original_caps_codec_preview_and_fresh_scope_preserved(self):
  old=ROOT/'planning/betasimrc02/runtime-profile21/runtime/source/aeris_runtime'
  for name in('metadata_budget.py','metadata_campaign.py','resource_model.py','escrow_codec.py','preview10.py','storage_profile.py'):
   self.assertEqual((AREA/'runtime/source/aeris_runtime'/name).read_bytes(),(old/name).read_bytes(),name)
  self.assertEqual(hashlib.sha256((AREA/'profile_contract.py').read_bytes()).hexdigest(),'29b3efe33a26ec66bddf8f4c02a86a3a998f8097a22c97efbf8b4ff39c1c645b')
  self.assertEqual(S.funded_roles(),('fresh-install',));self.assertEqual(R.FUNDED_EXECUTION_ROLES,S.funded_roles())
  for role in('sdk-first','sdk-second','native-gate','polygon'):
   with self.assertRaises(ValueError):S.require_funded_role(role)
   with self.assertRaises(ValueError):R.require_funded_execution_role(role)
 def test_actual_whole_guard_refuses_before_supervisor_journal(self):
  audit=importlib.import_module(P+'campaign_admission');before=self.absence()
  with patch.object(sys,'argv',[str(AREA/'entry.py')]),patch.object(E.A,'open_journal',side_effect=AssertionError('journal must not be reached')):
   with self.assertRaises(audit.WholeCampaignRefused):E.supervisor_main()
  self.assertEqual(self.absence(),before);self.assertTrue(all(before.values()))
 def test_actual_guard_applies_to_direct_continuation_and_shared_authority(self):
  audit=importlib.import_module(P+'campaign_admission');before=self.absence()
  with self.assertRaises(audit.WholeCampaignRefused):E.supervisor_publish_continuation(None,None,None,contract=None,reader=None,preserved=None,admission=None,power=None,q=None,source_eligibility=None)
  with self.assertRaises(audit.WholeCampaignRefused):R.require_execution('fresh-install','0'*64,None,None)
  self.assertEqual(self.absence(),before)
 def absence(self):
  from aeris_runtime.integrated_release import config,roles
  c=config();paths=[L.EVIDENCE,L.TERMINAL,ROOT/c['profileHome'],ROOT/c['metadataRoot'],*[ROOT/'evidence/betarc01'/r['slot']for r in roles().values()]]
  return{str(p):not p.exists()for p in paths}
if __name__=='__main__':unittest.main()
