"""Canonical source orchestration; no actor or candidate qualification."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import ast,hashlib,importlib,json,os,runpy,sys,types,unittest
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parents[1]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
E=importlib.import_module('planning.betasimrc02.runtime-unified.entry')
class CanonicalEntry(unittest.TestCase):
 def test_one_owned_argv_uses_same_entry_and_original_flags(self):
  from aeris_runtime.integrated_release import roles
  selected=ROOT/'evidence/nativejournal17/candidates'/('a'*64)
  args=SimpleNamespace(candidate='a'*64,role='fresh-install');cap={'path':'held-auth','sha256':'b'*64}
  argv=E.supervisor_build_argv(args,roles()['fresh-install'],selected,cap)
  self.assertEqual(argv[:7],[sys.executable,'-I','-S','-B',str(HERE/'entry.py'),'--mode','owned'])
  self.assertIn('m3601',json.dumps(roles()['fresh-install']))
 def test_same_preflight_function_called_by_root_and_profile(self):
  with patch.object(E,'admission_assess',return_value={'diskWholeAdmitted':False,'artifactWholeAdmitted':False,'metadataSourceInventoryAdmitted':False})as model:
   self.assertFalse(E.owned_resource_admission('fresh-install')['metadataSourceInventoryAdmitted']);model.assert_called_once_with(role_name='fresh-install')
  tree=ast.parse((HERE/'entry.py').read_bytes());callers={n.name for n in tree.body if isinstance(n,ast.FunctionDef)and any(isinstance(x,ast.Call)and isinstance(x.func,ast.Name)and x.func.id=='admission_assess'for x in ast.walk(n))}
  self.assertTrue({'owned_resource_admission','profile_provision','supervisor_main'}<=callers)
 def test_no_old_active_wrapper_import_or_dispatch(self):
  forbidden=('g0qualify12','g3store10','g3boot08','g3pipeline09')
  for path in[HERE/'entry.py',HERE/'history.py',HERE/'history_phase.py',HERE/'administrative.py',HERE/'reader_contract.py',HERE/'fresh.py']:
   tree=ast.parse(path.read_bytes())
   for node in ast.walk(tree):
    if isinstance(node,ast.ImportFrom):self.assertFalse(any(x in(node.module or'')for x in forbidden),(path,node.module))
    if isinstance(node,ast.Call)and isinstance(node.func,ast.Attribute)and node.func.attr in('run_path','Popen'):
     self.assertFalse(any(x in ast.unparse(node)for x in forbidden),(path,ast.unparse(node)))
 def test_actual_main_globals_are_checked_instead_of_pristine_import_alias(self):
  phase=importlib.import_module('planning.betasimrc02.runtime-unified.history_phase')
  names=('history_phase.py','entry.py','history.py','lifecycle.py','administrative.py','reader_contract.py')
  graph={'pins':{str((HERE/n).relative_to(ROOT)):hashlib.sha256((HERE/n).read_bytes()).hexdigest()for n in names}}
  executing=types.ModuleType('unified_executing_fixture');executing.__file__=str(HERE/'entry.py');executing.__package__='planning.betasimrc02.runtime-unified'
  exec(compile((HERE/'entry.py').read_bytes(),str(HERE/'entry.py'),'exec'),executing.__dict__)
  with patch.dict(sys.modules,{'__main__':executing,'unified_executing_fixture':executing}):
   self.assertTrue(phase.support_contract(graph)['supported'])
   original=E.supervisor_RAW_CAPTURE_BYTES;executing.supervisor_RAW_CAPTURE_BYTES=1
   self.assertEqual(E.supervisor_RAW_CAPTURE_BYTES,original)
   with patch('subprocess.Popen',side_effect=AssertionError('no process'))as spawn:
    self.assertFalse(phase.support_contract(graph)['supported']);spawn.assert_not_called()
 def test_clean_history_branch_occurs_before_any_selected_runtime_import(self):
  original=runpy.run_path;seen=[];mods={k:v for k,v in tuple(sys.modules.items())if k=='aeris_runtime'or k.startswith('aeris_runtime.')}
  for key in mods:del sys.modules[key]
  sha=hashlib.sha256((HERE/'history.py').read_bytes()).hexdigest()
  def read_only_child():
   seen.append(not any(k=='aeris_runtime'or k.startswith('aeris_runtime.')for k in sys.modules));return{'status':'FIXTURE_BODY_NOT_HISTORY_QUALIFICATION'}
  def fixture(path,*a,**kw):
   self.assertEqual(Path(path),HERE/'history.py');return{'child':read_only_child}
  try:
   with patch.object(sys,'argv',[str(HERE/'entry.py'),'--mode','history-readonly','--history-source-sha',sha]),patch('runpy.run_path',side_effect=fixture),patch('builtins.print')as emitted:
    with self.assertRaises(SystemExit)as result:original(str(HERE/'entry.py'),run_name='__main__')
    self.assertEqual(result.exception.code,0)
   self.assertEqual(seen,[True]);emitted.assert_called_once_with('{"status":"FIXTURE_BODY_NOT_HISTORY_QUALIFICATION"}')
  finally:sys.modules.update(mods)
if __name__=='__main__':unittest.main()
