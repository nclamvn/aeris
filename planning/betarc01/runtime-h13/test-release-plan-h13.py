"""Finite control-plane plan and source consumers, no actual authorization."""
from pathlib import Path
import contextlib,copy,hashlib,importlib.util,io,json,os,sys,tempfile,unittest
from types import SimpleNamespace as NS
from unittest.mock import patch
B=Path(__file__).resolve().parent;R=B.parents[2];os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.dont_write_bytecode=True;sys.path[:0]=[str(B/'source'),str(R)]
from aeris_runtime import release_plan_h13 as P,reconcile_h13 as C,rc01,mission16
spec=importlib.util.spec_from_file_location('root_h13_cli',B/'root-release-h13.py');CLI=importlib.util.module_from_spec(spec);spec.loader.exec_module(CLI)

class ReleasePlan(unittest.TestCase):
 def test_single_role_plan_drives_scopes_durations_and_capacity(self):
  v=P.plan();self.assertEqual(len(v['roles']),16);self.assertEqual(len(set(r['slot']for r in v['roles'].values())),16)
  for name,r in v['roles'].items():self.assertEqual(P.role_for_slot(r['slot']),(name,dict(r)));self.assertEqual(mission16.SLOTS[r['slot']],r['seconds'])
  self.assertEqual(rc01.REPAIR_RESERVE,2);self.assertEqual(rc01.generation_forecast(2,P.slot('native-gate'),remaining_generations=0)['projectedMaximumActive'],6)
  for name,active in(('polygon',0),('corridor',2),('link-loss',0)):
   r=P.role(name);expected=active+r['newGenerations']+r['remainingGenerations']+2;self.assertEqual(rc01.generation_forecast(active,r['slot'],remaining_generations=r['remainingGenerations'])['projectedMaximumActive'],expected)
 def test_foreign_historical_slots_and_budget_discount_refused(self):
  for slot in('g106','g108','m1001','m901','m1106','other'):
   with self.assertRaises(ValueError):P.role_for_slot(slot)
  with self.assertRaises(ValueError):P.role('foreign')
  with self.assertRaisesRegex(ValueError,'REMAINING'):rc01.generation_forecast(0,P.slot('link-loss'),remaining_generations=0)
 def test_plan_cached_immutable_not_per_frame_filesystem(self):
  v=P.plan()
  with self.assertRaises(TypeError):v['roles']['native-gate']['slot']='g999'
  with patch.object(Path,'read_bytes',side_effect=AssertionError('NO_EXTRA_COLD_READ')):
   self.assertEqual(P.slot('native-gate'),v['roles']['native-gate']['slot']);self.assertIs(P.plan(),v)
 def test_missing_root_authorization_keeps_code_mock_only(self):
  with self.assertRaisesRegex(ValueError,'NOT_AUTHORIZED'):P.require_execution('native-gate','a'*64,None,None)
  self.assertFalse(P.plan()['historicalMeasurement']['qualification']);self.assertFalse(P.plan()['automaticRetries'])
 def test_actual_m1001_replayed_without_promotion(self):
  p=C.historical_measurement();self.assertEqual(p['kernelBootUUID'],P.plan()['historicalMeasurement']['bootUUID']);self.assertEqual(p['scope'],'NORMAL_M1001_MEASUREMENT_NOT_QUALIFICATION');self.assertFalse(p['qualification'])
 def test_first_sdk_schema_rejects_wrong_candidate_boot_and_promoted_prior(self):
  # Actual raw prior is proved separately; these are metadata consumer negatives.
  prior={'scope':'NORMAL_M1001_MEASUREMENT_NOT_QUALIFICATION','slot':'m1001','candidateSHA256':P.plan()['historicalMeasurement']['candidateSHA256'],'reportSHA256':'b'*64,'kernelBootUUID':P.plan()['historicalMeasurement']['bootUUID']};manifest={'native':{'APK_SHA256':'c'*64}}
  proof={'format':'aeris-h13-root-sdk-prerequisite','version':1,'status':prior['scope'],'candidateSHA256':'a'*64,'role':'sdk-first','slot':P.slot('sdk-first'),'selectedAPKSHA256':'c'*64,'priorSlot':prior['slot'],'priorCandidateSHA256':prior['candidateSHA256'],'priorReportSHA256':prior['reportSHA256'],'priorKernelBootUUID':prior['kernelBootUUID'],'priorWasMeasurement':True,'authorityRestorable':False}
  with patch.object(C,'prior_for_role',return_value=prior):
   self.assertEqual(C.require_sdk_prerequisite(proof,'sdk-first','a'*64,manifest),prior)
   for key,value in [('candidateSHA256','d'*64),('priorKernelBootUUID','foreign'),('priorWasMeasurement',False),('slot','m1001'),('status','QUALIFIED')]:
    v=copy.deepcopy(proof);v[key]=value
    with self.assertRaises(ValueError):C.require_sdk_prerequisite(v,'sdk-first','a'*64,manifest)
 def test_old_sdk_metadata_never_authorizes_new_g1(self):
  with tempfile.TemporaryDirectory(prefix='h13-proof-',dir=R/'evidence/betarc01')as tmp:
   p=Path(tmp)/'old.json';raw=json.dumps({'format':'aeris-h11-root-reconciled-sdk-cold-acceptance','version':1,'candidateSHA256':'a'*64,'slots':['m901','m902']}).encode();p.write_bytes(raw)
   with self.assertRaisesRegex(ValueError,'NEW_PAIR'):C.require_qualification(p,hashlib.sha256(raw).hexdigest(),'a'*64)
 def test_resume_attempt_latches_before_first_command_even_on_failure(self):
  calls=[]
  def cold(deadline):calls.append('COLD');raise RuntimeError('MOCK_FIRST_READ_FAILURE')
  d=NS(_cold_absence=cold);owner=NS(manifest={'native':{'APK_SHA256':'a'*64}});case={'device':d}
  with patch.object(C,'originals',return_value={}):
   with self.assertRaisesRegex(RuntimeError,'MOCK_FIRST'):C.resume_existing(owner,case,deadline_ns=1)
   with self.assertRaisesRegex(ValueError,'RESUME_ONCE'):C.resume_existing(owner,case,deadline_ns=1)
  self.assertTrue(d.resumeH13Attempted);self.assertEqual(calls,['COLD'])
 def test_cli_duplicate_identity_reserved_equal_forms_and_abbreviation(self):
  base=['--candidate','unused','--candidate-sha','a'*64,'--role','sdk-first','--inspect']
  with contextlib.redirect_stderr(io.StringIO()):
   for extra in(['--role=sdk-second'],['--candidate=other'],['--seconds=1'],['--remaining-generations=0'],['--scenario=other'],['--slot=g106']):
    with self.assertRaises(SystemExit):CLI.parse(base+extra)
   with self.assertRaises(SystemExit):CLI.parse(['--candidate','unused','--candidate-sha','a'*64,'--rol','sdk-first'])
  a,rest=CLI.parse(base);self.assertTrue(a.inspect);self.assertIsNone(a.execute_authorization);self.assertEqual(rest,[])
 def closure_fixture(self):
  root=R/'evidence/betarc01/m1001';D=P.plan()['historicalMeasurement']['candidateSHA256'];manifest=C.decode((R/'evidence/nativejournal17/candidates'/D/'candidate.json').read_bytes());g=C.decode((root/'guardian/closure.json').read_bytes());return root,D,manifest,g['guestSyncH4']['argv'][0]
 def test_actual_measurement_closure_has_false_flight_and_original_empty_sync(self):
  root,D,manifest,adb=self.closure_fixture();self.assertTrue(C._normal_closure(root,D,measurement=True,manifest=manifest,adb=adb))
 def test_false_flight_or_fabricated_sync_metadata_refused(self):
  root,D,manifest,adb=self.closure_fixture();path=root/'guardian/closure.json';original=Path.read_bytes
  for key,value in [('flightAcceptance',True),('flightCommands',1),('argv',[adb,'-s','emulator-5582','shell','true']),('stdoutHex','ff'),('captureComplete',False),('deadlineHostNs',0)]:
   def changed(p):
    raw=original(p)
    if p==path:
     v=json.loads(raw)
     if key in('flightAcceptance','flightCommands'):v[key]=value
     else:v['guestSyncH4'][key]=value
     return json.dumps(v).encode()
    return raw
   with self.subTest(key=key),patch.object(Path,'read_bytes',changed),self.assertRaises(ValueError):C._normal_closure(root,D,measurement=True,manifest=manifest,adb=adb)
 def test_empty_child_capture_metadata_cannot_hide_actual_bytes(self):
  root,D,manifest,adb=self.closure_fixture();target=root/'diagnostics/guardian-process/stdout';original=Path.read_bytes
  def changed(p):return b'UNEXPECTED_CHILD_OUTPUT'if p==target else original(p)
  with patch.object(Path,'read_bytes',changed),self.assertRaisesRegex(ValueError,'ACTUAL_EMPTY_CHILD_CAPTURE'):C._normal_closure(root,D,measurement=True,manifest=manifest,adb=adb)

if __name__=='__main__':unittest.main(verbosity=2)
