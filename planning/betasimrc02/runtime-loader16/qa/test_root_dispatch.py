"""Actual assembled Root dispatch, real retained C0 prerequisites, no actors.

The proposed graph adds current held helper bytes to the genuine retained C0
reader graph. It does not qualify a new candidate. Python/stdlib/host are the
trusted boundary; mutations below model loaded application callbacks only.
"""
from pathlib import Path
from unittest.mock import patch
import ast,copy,hashlib,importlib,io,json,os,signal,subprocess,sys,tempfile,types,unittest
HERE=Path(__file__).resolve().parent;AREA=HERE.parent;ROOT=AREA.parents[2]
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
F=importlib.import_module('planning.betasimrc02.driver-loader15.qa.test_actual_drivers')
E=importlib.import_module('planning.betasimrc02.runtime-loader16.entry')
D=importlib.import_module('planning.betasimrc02.runtime-loader16.entry_delta')
L=importlib.import_module('planning.betasimrc02.runtime-loader16.driver_loader')
R=importlib.import_module('planning.betasimrc02.runtime-loader16.reader_contract')
def frames(error,path):
 out=[];tb=error.__traceback__
 while tb:
  if Path(tb.tb_frame.f_code.co_filename).absolute()==Path(path).absolute():out.append(tb.tb_frame)
  tb=tb.tb_next
 return out
