"""Actual modified modules with mock actors; filesystem fsync is real in scratch."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import copy,hashlib,json,os,sys,tempfile,unittest

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(ROOT/'planning/betaandroid01/runtime/source'),str(ROOT)]
from aeris_runtime.integrated_release import config,roles,validate,genesis_anchor
from aeris_runtime.metadata_campaign import Escrow
from aeris_runtime.metadata_budget import MetadataBudget,OWNERS,CLOSURE,LEDGER
from aeris_runtime import metadata_campaign as campaign
from aeris_runtime.release_plan_h13 import role_for_slot,durations
from aeris_runtime.rc01 import generation_forecast

class RuntimeIntegration(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='codex-tmp-rc02-20261107-',dir=HERE)
  self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.plan=config()
  self.escrow=Escrow(self.root/'shared','a'*64,self.plan,mock=True)
 def test_all_corresponding_runtime_roles_and_runways(self):
  rows=roles();self.assertEqual(len(rows),20);active=0;corpus=[]
  for name,row in rows.items():
   self.assertEqual(role_for_slot(row['slot'])[0],name)
   self.assertEqual(durations()[row['slot']],row['seconds'])
   if row['driver']=='maintenance':active=0
   else:
    if row['driver']=='owner':self.assertLessEqual(generation_forecast(active,row['slot'],remaining_generations=row['remainingGenerations'])['projectedMaximumActive'],8)
    active+=row['newGenerations']
   if name.startswith(('polygon-','corridor-')):corpus.append(name)
  self.assertEqual(len(corpus),6);self.assertEqual(active,6)
 def test_missing_corpus_or_repair_reserve_cannot_be_discounted(self):
  bad=copy.deepcopy(self.plan);bad['steps'].pop(7)
  with self.assertRaises(ValueError):validate(bad)
  bad=copy.deepcopy(self.plan);bad['repairReserve']=0
  with self.assertRaises(ValueError):validate(bad)
 def test_twenty_steps_share_actual_modified_budget_without_refund(self):
  identity=None;prior=dict(OWNERS);closure=CLOSURE
  for step in self.plan['steps']:
   scope=self.root/step['slot'];scope.mkdir()
   budget=MetadataBudget(scope/'metadata-budget',lambda:{'metadataBytes':20*2**20},mock=True,free=lambda:100*2**30)
   identity=budget.source_identity()
   def claim(b,n):return self.escrow.claim(step['slot'],n,b.source_identity())
   with patch.object(campaign,'future_preview',return_value={'futureBytes':64*2**20}),patch.object(campaign,'claim',side_effect=claim):
    state=budget.admit()
   self.assertEqual(state['remaining'],prior)
   with patch.object(campaign,'Escrow',side_effect=AssertionError('cold escrow entered live write')):
    budget.write('external_task',scope/'reports/test.json',b'{"mock":true}\n')
   state=budget.snapshot();self.assertLess(state['remaining']['external_task'],prior['external_task'])
   with budget._locked():state['closed']=True;budget._save(state)
   result=self.escrow.commit_closed(step['slot'],state,'b'*64)
   prior=state['remaining'];closure=state['closureRemaining']
   self.assertFalse(result['authorityRestored'])
   with self.assertRaises(ValueError):budget.write('external_task',scope/'reports/late.json',b'late')
  final,_,count=self.escrow.read();self.assertEqual(final['completed'],20)
  self.assertEqual(count,41);self.assertEqual(len(list(self.escrow.root.glob('committed-*'))),41)
  self.assertLessEqual(sum(p.stat().st_blocks*512 for p in self.escrow.root.iterdir()),2**20)
 def local(self,claim):
  return dict(closed=True,failed=None,inFlight={},leaseActors={},sourceIdentity='s',releaseEscrow=claim,
   remaining=dict(claim['remaining']),closureRemaining=claim['closureRemaining'],closingOwners=dict(claim['closingOwners']))
 def test_restart_with_active_owner_blocks_even_when_process_died(self):
  first=self.plan['steps'][0]['slot'];self.escrow.claim(first,0,'s')
  other=Escrow(self.escrow.root,'a'*64,self.plan,mock=True)
  with self.assertRaises(ValueError):other.claim(first,0,'s')
  with self.assertRaises(ValueError):other.claim(self.plan['steps'][1]['slot'],0,'s')
 def test_case_scope_no_skip_no_second_owner(self):
  with self.assertRaises(ValueError):self.escrow.claim(self.plan['steps'][1]['slot'],0,'s')
 def test_failed_lease_or_quota_refund_rejected(self):
  slot=self.plan['steps'][0]['slot'];claim=self.escrow.claim(slot,0,'s');local=self.local(claim)
  for mutation in ('failed','inFlight','remaining','source'):
   bad=copy.deepcopy(local)
   if mutation=='failed':bad['failed']='simulated writer error'
   if mutation=='inFlight':bad['inFlight']={'token':{}}
   if mutation=='remaining':bad['remaining']['external_task']+=1
   if mutation=='source':bad['sourceIdentity']='other'
   with self.assertRaises(ValueError):self.escrow.commit_closed(slot,bad,'b'*64)
  self.assertEqual(self.escrow.read()[0]['completed'],0)
 def test_duplicate_commit_and_source_rebinding_rejected(self):
  slot=self.plan['steps'][0]['slot'];claim=self.escrow.claim(slot,0,'s');local=self.local(claim)
  self.escrow.commit_closed(slot,local,'b'*64)
  with self.assertRaises(ValueError):self.escrow.commit_closed(slot,local,'b'*64)
  with self.assertRaises(ValueError):Escrow(self.escrow.root,'c'*64,self.plan,mock=True).read()
 def test_export192_limit_carries_across_steps(self):
  slot=self.plan['steps'][0]['slot'];claim=self.escrow.claim(slot,0,'s');local=self.local(claim)
  local['exports']={'mock-original':{'closed':True,'reservedBytes':192*2**20}}
  self.escrow.commit_closed(slot,local,'b'*64)
  next_slot=self.plan['steps'][1]['slot'];next_claim=self.escrow.claim(next_slot,0,'s')
  self.assertEqual(next_claim['priorExportBytes'],192*2**20)
  next_local=self.local(next_claim);next_local['campaignPriorExportBytes']=next_claim['priorExportBytes']
  next_local['exports']={'another':{'closed':True,'reservedBytes':1}}
  with self.assertRaises(ValueError):self.escrow.commit_closed(next_slot,next_local,'b'*64)
 def test_interrupted_snapshot_is_preserved_and_never_reinitialized(self):
  with patch.object(campaign.os,'fsync',side_effect=OSError('injected fsync failure')):
   with self.assertRaises(OSError):self.escrow.claim(self.plan['steps'][0]['slot'],0,'s')
  self.assertTrue(list(self.escrow.root.glob('intent-*')))
  with self.assertRaises(ValueError):Escrow(self.escrow.root,'a'*64,self.plan,mock=True).read()
 def test_changed_snapshot_and_missing_commit_marker_rejected(self):
  self.escrow.claim(self.plan['steps'][0]['slot'],0,'s');marker=next(self.escrow.root.glob('committed-*'))
  marker.write_text('{"sequence":0,"snapshotSHA256":"'+('0'*64)+'"}\n')
  with self.assertRaises(ValueError):self.escrow.read()
 def test_local_finalize_requires_actual_normal_sdk_replay(self):
  owner=SimpleNamespace(closed=True,case={'closed':True},root=self.root,guardian_close_result={'physicalClose':{}},digest='a'*64,manifest={},spec={})
  with patch('aeris_runtime.sdk_shutdown05.normal_close',side_effect=ValueError('bad original SDK close')):
   with self.assertRaises(ValueError):campaign.finalize(owner)
 def test_control_writes_preserve_disk_floor(self):
  with patch.object(campaign.shutil,'disk_usage',return_value=SimpleNamespace(free=9*2**30)):
   with self.assertRaises(ValueError):self.escrow.claim(self.plan['steps'][0]['slot'],0,'s')
  self.assertFalse(self.escrow.root.exists())
 def test_control_path_alias_rejected_before_writing_target(self):
  target=self.root/'other';target.mkdir();alias=self.root/'alias';alias.symlink_to(target,target_is_directory=True)
  with self.assertRaises(ValueError):Escrow(alias,'a'*64,self.plan,mock=True)
  self.assertEqual(list(target.iterdir()),[])
 def test_current_release_genesis_cannot_fall_back_to_m1905(self):
  from aeris_runtime.fresh_qualification import anchor
  with patch.dict(os.environ,{'AERIS_CANDIDATE_DIR':'','AERIS_CANDIDATE_SHA256':''}):
   with self.assertRaises(ValueError):anchor()
 def test_deleted_manifest_never_enables_legacy_mode(self):
  from aeris_runtime.integrated_release import enabled
  with patch('aeris_runtime.integrated_release.ASSET',self.root/'missing.json'):
   with self.assertRaises(ValueError):enabled()
 def test_profile_cannot_be_created_when_admission_refuses(self):
  from planning.betasimrc02 import profile
  with patch.object(profile,'ROOT',self.root),patch.object(profile,'assess',return_value={'diskWholeAdmitted':False,'artifactWholeAdmitted':True,'metadataSourceInventoryAdmitted':True}):
   with self.assertRaises(ValueError):profile.provision()
  self.assertFalse((self.root/'.local').exists())
 def test_root_sdk_dispatch_keeps_profile_and_authorization_binding(self):
  import importlib.util
  path=HERE/'runtime/root.py';spec=importlib.util.spec_from_file_location('rc02_root_dispatch_test',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  sdk=ROOT/'planning/betaandroid02/runtime/sdk.py';pins={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in(path,sdk)}
  selected=ROOT/'evidence/nativejournal17/candidates'/('a'*64);captured=[];old_path=list(sys.path)
  def run(*args,**kwargs):captured.append(list(sys.argv))
  try:
   with patch.dict(os.environ,{},clear=False),patch.object(sys,'argv',[str(path),'--candidate',str(selected),'--candidate-sha','a'*64,'--role','sdk-first','--execute-authorization','mock-proof','--execute-authorization-sha','b'*64]),patch('aeris_runtime.candidate.load',return_value={'productInputClosure':{}}),patch('aeris_runtime.entry.module_origin_receipt'),patch('aeris_runtime.product_inputs.validate',return_value={'pins':pins}),patch('aeris_runtime.release_plan_h13.require_execution'),patch('planning.betasimrc02.admission.assess',return_value={'diskWholeAdmitted':True,'artifactWholeAdmitted':True,'metadataSourceInventoryAdmitted':True}),patch.object(module.runpy,'run_path',side_effect=run):
    module.main()
  finally:sys.path[:]=old_path
  self.assertEqual(len(captured),1);args=captured[0]
  self.assertEqual(args[args.index('--spec')+1],str(ROOT/config()['profileSpec']))
  self.assertEqual(args[args.index('--execute-authorization')+1],'mock-proof')
  self.assertEqual(args[args.index('--role')+1],'sdk-first')
 def test_fresh_continuation_dispatch_never_enters_legacy_install(self):
  from aeris_runtime import rc01
  with patch('aeris_runtime.fresh_storage.qualify_existing',return_value={'fresh':True})as fresh,patch.object(rc01,'storage_anchor',side_effect=AssertionError('legacy forbidden')):
   self.assertEqual(rc01.qualify_existing(None,None,'unused','x',None,remaining_generations=0),{'fresh':True})
   self.assertEqual(fresh.call_count,1)
 def test_closed_continuation_uses_fresh_raw_verifier(self):
  from aeris_runtime import rc01
  with patch('aeris_runtime.fresh_storage.qualify_closed',return_value={'freshClosed':True})as fresh:
   self.assertEqual(rc01.qualify_closed(None,None,None),{'freshClosed':True})
   self.assertEqual(fresh.call_count,1)

class GenesisAdapterRegression(unittest.TestCase):
 def test_runtime_adapter_replays_original_install_without_new_release_credit(self):
  p=ROOT/'evidence/betarc01/m1905/reports/fresh-install-cold-verification.json';doc=json.loads(p.read_bytes())
  directory=ROOT/'evidence/nativejournal17/candidates'/doc['candidateSHA256'];manifest=json.loads((directory/'candidate.json').read_bytes())
  fixture={'steps':[{'id':'install','slot':'m1905','run':'beta-rc01-fresh-install01'}],
           'profileSpec':'planning/betaandroid01/runtime/fresh-emulator-spec.json'}
  with patch('aeris_runtime.integrated_release.bound_candidate',return_value=(directory,doc['candidateSHA256'],manifest)),patch('aeris_runtime.integrated_release.config',return_value=fixture):
   got=genesis_anchor()
  self.assertEqual(got['registryHead'],doc['registryHead']);self.assertEqual(got['candidateSHA256'],doc['candidateSHA256'])
  self.assertFalse(got['flightAcceptance'])

if __name__=='__main__':unittest.main()
