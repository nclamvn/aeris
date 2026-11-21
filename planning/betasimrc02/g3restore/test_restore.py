"""Scratch-only adversarial restore679 tests. Never invokes real execute()."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import hashlib,importlib.util,io,os,stat,tempfile,unittest,contextlib
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('restore679',HERE/'restore.py');M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
class Restore679(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(prefix='codex-tmp-restore679-',dir=HERE);self.addCleanup(self.t.cleanup);self.root=Path(self.t.name);(self.root/'target').mkdir();(self.root/'source').mkdir();self.data=b'exact original bytes\n';self.donor=self.root/'source/donor';self.donor.write_bytes(self.data);self.row={'target':'target/file','sha256':hashlib.sha256(self.data).hexdigest(),'mode':0o644,'source':{'kind':'FILE','path':str(self.donor),'bytes':len(self.data),'sha256':hashlib.sha256(self.data).hexdigest(),'device':self.donor.stat().st_dev,'inode':self.donor.stat().st_ino,'mode':0o644}}
 def call(self,fault=lambda stage:None,before_write=lambda:None):
  with M.source(self.row,self.root)as read:return M.publish(self.root,self.row,read,'nonce',0,fault=fault,before_write=before_write)
 def link(self,fault=lambda stage:None):
  self.donor.chmod(0o444);self.row.update(mode=0o444,method='IMMUTABLE_CAS_HARDLINK',artifactTyped=True,donorPath='source/donor');self.row['source']['mode']=0o444
  with M.source(self.row,self.root)as read:return M.publish_link(self.root,self.row,read,'nonce',0,fault=fault)
 def test_independent_exact_copy_and_mode(self):
  result=self.call();p=self.root/'target/file';self.assertEqual(p.read_bytes(),self.data);self.assertNotEqual(p.stat().st_ino,self.donor.stat().st_ino);self.assertEqual(p.stat().st_nlink,1);self.assertEqual(stat.S_IMODE(p.stat().st_mode),0o644);self.assertTrue(result['durablyPublished'])
 def test_existing_exact_is_refusal_not_adoption(self):
  p=self.root/'target/file';p.write_bytes(self.data);ino=p.stat().st_ino
  with self.assertRaises(ValueError):self.call()
  self.assertEqual(p.stat().st_ino,ino)
 def test_existing_dangling_symlink_is_refusal(self):
  p=self.root/'target/file';p.symlink_to('missing')
  with self.assertRaises(ValueError):self.call()
  self.assertTrue(p.is_symlink())
 def test_target_race_never_overwrites(self):
  def fault(s):
   if s=='before-publication':(self.root/'target/file').write_bytes(b'foreign')
  with self.assertRaises(ValueError):self.call(fault)
  self.assertEqual((self.root/'target/file').read_bytes(),b'foreign')
 def test_wrong_source_hash_or_size_never_publishes(self):
  self.row['sha256']='a'*64
  with self.assertRaises(ValueError):self.call()
  self.assertFalse((self.root/'target/file').exists())
 def test_source_plan_inode_refusal(self):
  self.row['source']['inode']+=1
  with self.assertRaises(ValueError):self.call()
  self.assertFalse((self.root/'target/file').exists())
 def test_parent_symlink_refusal(self):
  (self.root/'alias').symlink_to(self.root/'target');self.row['target']='alias/file'
  with self.assertRaises(OSError):self.call()
 def test_traversal_refusal(self):
  self.row['target']='../outside'
  with self.assertRaises(ValueError):self.call()
 def test_target_ancestor_rename_before_publication(self):
  def fault(s):
   if s=='before-publication':(self.root/'target').rename(self.root/'detached');(self.root/'target').mkdir()
  with self.assertRaises(ValueError):self.call(fault)
  self.assertFalse((self.root/'detached/file').exists());self.assertFalse((self.root/'target/file').exists())
 def test_source_ancestor_rename_before_publication(self):
  def fault(s):
   if s=='before-publication':(self.root/'source').rename(self.root/'detached');(self.root/'source').mkdir();(self.root/'source/donor').write_bytes(self.data)
  with self.assertRaises(ValueError):self.call(fault)
  self.assertFalse((self.root/'target/file').exists())
 def test_source_leaf_swap_before_publication(self):
  def fault(s):
   if s=='before-publication':self.donor.rename(self.root/'source/original');self.donor.write_bytes(self.data)
  with self.assertRaises(ValueError):self.call(fault)
  self.assertFalse((self.root/'target/file').exists())
 def test_foreign_stage_is_never_deleted(self):
  def fault(s):
   if s=='before-publication':
    stage=next((self.root/'target').glob('.codex-*'));stage.rename(self.root/'owned-stage');stage.write_bytes(b'foreign')
  with self.assertRaises(ValueError):self.call(fault)
  self.assertEqual(next((self.root/'target').glob('.codex-*')).read_bytes(),b'foreign');self.assertFalse((self.root/'target/file').exists())
 def test_postpublication_failure_retains_target_and_stage(self):
  def fault(s):
   if s=='after-publication':raise OSError('injected failure')
  with self.assertRaises(OSError):self.call(fault)
  self.assertEqual((self.root/'target/file').read_bytes(),self.data);self.assertTrue(list((self.root/'target').glob('.codex-*')))
 def test_partial_write_loop_lossless(self):
  original=M.os.write
  def short(fd,data):return original(fd,data[:2])
  with patch.object(M.os,'write',side_effect=short):self.call()
  self.assertEqual((self.root/'target/file').read_bytes(),self.data)
 def test_prewrite_guard_refusal_retains_no_target(self):
  with self.assertRaises(ValueError):self.call(before_write=lambda:(_ for _ in()).throw(ValueError('head/index/cap changed')))
  self.assertFalse((self.root/'target/file').exists())
 def test_mode444_not_generic_copy_permission(self):
  self.row['mode']=0o444
  with self.assertRaises(ValueError):self.call()
  self.assertEqual(stat.S_IMODE(self.donor.stat().st_mode),0o644)
 def test_typed_readonly_link_keeps_bytes_mode_and_planned_nlink(self):
  before=self.donor.stat();result=self.link();p=self.root/'target/file';self.assertEqual(p.stat().st_ino,self.donor.stat().st_ino);self.assertEqual(p.read_bytes(),self.data);self.assertEqual(stat.S_IMODE(p.stat().st_mode),0o444);self.assertEqual(self.donor.stat().st_nlink,before.st_nlink+1);self.assertFalse(result['newArtifactDataAllocated'])
 def test_link_source_leaf_swap_refused(self):
  def fault(s):
   if s=='before-publication':self.donor.rename(self.root/'source/original');self.donor.write_bytes(self.data);self.donor.chmod(0o444)
  with self.assertRaises(ValueError):self.link(fault)
  self.assertFalse((self.root/'target/file').exists())
 def test_link_stage_swap_refused_and_preserved(self):
  def fault(s):
   if s=='before-publication':
    stage=next((self.root/'target').glob('.codex-*'));stage.rename(self.root/'owned-stage');stage.write_bytes(b'foreign')
  with self.assertRaises(ValueError):self.link(fault)
  self.assertFalse((self.root/'target/file').exists());self.assertEqual(next((self.root/'target').glob('.codex-*')).read_bytes(),b'foreign')
 def test_link_source_ancestor_rename_refused(self):
  def fault(s):
   if s=='before-publication':(self.root/'source').rename(self.root/'detached');(self.root/'source').mkdir()
  with self.assertRaises(ValueError):self.link(fault)
  self.assertFalse((self.root/'target/file').exists())
 def test_link_target_ancestor_rename_refused(self):
  def fault(s):
   if s=='before-publication':(self.root/'target').rename(self.root/'detached');(self.root/'target').mkdir()
  with self.assertRaises(ValueError):self.link(fault)
  self.assertFalse((self.root/'detached/file').exists())
 def test_link_without_typed_authority_refused(self):
  self.row.update(mode=0o444,method='INDEPENDENT_COPY',artifactTyped=False)
  with M.source(self.row,self.root)as read:
   with self.assertRaises(ValueError):M.publish_link(self.root,self.row,read,'nonce',0)
 def test_source_mode_change_refuses_before_write(self):
  self.donor.chmod(0o600)
  with self.assertRaises(ValueError):self.call()
 def test_reference_python_bytes_are_hashed_not_parsed_json(self):
  p=self.root/'proof.py';p.write_bytes(b'print("not executed")\n');ref={'path':'proof.py','bytes':p.stat().st_size,'sha256':M.sha(p)};self.assertEqual(M.verified_ref(self.root,ref,{}),p.read_bytes())
 def test_audit_directory_entries_durable_before_first_publication(self):
  audit=self.root/'audit';audit.mkdir();events=[];real_sync=M.sync_dir;real_publish=M.publish
  row={**self.row,'method':'INDEPENDENT_COPY','artifactTyped':False};fresh={'gates':{'HEAD':'scratch-fixture'},'sourceSnapshots':{},'rowPolicySHA256':'fixture','planSHA256':M.PLAN_SHA,'modeTopologySHA256':M.POLICY_SHA,'independentLogicalBytes':len(self.data),'excludedUnresolved':'excluded.pyc'}
  def barrier(path):
   if path==audit:events.append('ATTEMPT_PARENT_DURABLE');self.assertTrue((audit/'restore679-attempt01').is_dir())
   else:events.append('JOURNAL_PARENT_DURABLE');self.assertTrue((path/'rows.jsonl').is_file())
   return real_sync(path)
  def publication(*args,**kwargs):
   self.assertEqual(events,['ATTEMPT_PARENT_DURABLE','JOURNAL_PARENT_DURABLE']);events.append('FIRST_TARGET_PUBLICATION');return real_publish(*args,**kwargs)
  with patch.object(M,'R',self.root),patch.object(M,'E',audit),patch.object(M,'preflight',return_value=([row],{'immutableDonors':{}},fresh)),patch.object(M,'gates',return_value={}),patch.object(M,'artifact_bytes',return_value=0),patch.object(M,'space'),patch.object(M,'sync_dir',side_effect=barrier),patch.object(M,'publish',side_effect=publication),contextlib.redirect_stdout(io.StringIO()):M.execute(fresh)
  self.assertEqual(events,['ATTEMPT_PARENT_DURABLE','JOURNAL_PARENT_DURABLE','FIRST_TARGET_PUBLICATION']);self.assertEqual((self.root/'target/file').read_bytes(),self.data)
if __name__=='__main__':unittest.main()
