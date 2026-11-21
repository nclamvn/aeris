"""Proposed generator/replay checks. Never changes the failed sealed campaign."""
from pathlib import Path
import hashlib,importlib,json,sys,unittest
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
G=importlib.import_module('planning.betasimrc02.runtime-budget20.bootstrap.avd_gate')
D=importlib.import_module('planning.betasimrc02.budget20-index-followup.derive_profile')
SPEC=ROOT/'planning/betasimrc02/runtime-budget20/fresh-emulator-spec.json'
class DerivationTests(unittest.TestCase):
 def test_exact_old_failure_and_genuine_readonly_gate_replay(self):
  source=SPEC.read_bytes();base=json.loads(source);index=Path(base['prerequisites']['avdIndex']['path']);before=index.read_bytes()
  self.assertEqual(before,G.expected_index(ROOT));self.assertNotEqual(D.sha(before),base['prerequisites']['avdIndex']['sha256'])
  with self.assertRaisesRegex(ValueError,'INDEX_DIGEST'):D.validate_spec(base,ROOT,G)
  repaired=D.derive_spec(base,ROOT,G);self.assertEqual(repaired['prerequisites']['avdIndex']['sha256'],D.sha(before))
  # In-memory UNHELD spec DATA through the original read-only verifier, no C0 claim.
  proof=G.verify_pre_guardian(ROOT,repaired);self.assertFalse(proof['admission']);self.assertFalse(proof['actorStarted'])
  self.assertEqual(SPEC.read_bytes(),source);self.assertEqual(index.read_bytes(),before)
 def test_all_derived_paths_and_pins_change_together_on_unseen_roots(self):
  base=json.loads(SPEC.read_bytes());before=json.loads(json.dumps(base))
  for repo in(Path('/unseen/alpha-root'),Path('/unseen/nhóm thử nghiệm')):
   value=D.derive_spec(base,repo,G);self.assertFalse(D.validate_spec(value,repo,G)['actorsAuthorized'])
   self.assertEqual(value['prerequisites']['avdIndex']['sha256'],D.sha(G.expected_index(repo)))
   changed={'ANDROID_USER_HOME','AVD','SDK','argv','AVDConfigSHA256','prerequisites'}
   for key in base:
    if key not in changed:self.assertEqual(value[key],base[key])
  self.assertEqual(base,before)
 def test_stale_index_config_argv_and_path_are_rejected_before_seal(self):
  value=D.derive_spec(json.loads(SPEC.read_bytes()),ROOT,G)
  for key,bad in(('AVD','/foreign/avd'),('AVDConfigSHA256','0'*64),('argv',['forged-emulator'])):
   altered=json.loads(json.dumps(value));altered[key]=bad
   with self.assertRaises(ValueError):D.validate_spec(altered,ROOT,G)
  altered=json.loads(json.dumps(value));altered['prerequisites']['avdIndex']['sha256']='0'*64
  with self.assertRaisesRegex(ValueError,'INDEX_DIGEST'):D.validate_spec(altered,ROOT,G)
  with self.assertRaises(ValueError):D.derive_spec(value,Path('/unsafe/../root'),G)
  hostile=json.loads(json.dumps(value));hostile['ADB']='/x/../adb';hostile['prerequisites']['adb']['path']='/x/../adb'
  with self.assertRaisesRegex(ValueError,'ADB_ABSOLUTE_NO_PARENT'):D.derive_spec(hostile,ROOT,G)
if __name__=='__main__':unittest.main()
