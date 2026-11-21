"""Actual assembler/profile screen adversaries, never profile/actor creation.
Central DATA validation is not selected-C0/native/Android qualification.
"""
from pathlib import Path
from contextlib import contextmanager,ExitStack
from unittest.mock import patch
import ast,builtins,copy,hashlib,importlib,io,json,os,subprocess,sys,types,unittest
HERE=Path(__file__).resolve().parent;AREA=HERE.parent;ROOT=AREA.parents[2]
sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(ROOT/'evidence/nativejournal17/candidates'/('0'*64)),AERIS_CANDIDATE_SHA256='0'*64)
P='planning.betasimrc02.runtime-profile21.'
E=importlib.import_module(P+'entry');C=importlib.import_module(P+'profile_contract');G=importlib.import_module(P+'bootstrap.avd_gate');R=importlib.import_module(P+'reader_contract');BUILD=importlib.import_module(P+'prepare_source');L=importlib.import_module(P+'lifecycle');S=importlib.import_module(P+'funding_scope')
class Boundary(BaseException):pass
@contextmanager
def no_mutations():
 calls=[]
 def stop(name):
  def fail(*a,**kw):calls.append(name);raise Boundary('FILESYSTEM_OR_ACTOR_BOUNDARY:'+name)
  return fail
 with ExitStack()as stack:
  real=os.open
  def opened(path,flags,*a,**kw):
   if flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):return stop('os.open-write')(path,flags,*a,**kw)
   return real(path,flags,*a,**kw)
  stack.enter_context(patch.object(os,'open',side_effect=opened))
  for module in(builtins,io):
   original=module.open
   def guarded(path,mode='r',*a,_original=original,**kw):
    if type(mode)is not str or any(ch in mode for ch in'wax+'):return stop('python.open-write')(path,mode,*a,**kw)
    return _original(path,mode,*a,**kw)
   stack.enter_context(patch.object(module,'open',side_effect=guarded))
  for name in('mkdir','makedirs','unlink','remove','rename','replace','link','symlink','chmod','truncate','pwrite','write'):
   stack.enter_context(patch.object(os,name,side_effect=stop('os.'+name)))
  stack.enter_context(patch.object(subprocess,'Popen',side_effect=stop('Popen')))
  yield calls

