"""Genuine Budget/MemberStage filesystem tests, never campaign admission.

An explicitly seeded mock-only funded profile models existing producer lifetime.
Planner/source/OS actor gates are not replaced by a positive qualification.
"""
from pathlib import Path
from unittest.mock import patch
import hashlib,json,os,random,sys,tempfile,threading,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from aeris_runtime import metadata_budget as B,metadata_campaign as C,integrated_release as I,inventory as _inventory,member_stage as S,storage_profile as P,member_pack as M
from .independent_decoder import verify,decode

class MemberStageQA(unittest.TestCase):
 def seed(self,normal=448*1024,baseline=0):
  tmp=tempfile.TemporaryDirectory(prefix='fixture-stage-',dir=HERE);self.addCleanup(tmp.cleanup);base=Path(tmp.name);case=base/'m3501';case.mkdir()
  def observed():return {'metadataBytes':baseline+sum(p.stat().st_blocks*512 for p in base.rglob('*')if p.is_file())}
  budget=B.MetadataBudget(case/'metadata-budget',observed,free=lambda:2**40,mock=True)
  with patch.object(I,'enabled',return_value=False),patch.object(C,'enabled',return_value=False):budget.admit()
  profile=P.profile_contract();state=budget.snapshot();state['storageProfile']={'id':M.PROFILE,'role':'integrated','case':case.name,'normalAllocatedBytes':normal,'sourceSHA256':profile['sourceSHA256']};state['normalProfileAllocatedBytes']=0;state['logicalMemberRefs']={};budget._save(state)
  return budget
 def test_normal_staged_write_uses_real_ledger_and_exact_logical_locator(self):
  b=self.seed();before=b.snapshot();value={'status':'fixture-only','source':'a'*64,'array':list(range(12))};result=b.write_member_value('launch.json',value)
  pack=b.evidence/'guardian/normal-evidence.pack';ref=b.member_reference('launch.json');raw=P.encode_member_value('launch.json',value)
  self.assertFalse((b.evidence/'guardian/launch.json').exists());self.assertEqual(result['logicalReference'],ref)
  self.assertEqual(verify(pack.read_bytes(),ref,True),raw);after=b.snapshot()
  self.assertFalse(after['inFlight']);self.assertEqual(after['closingOwners'],before['closingOwners']);self.assertEqual(after['closureRemaining'],before['closureRemaining'])
  spent=before['remaining']['guardian']-after['remaining']['guardian'];self.assertEqual(spent,after['usedUpperBound']-before['usedUpperBound']);self.assertEqual(spent,after['normalProfileAllocatedBytes']);self.assertGreaterEqual(spent,pack.stat().st_blocks*512)
 def test_normal_overflow_retains_full_original_from_prefunded_stage_failure_only(self):
  b=self.seed(normal=0);value={'status':'whole original still retained','nonce':random.Random(11).randbytes(512).hex()};expected=P.encode_member_value('launch.json',value);before=b.snapshot()
  with self.assertRaisesRegex(ValueError,'STORAGE_PROFILE_NORMAL_ALLOCATED_EXHAUSTED'):b.write_member_value('launch.json',value)
  after=b.snapshot();self.assertEqual(after['phase'],'FAILURE_DRAIN');self.assertFalse(after['closed']);self.assertEqual(after['closureRemaining'],before['closureRemaining']);self.assertEqual(after['closingOwners'],before['closingOwners'])
  pack=b.evidence/'guardian/normal-evidence.pack';ref=b.member_reference('launch.json');self.assertEqual(verify(pack.read_bytes(),ref),expected);self.assertTrue(ref['failureOnly']);self.assertTrue(ref['memberSealed'])
  with self.assertRaises(ValueError):verify(pack.read_bytes(),ref,True)
  with self.assertRaises(ValueError):M.verify_reference(pack.read_bytes(),ref,require_sealed=True)
  self.assertEqual(len(after['inFlight']),1);self.assertEqual(before['remaining']['guardian']-after['remaining']['guardian'],8192);self.assertEqual(after['normalProfileAllocatedBytes'],0)
 def test_forged_stage_wrong_thread_and_fence_before_production_grant_nothing(self):
  b=self.seed();stage=S.MemberStage(b,'launch.json');clone=S.MemberStage.__new__(S.MemberStage);clone.__dict__.update(stage.__dict__);original=RuntimeError('original phase fence');b.begin_failure_drain(original);before=b.state_path.read_bytes()
  with self.assertRaisesRegex(ValueError,'FENCED_BEFORE_MATERIALIZATION'):stage.produce({'unsupported':'after fence'})
  with self.assertRaisesRegex(ValueError,'NOT_ENROLLED'):b.failure_reserved_write(clone,b'forged')
  with self.assertRaises(ValueError):b.failure_reserved_write(stage,b'not produced')
  with self.assertRaises(ValueError):S.MemberStage(b,'admission.json')
  self.assertIsNone(stage.raw);self.assertEqual(b.state_path.read_bytes(),before);self.assertFalse((b.evidence/'guardian/normal-evidence.pack').exists())
  b=self.seed();stage=S.MemberStage(b,'launch.json');raw=stage.produce({'scope':'thread-bound original'});b.begin_failure_drain(RuntimeError('original-fence'));before=b.state_path.read_bytes();errors=[]
  def wrong_thread():
   try:b.failure_reserved_write(stage,raw)
   except BaseException as error:errors.append(error)
  worker=threading.Thread(target=wrong_thread);worker.start();worker.join(2);self.assertFalse(worker.is_alive());self.assertEqual(len(errors),1);self.assertIn('EXACT_ORIGINAL_PENDING_RECORD',str(errors[0]));self.assertEqual(b.state_path.read_bytes(),before)
 def test_large_stage_before_console_or_after_both_durable_eof(self):
  b=self.seed();stage=S.MemberStage(b,'admission.json');self.assertEqual(stage.funding,132*1024)
  b=self.seed();b.write_member_value('admission.json',{'scope':'stage-before-console fixture'})
  b.write('guardian',b.evidence/'guardian/console.txt',b'fixture console\n',append=True)
  before=b.state_path.read_bytes()
  with self.assertRaisesRegex(ValueError,'ADMISSION_BEFORE_CONSOLE'):S.MemberStage(b,'admission.json')
  with self.assertRaisesRegex(ValueError,'LARGE_AFTER_PRODUCER_EOF'):S.MemberStage(b,'phase-timing.json')
  self.assertEqual(b.state_path.read_bytes(),before)
  b.write('guardian',b.evidence/'guardian/health-audit.bin',b'byte fixture not semantic observation',append=True);b.seal_member('console.txt');b.seal_member('health-audit.bin')
  stage=S.MemberStage(b,'phase-timing.json');self.assertEqual(stage.funding,132*1024)
 def test_only_one_staging_window_across_attached_budget_objects(self):
  b=self.seed();stage=S.MemberStage(b,'admission.json');before=b.state_path.read_bytes();same=B.MetadataBudget(b.root,inventory=b.inventory,free=lambda:2**40,mock=True)
  with self.assertRaisesRegex(ValueError,'ONE_CAMPAIGN_SERIALIZER'):S.MemberStage(b,'admission.json')
  with self.assertRaisesRegex(ValueError,'ONE_CAMPAIGN_SERIALIZER'):S.MemberStage(same,'launch.json')
  with self.assertRaisesRegex(ValueError,'SOURCE_FINALIZATION_REQUIRED'):b.release_lease(stage.lease)
  self.assertEqual(b.state_path.read_bytes(),before)

if __name__=='__main__':unittest.main()
