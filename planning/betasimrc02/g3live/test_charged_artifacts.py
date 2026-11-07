"""New-helper accounting contract; no builds, devices, or live quota claims."""
from pathlib import Path
import hashlib,json,os,sys,tempfile,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
from aeris_runtime.product_inputs import charged_artifacts,validate
PREFIX='planning/betasimrc02/g3live/native/'
class ArtifactBinding(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(prefix='codex-tmp-g3live-artifact-test-',dir=HERE);self.addCleanup(self.t.cleanup);self.repo=Path(self.t.name)
 def files(self,copy_instead=False):
  pins={}
  for name in('native-g3.jar','helper-build.json'):
   raw=('SCHEMA_ONLY_ACCOUNTING_FIXTURE:'+name).encode();h=hashlib.sha256(raw).hexdigest();relative=PREFIX+name;cas=self.repo/'evidence/nativejournal17/candidates/objects'/h;cas.parent.mkdir(parents=True,exist_ok=True);cas.write_bytes(raw);cas.chmod(0o444)
   dest=self.repo/relative;dest.parent.mkdir(parents=True,exist_ok=True)
   if copy_instead:dest.write_bytes(raw);dest.chmod(0o444)
   else:os.link(cas,dest)
   pins[relative]=h
  return pins
 def test_built_real_helper_is_held_and_counted(self):
  graph=validate();self.assertFalse(graph['outsideArtifactReadOnly']);self.assertEqual(set(graph['newChargedArtifacts']),{PREFIX+'native-g3.jar',PREFIX+'helper-build.json'})
  for relative,proof in graph['newChargedArtifacts'].items():
   self.assertEqual(graph['pins'][relative],proof['sha256']);self.assertEqual((ROOT/relative).stat().st_ino,(ROOT/proof['CASObjectPath']).stat().st_ino);self.assertNotIn('inode',proof);self.assertNotIn('device',proof)
 def test_actual_cas_identity_pinned_without_host_inode_serialization(self):
  pins=self.files();result=charged_artifacts(self.repo,list(pins),pins)
  self.assertEqual(len(result),2);self.assertTrue(all(v['classification'].startswith('NEW_CUMULATIVE_ARTIFACT32M')for v in result.values()))
 def test_copied_readonly_file_is_not_cas_charge_proof(self):
  pins=self.files(copy_instead=True)
  with self.assertRaises(ValueError):charged_artifacts(self.repo,list(pins),pins)
 def test_missing_one_publication_or_omitted_receipt_refuses(self):
  pins=self.files()
  with self.assertRaises(ValueError):charged_artifacts(self.repo,[PREFIX+'native-g3.jar'],pins)
  (self.repo/(PREFIX+'helper-build.json')).unlink()
  with self.assertRaises(ValueError):charged_artifacts(self.repo,list(pins),pins)
 def test_unchanged_32m_cap_refuses_overflow(self):
  pins=self.files()
  with patch('aeris_runtime.candidate.allocated_artifact_union',return_value=32*2**20+1):
   with self.assertRaises(ValueError):charged_artifacts(self.repo,list(pins),pins)
if __name__=='__main__':unittest.main()
