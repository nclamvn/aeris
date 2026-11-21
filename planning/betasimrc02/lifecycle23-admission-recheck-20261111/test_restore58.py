"""Owned temporary-fixture safety checks. Never invokes real58 execute()."""
from pathlib import Path
import hashlib,importlib.util,os,stat,tempfile,unittest

HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('restore58_tested',HERE/'restore58.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)

class Restore58Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix='restore58-fixture-',dir=HERE);self.addCleanup(t.cleanup);self.root=Path(t.name)
        (self.root/'source').mkdir();(self.root/'target').mkdir();self.data=b'original\0bytes\n'*30;self.donor=self.root/'source/donor';self.donor.write_bytes(self.data)
    def row(self,*,link=False,name='file'):
        if link:self.donor.chmod(0o444)
        ss=self.donor.stat();h=hashlib.sha256(self.data).hexdigest()
        return {'target':'target/'+name,'donorPath':'source/donor','sha256':h,'mode':0o444 if link else 0o644,'method':'IMMUTABLE_CAS_HARDLINK'if link else'INDEPENDENT_COPY','artifactTyped':link,'sourceIdentity':M.full_identity(ss),'source':{'kind':'FILE','path':str(self.donor),'bytes':len(self.data),'sha256':h,'device':ss.st_dev,'inode':ss.st_ino,'mode':stat.S_IMODE(ss.st_mode)}}
    def publish(self,row,expected=None,*,fault=lambda stage:None):
        expected=expected or row['sourceIdentity'];M.inspect_source(self.root,row,expected)
        with M.B.source(row,self.root)as read:
            def before():M.inspect_source(self.root,row,expected,own_extra_links=read.ownLinkDelta)
            fn=M.B.publish_link if row['artifactTyped']else M.B.publish
            return fn(self.root,row,read,'testnonce',0,fault=fault,before_write=before)
    def test_exact_copy_is_independent_and_mode_correct(self):
        row=self.row();v=self.publish(row);p=self.root/row['target']
        self.assertEqual(p.read_bytes(),self.data);self.assertNotEqual(p.stat().st_ino,self.donor.stat().st_ino);self.assertEqual(p.stat().st_nlink,1);self.assertEqual(stat.S_IMODE(p.stat().st_mode),0o644);self.assertTrue(v['durablyPublished'])
    def test_typed_link_uses_same_immutable_bytes_without_data_copy(self):
        row=self.row(link=True);v=self.publish(row);p=self.root/row['target'];self.assertEqual(p.stat().st_ino,self.donor.stat().st_ino);self.assertEqual(self.donor.stat().st_nlink,2);self.assertEqual(p.read_bytes(),self.data);self.assertEqual(stat.S_IMODE(p.stat().st_mode),0o444);self.assertFalse(v['newArtifactDataAllocated'])
    def test_wrong_source_hash_or_inode_refuses_before_publication(self):
        row=self.row();row['sha256']='a'*64
        with self.assertRaises(ValueError):self.publish(row)
        self.assertFalse((self.root/'target/file').exists())
        row=self.row();row['sourceIdentity']['ino']+=1
        with self.assertRaises(ValueError):self.publish(row)
    def test_existing_file_is_never_overwritten_even_when_exact(self):
        row=self.row();p=self.root/'target/file';p.write_bytes(self.data);old=p.stat().st_ino
        with self.assertRaises(ValueError):self.publish(row)
        self.assertEqual(p.stat().st_ino,old)
    def test_existing_dangling_symlink_is_not_absent(self):
        row=self.row();p=self.root/'target/file';p.symlink_to('missing')
        with self.assertRaises(ValueError):self.publish(row)
        self.assertTrue(p.is_symlink())
    def test_symlink_source_or_target_parent_is_refused(self):
        row=self.row();self.donor.rename(self.root/'source/original');self.donor.symlink_to('original')
        with self.assertRaises(OSError):self.publish(row)
        self.donor.unlink();(self.root/'source/original').rename(self.donor);row=self.row();(self.root/'alias').symlink_to('target');row['target']='alias/file'
        with self.assertRaises(OSError):self.publish(row)
    def test_publication_race_preserves_foreign_file(self):
        row=self.row()
        def race(stage):
            if stage=='before-publication':(self.root/'target/file').write_bytes(b'foreign')
        with self.assertRaises(ValueError):self.publish(row,fault=race)
        self.assertEqual((self.root/'target/file').read_bytes(),b'foreign')
    def test_error_after_publication_retains_exact_target_and_stage(self):
        row=self.row(link=True)
        def failure(stage):
            if stage=='after-publication':raise OSError('intentional postpublication failure')
        with self.assertRaisesRegex(OSError,'intentional'):self.publish(row,fault=failure)
        self.assertEqual((self.root/'target/file').read_bytes(),self.data);self.assertTrue(list((self.root/'target').glob('.codex-*')))
    def test_multiple_rows_allow_only_declared_own_link_deltas(self):
        first=self.row(link=True,name='one');expected=first['sourceIdentity'];self.publish(first,expected)
        second={**first,'target':'target/two'};current=M.inspect_source(self.root,first,expected,own_extra_links=1);self.publish(second,current)
        final=M.inspect_source(self.root,first,current,own_extra_links=1);self.assertEqual(final['nlink'],3);self.assertEqual((self.root/'target/one').stat().st_ino,(self.root/'target/two').stat().st_ino)
        os.link(self.donor,self.root/'foreign')
        with self.assertRaisesRegex(ValueError,'OWN_LINK_DELTA'):M.inspect_source(self.root,second,final)
    def test_payload_mutation_after_first_link_is_not_credited(self):
        row=self.row(link=True);self.publish(row);current=M.inspect_source(self.root,row,row['sourceIdentity'],own_extra_links=1)
        self.donor.chmod(0o644);self.donor.write_bytes(b'x'*len(self.data));self.donor.chmod(0o444)
        with self.assertRaises(ValueError):M.inspect_source(self.root,row,current)
    def test_source_ctime_change_without_own_links_is_refused(self):
        row=self.row();old=row['sourceIdentity'];self.donor.chmod(0o600);self.donor.chmod(0o644)
        with self.assertRaisesRegex(ValueError,'CTIME'):M.inspect_source(self.root,row,old)
    def test_lexical_parent_and_donor_are_exact(self):
        row=self.row();row['target']='../outside'
        with self.assertRaises(ValueError):self.publish(row)
        self.assertFalse((self.root.parent/'outside').exists())

if __name__=='__main__':unittest.main()
