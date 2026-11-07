"""Public constraints for new role/budget placement, without runtime actors."""
from pathlib import Path
import hashlib,json,os,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
from aeris_runtime.integrated_release import config,roles
from aeris_runtime.metadata_campaign import CONTROL,SNAPSHOT,BLOCK
from aeris_runtime.metadata_budget import CAP,OWNERS,CLOSURE,LEDGER

class SourceContract(unittest.TestCase):
 def test_guards_not_relaxed(self):
  self.assertEqual(config()['guards'],{'hostHealthMs':100,'writerMs':200,
   'inputFreshnessMs':250,'speedup':1,'catchupCapMs':500,
   'diskFloorBytes':10*2**30,'dropFrames':False,'fsyncBeforeSensor':True})
  self.assertEqual(config()['artifactCapBytes'],32*2**20)
  self.assertEqual(config()['metadataCapBytes'],100*2**20)

 def test_observer_accounted_between_reboot_and_restart_without_native_generation(self):
  steps=config()['steps'];ids=[v['id']for v in steps]
  self.assertEqual(ids.index('ap-reboot-observation'),ids.index('ap-reboot')+1)
  self.assertEqual(ids.index('app-restart'),ids.index('ap-reboot-observation')+1)
  role=roles()['ap-observation']
  self.assertEqual((role['driver'],role['newGenerations'],role['remainingGenerations']),('observe',0,0))
  self.assertEqual(len({r['run']for r in roles().values()}),21)

 def test_full_lifetime_metadata_control_fits_existing_caps(self):
  count=len(config()['steps'])
  self.assertLessEqual((2*count+1)*(SNAPSHOT+BLOCK)+BLOCK,CONTROL)
  self.assertLessEqual(sum(OWNERS.values())+CLOSURE+count*LEDGER+CONTROL,CAP)
  self.assertEqual(CONTROL,2**20)
  self.assertFalse(config()['automaticArchive']);self.assertFalse(config()['automaticRetries'])
  self.assertFalse(config()['authorityRestorable'])

 def test_old_resource_policy_bytes_unchanged(self):
  original=ROOT/'evidence/nativejournal17/candidates/9b4b244db30d1f75459034d20619c8aae6a0595ce75bd404a359a12832e24948/source/aeris_runtime/assets/resource-policy.json'
  isolated=HERE/'runtime/source/aeris_runtime/assets/resource-policy.json'
  self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(),hashlib.sha256(isolated.read_bytes()).hexdigest())

if __name__=='__main__':unittest.main()
