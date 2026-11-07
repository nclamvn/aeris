"""Actual source/archive validation and negative mutations, no runtime actors."""
from pathlib import Path
import copy,hashlib,json,os,sys,unittest
R=Path(__file__).resolve().parents[2];S=Path(__file__).resolve().parent/'runtime/source'
os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.path[:0]=[str(S),str(R)]
from aeris_runtime.candidate import _product_native_verify,CAP
from aeris_runtime.pipeline_contract import require_closed_contract,artifact_cap_contract
from aeris_runtime.release_plan_h13 import plan,role
from aeris_runtime.product_inputs import validate
from aeris_runtime.policy import case_budget
class Native(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.new=json.loads((R/'evidence/betaandroid01/fresh-native-build01.json').read_bytes());cls.old=json.loads((R/'evidence/nativejournal17/candidates/418e0c1edd044433e8fc63f6d2bd64b22bcfc423740fdeeeefed52e353a27110/native-build-receipt.json').read_bytes())
 def verify(self,r):return _product_native_verify(r,(R/r['inputArchive']).read_bytes(),(R/r['apk']).read_bytes())
 def test_old17_still_accepted(self):self.assertEqual(self.verify(self.old)['sourceCount'],17)
 def test_new18_accepted(self):self.assertEqual(self.verify(self.new)['sourceCount'],18)
 def test_new_without_feature_flag_rejected(self):
  q=copy.deepcopy(self.new);q.pop('freshRegistry17Authorized')
  with self.assertRaises(ValueError):self.verify(q)
 def test_old_cannot_claim_fresh(self):
  q=copy.deepcopy(self.old);q['freshRegistry17Authorized']=True
  with self.assertRaises(ValueError):self.verify(q)
 def test_wrong_source_rejected(self):
  q=copy.deepcopy(self.new);k=next(iter(q['sourcePins']));q['sourcePins'][k]='a'*64
  with self.assertRaises(ValueError):self.verify(q)
 def test_extra_source_rejected(self):
  q=copy.deepcopy(self.new);q['sourcePins']['planning/betaandroid01/native/extra.java']='a'*64;q['sourceCount']+=1
  with self.assertRaises(ValueError):self.verify(q)
 def test_apk_mutation_rejected(self):
  r=self.new;b=(R/r['apk']).read_bytes();bad=b[:-1]+bytes([b[-1]^1])
  with self.assertRaises(ValueError):_product_native_verify(r,(R/r['inputArchive']).read_bytes(),bad)
 def test_archive_mutation_rejected(self):
  r=self.new;b=(R/r['inputArchive']).read_bytes();bad=b[:-1]+bytes([b[-1]^1])
  with self.assertRaises(ValueError):_product_native_verify(r,bad,(R/r['apk']).read_bytes())
class Policy(unittest.TestCase):
 def test_cap_shared_all_actors(self):self.assertEqual(artifact_cap_contract()['capBytes'],22*2**20)
 def test_no_input_or_time_guard_change(self):
  old=json.loads((R/'planning/betarc01/active/source/aeris_runtime/assets/resource-policy.json').read_bytes());new=json.loads((S/'aeris_runtime/assets/resource-policy.json').read_bytes())
  self.assertEqual(new['diskGuardPolicy'],old['diskGuardPolicy'])
  self.assertEqual(case_budget(30*2**30,180)['floorBytes'],10*2**30)
  from aeris_runtime.pipeline_contract import health_contract
  self.assertEqual(health_contract()['readDeadlineNs'],100_000_000)
 def test_old_roles_preserved(self):
  old=json.loads((R/'planning/betarc01/active/source/aeris_runtime/assets/release-plan-h13.json').read_bytes())
  for n,r in old['roles'].items():self.assertEqual(role(n),r)
  self.assertEqual(role('fresh-install')['slot'],'m1905');self.assertEqual(role('fresh-install')['newGenerations'],0)
 def test_closed_pipeline(self):self.assertTrue(require_closed_contract()['metadataBoundaryClosed'])
 def test_product_graph(self):self.assertIn('planning/betaandroid01/runtime/fresh.py',validate()['pins'])
 def test_original_sources_unchanged(self):
  report=json.loads((R/'evidence/betaandroid01/runtime-stage01.json').read_bytes())
  for n,h in report['originalSourcePins'].items():self.assertEqual(hashlib.sha256((R/n).read_bytes()).hexdigest(),h,n)
if __name__=='__main__':unittest.main()
