"""Real mock-only Inventory/admit/Escrow/publisher, with explicit OS fault seams.
No admission, claim, write or projection result is replaced with PASS.
Temporary path rebasing does not qualify the real target or grant an actor.
"""
from pathlib import Path
from unittest.mock import patch
import copy,hashlib,json,os,sys,unittest
AREA=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True;sys.path[:0]=[str(AREA/'qa'),str(AREA/'runtime/source'),str(AREA.parents[2])]
from baseline_fixture import world,budget_for
from aeris_runtime import metadata_campaign as C
from aeris_runtime.metadata_budget import MetadataBudget,OWNERS,CLOSURE,CLOSING_OWNERS
from aeris_runtime.integrated_release import config
from aeris_runtime.product_runtime import WorkbenchRuntime

def same_fd(fd,path):
 return path.exists()and os.fstat(fd).st_ino==path.stat().st_ino and os.fstat(fd).st_dev==path.stat().st_dev

class IndependentBaselineQA(unittest.TestCase):
 def assert_failed_hold(self,b,*,durable):
  s=b.snapshot();self.assertFalse(s['admitted']);self.assertTrue(s['baselineBootstrap']['pending']);self.assertFalse(s['baselineBootstrap']['activated'])
  self.assertEqual(s['phase'],'FAILURE_DRAIN');self.assertEqual(s['baselineBootstrap']['durableComplete'],durable)
  lease=s['baselineBootstrap']['lease'];charged=s['baselineBootstrap']['chargedBytes']
  self.assertEqual(s['remaining']['campaign']+s['inFlight'][lease]['campaign']+charged,OWNERS['campaign'])
  self.assertEqual(s['remaining']['campaign'],OWNERS['campaign']-131072)
  self.assertEqual(s['closingOwners'],dict(CLOSING_OWNERS));self.assertEqual(s['closureRemaining'],CLOSURE)
  with self.assertRaises(ValueError):b.require_real_actor()
  return s
 def test_public_admit_real_short_writes_activate_exact_original_once(self):
  with world()as w:
   b=budget_for(w,'fresh-install');path=b.evidence/'avd-baseline.json';write=os.pwrite;calls=[]
   owner=WorkbenchRuntime.__new__(WorkbenchRuntime);owner.root=b.evidence;owner.spec={'AVD':str(w['avd'])};owner.planning=w['planning'];owner.artifacts=w['artifact'];owner.budget=None
   def short(fd,raw,offset):
    if same_fd(fd,path):calls.append(len(raw));return write(fd,raw[:7],offset)
    return write(fd,raw,offset)
   with patch.object(os,'pwrite',short):result=owner.claim_baseline(mock=True)
   b=owner.budget
   raw=path.read_bytes();s=b.snapshot();self.assertGreater(len(calls),1);self.assertEqual(raw,b._baseline_original.raw)
   self.assertEqual(json.loads(raw),b.inventory.baseline);self.assertTrue(b.inventory.baselinePersisted)
   self.assertTrue(result['admitted']);self.assertFalse(s['baselineBootstrap']['pending']);self.assertTrue(s['baselineBootstrap']['activated'])
   self.assertEqual(s['baselineBootstrap']['originalSHA256'],hashlib.sha256(raw).hexdigest())
   charge=((len(raw)+4095)//4096)*4096;self.assertLessEqual(path.stat().st_blocks*512,charge)
   self.assertEqual(s['remaining']['campaign'],OWNERS['campaign']-charge);self.assertFalse(s['inFlight'])
   self.assertFalse(s['leaseActors']);self.assertTrue(s['mockOnly'])
   e=C.Escrow(w['release'],'0'*64,config(),mock=True);es,_,n=e.read();self.assertEqual(n,2);self.assertEqual(es['active']['slot'],b.evidence.name)
   with self.assertRaisesRegex(ValueError,'REAL_ACTOR_REQUIRES'):b.require_real_actor()
   before=(path.read_bytes(),s)
   with self.assertRaisesRegex(ValueError,'NO_REENTRY'):b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
   self.assertEqual(before,(path.read_bytes(),b.snapshot()))
 def test_precharge_and_final_save_uncertainty_keep_primary_and_unused_hold(self):
  for phase in('PRECHARGE','ACTIVATION'):
   with self.subTest(phase=phase),world()as w:
    b=budget_for(w,'fresh-install');path=b.evidence/'avd-baseline.json';save=b._save;primary=OSError('INJECTED_'+phase+'_AFTER_DURABLE_SAVE');raised=[]
    def fault(state):
     row=state.get('baselineBootstrap',{})
     matched=(phase=='PRECHARGE'and row.get('publication')=='PRECHARGED_ORIGINAL')or(phase=='ACTIVATION'and row.get('activated')is True)
     save(state)
     if matched and not raised:raised.append(True);raise primary
    with patch.object(b,'_save',fault):
     with self.assertRaises(OSError)as caught:b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
    self.assertIs(caught.exception,primary);self.assertTrue(b._baseline_original.used)
    if phase=='PRECHARGE':
     self.assertFalse(path.exists());s=b.snapshot();self.assertFalse(s['admitted']);self.assertTrue(s['baselineBootstrap']['pending'])
     lease=s['baselineBootstrap']['lease'];charge=s['baselineBootstrap']['chargedBytes']
     self.assertEqual(s['remaining']['campaign']+s['inFlight'][lease]['campaign']+charge,OWNERS['campaign'])
    else:
     self.assertEqual(path.read_bytes(),b._baseline_original.raw);self.assert_failed_hold(b,durable=True)
    with self.assertRaisesRegex(ValueError,'SINGLE_ORIGINAL_SOURCE_PRODUCER'):b._publish_baseline_claim(planning=w['planning'],artifact_root=w['artifact'])
    e=C.Escrow(w['release'],'0'*64,config(),mock=True);es,_,_=e.read();self.assertEqual(es['active']['slot'],b.evidence.name);self.assertEqual(es['completed'],0)
 def test_partial_fsync_and_readback_faults_preserve_bytes_and_no_owner_refund(self):
  for kind in('PARTIAL','FSYNC','READBACK'):
   with self.subTest(kind=kind),world()as w:
    b=budget_for(w,'fresh-install');path=b.evidence/'avd-baseline.json';primary=OSError('INJECTED_BASELINE_'+kind);write=os.pwrite;sync=os.fsync;read=os.pread;seen=[]
    def partial(fd,raw,offset):
     if same_fd(fd,path):
      if seen:raise primary
      seen.append(True);return write(fd,raw[:7],offset)
     return write(fd,raw,offset)
    def fsync(fd):
     if same_fd(fd,path):raise primary
     return sync(fd)
    def wrong(fd,n,offset):
     raw=read(fd,n,offset)
     if same_fd(fd,path)and raw:return bytes([raw[0]^1])+raw[1:]
     return raw
    selected=('pwrite',partial)if kind=='PARTIAL'else('fsync',fsync)if kind=='FSYNC'else('pread',wrong)
    with patch.object(os,*selected):
     with self.assertRaises(OSError)as caught:b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
    if kind!='READBACK':self.assertIs(caught.exception,primary)
    else:self.assertIn('DURABLE_EXACT_ORIGINAL_UNKNOWN',str(caught.exception))
    self.assertTrue(path.exists());self.assert_failed_hold(b,durable=False)
    if kind=='PARTIAL':self.assertEqual(path.read_bytes()[:7],b._baseline_original.raw[:7])
    else:self.assertEqual(path.read_bytes(),b._baseline_original.raw)
 def test_real_quota_refusal_and_foreign_claim_never_publish(self):
  with world()as w:
   b=budget_for(w,'fresh-install');e=C.Escrow(w['release'],'0'*64,config(),mock=True)
   with e.locked():e.save(dict(release=e.release,planSHA256=e.plan_sha,mockOnly=True,sourceIdentity=b.source_identity(),remaining={**OWNERS,'campaign':0},closureRemaining=CLOSURE,closingOwners=dict(CLOSING_OWNERS),completed=0,active=None,history=[],exportUsedBytes=0),'0'*64,0)
   with self.assertRaisesRegex(ValueError,'METADATA_SOURCE_COLD_MODEL_REFUSAL'):b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
   self.assertFalse((b.evidence/'avd-baseline.json').exists());self.assertFalse(b.snapshot()['admitted']);self.assertIsNone(e.read()[0]['active'])
  for mode in('CLONE','PID','THREAD'):
   with self.subTest(mode=mode),world()as w:
    b=budget_for(w,'fresh-install');save=b._save;injected=[]
    def corrupt(state):
     save(state)
     if state.get('baselineBootstrap',{}).get('publication')=='CLAIMED_NOT_PUBLISHED'and not injected:
      injected.append(True)
      if mode=='CLONE':b._baseline_claim=copy.copy(b._baseline_claim)
      elif mode=='PID':b._baseline_claim.pid+=1
      else:b._baseline_claim.thread+=1
    with patch.object(b,'_save',corrupt):
     with self.assertRaisesRegex(ValueError,'SINGLE_ORIGINAL_SOURCE_PRODUCER'):b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
    s=b.snapshot();self.assertFalse((b.evidence/'avd-baseline.json').exists());self.assertFalse(s['admitted']);self.assertTrue(s['baselineBootstrap']['pending'])
    self.assertEqual(s['inFlight'][s['baselineBootstrap']['lease']]['campaign'],131072)
 def test_activation_publish_then_failed_poison_save_cannot_restore_permission(self):
  with world()as w:
   b=budget_for(w,'fresh-install');save=b._save;primary=OSError('ACTIVATION_DURABLE_BUT_RETURN_UNCERTAIN');secondary=OSError('COMPENSATING_LEDGER_WRITE_UNAVAILABLE');events=[]
   def uncertain(state):
    row=state.get('baselineBootstrap',{})
    if row.get('activated')is True and 'ACTIVATED'not in events:
     save(state);events.append('ACTIVATED');raise primary
    if 'ACTIVATED'in events and state.get('failed'):
     events.append('POISON_BLOCKED');raise secondary
    return save(state)
   with patch.object(b,'_save',uncertain):
    with self.assertRaises(OSError)as caught:b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
   self.assertIs(caught.exception,primary);self.assertEqual(events,['ACTIVATED','POISON_BLOCKED'])
   self.assertEqual((b.evidence/'avd-baseline.json').read_bytes(),b._baseline_original.raw)
   durable=b.snapshot()
   # Do not accept mockOnly rejection as evidence for the uncertainty fence:
   # _ready is the real write/actor prerequisite and allow_mock explicitly
   # removes the blanket fixture-mode refusal at the attach boundary.
   with self.assertRaises(ValueError):b._ready(durable)
   with self.assertRaises(ValueError):MetadataBudget.attach(b.root,allow_mock=True)
   escrow=C.Escrow(w['release'],'0'*64,config(),mock=True).read()[0]
   self.assertEqual(escrow['active']['slot'],b.evidence.name);self.assertEqual(escrow['completed'],0)

if __name__=='__main__':unittest.main()
