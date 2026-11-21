"""Genuine Inventory membership/cut joins, read-only existing originals only."""
from pathlib import Path
import hashlib,importlib.util,sys,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[2]
sys.path[:0]=[str(BASE/'runtime/source'),str(ROOT)]
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('inventory_fixture',HERE/'test_inventory_cut.py');F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
from aeris_runtime.obligation_reader import collect_cut
from aeris_runtime.resource_model import Obligation
from aeris_runtime.metadata_campaign import verify_cold_inventory
class ActualInventoryIndependentQA(unittest.TestCase):
 @classmethod
 def setUpClass(cls):F.ColdInventoryProof.setUpClass()
 def test_actual_metadata_and_excluded_artifact_membership_twins(self):
  source=hashlib.sha256((BASE/'runtime/source/aeris_runtime/inventory.py').read_bytes()).hexdigest();fixture=F.ColdInventoryProof();inv=fixture.inventory()
  paths=['evidence/betarc01/reports/qualify12-fresh-install-host01.json','evidence/betarc01/m3301/avd-baseline.json','evidence/betarc01/m3302/avd-baseline.json','evidence/betarc01/m3303/avd-baseline.json']
  items=tuple((Obligation('actual:'+str(i),'metadata',65536,p,'READ_ONLY_ORIGINAL'),65536)for i,p in enumerate(paths));requested=tuple(str(ROOT/p)for p in paths)
  before={p:(ROOT/p).read_bytes()for p in paths};cut=collect_cut(ROOT,items,lambda:inv.cold_control_snapshot(requested),source=source)
  self.assertEqual(set(p for p,_ in cut.originals),set(paths));self.assertGreater(cut.metadata_bytes,sum(o.physical for _,o in cut.originals));self.assertEqual({p:(ROOT/p).read_bytes()for p in paths},before)
  excluded='evidence/nativejournal17/candidates/7308604a5eb18b5bf51422f775e21736b8f09eed3498cdbc1ab0a6207c1c2281/candidate.sha256';o=Obligation('excluded','metadata',65536,excluded,'READ_ONLY_NOT_METADATA')
  with self.assertRaisesRegex(ValueError,'MEMBERSHIP_JOIN'):collect_cut(ROOT,((o,65536),),lambda:inv.cold_control_snapshot((str(ROOT/excluded),)),source=source)
 def test_actual_bound_inventory_override_refused_before_any_scan(self):
  inv=F.ColdInventoryProof().inventory();self.assertTrue(verify_cold_inventory(inv))
  with patch.object(inv,'cold_control_snapshot',return_value={'metadataBytes':0,'metadataOriginals':{}})as scan:
   with self.assertRaisesRegex(ValueError,'INSTANCE_SCAN_OVERRIDE'):verify_cold_inventory(inv)
   scan.assert_not_called()
  with patch.object(type(inv),'cold_control_snapshot',lambda self,paths:{'metadataBytes':0,'metadataOriginals':{}}):
   with self.assertRaisesRegex(ValueError,'EXECUTING_SCAN_SOURCE'):verify_cold_inventory(inv)
if __name__=='__main__':unittest.main()
