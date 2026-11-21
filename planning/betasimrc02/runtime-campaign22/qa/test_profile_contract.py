"""Actual21 read-only assembly/provision screens, not actor or C0 acceptance."""
from pathlib import Path
import hashlib,importlib,json,sys,unittest
from unittest.mock import patch
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
E=importlib.import_module('planning.betasimrc02.runtime-campaign22.entry')
B=importlib.import_module('planning.betasimrc02.runtime-campaign22.prepare_source')
G=importlib.import_module('planning.betasimrc02.runtime-campaign22.bootstrap.avd_gate')
P=importlib.import_module('planning.betasimrc02.runtime-campaign22.profile_contract')
GRAPH=json.loads((AREA/'runtime/source/aeris_runtime/assets/product-input-closure.json').read_bytes())
class ProfileTests(unittest.TestCase):
 def test_actual_assembler_and_selected_screen_use_same_contract(self):
  derived=B.derive_profile_spec();selected=json.loads((AREA/'fresh-emulator-spec.json').read_bytes());self.assertEqual(derived,selected)
  before=Path(selected['ANDROID_USER_HOME']).exists();screen=E.profile_data_screen();self.assertEqual(screen['spec'],selected);self.assertFalse(screen['actorsAuthorized'])
  self.assertEqual(selected['prerequisites']['avdIndex']['sha256'],hashlib.sha256(G.expected_index(ROOT)).hexdigest());self.assertFalse(before);self.assertFalse(Path(selected['ANDROID_USER_HOME']).exists())
 def test_stale_matching_foreign_native_path_config_argv_refuse(self):
  base=json.loads((AREA/'fresh-emulator-spec.json').read_bytes())
  def copy():return json.loads(json.dumps(base))
  stale=copy();stale['prerequisites']['avdIndex']['sha256']='66172bb62fa8e8aa3394fe51ab3f9f5ce3983c048b25a9d68bc95c68315ba6ca'
  bad_native=copy();bad_native['prerequisites']['systemImage']['sha256']='0'*64
  foreign=copy();foreign['AVD']='/matching/foreign.avd';foreign['prerequisites']['avdIndex']['path']='/matching/foreign.ini'
  bad_config=copy();bad_config['AVDConfigSHA256']='0'*64
  bad_argv=copy();bad_argv['argv']=['foreign-emulator']
  traversal=copy();traversal['ADB']='/x/../adb';traversal['prerequisites']['adb']['path']='/x/../adb'
  extra=copy();extra['prerequisites']['unregistered']={'path':'/foreign','sha256':'0'*64}
  for bad in(stale,bad_native,foreign,bad_config,bad_argv,traversal,extra):
   with self.subTest(bad=hashlib.sha256(json.dumps(bad).encode()).hexdigest()[:8]),self.assertRaises(ValueError):E.profile_validate_data(bad,GRAPH)
 def test_actual_provisioner_rejects_stale_os_data_before_any_write(self):
  spec_path=AREA/'fresh-emulator-spec.json';value=json.loads(spec_path.read_bytes());value['prerequisites']['avdIndex']['sha256']='0'*64;bad=(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode();real=Path.read_bytes;writes=[]
  def read(path):return bad if path==spec_path else real(path)
  def forbidden(*args,**kwargs):writes.append(args);raise AssertionError('no filesystem mutation before data rejection')
  with patch.object(Path,'read_bytes',read),patch.object(Path,'mkdir',forbidden),patch.object(Path,'write_bytes',forbidden),patch.object(Path,'write_text',forbidden):
   with self.assertRaises(ValueError):E.profile_provision()
  self.assertEqual(writes,[])
 def test_current_gate_computed_globals_and_cached_alias_rejected(self):
  value=json.loads((AREA/'fresh-emulator-spec.json').read_bytes())
  with patch.object(G,'CONFIG_LINES',(*G.CONFIG_LINES,'foreign = yes')):
   matching=P.derive_spec(value,ROOT,G)
   with self.assertRaisesRegex(ValueError,'COMPUTED_CONSTANT_DRIFT'):E.profile_validate_data(matching,GRAPH)
  with patch.object(E,'expected_index',lambda root:b'foreign'):
   with self.assertRaisesRegex(ValueError,'PROVISIONER_ALIASES'):E.profile_validate_data(value,GRAPH)
 def test_unseen_unicode_roots_pure_data_no_authority(self):
  base=json.loads((AREA/'fresh-emulator-spec.json').read_bytes())
  for repo in(Path('/unseen/ASCII'),Path('/unseen/nhóm thử nghiệm')):
   derived=P.derive_spec(base,repo,G);proof=P.validate_spec(derived,repo,G);self.assertFalse(proof['actorsAuthorized']);self.assertEqual(derived['prerequisites']['avdIndex']['sha256'],hashlib.sha256(G.expected_index(repo)).hexdigest())
if __name__=='__main__':unittest.main()
