"""Readonly engineering package hold and real held native-source binding."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import redirect_stdout
import copy,hashlib,importlib.util,io,json,os,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(ROOT/'planning/betaandroid01/runtime/source'),str(ROOT)]
from aeris_runtime.integrated_release import config
from planning.betasimrc02.fresh.guarded_transport import verify_selected_receiver

class EngineeringHold(unittest.TestCase):
 def invoke(self,role,inspect=False):
  path=HERE/'runtime/root.py';spec=importlib.util.spec_from_file_location('rc02_package_hold_root',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  selected=ROOT/'evidence/nativejournal17/candidates'/('a'*64)
  argv=[str(path),'--candidate',str(selected),'--candidate-sha','a'*64,'--role',role,
   '--execute-authorization','provided-auth','--execute-authorization-sha','b'*64]
  if inspect:argv+=['--inspect']
  manifest={'label':'betasim-rc02-code-mock-hold','productInputClosure':{}}
  pins={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest()};old=list(sys.path);output=io.StringIO()
  try:
   with patch.object(sys,'argv',argv),patch('aeris_runtime.candidate.load',return_value=manifest),\
    patch('aeris_runtime.entry.module_origin_receipt'),patch('aeris_runtime.product_inputs.validate',return_value={'pins':pins}),\
    patch('planning.betasimrc02.admission.assess',return_value={'diskWholeAdmitted':True,'artifactWholeAdmitted':True,'metadataSourceInventoryAdmitted':True})as admission,\
    patch('aeris_runtime.release_plan_h13.require_execution')as authorization,\
    patch('planning.betasimrc02.profile.provision')as provision,patch.object(module.runpy,'run_path')as driver,redirect_stdout(output):
    if not inspect:
     with self.assertRaisesRegex(SystemExit,'CODE_MOCK_PACKAGE_NOT_RUNTIME_QUALIFIED_NO_ACTORS'):module.main()
     admission.assert_not_called();authorization.assert_not_called()
    else:module.main();admission.assert_called_once();authorization.assert_not_called()
    provision.assert_not_called();driver.assert_not_called()
  finally:sys.path[:]=old
  return output.getvalue()
 def test_code_mock_label_blocks_fresh_install_even_with_host_and_authorization(self):self.invoke('fresh-install')
 def test_code_mock_label_blocks_flight_even_with_host_and_authorization(self):self.invoke('integrated')
 def test_inspect_is_readonly_and_discloses_hold(self):
  result=json.loads(self.invoke('fresh-install',inspect=True));self.assertEqual(result['executionHold'],'betasim-rc02-code-mock-hold');self.assertFalse(result['actorsStarted'])
 def test_direct_runtime_bootstrap_refuses_before_guardian_budget_or_inventory(self):
  from aeris_runtime.product_runtime import WorkbenchRuntime
  from aeris_runtime import candidate as candidate_module
  selected=ROOT/'evidence/nativejournal17/candidates'/('a'*64)
  with patch('aeris_runtime.candidate.load',return_value={'label':'betasim-rc02-code-mock-hold'})as reader:
   # Model the already loaded immutable candidate used by WorkbenchRuntime's
   # constructor. No environment value supplies or overrides its label.
   manifest=candidate_module.load(selected,selected.name);reader.assert_called_once_with(selected,selected.name)
  owner=WorkbenchRuntime.__new__(WorkbenchRuntime);owner.manifest=manifest
  with patch('aeris_runtime.pipeline_contract.require_closed_contract')as contract,\
   patch('aeris_runtime.product_runtime.capture_avd_baseline')as inventory,\
   patch('aeris_runtime.product_runtime.MetadataBudget')as budget,\
   patch('aeris_runtime.product_runtime.DiagnosticJob')as guardian:
   with self.assertRaisesRegex(ValueError,'CODE_MOCK_PACKAGE_NOT_RUNTIME_QUALIFIED_NO_ACTORS'):owner.bootstrap()
   contract.assert_not_called();inventory.assert_not_called();budget.assert_not_called();guardian.assert_not_called()
 def test_direct_authorization_reloads_held_candidate_and_refuses_valid_capsule(self):
  from aeris_runtime import release_plan_h13 as plan
  candidate='a'*64;name='sdk-first';row=plan.role(name)
  with tempfile.TemporaryDirectory(prefix='codex-tmp-packagehold-20261107-',dir=ROOT/'evidence/betarc01')as scratch:
   p=Path(scratch)/'authorization.json'
   value={'format':'aeris-h13-root-role-execution-authorization','version':1,
    'status':'ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE',
    'candidateSHA256':candidate,'role':name,'slot':row['slot'],
    'rolePlanSHA256':hashlib.sha256((plan.PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()).hexdigest(),
    'userResumedActualExecution':True,'automaticRetry':False,'authorityRestorable':False,
    'hostQualificationRef':{'path':str(p),'bytes':1,'sha256':'f'*64}}
   raw=json.dumps(value).encode();p.write_bytes(raw)
   with patch('aeris_runtime.candidate.load',return_value={'label':'betasim-rc02-code-mock-hold'})as reader,\
    patch('aeris_runtime.rc01.ref_file')as host:
    with self.assertRaisesRegex(ValueError,'CODE_MOCK_PACKAGE_NOT_RUNTIME_QUALIFIED_NO_ACTORS'):
     plan.require_execution(name,candidate,str(p),hashlib.sha256(raw).hexdigest())
    reader.assert_called_once_with(ROOT/'evidence/nativejournal17/candidates'/candidate,candidate)
    host.assert_not_called()

class OriginalNativeBinding(unittest.TestCase):
 def setUp(self):
  self.receipt=json.loads((ROOT/'evidence/betaandroid01/fresh-native-build01.json').read_bytes())
  cold=json.loads((ROOT/'evidence/betarc01/m1905/reports/fresh-install-cold-verification.json').read_bytes())
  self.manifest=json.loads((ROOT/'evidence/nativejournal17/candidates'/cold['candidateSHA256']/'candidate.json').read_bytes())
  self.name='planning/betaandroid01/native/src/vn/rtr/aeris/mission/FreshRegistryReceiver17.java'
 def test_actual_receiver_matches_current_build_and_original_candidate(self):
  self.assertEqual(self.receipt['sha256'],self.manifest['native']['APK_SHA256'])
  self.assertEqual(self.receipt['sourcePins'][self.name],self.manifest['native']['sourcePins'][self.name])
  self.assertEqual(hashlib.sha256((ROOT/self.receipt['apk']).read_bytes()).hexdigest(),self.receipt['sha256'])
  verify_selected_receiver(SimpleNamespace(repo=ROOT,manifest=self.manifest))
 def test_missing_selected_pin_refused(self):
  manifest=copy.deepcopy(self.manifest);manifest['native']['sourcePins'].pop(self.name)
  with self.assertRaisesRegex(ValueError,'FRESH_RECEIVER_IN_SELECTED_APK'):verify_selected_receiver(SimpleNamespace(repo=ROOT,manifest=manifest))
 def test_wrong_selected_pin_refused(self):
  manifest=copy.deepcopy(self.manifest);manifest['native']['sourcePins'][self.name]='0'*64
  with self.assertRaisesRegex(ValueError,'FRESH_RECEIVER_IN_SELECTED_APK'):verify_selected_receiver(SimpleNamespace(repo=ROOT,manifest=manifest))
 def test_unselected_adjacent_native_tree_cannot_supply_receiver(self):
  self.assertFalse((HERE/'native/src/vn/rtr/aeris/mission/FreshRegistryReceiver17.java').exists())
  verify_selected_receiver(SimpleNamespace(repo=ROOT,manifest=self.manifest))

if __name__=='__main__':unittest.main()
