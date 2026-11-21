"""Finite campaign/dispatch/accounting checks. No actors or real reader stubs in rehearsal tests."""
from pathlib import Path
import contextlib,hashlib,io,json,os,sys,tempfile,threading,unittest
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
from planning.betasimrc02.g3boot08 import root,admission,profile
class Dispatch(unittest.TestCase):
 def invoke(self,role,*,reader_fail=False,prior_fail=False,budget=False,history_fail=False,inspect=False,extra=(),hold=False):
  from aeris_runtime import candidate,entry,product_inputs,pipeline_contract,release_plan_h13
  from planning.betasimrc02.g3boot08 import reader_contract
  selected=ROOT/'evidence/nativejournal17/candidates'/('a'*64)
  paths=[HERE/'root.py',HERE/'fresh.py',ROOT/'planning/betaandroid02/runtime/sdk.py',ROOT/'planning/betaandroid02/runtime/native.py',ROOT/'planning/betasimrc02/runtime/archive.py',ROOT/'planning/betasimrc02/g3live/owner.py',ROOT/'planning/betasimrc02/g3live/reboot_owner.py']
  graph={'pins':{str(p.relative_to(ROOT)):root.digest(p)for p in paths}}
  args=[str(HERE/'root.py'),'--candidate',str(selected),'--candidate-sha','a'*64,'--role',role,'--execute-authorization','mock-auth','--execute-authorization-sha','b'*64,*extra]
  if inspect:args+=['--inspect']
  with contextlib.ExitStack()as s:
   s.enter_context(patch.object(sys,'argv',args));s.enter_context(patch.object(candidate,'load',return_value={'label':'betasim-rc02-code-mock-hold'if hold else'new-trial','productInputClosure':graph}))
   s.enter_context(patch.object(entry,'module_origin_receipt',return_value={}));s.enter_context(patch.object(product_inputs,'validate',return_value=graph));s.enter_context(patch.object(pipeline_contract,'require_closed_contract',return_value={}))
   prior=s.enter_context(patch.object(root,'preserved_failed_slot',side_effect=ValueError('prior-fail')if prior_fail else None,return_value={}))
   reader=s.enter_context(patch.object(reader_contract,'rehearse',side_effect=ValueError('reader-fail')if reader_fail else None,return_value={}))
   hist=s.enter_context(patch.object(root,'historical_gate',side_effect=ValueError('history-fail')if history_fail else None,return_value={}))
   q=s.enter_context(patch.object(root,'resource_admission',return_value={'diskWholeAdmitted':not budget,'artifactWholeAdmitted':True,'metadataSourceInventoryAdmitted':True}))
   auth=s.enter_context(patch.object(release_plan_h13,'require_execution'));provision=s.enter_context(patch.object(profile,'provision'));run=s.enter_context(patch.object(root.runpy,'run_path'))
   s.enter_context(contextlib.redirect_stdout(io.StringIO()));error=None
   try:root.main()
   except BaseException as e:error=e
   return {'error':error,'prior':prior.call_count,'reader':reader.call_count,'history':hist.call_count,'budget':q.call_count,'auth':auth.call_count,'profile':provision.call_count,'run':run.call_count,'argv':list(sys.argv),'admissionRoles':[call.args for call in q.call_args_list]}
 def test_all21_roles_have_reader_before_actor_dispatch(self):
  from aeris_runtime.integrated_release import roles
  for name,row in roles().items():
   with self.subTest(role=name):
    r=self.invoke(name);self.assertIsNone(r['error']);self.assertEqual(r['admissionRoles'],[(name,),(name,)]);self.assertEqual(r['prior'],1);self.assertEqual(r['reader'],1);self.assertEqual(r['history'],1);self.assertEqual(r['auth'],1);self.assertEqual(r['run'],1);self.assertEqual(r['profile'],int(name=='fresh-install'))
    if row['driver']=='owner':self.assertEqual(r['argv'][r['argv'].index('--campaign-slot')+1],row['slot'])
 def test_reader_rejects_before_all_subprocess_profile_and_driver(self):
  r=self.invoke('fresh-install',reader_fail=True);self.assertIn('reader-fail',str(r['error']));self.assertEqual((r['history'],r['auth'],r['profile'],r['run']),(0,0,0,0))
 def test_failed_slot_drift_rejects_before_rehearsal(self):
  r=self.invoke('fresh-install',prior_fail=True);self.assertEqual((r['reader'],r['history'],r['profile'],r['run']),(0,0,0,0))
 def test_budget_refusal_before_history_writer(self):
  r=self.invoke('fresh-install',budget=True);self.assertIsInstance(r['error'],ValueError);self.assertEqual((r['history'],r['auth'],r['profile'],r['run']),(0,0,0,0))
 def test_history_refusal_cannot_launch(self):
  r=self.invoke('fresh-install',history_fail=True);self.assertEqual((r['auth'],r['profile'],r['run']),(0,0,0))
 def test_inspect_never_creates_profile_or_launches(self):
  r=self.invoke('fresh-install',inspect=True);self.assertIsNone(r['error']);self.assertEqual((r['auth'],r['profile'],r['run']),(0,0,0))
 def test_cli_identity_override_rejected(self):
  r=self.invoke('fresh-install',extra=('--slot','m2601'));self.assertIsNotNone(r['error']);self.assertEqual(r['reader'],0);self.assertEqual(r['run'],0)
 def test_old_hold_candidate_cannot_be_relabelled(self):
  r=self.invoke('fresh-install',hold=True);self.assertIsInstance(r['error'],SystemExit);self.assertEqual(r['reader'],0);self.assertEqual(r['run'],0)
