"""Funded preparation and actual driver OS-read interruption, no actors."""
from pathlib import Path
from unittest.mock import patch
import importlib,io,os,signal,sys,unittest
D=importlib.import_module('planning.betasimrc02.driver-loader15.qa.test_actual_drivers')
E=importlib.import_module('planning.betasimrc02.driver-loader15.entry_delta')
class EntryContract(unittest.TestCase):
 @classmethod
 def setUpClass(cls):D.ActualDrivers.setUpClass()
 def test_default_tranche_and_direct_unfunded_scope_refuse(self):
  for role in('fresh-install','sdk-first','sdk-second'):self.assertEqual(E.before_supervisor(role),'sdk-second');self.assertEqual(E.before_owned(role),role)
  for role in('native-gate','unused-maintenance','polygon','ap-observation'):
   with self.assertRaisesRegex(ValueError,'NOT_FUNDED'):E.before_supervisor(role)
   with self.assertRaisesRegex(ValueError,'NOT_FUNDED'):E.require_execution_scope(role,D.C0,'UNUSED','UNUSED')
  with self.assertRaisesRegex(ValueError,'NOT_FUNDED'):E.before_supervisor('fresh-install','corridor')
  with self.assertRaisesRegex(ValueError,'THROUGH_BEFORE'):E.before_supervisor('sdk-second','fresh-install')
 def test_actual_fresh_os_read_baseexception_preserves_original_and_context(self):
  instance=D.ActualDrivers();argv=instance.argv('fresh-install');original=io.open;primary=KeyboardInterrupt('QA_ACTUAL_CANDIDATE_READ_OS_BOUNDARY');main=sys.modules['__main__'];saved=sys.argv;contents=list(saved);path=sys.path;paths=list(path);environment=dict(os.environ);hits=[]
  def opened(file,*args,**kwargs):
   if Path(file).absolute()==D.CANDIDATE/'candidate.json':hits.append(str(file));raise primary
   return original(file,*args,**kwargs)
  with D.os_fence(),patch.object(io,'open',side_effect=opened):
   with self.assertRaises(KeyboardInterrupt)as caught:E.dispatch('fresh-install',argv,D.ActualDrivers.graph)
  self.assertIs(caught.exception,primary);self.assertTrue(hits);self.assertIs(sys.argv,saved);self.assertEqual(sys.argv,contents);self.assertIs(sys.path,path);self.assertEqual(sys.path,paths);self.assertIs(sys.modules['__main__'],main);self.assertEqual(dict(os.environ),environment)
if __name__=='__main__':unittest.main()
