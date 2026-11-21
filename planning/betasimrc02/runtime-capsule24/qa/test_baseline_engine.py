from pathlib import Path
import hashlib,importlib,json,os,sys,time,unittest,threading,fcntl,errno
from types import MappingProxyType
from unittest.mock import patch
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2];sys.path[:0]=[str(AREA/'qa'),str(AREA/'runtime/source'),str(AREA.parents[2])]
from baseline_fixture import world,budget_for
from aeris_runtime import metadata_campaign as C
from aeris_runtime.metadata_budget import MetadataBudget,OWNERS,encoded,_bound
from aeris_runtime.campaign import Campaign
from aeris_runtime.lifecycle import Context
from aeris_runtime.integrated_release import roles
from aeris_runtime.resource_model import campaign_producer_obligation
from aeris_runtime.integrated_release import config
class BaselineTests(unittest.TestCase):
 def test_public_actual_claim_publish_activate_and_no_actor_permission(self):
  with world()as w:
   b=budget_for(w,'fresh-install');state=b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
   raw=(b.evidence/'avd-baseline.json').read_bytes();current=b.snapshot();self.assertTrue(current['admitted']);self.assertFalse(current['baselineBootstrap']['pending']);self.assertTrue(current['baselineBootstrap']['durableComplete'])
   self.assertEqual(current['remaining']['campaign'],OWNERS['campaign']-4096);self.assertFalse(current['inFlight']);self.assertEqual(current['baselineBootstrap']['originalBytes'],len(raw))
   self.assertTrue(b.inventory.baselinePersisted)
   with self.assertRaises(ValueError):b.require_real_actor()
   e=C.Escrow(w['release'],'0'*64,config(),mock=True);escrow,_,count=e.read();self.assertEqual(count,2);self.assertEqual(escrow['active']['slot'],b.evidence.name)
 def test_enforced_lifetime_envelope_and_no_extra_directory_charge(self):
  p=campaign_producer_obligation();self.assertEqual(p['requiredCampaignBytes'],956*1024);self.assertEqual(p['normalPerRolePhysicalBytes'],40*1024)
  self.assertEqual(p['ownerCapBytes']-p['requiredCampaignBytes'],68*1024)
  for n in range(22):self.assertLessEqual(campaign_producer_obligation(remaining_roles=n)['requiredCampaignBytes'],p['ownerCapBytes'])

 def test_all21_actual_producers_carried_pool_and43_checkpoints(self):
  with world()as w:
   spent=0;previous=OWNERS['campaign'];order=list(roles())
   for index,name in enumerate(order):
    b=budget_for(w,name);b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
    clock=Campaign.create(b.evidence/'campaign-clock.json',b)
    attempt=clock.attempt(w['artifact']/('0'*64),'0'*64)
    for case in range(2):
     context=Context('mock-'+str(index)+'-'+str(case),'e'*32,'b'*32,'ROOT-LAB','g'*32,'WORKBENCH_SIM_V1').value()
     clock.case(attempt['path'],'0'*64,context)
    self.assertFalse((b.evidence/'attempts').exists())
    state=b.snapshot();debit=previous-state['remaining']['campaign'];self.assertEqual(debit,5*4096);spent+=debit
    self.assertEqual(state['remaining']['campaign'],OWNERS['campaign']-spent)
    self.assertEqual(state['counters']['campaignRecords'],4);self.assertEqual(state['counters']['cases'],2)
    # Modeled zero-actor normal retirement DATA, not a native/SDK proof.
    cap={'rootPID':os.getpid(),'slot':b.evidence.name,'release':'0'*64,'sourceIdentity':state['sourceIdentity'],'enrolled':{},'chargedBytesByOwner':{},'logicalBytesByOwner':{}}
    with b._locked():
     state=b._state();state['phase']='NORMAL_DRAIN';state['normalDrain']=cap;b._save(state)
    terminal=encoded({'status':'MOCK_ACCOUNTING_CLOSED_NOT_NATIVE_EVIDENCE','candidateSHA256':'0'*64,'flightAcceptance':False})
    b.write('closure',b.evidence/'reports/owner-terminal.json',terminal,closing=True)
    with b._locked():
     state=b._state();b._release_normal_reserve(state);state['closed']=True;state['phase']='CLOSED';state['normalDrainClosed']=state['normalDrain'];state['normalDrain']=None;b._save(state)
    e=C.Escrow(w['release'],'0'*64,config(),mock=True);e.commit_closed(b.evidence.name,state,hashlib.sha256(terminal).hexdigest())
    escrow,_,checkpoints=e.read();self.assertEqual(escrow['completed'],index+1);self.assertIsNone(escrow['active']);self.assertEqual(escrow['remaining']['campaign'],OWNERS['campaign']-spent);previous=escrow['remaining']['campaign']
   self.assertEqual(checkpoints,43);self.assertEqual(len(escrow['history']),21);self.assertEqual(spent,420*1024)
   self.assertEqual(e.verify_closed_versions(escrow),21)
 def test_flat_directory_bound_and_unknown_campaign_producer_refusal(self):
  with world()as w:
   b=budget_for(w,'fresh-install');b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
   self.assertEqual(_bound(b.evidence/'campaign-attempt-01.json',8192,False),8192)
   self.assertEqual(_bound(b.evidence/'attempts/attempt-01-cases/case-01.json',8192,False),16384)
   before=b.snapshot()['remaining']['campaign']
   with self.assertRaisesRegex(ValueError,'CAMPAIGN_SOURCE_FLAT_PRODUCER_CATALOGUE'):b.write('campaign',b.evidence/'campaign-foreign.json',b'{}')
   self.assertEqual(b.snapshot()['remaining']['campaign'],before);self.assertFalse((b.evidence/'campaign-foreign.json').exists())

 def test_all14_real_io_paths_keep_owner_debit_and_payload(self):
  # Quota-boundary regression, not business/native producer qualification.
  paths={'dto':'sessions/mock/android-api/dto.bin','stream':'sessions/mock/android-api/stream.bin',
   'commands':'sessions/mock/android-api/commands.bin','command_receipts':'sessions/mock/android-api/receipt.bin',
   'requests':'sessions/mock/android-api/request.bin','barriers':'sessions/mock/android-api/barrier.bin',
   'lifecycle':'sessions/mock/lifecycle/state.bin','host_queries':'sessions/mock/host-queries/query.bin',
   'child_output':'sessions/mock/processes/ap.stdout.log','monitor':'sessions/mock/resources/monitor.bin',
   'guardian':'guardian-smoke/guard.bin','campaign':'campaign-clock.json','audit':'sessions/mock/full-raw-audit.json','external_task':'reports/quota-regression.json'}
  self.assertEqual(set(paths),set(OWNERS))
  with world()as w:
   b=budget_for(w,'fresh-install');b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
   for owner,name in paths.items():
    target=b.evidence/name;raw=encoded({'owner':owner,'scope':'MOCK_QUOTA_BOUNDARY_NOT_MISSION','data':'x'*1000})
    before=b.snapshot();expected=_bound(target,len(raw),False);result=b.write(owner,target,raw);after=b.snapshot()
    self.assertIsInstance(result,dict,owner);self.assertEqual(target.read_bytes(),raw,owner)
    self.assertEqual(before['remaining'][owner]-after['remaining'][owner],expected,owner)
    self.assertEqual(after['usedUpperBound']-before['usedUpperBound'],expected,owner)
   with self.assertRaises(ValueError):b.require_real_actor()

 def test_nonmock_prearm_real_coldcut_public_shape_fatal_before_admit(self):
  # Interface DATA probe only: real old C0 is read, but fixture ColdCut can
  # NEVER claim/activate; the actual admit call is a fatal sentinel, not PASS.
  from aeris_runtime.integrated_release import config
  from aeris_runtime import metadata_budget as M
  candidate='b7ddd19e734e2207bc22a6c4881d5872b6046821b76e6277666e38cd7e5710db'
  class ProbeStop(BaseException):pass
  with world()as w:
   b=budget_for(w,'fresh-install');b.mock=False;raw_read=Path.read_bytes;spec=ROOT/config()['profileSpec']
   def read(path):return json.dumps({'AVD':str(w['avd'])}).encode()if path==spec else raw_read(path)
   def cut(inventory,role):
    value={'sourceOnly':False,'sourceIdentity':b.source_identity()}
    return C.ColdCut(MappingProxyType(value),os.getpid(),threading.get_ident(),str(w['release']),role,False)
   env={'AERIS_CANDIDATE_DIR':str(w['artifact']/candidate),'AERIS_CANDIDATE_SHA256':candidate}
   with patch.dict(os.environ,env),patch.object(Path,'read_bytes',read),patch.object(C,'read_cut',side_effect=cut),patch.object(b,'admit',side_effect=ProbeStop('FATAL_BEFORE_ANY_ADMISSION')):
    with self.assertRaises(ProbeStop):b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
   self.assertIsInstance(b._baseline_claim.cold,C.ColdCut);self.assertFalse(b._baseline_claim.cold['sourceOnly']);self.assertIsNotNone(b._baseline_claim.epoch)
   self.assertFalse(b.state_path.exists());self.assertFalse((b.evidence/'avd-baseline.json').exists())
 def test_activation_original_witness_child_bind_race_and_old_instance_reuse(self):
  from aeris_runtime import metadata_budget as M
  with world()as w:
   b=budget_for(w,'fresh-install');b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
   root_pid=os.getpid();parent_thread=threading.get_ident();fake_child=root_pid+900000;token=b.reserve_lease({'external_task':4096});ready=threading.Event();result=[]
   actual_pid=os.getpid;actual_ppid=os.getppid
   def pid():return root_pid if threading.get_ident()==parent_thread else fake_child
   def ppid():return actual_ppid()if threading.get_ident()==parent_thread else root_pid
   def child():
    ready.set()
    try:result.append(MetadataBudget.attach(b.root,allow_mock=True))
    except BaseException as error:result.append(error)
   with patch.object(M.os,'getpid',pid),patch.object(M.os,'getppid',ppid):
    thread=threading.Thread(target=child);thread.start();self.assertTrue(ready.wait(1));time.sleep(.02);b.bind_lease_child(token,fake_child);thread.join(2)
   self.assertFalse(thread.is_alive());self.assertEqual(len(result),1);self.assertIsInstance(result[0],MetadataBudget)
   state=b.snapshot();self.assertTrue(state['leaseActors'][token]['baselineGrant']);b.release_lease(token)
   # A new role cannot use the original producer's activation witness.
   other=budget_for(w,'sdk-first');self.assertIsNone(other._baseline_activation)
   self.assertNotEqual(other.root,b.root)

 def test_real_cold_source_validation_releases_shared_ledger_lock(self):
  # DATA-seeded legacy ledger exercises the unmodified NONMOCK source check.
  # It is not a valid new-release baseline/native/actor admission.
  with world()as w:
   b=budget_for(w,'fresh-install');b.admit_with_baseline(w['avd'],planning=w['planning'],artifact_root=w['artifact'])
   with b._locked():
    state=b._state();state.pop('baselineBootstrap');state['mockOnly']=False;b._save(state)
   result=[];started=threading.Event()
   def attach():
    started.set()
    try:result.append(MetadataBudget.attach(b.root))
    except BaseException as error:result.append(error)
   thread=threading.Thread(target=attach);thread.start();self.assertTrue(started.wait(1));fd=os.open(b.lock_path,os.O_RDWR);longest=0;busy_start=None;free=0
   try:
    while thread.is_alive():
     try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
     except BlockingIOError:
      if busy_start is None:busy_start=time.monotonic_ns()
     else:
      fcntl.flock(fd,fcntl.LOCK_UN);free+=1
      if busy_start is not None:longest=max(longest,time.monotonic_ns()-busy_start);busy_start=None
     time.sleep(.005)
    if busy_start is not None:longest=max(longest,time.monotonic_ns()-busy_start)
   finally:os.close(fd);thread.join(5)
   self.assertFalse(thread.is_alive());self.assertEqual(len(result),1);self.assertIsInstance(result[0],MetadataBudget)
   self.assertGreater(free,10);self.assertLess(longest,100_000_000)
if __name__=='__main__':unittest.main()
