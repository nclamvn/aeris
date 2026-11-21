"""Real Escrow files with explicit actor-disabled seeded mock ownership.

These tests do not qualify source publication, Android or a flight. Publication
and actual Inventory integration are separate entry/independent checks.
"""
from pathlib import Path
import hashlib,os,sys,tempfile,unittest
from unittest.mock import patch
HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parents[2]))
sys.path.insert(0,str(HERE/'runtime/source'))
from aeris_runtime.metadata_campaign import Escrow,future_plan,verify_cold_inventory
from aeris_runtime.integrated_release import config,roles
from aeris_runtime.metadata_budget import OWNERS,CLOSURE,CLOSING_OWNERS,encoded
from aeris_runtime.resource_model import live_projection

class CampaignTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='unit-escrow-',dir=HERE)
  self.home=Path(self.tmp.name);self.plan=config();self.identity='a'*64;self.release='b'*64
  self.escrow=Escrow(self.home/'release',self.release,self.plan,mock=True)
 def tearDown(self):self.tmp.cleanup()
 def actual(self):return 40*2**20+sum(p.stat().st_blocks*512 for p in self.home.rglob('*')if p.is_file())
 def local(self,slot,claim,remaining):
  return {'phase':'CLOSED','closed':True,'failed':None,'normalDrain':None,'inFlight':{},'leaseActors':{},
   'normalReserve':{},'normalCleanupReserve':{},'normalDrainClosed':{'release':self.release,'slot':slot,'sourceIdentity':self.identity},
   'sourceIdentity':self.identity,'remaining':remaining,'closureRemaining':CLOSURE,'closingOwners':dict(CLOSING_OWNERS),
   'releaseEscrow':claim,'campaignFutureOtherBytes':claim['futureOtherBytes'],'usedUpperBound':self.actual(),
   'exports':{},'campaignPriorExportBytes':0}
 def put_closed(self,slot,local):
  root=self.home/slot;directory=root/'metadata-budget';directory.mkdir(parents=True)
  (directory/'metadata-ledger.json').write_bytes(encoded(local));(directory/'metadata-ledger.lock').touch()
  reports=root/'reports';reports.mkdir();raw=b'{"status":"MOCK_COMPONENT_CLOSED"}\n';(reports/'owner-terminal.json').write_bytes(raw)
  return hashlib.sha256(raw).hexdigest()
 def test_all21_roles_shared_owners_43_states_and_restart(self):
  remaining=dict(OWNERS)
  for index,(role,row)in enumerate(roles().items()):
   slot=row['slot'];claim=self.escrow.claim(slot,self.actual(),self.identity)
   self.assertEqual(claim['remaining'],remaining)
   remaining=dict(remaining);remaining['audit']-=4096
   local=self.local(slot,claim,remaining);terminal_sha=self.put_closed(slot,local)
   self.assertTrue(live_projection(local).capacity_fits)
   result=self.escrow.commit_closed(slot,local,terminal_sha)
   self.assertEqual(result['completed'],index+1);self.assertFalse(result['authorityRestored'])
   reconstructed=Escrow(self.escrow.root,self.release,self.plan,mock=True)
   state,_,n=reconstructed.read()
   self.assertEqual(n,2*(index+1)+1)
   self.assertEqual(reconstructed.verify_closed_versions(state),index+1)
   self.assertEqual(state['remaining'],remaining)
   self.assertEqual(state['closureRemaining'],CLOSURE)
  self.assertEqual(n,43)
  self.assertEqual(remaining['audit'],OWNERS['audit']-21*4096)
  self.assertEqual(future_plan(self.plan,completed=21,snapshots=43,lock_present=True)['ledgerVersionBytes'],0)
  with self.assertRaisesRegex(ValueError,'COMPLETE_NO_ACTOR_REENTRY'):self.escrow.claim(slot,self.actual(),self.identity)
 def test_failed_active_owner_cannot_close_or_reclaim(self):
  rows=list(roles().items());slot=rows[0][1]['slot'];claim=self.escrow.claim(slot,self.actual(),self.identity)
  local=self.local(slot,claim,dict(OWNERS));local.update(phase='FAILURE_DRAIN',closed=False,failed={'primary':'original'},inFlight={'held-original':{'guardian':4096}})
  before={p.name:p.read_bytes()for p in self.escrow.root.iterdir()if p.is_file()}
  with self.assertRaisesRegex(ValueError,'NO_LIVE_WRITER'):self.escrow.commit_closed(slot,local,'f'*64)
  with self.assertRaisesRegex(ValueError,'ACTIVE_OR_ORDER'):self.escrow.claim(rows[1][1]['slot'],self.actual(),self.identity)
  self.assertEqual(before,{p.name:p.read_bytes()for p in self.escrow.root.iterdir()if p.is_file()})
  self.assertEqual(local['inFlight'],{'held-original':{'guardian':4096}})
 def test_uncertain_checkpoint_has_no_retry_or_credit(self):
  primary=OSError('original-marker-fsync')
  with self.escrow.locked():
   with patch('aeris_runtime.metadata_campaign.os.fsync',side_effect=primary):
    with self.assertRaises(OSError)as caught:self.escrow.save({'incomplete':'component-seed'},'0'*64,0)
  self.assertIs(caught.exception,primary)
  self.assertTrue((self.escrow.root/'intent-0000.json').exists())
  with self.assertRaisesRegex(ValueError,'UNCERTAIN_PUBLICATION_NO_RETRY'):self.escrow.read()
 def test_genuine_inventory_method_binding_rejects_instance_and_class_shims(self):
  from aeris_runtime.inventory import Inventory
  obj=Inventory.__new__(Inventory)
  self.assertTrue(verify_cold_inventory(obj))
  obj.cold_control_snapshot=lambda paths:{'metadataBytes':0}
  with self.assertRaisesRegex(ValueError,'INSTANCE_SCAN_OVERRIDE'):verify_cold_inventory(obj)
  del obj.cold_control_snapshot
  with patch.object(Inventory,'cold_control_snapshot',lambda self,paths:{'metadataBytes':0}):
   with self.assertRaisesRegex(ValueError,'HELD_EXECUTING_SCAN_SOURCE'):verify_cold_inventory(obj)
 def test_capacity_is_distinct_from_unproved_nominal_workload(self):
  from aeris_runtime.startup_budget import require_budget
  result=require_budget('fresh-install')
  self.assertTrue(result['capacityAdmitted'])
  self.assertTrue(result['admitted'])
  self.assertFalse(result['normalWorkloadQualified'])
  self.assertEqual(result['normalWorkloadStatus'],'UNPROVED')
  self.assertEqual(result['qualificationScope'],'FUNDED_BOUNDED_RUNTIME_COST_OBSERVATION_NOT_NOMINAL21_ACCEPTANCE')
  self.assertFalse(result['actorsAuthorized'])

if __name__=='__main__':unittest.main()
