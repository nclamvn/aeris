"""Independent real-driver/provenance/cleanup attacks. No source PASS stubs.
The existing immutable C0 and genuine prerequisites are used. A refused real
main is never reported as SDK/Android qualification. Negative pyc data live only
under the owned temporary cache prefix; protected sources/caches are untouched.
"""
from pathlib import Path
import copy,hashlib,importlib,importlib.util,io,os,signal,socket,sys,tempfile,types,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;AREA=HERE.parent;ROOT=AREA.parents[2]
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
F=importlib.import_module('planning.betasimrc02.driver-loader15.qa.test_actual_drivers');L=F.L;E=F.E

def driver_frames(error,path):
 result=[];tb=error.__traceback__
 while tb is not None:
  if Path(tb.tb_frame.f_code.co_filename).absolute()==Path(path).absolute():result.append(tb.tb_frame)
  tb=tb.tb_next
 return result
class LoaderIndependentQA(unittest.TestCase):
 @classmethod
 def setUpClass(cls):F.ActualDrivers.setUpClass();cls.graph=F.ActualDrivers.graph
 def argv(self,role):return F.ActualDrivers().argv(role)
 def invoke_refused(self,role,argv=None):
  argv=self.argv(role)if argv is None else argv
  with F.os_fence():
   try:E.dispatch(role,argv,self.graph)
   except BaseException as error:return error
  self.fail('Actor-inert actual driver unexpectedly completed')
 def test_all_six_real_mains_have_correct_context_and_preserve_actual_root(self):
  root=sys.modules['__main__']
  for role in('fresh-install','sdk-first','native-gate','unused-maintenance','polygon','ap-observation'):
   with self.subTest(role=role):
    argv=self.argv(role);resolved=L.resolve_driver(role,self.graph);error=self.invoke_refused(role,argv);self.assertIsInstance(error,(F.Boundary,ValueError,SystemExit));self.assertFalse(str(error).startswith(('DRIVER_LOADER_','DRIVER_ENTRY_')));frames=driver_frames(error,argv[0]);self.assertTrue(frames,('Refusal before real driver is NOT execution coverage',role,type(error).__name__,str(error)));self.assertNotIsInstance(error,ImportError)
    for frame in frames:
     self.assertEqual(frame.f_globals['__name__'],'__main__');self.assertEqual(frame.f_globals['__package__'],resolved['package']);self.assertEqual(frame.f_globals['__file__'],str(resolved['path']));self.assertEqual(frame.f_globals['__spec__'].name,resolved['module']);self.assertEqual(Path(frame.f_globals['__spec__'].origin),resolved['path'])
    self.assertIs(sys.modules['__main__'],root)
 def test_spoofed_loader_and_relative_reader_cannot_run_foreign_callbacks(self):
  role='sdk-first';argv=self.argv(role)
  for name,path in((L.__name__,Path(L.__file__)),(F.R.__name__,Path(F.R.__file__))):
   with self.subTest(module=name):
    calls=[];foreign=types.ModuleType(name);foreign.__file__=str(path)
    def evil(*a,**k):calls.append(True);raise AssertionError('FOREIGN_CALLBACK_EXECUTED')
    foreign.execute_driver=evil;foreign._verify_loaded=evil
    with patch.dict(sys.modules,{name:foreign}),F.os_fence():
     with self.assertRaises((ValueError,TypeError)):E.dispatch(role,argv,self.graph)
    self.assertEqual(calls,[])
 def test_namespace_duplicates_allowed_but_foreign_parent_target_or_alias_refused(self):
  role='sdk-first';resolved=L.resolve_driver(role,self.graph);name=resolved['module'];parent_name=resolved['package'];parent=importlib.import_module(parent_name);expected=ROOT.joinpath(*parent_name.split('.'))
  with patch.object(parent,'__path__',[str(expected),str(expected)]):self.assertEqual(L.resolve_driver(role,self.graph)['path'],resolved['path'])
  with tempfile.TemporaryDirectory(prefix='loader-negative-',dir=HERE)as temp:
   with patch.object(parent,'__path__',[temp]),F.os_fence():
    with self.assertRaisesRegex(ValueError,'FOREIGN_NAMESPACE_PATH'):E.dispatch(role,self.argv(role),self.graph)
   target=types.ModuleType(name);target.__file__=str(resolved['path'])
   with patch.dict(sys.modules,{name:target}),F.os_fence():
    with self.assertRaisesRegex(ValueError,'PRELOADED_TARGET'):E.dispatch(role,self.argv(role),self.graph)
   root=Path(temp);p=root/'real.py';p.write_bytes(resolved['source']);link=root/'alias.py';link.symlink_to(p);graph={'pins':{'alias.py':hashlib.sha256(p.read_bytes()).hexdigest()}}
   with self.assertRaisesRegex(ValueError,'HELD_REGULAR_PATH'):L.original(link,graph,root)
 def test_wrong_source_role_and_duplicate_or_foreign_argv_refuse_before_real_driver(self):
  role='sdk-first';base=self.argv(role);cases=[]
  wrong=copy.deepcopy(self.graph);relative=str(Path(base[0]).relative_to(ROOT));wrong['pins'][relative]='0'*64;cases.append((role,base,wrong))
  cases.append(('not-a-declared-role',base,self.graph));cases.append((role,base+['--spec',base[base.index('--spec')+1]],self.graph))
  changed=list(base);changed[changed.index('--role')+1]='sdk-second';cases.append((role,changed,self.graph))
  changed=list(base);changed[changed.index('--spec')+1]=str(ROOT/'foreign-spec.json');cases.append((role,changed,self.graph))
  for declared,argv,graph in cases:
   with self.subTest(role=declared,argv=argv):
    with F.os_fence():
     with self.assertRaises(ValueError)as caught:E.dispatch(declared,argv,graph)
    self.assertFalse(driver_frames(caught.exception,base[0]))
 def test_actual_driver_source_ignores_timestamp_valid_stale_pyc(self):
  import importlib._bootstrap_external as bytecode
  argv=self.argv('fresh-install');path=Path(argv[0]);stat=path.stat();before=hashlib.sha256(path.read_bytes()).hexdigest()
  with tempfile.TemporaryDirectory(prefix='loader-cache-',dir=HERE)as temp,patch.object(sys,'pycache_prefix',temp):
   stale=compile("raise RuntimeError('QA_STALE_BYTECODE_WAS_EXECUTED')\n",str(path),'exec');cache=Path(importlib.util.cache_from_source(str(path)));cache.parent.mkdir(parents=True,exist_ok=True);cache.write_bytes(bytecode._code_to_timestamp_pyc(stale,int(stat.st_mtime),stat.st_size))
   error=self.invoke_refused('fresh-install',argv);self.assertNotIn('QA_STALE_BYTECODE_WAS_EXECUTED',str(error));frames=driver_frames(error,path);self.assertTrue(frames);self.assertTrue(any(frame.f_code.co_name=='main'for frame in frames))
  self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),before)
 def test_actual_main_os_fault_restores_mutated_state_and_original_exception(self):
  argv=self.argv('fresh-install');path=Path(argv[0]);opened=io.open;primary=KeyboardInterrupt('QA_REAL_DRIVER_OS_READ');root=sys.modules['__main__'];saved=sys.argv;contents=list(saved);oldpath=sys.path;paths=list(oldpath);env=dict(os.environ);handler=signal.getsignal(signal.SIGTERM);seen=[]
  def read(file,*args,**kwargs):
   if Path(file).absolute()==F.CANDIDATE/'candidate.json':
    frame=sys._getframe().f_back
    while frame is not None and Path(frame.f_code.co_filename).absolute()!=path:frame=frame.f_back
    if frame is not None:
     seen.append({'package':frame.f_globals['__package__'],'main':sys.modules['__main__']});sys.argv=['QA_MUTATED_ARGV'];sys.path.append('QA_MUTATED_PATH');os.environ['AERIS_QA_DRIVER_MUTATION']='must disappear';sys.modules['__main__']=types.ModuleType('foreign_main');signal.signal(signal.SIGTERM,signal.SIG_IGN);raise primary
   return opened(file,*args,**kwargs)
  with F.os_fence(),patch.object(io,'open',side_effect=read):
   with self.assertRaises(KeyboardInterrupt)as caught:E.dispatch('fresh-install',argv,self.graph)
  self.assertIs(caught.exception,primary);self.assertTrue(seen);self.assertIs(seen[0]['main'],root);self.assertEqual(seen[0]['package'],'planning.betasimrc02.runtime-boundary14');self.assertIs(sys.argv,saved);self.assertEqual(sys.argv,contents);self.assertIs(sys.path,oldpath);self.assertEqual(sys.path,paths);self.assertIs(sys.modules['__main__'],root);self.assertEqual(dict(os.environ),env);self.assertEqual(signal.getsignal(signal.SIGTERM),handler)
 def test_fence_blocks_path_python_file_and_network_writes_but_allows_reads(self):
  with tempfile.TemporaryDirectory(prefix='loader-fence-',dir=HERE)as temp:
   root=Path(temp);p=root/'original.txt';p.write_bytes(b'original');new=root/'must-not-exist'
   with F.os_fence():
    self.assertEqual(p.read_bytes(),b'original')
    for callback in(lambda:open(new,'w'),lambda:io.open(new,'ab'),lambda:new.open('w'),lambda:socket.create_connection(('127.0.0.1',9))):
     with self.assertRaises(F.Boundary):callback()
    with socket.socket()as sock:
     for callback in(lambda:sock.connect(('127.0.0.1',9)),lambda:sock.bind(('127.0.0.1',0))):
      with self.assertRaises(F.Boundary):callback()
   self.assertEqual(p.read_bytes(),b'original');self.assertFalse(new.exists())
if __name__=='__main__':unittest.main()