class ProfileIndependentQA(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from aeris_runtime.product_inputs import validate
  from aeris_runtime.pipeline_contract import require_closed_contract
  cls.graph=validate();cls.closed=require_closed_contract();cls.spec=json.loads((AREA/'fresh-emulator-spec.json').read_bytes());cls.base=ROOT/'planning/betasimrc02/runtime-budget20';cls.oldspec=(cls.base/'fresh-emulator-spec.json').read_bytes()
  cls.watch=[cls.base/'fresh-emulator-spec.json',ROOT/'evidence/betasim-g3-life/runtime-budget20-terminal.json']
  for home in(ROOT/'.local/betaintegrated01/betasim-runtime-budget20',ROOT/'evidence/betasim-g3-life/runtime-budget20'):
   cls.watch.extend(p for p in home.rglob('*')if p.is_file())
  cls.before={str(p):(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mode,p.stat().st_ino)for p in cls.watch}
  cls.unused=[ROOT/'.local/betaintegrated01/betasim-runtime-profile21',ROOT/'evidence/betarc01/release-runtime-profile21',ROOT/'evidence/betasim-g3-life/runtime-profile21',ROOT/'evidence/betasim-g3-life/runtime-profile21-terminal.json',ROOT/'evidence/betarc01/m4301']
  assert not any(p.exists()or p.is_symlink()for p in cls.unused)
 @classmethod
 def tearDownClass(cls):
  assert cls.before=={str(p):(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mode,p.stat().st_ino)for p in cls.watch},'OLD20_BYTES_MODE_OR_IDENTITY_CHANGED'
  assert not any(p.exists()or p.is_symlink()for p in cls.unused),'PROFILE21_MUTATED_WHILE_UNFUNDED'
 def test_actual_assembler_and_runtime_screen_share_exact_central_contract(self):
  self.assertEqual(hashlib.sha256(Path(C.__file__).read_bytes()).hexdigest(),'29b3efe33a26ec66bddf8f4c02a86a3a998f8097a22c97efbf8b4ff39c1c645b')
  with no_mutations()as calls:
   derived=BUILD.derive_profile_spec();screened=E.profile_data_screen()
  self.assertEqual(calls,[]);self.assertEqual(derived,self.spec);self.assertEqual(screened['spec'],derived);self.assertFalse(screened['actorsAuthorized'])
  self.assertEqual(derived['prerequisites']['avdIndex']['sha256'],hashlib.sha256(G.expected_index(ROOT)).hexdigest());self.assertEqual(derived['AVDConfigSHA256'],hashlib.sha256(G.expected_config(ROOT)).hexdigest());self.assertEqual(derived['argv'],G.expected_argv(ROOT))
  old=json.loads(self.oldspec)
  for key,value in E.PROFILE_NATIVE_PINS.items():self.assertEqual(derived['prerequisites'][key]['sha256'],old['prerequisites'][key]['sha256']);self.assertEqual(derived['prerequisites'][key]['sha256'],value)
  # Positive original filesystem verifier only on the existing OLD20 profile,
  # with corrected in-memory DATA. No old spec overwrite or new21 qualification.
  oldgate=importlib.import_module('planning.betasimrc02.runtime-budget20.bootstrap.avd_gate');data=C.derive_spec(old,ROOT,oldgate)
  with no_mutations()as calls:proof=oldgate.verify_pre_guardian(ROOT,data)
  self.assertEqual(calls,[]);self.assertFalse(proof['admission']);self.assertFalse(proof['actorStarted'])
  tree=ast.parse(Path(BUILD.__file__).read_bytes());prepare=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='prepare');derive=[n for n in ast.walk(prepare)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='derive_profile_spec'];self.assertEqual(len(derive),1)
  discover=[n for n in ast.walk(prepare)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='discover'];self.assertTrue(all(n.lineno>derive[0].lineno for n in discover))
 def test_semantic_foreign_data_refuses_even_with_recomputed_content_hash(self):
  cases=[]
  stale=copy.deepcopy(self.spec);stale['prerequisites']['avdIndex']['sha256']=json.loads(self.oldspec)['prerequisites']['avdIndex']['sha256'];cases.append(stale)
  with no_mutations()as calls:
   with self.assertRaisesRegex(ValueError,'PROFILE_DERIVATION_INDEX_DIGEST'):E.profile_validate_data(stale,self.graph)
   self.assertEqual(calls,[])
  wrong=copy.deepcopy(self.spec);wrong['AVDConfigSHA256']='0'*64;cases.append(wrong)
  wrong=copy.deepcopy(self.spec);wrong['argv'][wrong['argv'].index('-port')+1]='5590';cases.append(wrong)
  wrong=copy.deepcopy(self.spec);wrong['ADB']='/x/../adb';wrong['prerequisites']['adb']['path']=wrong['ADB'];cases.append(wrong)
  for key in('emulator','systemImage','systemImageProperties','userdataSeed','adb'):
   wrong=copy.deepcopy(self.spec);wrong['prerequisites'][key]['sha256']='0'*64;cases.append(wrong)
  wrong=copy.deepcopy(self.spec);wrong['SDK']='/foreign/sdk';cases.append(wrong)
  wrong=copy.deepcopy(self.spec);wrong['prerequisites']['foreign']={'path':'/foreign','sha256':'a'*64};cases.append(wrong)
  for value in cases:
   with self.subTest(sha=hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()),no_mutations()as calls:
    with self.assertRaises(ValueError):E.profile_validate_data(value,self.graph)
    self.assertEqual(calls,[])
  for root in(Path('/unseen/plain-root'),Path('/unseen/nhóm thử nghiệm')):
   data=C.derive_spec(json.loads(self.oldspec),root,G);self.assertFalse(C.validate_spec(data,root,G)['actorsAuthorized']);self.assertEqual(data['prerequisites']['avdIndex']['sha256'],hashlib.sha256(G.expected_index(root)).hexdigest())
 def test_actual_provisioner_rejects_bad_held_data_before_any_mutation(self):
  # Explicit OS-read DATA corruption, not a source/input validation PASS.
  spec_path=AREA/'fresh-emulator-spec.json';bad=copy.deepcopy(self.spec);bad['prerequisites']['avdIndex']['sha256']='0'*64;raw=(json.dumps(bad,sort_keys=True,separators=(',',':'))+'\n').encode();original=Path.read_bytes
  def read(path):return raw if path==spec_path else original(path)
  phase=importlib.import_module(P+'history_phase');phase_calls=[]
  def authority_reached(*a,**kw):phase_calls.append(True);raise Boundary('AUTHORITY_REACHED_BEFORE_BAD_SPEC_REFUSAL')
  with patch.object(Path,'read_bytes',read),patch.object(phase,'require_consumed',side_effect=authority_reached),no_mutations()as calls:
   with self.assertRaisesRegex(ValueError,'ROOT_CLIENT_WRITER_SOURCE_DRIFT|PROFILE_HELD_SPEC'):E.profile_provision()
   self.assertEqual(calls,[])
  self.assertEqual(phase_calls,[])
  # Valid DATA screen really ran at the actual provisioner's first boundary;
  # the uncreated SOURCE_ONLY sentinel is then refused by genuine authority.
  with no_mutations()as calls:
   try:E.profile_provision()
   except (ValueError,FileNotFoundError)as error:
    tb=error.__traceback__;actual=[]
    while tb:
     if tb.tb_frame.f_code is E.profile_provision.__code__:actual.append(tb.tb_frame)
     tb=tb.tb_next
    self.assertTrue(actual);self.assertEqual(actual[0].f_locals['screened']['spec'],self.spec)
   else:self.fail('No packaged candidate/consumed authority, provisioning must refuse')
   self.assertEqual(calls,[])
 def test_foreign_helpers_gate_constants_and_cached_aliases_do_not_execute(self):
  points=[(C,'validate_spec'),(G,'expected_index'),(E,'expected_index'),(E,'expected_config'),(E,'verify_pre_guardian')]
  for module,name in points:
   with self.subTest(module=module.__name__,name=name):
    calls=[]
    def evil(*a,**kw):calls.append(True);raise AssertionError('FOREIGN_PROFILE_CALLBACK_EXECUTED')
    with patch.object(module,name,evil),no_mutations()as fs:
     with self.assertRaises(ValueError):E.profile_provision()
    self.assertEqual(calls,[]);self.assertEqual(fs,[])
  constants=tuple('hw.cpu.ncore = 99'if line.startswith('hw.cpu.ncore')else line for line in G.CONFIG_LINES)
  with patch.object(G,'CONFIG_LINES',constants),no_mutations()as calls:
   with self.assertRaises(ValueError):E.profile_provision()
  self.assertEqual(calls,[])
  for invoke in(BUILD.derive_profile_spec,E.profile_provision):
   calls=[]
   def evil_path(*a,**kw):calls.append(True);raise AssertionError('READER_STDLIB_CALLBACK_EXECUTED')
   with patch.object(R,'Path',evil_path),no_mutations()as fs:
    with self.assertRaises(ValueError):invoke()
   self.assertEqual(calls,[]);self.assertEqual(fs,[])
 def test_actual_budget_lower_bound_forbids_another_unfunded_attempt(self):
  actual=L.physical(L.ENVELOPE_ROOT);remaining=L.LIMIT-actual
  self.assertEqual(actual,1048576);self.assertEqual(remaining,131072);self.assertEqual(L.LIMIT,1152*1024)
  legal_raw_physical=4096+((131071+4095)//4096)*4096;self.assertEqual(legal_raw_physical,135168);self.assertGreater(legal_raw_physical,remaining)
  profile=S.scope_profile();self.assertEqual(profile['futurePhysicalBytes'],140*1024);self.assertFalse(S.initial_funding(actual)['admitted']);self.assertEqual(actual+profile['futurePhysicalBytes']-L.LIMIT,12288)

if __name__=='__main__':unittest.main()
