"""Finite campaign/dispatch/accounting checks. No actors or real reader stubs in rehearsal tests."""
from pathlib import Path
import contextlib,hashlib,io,json,os,sys,tempfile,threading,unittest
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
from planning.betasimrc02.g3reader import root,derive,admission,profile
class Definition(unittest.TestCase):
 def test_original_base182_unchanged_and_exact_seven_derivations(self):
  d=json.loads((HERE/'derivation01.json').read_bytes());self.assertEqual(d['sourceFiles'],182)
  self.assertEqual(set(d['changedFiles']),derive.CHANGED)
  for n,h in d['baseSourceSHA256'].items():self.assertEqual(hashlib.sha256((derive.BASE/Path(*Path(n).parts[1:])).read_bytes()).hexdigest(),h)
 def test_new_campaign_all21_identities_no_old_slot_or_run_reuse(self):
  from aeris_runtime.integrated_release import config
  old=json.loads((derive.BASE/'assets/integrated-release.json').read_bytes());new=config()
  self.assertEqual(len(new['steps']),21);self.assertEqual(new['guards'],old['guards'])
  for a,b in zip(old['steps'],new['steps']):
   self.assertNotEqual(a['slot'],b['slot']);self.assertNotEqual(a['run'],b['run'])
   for k in set(a)-{'slot','run'}:self.assertEqual(a[k],b[k])
  self.assertEqual(new['metadataCapBytes'],100*2**20);self.assertEqual(new['artifactCapBytes'],32*2**20)
  self.assertFalse(new['automaticRetries']);self.assertFalse(new['automaticArchive']);self.assertFalse(new['authorityRestorable'])
 def test_positive_failed_slot_real38readback(self):
  p=ROOT/'evidence/betasim-g3-gate/failure-readback01.json';g={'pins':{str(p.relative_to(ROOT)):root.digest(p)}}
  self.assertEqual(root.preserved_failed_slot(g)['files'],38)
 def test_wrong_failed_slot_baseline_pin_rejected(self):
  with self.assertRaisesRegex(ValueError,'FAILED_SLOT_BASELINE'):root.preserved_failed_slot({'pins':{}})
 def test_inventory_requires_exact_preimage(self):
  with self.assertRaises(ValueError):derive.transformed('aeris_runtime/inventory.py',b'bad source')
 def test_full_staged_source_contract(self):
  from aeris_runtime.pipeline_contract import require_closed_contract
  q=require_closed_contract();self.assertEqual(q['sourceFiles'],182);self.assertTrue(q['allOtherRuntimeGatesStillRequired'])
 def test_new_profile_home_and_original_specs_are_distinct(self):
  new=json.loads((HERE/'fresh-emulator-spec.json').read_bytes());old=json.loads((ROOT/'planning/betasimrc02/g3live/fresh-emulator-spec.json').read_bytes())
  self.assertNotEqual(new['AVD'],old['AVD']);self.assertNotEqual(new['ANDROID_USER_HOME'],old['ANDROID_USER_HOME'])
  for k in ('ADB','SDK','argv','AVDConfigSHA256'):self.assertEqual(new[k],old[k])
  self.assertNotEqual(new['prerequisites']['avdIndex']['sha256'],old['prerequisites']['avdIndex']['sha256'])
class Dispatch(unittest.TestCase):
 def invoke(self,role,*,reader_fail=False,prior_fail=False,budget=False,history_fail=False,inspect=False,extra=(),hold=False):
  from aeris_runtime import candidate,entry,product_inputs,pipeline_contract,release_plan_h13
  from planning.betasimrc02.g3reader import reader_contract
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
   return {'error':error,'prior':prior.call_count,'reader':reader.call_count,'history':hist.call_count,'budget':q.call_count,'auth':auth.call_count,'profile':provision.call_count,'run':run.call_count,'argv':list(sys.argv)}
 def test_all21_roles_have_reader_before_actor_dispatch(self):
  from aeris_runtime.integrated_release import roles
  for name,row in roles().items():
   with self.subTest(role=name):
    r=self.invoke(name);self.assertIsNone(r['error']);self.assertEqual(r['prior'],1);self.assertEqual(r['reader'],1);self.assertEqual(r['history'],1);self.assertEqual(r['auth'],1);self.assertEqual(r['run'],1);self.assertEqual(r['profile'],int(name=='fresh-install'))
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
class Reservations(unittest.TestCase):
 def test_old_and_new_remaining_diagnostic_reserves_are_not_discounts(self):
  from aeris_runtime import candidate
  base={'currentHostMetadataBytes':98*2**20,'futureSharedMetadataBytes':0,'metadataCapBytes':100*2**20,'metadataSourceInventoryAdmitted':True}
  def walk(path,visit,**kw):visit(str(path/'a'),SimpleNamespace(st_dev=1,st_ino=1 if path.name.endswith('gate')else 2,st_mode=0o100600,st_blocks=1024))
  with patch.object(admission,'_whole_release',return_value=base),patch.object(candidate,'walk_allocations',side_effect=walk):
   q=admission.assess();self.assertEqual(sum(r['remainingReserveBytes']for r in q['diagnosticReservations']),2*2**20);self.assertEqual(q['wholeMetadataWithGateReserveBytes'],100*2**20);self.assertTrue(q['metadataSourceInventoryAdmitted'])
   base['currentHostMetadataBytes']+=1;self.assertFalse(admission.assess()['metadataSourceInventoryAdmitted'])
if __name__=='__main__':unittest.main()
