"""Canonical SOURCE_ONLY wiring, not a release/native/candidate qualification.
No fake C0, validator PASS callbacks, origin rewriting or actor processes.
"""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import ast,copy,hashlib,importlib,json,os,sys,unittest
HERE=Path(__file__).resolve().parent;AREA=HERE.parent;ROOT=AREA.parents[2];BASE=AREA/'runtime/source'
SENTINEL='0'*64;CANDIDATE=ROOT/'evidence/nativejournal17/candidates'/SENTINEL
sys.path[:0]=[str(BASE),str(ROOT)];sys.dont_write_bytecode=True
os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(CANDIDATE),AERIS_CANDIDATE_SHA256=SENTINEL)
P=importlib.import_module('aeris_runtime.preview10');M=importlib.import_module('aeris_runtime.metadata_campaign');I=importlib.import_module('aeris_runtime.inventory');G=importlib.import_module('aeris_runtime.integrated_release')
DRIVER=importlib.import_module('planning.betasimrc02.runtime-inventory19.fresh')
EXPECTED_PREVIEW_SHA='bfd0e83f2062cfaff23eb7be656851c15d7de152fb269538d3bff64c1a3c8c84'
BASE_ID='e91bfcc3e377fb18a23f389cf07301e0144884ae8bd177c14a2ca61b69ff5939';BASE_CANDIDATE=ROOT/'evidence/nativejournal17/candidates'/BASE_ID

