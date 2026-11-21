"""Actual overlay methods with explicit fake OS/dependency boundaries only.

Fixtures create only fresh lock files under this directory. No Popen invoked
here is the real Popen; no source candidate, SDK, AVD or actor is activated.
"""
import ast
from contextlib import contextmanager
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('fixture_fence_component', HERE.parent / 'fence_component.py')
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)


class FakeBudget:
    """Boundary data, explicitly not real budget admission or actor authority."""
    def __init__(self, *, mock=False, fence=None):
        self.mock = mock
        self.fence = fence
        self.root = Path('/fixture-not-written/metadata-budget')
        self.evidence = self.root.parent
        self.events = []
        self.phase = 'LIVE'
        self.on_reserve = lambda: None
        self.release_error = None

    def require_real_actor(self):
        self.events.append(('require',))

    def tick(self, name):
        self.events.append(('tick', name))

    def reserve_lease(self, claim):
        self.events.append(('reserve', claim))
        self.on_reserve()
        return 'owned-fixture-lease'

    def release_lease(self, lease):
        self.events.append(('release', lease))
        if self.release_error:
            raise self.release_error

    def bind_lease_child(self, lease, pid):
        self.events.append(('bind', lease, pid))

    @contextmanager
    def use_lease(self, lease):
        yield

    def append_json(self, owner, path, value, **kw):
        self.events.append(('append', owner, str(path), kw))
        raw = encoded(value)
        return {'bytes': len(raw), 'sha256': 'a' * 64}

    def metadata_phase(self):
        return self.phase

    def begin_failure_drain(self, primary):
        self.events.append(('failed', type(primary).__name__))
        self.phase = 'FAILURE_DRAIN'

    def failure(self, primary):
        self.begin_failure_drain(primary)


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


class FakeOutput:
    def __init__(self, budget, owner, process, paths, **kw):
        self.failure_root = budget.evidence / 'observer'
        self.normal_closes = 0
        self.failed_closes = 0

    def close(self):
        self.normal_closes += 1
        return {'captureComplete': True}

    def close_failed(self):
        self.failed_closes += 1
        return {'captureComplete': True, 'failureDrain': True}


class FakeProcess:
    pid = 123456
    args = ['FIXTURE_NOT_EXECUTED']
    returncode = 0

    def wait(self, timeout=None):
        return 0


class PropagationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='codex-tmp-propagation-', dir=HERE)
        self.root = Path(self.temp.name)
        paths = [self.root / 'ledger.lock', self.root / 'escrow.lock']
        for p in paths:
            p.touch(mode=0o600)
        self.supervisor = F.SupervisorFence.acquire(*map(str, paths),
            expected=[F.observe_lock(str(p)) for p in paths])
        self.calls = []
        self.extra_fds = []
        package = types.ModuleType('propagation_fixture')
        package.__path__ = []
        metadata = types.ModuleType('propagation_fixture.metadata_budget')
        metadata.MetadataBudget = FakeBudget
        metadata.encoded = encoded
        outputs = types.ModuleType('propagation_fixture.owned_output')
        outputs.OwnedOutput = FakeOutput
        duration = types.ModuleType('propagation_fixture.mission16')
        duration.nominal_duration = lambda slot, seconds: seconds
        self.module_patch = patch.dict(sys.modules, {
            package.__name__: package, metadata.__name__: metadata,
            outputs.__name__: outputs, duration.__name__: duration})
        self.module_patch.start()

    def tearDown(self):
        try:
            self.supervisor.close()
            for fd in self.extra_fds:
                try:
                    os.close(fd)
                except OSError:
                    pass
        finally:
            self.module_patch.stop()
            self.temp.cleanup()

    def spawn(self, argv, **kw):
        self.calls.append((argv, kw))
        return FakeProcess()

    def load(self, name):
        path = HERE / (name + '.py')
        tree = ast.parse(path.read_bytes(), str(path))
        # Only dependency-boundary imports are substituted. Actual overlay
        # functions/classes and their internal relative imports remain intact.
        tree.body = [n for n in tree.body if not (
            isinstance(n, ast.ImportFrom) and (n.level or (n.module or '').startswith('pilot.')))]
        mod = types.ModuleType('propagation_fixture.' + name)
        mod.__file__ = str(path)
        mod.__package__ = 'propagation_fixture'
        mod.__dict__.update(MetadataBudget=FakeBudget, encoded=encoded,
            OwnedOutput=FakeOutput, load=lambda *a: {}, repository=lambda: self.root,
            finish_cleanup=lambda *a: None, CAP=1, ARTIFACT_CAP=1,
            METADATA_CAP=1, sha=lambda p: 'fixture', DiskGuard=object,
            canonical=lambda v: json.dumps(v, sort_keys=True).encode(),
            Campaign=object, case_budget=lambda *a: {}, campaign_budget=lambda: {},
            host_power=lambda: None)
        sys.modules[mod.__name__] = mod
        exec(compile(tree, str(path), 'exec', dont_inherit=True), mod.__dict__)
        self.addCleanup(lambda: sys.modules.pop(mod.__name__, None))
        return mod

    def budget(self, **kw):
        return FakeBudget(fence=self.supervisor, **kw)

    def test_diagnostic_forwards_same_fds_and_source_environment(self):
        m = self.load('diagnostic_job')
        b = self.budget()
        job = m.DiagnosticJob(b, self.root / 'diagnostics/guardian-process', spawn=self.spawn)
        with patch.dict(os.environ, {'SOURCE_PROFILE_MARKER': 'fixture'}):
            job.start(['PYTHON_GUARDIAN_FIXTURE_NOT_EXECUTED'])
        _, kw = self.calls[0]
        self.assertEqual(kw['pass_fds'], (*self.supervisor.locks, self.supervisor.read))
        self.assertNotIn(self.supervisor.write, kw['pass_fds'])
        self.assertEqual(kw['env']['SOURCE_PROFILE_MARKER'], 'fixture')
        self.assertEqual(json.loads(kw['env'][F.ENV_KEY])['locks'], self.supervisor.originals)
        self.assertTrue(kw['start_new_session'])
        self.supervisor.check_ingress()

    def test_diagnostic_real_missing_fence_before_counter(self):
        m = self.load('diagnostic_job')
        b = FakeBudget(fence=None)
        job = m.DiagnosticJob(b, self.root, spawn=self.spawn)
        with self.assertRaises(AttributeError):
            job.start(['NOT_EXECUTED'])
        self.assertEqual(b.events, [])
        self.assertEqual(self.calls, [])

    def test_diagnostic_eof_before_reservation(self):
        m = self.load('diagnostic_job')
        self.supervisor.close_signal()
        b = self.budget()
        with self.assertRaises(F.FenceError):
            m.DiagnosticJob(b, self.root, spawn=self.spawn).start(['NOT_EXECUTED'])
        self.assertEqual(b.events, [])
        self.assertEqual(self.calls, [])

    def test_diagnostic_eof_between_reserve_and_spawn_retains_primary(self):
        m = self.load('diagnostic_job')
        b = self.budget()
        b.on_reserve = self.supervisor.close_signal
        b.release_error = RuntimeError('FIXTURE_CANCEL_UNCERTAIN')
        job = m.DiagnosticJob(b, self.root, spawn=self.spawn)
        with self.assertRaises(F.FenceError) as error:
            job.start(['NOT_EXECUTED'])
        self.assertIn('RESERVATION_RETAINED', str(error.exception.__notes__))
        self.assertEqual(job.lease, 'owned-fixture-lease')
        self.assertIsNone(job.process)
        self.assertEqual(self.calls, [])

    def test_diagnostic_eof_before_normal_close_uses_failure_receipt(self):
        m = self.load('diagnostic_job')
        b = self.budget()
        job = m.DiagnosticJob(b, self.root / 'diagnostics/guardian-process', spawn=self.spawn)
        job.start(['NOT_EXECUTED'])
        self.supervisor.close_signal()
        result = job.wait(time.monotonic_ns() + 1_000_000_000)
        self.assertTrue(result['failureDrain'])
        self.assertFalse(result['leaseReleased'])
        self.assertEqual(job.output.normal_closes, 0)
        self.assertEqual(job.output.failed_closes, 1)

    def bind_failure_job(self):
        m = self.load('diagnostic_job')
        b = self.budget()
        def fail_bind(lease, pid):
            self.supervisor.close_signal()
            self.supervisor.check_ingress()
        b.bind_lease_child = fail_bind
        job = m.DiagnosticJob(b, self.root / 'diagnostics/guardian-process', spawn=self.spawn)
        with self.assertRaises(F.FenceError) as error:
            job.start(['FAKE_POST_POPEN_BIND_FAILURE'])
        self.assertIs(job.start_failure, error.exception)
        self.assertIsNotNone(job.process)
        self.assertIsNone(job.output)
        self.assertEqual(job.lease, 'owned-fixture-lease')
        return job, b, error.exception

    def test_diagnostic_postspawn_bind_failure_is_truthfully_uncaptured(self):
        job, b, primary = self.bind_failure_job()
        result = job.wait(time.monotonic_ns()+1_000_000_000)
        self.assertEqual(result['captureFailure'], type(primary).__name__+':'+str(primary)[:192])
        self.assertFalse(result['normalCloseQualified'])
        self.assertFalse(result['leaseReleased'])
        self.assertEqual(result['pendingLease'], 'owned-fixture-lease')
        capture = result['capture']
        self.assertFalse(capture['captureComplete'])
        self.assertTrue(capture['IOOutcomeUnknown'])
        self.assertFalse(capture['originalPipeBytesKnown'])
        for name in ('stdout', 'stderr'):
            self.assertFalse(capture[name]['captureComplete'])
            self.assertFalse(capture[name]['EOFProven'])
            self.assertIsNone(capture[name]['bytesRetained'])
            self.assertIsNone(capture[name]['sha256'])
        disposition = result['ownedProcessDisposition']
        self.assertEqual(disposition['actualPID'], job.process.pid)
        self.assertEqual(disposition['waitReturnedExit'], 0)
        self.assertFalse(disposition['allDescendantsGone'])
        self.assertFalse(disposition['stdoutEOFProven'])
        self.assertFalse(any(e[0]=='release' for e in b.events))

    def test_diagnostic_capture_constructor_failure_still_tracks_process(self):
        m = self.load('diagnostic_job')
        b = self.budget()
        primary = RuntimeError('FIXTURE_CAPTURE_CONSTRUCTOR_IO_UNKNOWN')
        def fail_constructor(*a, **kw):
            raise primary
        m.OwnedOutput = fail_constructor
        job = m.DiagnosticJob(b, self.root / 'diagnostics/guardian-process', spawn=self.spawn)
        with self.assertRaises(RuntimeError) as got:
            job.start(['FAKE_ONLY'])
        self.assertIs(got.exception, primary)
        result = job.wait(time.monotonic_ns()+1_000_000_000)
        self.assertFalse(result['capture']['captureComplete'])
        self.assertIsNone(job.output)
        self.assertFalse(result['leaseReleased'])

    def test_diagnostic_uncaptured_receipt_failure_keeps_start_primary(self):
        job, b, primary = self.bind_failure_job()
        def fail_receipt(*a, **kw):
            raise OSError('FIXTURE_RECEIPT_IO_FAILED')
        b.append_json = fail_receipt
        with self.assertRaises(F.FenceError) as got:
            job.wait(time.monotonic_ns()+1_000_000_000)
        self.assertIs(got.exception, primary)
        self.assertIs(job.wait_failure, primary)
        self.assertIn('RECEIPT_UNDURABLE', str(primary.__notes__))
        self.assertIsNone(job.result)
        self.assertEqual(job.lease, 'owned-fixture-lease')

    def test_diagnostic_wait_failure_keeps_start_primary_exit_unproven(self):
        job, b, primary = self.bind_failure_job()
        def fail_wait(**kw):
            raise TimeoutError('FIXTURE_PROCESS_NOT_PROVEN_EXITED')
        job.process = types.SimpleNamespace(pid=123456, wait=fail_wait)
        with self.assertRaises(F.FenceError) as got:
            job.wait(time.monotonic_ns()+1_000_000_000)
        self.assertIs(got.exception, primary)
        self.assertIn('EXIT_UNPROVEN', str(primary.__notes__))
        self.assertIsNone(job.result)
        self.assertFalse(any(e[0]=='release' for e in b.events))

    def test_explicit_mock_has_no_real_actor_or_fd_claim(self):
        m = self.load('diagnostic_job')
        b = FakeBudget(mock=True)
        m.DiagnosticJob(b, self.root, spawn=self.spawn).start(['FAKE_ONLY'])
        self.assertNotIn('pass_fds', self.calls[0][1])
        self.assertNotIn(('require',), b.events)

    def resource(self, name='backend', *, scene=False, b=None):
        m = self.load('resources')
        b = b or self.budget()
        obj = m.OwnedResources(self.root, 'fixture', self.root / 'raw-processes',
                               spawn=self.spawn, budget=b)
        if scene:
            read, write = os.pipe()
            self.extra_fds.extend((read, write))
            obj.scene_pipe = {'writeFD': write, 'backendDispatched': False,
                'reader': types.SimpleNamespace(source_binding={'fixture': True}, context={'run': 'fixture'})}
        return obj, b

    def test_backend_scene_only_and_host_fence_stays_held(self):
        obj, b = self.resource(scene=True)
        scene = obj.scene_pipe['writeFD']
        with patch.dict(os.environ, {F.ENV_KEY: 'DO_NOT_PROPAGATE_TO_RAW'}):
            obj.start('backend', ['RAW_FIXTURE_NOT_EXECUTED'],
                      deadline_ns=time.monotonic_ns()+1_000_000_000, candidate_python=True,
                      env={'SOURCE_MARKER': 'raw'})
        kw = self.calls[0][1]
        self.assertEqual(kw['pass_fds'], (scene,))
        self.assertNotIn(F.ENV_KEY, kw['env'])
        self.assertEqual(kw['env']['SOURCE_MARKER'], 'raw')
        self.assertIsNone(obj.scene_pipe['writeFD'])
        self.extra_fds.remove(scene)
        with self.assertRaises(OSError):
            os.fstat(scene)
        self.supervisor.check_ingress()

    def test_docker_raw_child_has_no_darwin_metadata_fd_claim(self):
        obj, b = self.resource()
        with patch.dict(os.environ, {F.ENV_KEY: 'DO_NOT_PROPAGATE_TO_CONTAINER'}):
            obj.start('ap', ['DOCKER_FIXTURE_NOT_EXECUTED'], deadline_ns=time.monotonic_ns()+1_000_000_000)
        self.assertNotIn('pass_fds', self.calls[0][1])
        self.assertNotIn(F.ENV_KEY, self.calls[0][1]['env'])
        self.supervisor.check_ingress()

    def test_resources_missing_fence_before_counters(self):
        b = FakeBudget(fence=None)
        obj, b = self.resource(b=b)
        with self.assertRaises(AttributeError):
            obj.start('backend', ['NOT_EXECUTED'], deadline_ns=time.monotonic_ns()+1_000_000_000)
        self.assertEqual(b.events, [])
        self.assertEqual(self.calls, [])

    def test_resources_eof_at_dispatch_does_not_spawn(self):
        obj, b = self.resource()
        b.on_reserve = self.supervisor.close_signal
        with self.assertRaises(F.FenceError):
            obj.start('backend', ['NOT_EXECUTED'], deadline_ns=time.monotonic_ns()+1_000_000_000)
        self.assertEqual(self.calls, [])
        self.assertEqual(obj.children, {})

    def test_guardian_supplied_real_budget_checks_before_namespace(self):
        m = self.load('emulator')
        self.supervisor.close_signal()
        b = self.budget()
        target = self.root / 'm4801/guardian'
        with self.assertRaises(F.FenceError):
            m.run({}, target, 'NOT_OPENED', None, seconds=180, budget=b)
        self.assertFalse(target.exists())
        self.assertEqual(b.events, [])

    def test_guardian_real_missing_fence_before_namespace(self):
        m = self.load('emulator')
        b = FakeBudget(fence=None)
        with self.assertRaises(AttributeError):
            m.run({}, self.root / 'never-created', 'NOT_OPENED', None, seconds=180, budget=b)
        self.assertEqual(b.events, [])

    def test_adb_setup_eof_before_campaign_or_executable(self):
        m = self.load('emulator')
        self.supervisor.close_signal()
        m.capture_command = lambda *a, **kw: self.fail('REAL_CAPTURE_FORBIDDEN')
        metadata = sys.modules['propagation_fixture.metadata_budget']
        metadata.capture_command = m.capture_command
        campaign = types.SimpleNamespace(check=lambda: self.fail('CAMPAIGN_AFTER_EOF'))
        with self.assertRaises(F.FenceError):
            m.prepare_adb_server('/NOT_AN_ADB_EXECUTABLE', self.budget(), self.root, campaign)

    def test_sdk_dispatch_boundary_strips_descriptor_no_fd_transfer(self):
        # Execute the exact source statements from lease through SDK Popen,
        # with only the OS process boundary replaced. Not a full Guardian run.
        path = HERE / 'emulator.py'
        tree = ast.parse(path.read_bytes(), str(path))
        run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'run')
        blocks = [n.body for n in ast.walk(run) if isinstance(n, ast.Try)]
        def assigns(n, name):
            return isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)
        block = next(b for b in blocks if any(assigns(n, 'console_lease') for n in b))
        first = next(i for i,n in enumerate(block) if assigns(n, 'console_lease'))
        last = next(i for i,n in enumerate(block) if assigns(n, 'child'))
        boundary = ast.Module(body=block[first:last+1], type_ignores=[])
        b = self.budget()
        g = {'budget': b, 'os': os, 'avd': self.root/'profile.avd', 'sdk': self.root/'sdk',
             'spec': {'ANDROID_USER_HOME': str(self.root/'android')},
             'health': types.SimpleNamespace(check=lambda: None, barrier=lambda: None),
             'subprocess': types.SimpleNamespace(Popen=self.spawn, PIPE=-1, STDOUT=-2),
             'argv': ['SDK_FIXTURE_NOT_EXECUTED']}
        with patch.dict(os.environ, {F.ENV_KEY: 'MUST_NOT_REACH_QEMU'}):
            exec(compile(boundary, str(path), 'exec'), g)
        kw = self.calls[0][1]
        self.assertNotIn(F.ENV_KEY, kw['env'])
        self.assertNotIn('pass_fds', kw)
        self.assertEqual(kw['env']['ANDROID_SDK_ROOT'], str(self.root/'sdk'))
        self.supervisor.check_ingress()


if __name__ == '__main__':
    unittest.main(verbosity=2)
