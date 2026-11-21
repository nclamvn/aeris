"""Independent actual-source refusals. No C0, actor or publication qualification."""
from pathlib import Path
from contextlib import ExitStack,contextmanager
from unittest.mock import patch
import builtins,hashlib,importlib,io,json,os,subprocess,sys,unittest
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
sys.dont_write_bytecode=True;sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_SHA256='0'*64,AERIS_CANDIDATE_DIR=str(ROOT/'evidence/nativejournal17/candidates'/('0'*64)))
P='planning.betasimrc02.runtime-campaign22.'
E=importlib.import_module(P+'entry');M=importlib.import_module(P+'campaign_admission');S=importlib.import_module(P+'funding_scope');L=importlib.import_module(P+'lifecycle')

@contextmanager
def no_publication():
 """Keep reads genuine; stop write/actor boundaries, without any gate PASS stub."""
 calls=[]
 def stop(*args,**kwargs):calls.append('WRITE_OR_ACTOR');raise AssertionError('UNFUNDED_PUBLICATION_OR_ACTOR')
 with ExitStack()as stack:
  real=os.open
  def opened(path,flags,*a,**kw):
   if flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):return stop()
   return real(path,flags,*a,**kw)
  stack.enter_context(patch.object(os,'open',opened))
  for module in(builtins,io):
   original=module.open
   def guarded(path,mode='r',*a,_original=original,**kw):
    if type(mode)is not str or any(c in mode for c in'wax+'):return stop()
    return _original(path,mode,*a,**kw)
   stack.enter_context(patch.object(module,'open',guarded))
  for name in('mkdir','makedirs','rename','replace','unlink','remove','link','symlink','chmod','truncate','pwrite','write'):
   stack.enter_context(patch.object(os,name,stop))
  stack.enter_context(patch.object(subprocess,'Popen',stop))
  yield calls

class IndependentCampaignQA(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from aeris_runtime.product_inputs import validate
  from aeris_runtime.pipeline_contract import require_closed_contract
  cls.graph=validate();require_closed_contract()
  cls.pins={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()for p in cls.graph['pins']}
  cls.paths=[L.EVIDENCE,L.TERMINAL,ROOT/'.local/betaintegrated01/betasim-runtime-campaign22',ROOT/'evidence/betarc01/release-runtime-campaign22',ROOT/'evidence/betarc01/m4401']
  assert not any(p.exists()or p.is_symlink()for p in cls.paths)
 @classmethod
 def tearDownClass(cls):
  assert cls.pins=={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()for p in cls.graph['pins']},'HELD_SOURCE_CHANGED'
  assert not any(p.exists()or p.is_symlink()for p in cls.paths),'UNFUNDED_TARGET_CREATED'
 def test_real_whole_audit_preserves_unknown_bounds_and_planned_prerequisites(self):
  # This invokes the selected Inventory/read_cut and current source validators.
  # Existing AVD readings are explicitly OS observations, not new-target proof.
  for goal,n in(('polygon',6),('corridor',7)):
   with no_publication()as calls:report=M.assess(goal)
   self.assertEqual(calls,[]);self.assertEqual(report['requiredRoleCount'],n)
   self.assertEqual(report['actualFundedRoles'],['fresh-install']);self.assertEqual(report['actualSharedExecutionRoles'],['fresh-install'])
   self.assertTrue(report['freshCapacity']);self.assertFalse(report['wholeAdmitted'])
   self.assertEqual(report['missingRoles'],list(M.PREFIX[1:n]));self.assertEqual(report['metadata']['missingBaselineCount'],n)
   self.assertEqual(report['metadata']['baselineNecessaryLowerBytes'],n*4096+8192)
   self.assertFalse(report['metadata']['transientHoldMultipliedByRoles']);self.assertIsNone(report['metadata']['safePhysicalUpperBytes'])
   self.assertIsNone(report['diagnostic']['safeWholeUpperBytes']);self.assertEqual(report['diagnostic']['prefixNecessaryLowerBytes'],147456)
   self.assertEqual(report['diagnostic']['prefixNecessaryDeficitBytes'],4096)
   # The lower bound concerns REQUIRED expanded coverage, not inputs admitted
   # by today's still-cumulative fresh-only raw guard.
   c=report['diagnostic']['counterexample'];self.assertEqual(c['newFailureStdoutBytes']+c['newFailureStderrBytes'],131072)
   self.assertGreater(c['priorSuccessfulStdoutBytes']+c['newFailureLogicalBytes'],131072)
   self.assertTrue(report['diagnostic']['sourceContract']['actualGlobalRaw128KiBComparison'])
   self.assertTrue(report['diagnostic']['sourceContract']['actualPerRoleOffset128KiBComparison'])
   self.assertTrue(report['baselineSourceContract']['preBudgetWithoutOwnerDebit']);self.assertFalse(report['baselineSourceContract']['prewriteOwnerDebitProved'])
   self.assertEqual(report['metadata']['currentProjectionBytes'],report['metadata']['currentBytes']+report['metadata']['alreadyFundedFutureBytes']+report['metadata']['sharedDiagnosticRemainingBytes'])
   self.assertNotIn('SDK_NOT_YET_RUN',report['blockers']);self.assertFalse(report['authorityGranted']);self.assertFalse(report['actorsStarted']);self.assertTrue(report['sourceOnly'])
   self.assertEqual(len(report['inventoryCutSHA256']),64)
   auth=report['permission'];self.assertEqual(auth['additionalBytes'],12288);self.assertEqual(auth['newBytes'],1191936)
   self.assertEqual(hashlib.sha256((ROOT/auth['authorizationRef']['path']).read_bytes()).hexdigest(),auth['authorizationRef']['sha256'])
   self.assertNotEqual(auth['authorizationRef'],auth['historical1152AuthorizationRef'])
 def test_actual_owned_and_profile_ingress_refuse_before_authority_and_writes(self):
  phase=importlib.import_module(P+'history_phase');reached=[]
  def consumed(*a,**kw):reached.append(True);raise AssertionError('CONSUMED_REACHED_BEFORE_WHOLE_OBJECTIVE')
  argv=[str(AREA/'entry.py'),'--candidate',str(ROOT/'evidence/nativejournal17/candidates'/('0'*64)),'--candidate-sha','0'*64,'--role','fresh-install']
  for callback in(E.owned__main,E.profile_provision):
   with self.subTest(callback=callback.__name__),patch.object(sys,'argv',argv),patch.object(phase,'require_consumed',consumed),no_publication()as calls:
    with self.assertRaises(M.WholeCampaignRefused)as caught:callback()
    self.assertTrue(caught.exception.report['freshCapacity']);self.assertFalse(caught.exception.report['wholeAdmitted']);self.assertEqual(calls,[])
  self.assertEqual(reached,[])
 def test_actual_guard_rejects_changed_cached_auditor_before_callback(self):
  reached=[]
  def foreign(*a,**kw):reached.append(True);raise AssertionError('FOREIGN_AUDITOR_CALLED')
  with patch.object(M,'require_whole',foreign),no_publication()as calls:
   with self.assertRaises(ValueError)as caught:E.require_whole_objective()
  self.assertNotIsInstance(caught.exception,M.WholeCampaignRefused);self.assertEqual(reached,[]);self.assertEqual(calls,[])

if __name__=='__main__':unittest.main()
