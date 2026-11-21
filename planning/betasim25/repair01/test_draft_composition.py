"""Actual DRAFT entry/source calls and owned FD fixtures; no actor qualification."""
from pathlib import Path
import ast,hashlib,importlib,json,os,shutil,sys,tempfile,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3]
HERE=ROOT/'planning/betasimrc02/runtime-betasim25-repair01'
sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
sys.dont_write_bytecode=True
AREA='planning.betasimrc02.runtime-betasim25-repair01'
E=importlib.import_module(AREA+'.entry')
EARLY=importlib.import_module(AREA+'.early_epoch')
from aeris_runtime.fence_component import SupervisorFence,observe_lock,FenceError

class DraftComposition(unittest.TestCase):
 def test_actual_product_and_writer_source_closure(self):
  from aeris_runtime.product_inputs import validate
  from aeris_runtime.pipeline_contract import require_closed_contract
  graph=validate();closed=require_closed_contract()
  self.assertEqual(len(graph['pins']),483);self.assertEqual(closed['sourceFiles'],198)
  self.assertEqual(closed['sites'],317);self.assertTrue(closed['allOtherRuntimeGatesStillRequired'])
 def test_actual_generator29b_and_profile_reader(self):
  spec=json.loads((HERE/'fresh-emulator-spec.json').read_bytes())
  gate=importlib.import_module(AREA+'.bootstrap.avd_gate');contract=importlib.import_module(AREA+'.profile_contract')
  self.assertEqual(hashlib.sha256((HERE/'profile_contract.py').read_bytes()).hexdigest(),'29b3efe33a26ec66bddf8f4c02a86a3a998f8097a22c97efbf8b4ff39c1c645b')
  base=json.loads((ROOT/'planning/betasimrc02/runtime-betasim25/fresh-emulator-spec.json').read_bytes())
  self.assertEqual(contract.derive_spec(base,ROOT,gate),spec)
  actual=E.profile_data_screen();self.assertEqual(actual['spec'],spec)
  self.assertIn('runtime-betasim25-repair01',spec['AVD'])
 def test_actual_fresh_absence_data_not_actor_authority(self):
  before={k:os.environ.get(k)for k in('AERIS_CANDIDATE_DIR','AERIS_CANDIDATE_SHA256')}
  os.environ.update(AERIS_CANDIDATE_DIR=str(ROOT/'evidence/nativejournal17/candidates'/('0'*64)),AERIS_CANDIDATE_SHA256='0'*64)
  try:
   path,proof=EARLY.selected_avd_data('fresh-install')
   self.assertFalse(Path(path).exists());self.assertTrue(proof.source_only)
   with self.assertRaisesRegex(ValueError,'SUBSEQUENT_ROLE_AVD_MISSING_NO_WAIVER'):EARLY.selected_avd_data('sdk-first')
  finally:
   for k,v in before.items():
    if v is None:os.environ.pop(k,None)
    else:os.environ[k]=v
 def test_no_epoch_denies_before_any_namespace(self):
  self.assertIsNone(EARLY._supervisor);self.assertIsNone(EARLY._owned)
  with self.assertRaisesRegex(ValueError,'NO_CURRENT_EPOCH'):EARLY.check_ingress()
  with self.assertRaisesRegex(ValueError,'WITHOUT_SUPERVISOR'):EARLY.root_spawn_kwargs('fresh-install',{})
  with self.assertRaisesRegex(ValueError,'MISSING_SUPERVISOR'):EARLY.prepare_registry('fresh-install')
  self.assertFalse((ROOT/'evidence/betarc01/reports/betasim25-repair01-ownership').exists())
 def test_existing_selected_profile_uses_strict_actual_baseline_fixture(self):
  # Explicit owned path-selection DATA seam; no C0/profile/actor qualification.
  from aeris_runtime import integrated_release
  fixture=Path(tempfile.mkdtemp(prefix='codex-tmp-draft-avd-',dir=Path(__file__).parent))
  try:
   avd=fixture/'avd/aeris-beta-m1.avd';avd.mkdir(parents=True)
   (avd/'config.ini').write_bytes(b'fixture profile data\n')
   spec=json.loads((HERE/'fresh-emulator-spec.json').read_bytes());spec['AVD']=str(avd)
   cfg=integrated_release.config();cfg['profileHome']=str(fixture.relative_to(ROOT))
   with patch.object(E,'profile_data_screen',return_value={'spec':spec}),patch.object(integrated_release,'config',return_value=cfg):
    for role in('fresh-install','sdk-first','native-gate','integrated'):
     path,data=EARLY.selected_avd_data(role)
     self.assertEqual(path,avd);self.assertEqual(data['path'],str(avd));self.assertIn('config.ini',data['fileAllocations'])
    (avd/'bad-link').symlink_to(avd/'config.ini')
    with self.assertRaises(ValueError):EARLY.selected_avd_data('sdk-first')
  finally:shutil.rmtree(fixture)
 def test_actual_early_ingress_with_owned_os_fence(self):
  fixture=Path(tempfile.mkdtemp(prefix='codex-tmp-draft-epoch-',dir=Path(__file__).parent))
  fence=None
  try:
   paths=[fixture/'ledger.lock',fixture/'escrow.lock']
   for p in paths:p.touch(mode=0o600)
   fence=SupervisorFence.acquire(*paths,expected=[observe_lock(p)for p in paths]);EARLY._supervisor=fence
   EARLY.check_ingress();fence.close_signal()
   with self.assertRaises(FenceError):EARLY.check_ingress()
   with self.assertRaises(FenceError):EARLY.check_ingress()
  finally:
   EARLY._supervisor=None
   if fence is not None:fence.close()
   shutil.rmtree(fixture)
 def test_all_draft_python_syntax_without_bytecode(self):
  for p in HERE.rglob('*.py'):compile(p.read_bytes(),str(p),'exec',dont_inherit=True)

if __name__=='__main__':unittest.main()
