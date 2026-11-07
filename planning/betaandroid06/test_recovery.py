from pathlib import Path
import base64,fcntl,hashlib,importlib.util,json,os,shutil,subprocess,tempfile,unittest,tarfile
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('recovery06_replay',HERE/'replay.py');M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
JAVA=Path('/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home/bin')
OLD='cea8647d-e327-4e84-9f9d-8d83e2daa8f1';NEW='5d040934-bcc1-4797-a6be-f639a33d9d03'
def rows(events):
    raw=b'AERIS_JOURNAL_REGISTRY17_V1\n';head=M.ZERO
    for n,(kind,fields)in enumerate(events,1):
        fields=[head if f=='@previous'else f for f in fields];prefix='\t'.join((str(n),head,kind,base64.b64encode('\t'.join(fields).encode()).decode()));head=M.sha(prefix.encode());raw+=(prefix+'\t'+head+'\n').encode()
    return raw,head
class Recovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build=tempfile.TemporaryDirectory(prefix='codex-tmp-recovery06-build-',dir=HERE);cls.env={k:v for k,v in os.environ.items()if k not in ('JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS')};p=subprocess.run([str(JAVA/'javac'),'--release','17','-d',cls.build.name,str(HERE/'RecoveryCore06.java'),str(HERE/'JvmRecovery06.java')],capture_output=True,env=cls.env);assert p.returncode==0,p.stderr.decode()
    @classmethod
    def tearDownClass(cls):cls.build.cleanup()
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='codex-tmp-recovery06-',dir=HERE);self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)/'files';self.root.mkdir()
        for n in ('product-input01','product-input-registry17','product-input-lifecycle17'):(self.root/n).mkdir()
        (self.root/M.AJ_PATH.removeprefix('files/')).write_bytes(M.AJ);lock=self.root/'product-input-lifecycle17/guard.lock';lock.touch();lock.chmod(0o600);g=(self.root/M.AJ_PATH.removeprefix('files/')).stat()
        genesis,genesishead=rows([('FRESH_INIT',['a'*64])]);self.index,head=rows([('FRESH_INIT',['a'*64]),('GEN_BEGIN',[M.GEN]),('GEN_COMMIT',['@previous',M.GEN,str(len(M.AJ)),M.ZERO,str(g.st_dev),str(g.st_ino)])]);(self.root/'product-input-registry17/highwater.aj17').write_bytes(self.index)
        self.p={k:'b'*64 for k in M.HASH_FIELDS};self.p.update(attempt='c'*32,generation=M.GEN,producerBoot=OLD,producerPID='2058',producerEpoch='d'*32,privateUID='10126',registrySHA=M.sha(self.index),registryHead=head,genesisAuthorization='a'*64,genesisHead=genesishead);self.plan=Path(self.temp.name)/'plan';self.save()
    def save(self):self.raw=M.encode('AERIS_RECOVERY06_PLAN_V1',self.p);self.plan.write_bytes(self.raw)
    def run_core(self,fault='',boot=NEW):return subprocess.run([str(JAVA/'java'),'-cp',self.build.name,'JvmRecovery06','recover',str(self.root),boot,str(self.plan),fault],capture_output=True,env=self.env,timeout=6)
    def persisted(self):
        p=self.root/M.PROOF.removeprefix('files/');return M.state((self.root/'product-input-registry17/highwater.aj17').read_bytes(),p.read_bytes()if p.exists()else None,self.raw)
    def tar(self,name):
        path=Path(self.temp.name)/name
        with tarfile.open(path,'w:',format=tarfile.USTAR_FORMAT)as t:
            for f in [self.root,*sorted(self.root.rglob('*'))]:
                member=t.gettarinfo(str(f),'files'+('/'+str(f.relative_to(self.root))if f!=self.root else''));member.uid=member.gid=10126;member.uname=member.gname='';member.mtime=0
                if f.is_file():
                    with f.open('rb')as body:t.addfile(member,body)
                else:t.addfile(member)
        return path,M.sha(path.read_bytes())
    def receive_fixture(self):
        before,h=self.tar('before.tar');scan=M.native_tar(before,h,allow_empty_active=True);self.p.update(tar=h,table=M.sha(M.canonical(scan['files'])));self.save();p=self.run_core();self.assertEqual(p.returncode,0,p.stderr.decode());after,ah=self.tar('after.tar');return before,h,after,ah
    def test_success_real_cross_process_lock_and_append(self):
        p=self.run_core();self.assertEqual(p.returncode,0,p.stderr.decode());self.assertEqual(self.persisted(),'RECOVERY_COMMITTED_NOT_FLIGHT');self.assertEqual((self.root/M.AJ_PATH.removeprefix('files/')).read_bytes(),M.AJ);self.assertTrue((self.root/'product-input-registry17/highwater.aj17').read_bytes().startswith(self.index))
    def test_existing_recovery_refuses_second_write(self):
        self.assertEqual(self.run_core().returncode,0);before=(self.root/'product-input-registry17/highwater.aj17').read_bytes();self.assertNotEqual(self.run_core().returncode,0);self.assertEqual((self.root/'product-input-registry17/highwater.aj17').read_bytes(),before)
    def test_same_kernel_not_producer_death(self):self.assertNotEqual(self.run_core(boot=OLD).returncode,0);self.assertEqual(self.persisted(),'OPEN_ORIGINAL_PRESERVED')
    def test_missing_original_chain(self):self.p['registryHead']='e'*64;self.save();self.assertNotEqual(self.run_core().returncode,0)
    def test_wrong_genesis(self):self.p['genesisAuthorization']='e'*64;self.save();self.assertNotEqual(self.run_core().returncode,0)
    def test_unknown_plan_key(self):self.p['unexpected']='1';self.save();self.assertNotEqual(self.run_core().returncode,0)
    def test_empty_journal_is_not_close(self):self.assertEqual(self.persisted(),'OPEN_ORIGINAL_PRESERVED')
    def test_wrong_committed_inode(self):
        p=self.root/M.AJ_PATH.removeprefix('files/');q=p.with_suffix('.saved');p.rename(q);p.write_bytes(M.AJ);self.assertNotEqual(self.run_core().returncode,0)
    def test_lock_alias_refused(self):
        p=self.root/'product-input-lifecycle17/guard.lock';q=p.with_name('saved.lock');p.rename(q);p.symlink_to(q);self.assertNotEqual(self.run_core().returncode,0)
    def test_contended_by_external_fcntl_writer(self):
        with (self.root/'product-input-lifecycle17/guard.lock').open('r+b')as f:
            fcntl.lockf(f,fcntl.LOCK_EX|fcntl.LOCK_NB);p=self.run_core();self.assertNotEqual(p.returncode,0);self.assertIn(b'LOCK100MS',p.stderr)
        self.assertEqual(self.persisted(),'OPEN_ORIGINAL_PRESERVED')
    def test_stale_double_read_refused(self):self.assertNotEqual(self.run_core('stale').returncode,0);self.assertEqual(self.persisted(),'OPEN_ORIGINAL_PRESERVED')
    def test_reversed_clock_refused(self):self.assertNotEqual(self.run_core('backwards').returncode,0);self.assertEqual(self.persisted(),'OPEN_ORIGINAL_PRESERVED')
    def test_prepare_exceeding_200ms_does_not_append(self):self.assertNotEqual(self.run_core('slow-prepare').returncode,0);self.assertEqual(self.persisted(),'PREPARED_OPEN_NOT_COMMITTED')
    def test_late_commit_does_not_claim_runtime_pass(self):self.assertNotEqual(self.run_core('late-commit').returncode,0);self.assertEqual(self.persisted(),'RECOVERY_COMMITTED_NOT_FLIGHT')
    def test_replaced_fence_refused(self):self.assertNotEqual(self.run_core('replaced-lock').returncode,0);self.assertEqual(self.persisted(),'OPEN_ORIGINAL_PRESERVED')
    def test_quota_refuses_before_preparation(self):self.assertNotEqual(self.run_core('quota').returncode,0);self.assertEqual(self.persisted(),'OPEN_ORIGINAL_PRESERVED')
    def test_stop_before_preparation(self):self.assertNotEqual(self.run_core('before-proof').returncode,0);self.assertEqual(self.persisted(),'OPEN_ORIGINAL_PRESERVED')
    def test_stop_after_proof_file_sync(self):self.assertNotEqual(self.run_core('after-proof-file-sync').returncode,0);self.assertEqual(self.persisted(),'PREPARED_OPEN_NOT_COMMITTED')
    def test_stop_after_proof_directory_sync(self):self.assertNotEqual(self.run_core('after-proof-dir-sync').returncode,0);self.assertEqual(self.persisted(),'PREPARED_OPEN_NOT_COMMITTED')
    def test_stop_before_close_append(self):self.assertNotEqual(self.run_core('before-close-append').returncode,0);self.assertEqual(self.persisted(),'PREPARED_OPEN_NOT_COMMITTED')
    def test_stop_after_close_file_sync_requires_inspection(self):self.assertNotEqual(self.run_core('after-close-file-sync').returncode,0);self.assertEqual(self.persisted(),'RECOVERY_COMMITTED_NOT_FLIGHT')
    def test_stop_after_close_directory_sync_requires_inspection(self):self.assertNotEqual(self.run_core('after-close-dir-sync').returncode,0);self.assertEqual(self.persisted(),'RECOVERY_COMMITTED_NOT_FLIGHT')
    def test_torn_append_never_truncated(self):
        self.assertNotEqual(self.run_core('torn-close').returncode,0);raw=(self.root/'product-input-registry17/highwater.aj17').read_bytes();self.assertTrue(raw.startswith(self.index));self.assertGreater(len(raw),len(self.index))
        with self.assertRaises(ValueError):self.persisted()
        self.assertEqual((self.root/'product-input-registry17/highwater.aj17').read_bytes(),raw)
    def test_fake_proof_collision_rejected(self):
        self.assertEqual(self.run_core().returncode,0);p=self.root/M.PROOF.removeprefix('files/');v=M.parse(p.read_bytes(),'AERIS_RECOVERY06_PREPARED_V1',M.KEYS|M.PROOF_EXTRA);v['collisionExit']='0'
        with self.assertRaises(ValueError):M.verify_proof(M.encode('AERIS_RECOVERY06_PREPARED_V1',v),self.raw)
    def test_original_g110_status_and_two_cold_tars_replay(self):
        o=M.originals();self.assertEqual(o['producer']['pid'],2058);self.assertEqual(o['registryProof']['counters']['committedRecords'],0)
    def test_full_private_receiver_accepts_preserved_originals(self):
        result=M.receive(*self.receive_fixture(),self.raw);self.assertTrue(result['allPriorFilesConserved']);self.assertEqual(result['registryProof']['counters']['committedGenerations'],1);self.assertFalse(result['G1Acceptance'])
    def test_receiver_rejects_added_unrelated_file(self):
        b,h,_,_=self.receive_fixture();(self.root/'unrelated.bin').write_bytes(b'x');a,ah=self.tar('changed.tar')
        with self.assertRaises(ValueError):M.receive(b,h,a,ah,self.raw)
    def test_receiver_rejects_changed_original_guard(self):
        b,h,_,_=self.receive_fixture();(self.root/'product-input-lifecycle17/guard.lock').write_bytes(b'x');a,ah=self.tar('changed.tar')
        with self.assertRaises(ValueError):M.receive(b,h,a,ah,self.raw)
    def test_receiver_rejects_missing_original_journal(self):
        b,h,_,_=self.receive_fixture();(self.root/M.AJ_PATH.removeprefix('files/')).unlink();a,ah=self.tar('changed.tar')
        with self.assertRaises(ValueError):M.receive(b,h,a,ah,self.raw)
    def test_receiver_rejects_missing_prepared_proof(self):
        b,h,_,_=self.receive_fixture();(self.root/M.PROOF.removeprefix('files/')).unlink();a,ah=self.tar('changed.tar')
        with self.assertRaises(ValueError):M.receive(b,h,a,ah,self.raw)
    def test_receiver_rejects_rolled_back_registry_after_prepare(self):
        b,h,_,_=self.receive_fixture();(self.root/'product-input-registry17/highwater.aj17').write_bytes(self.index);a,ah=self.tar('changed.tar')
        with self.assertRaises(ValueError):M.receive(b,h,a,ah,self.raw)
    def test_receiver_rejects_wrong_candidate_plan(self):
        args=self.receive_fixture();self.p['candidate']='f'*64;self.save()
        with self.assertRaises(ValueError):M.receive(*args,self.raw)
    def test_receiver_rejects_counter_refund_or_rewrite(self):
        b,h,_,_=self.receive_fixture();p=self.root/'product-input-registry17/highwater.aj17';p.write_bytes(p.read_bytes().replace(b'GEN_COMMIT',b'GEN_REFUND'));a,ah=self.tar('changed.tar')
        with self.assertRaises(ValueError):M.receive(b,h,a,ah,self.raw)
if __name__=='__main__':unittest.main()