class CanonicalPreviewQA(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from aeris_runtime.pipeline_contract import require_closed_contract
  from aeris_runtime.product_inputs import validate
  from aeris_runtime.entry import module_origin_receipt
  from aeris_runtime.candidate import load
  R=importlib.import_module('planning.betasimrc02.runtime-inventory19.reader_contract')
  assert Path(P.__file__)==BASE/'aeris_runtime/preview10.py'
  assert hashlib.sha256(Path(P.__file__).read_bytes()).hexdigest()==EXPECTED_PREVIEW_SHA
  cls.graph=validate();cls.contract=require_closed_contract();cls.origins=module_origin_receipt(AREA/'runtime')
  original=load(BASE_CANDIDATE,BASE_ID) # Authentic OLD native/candidate data only.
  proposed=copy.deepcopy(original);proposed['productInputClosure']=cls.graph;proposed['productSourceSHA256']=cls.graph['pins']
  cls.config=G.config();cls.spec=ROOT/cls.config['profileSpec'];raw=cls.spec.read_bytes()
  cls.reader=R.rehearse(SimpleNamespace(repo=ROOT,manifest=proposed,spec_path=cls.spec,specSHA256=hashlib.sha256(raw).hexdigest(),spec=json.loads(raw)))
  cls.evidence=ROOT/'evidence/betarc01/m4101';cls.kw=(CANDIDATE,SENTINEL,cls.evidence,ROOT/'planning/betarc01',cls.spec)
  cls.replay_spec=ROOT/'planning/betasimrc02/runtime-genesis17/fresh-emulator-spec.json'
  cls.replay_kw=(CANDIDATE,SENTINEL,cls.evidence,ROOT/'planning/betarc01',cls.replay_spec)
  cls.unused=[CANDIDATE,cls.evidence,ROOT/cls.config['profileHome'],ROOT/cls.config['metadataRoot'],ROOT/'evidence/betasim-g3-life/runtime-inventory19',ROOT/'evidence/betasim-g3-life/runtime-inventory19-terminal.json']
  assert not any(p.exists()or p.is_symlink()for p in cls.unused)
  # The earlier seven INVENTORY18 cases remain applicable to exact unchanged
  # callee source, not re-executed against a second imported package copy.
  for name in('inventory.py','metadata_campaign.py'):
   assert (BASE/'aeris_runtime'/name).read_bytes()==(BASE_CANDIDATE/'source/aeris_runtime'/name).read_bytes()
  cls.watch=[BASE_CANDIDATE/'candidate.json',Path(P.__file__),cls.spec,ROOT/'evidence/betasim-g3-life/runtime-genesis17-terminal.json']
  for home in(ROOT/'evidence/betasim-g3-life/runtime-genesis17',ROOT/'.local/betaintegrated01/betasim-runtime-genesis17'):
   if home.exists():cls.watch.extend(p for p in home.rglob('*')if p.is_file())
  cls.before=cls.fingerprint()
 @classmethod
 def fingerprint(cls):return {str(p):(p.stat().st_dev,p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns,p.stat().st_blocks,hashlib.sha256(p.read_bytes()).hexdigest())for p in cls.watch}
 @classmethod
 def tearDownClass(cls):
  assert cls.fingerprint()==cls.before,'SOURCE_OR_EXISTING_PROFILE_EVIDENCE_CHANGED'
  assert not any(p.exists()or p.is_symlink()for p in cls.unused),'SOURCE_ONLY_PREVIEW_CREATED_NAMESPACE'
 def public(self,function=None,rows=None):
  # Explicit retained-17 AVD OS-data replay, not a fallback after failed
  # validation and not selected-19 AVD/native/candidate qualification.
  function=P.preview if function is None else function;calls=[];actual=M.future_preview
  def observe(slot,current,*,inventory=None):
   result=actual(slot,current,inventory=inventory);calls.append((inventory,result));return result
  with patch.object(M,'future_preview',side_effect=observe):
   if rows is None:result=function(*self.replay_kw,validate_candidate=False)
   else:
    with patch.object(P,'avd_allocations',return_value=rows):result=function(*self.replay_kw,validate_candidate=False)
  self.assertEqual(len(calls),1);inventory,projection=calls[0];self.assertIs(type(inventory),I.Inventory);self.assertTrue(projection['coldCut']['sourceOnly'])
  self.assertEqual(result['metadataCurrentBytes'],projection['coldCut']['currentBytes']);self.assertEqual(result['metadataColdCutSHA256'],projection['coldCut']['filesystemCut'].identity)
  self.assertEqual(result['metadataFutureIncludingClosureAndLedger'],projection['futureBytes']+result['baselineUnpublishedFutureBytes'])
  self.assertEqual(result['metadataAdmitted'],projection['admitted']and result['metadataCurrentBytes']+result['metadataFutureIncludingClosureAndLedger']<=result['metadataCap'])
  self.assertFalse(result['actorsStarted']);self.assertFalse(result['slotCreated']);self.assertFalse(result['ledgerConstructed']);return result,inventory,projection
 def test_actual_driver_import_is_canonical_then_source_only_public_chain(self):
  saved=sys.argv;path=sys.path;paths=list(path);environment=dict(os.environ);sys.argv=[str(Path(DRIVER.__file__)),'--candidate',str(CANDIDATE),'--candidate-sha',SENTINEL,'--spec',str(self.spec),'--inspect']
  try:
   try:DRIVER.main()
   except (FileNotFoundError,ValueError)as error:
    tb=error.__traceback__;actual=[]
    while tb:
     if tb.tb_frame.f_code.co_filename==str(Path(DRIVER.__file__))and tb.tb_frame.f_code.co_name=='main':actual.append(tb.tb_frame)
     tb=tb.tb_next
    self.assertTrue(actual);imported=actual[-1].f_locals['preview'];self.assertIs(imported,P.preview)
   else:self.fail('Sentinel is not a candidate and real driver must refuse before actors')
  finally:
   sys.argv=saved
   sys.path=path;sys.path[:]=paths
   for key in tuple(os.environ):
    if key not in environment:os.environ.pop(key,None)
   os.environ.update(environment)
  self.assertEqual(imported.__globals__['__file__'],str(BASE/'aeris_runtime/preview10.py'))
  tree=ast.parse(Path(DRIVER.__file__).read_bytes());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');calls=[n for n in ast.walk(main)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='preview'];self.assertEqual(len(calls),1)
  # The actual selected19 AVD is absent: original filesystem guard must refuse,
  # not synthesize an empty observation or initialize a profile.
  with self.assertRaises(FileNotFoundError):imported(*self.kw,validate_candidate=False)
  result,inventory,projection=self.public(imported)
  self.assertEqual(result['metadataCurrentBasis'],'SAME_INVENTORY_AUTHORITATIVE_COLD_CUT');self.assertEqual(self.reader['status'],'PASS_REAL_READERS_NOT_ANDROID_QUALIFICATION')
  self.assertEqual(Path(P.preview.__code__.co_filename),BASE/'aeris_runtime/preview10.py');self.assertFalse(self.evidence.exists())
 def test_unseen_os_allocation_rows_keep_unpublished_baseline_in_future_once(self):
  rows={('unseen-'+str(n)+'-'+'é'*30+'.img'):{'allocatedBytes':512*(n+1),'device':791,'inode':911+n}for n in range(24)}
  result,inventory,projection=self.public(rows=rows);raw=P.baseline_publication_bytes(inventory.baseline)
  expected=((len(raw)+4095)//4096)*4096+8192
  self.assertGreater(len(raw),4096);self.assertEqual(result['baselinePublicationBytes'],len(raw));self.assertEqual(result['baselineUnpublishedFutureBytes'],expected);self.assertEqual(result['baselineAllocationUpperBound'],expected)
  self.assertEqual(result['metadataFutureIncludingClosureAndLedger'],projection['futureBytes']+expected)
  self.assertEqual(result['retainedAVDActualAllocatedBytes'],sum(row['allocatedBytes']for row in rows.values()));self.assertTrue(projection['coldCut']['sourceOnly'])

if __name__=='__main__':unittest.main()
