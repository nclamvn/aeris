"""Genuine loaded-source state and predispatch refusal, no actor or evidence IO."""
from pathlib import Path
import hashlib,os,sys,unittest
from unittest.mock import patch
from . import history_phase as P,history as H,diagnostic_pack as D
NAMES=('history_phase.py','root.py','history.py','lifecycle.py','administrative.py','run_role.py','admission.py','reader_contract.py','profile.py')
def graph():return {'pins':{str((P.HERE/n).relative_to(P.ROOT)):hashlib.sha256((P.HERE/n).read_bytes()).hexdigest()for n in NAMES}}

class PhaseEntry(unittest.TestCase):
 def setUp(self):self.old=(P._ACTIVE,P._OWNER_PID);P._ACTIVE=None;P._OWNER_PID=None
 def tearDown(self):
  if P._ACTIVE is not None:P._ACTIVE.audit_active=False;P._ACTIVE.restore()
  P._ACTIVE,P._OWNER_PID=self.old
 def test_actual_loaded_contract_before_after_bind_and_owned_state_negative(self):
  g=graph();self.assertTrue(P.support_contract(g)['supported']);s=P._Session('fresh-install','a'*64).enter()
  self.assertTrue(P.support_contract(g)['supported']);s.bind(g);s.begin_history(s.role);self.assertTrue(P.support_contract(g)['supported'])
  old=s.thread;s.thread+=1
  try:self.assertFalse(P.support_contract(g)['supported'])
  finally:s.thread=old
  with patch.object(P,'MARKER_BYTES',8192):self.assertFalse(P.support_contract(g)['supported'])
 def test_unsafe_startup_is_unknown_additive_budget_before_any_spawn(self):
  with patch.dict(os.environ,{'PYTHONPROFILEIMPORTTIME':'1'}),patch('subprocess.Popen',side_effect=AssertionError('Must not start Root'))as spawn:
   proof=P.support_contract(graph());self.assertFalse(proof['supported']);self.assertIn('UNSUPPORTED_PYTHON_ENVIRONMENT',proof['reasons'])
   denied=D.full_campaign_budget(allocated=962560,cap=1152*1024,source_eligibility=proof);self.assertEqual(denied['futurePhysicalBoundBytes'],236*1024);self.assertFalse(denied['admitted']);spawn.assert_not_called()
  good=D.full_campaign_budget(allocated=962560,cap=1152*1024,source_eligibility=P.support_contract(graph()));self.assertEqual(good['futurePhysicalBoundBytes'],204*1024);self.assertTrue(good['admitted']);self.assertEqual(good['hardEnvelopeBytes']-good['projectedBytes'],8192)
 def test_post_handoff_history_reentry_keeps_primary_and_never_publishes(self):
  s=P._Session('fresh-install','a'*64).enter();s.phase='CONSUMED';s.restore()
  with patch.object(H,'_run',side_effect=AssertionError('Must not enter reader or child'))as run,patch('subprocess.Popen',side_effect=AssertionError('No process'))as spawn:
   with self.assertRaisesRegex(ValueError,'HISTORY_ONCE_BEFORE_ACTORS'):H.run({},s.role)
   run.assert_not_called();spawn.assert_not_called()

if __name__=='__main__':unittest.main()
