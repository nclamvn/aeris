"""Merged runtime identity, cap closure and real metadata-inventory role progression."""
from pathlib import Path
import contextlib,hashlib,json,os,sys,tempfile,time,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
from planning.betasimrc02.g3merge import derive,admission
class Identity(unittest.TestCase):
 def test_exact_finite_derivation_and_immutable_base(self):
  d=json.loads((HERE/'derivation01.json').read_bytes());self.assertEqual(d['sourceFiles'],182);self.assertEqual(set(d['changedFiles']),derive.CHANGED)
  for n,h in d['baseSourceSHA256'].items():self.assertEqual(hashlib.sha256((derive.BASE/Path(*Path(n).parts[1:])).read_bytes()).hexdigest(),h)
  for n,h in d['sourceSHA256'].items():self.assertEqual(hashlib.sha256((HERE/'runtime/source'/n).read_bytes()).hexdigest(),h)
 def test_exact_android_preimage_and_three_tokens_only(self):
  base=(derive.BASE/'android.py').read_bytes();actual=(HERE/'runtime/source/aeris_runtime/android.py').read_bytes()
  self.assertEqual(actual,base.replace(b'__name__in(',b'__name__ in ('));self.assertEqual(hashlib.sha256(actual).hexdigest(),derive.PATCH_SHA)
 def test_single_cap_all_actor_and_policy_bindings(self):
  from aeris_runtime.pipeline_contract import artifact_cap_contract,metadata_cap_contract,require_closed_contract
  c=artifact_cap_contract({'artifactCapBytes':40*2**20});self.assertEqual(c['capBytes'],40*2**20);self.assertEqual(len(c['actorSourceBindings']),5)
  self.assertEqual(set(c['resourcePolicyReserves'].values()),{40*2**20});self.assertEqual(metadata_cap_contract()['capBytes'],100*2**20)
  self.assertEqual(require_closed_contract()['sourceFiles'],182)
 def test_previous32_refuses_boundary_new40_admits(self):
  from aeris_runtime.candidate import artifact_cap_admitted,CAP
  self.assertEqual(CAP,40*2**20)
  for n in (32*2**20+1,34*2**20,40*2**20):self.assertGreater(n,32*2**20);self.assertTrue(artifact_cap_admitted(n))
  for n in (-1,40*2**20+1,True,1.0):self.assertFalse(artifact_cap_admitted(n))
 def test_six_mib_version_reserve_unchanged_and_actual_accounting(self):
  from aeris_runtime import inventory
  with patch.object(inventory,'Inventory',side_effect=ValueError('bounded-no-profile-fixture')),patch.object(admission,'allocated_artifact_union',return_value=34*2**20):
   q=admission._whole_release('fresh-install');self.assertEqual(q['artifactVersionReserveBytes'],6*2**20);self.assertTrue(q['artifactWholeAdmitted'])
  with patch.object(inventory,'Inventory',side_effect=ValueError('bounded-no-profile-fixture')),patch.object(admission,'allocated_artifact_union',return_value=34*2**20+1):self.assertFalse(admission._whole_release('fresh-install')['artifactWholeAdmitted'])
 def test_all21_role_shapes_order_and_safety_unchanged(self):
  from aeris_runtime.integrated_release import config,roles
  old=json.loads((derive.BASE/'assets/integrated-release.json').read_bytes());v=config();self.assertEqual(len(roles()),21)
  self.assertEqual(v['guards'],old['guards']);self.assertEqual(v['metadataCapBytes'],old['metadataCapBytes'])
  for a,b in zip(old['steps'],v['steps']):
   for k in set(a)-{'slot','run'}:self.assertEqual(a[k],b[k])
   self.assertTrue(b['slot'].startswith(('m28','g7')));self.assertTrue(b['run'].startswith('beta-rc01-mrg-'))
 def test_bad_role_cannot_select_or_fallback_to_first_slot(self):
  for role in (None,'unknown','install','m2801'):
   with self.assertRaisesRegex(ValueError,'DECLARED_ROLE'):admission.assess(role)
 def test_completed_command_diagnostics_current_both_failed_slots_and_all_escrows_held(self):
  source=(HERE/'runtime/source/aeris_runtime/inventory.py').read_text()
  for name in ('m2601','m2701','release-g3-live','release-g3-reader','release-g3-merge','evidence/betasim-g3-command'):self.assertIn(name,source)
  d=json.loads((HERE/'derivation01.json').read_bytes());g=d['productSourceSHA256']
  for name in (derive.AUTH,derive.FAILED):self.assertEqual(g[name],hashlib.sha256((ROOT/name).read_bytes()).hexdigest())
 def test_historical_policy_unchanged_new_authorization_exact(self):
  old=json.loads((derive.BASE/'assets/resource-policy.json').read_bytes());new=json.loads((HERE/'runtime/source/aeris_runtime/assets/resource-policy.json').read_bytes())
  for k in old:
   if k.endswith('Amendment'):self.assertEqual(new[k],old[k])
  a=new['g3MergeArtifact40Amendment'];self.assertEqual(a['futureVersionReserveBytes'],6*2**20);self.assertEqual(a['authorizationSHA256'],derive.AUTH_SHA)
