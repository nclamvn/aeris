"""Actual six driver sources and real C0 argv; no admission/source PASS stubs.
OS mutations/spawns are sentinels. A prerequisite refusal is NOT SDK acceptance.
The extra two helper pins form a mock-source graph, not a new signed candidate.
"""
from pathlib import Path
from types import SimpleNamespace
from contextlib import contextmanager,ExitStack
from unittest.mock import patch
import builtins,hashlib,importlib,io,json,os,runpy,shutil,signal,socket,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;AREA=HERE.parent;ROOT=AREA.parents[2]
C0='caa3cf46a8cb6cc7f4169269c6d003e0979288c61632d69acc8675631e61d000';CANDIDATE=ROOT/'evidence/nativejournal17/candidates'/C0
sys.path[:0]=[str(CANDIDATE/'source'),str(ROOT)];os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
from aeris_runtime.candidate import load
from aeris_runtime.integrated_release import config,roles
from aeris_runtime.product_inputs import discover
L=importlib.import_module('planning.betasimrc02.driver-loader15.driver_loader');E=importlib.import_module('planning.betasimrc02.driver-loader15.entry_delta')
R=importlib.import_module('planning.betasimrc02.runtime-boundary14.reader_contract')
class Boundary(BaseException):pass
@contextmanager
def os_fence():
 """Block every real write/process/network boundary, never a source gate."""
 with ExitStack()as stack:
  opened=os.open
  def open_readonly(path,flags,*args,**kw):
   if flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):raise Boundary('OS_WRITE_BOUNDARY:'+str(path))
   return opened(path,flags,*args,**kw)
  stack.enter_context(patch.object(os,'open',side_effect=open_readonly))
  # Path.open delegates to io.open, not os.open's Python attribute.
  # Block writable Python/C file opens as well as descriptor creation.
  def readonly_python_open(original):
   def guarded(file,mode='r',*args,**kwargs):
    if type(mode)is not str or any(flag in mode for flag in'wax+'):
     raise Boundary('OS_PYTHON_WRITE_BOUNDARY:'+str(file))
    return original(file,mode,*args,**kwargs)
   return guarded
  stack.enter_context(patch.object(builtins,'open',side_effect=readonly_python_open(builtins.open)))
  stack.enter_context(patch.object(io,'open',side_effect=readonly_python_open(io.open)))
  for name in('connect','connect_ex','bind','listen','send','sendall','sendto'):
   stack.enter_context(patch.object(socket.socket,name,side_effect=lambda*a,_n=name,**k:(_ for _ in()).throw(Boundary('OS_SOCKET_'+_n.upper()+'_BOUNDARY'))))
  stack.enter_context(patch.object(socket,'create_connection',side_effect=lambda*a,**k:(_ for _ in()).throw(Boundary('OS_SOCKET_CONNECTION_BOUNDARY'))))
  for name in('mkdir','makedirs','unlink','remove','rename','replace','link','symlink','chmod','truncate'):
   stack.enter_context(patch.object(os,name,side_effect=lambda *a,_n=name,**k:(_ for _ in()).throw(Boundary('OS_'+_n.upper()+'_BOUNDARY'))))
  stack.enter_context(patch.object(subprocess,'Popen',side_effect=lambda *a,**k:(_ for _ in()).throw(Boundary('OS_PROCESS_BOUNDARY'))))
  yield
