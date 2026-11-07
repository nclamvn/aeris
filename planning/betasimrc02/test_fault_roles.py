"""Held RC02 roles exercise actual fault admission with mock effect transport.

No actors or flight acceptance. Expected-interruption termination is NOT proved
by these tests; exceptional/unknown disposal and escrow fences remain intact.
"""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json,os,sys,tempfile,time,unittest

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
sys.path[:0]=[str(ROOT/'planning/betaandroid01/runtime/source'),str(ROOT)]
from aeris_runtime import fault_rc01 as fault
from aeris_runtime.integrated_release import roles
from aeris_runtime.product_runtime import maintenance_role

class FaultRoleAdmission(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix='codex-tmp-rc02-fault-20261107-',dir=HERE)
  self.addCleanup(self.temp.cleanup);self.path=Path(self.temp.name);self.effects=[];self.reports=[]
 def case(self,name):
  row=roles()[name];now=time.monotonic_ns()
  def write(owner,path,raw,**kw):self.effects.append((path,json.loads(raw)))
  def command(argv,**kw):self.effects.append(('command',argv))
  budget=SimpleNamespace(write=write)
  owner=SimpleNamespace(root=self.path/row['slot'],digest='a'*64,check=lambda:None,
   write=lambda n,v:self.reports.append((n,v)),budget=budget)
  witness=SimpleNamespace(h={'armed':True,'hostNs':now},p={'relativeAltitudeMm':4000,'hostNs':now},prefix={'sequence':9,'sha256':'b'*64})
  case={'root':self.path,'context':{'run':row['run'],'epoch':'c'*32,'boot':'d'*32},
   'faultKindRC01':row['kind'],'reader':SimpleNamespace(witness=witness),
   'device':SimpleNamespace(APPLICATION_PACKAGE='vn.rtr.aeris.betasim09',command=command,last_command_ref={'mock':True})}
  return owner,case
 def test_all_current_faults_derive_from_same_held_manifest(self):
  for name,expected in [('link-loss','LINK_LOSS'),('ap-reboot','AP_REBOOT'),('native-restart','NATIVE_RESTART')]:
   with self.subTest(name=name):
    row=roles()[name];actual,kind=fault.selected_fault(row['slot'])
    self.assertEqual(actual,row);self.assertEqual(kind,expected)
 def test_old_fault_slot_cannot_be_reused_for_new_campaign(self):
  with self.assertRaises(ValueError):fault.selected_fault('g301')
 def test_nominal_and_native_role_cannot_inject_fault(self):
  for name in ('polygon','native-gate','unused-maintenance'):
   with self.subTest(name=name),self.assertRaises(ValueError):fault.selected_fault(roles()[name]['slot'])
 def test_link_cut_preserves_request_before_effect_and_once_latch(self):
  owner,case=self.case('link-loss');q=fault.request(owner,case)
  self.assertTrue(q['dispatched']);self.assertFalse(q['authorityRestorable'])
  self.assertEqual(self.reports[0][0],'fault-original-request-rc01.json')
  self.assertEqual(self.effects[0][0],self.path/'raw/cut-request.json')
  self.assertEqual(self.effects[0][1]['action'],'CUT_NATIVE_LINK')
  self.assertEqual(self.effects[0][1]['nonce'],q['nonce'])
  with self.assertRaises(ValueError):fault.request(owner,case)
  self.assertEqual(len(self.effects),1)
 def test_reboot_is_new_context_request_not_flight_command(self):
  owner,case=self.case('ap-reboot');q=fault.request(owner,case)
  effect=self.effects[0][1]
  self.assertEqual(effect['action'],'REBOOT_OWNED_AP');self.assertNotEqual(effect['newAPBoot'],case['context']['boot'])
  self.assertTrue(q['dispatched']);self.assertFalse(q['expectedNormalMissionOutcome'])
 def test_native_restart_only_stops_exact_selected_android_package(self):
  owner,case=self.case('native-restart');q=fault.request(owner,case)
  self.assertEqual(self.effects,[('command',['shell','am','force-stop','vn.rtr.aeris.betasim09'])])
  self.assertEqual(q['forceStopCommandRef'],{'mock':True})
 def test_run_or_kind_mismatch_refuses_before_effect(self):
  for what in ('run','kind'):
   owner,case=self.case('link-loss')
   if what=='run':case['context']['run']='foreign-run'
   else:case['faultKindRC01']='ap-reboot'
   with self.subTest(what=what),self.assertRaises(ValueError):fault.request(owner,case)
  self.assertEqual(self.effects,[]);self.assertEqual(self.reports,[])
 def test_nonairborne_cannot_inject(self):
  owner,case=self.case('link-loss');case['reader'].witness.h['armed']=False
  with self.assertRaises(ValueError):fault.request(owner,case)
  self.assertEqual(self.effects,[])
 def test_original_effect_write_error_never_claims_dispatched(self):
  owner,case=self.case('link-loss')
  owner.budget.write=lambda *a,**k:(_ for _ in()).throw(OSError('mock fsync refusal'))
  with self.assertRaises(OSError):fault.request(owner,case)
  self.assertFalse(case['faultRC01']['dispatched'])
  self.assertEqual([n for n,_ in self.reports],['fault-original-request-rc01.json'])
  with self.assertRaises(ValueError):fault.request(owner,case)
 def test_all_four_planned_archive_boundaries_have_maintenance_scope(self):
  for name in ('unused-maintenance','archive-auto-first','archive-auto-second','archive-auto-third'):
   with self.subTest(name=name):self.assertEqual(maintenance_role(roles()[name]['slot']),name)
 def test_qualification_roles_keep_their_cold_scope(self):
  for name in ('fresh-install','sdk-first','sdk-second'):
   with self.subTest(name=name):self.assertEqual(maintenance_role(roles()[name]['slot']),name)
 def test_nominal_and_fault_roles_are_not_maintenance(self):
  for name in ('native-gate','polygon','link-loss','ap-reboot','native-restart','integrated'):
   with self.subTest(name=name),self.assertRaises(RuntimeError):maintenance_role(roles()[name]['slot'])
 def test_maintenance_cannot_create_journal_generation(self):
  row=dict(roles()['archive-auto-first']);row['newGenerations']=1
  with patch('aeris_runtime.release_plan_h13.role_for_slot',return_value=('archive-auto-first',row)):
   with self.assertRaises(RuntimeError):maintenance_role(row['slot'])
 def test_role_name_does_not_grant_archive_without_driver_and_kind(self):
  row=dict(roles()['archive-auto-first']);row['driver']='owner'
  with patch('aeris_runtime.release_plan_h13.role_for_slot',return_value=('archive-auto-first',row)):
   with self.assertRaises(RuntimeError):maintenance_role(row['slot'])

if __name__=='__main__':unittest.main()
