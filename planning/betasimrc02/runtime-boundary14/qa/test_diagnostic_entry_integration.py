"""Actual entry forecasts share a real publisher cut over TEMP OS diagnostic data.
Current deployed source/Inventory/disk/artifact checks execute without PASS
stubs. Typed host/auth documents here are actor-inert fixture DATA for a missing
candidate; no current C0, profile, SDK, or mission qualification is claimed.
"""
from pathlib import Path
from contextlib import contextmanager
from types import SimpleNamespace
import importlib,json,os,shutil,sys,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[2]
sys.path[:0]=[str(BASE/'runtime/source'),str(ROOT),str(HERE)];sys.dont_write_bytecode=True
import test_receipt_materialization as F
from test_diagnostic_physical import PipeProcess
from aeris_runtime.integrated_release import roles,PACKAGE_ROOT
E=importlib.import_module('planning.betasimrc02.runtime-boundary14.entry');H=importlib.import_module('planning.betasimrc02.runtime-boundary14.history_phase');A=F.A;D=F.D;L=F.L
class DiagnosticEntryIntegrationQA(unittest.TestCase):
 @contextmanager
 def fixture(self):
  helper=F.ReceiptMaterializationQA()
  with helper.fixture()as(root,home,policy,asset),patch.dict(os.environ,{'AERIS_REPOSITORY_ROOT':str(ROOT),'AERIS_CANDIDATE_SHA256':'a'*64}):
   previous=os.environ.pop('AERIS_CANDIDATE_DIR',None)
   try:
    target=L.LIMIT-176*1024;p=L.ENVELOPE_ROOT/'retained-before.bin';fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:os.ftruncate(fd,target);os.pwrite(fd,b'P'*target,0);os.fsync(fd)
    finally:os.close(fd)
    self.assertEqual(p.stat().st_blocks*512,target)
    # Exact finite old closed-diagnostic DATA, not a project/runtime copy.
    # L.closed_writers remains genuine and freshly verifies all original hashes,
    # membership, source-held seal and real old producer PID observations.
    self.assertGreaterEqual(shutil.disk_usage(ROOT).free,10*2**30)
    old_seal=json.loads((ROOT/L.SEAL).read_bytes());names={L.SEAL,old_seal['entryBaselineRef']['path']}
    for old in old_seal['roots'].values():
     names.update(old['files']);names.update(ref['path']for ref in old['producerClosureRefs'])
    for name in names:
     target_path=root/name;target_path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target_path)
    yield helper,root,home,policy,asset
   finally:
    if previous is not None:os.environ['AERIS_CANDIDATE_DIR']=previous
 def compare(self,*,blocked=False):
  graph=json.loads((BASE/'runtime/source/aeris_runtime/assets/product-input-closure.json').read_bytes());phase=H.support_contract(graph);self.assertTrue(phase['supported'],phase['reasons']);actual=L.physical(L.ENVELOPE_ROOT);order=list(roles())
  prefix=E.supervisor_prefix_budget(order,order[-1],allocated=actual,source_eligibility=phase)
  whole=E.admission_assess('fresh-install');budget=whole['diagnosticNextDispatchBudget']
  self.assertEqual(prefix['futurePhysicalBoundBytes'],budget['futurePhysicalBoundBytes']);self.assertEqual(prefix['admitted'],budget['admitted']);self.assertEqual(prefix['diagnosticPublicationCut'],budget['diagnosticPublicationCut']);self.assertFalse(prefix['actorsAuthorized'])
  if blocked:self.assertFalse(prefix['admitted']);self.assertFalse(whole['metadataSourceInventoryAdmitted'])
  else:self.assertTrue(prefix['admitted'],prefix.get('blockers'));self.assertEqual(prefix['projectedBytes'],L.LIMIT)
  return prefix,whole
 def put(self,path,value):
  path.parent.mkdir(parents=True,exist_ok=True);raw=D.canonical(value)
  with path.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
  return {'path':str(path),'bytes':len(raw),'sha256':D.sha(raw)}
 def intent(self,root,role):
  screen=E.admission_assess(role)
  required=('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')
  self.assertTrue(all(screen[k]is True for k in required),{k:screen.get(k)for k in(*required,'metadataInventoryFailure')})
  args=SimpleNamespace(candidate='a'*64,role=role,node=shutil.which('node'),image='MOCK_OS_DATA_NOT_A_DOCKER_GRANT',storage_anchor='MOCK_ANCHOR_NOT_AUTHORITY',storage_anchor_sha='1'*64,accepted_short='MOCK_SHORT_NOT_ACCEPTANCE',accepted_short_sha='2'*64,old_fault='MOCK_FAULT_NOT_ACCEPTANCE',old_fault_sha='3'*64,gate_proof=[],approved_source=[])
  planned=roles()[role];source=D.sha((BASE/'entry.py').read_bytes());home=root/'evidence/betarc01/reports'
  host={'format':'aeris-boundary14-root-host-qualification','version':1,'candidateSHA256':args.candidate,'role':role,'slot':planned['slot'],'status':'SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED','selectedModuleOriginVerified':True,'dispatchInput':vars(args),'adminSourceSHA256':source,'admission':{k:screen[k]for k in required},'automaticRetry':False,'authorityRestorable':False,'flightAcceptance':False,'fixtureDataNotActorAuthority':True}
  href=self.put(home/('boundary14-'+role+'-host01.json'),host)
  auth={'format':'aeris-h13-root-role-execution-authorization','version':1,'status':'ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE','candidateSHA256':args.candidate,'role':role,'slot':planned['slot'],'rolePlanSHA256':D.sha((PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()),'userResumedActualExecution':True,'automaticRetry':False,'authorityRestorable':False,'hostQualificationRef':href}
  aref=self.put(home/('boundary14-'+role+'-authorization01.json'),auth)
  argv=E.supervisor_build_argv(args,planned,root/'evidence/nativejournal17/candidates'/args.candidate,aref);graph=json.loads((BASE/'runtime/source/aeris_runtime/assets/product-input-closure.json').read_bytes());phase=H.support_contract(graph)
  intent=E.dispatch_intent(argv,role=role,candidate=args.candidate,host_ref=href,authorization_ref=aref,source_sha=source,maximum=600,source_eligibility=phase,raw_start=A.offsets());A.open_journal().append('intent',D.canonical(intent),role=role,encoded_limit=2048);return argv,intent
 def capture(self,role,argv,raw,err=b'',code=0):
  return E.supervisor_capture_root(argv,role=role,candidate='a'*64,maximum=600,raw_start=A.offsets(),spawn=lambda*a,**k:PipeProcess(raw,err,code))
 def test_all_publication_states_same_entry_and_prefix_cut_without_double_hold(self):
  with self.fixture()as(helper,root,home,policy,asset):
   before=self.compare()[0];self.assertFalse(A.PACK.exists());A.open_journal();self.assertFalse(A.PACK.exists(),'Journal construction is read-only before first intent')
   helper.publish(home,policy,asset);after=self.compare()[0];self.assertEqual(before['futurePhysicalBoundBytes']-after['futurePhysicalBoundBytes'],4096)
   role=list(roles())[0];argv,intent=self.intent(root,role);pending=self.compare()[0];cut=pending['diagnosticPublicationCut'];self.assertEqual(cut['phase'],'PENDING_INTENT_MATERIALIZED_NOT_AUTHORITY');self.assertGreater(cut['normalMaterializedBytes'],0);self.assertFalse(cut['actorsAuthorized'])
   self.capture(role,argv,b'{"status":"FIXTURE_ROOT_CLOSED_NOT_MISSION"}\n');closed=self.compare()[0];self.assertEqual(closed['diagnosticPublicationCut']['phase'],'NORMAL_COMPLETED_PREFIX')
   # Administrative Root exit0 is not a closed campaign/SDK qualification.
   # The genuine next-role gate MUST refuse, rather than a fabricated SDK PASS.
   next_screen=E.admission_assess(list(roles())[1]);self.assertFalse(next_screen['metadataSourceInventoryAdmitted']);self.assertIn('COLD_NEXT_DECLARED_ROLE',next_screen['metadataInventoryFailure'])
  with self.fixture()as(helper,root,home,policy,asset):
   helper.publish(home,policy,asset);role=list(roles())[0];argv,intent=self.intent(root,role);self.compare();self.capture(role,argv,b'',b'fixture original stderr before natural failure',1);failed=self.compare(blocked=True)[0];self.assertIn('RUNTIME_FAILED_STOP',failed['blockers'])
   A.final_failure_once('MOCK_FINAL_NO_ACTORS');final=self.compare(blocked=True)[0];self.assertEqual(final['diagnosticPublicationCut']['phase'],'FINAL');self.assertEqual(final['diagnosticPublicationCut']['oldEvidenceCreditBytes'],0);self.assertEqual(final['diagnosticPublicationCut']['failedOwnerRefundBytes'],0)
 def test_torn_foreign_pending_output_and_stale_cut_stop_full_and_prefix(self):
  for mode in('torn','foreign','output','stale'):
   with self.subTest(mode=mode),self.fixture()as(helper,root,home,policy,asset):
    helper.publish(home,policy,asset);role=list(roles())[0];argv,intent=self.intent(root,role)
    if mode=='torn':A.PACK.write_bytes(A.PACK.read_bytes()[:-1])
    elif mode=='foreign':policy['offlineReceiptRef']['sha256']='0'*64;asset.write_bytes(D.canonical(policy))
    elif mode=='output':A.append_raw('stdout',b'not yet closed or source-accepted',start={'stdout':0,'stderr':0},role_encoded_bytes=512,expected_offset=0)
    else:
     with self.assertRaises(ValueError):D.administrative_cut(allocated=L.physical(L.ENVELOPE_ROOT)-4096)
     continue
    self.compare(blocked=True)
if __name__=='__main__':unittest.main()
