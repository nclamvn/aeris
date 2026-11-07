from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import base64,copy,json,os,sys,tempfile,time,unittest

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
sys.path[:0]=[str(ROOT/'planning/betasimrc02/g3live/runtime/source'),str(ROOT)]
from aeris_runtime import g3_native as n
from aeris_runtime.g3_device import G3NativeDevice
from aeris_runtime.application09 import COLD_ABSENCE_SCRIPT
from planning.betasimrc02.g3live.native.fixtures import fixture,verify,tar,new_closed_generation,MockNativeLossTransport,FileBudget

class NativeLoss(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='codex-tmp-g3-native-20261107-',dir=HERE)
        self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
    def f(self,**kw):return fixture(self.root/('case-'+str(len(list(self.root.iterdir())))),**kw)
    def fence(self,f,**changes):
        q={**f.fence,**{k:str(v)for k,v in changes.items()}}
        f.capture['fenceCommandRef']=f.command(['shell','run-as',f.native['package'],'sh',f.capture['guest']+'/run.sh',f.binding['nonce'],f.capture['planSHA256']],n.encode_record('AERIS_G3_NATIVE_FENCE_V1',q),start=130,end=140)
    def owner_case(self,f):
        budget=FileBudget();owner_root=f.root.parent/'owner';owner_root.mkdir(exist_ok=True)
        def write(name,value,**kw):return budget.write('external_task',owner_root/'reports'/name,n.encoded(value))
        pins={'planning/betasimrc02/g3live/native/AndroidG3Native.java':f.helper_source_sha,'planning/betasimrc02/g3live/native/helper-build.json':f.helper_build_sha}
        owner=SimpleNamespace(root=owner_root,repo=ROOT,digest=f.candidate,manifest={'native':f.native,'productInputClosure':{'pins':pins}},write=write,budget=budget)
        device=SimpleNamespace(store=f.store,APPLICATION_PACKAGE=f.native['package'])
        case={'root':f.root,'context':f.context,'device':device,'g3StorageCheckpoint':f.checkpoint,'g3NativeTransport':MockNativeLossTransport(f)}
        owner.case=case
        return owner,case
    def test_empty_open_requires_real_native_append_to_become_unused(self):
        f=self.f();q=verify(f)
        self.assertEqual(q['oldGenerationDisposition'],'UNUSED_NATIVE_RECOVERED_NOT_SUCCESS')
        self.assertTrue(q['nativeRecoveryCommitted']);self.assertEqual(q['unknownGenerations'],[])
        self.assertFalse(q['archiveAuthorized']);self.assertFalse(q['flightAcceptance'])
        self.assertEqual(q['counters']['reservedRequests'],1)
    def test_preserve_open_is_not_inferred_closed_from_empty_bytes(self):
        f=self.f(recover=False);q=verify(f)
        self.assertEqual(q['unknownGenerations'],[f.binding['generation']]);self.assertFalse(q['nativeRecoveryCommitted'])
        self.assertEqual(q['oldGenerationDisposition'],'UNKNOWN_UNARCHIVABLE')
    def test_used_paired_originals_preserved_unknown_with_actual_p256_fixture(self):
        f=self.f(used=True,recover=False);q=verify(f)
        self.assertEqual(q['counters']['committedRecords'],2);self.assertTrue(q['unknownGenerations'])
        self.assertFalse(q['nativeRecoveryCommitted']);self.assertFalse(q['unknownHasPendingIntent'])
    def test_pending_original_is_retained_but_blocks_continuation(self):
        f=self.f(pending=True,recover=False);q=verify(f)
        self.assertTrue(q['unknownHasPendingIntent']);self.assertFalse(q['completeG3NativeClosure'])
    def test_used_cannot_recover_as_unused(self):
        with self.assertRaises(ValueError):verify(self.f(used=True,recover=True))
    def test_multigeneration_registry_not_reset_to_three_rows(self):
        f=self.f(multiple=True);q=verify(f)
        self.assertEqual(q['counters']['committedGenerations'],2)
        self.assertTrue(f.after_files[n.INDEX].startswith(f.before_files[n.INDEX]))
    def test_pid_reuse_refused(self):
        f=self.f();self.fence(f,oldPIDPresentBefore=1)
        with self.assertRaises(ValueError):verify(f)
    def test_other_same_uid_producer_refused(self):
        f=self.f();self.fence(f,uidProcessCountAfter=1)
        with self.assertRaises(ValueError):verify(f)
    def test_wrong_uid_refused(self):
        f=self.f();self.fence(f,privateUID=10127)
        with self.assertRaises(ValueError):verify(f)
    def test_start_ticks_cannot_be_recreated_after_death(self):
        f=self.f();self.fence(f,producerStartTicks=501)
        with self.assertRaises(ValueError):verify(f)
    def test_missing_original_identity_ref_refuses(self):
        f=self.f();f.capture.pop('preIdentityCommandRef')
        with self.assertRaises((ValueError,KeyError)):verify(f)
    def test_wrong_kernel_death_basis_refused(self):
        f=self.f();self.fence(f,currentBoot='22222222-2222-2222-2222-222222222222')
        with self.assertRaises(ValueError):verify(f)
    def test_new_kernel_requires_matching_native_death_basis(self):
        f=self.f();self.fence(f,currentBoot='22222222-2222-2222-2222-222222222222',deathBasis='NEW_KERNEL')
        self.assertTrue(verify(f)['producerLostFencedTrue'])
    def test_lock100ms_not_extended(self):
        f=self.f();self.fence(f,acquiredNs=1100000000)
        with self.assertRaises(ValueError):verify(f)
    def test_lock_identity_or_validity_failure_refuses(self):
        for k,v in [('guardUID','10127'),('guardLinks','2'),('guardMode','644'),('lockValidAfter','0')]:
            f=self.f();self.fence(f,**{k:v})
            with self.subTest(k=k),self.assertRaises(ValueError):verify(f)
    def test_double_read250ms_not_extended(self):
        f=self.f();self.fence(f,secondReadNs=1260000000,releasedNs=1261000000)
        with self.assertRaises(ValueError):verify(f)
    def test_changed_second_read_refuses(self):
        f=self.f();self.fence(f,registrySHASecond='f'*64)
        with self.assertRaises(ValueError):verify(f)
    def test_commit200ms_not_extended(self):
        f=self.f();self.fence(f,commitFinishedNs=1212000000,releasedNs=1213000000)
        with self.assertRaises(ValueError):verify(f)
    def test_collision_must_be_distinct_and_actual_busy_exit(self):
        for k,v in [('collisionPID',2002),('collisionExit',0)]:
            f=self.f();self.fence(f,**{k:v})
            with self.subTest(k=k),self.assertRaises(ValueError):verify(f)
    def test_guest_echo_cannot_replace_held_binary_hash(self):
        f=self.f();bad=f.command(['shell','sha256sum',f.capture['guest']+'/native-g3.jar'],('f'*64+'  '+f.capture['guest']+'/native-g3.jar\n').encode(),start=35)
        f.capture['remoteHashRefs']['helper']=bad
        with self.assertRaises(ValueError):verify(f)
    def test_unknown_helper_build_or_changed_source_refused(self):
        f=self.f();f.capture['helperSourceSHA256']='f'*64
        with self.assertRaises(ValueError):verify(f)
    def test_wrong_candidate_context_or_package_refused(self):
        for field,value in [('candidateSHA256','f'*64),('context',{'run':'other'})]:
            f=self.f();f.capture[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):verify(f)
    def test_tampered_snapshot_ack_refused(self):
        f=self.f();f.capture['oldACKRef']=f.store.stream(n.encoded({'pid':1001,'processEpoch':'3'*32,'requestNonce':'7'*32,'bytes':1,'sha256':'f'*64}))
        with self.assertRaises(ValueError):verify(f)
    def test_missing_native_prepared_proof_cannot_be_close_credit(self):
        f=self.f();files=copy.deepcopy(f.after_files);files.pop('files/product-input-lifecycle17/request-'+f.binding['nonce']+'.json')
        f.capture['after']=tar(f.root/'missing-proof.tar',files)
        with self.assertRaises(ValueError):verify(f)
    def test_interruption_after_reserve_or_receipt_never_commits(self):
        for count in(1,2):
            f=self.f();files=copy.deepcopy(f.after_files);old=f.before_files[n.INDEX];tail=files[n.INDEX][len(old):].splitlines(keepends=True)
            files[n.INDEX]=old+b''.join(tail[:count]);f.capture['after']=tar(f.root/f'partial-{count}.tar',files)
            with self.subTest(count=count),self.assertRaises(ValueError):verify(f)
    def test_old_registry_or_private_bytes_must_not_be_rewritten(self):
        f=self.f();files=copy.deepcopy(f.after_files);files['files/workspace.json']=b'changed'
        f.capture['after']=tar(f.root/'mutated-private.tar',files)
        with self.assertRaises(ValueError):verify(f)
    def test_truncated_tars_and_journals_refused(self):
        f=self.f(recover=False);raw=Path(f.capture['after']['path']).read_bytes();p=f.root/'truncated.tar';p.write_bytes(raw[:513]);f.capture['after']=n.file_ref(p,f.root)
        with self.assertRaises(ValueError):verify(f)
    def test_once_only_capture_retains_unknown_on_io_failure(self):
        f=self.f();owner,case=self.owner_case(f)
        class Lost:
            def capture(self,*a,**kw):raise OSError('mock partial helper output')
        with self.assertRaises(OSError):n.capture_interrupted(owner,case,Lost())
        with self.assertRaises(ValueError):n.capture_interrupted(owner,case,MockNativeLossTransport(f))
        self.assertTrue(case['g3NativeCaptureAttempted']);self.assertNotIn('g3NativeProof',case)
    def test_phase1_is_joined_owner_api_and_not_final_close(self):
        f=self.f();owner,case=self.owner_case(f);n.capture_lost_producer(owner,case)
        q=n.verify_interrupted_capture(owner,case,fault_kind='native-restart')
        self.assertFalse(q['completeG3NativeClosure']);self.assertTrue(Path(q['captureRef']['path']).is_file())
    def test_phase2_joins_new_closed_generation_and_keeps_counters(self):
        f=self.f();owner,case=self.owner_case(f);n.capture_lost_producer(owner,case);n.verify_interrupted_capture(owner,case,fault_kind='native-restart')
        current=new_closed_generation(f)
        case['native']=SimpleNamespace(probe_generation=2,latest=current.snapshot,last_ref=current.observation,archived_lifecycles=[{'snapshot':f.snapshot}])
        d=case['device']
        def command(args,**kw):d.last_command_ref=f.command(args,b'',start=200,end=201);return b''
        def cold(deadline):return f.command(['shell','sh','-c',COLD_ABSENCE_SCRIPT],b'ABSENT\n',start=210,end=211)
        d.command=command;d._cold_absence=cold;d.export17=lambda *a,**kw:current.export
        q=n.finish_interrupted_capture(owner,case)
        self.assertTrue(q['completeG3NativeClosure']);self.assertEqual(q['counters']['committedGenerations'],2)
        self.assertFalse(q['sourceClosedStatusInferred']);self.assertFalse(q['flightAcceptance'])
        before=list((owner.root/'reports').iterdir())
        d.command=lambda *a,**kw:(_ for _ in()).throw(AssertionError('cold replay attempted command'))
        d.export17=lambda *a,**kw:(_ for _ in()).throw(AssertionError('cold replay attempted export'))
        owner.write=lambda *a,**kw:(_ for _ in()).throw(AssertionError('cold replay attempted write'))
        replay=n.verify_finished_capture(owner,case,q)
        self.assertEqual(replay['registryHead'],q['registryHead']);self.assertEqual(before,list((owner.root/'reports').iterdir()))
        bad=copy.deepcopy(q);bad['counters']['committedGenerations']-=1
        with self.assertRaises(ValueError):n.verify_finished_capture(owner,case,bad)
    def test_preactivity_gate_replays_actual_bounded_commands_without_tar_or_index(self):
        f=self.f();owner,case=self.owner_case(f);n.capture_lost_producer(owner,case)
        with patch.object(n,'native_tar',side_effect=AssertionError('hot full TAR replay')),patch.object(n,'_strict',side_effect=AssertionError('hot root/index replay')):
            gate=n.require_lost_capture_boundary(owner,case)
        self.assertFalse(gate['acceptance']);self.assertFalse(gate['authorityRestorable'])
        self.assertIn('PENDING_FULL_COLD_REPLAY',gate['boundary'])
    def test_used_and_pending_open_block_rollover_before_new_activity(self):
        for options in({'used':True},{'pending':True}):
            f=self.f(recover=False,**options);owner,case=self.owner_case(f);n.capture_lost_producer(owner,case);rollover=[]
            with self.subTest(options=options),self.assertRaisesRegex(ValueError,'USED_OR_PENDING'):
                n.require_lost_capture_boundary(owner,case);rollover.append('STARTED')
            self.assertEqual(rollover,[]);self.assertNotIn('g3NativePreActivityBoundary',case)
    def test_exact_native_request_receipt_and_command_schema_required(self):
        f=self.f();raw=n.original_journal(f.store.root,f.capture['oldObservationRef'],'request')
        raw['hostReceivedNs']=99
        f.capture['oldObservationRef']=f.store.receipt('request-product-altered.json',raw)
        with self.assertRaises(ValueError):verify(f)
    def test_final_capture_has_no_full_tar_index_or_p256_replay(self):
        f=self.f();owner,case=self.owner_case(f);n.capture_lost_producer(owner,case);n.require_lost_capture_boundary(owner,case)
        current=new_closed_generation(f);case['native']=SimpleNamespace(probe_generation=2,latest=current.snapshot,last_ref=current.observation)
        d=case['device']
        def command(args,**kw):d.last_command_ref=f.command(args,b'',start=200,end=201);return b''
        d.command=command;d._cold_absence=lambda deadline:f.command(['shell','sh','-c',COLD_ABSENCE_SCRIPT],b'ABSENT\n',start=210,end=211)
        d.export17=lambda *a,**kw:current.export
        with patch.object(n,'native_tar',side_effect=AssertionError('hot full TAR replay')),patch.object(n,'_strict',side_effect=AssertionError('hot root/index replay')):
            q=n.capture_final_interrupted(owner,case)
        self.assertFalse(q['acceptance']);self.assertNotIn('g3NativeProof',case)
        # A real owner is refused until all actors and its SDK physically exit0.
        owner.budget.mock=False;owner.closed=True;owner.guardian_close_result={'normalSDKAndGuardianExitZero':False,'exceptional':False}
        with self.assertRaisesRegex(ValueError,'ALL_ACTORS_AND_SDK_EXIT0'):n.finish_captured_interrupted(owner,case)
        owner.budget.mock=True
        final=n.finish_captured_interrupted(owner,case);self.assertTrue(final['completeG3NativeClosure'])
    def test_guest_source_has_owned_contender_cleanup_actual_unlock_and_next_ordinal(self):
        source=(HERE/'AndroidG3Native.java').read_text()
        self.assertIn('child.destroyForcibly()',source);self.assertIn('child.getOutputStream()',source)
        self.assertIn('CONTENDER_ORPHAN_FORBIDDEN',source);self.assertIn('G3_CONTENDER_STDERR_BASE64=',source)
        self.assertIn('long released=SystemClock.elapsedRealtimeNanos()',source)
        self.assertNotIn('split("\\n").length-1',source)

    def test_external_guard_inode_cannot_be_swapped(self):
        f=self.f();self.fence(f,guardIno=91)
        with self.assertRaises(ValueError):verify(f)
    def test_no_live_helper_fallback_when_source_only_binary_missing(self):
        f=self.f();owner,case=self.owner_case(f);d=G3NativeDevice.__new__(G3NativeDevice);d.serial='emulator-5582';case['device']=d
        owner.manifest['productInputClosure']['pins'].pop('planning/betasimrc02/g3live/native/helper-build.json')
        with patch('aeris_runtime.release_plan_h13.role_for_slot',return_value=('native-restart',{'kind':'native-restart'})):
            with self.assertRaises(ValueError):d.bind_g3_native(owner,case,'2'*32)
        self.assertFalse(hasattr(d,'_g3_binding'))

if __name__=='__main__':unittest.main()
