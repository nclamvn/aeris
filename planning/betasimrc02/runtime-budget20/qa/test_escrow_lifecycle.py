"""Genuine selected Escrow writer/fsync/cold replay in owned local fixtures."""
from pathlib import Path
import hashlib,json,os,sys,tempfile,unittest
from unittest.mock import patch
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
from aeris_runtime.metadata_campaign import Escrow,state_name,state_logical,state_physical_bound,future_plan,PROFILE_SNAPSHOT,BLOCK
from aeris_runtime.metadata_budget import OWNERS,CLOSURE,CLOSING_OWNERS
from aeris_runtime.integrated_release import config,canonical
from aeris_runtime.escrow_codec import MAX_ENCODED

def sha(v):return hashlib.sha256(str(v).encode()).hexdigest()
def initial(plan):return dict(release=sha('release'),planSHA256=sha('placeholder'),mockOnly=True,sourceIdentity=sha('source'),remaining=dict(OWNERS),closureRemaining=CLOSURE,closingOwners=dict(CLOSING_OWNERS),completed=0,active=None,history=[],exportUsedBytes=0)
class EscrowLifecycleTests(unittest.TestCase):
 def test_all43_real_publications_exact_logical_chain_and4k_physical(self):
  p=config();v=initial(p)
  with tempfile.TemporaryDirectory(prefix='escrow20-',dir=AREA/'qa')as name:
   e=Escrow(Path(name)/'release',v['release'],p,mock=True);previous='0'*64
   with e.locked():
    for n in range(43):
     if n:
      at=(n-1)//2
      if n%2:v['active']={'slot':p['steps'][at]['slot'],'sourceIdentity':v['sourceIdentity'],'entryMetadataBytes':101*2**20,'ownerPID':os.getpid()}
      else:
       v['active']=None;v['completed']=at+1;v['history'].append({'slot':p['steps'][at]['slot'],'terminalSHA256':sha(('terminal',at)),'ledgerSHA256':sha(('ledger',at))})
     v['planSHA256']=e.plan_sha;saved=e.save(v,previous,n);logical=canonical(saved);wire=(e.root/state_name(p,n)).read_bytes();marker=json.loads((e.root/f'committed-{n:04d}.json').read_bytes())
     self.assertEqual(state_logical(wire,p),logical);self.assertLessEqual(len(wire),MAX_ENCODED);self.assertLessEqual(len(logical),PROFILE_SNAPSHOT)
     self.assertEqual((e.root/state_name(p,n)).stat().st_blocks*512,4096)
     self.assertEqual(marker,{'sequence':n,'snapshotSHA256':hashlib.sha256(logical).hexdigest()});self.assertNotEqual(marker['snapshotSHA256'],hashlib.sha256(wire).hexdigest())
     restored,previous,count=e.read();self.assertEqual(restored,saved);self.assertEqual(count,n+1);self.assertEqual(previous,hashlib.sha256(logical).hexdigest())
    self.assertEqual(len(list(e.root.glob('state-*.esc20'))),43);self.assertEqual(len(list(e.root.glob('committed-*'))),43)
    self.assertEqual(sum(x.stat().st_blocks*512 for x in e.root.iterdir()),43*8192)
   new=future_plan(p);old=dict(p);old.pop('escrowStateEncoding');legacy=future_plan(old)
   self.assertEqual(legacy['controlBytes']-new['controlBytes'],43*4096);self.assertEqual(state_physical_bound(p),4096);self.assertEqual(PROFILE_SNAPSHOT,8192)
 def test_actual_first_claim_two_states_two_markers_and_lock_bound(self):
  p=config()
  with tempfile.TemporaryDirectory(prefix='claim20-',dir=AREA/'qa')as name:
   e=Escrow(Path(name)/'release',sha('release'),p,mock=True);out=e.claim(p['steps'][0]['slot'],0,sha('source'))
   actual=sum(x.stat().st_blocks*512 for x in e.root.iterdir());self.assertEqual(actual,16384)
   self.assertEqual(out['entryChargeBytes'],2*4096+2*4096+BLOCK);self.assertGreaterEqual(out['entryChargeBytes'],actual)
   self.assertEqual(e.read()[2],2);self.assertIsNotNone(e.read()[0]['active'])
 def test_partial_state_fsync_keeps_intent_and_refuses_cold_reentry(self):
  p=config()
  with tempfile.TemporaryDirectory(prefix='uncertain20-',dir=AREA/'qa')as name:
   e=Escrow(Path(name)/'release',sha('release'),p,mock=True);v=initial(p);v['planSHA256']=e.plan_sha
   with e.locked():
    primary=OSError('exact-state-fsync-uncertainty');real=os.fsync
    def fail(fd):
     target=e.root/state_name(p,0)
     if target.exists()and os.fstat(fd).st_ino==target.stat().st_ino:raise primary
     return real(fd)
    with patch('aeris_runtime.metadata_campaign.os.fsync',side_effect=fail):
     with self.assertRaises(OSError)as caught:e.save(v,'0'*64,0)
    self.assertIs(caught.exception,primary);self.assertTrue((e.root/'intent-0000.json').exists());self.assertTrue((e.root/state_name(p,0)).exists())
    with self.assertRaisesRegex(ValueError,'UNCERTAIN'):e.read()
    with self.assertRaises(FileExistsError):e.save(v,'0'*64,0)
 def test_legacy_json_cold_path_remains_unchanged(self):
  p=dict(config());p.pop('escrowStateEncoding')
  with tempfile.TemporaryDirectory(prefix='legacy20-',dir=AREA/'qa')as name:
   e=Escrow(Path(name)/'release',sha('release'),p,mock=True);v=initial(p);v['planSHA256']=e.plan_sha
   with e.locked():saved=e.save(v,'0'*64,0)
   self.assertTrue((e.root/'state-0000.json').exists());self.assertEqual(e.read()[0],saved);self.assertEqual(state_physical_bound(p),8192)
if __name__=='__main__':unittest.main()