class RealInventory(unittest.TestCase):
 def test_next_unused_role_real_inventory_after_install_and_refuse_occupied(self):
  from aeris_runtime import inventory,product_inputs,history_storage,input_roles10,integrated_release
  # Synthetic bounded filesystem; genuine Inventory constructor, traversal,
  # actual allocation counters and source-derived role table are not mocked.
  with tempfile.TemporaryDirectory(prefix='mock-inventory-',dir=HERE)as tmp,contextlib.ExitStack()as stack:
   repo=Path(tmp);scope=repo/'evidence/betarc01';scope.mkdir(parents=True);planning=repo/'planning/betarc01';planning.mkdir(parents=True)
   avd=repo/'avd';avd.mkdir();selected=repo/'selected.txt';selected.write_text('source')
   for root in ('aeris_runtime','native/mission-runtime','native/betasim-integrated01','native/betasim-application09'):(repo/root).mkdir(parents=True)
   contract=repo/'closure.json';contract.write_text(json.dumps({'pins':{'selected.txt':'not-used-for-size'}}))
   (scope/'m2801').mkdir();(scope/'m2801'/'retained.json').write_text('original install evidence')
   for n in ('m2601','m2701','release-g3-live','release-g3-reader','release-g3-merge'):(scope/n).mkdir();(scope/n/'original').write_text(n)
   for n in ('betasim-g3-gate','betasim-g3-reader','betasim-g3-command'):(repo/'evidence'/n).mkdir();(repo/'evidence'/n/'proof').write_text(n)
   baseline={'format':'aeris-runtime-avd-baseline','version':1,'path':str(avd.resolve()),'observedHostNs':time.monotonic_ns(),'allocatedBytes':0,'fileAllocations':{},'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'}
   stack.enter_context(patch.object(inventory,'repository',return_value=repo));stack.enter_context(patch.object(product_inputs,'CONTRACT',contract))
   stack.enter_context(patch.object(history_storage,'history_roots',return_value=[]));stack.enter_context(patch.object(input_roles10,'inputs',return_value=[]))
   stack.enter_context(patch.object(inventory,'allocated_artifact_union',return_value=0));stack.enter_context(patch.object(inventory,'artifact_roots',return_value=()))
   # Actual requested source role sdk-first -> m2802. Existing m2801 remains
   # current shared metadata rather than being retried, hidden or discounted.
   role=integrated_release.roles()['sdk-first'];self.assertEqual(role['slot'],'m2802')
   q=inventory.Inventory(scope/role['slot'],planning,avd,baseline,preview=True)();self.assertGreater(q['metadataBytes'],0)
   expected=sum(p.stat().st_blocks*512 for p in repo.rglob('*')if p.is_file()and p not in (contract,))
   self.assertEqual(q['metadataBytes'],expected)
   with self.assertRaisesRegex(ValueError,'PREVIEW_NO_EXISTING_SLOT'):inventory.Inventory(scope/'m2801',planning,avd,baseline,preview=True)
 def test_whole_forecast_passes_exact_requested_role_to_real_inventory(self):
  from aeris_runtime import inventory
  for name,row in __import__('aeris_runtime.integrated_release',fromlist=['roles']).roles().items():
   seen=[]
   class RecordingInventory(inventory.Inventory):
    def __init__(self,evidence,*args,**kw):seen.append(Path(evidence).name);raise ValueError('STOP_BEFORE_ANY_ACTOR')
   with self.subTest(role=name),patch.object(inventory,'Inventory',RecordingInventory),patch.object(admission,'allocated_artifact_union',return_value=0):
    q=admission._whole_release(name);self.assertEqual(seen,[row['slot']]);self.assertEqual(q['previewSlot'],row['slot']);self.assertFalse(q['metadataSourceInventoryAdmitted'])
if __name__=='__main__':unittest.main()