class EntryGuards(unittest.TestCase):
 def test_preserved_five_retained_slots_real209(self):
  p=ROOT/'evidence/betasim-g3-life/drain06/retained-slots01.json'
  from aeris_runtime.integrated_release import config
  refs=config()['retainedStartupFailure'];pins={str(p.relative_to(ROOT)):root.digest(p),**{refs[k]['path']:refs[k]['sha256']for k in('candidateManifest','finalReport')}}
  result=root.preserved_failed_slot({'pins':pins})
  self.assertEqual(result['slots'],{'m2601':38,'m2701':38,'m2801':46,'m3001':45,'m3002':42});self.assertEqual(result['files'],209)
  for name in ('archiveAuthorized','retryAuthorized','authorityRestorable'):self.assertIs(result[name],False)
 def test_missing_baseline_pin_fails(self):
  with self.assertRaisesRegex(ValueError,'FAILED_SLOT_BASELINE'):root.preserved_failed_slot({'pins':{}})
 def test_changed_m2701_original_fails(self):
  name='evidence/betasim-g3-life/drain06/retained-slots01.json';p=ROOT/name
  target=next(iter(json.loads(p.read_bytes())['slots']['m2701']));original=root.digest
  with patch.object(root,'digest',side_effect=lambda path:'0'*64 if str(Path(path).relative_to(ROOT))==target else original(path)):
   with self.assertRaisesRegex(ValueError,'FAILED_SLOT_CHANGED'):root.preserved_failed_slot({'pins':{name:original(p)}})
 def test_member_removed_from_m2701_fails(self):
  name='evidence/betasim-g3-life/drain06/retained-slots01.json';p=ROOT/name
  target=ROOT/next(iter(json.loads(p.read_bytes())['slots']['m2701']));original=Path.rglob
  def without_target(path,pattern,*a,**kw):return (p for p in original(path,pattern,*a,**kw)if p!=target)
  with patch.object(Path,'rglob',without_target):
   with self.assertRaisesRegex(ValueError,'FAILED_SLOT_MEMBERSHIP_CHANGED:m2701'):root.preserved_failed_slot({'pins':{name:root.digest(p)}})
 def test_role_admission_forwarded_by_keyword(self):
  with patch.object(admission,'assess',return_value={'unused':True})as fn:
   self.assertEqual(root.resource_admission('sdk-cold-a'),{'unused':True});fn.assert_called_once_with(role_name='sdk-cold-a')
 def test_profile_refusal_is_before_any_creation(self):
  with patch.object(profile,'assess',return_value={'diskWholeAdmitted':False,'artifactWholeAdmitted':True,'metadataSourceInventoryAdmitted':True})as fn,patch.object(Path,'mkdir')as mkdir:
   with self.assertRaisesRegex(ValueError,'PROFILE_ADMISSION_REFUSED'):profile.provision()
   fn.assert_called_once_with(role_name='fresh-install');mkdir.assert_not_called()
 def test_sourceheld_40_mib_and_fresh_slot_only(self):
  from planning.betasimrc02.g3boot08.bootstrap import admission as fresh
  self.assertEqual((fresh.SLOT,fresh.SECONDS,fresh.FRESH_ARTIFACT_CAP,fresh.FRESH_METADATA_CAP),('m3301',180,40*2**20,101*2**20))
  self.assertEqual((fresh.DATA_PARTITION_BYTES,fresh.CACHE_PARTITION_BYTES),(6144*2**20,32*2**20))
 def test_profile_spec_matches_exact_source_and_cached_sdk(self):
  from planning.betasimrc02.g3boot08.bootstrap import avd_gate
  new=json.loads((HERE/'fresh-emulator-spec.json').read_bytes());old=json.loads((HERE.parent/'g3reader/fresh-emulator-spec.json').read_bytes())
  self.assertEqual(new['ANDROID_USER_HOME'],str(ROOT/'.local/betaintegrated01/betasim-g3-boot08'))
  self.assertEqual(new['AVDConfigSHA256'],hashlib.sha256(avd_gate.expected_config(ROOT)).hexdigest())
  self.assertEqual(new['prerequisites']['avdIndex']['sha256'],hashlib.sha256(avd_gate.expected_index(ROOT)).hexdigest())
  self.assertEqual(new['argv'],old['argv']);self.assertEqual(new['ADB'],old['ADB']);self.assertEqual(new['SDK'],old['SDK'])
  for n in set(old['prerequisites'])-{'avdIndex'}:self.assertEqual(new['prerequisites'][n],old['prerequisites'][n])
if __name__=='__main__':unittest.main()
