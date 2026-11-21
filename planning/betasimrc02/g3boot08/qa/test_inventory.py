"""Independent finite namespace/accounting tests. No actors or old mutations."""
from pathlib import Path
from unittest.mock import patch
import json,os,sys,tempfile,threading,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from planning.betasimrc02.g3boot08.test_budget_phase import Fixture
from aeris_runtime import inventory as I,integrated_release as IR,metadata_campaign as MC,input_roles10

class NamespaceAccounting(unittest.TestCase):
 def fixture(self):
  f=Fixture(self);release=f.repo/IR.config()['metadataRoot'];f.release_root=release
  f.stack.enter_context(patch.object(IR,'metadata_root',return_value=release));f.stack.enter_context(patch.object(MC,'metadata_root',return_value=release))
  b=f.budget();obj=I.Inventory.__new__(I.Inventory)
  obj._scan_local=threading.local();obj.evidence=b.evidence;obj.planning=f.repo/'planning/betarc01';obj.planning.mkdir(parents=True)
  obj.avd=f.repo/'avd';obj.avd.mkdir();obj.baseline={'fileAllocations':{}};obj.native=None;obj.history=();obj.preview=False;obj.selected_input_names=()
  obj.artifact_root=f.repo/'artifact';obj.artifact_root.mkdir()
  for name in ('aeris_runtime','native/mission-runtime','native/betasim-integrated01','native/betasim-application09'):(f.repo/name).mkdir(parents=True)
  f.stack.enter_context(patch.object(I,'repository',return_value=f.repo));f.stack.enter_context(patch.object(input_roles10,'inputs',return_value=[]))
  return f,b,obj
 def test_actual_escrow_created_root_counts_control_and_rejects_foreign_namespace(self):
  f,b,obj=self.fixture();state=MC.Escrow(f.release_root,f.h,f.plan).read()[0]
  self.assertEqual(state['active']['slot'],b.evidence.name);self.assertEqual(state['active']['sourceIdentity'],b.snapshot()['sourceIdentity'])
  result=obj();control=sum(p.stat().st_blocks*512 for p in f.release_root.rglob('*')if p.is_file())
  self.assertGreater(control,0);self.assertGreaterEqual(result['metadataBytes'],control)
  # Exact release path remains current metadata; adding data cannot hide it.
  extra=f.release_root/'fixture-extra';extra.write_bytes(b'x');self.assertGreaterEqual(obj()['metadataBytes'],result['metadataBytes']+extra.stat().st_blocks*512)
  with self.assertRaisesRegex(ValueError,'UNREGISTERED_CONTROL_FILES'):MC.Escrow(f.release_root,f.h,f.plan).read()
  extra.unlink();foreign=f.scope/'release-g3-not-declared';foreign.mkdir()
  with self.assertRaisesRegex(ValueError,'UNDECLARED_PRELUDE_ROOT'):obj()
  foreign.rmdir();foreign.symlink_to(f.release_root,target_is_directory=True)
  with self.assertRaisesRegex(ValueError,'PRELUDE_SYMLINK'):obj()
 def test_deep_retained_source_tamper_and_slot_directory_alias_refuse(self):
  # All genuine original references are read-only. A read seam supplies one
  # changed original; a rglob seam supplies a fixture-only extra directory alias.
  plan=IR.config();held=plan['retainedStartupFailure'];target=ROOT/held['candidateManifest']['path'];original=Path.read_bytes
  def corrupt(path):
   raw=original(path);return raw+b' 'if path==target else raw
  with patch.object(Path,'read_bytes',corrupt),self.assertRaisesRegex(ValueError,'SOURCE_REF_SHA'):I.release_root_contract(deep=True)
  temp=tempfile.TemporaryDirectory(prefix='fixture-alias-',dir=HERE);self.addCleanup(temp.cleanup)
  directory=Path(temp.name);(directory/'empty').mkdir();alias=directory/'alias';alias.symlink_to(directory/'empty',target_is_directory=True)
  slot=ROOT/'evidence/betarc01'/held['slot'];rglob=Path.rglob
  def extras(path,pattern):
   yield from rglob(path,pattern)
   if path==slot and pattern=='*':yield alias
  with patch.object(Path,'rglob',extras),self.assertRaisesRegex(ValueError,'ALIAS|MEMBERSHIP|DIRECTOR'):I.release_root_contract(deep=True)

if __name__=='__main__':unittest.main()
