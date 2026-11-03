"""Original emulator.run admission boundary, external actors forbidden."""
from pathlib import Path
import ast,contextlib,copy,hashlib,importlib.util,io,json,os,shutil,sys,time,unittest
from types import SimpleNamespace as NS
from unittest.mock import patch
B=Path(__file__).resolve().parent;ROOT=B.parents[2];sys.dont_write_bytecode=True;sys.path[:0]=[str(B/'source'),str(ROOT)];os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);os.environ['AERIS_CANDIDATE_SHA256']='a'*64
from aeris_runtime import emulator as E,cleanup as C,policy as P,release_plan_h13 as R,history_storage as HS
from aeris_runtime.metadata_budget import MetadataBudget
spec=importlib.util.spec_from_file_location('unchanged_epoch03_tests',B/'test-guardian-epoch03.py');OLD=importlib.util.module_from_spec(spec);spec.loader.exec_module(OLD)
class CRegression(OLD.Epoch):
 # The old explicit role-name assertion belongs to epoch03, not current roles.
 test_fresh_finite_sdk_epoch_and_closed_failed_history=None

class Admission(unittest.TestCase):
 def exercise(self,free,*,before=None,disk_error=None,write_error=None,serialize_error=False):
  root=ROOT/'.admission04-memory-only'/R.slot('sdk-first')/'guardian';self.assertFalse(root.exists());budget=MetadataBudget.__new__(MetadataBudget);writes={};evaluations=[];primaries=[];reads=[];next_stage=RuntimeError('NEXT_STAGE_SENTINEL_NO_ACTOR');actual_cleanup=C.cleanup
  class NoActorSpec:
   def __getitem__(self,key):raise next_stage
  def disk(repo):
   reads.append(str(repo))
   if disk_error is not None:raise disk_error
   return NS(free=free)
  def selected(value,seconds):
   b=P.case_budget(value,seconds);evaluations.append(copy.deepcopy(b));return b
  def write(this,owner,path,raw,**kwargs):
   name=Path(path).name
   if write_error is not None and name in('failure.json','closure.json'):raise write_error
   writes[name]=json.loads(raw);return {}
  def cleanup(primary,ops):primaries.append(primary);return actual_cleanup(primary,ops)
  original=E.canonical
  def canonical(value):
   if serialize_error:raise ValueError('DIAGNOSTIC_SERIALIZATION_INJECTED')
   return original(value)
  campaign=NS(check=(lambda:None)if before is None else lambda:(_ for _ in()).throw(before))
  with patch.object(MetadataBudget,'require_real_actor',return_value=None),patch.object(MetadataBudget,'write',autospec=True,side_effect=write),patch.object(E,'Campaign',return_value=campaign),patch.object(shutil,'disk_usage',side_effect=disk),patch.object(E,'case_budget',side_effect=selected),patch.object(E,'prepare_adb_server',side_effect=AssertionError('ADB_FORBIDDEN'))as adb,patch.object(E.subprocess,'Popen',side_effect=AssertionError('PROCESS_FORBIDDEN'))as popen,patch.object(C,'cleanup',side_effect=cleanup),patch.object(E,'canonical',side_effect=canonical),contextlib.redirect_stdout(io.StringIO()):
   exitcode=E.run(NoActorSpec(),root,'NO_CLOCK_FILE',lambda:{},seconds=180,budget=budget)
  self.assertEqual(exitcode,1);adb.assert_not_called();popen.assert_not_called();self.assertFalse(root.exists());return NS(writes=writes,evaluations=evaluations,primaries=primaries,reads=reads,next_stage=next_stage)
 def test_below_equal_above_exact_original_budget_single_read(self):
  required=P.case_budget(maximum_seconds=180)['requiredFreeBytes']
  for free in(required-1,required,required+1):
   v=self.exercise(free);self.assertEqual(len(v.reads),1);self.assertEqual(len(v.evaluations),1);original=v.evaluations[0];record=v.writes['failure.json']['startupCaseBudget'];expected=free>=required
   self.assertEqual(record['actualFreeBytes'],free);self.assertEqual(record['requiredFreeBytes'],required);self.assertIs(record['admitted'],expected);self.assertEqual(record['selectedSeconds'],180);self.assertTrue(record['comparisonReached']);self.assertEqual(record['status'],'STARTUP_ADMITTED'if expected else'STARTUP_REFUSED');self.assertEqual(record['actualFreeBytes'],original['actualFreeBytes']);self.assertEqual(record['admitted'],original['admitted']);self.assertLessEqual(record['readCalculationBracketStartedHostNs'],record['readCalculationBracketFinishedHostNs']);self.assertEqual(record['candidateSHA256'],'a'*64);self.assertLessEqual(len(E.canonical(record)),1024)
   for name in('closure.json','phase-timing.json'):self.assertEqual(v.writes[name]['startupCaseBudget'],record)
   if expected:self.assertIs(v.primaries[0],v.next_stage)
   else:self.assertEqual(str(v.primaries[0]),'EMULATOR_EXACT_SELECTED_CASE_BUDGET')
 def test_later_free_mutation_does_not_change_original_capture(self):
  required=P.case_budget(maximum_seconds=180)['requiredFreeBytes'];later=[required-1];actual=P.case_budget
  def mutate(value,seconds):result=actual(value,seconds);later[0]=required+10**9;return result
  with patch.object(P,'case_budget',side_effect=mutate):v=self.exercise(later[0])
  self.assertGreater(later[0],required);self.assertEqual(v.writes['closure.json']['startupCaseBudget']['actualFreeBytes'],required-1);self.assertFalse(v.writes['closure.json']['startupCaseBudget']['admitted']);self.assertEqual(len(v.reads),1)
 def test_failure_before_budget_has_honest_not_reached_capture(self):
  error=RuntimeError('BEFORE_BUDGET');v=self.exercise(0,before=error);self.assertIs(v.primaries[0],error);self.assertEqual(v.reads,[]);record=v.writes['failure.json']['startupCaseBudget'];self.assertEqual(record['status'],'NOT_REACHED');self.assertIsNone(record['actualFreeBytes']);self.assertIsNone(record['admitted']);self.assertFalse(record['comparisonReached'])
 def test_failed_original_free_query_is_not_captured_not_fake_zero(self):
  error=OSError('ORIGINAL_DISK_READ');v=self.exercise(0,disk_error=error);self.assertIs(v.primaries[0],error);self.assertEqual(len(v.reads),1);record=v.writes['closure.json']['startupCaseBudget'];self.assertEqual(record['status'],'NOT_CAPTURED');self.assertIsNone(record['actualFreeBytes']);self.assertIsNone(record['readCalculationBracketFinishedHostNs'])
 def test_original_primary_survives_all_diagnostic_serialization_faults(self):
  error=RuntimeError('PRIMARY_BEFORE_BUDGET');v=self.exercise(0,before=error,serialize_error=True);self.assertIs(v.primaries[0],error);self.assertTrue(any('GUARDIAN_FAILURE_DIAGNOSTIC_UNDURABLE'in n for n in error.__notes__));self.assertTrue(any('GUARDIAN_CLOSURE_DIAGNOSTIC_UNDURABLE'in n for n in error.__notes__));self.assertEqual(v.writes,{})
 def test_original_primary_survives_failure_and_closure_storage_faults(self):
  error=RuntimeError('ORIGINAL_PRIMARY');v=self.exercise(0,before=error,write_error=OSError('STORAGE_INJECTED'));self.assertIs(v.primaries[0],error);self.assertTrue(any('CLOSURE_DIAGNOSTIC_UNDURABLE'in n for n in error.__notes__));self.assertEqual(v.writes['phase-timing.json']['originalFailure'],'RuntimeError:ORIGINAL_PRIMARY')
 def test_no_primary_closure_storage_exception_remains_fatal_actual_ast(self):
  # Execute the exact source try-block without inventing a normal emulator.
  tree=ast.parse(Path(E.__file__).read_text());function=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='run');block=next(n for n in ast.walk(function)if isinstance(n,ast.Try)and any(isinstance(x,ast.Constant)and x.value=='GUARDIAN_CLOSURE_DIAGNOSTIC_UNDURABLE:'for x in ast.walk(n))and len(n.body)==1)
  error=OSError('NORMAL_CLOSE_STORAGE');budget=NS(write=lambda*a,**k:(_ for _ in()).throw(error));ns=dict(E.__dict__);ns.update(primary=None,root=ROOT/'never-created',budget=budget,failure=None,child=None,receipts={},output_receipt=None,health_receipt=None,startup_budget_capture=lambda:{'status':'STARTUP_ADMITTED'})
  try:exec(compile(ast.Module(body=[block],type_ignores=[]),'actual_selected_closure_block','exec'),ns)
  except BaseException as actual:self.assertIs(actual,error)
  else:self.fail('SUCCESS_STORAGE_FAILURE_MUST_BE_FATAL')
 def test_current_roles_history_and_prior_scope(self):
  self.assertEqual(R.sdk_slots(),('m1301','m1302'));self.assertEqual(len(R.plan()['roles']),18);self.assertFalse(R.plan()['historicalMeasurement']['qualification']);self.assertEqual(len(HS.history_roots(ROOT/'evidence/betarc01')),25)
  for name in('m1201','m1202','m1101','m1001'):
   with self.assertRaises(ValueError):R.role_for_slot(name)
  for name in('sdk-first','sdk-second'):self.assertEqual(R.role(name)['seconds'],180);self.assertEqual(R.role(name)['newGenerations'],0)

if __name__=='__main__':unittest.main()
