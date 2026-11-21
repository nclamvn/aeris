"""Independent selected-core replay. Real mock storage, fake OS pipes only."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import ExitStack
import ast
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import time
import unittest

from planning.betasimrc02.g3command import overlay
A, MANIFEST = overlay.load_overlay()
from aeris_runtime.metadata_budget import MetadataBudget
from aeris_runtime.once_reader import read_ref, read_receipts
from aeris_runtime.native17 import AndroidDomain17, ADMIN_ACTION, ADMIN_COMPONENT
from aeris_runtime.g3_device import G3NativeDevice
from planning.betarc01.diagnostics.package_device01 import ReadOnlyPackageDevice

class Peer:
    def __init__(self, replies, cleanup_fault=False):
        self.replies=list(replies);self.argv=[];self.children=[];self.cleanup_fault=cleanup_fault
    def __call__(self, argv, **kwargs):
        self.argv.append(argv)
        out,err,code=self.replies.pop(0)
        streams=[]
        for b in (out,err):
            r,w=os.pipe();os.write(w,b);os.close(w);streams.append(os.fdopen(r,'rb',buffering=0))
        if self.cleanup_fault:
            file=streams[0]
            class BadClose:
                def fileno(self):return file.fileno()
                @property
                def closed(self):return file.closed
                def close(self):file.close();raise OSError('QA_CLOSE_FAILURE_AFTER_OS_CAPTURE')
            streams[0]=BadClose()
        p=SimpleNamespace(stdout=streams[0],stderr=streams[1],returncode=code,
            poll=lambda:code,wait=lambda **kw:code,terminate=lambda:None,kill=lambda:None)
        self.children.append(p);return p
    def closed(self):return all(p.stdout.closed and p.stderr.closed for p in self.children)

class QA(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='codex-tmp-command-qa-20261109-',dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup);self.path=Path(self.temp.name)
    def make(self,name='case',cls=None,now=time.monotonic_ns):
        p=self.path/name/'evidence/betarc01/m2701';p.mkdir(parents=True)
        b=MetadataBudget(p/'metadata-budget',lambda:{'metadataBytes':0},mock=True,free=lambda:64*2**30)
        # Only mock-only fixture namespace/candidate routing during admit.
        # Genuine Escrow claim/read/write and Budget/OnceStore stay untouched.
        from aeris_runtime import metadata_campaign as campaign,integrated_release
        original=campaign.Escrow;shared=p.parent/'release-g3-reader'
        with ExitStack()as stack:
            stack.enter_context(patch.object(campaign,'Escrow',side_effect=lambda root,release,plan:original(root,release,plan,mock=True)))
            stack.enter_context(patch.object(campaign,'metadata_root',return_value=shared))
            stack.enter_context(patch.object(integrated_release,'metadata_root',return_value=shared))
            stack.enter_context(patch.object(integrated_release,'bound_candidate',return_value=(None,overlay.BASE_SHA,None)))
            b.admit()
        d=(cls or A.AndroidDevice)('/mock/adb','emulator-5582',p/'sessions/qa/android-api',budget=b,observer_tag='AERIS_PRODUCT_STATUS',now=now)
        return b,d
    def row(self,d):
        row=json.loads(read_ref(d.root,d.last_command_ref));self.assertEqual(row,d.last_command)
        self.assertEqual(read_receipts(d.root,'command')[-1],row)
        return row
    def test_exact_derivation_and_inheritance_of_selected_classes(self):
        before=(overlay.BASE/'source/aeris_runtime/android.py').read_bytes();after=(overlay.HERE/'android.py').read_bytes()
        self.assertEqual(before.count(b'__name__in('),3);self.assertEqual(after,before.replace(b'__name__in(',b'__name__ in ('))
        self.assertEqual(hashlib.sha256(before).hexdigest(),overlay.BEFORE)
        for cls in (AndroidDomain17,G3NativeDevice,ReadOnlyPackageDevice,overlay.fresh_device_class()):
            self.assertIn(A.AndroidDevice,cls.__mro__)
            self.assertIs(cls.command,A.AndroidDevice.command);self.assertIs(cls._command,A.AndroidDevice._command)
        proof=overlay.origin_proof();self.assertFalse(proof['actorsAuthorized'])
        for n,v in proof['runtimeModules'].items():
            p=overlay.ROOT/v['path'];self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),v['sha256'])
            if n!='aeris_runtime.android':self.assertTrue(p.is_relative_to(overlay.BASE/'source'))
    def test_overlay_is_rejected_by_original_live_module_origin_gate(self):
        from aeris_runtime.entry import module_origin_receipt
        with self.assertRaisesRegex(RuntimeError,'ACTIVE_OR_CACHED_RUNTIME_ORIGIN:aeris_runtime.android'):
            module_origin_receipt(overlay.BASE)
    def test_cached_foreign_android_subclass_is_rejected_not_replaced(self):
        import aeris_runtime.native17 as native
        class ForeignBase:
            def command(self,*a,**k):pass
            def _command(self,*a,**k):pass
        stale=type('AndroidDomain17',(ForeignBase,),{'__module__':native.__name__})
        original=native.AndroidDomain17
        with patch.object(native,'AndroidDomain17',stale):
            with self.assertRaisesRegex(ValueError,'MIXED_ANDROID_SUBCLASS'):
                overlay.load_overlay()
            self.assertIs(native.AndroidDomain17,stale)
        self.assertIs(native.AndroidDomain17,original)
    def test_unrepaired_selected_source_reproduces_exact_failure_zero_transmit(self):
        p=overlay.BASE/'source/aeris_runtime/android.py';name='aeris_runtime.qa_unrepaired_android'
        spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
        self.addCleanup(sys.modules.pop,name,None)
        for method in ('command','_command'):
            b,d=self.make(method,m.AndroidDevice);peer=Peer([])
            with patch.object(m.subprocess,'Popen',peer):
                with self.assertRaisesRegex(AttributeError,'_AndroidDevice__name__in'):
                    if method=='command':d.command(['wait-for-device'],deadline_ns=time.monotonic_ns()+10**9)
                    else:
                        with b.operation({'commands':32768,'command_receipts':16384}):d._command(['wait-for-device'],deadline_ns=time.monotonic_ns()+10**9,maximum_bytes=64)
            self.assertFalse(peer.argv);self.assertEqual(d.sequence,0);self.assertIsNone(d.last_command_ref)
    def test_all_three_corrected_sites_execute_and_original_receipt_survives(self):
        _,d=self.make();peer=Peer([(b'0\n',b'',0)]);seen=set();filename=str(overlay.HERE/'android.py')
        def trace(frame,event,arg):
            if event=='line'and frame.f_code.co_filename==filename:seen.add(frame.f_lineno)
            return trace
        previous=sys.gettrace()
        try:
            sys.settrace(trace)
            with patch.object(A.subprocess,'Popen',peer):out=d.command(['shell','id','-u'],deadline_ns=time.monotonic_ns()+10**9)
        finally:sys.settrace(previous)
        self.assertTrue({81,87,102}.issubset(seen));r=self.row(d)
        self.assertEqual(read_ref(d.root,r['argvRef']),b'["/mock/adb","-s","emulator-5582","shell","id -u"]')
        self.assertEqual(read_ref(d.root,r['stdoutRef']),out);self.assertEqual(read_ref(d.root,r['stderrRef']),b'')
        self.assertEqual(r['exit'],0);self.assertTrue(r['captureComplete']);self.assertIsNone(r['failure']);self.assertTrue(peer.closed())
    def test_real_private_command_core_is_not_bypassed(self):
        b,d=self.make();peer=Peer([(b'',b'',0)])
        with patch.object(A.subprocess,'Popen',peer),b.operation({'commands':32768,'command_receipts':16384}):
            self.assertEqual(d._command(['wait-for-device'],deadline_ns=time.monotonic_ns()+10**9,maximum_bytes=64),b'')
        r=self.row(d);self.assertEqual(d.sequence,1);self.assertEqual(b.snapshot()['counters']['commands'],1)
        self.assertEqual(json.loads(read_ref(d.root,r['argvRef'])),['/mock/adb','-s','emulator-5582','wait-for-device'])
    def test_real_fresh_nested_class_readiness_and_uid_originals(self):
        cls=overlay.fresh_device_class();_,d=self.make(cls=cls);boot=b'11111111-2222-3333-4444-555555555555\n'
        peer=Peer([(b'',b'',0),(b'BOOT:0\nBOOT:1\nPM:package:/system/a\nANDROID_READY\n',b'',0),(boot,b'',0),(b'0\n',b'',0),(b'0\n',b'',0),(boot,b'',0)])
        with patch.object(A.subprocess,'Popen',peer):
            ready=d.wait_owned_ready(deadline_ns=time.monotonic_ns()+60*10**9)
            d.prepare_content_reader(deadline_ns=time.monotonic_ns()+30*10**9)
        q=json.loads(read_ref(d.root,ready));self.assertEqual(q['serial'],'emulator-5582');self.assertFalse(q['flightAcceptance']);self.assertFalse(q['APKInstalled'])
        self.assertEqual(d.sequence,6);self.assertEqual(len(read_receipts(d.root,'command')),6);self.assertTrue(json.loads(read_ref(d.root,d.content_reader_preparation))['actualUID0']);self.assertTrue(peer.closed())
    def test_native17_and_g3_install_authorization_still_deny_zero_transmit(self):
        for cls in (AndroidDomain17,G3NativeDevice):
            for method in ('command','_command'):
                b,d=self.make(cls.__name__+method,cls);peer=Peer([])
                with patch.object(A.subprocess,'Popen',peer):
                    with self.assertRaisesRegex(ValueError,'INSTALL17_'):
                        if method=='command':d.command(['install','-r','/mock/unauthorized.apk'],deadline_ns=time.monotonic_ns()+10**9)
                        else:
                            with b.operation({'commands':32768,'command_receipts':16384}):d._command(['install','-r','/mock/unauthorized.apk'],deadline_ns=time.monotonic_ns()+10**9,maximum_bytes=64)
                self.assertFalse(peer.argv);self.assertEqual(d.sequence,0);self.assertIsNone(d.last_command_ref)
    def test_malformed_lifecycle_is_rejected_by_real_native_boundary(self):
        _,d=self.make(cls=AndroidDomain17);peer=Peer([])
        args=['shell','am','broadcast','-a',ADMIN_ACTION,'-n',ADMIN_COMPONENT,'--es','requestNonce','NOT_HEX','--es','operation','PREVIEW','--es','planBase64','eA==']
        with patch.object(A.subprocess,'Popen',peer):
            with self.assertRaisesRegex(ValueError,'EXACT_ADMIN_ARGUMENTS'):d.command(args,deadline_ns=time.monotonic_ns()+10**9)
        self.assertFalse(peer.argv);self.assertEqual(d.sequence,0)
    def test_nonzero_and_stderr_remain_failed_full_original_captures(self):
        for name,out,err,code in [('exit',b'prefix',b'bad',7),('stderr',b'prefix',b'warning',0)]:
            _,d=self.make(name);peer=Peer([(out,err,code)])
            with patch.object(A.subprocess,'Popen',peer):
                with self.assertRaises(RuntimeError):d.command(['wait-for-device'],deadline_ns=time.monotonic_ns()+10**9,maximum_bytes=64)
            r=self.row(d);self.assertEqual(read_ref(d.root,r['stdoutRef']),out);self.assertEqual(read_ref(d.root,r['stderrRef']),err)
            self.assertEqual(r['exit'],code);self.assertTrue(r['captureComplete']);self.assertIsNotNone(r['failure']);self.assertTrue(peer.closed())
    def test_oversize_is_failed_prefix_not_lossless_acceptance(self):
        _,d=self.make();peer=Peer([(b'x'*66,b'',0)])
        with patch.object(A.subprocess,'Popen',peer):
            with self.assertRaisesRegex(ValueError,'OVERSIZED_PREFIX'):d.command(['wait-for-device'],deadline_ns=time.monotonic_ns()+10**9,maximum_bytes=64)
        r=self.row(d);self.assertFalse(r['captureComplete']);self.assertIsNotNone(r['failure']);self.assertEqual(len(read_ref(d.root,r['stdoutRef'])),65);self.assertTrue(peer.closed())
    def test_late_ui_deadline_does_not_create_fake_transmission(self):
        clock=[1_000_000_000];_,d=self.make(now=lambda:clock[0]);calls=[0];peer=Peer([])
        def guard():
            calls[0]+=1
            if calls[0]==2:clock[0]+=201_000_000
        d.live_check=guard
        with patch.object(A.subprocess,'Popen',peer):
            with self.assertRaisesRegex(TimeoutError,'NAVIGATION_ACTUAL_DISPATCH200MS'):
                d.command(['shell','input','tap','100','100'],deadline_ns=2_000_000_000,dispatch_deadline_ns=1_200_000_000)
        self.assertFalse(peer.argv);r=self.row(d);self.assertIsNone(r['exit']);self.assertFalse(r['captureComplete']);self.assertIn('TimeoutError',r['failure'])
    def test_mock_budget_forbids_unpatched_real_popen(self):
        _,d=self.make()
        with self.assertRaisesRegex(ValueError,'MOCK_LEDGER_FORBIDS_REAL_ANDROID_ACTOR'):d.command(['wait-for-device'],deadline_ns=time.monotonic_ns()+10**9)
        self.assertEqual(d.sequence,0);self.assertIsNone(d.last_command_ref)
    def test_cleanup_failure_never_claims_complete_accepted_command(self):
        b,d=self.make();peer=Peer([(b'0\n',b'',0)],cleanup_fault=True)
        with patch.object(A.subprocess,'Popen',peer):
            with self.assertRaisesRegex(OSError,'QA_CLOSE_FAILURE'):d.command(['shell','id','-u'],deadline_ns=time.monotonic_ns()+10**9)
        r=self.row(d);self.assertFalse(r['captureComplete']);self.assertIn('OSError',r['failure']);self.assertTrue(peer.closed());self.assertEqual(b.snapshot()['failureRecords'],1);self.assertTrue(list(b.root.glob('failure-*.json')))

if __name__=='__main__':unittest.main()
