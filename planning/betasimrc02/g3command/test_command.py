"""Replay real current command methods over fake OS pipes. No Android actor."""
from pathlib import Path
from unittest.mock import patch
import base64
import hashlib
import json
import tempfile
import time
import types
import unittest

from .overlay import HERE, BASE, BEFORE, AFTER, load_overlay, origin_proof, fresh_device_class
from .fixtures import Peer, make, originals, android
from aeris_runtime.once_reader import read_ref


class Replay(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='codex-tmp-command-', dir=HERE)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def device(self, name='case', cls=None, **kwargs):
        return make(self.root/name, cls, **kwargs)

    def test_exact_three_replacements_and_overlay_origins(self):
        before = (BASE/'source/aeris_runtime/android.py').read_bytes()
        after = (HERE/'android.py').read_bytes()
        self.assertEqual(hashlib.sha256(before).hexdigest(), BEFORE)
        self.assertEqual(hashlib.sha256(after).hexdigest(), AFTER)
        self.assertEqual(after, before.replace(b'__name__in(', b'__name__ in ('))
        proof = origin_proof()
        self.assertEqual(proof['tokenChanges'], 3)
        self.assertFalse(proof['actorsAuthorized'])

    def test_real_command_and_private_command_both_capture_originals(self):
        for method in ('command', '_command'):
            with self.subTest(method=method):
                budget, d = self.device(method)
                peer = Peer([(b'0\n', b'', 0)])
                with patch.object(android.subprocess, 'Popen', peer):
                    kwargs = dict(deadline_ns=time.monotonic_ns()+10**9, maximum_bytes=2048)
                    if method == 'command':
                        out = d.command(['shell', 'id', '-u'], **kwargs)
                    else:
                        with budget.operation({'commands': 32768, 'command_receipts': 16384}):
                            out = d._command(['shell', 'id', '-u'], **kwargs)
                self.assertEqual(out, b'0\n')
                o = originals(d)
                self.assertEqual(json.loads(o['argv']), ['/mock/adb', '-s', 'emulator-5582', 'shell', 'id -u'])
                self.assertEqual(o['stdout'], out)
                self.assertEqual(o['stderr'], b'')
                self.assertTrue(o['row']['captureComplete'])
                self.assertIsNone(o['row']['failure'])
                self.assertEqual(d.sequence, 1)
                self.assertEqual(budget.snapshot()['counters']['commands'], 1)
                peer.assert_closed()

    def test_selected_nested_fresh_device_readiness_and_content_reader(self):
        cls = fresh_device_class()
        budget, d = self.device(cls=cls)
        boot = b'11111111-2222-3333-4444-555555555555\n'
        replies = [(b'', b'', 0),
            (b'BOOT:0\nBOOT:1\nPM:package:/system/framework/framework-res.apk\nANDROID_READY\n', b'', 0),
            (boot,b'',0),(b'0\n',b'',0),(b'0\n',b'',0),(boot,b'',0)]
        peer = Peer(replies)
        with patch.object(android.subprocess, 'Popen', peer):
            ref = d.wait_owned_ready(deadline_ns=time.monotonic_ns()+60*10**9)
            d.prepare_content_reader(deadline_ns=time.monotonic_ns()+30*10**9)
        self.assertEqual(cls.__name__, 'Device')
        self.assertIs(cls.command, android.AndroidDevice.command)
        self.assertEqual(d.sequence, 6)
        ready = json.loads(read_ref(d.root, ref))
        self.assertEqual(ready['bootObservations'], 2)
        self.assertFalse(ready['APKInstalled'])
        self.assertFalse(ready['flightAcceptance'])
        prep = json.loads(read_ref(d.root, d.content_reader_preparation))
        self.assertTrue(prep['actualUID0'])
        self.assertEqual(prep['kernelBootUUID'], boot.decode().strip())
        peer.assert_closed()

    def test_source_owned_11_argument_am_uses_8192_argv_bound(self):
        _, d = self.device()
        args = ['shell','am','start','-n',d.APPLICATION_PACKAGE+'/.CockpitActivity',
                '--es','missionAction','BOOTSTRAP','--es','missionRequestBase64','a'*1000]
        peer = Peer([(b'OK\n', b'', 0)])
        with patch.object(android.subprocess, 'Popen', peer):
            self.assertEqual(d.command(args, deadline_ns=time.monotonic_ns()+10**9), b'OK\n')
        self.assertGreater(len(originals(d)['argv']), 512)
        self.assertLess(len(originals(d)['argv']), 8192)
        peer.assert_closed()

    def test_lifecycle_16arg_native_and_g3_use_large_bound(self):
        from aeris_runtime.native17 import AndroidDomain17, ADMIN_ACTION, ADMIN_COMPONENT
        from aeris_runtime.g3_device import G3NativeDevice
        for cls in (AndroidDomain17, G3NativeDevice):
            with self.subTest(cls=cls.__name__):
                _, d = self.device(cls.__name__, cls)
                args = ['shell','am','broadcast','-a',ADMIN_ACTION,'-n',ADMIN_COMPONENT,
                        '--es','requestNonce','a'*32,'--es','operation','PREVIEW','--es',
                        'planBase64',base64.b64encode(b'x'*1800).decode()]
                peer = Peer([(b'Broadcast completed\n', b'', 0)])
                with patch.object(android.subprocess, 'Popen', peer):
                    d.command(args, deadline_ns=time.monotonic_ns()+10**9)
                self.assertGreater(len(originals(d)['argv']), 1024)
                self.assertLess(len(originals(d)['argv']), 8192)
                peer.assert_closed()

    def test_install_authorization_native_classes_zero_transmit(self):
        from aeris_runtime.native17 import AndroidDomain17
        from aeris_runtime.g3_device import G3NativeDevice
        for cls in (AndroidDomain17, G3NativeDevice):
            with self.subTest(cls=cls.__name__):
                _, d = self.device(cls.__name__, cls)
                peer = Peer([])
                with patch.object(android.subprocess, 'Popen', peer):
                    with self.assertRaises(ValueError) as caught:
                        d.command(['install','-r','/mock/unapproved.apk'], deadline_ns=time.monotonic_ns()+10**9)
                self.assertIn('INSTALL17_', str(caught.exception))
                self.assertNotIsInstance(caught.exception, AttributeError)
                self.assertEqual(peer.argv, [])

    def test_fresh_class_readonly_until_real_transport_admits_exact_install(self):
        _, d = self.device(cls=fresh_device_class())
        authorization = d.store.receipt('fixture-install-context.json',
            {'scope':'SYNTHETIC_FRESH_PROTOCOL_CONTEXT_NOT_LIVE_INSTALL_AUTHORITY'})
        d._install_authorization = {'APKPath':'/mock/fresh.apk', 'ref':authorization}
        peer = Peer([(b'Success\n', b'', 0)])
        with patch.object(android.subprocess, 'Popen', peer):
            with self.assertRaisesRegex(ValueError, 'PACKAGE_QA_NOT_FIXED_READ_COMMAND'):
                d.command(['install','-r','/mock/fresh.apk'], deadline_ns=time.monotonic_ns()+10**9)
        self.assertFalse(peer.argv)

    def test_fresh_exact_transport_fixture_install_context_preserved(self):
        _, d = self.device(cls=fresh_device_class())
        args = ['install','-r','/mock/fresh.apk']
        authorization = d.store.receipt('fixture-install-context.json',
            {'scope':'SYNTHETIC_FRESH_TRANSPORT_CONTEXT_NOT_LIVE_INSTALL_AUTHORITY'})
        d._install_authorization = {'APKPath':args[2], 'ref':authorization}
        # The selected nested class itself supplies this one-command envelope;
        # this is fixture protocol data, not a mocked command/bound reader.
        d.fresh_command = (tuple(args), 2048)
        peer=Peer([(b'Success\n',b'',0)])
        with patch.object(android.subprocess,'Popen',peer):
            d.command(args,deadline_ns=time.monotonic_ns()+10**9)
        self.assertEqual(d.last_command['authorizationRef'],authorization)
        self.assertEqual(originals(d)['stdout'],b'Success\n')
        peer.assert_closed()

    def test_original_fault_and_each_single_token_reversion_zero_transmit(self):
        fixed=(HERE/'android.py').read_bytes()
        original=(BASE/'source/aeris_runtime/android.py').read_bytes()
        variants=[('original',original,'command')]
        starts=[];at=0
        while True:
            at=fixed.find(b'__name__ in (',at)
            if at<0:break
            starts.append(at);at+=1
        for index,offset in enumerate(starts):
            reverted=fixed[:offset]+b'__name__in('+fixed[offset+len(b'__name__ in ('):]
            variants.append(('revert'+str(index),reverted,'command'))
        for name,body,method in variants:
            with self.subTest(name=name):
                module=types.ModuleType('aeris_runtime._negative_'+name)
                module.__package__='aeris_runtime'
                module.__file__=str(HERE/('in-memory-negative-'+name+'.py'))
                exec(compile(body,module.__file__,'exec'),vars(module))
                budget,d=self.device(name,module.AndroidDevice);peer=Peer([])
                with patch.object(android.subprocess,'Popen',peer):
                    with self.assertRaisesRegex(AttributeError,'_AndroidDevice__name__in'):
                        d.command(['wait-for-device'],deadline_ns=time.monotonic_ns()+10**9)
                self.assertFalse(peer.argv)
                self.assertIsNone(d.last_command_ref)

    def test_stderr_exit_and_oversize_failures_retain_raw_prefix_and_receipt(self):
        cases = [('stderr', b'partial', b'warning', 0, 'ANDROID_COMMAND_STDERR'),
                 ('exit', b'partial', b'bad', 3, 'ANDROID_COMMAND_EXIT:3'),
                 ('oversize', b'x'*65, b'', 0, 'OVERSIZED_PREFIX')]
        for name, out, err, code, phrase in cases:
            with self.subTest(name=name):
                _, d = self.device(name)
                peer = Peer([(out,err,code)])
                with patch.object(android.subprocess,'Popen',peer):
                    with self.assertRaises(Exception) as caught:
                        d.command(['shell','input','tap','100','100'], deadline_ns=time.monotonic_ns()+10**9, maximum_bytes=64)
                self.assertIn(phrase, str(caught.exception))
                o = originals(d)
                self.assertEqual(o['stdout'], out)
                self.assertEqual(o['stderr'], err)
                self.assertIsNotNone(o['row']['failure'])
                if name=='oversize':self.assertFalse(o['row']['captureComplete'])
                peer.assert_closed()

    def test_timeout_after_os_dispatch_is_failed_not_accepted(self):
        clock=[1_000_000_000]
        _, d=self.device(now=lambda:clock[0])
        peer=Peer([(b'prefix',b'',0)],after_spawn=lambda:clock.__setitem__(0,2_000_000_001))
        with patch.object(android.subprocess,'Popen',peer):
            with self.assertRaisesRegex(TimeoutError,'ANDROID_COMMAND_DEADLINE'):
                d.command(['wait-for-device'],deadline_ns=2_000_000_000)
        self.assertFalse(d.last_command['captureComplete'])
        self.assertEqual(d.last_command['exit'],0)
        self.assertIn('TimeoutError',d.last_command['failure'])
        peer.assert_closed()

    def test_late_200ms_tap_refused_before_popen(self):
        clock=[1_000_000_000];_,d=self.device(now=lambda:clock[0]);calls=[0]
        def check():
            calls[0]+=1
            if calls[0]==2:clock[0]+=201_000_000
        d.live_check=check;peer=Peer([])
        with patch.object(android.subprocess,'Popen',peer):
            with self.assertRaisesRegex(TimeoutError,'NAVIGATION_ACTUAL_DISPATCH200MS'):
                d.command(['shell','input','tap','100','100'],deadline_ns=2_000_000_000,
                          dispatch_deadline_ns=1_200_000_000)
        self.assertFalse(peer.argv)
        self.assertIsNotNone(d.last_command_ref)
        self.assertFalse(d.last_command['captureComplete'])

    def test_unheld_and_overlong_argv_zero_transmit(self):
        _,d=self.device();peer=Peer([])
        with patch.object(android.subprocess,'Popen',peer):
            with self.assertRaisesRegex(ValueError,'UNDECLARED_ANDROID_COMMAND'):
                d.command(['shell','arbitrary'],deadline_ns=time.monotonic_ns()+10**9)
            with self.assertRaisesRegex(ValueError,'ANDROID_SOURCE_ARGV_BOUND:512'):
                d.command(['shell','sha256sum','/'+'x'*600],deadline_ns=time.monotonic_ns()+10**9)
        self.assertFalse(peer.argv)

    def test_mock_budget_cannot_dispatch_real_popen(self):
        _,d=self.device()
        with self.assertRaisesRegex(ValueError,'MOCK_LEDGER_FORBIDS_REAL_ANDROID_ACTOR'):
            d.command(['wait-for-device'],deadline_ns=time.monotonic_ns()+10**9)


if __name__ == '__main__':
    unittest.main()