class ActualDrivers(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.manifest=load(CANDIDATE,C0);spec=ROOT/config()['profileSpec'];raw=spec.read_bytes();R.rehearse(SimpleNamespace(repo=ROOT,manifest=cls.manifest,spec_path=spec,specSHA256=hashlib.sha256(raw).hexdigest(),spec=json.loads(raw)))
  cls.graph=discover(cls.manifest['productInputClosure']['entrypoints'],cls.manifest['productInputClosure']['readInputs']+[str((AREA/n).relative_to(ROOT))for n in('driver_loader.py','entry_delta.py')]);cls.results={}
 def argv(self,role):
  planned=roles()[role];kind=planned['driver'];driver={'forensic':ROOT/'planning/betasimrc02/runtime-boundary14/fresh.py','sdk':ROOT/'planning/betaandroid02/runtime/sdk.py','native':ROOT/'planning/betaandroid02/runtime/native.py','maintenance':ROOT/'planning/betasimrc02/runtime/archive.py','owner':ROOT/'planning/betasimrc02/g3live/owner.py','observe':ROOT/'planning/betasimrc02/g3live/reboot_owner.py'}[kind]
  argv=[str(driver),'--candidate',str(CANDIDATE),'--candidate-sha',C0,'--spec',str(ROOT/config()['profileSpec'])]
  cap=ROOT/'evidence/betarc01/reports/boundary14-fresh-install-authorization01.json';capsha=hashlib.sha256(cap.read_bytes()).hexdigest();node=shutil.which('node')
  # Authentic retained source anchor DATA; wrong-cohort/prerequisite rejection
  # is reported, never fabricated as a current completed genesis.
  anchor=ROOT/'evidence/betarc01/m3301/reports/fresh-result.json';anchor_sha=hashlib.sha256(anchor.read_bytes()).hexdigest()
  if kind in('forensic','sdk'):argv+=['--execute-authorization',str(cap),'--execute-authorization-sha',capsha]
  if kind=='sdk':argv+=['--role',role]
  if kind in('native','maintenance','owner'):argv+=['--node',node,'--run',planned['run'],'--slot'if kind=='native'else'--campaign-slot',planned['slot']]
  if kind in('maintenance','owner','observe'):argv+=['--storage-anchor',str(anchor),'--storage-anchor-sha',anchor_sha]
  if kind in('owner','observe'):
   # Image is not reached or qualified: current source/prerequisite failures
   # must occur first. A real selector will be supplied before any real actor.
   argv+=['--image','SOURCE_ONLY_NOT_IMAGE_QUALIFICATION']
  if kind=='owner':argv+=['--seconds',str(planned['seconds']),'--remaining-generations',str(planned['remainingGenerations']),'--scenario',str(ROOT/'planning/betasimrc02/g3live/scenario.py')]
  if kind=='observe':argv+=['--old-fault',str(anchor),'--old-fault-sha',anchor_sha]
  return argv
 def test_original_fresh_path_reproduces_relative_import_failure(self):
  argv=self.argv('fresh-install');saved=sys.argv;path=list(sys.path);env=dict(os.environ)
  try:
   sys.argv=argv
   with os_fence(),self.assertRaisesRegex(ImportError,'attempted relative import'):runpy.run_path(argv[0],run_name='__main__')
  finally:
   sys.argv=saved;sys.path[:]=path
   for k in tuple(os.environ):
    if k not in env:os.environ.pop(k,None)
   os.environ.update(env)
 def test_actual_six_through_selected_dispatch_preserve_invocation(self):
  for role in('fresh-install','sdk-first','native-gate','unused-maintenance','polygon','ap-observation'):
   with self.subTest(role=role):
    argv=self.argv(role);oldargv=sys.argv;contents=list(oldargv);oldpath=sys.path;path=list(oldpath);main=sys.modules['__main__'];env=dict(os.environ);handlers={sig:signal.getsignal(sig)for sig in(signal.SIGTERM,signal.SIGINT)}
    try:
     with os_fence():E.dispatch(role,argv,self.graph)
    except (Boundary,ValueError,SystemExit)as error:
     tb=error.__traceback__;frames=[]
     while tb is not None:
      if Path(tb.tb_frame.f_code.co_filename).absolute()==Path(argv[0]).absolute():frames.append(tb.tb_frame)
      tb=tb.tb_next
     self.assertTrue(frames,('Refusal before actual main is not driver coverage',role,str(error)))
     self.assertFalse(str(error).startswith(('DRIVER_LOADER_','DRIVER_ENTRY_')))
     package=frames[0].f_globals['__package__'];self.assertTrue(package)
     self.assertEqual(frames[0].f_globals['__name__'],'__main__');self.assertEqual(Path(frames[0].f_globals['__file__']),Path(argv[0]));self.assertEqual(Path(frames[0].f_globals['__spec__'].origin),Path(argv[0]))
     self.results[role]={'type':type(error).__name__,'reason':str(error)[:200],'actualMainReached':True,'package':package,'qualification':'OS_SEAM_OR_GENUINE_PREREQUISITE_REFUSAL_NOT_ACCEPTANCE'}
    else:self.fail('Actual driver unexpectedly completed without its original actor gates')
    self.assertIs(sys.argv,oldargv);self.assertEqual(sys.argv,contents);self.assertIs(sys.path,oldpath);self.assertEqual(sys.path,path);self.assertIs(sys.modules['__main__'],main);self.assertEqual(dict(os.environ),env);self.assertEqual({s:signal.getsignal(s)for s in handlers},handlers)
  self.assertEqual(len(self.results),6)
if __name__=='__main__':unittest.main()
