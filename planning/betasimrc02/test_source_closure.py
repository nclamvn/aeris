"""Pure local import closure: no pin mutation, process, profile or candidate."""
from pathlib import Path
import copy,hashlib,json,os,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[2]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(ROOT/'planning/betaandroid01/runtime/source'),str(ROOT)]
from planning.betasimrc02.prepare import product_graph,python_source_inputs,require_python_graph,STAGE

class PythonClosure(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.graph=product_graph(json.loads((STAGE/'assets/product-input-closure.json').read_bytes()))
  cls.seeds=['planning/betasimrc02/runtime/archive.py','planning/betasimrc02/archive_receiver.py',
   'planning/betasimrc02/archive_index.py']
 def test_actual_executor_and_recursive_cold_helpers_held(self):
  required={'planning/betasimrc02/archive.py','planning/betasimrc02/archive_index.py',
   'planning/betasimrc02/archive_receiver.py','planning/betarc01/archive_h6/maintenance_rc01.py',
   'planning/betarc01/archive/receiver_rc01.py','planning/betarc01/archive/closed_sources.py',
   'planning/betarc01/archive/common_rc01.py','planning/betarc01/tar_profile_h7/reader.py',
   'planning/nativejournal17/receiver17.py'}
  for name in required:
   self.assertIn(name,self.graph['readInputs']);self.assertEqual(self.graph['pins'][name],hashlib.sha256((ROOT/name).read_bytes()).hexdigest())
  self.assertLessEqual(len(self.graph['readInputs']),512)
  self.assertFalse(any(n.startswith('evidence/betarc01/')for n in self.graph['readInputs']))
 def test_omitted_archive_helper_refused(self):
  g=copy.deepcopy(self.graph);name='planning/betasimrc02/archive.py';g['readInputs'].remove(name);g['pins'].pop(name)
  with self.assertRaisesRegex(ValueError,'UNHELD_EXECUTABLE_PYTHON'):require_python_graph(g,self.seeds)
 def test_changed_helper_digest_refused(self):
  g=copy.deepcopy(self.graph);g['pins']['planning/betasimrc02/archive_index.py']='0'*64
  with self.assertRaisesRegex(ValueError,'UNHELD_EXECUTABLE_PYTHON'):require_python_graph(g,self.seeds)
 def test_walk_absolute_relative_and_namespace_without_execution(self):
  with tempfile.TemporaryDirectory(prefix='codex-tmp-sourceclosure-20261107-',dir=ROOT/'evidence/betasimrc02')as temp:
   r=Path(temp);p=r/'planning/example';p.mkdir(parents=True)
   (p/'main.py').write_text('from . import helper\nfrom planning.example.sub.module import function\nraise RuntimeError("must not execute")\n')
   (p/'helper.py').write_text('from .sub import module\n')
   (p/'sub').mkdir();(p/'sub/module.py').write_text('def function():pass\n')
   actual=python_source_inputs(['planning/example/main.py'],repo=r)
   self.assertEqual(actual,['planning/example/helper.py','planning/example/main.py','planning/example/sub/module.py'])
 def test_missing_static_local_module_is_failure(self):
  with tempfile.TemporaryDirectory(prefix='codex-tmp-sourceclosure-20261107-',dir=ROOT/'evidence/betasimrc02')as temp:
   r=Path(temp);p=r/'planning/example';p.mkdir(parents=True);(p/'main.py').write_text('from planning.example.missing import x\n')
   with self.assertRaisesRegex(ValueError,'IMPORT_MISSING'):python_source_inputs(['planning/example/main.py'],repo=r)
 def test_symlinked_local_dependency_refused(self):
  with tempfile.TemporaryDirectory(prefix='codex-tmp-sourceclosure-20261107-',dir=ROOT/'evidence/betasimrc02')as temp:
   r=Path(temp);p=r/'planning/example';p.mkdir(parents=True)
   (p/'main.py').write_text('from .helper import f\n');(p/'target.py').write_text('def f():pass\n');(p/'helper.py').symlink_to(p/'target.py')
   with self.assertRaisesRegex(ValueError,'SOURCE_SHAPE'):python_source_inputs(['planning/example/main.py'],repo=r)

if __name__=='__main__':unittest.main()
