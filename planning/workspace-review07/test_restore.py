from pathlib import Path
import hashlib,importlib.util,io,os,tempfile,unittest
H=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('restore790',H/'restore.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
class Restore(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='codex-tmp-restore790-',dir=H);self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);(self.root/'target').mkdir();self.data=b'original exact bytes\n';self.row={'target':'target/file','sha256':hashlib.sha256(self.data).hexdigest(),'source':{'kind':'FILE','bytes':len(self.data),'sha256':hashlib.sha256(self.data).hexdigest()},'mode':0o644}
 def call(self,data=None,fault=lambda stage:None):return M.publish(self.root,self.row,io.BytesIO(self.data if data is None else data).read,'testnonce',0,fault=fault)
 def temps(self):return list((self.root/'target').glob('.codex-restore790-*'))
 def test_exact_bytes_independent_inode_no_temp(self):
  donor=self.root/'donor';donor.write_bytes(self.data);r=self.call();self.assertEqual(r['status'],'RESTORED_EXACT_SHA_NO_OVERWRITE');p=self.root/'target/file';self.assertEqual(p.read_bytes(),self.data);self.assertEqual(p.stat().st_nlink,1);self.assertNotEqual(p.stat().st_ino,donor.stat().st_ino);self.assertEqual(self.temps(),[])
 def test_existing_different_file_never_overwritten(self):
  p=self.root/'target/file';p.write_bytes(b'existing')
  with self.assertRaises(ValueError):self.call()
  self.assertEqual(p.read_bytes(),b'existing');self.assertEqual(self.temps(),[])
 def test_existing_exact_file_not_replaced(self):
  p=self.root/'target/file';p.write_bytes(self.data);ino=p.stat().st_ino;r=self.call();self.assertEqual(r['status'],'ALREADY_PRESENT_EXACT_NOT_OVERWRITTEN');self.assertEqual(p.stat().st_ino,ino)
 def test_source_mismatch_not_published(self):
  with self.assertRaises(ValueError):self.call(b'bad')
  self.assertFalse((self.root/'target/file').exists());self.assertEqual(self.temps(),[])
 def test_target_race_preserves_other_writer(self):
  def race(stage):
   if stage=='before-publication':(self.root/'target/file').write_bytes(b'other-writer')
  with self.assertRaises(ValueError):self.call(fault=race)
  self.assertEqual((self.root/'target/file').read_bytes(),b'other-writer');self.assertEqual(self.temps(),[])
 def test_published_copy_preserved_if_later_failure(self):
  def fail(stage):
   if stage=='after-publication':raise OSError('INJECTED_POST_PUBLISH')
  with self.assertRaises(OSError):self.call(fault=fail)
  self.assertEqual((self.root/'target/file').read_bytes(),self.data);self.assertEqual((self.root/'target/file').stat().st_nlink,1);self.assertEqual(self.temps(),[])
 def test_parent_symlink_refused(self):
  (self.root/'alias').symlink_to(self.root/'target');self.row['target']='alias/file'
  with self.assertRaises(OSError):self.call()
  self.assertFalse((self.root/'target/file').exists())
 def test_parent_traversal_refused(self):
  self.row['target']='../outside'
  with self.assertRaises(ValueError):self.call()
if __name__=='__main__':unittest.main()