class ActualRootQA(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  F.ActualDrivers.setUpClass()
  paths=['entry.py','entry_delta.py','driver_loader.py','reader_contract.py']
  cls.graph=F.discover(F.ActualDrivers.manifest['productInputClosure']['entrypoints'],F.ActualDrivers.manifest['productInputClosure']['readInputs']+[str((AREA/name).relative_to(ROOT))for name in paths])
  cls.reasons={}
 def argv(self,role):return F.ActualDrivers().argv(role)
 def test_assembled_root_dispatches_all_six_actual_mains(self):
  self.assertEqual(Path(E.owned_driver_dispatch.__code__.co_filename),AREA/'entry.py');self.assertIs(E.owned_driver_dispatch.__globals__,vars(E))
  for role in('fresh-install','sdk-first','native-gate','unused-maintenance','polygon','ap-observation'):
   with self.subTest(role=role):
    argv=self.argv(role);resolved=L.resolve_driver(role,self.graph);root=sys.modules['__main__'];oldargv=sys.argv;args=list(oldargv);oldpath=sys.path;paths=list(oldpath);environment=dict(os.environ);handlers={s:signal.getsignal(s)for s in(signal.SIGTERM,signal.SIGINT)}
    with F.os_fence():
     try:E.owned_driver_dispatch(role,argv,self.graph)
     except (F.Boundary,ValueError,SystemExit)as error:
      self.assertFalse(str(error).startswith(('DRIVER_LOADER_','DRIVER_ENTRY_','UNIFIED_')))
      actual=frames(error,argv[0]);self.assertTrue(actual,(role,type(error).__name__,str(error)))
      self.assertTrue(frames(error,AREA/'entry.py'))
      expected={'native-gate':'INTEGRATED_RELEASE_ACTUAL_INSTALL_ORIGINALS_REQUIRED','polygon':'H13_PLAN_ACTUAL_EXECUTION_NOT_AUTHORIZED_CODE_MOCK_ONLY'}
      if role in expected:self.assertEqual(str(error),expected[role])
      else:self.assertTrue(any(f.f_code.co_name=='main'for f in actual))
      for f in actual:
       self.assertEqual(f.f_globals['__name__'],'__main__');self.assertEqual(f.f_globals['__package__'],resolved['package']);self.assertEqual(f.f_globals['__spec__'].name,resolved['module']);self.assertEqual(Path(f.f_globals['__file__']),resolved['path'])
      self.reasons[role]={'reason':str(error)[:160],'actualDriverEntryReached':True,'namedMainBodyReached':any(f.f_code.co_name=='main'for f in actual),'disposition':'GENUINE_PREREQUISITE_OR_OS_REFUSAL_NOT_QUALIFICATION'}
     else:self.fail('Unexpected actor-inert driver completion')
    self.assertIs(sys.modules['__main__'],root);self.assertIs(sys.argv,oldargv);self.assertEqual(sys.argv,args);self.assertIs(sys.path,oldpath);self.assertEqual(sys.path,paths);self.assertEqual(dict(os.environ),environment);self.assertEqual({s:signal.getsignal(s)for s in handlers},handlers)
 def test_reader_bootstrap_rejects_foreign_need_and_stdlib_before_callback(self):
  for original in(R,F.R):
   for attack in('need','ast'):
    with self.subTest(reader=original.__name__,attack=attack):
     fake=types.ModuleType(original.__name__);fake.__dict__.update(vars(original));calls=[]
     for name in('_verify_loaded','_authored_functions','_code_map','need'):
      function=vars(original)[name];fake.__dict__[name]=types.FunctionType(function.__code__,vars(fake),function.__name__,function.__defaults__,function.__closure__)
     def evil(*a,**k):calls.append(True);raise AssertionError('FOREIGN_READER_CALLBACK')
     if attack=='need':fake.need=evil
     else:fake.ast=types.SimpleNamespace(parse=evil)
     with patch.dict(sys.modules,{original.__name__:fake}),F.os_fence():
      with self.assertRaises(ValueError):E.owned_driver_dispatch('sdk-first',self.argv('sdk-first'),self.graph)
     self.assertEqual(calls,[])
 def test_actual_bridge_and_loader_foreign_callbacks_are_not_executed(self):
  for original,callback in((D,'dispatch'),(L,'execute_driver')):
   with self.subTest(module=original.__name__):
    calls=[]
    def evil(*a,**k):calls.append(True);raise AssertionError('FOREIGN_BRIDGE_CALLBACK')
    with patch.object(original,callback,evil),F.os_fence():
     with self.assertRaises(ValueError):E.owned_driver_dispatch('sdk-first',self.argv('sdk-first'),self.graph)
    self.assertEqual(calls,[])
 def test_actual_driver_os_fault_restores_invocation_and_original_primary(self):
  argv=self.argv('fresh-install');primary=KeyboardInterrupt('QA_ACTUAL_ROOT_DRIVER_OS_READ');opened=io.open;seen=[];root=sys.modules['__main__'];oldargv=sys.argv;args=list(oldargv);oldpath=sys.path;paths=list(oldpath);environment=dict(os.environ);handler=signal.getsignal(signal.SIGTERM)
  def read(path,*a,**kw):
   if Path(path).absolute()==F.CANDIDATE/'candidate.json':
    f=sys._getframe().f_back
    while f and Path(f.f_code.co_filename).absolute()!=Path(argv[0]):f=f.f_back
    if f:
     seen.append(f.f_globals['__package__']);sys.argv=['FOREIGN'];sys.path.append('FOREIGN');os.environ['QA_LOADER_MUTATION']='FOREIGN';sys.modules['__main__']=types.ModuleType('foreign');signal.signal(signal.SIGTERM,signal.SIG_IGN);raise primary
   return opened(path,*a,**kw)
  with F.os_fence(),patch.object(io,'open',side_effect=read):
   with self.assertRaises(KeyboardInterrupt)as caught:E.owned_driver_dispatch('fresh-install',argv,self.graph)
  self.assertIs(caught.exception,primary);self.assertTrue(seen);self.assertIs(sys.modules['__main__'],root);self.assertIs(sys.argv,oldargv);self.assertEqual(sys.argv,args);self.assertIs(sys.path,oldpath);self.assertEqual(sys.path,paths);self.assertEqual(dict(os.environ),environment);self.assertEqual(signal.getsignal(signal.SIGTERM),handler)
 def test_actual_owned_callsite_and_real_controller_are_wired(self):
  tree=ast.parse((AREA/'entry.py').read_bytes());owned=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='owned__main');calls=[n for n in ast.walk(owned)if isinstance(n,ast.Call)]
  target=[n for n in calls if isinstance(n.func,ast.Name)and n.func.id=='owned_driver_dispatch'];self.assertEqual(len(target),1)
  self.assertFalse(any(isinstance(n.func,ast.Attribute)and n.func.attr=='run_path'for n in calls));self.assertEqual(D.controller_source(),AREA/'entry.py')
  from types import SimpleNamespace
  inputs=importlib.import_module('aeris_runtime.product_inputs')
  with tempfile.TemporaryDirectory(prefix='root-controller-',dir=HERE)as name:
   contract=Path(name)/'proposed-inputs.json';contract.write_text(json.dumps(self.graph))
   with patch.object(inputs,'CONTRACT',contract),patch.dict(sys.modules,{'aeris_runtime.release_plan_h13':self.selected_scope()}):
    argv=D.supervisor_build_argv(SimpleNamespace(role='fresh-install',candidate=F.C0),F.roles()['fresh-install'],F.CANDIDATE,{'path':'SOURCE_ONLY_UNUSED_CAP','sha256':'a'*64})
  self.assertEqual(argv[4],str(AREA/'entry.py'));self.assertEqual(argv[1:4],['-I','-S','-B']);self.assertNotIn(str(AREA/'entry_delta.py'),argv)
 @staticmethod
 def selected_scope():
  # Load the genuine selected scope implementation, not a guard PASS stub.
  name='aeris_runtime._qa_loader16_scope';path=AREA/'runtime/source/aeris_runtime/release_plan_h13.py';spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
 def test_actual_public_main_unfunded_scope_never_publishes(self):
  # Isolated canonical selected package: no mixed-package qualification claim.
  code=r'''import contextlib,importlib,io,json,sys
from unittest.mock import patch
from pathlib import Path
root=Path.cwd();sys.path[:0]=[str(root/'planning/betasimrc02/runtime-loader16/runtime/source'),str(root)]
E=importlib.import_module('planning.betasimrc02.runtime-loader16.entry')
R=importlib.import_module('aeris_runtime.release_plan_h13');hits=[]
def boundary(*a,**k):hits.append(True);raise AssertionError('PUBLICATION_BEFORE_FUNDED_SCOPE')
for tail in(('--role','native-gate'),('--role','fresh-install','--through','corridor')):
 sys.argv=[str(Path(E.__file__)),'--mode','supervise',*tail]
 with patch.object(E.A,'open_journal',side_effect=boundary),patch.object(E.A,'final_failure_once',side_effect=boundary),contextlib.redirect_stdout(io.StringIO())as out:
  result=E.main()
 assert result==2,(result,out.getvalue());assert json.loads(out.getvalue())['publicationAttempted']is False
sys.argv=[str(Path(E.__file__)),'--role','native-gate','--candidate','a'*64,'--candidate-sha','a'*64]
C=importlib.import_module('aeris_runtime.candidate')
with patch.object(C,'load',side_effect=boundary):
 try:E.owned__main()
 except R.UnfundedExecutionRole:pass
 else:raise AssertionError('UNFUNDED_OWNED_NOT_REJECTED')
assert not hits;print('selected actual main scope refusal: no publication or candidate acquisition')
'''
  result=subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
  self.assertEqual(result.returncode,0,result.stderr.decode());self.assertIn(b'no publication',result.stdout)
if __name__=='__main__':unittest.main()
