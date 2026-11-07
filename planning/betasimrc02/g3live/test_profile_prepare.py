"""Profile preparation definition only: never provision the actual Android home."""
from pathlib import Path
from unittest.mock import patch
import ast,hashlib,os,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
from planning.betasimrc02.g3live import profile

class ProfilePreparation(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='codex-tmp-g3live-profile-definition-',dir=HERE);self.addCleanup(self.tmp.cleanup);self.fake=Path(self.tmp.name)
 def test_new_source_paths_and_import_namespace_only(self):
  source=(HERE/'profile.py').read_text()
  self.assertIn('planning/betasimrc02/g3live/fresh-emulator-spec.json',source);self.assertIn('.local/betaintegrated01/betasim-g3-live',source)
  self.assertNotIn('planning/betasimrc02/fresh-emulator-spec.json',source);self.assertNotIn('.local/betaintegrated01/betasimrc02',source)
  self.assertEqual(profile.expected_index.__module__,'planning.betasimrc02.g3live.fresh.avd_gate')
  self.assertEqual(profile.assess.__module__,'planning.betasimrc02.g3live.admission')
 def test_each_admission_refusal_creates_nothing(self):
  keys=('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')
  for key in keys:
   denied=dict.fromkeys(keys,True);denied[key]=False
   with self.subTest(key=key),patch.object(profile,'ROOT',self.fake),patch.object(profile,'assess',return_value=denied),patch('aeris_runtime.monitor.host_power',side_effect=AssertionError('power never queried after admission refusal')):
    with self.assertRaisesRegex(ValueError,'ADMISSION_REFUSED'):profile.provision()
   self.assertEqual(list(self.fake.iterdir()),[])
 def test_power_refusal_before_any_profile_path_write(self):
  with patch.object(profile,'ROOT',self.fake),patch.object(profile,'assess',return_value={'diskWholeAdmitted':True,'artifactWholeAdmitted':True,'metadataSourceInventoryAdmitted':True}),patch('aeris_runtime.monitor.host_power',return_value={'AC':False,'batteryPercent':29}):
   with self.assertRaisesRegex(ValueError,'POWER_ENTRY_GUARD'):profile.provision()
  self.assertEqual(list(self.fake.iterdir()),[])
 def test_definition_has_no_module_level_provision_or_main_execution(self):
  tree=ast.parse((HERE/'profile.py').read_text())
  self.assertFalse(any(isinstance(n,ast.If)for n in tree.body))
  self.assertFalse(any(isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)for n in tree.body))
 def test_only_declared_namespace_changes_from_original_creator(self):
  original=(ROOT/'planning/betasimrc02/profile.py').read_text().replace('planning/betasimrc02/fresh-emulator-spec.json','planning/betasimrc02/g3live/fresh-emulator-spec.json').replace('.local/betaintegrated01/betasimrc02','.local/betaintegrated01/betasim-g3-live')
  self.assertEqual((HERE/'profile.py').read_text(),original)

if __name__=='__main__':unittest.main()
