"""Replay original failed-slot bytes; no SDK launch, mutation or acceptance."""
from pathlib import Path
from unittest.mock import patch
import json,os,sys,unittest
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'planning/betaandroid01/runtime/source'),str(R)];os.environ['AERIS_REPOSITORY_ROOT']=str(R)
from aeris_runtime.sdk_shutdown05 import bootstrap_boot
from aeris_runtime.release_plan_h13 import role
class Stop(unittest.TestCase):
 def setUp(self):
  self.q=json.loads((R/'evidence/betaandroid02/candidate02.json').read_bytes());self.root=R/'evidence/betarc01/m2001/guardian';self.role=role('sdk-first');self.role['slot']='m2001';self.role['run']='beta-rc01-fresh-sdk-first';self.digest=self.q['candidateSHA256'];self.selected=str(R/self.q['candidatePath'])
 def replay(self,digest=None):
  with patch.dict(os.environ,{'AERIS_CANDIDATE_DIR':self.selected}),patch('aeris_runtime.release_plan_h13.role_for_slot',return_value=('sdk-first',self.role)),patch('aeris_runtime.fresh_qualification.role_for_slot',return_value=('sdk-first',self.role)):
   return bootstrap_boot(self.root,digest or self.digest)
 def test_original_fresh_boot_join(self):
  p=self.replay();self.assertEqual(p['bootUUID'],'09678560-d253-46a6-9114-f3a8165d987e');self.assertEqual(len(p['reportSHA256']),64)
 def test_other_candidate_rejected(self):
  with self.assertRaises(RuntimeError):self.replay('f'*64)
 def test_boot_without_byte_verifier_rejected(self):
  with patch('aeris_runtime.fresh_qualification.verify_sdk',side_effect=ValueError('MOCK_BAD_ORIGINAL')):
   with self.assertRaises(ValueError):self.replay()
 def test_failed_slot_stays_failed(self):
  self.assertEqual(json.loads((self.root/'closure.json').read_bytes())['SDKStop']['status'],'FAILED_DISPOSAL_NOT_NORMAL');self.assertEqual(json.loads((self.root.parent/'diagnostics/guardian-process/close.json').read_bytes())['exit'],1)
if __name__=='__main__':unittest.main()
