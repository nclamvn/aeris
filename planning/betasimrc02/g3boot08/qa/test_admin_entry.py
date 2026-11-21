"""Actual administrative main/publisher integration with declared actor seams.

Only candidate/readiness/OS providers and Root capture are fixture callbacks.
Real argument dispatch, host/capsule publication, append framing, original
diagnostic writer, scope rejection and durable intent reads execute.
No Root/emulator/SDK/SITL child is created.
"""
from pathlib import Path
from unittest.mock import patch
import contextlib,hashlib,io,json,os,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
from planning.betasimrc02.g3boot08 import run_role as R,lifecycle as L,admission,reader_contract,root as entry
from aeris_runtime import integrated_release,candidate,pipeline_contract,entry as origins,release_plan_h13,monitor

class AdminEntry(unittest.TestCase):
 def fixture(self):
  temp=tempfile.TemporaryDirectory(prefix='fixture-admin-entry-',dir=HERE);self.addCleanup(temp.cleanup);repo=Path(temp.name)
  evidence=repo/'evidence/betasim-g3-life/boot08';evidence.mkdir(parents=True);cid='a'*64;selected=repo/'evidence/nativejournal17/candidates'/cid;asset=selected/'source/aeris_runtime/assets/release-plan-h13.json';asset.parent.mkdir(parents=True);asset.write_text('{"fixture":"read-only-plan"}\n')
  spec=repo/'fixture-spec.json';spec.write_text('{"fixture":"spec"}\n');planned={'id':'fresh-install','slot':'m3301','driver':'forensic','kind':'forensic'}
  stack=contextlib.ExitStack();self.addCleanup(stack.close)
  for obj,name,value in[(R,'ROOT',repo),(R,'HERE',evidence),(R,'JOURNAL',evidence/'roles.ajz08'),(L,'ROOT',repo),(L,'ENVELOPE_ROOT',evidence.parent),(L,'EVIDENCE',evidence)]:stack.enter_context(patch.object(obj,name,value))
  stack.enter_context(patch.dict(os.environ,{},clear=False));stack.enter_context(patch.object(sys,'path',list(sys.path)))
  for obj,name,value in[(integrated_release,'roles',{'fresh-install':planned}),(integrated_release,'config',{'profileSpec':'fixture-spec.json','metadataRoot':'evidence/betarc01/release-g3-boot08'}),(candidate,'load',{'productInputClosure':{'fixture':'not-qualification'}}),(origins,'module_origin_receipt',{'fixture':'origin'}),(pipeline_contract,'require_closed_contract',{'fixture':'contract'}),(release_plan_h13,'role',planned),(release_plan_h13,'case_root',repo/'evidence/betarc01/m3301'),(entry,'preserved_failed_slot',{'fixture':'preserved'}),(reader_contract,'rehearse',{'fixture':'reader'}),(admission,'assess',{'diskWholeAdmitted':True,'artifactWholeAdmitted':True,'metadataSourceInventoryAdmitted':True}),(monitor,'host_power',{'AC':True,'batteryPercent':100})]:
   stack.enter_context(patch.object(obj,name,return_value=value))
  return repo,evidence,cid,stack
 def invoke(self,cid,extra=()):
  with patch.object(sys,'argv',['run_role.py','--candidate',cid,'--role','fresh-install','--through','fresh-install',*extra]),contextlib.redirect_stdout(io.StringIO()):return R.main()
 def test_actual_main_durable_intent_is_inside_current_lifecycle_before_callback(self):
  self.assertEqual(R.HERE,L.EVIDENCE);self.assertEqual(R.JOURNAL,L.EVIDENCE/'roles.ajz08')
  repo,evidence,cid,stack=self.fixture();observed=[]
  def capture(argv,**kw):
   rows=R.existing_records();self.assertEqual(len(rows),1);self.assertEqual(rows[0][0]['kind'],'intent');self.assertTrue(R.JOURNAL.is_relative_to(L.EVIDENCE));self.assertTrue(R.JOURNAL.is_file())
   self.assertEqual(argv[2],str(repo/'planning/betasimrc02/g3boot08/root.py'));observed.append(argv)
   return {'status':'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE','rootExit':0,'flightAcceptance':False}
  with patch.object(R,'capture_root',side_effect=capture),patch.object(R.subprocess,'Popen',side_effect=AssertionError('actor forbidden'))as popen:
   with self.assertRaises(SystemExit)as out:self.invoke(cid)
   self.assertEqual(out.exception.code,0);popen.assert_not_called()
  self.assertEqual(len(observed),1);self.assertEqual(len(list((repo/'evidence/betarc01/reports').glob('*.json'))),2)
 def test_foreign_journal_scope_refuses_before_capture_or_popen(self):
  repo,evidence,cid,stack=self.fixture();foreign=evidence.parent/'meta10107/roles.ajz08'
  with patch.object(R,'JOURNAL',foreign),patch.object(R,'capture_root',side_effect=AssertionError('dispatch forbidden'))as capture,patch.object(R.subprocess,'Popen',side_effect=AssertionError('actor forbidden'))as popen:
   with self.assertRaisesRegex(ValueError,'SINGLE_DIAGNOSTIC_SCOPE_BEFORE_REPORT_OR_DISPATCH'):self.invoke(cid)
   capture.assert_not_called();popen.assert_not_called()
  self.assertFalse(foreign.exists());self.assertFalse((repo/'evidence/betarc01/m3301').exists());self.assertFalse((repo/'evidence/betarc01/reports').exists())
 def test_main_continuation_reuses_existing_reference_without_report_overwrite(self):
  repo,evidence,cid,stack=self.fixture();cap=repo/'evidence/betarc01/reports/boot08-fresh-install-authorization01.json';cap.parent.mkdir(parents=True);raw=b'{"fixture":"existing capsule, no actor authority"}\n';cap.write_bytes(raw)
  original=(cap.stat().st_ino,cap.stat().st_mtime_ns,raw);ref={'path':str(cap),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()};proof={'scope':'FIXTURE_PRIOR_HELPER_RESULT_ONLY_NOT_QUALIFICATION'}
  def capture(argv,**kw):
   row=R.existing_records()[0][0];self.assertEqual(row['authorizationRef'],ref);self.assertEqual(row['firstDispatchContinuation'],proof)
   self.assertEqual(argv[argv.index('--execute-authorization')+1],str(cap));return {'status':'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE','rootExit':0,'flightAcceptance':False}
  with patch.object(R,'resume_first_dispatch',return_value=(ref,proof))as helper,patch.object(R,'put_report',side_effect=AssertionError('must not overwrite existing host/auth')),patch.object(R,'capture_root',side_effect=capture),patch.object(R.subprocess,'Popen',side_effect=AssertionError('actor forbidden'))as popen:
   with self.assertRaises(SystemExit)as out:self.invoke(cid,('--existing-authorization',str(cap)+'#'+ref['sha256']))
   self.assertEqual(out.exception.code,0);helper.assert_called_once();popen.assert_not_called()
  self.assertEqual((cap.stat().st_ino,cap.stat().st_mtime_ns,cap.read_bytes()),original)

if __name__=='__main__':unittest.main()
