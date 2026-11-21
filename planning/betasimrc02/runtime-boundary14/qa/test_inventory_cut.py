"""Real original Inventory classification; no actor, writes or PASS stubs."""
from pathlib import Path
import hashlib,json,os,sys,time,unittest
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parents[1]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT),str(HERE)]
from aeris_runtime.inventory import Inventory,avd_allocations

class ColdInventoryProof(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  old=json.loads((ROOT/'planning/betaandroid01/runtime/fresh-emulator-spec.json').read_bytes());cls.avd=Path(old['AVD']);rows=avd_allocations(cls.avd)
  cls.baseline={'format':'aeris-runtime-avd-baseline','version':1,'path':str(cls.avd.resolve()),'observedHostNs':time.monotonic_ns(),'allocatedBytes':sum(x['allocatedBytes']for x in rows.values()),'fileAllocations':rows,'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'}
 def inventory(self):
  os.environ['AERIS_CANDIDATE_DIR']=str(ROOT/'evidence/nativejournal17/candidates'/('0'*64))
  self.assertEqual(Path(sys.modules[Inventory.__module__].__file__).resolve(),HERE/'runtime/source/aeris_runtime/inventory.py')
  from aeris_runtime.integrated_release import roles
  return Inventory(ROOT/'evidence/betarc01'/roles()['fresh-install']['slot'],ROOT/'planning/betarc01',self.avd,self.baseline,artifact_root=ROOT/'evidence/nativejournal17/candidates',preview=True)
 def test_genuine_report_membership_and_no_default_witness(self):
  p=ROOT/'evidence/betarc01/reports/qualify12-fresh-install-host01.json';before=p.stat();inv=self.inventory();value=inv.cold_control_snapshot((str(p),))
  self.assertEqual(value['metadataOriginals'][str(p)],(before.st_dev,before.st_ino,before.st_mode,before.st_nlink,before.st_size,before.st_blocks,before.st_mtime_ns,before.st_ctime_ns));self.assertGreater(value['metadataBytes'],before.st_blocks*512)
  self.assertNotIn('metadataOriginals',inv());self.assertIsNone(inv._scan_local.cold_paths)
 def test_large_actual_does_not_create_membership_for_excluded_candidate_artifact(self):
  inv=self.inventory();p=ROOT/'evidence/nativejournal17/candidates/7308604a5eb18b5bf51422f775e21736b8f09eed3498cdbc1ab0a6207c1c2281/candidate.json'
  self.assertTrue(p.is_file());value=inv.cold_control_snapshot((str(p),));self.assertGreater(value['metadataBytes'],1024*1024);self.assertNotIn(str(p),value['metadataOriginals'])
 def test_retained_m33_files_are_still_current_metadata(self):
  inv=self.inventory();paths=tuple(str(ROOT/'evidence/betarc01'/slot/'avd-baseline.json')for slot in('m3301','m3302','m3303'))
  self.assertTrue(all(Path(p).is_file()for p in paths));value=inv.cold_control_snapshot(paths)
  self.assertTrue(all(p in value['metadataOriginals']for p in paths))
 def test_live_context_and_nested_witness_are_refused(self):
  inv=self.inventory();p=str(ROOT/'evidence/betarc01/reports/qualify12-fresh-install-host01.json');inv._scan_local.context=('not a publication',1)
  with self.assertRaisesRegex(ValueError,'COLD_CONTROL_NO_LIVE'):inv.cold_control_snapshot((p,))
  inv._scan_local.context=None;inv._scan_local.cold_paths=frozenset((p,))
  with self.assertRaisesRegex(ValueError,'COLD_CONTROL_NO_LIVE'):inv.cold_control_snapshot((p,))
if __name__=='__main__':unittest.main()
