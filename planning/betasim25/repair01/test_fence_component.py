"""Owned OS fixtures only. No old project lock, actor, SDK or runtime access."""
import errno
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import select
import signal
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('fence_component', HERE / 'fence_component.py')
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)


def receive(fd, maximum=512):
    if not select.select([fd], [], [], 5)[0]:
        raise AssertionError('FIXTURE_CHILD_RESPONSE_TIMEOUT')
    raw = os.read(fd, maximum)
    if not raw:
        raise AssertionError('FIXTURE_CHILD_UNEXPECTED_EOF')
    return raw


class FenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='codex-tmp-fence-', dir=HERE)
        self.root = Path(self.temp.name)
        self.paths = [self.root / 'ledger.lock', self.root / 'escrow.lock']
        for p in self.paths:
            p.touch(mode=0o600)
        self.expected = [F.observe_lock(str(p)) for p in self.paths]
        self.fence = None

    def tearDown(self):
        try:
            if self.fence is not None:
                self.fence.close()
        finally:
            self.temp.cleanup()

    def acquire(self):
        self.fence = F.SupervisorFence.acquire(*map(str, self.paths), expected=self.expected)
        return self.fence

    def child(self, operation):
        read, write = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(read)
            try:
                result = operation()
                os.write(write, b'OK:' + str(result).encode()[:400])
                os._exit(0)
            except BaseException as e:
                os.write(write, b'FAIL:' + type(e).__name__.encode() + b':' + str(e).encode()[:350])
                os._exit(1)
        os.close(write)
        try:
            raw = receive(read)
            _, status = os.waitpid(pid, 0)
            self.assertEqual(status, 0, raw)
            self.assertTrue(raw.startswith(b'OK:'), raw)
            return raw
        finally:
            os.close(read)
            try:
                os.kill(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
            except (ProcessLookupError, ChildProcessError):
                pass

    def test_pair_acquire_and_kwargs_exclude_write_end(self):
        s = self.acquire()
        kw = s.spawn_kwargs()
        self.assertEqual(kw['pass_fds'], (*s.locks, s.read))
        self.assertNotIn(s.write, kw['pass_fds'])
        d = json.loads(kw['env'][F.ENV_KEY])
        self.assertEqual(d['locks'], self.expected)
        self.assertFalse(os.get_inheritable(s.write))

    def test_supervisor_merges_exact_source_environment(self):
        s = self.acquire()
        kw = s.spawn_kwargs({'AERIS_SOURCE_ONLY': 'fixture', F.ENV_KEY: 'stale'})
        self.assertEqual(set(kw['env']), {'AERIS_SOURCE_ONLY', F.ENV_KEY, F.NODE_ENV_KEY})
        self.assertEqual(kw['env']['AERIS_SOURCE_ONLY'], 'fixture')
        self.assertEqual(json.loads(kw['env'][F.ENV_KEY])['lockFDs'], s.locks)
        self.assertNotIn(s.write, kw['pass_fds'])

    def test_node_export_keeps_all_stat_values_exact_decimal_strings(self):
        s = self.acquire()
        data = json.loads(s.spawn_kwargs({})['env'][F.NODE_ENV_KEY])
        for original, row in zip(s.originals, data['locks']):
            for key, value in original.items():
                self.assertEqual(row[key], str(value) if type(value) is int else value)
        self.assertEqual(data['readIdentity'], {k: str(v) for k, v in s.read_identity.items()})
        self.assertEqual(data['writeIdentity'], {k: str(v) for k, v in s.write_identity.items()})
        self.assertTrue(all(type(v) is int for v in [data['supervisorPID'], data['readFD'], *data['lockFDs']]))

    def test_supervisor_refuses_blocking_read_before_any_read_call(self):
        s = self.acquire()
        os.set_blocking(s.read, True)
        try:
            with self.assertRaisesRegex(F.FenceError, 'NONBLOCKING'):
                s.spawn_kwargs({})
        finally:
            os.set_blocking(s.read, False)

    def test_inherited_writer_forwards_same_fds_and_environment(self):
        s = self.acquire()
        def operation():
            w = s.writer_after_fork()
            kw = w.spawn_kwargs({'SOURCE_MARKER': 'held'})
            self.assertEqual(kw['pass_fds'], (*w.descriptor['lockFDs'], w.descriptor['readFD']))
            self.assertEqual(kw['env']['SOURCE_MARKER'], 'held')
            self.assertEqual(json.loads(kw['env'][F.ENV_KEY]), w.descriptor)
            w.close()
            return 'SAME_OFD_FORWARD_ONLY'
        self.child(operation)

    def test_inherited_forwarding_refused_after_eof(self):
        s = self.acquire()
        s.close_signal()
        def operation():
            w = s.writer_after_fork()
            try:
                with self.assertRaisesRegex(F.FenceError, 'SUPERVISOR_EOF'):
                    w.spawn_kwargs({'SOURCE_MARKER': 'held'})
            finally:
                w.close()
            return 'NO_DISPATCH_AFTER_EOF'
        self.child(operation)

    def test_missing_lock_not_created(self):
        self.paths[0].unlink()
        with self.assertRaises(FileNotFoundError):
            self.acquire()
        self.assertFalse(self.paths[0].exists())

    def test_wrong_inode_rejected(self):
        self.paths[0].unlink()
        self.paths[0].touch()
        # Inode recycling is possible: modifying mode also makes identity wrong.
        self.paths[0].chmod(0o644)
        with self.assertRaises(F.FenceError):
            self.acquire()

    def test_symlink_lock_rejected(self):
        self.paths[0].unlink()
        self.paths[0].symlink_to(self.paths[1])
        with self.assertRaises(OSError):
            self.acquire()

    def test_symlink_parent_rejected(self):
        alias = self.root / 'alias'
        alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(OSError):
            F.observe_lock(str(alias / 'escrow.lock'))

    def test_hardlink_rejected(self):
        os.link(self.paths[0], self.root / 'alias.lock')
        with self.assertRaises(F.FenceError):
            self.acquire()

    def test_nonempty_lock_rejected(self):
        self.paths[0].write_bytes(b'x')
        with self.assertRaises(F.FenceError):
            self.acquire()

    def test_second_supervisor_busy(self):
        self.acquire()
        with self.assertRaises(F.FenceError):
            F.SupervisorFence.acquire(*map(str, self.paths), expected=self.expected)

    def test_lost_lock_refused_not_silently_reacquired(self):
        s = self.acquire()
        def operation():
            w = s.writer_after_fork()
            # Deliberate fixture-only fault. Production code never LOCK_UN.
            fcntl.flock(w.descriptor['lockFDs'][0], fcntl.LOCK_UN)
            try:
                with self.assertRaisesRegex(F.FenceError, 'OLD_LOCK_NOT_HELD'):
                    w.check_ingress()
                with self.assertRaisesRegex(F.FenceError, 'PERMANENTLY_REVOKED'):
                    w.check_ingress()
            finally:
                w.close()
            return 'LOST_LOCK_NEVER_REACQUIRED'
        self.child(operation)

    def test_inherited_writer_and_duplicate_fds_valid(self):
        s = self.acquire()
        def operation():
            w = s.writer_after_fork()
            w.check_ingress()
            exposed = w.descriptor
            exposed['lockFDs'][0] = 99999
            exposed['locks'][0]['ino'] = 0
            w.check_ingress()  # Inspection data cannot mutate holder proof.
            d = dict(w.descriptor)
            d['lockFDs'] = [os.dup(x) for x in d['lockFDs']]
            d['readFD'] = os.dup(d['readFD'])
            duplicate = F.InheritedFence(d)
            duplicate.check_ingress()
            duplicate.close()
            w.check_ingress()
            w.close()
            return 'DUPLICATES_RETAIN_SAME_LOCKS'
        self.child(operation)

    def test_independent_reopen_cannot_substitute(self):
        s = self.acquire()
        def operation():
            w = s.writer_after_fork()
            d = dict(w.descriptor)
            wrong = F._open_lock(str(self.paths[0]))
            d['lockFDs'] = [wrong, d['lockFDs'][1]]
            try:
                with self.assertRaisesRegex(F.FenceError, 'NOT_INHERITED'):
                    F.InheritedFence(d)
            finally:
                os.close(wrong)
                w.close()
            return 'INDEPENDENT_REOPEN_DENIED'
        self.child(operation)

    def test_leaked_duplicated_write_end_rejected(self):
        s = self.acquire()
        def operation():
            leaked = os.dup(s.write)
            try:
                with self.assertRaisesRegex(F.FenceError, 'WRITE_END_LEAK'):
                    s.writer_after_fork()
            finally:
                os.close(leaked)
            return 'LEAK_REJECTED'
        self.child(operation)

    def test_closed_read_fd_rejected(self):
        s = self.acquire()
        def operation():
            w = s.writer_after_fork()
            fd = w.descriptor['readFD']
            os.close(fd)
            try:
                with self.assertRaises(OSError):
                    w.check_ingress()
            finally:
                # Reconstitute only fixture cleanup FD, not a valid capability.
                replacement = os.open('/dev/null', os.O_RDONLY)
                if replacement != fd:
                    os.dup2(replacement, fd)
                    os.close(replacement)
                w.close()
            return 'CLOSED_REJECTED'
        self.child(operation)

    def test_reused_read_fd_rejected(self):
        s = self.acquire()
        def operation():
            w = s.writer_after_fork()
            fd = w.descriptor['readFD']
            other = os.open('/dev/null', os.O_RDONLY)
            os.dup2(other, fd)
            os.close(other)
            try:
                with self.assertRaises(F.FenceError):
                    w.check_ingress()
            finally:
                w.close()
            return 'REUSE_REJECTED'
        self.child(operation)

    def test_pipe_must_be_readonly_nonblocking(self):
        s = self.acquire()
        def operation():
            w = s.writer_after_fork()
            os.set_blocking(w.descriptor['readFD'], True)
            try:
                with self.assertRaisesRegex(F.FenceError, 'NONBLOCKING'):
                    w.check_ingress()
            finally:
                os.set_blocking(w.descriptor['readFD'], False)
                w.close()
            return 'BLOCKING_REJECTED'
        self.child(operation)

    def test_path_replacement_rejected_while_original_locked(self):
        s = self.acquire()
        def operation():
            w = s.writer_after_fork()
            self.paths[0].rename(self.root / 'old.lock')
            self.paths[0].touch()
            try:
                with self.assertRaises(F.FenceError):
                    w.check_drain()
            finally:
                w.close()
            return 'REPLACEMENT_DENIED'
        self.child(operation)

    def test_unexpected_pipe_bytes_rejected(self):
        s = self.acquire()
        os.write(s.write, b'x')
        def operation():
            w = s.writer_after_fork()
            try:
                with self.assertRaisesRegex(F.FenceError, 'UNEXPECTED_PIPE_BYTES'):
                    w.check_ingress()
                with self.assertRaisesRegex(F.FenceError, 'PERMANENTLY_REVOKED'):
                    w.check_ingress()  # Consuming the byte cannot restore ingress.
            finally:
                w.close()
            return 'DATA_NOT_HEARTBEAT'
        self.child(operation)

    def test_typed_expected_identity_rejects_bool(self):
        self.expected[0]['nlink'] = True
        with self.assertRaisesRegex(F.FenceError, 'SCHEMA'):
            self.acquire()

    def test_forked_process_cannot_reuse_local_writer_object(self):
        s = self.acquire()
        def operation():
            w = s.writer_after_fork()
            inner = os.fork()
            if inner == 0:
                try:
                    w.check_ingress()
                except F.FenceError:
                    os._exit(0)
                os._exit(2)
            _, status = os.waitpid(inner, 0)
            self.assertEqual(status, 0)
            w.check_ingress()
            w.close()
            return 'FORK_MUST_ACTIVATE_ITS_OWN_OBJECT'
        self.child(operation)

    def test_live_pid_not_authority_after_eof(self):
        s = self.acquire()
        s.close_signal()
        def operation():
            w = s.writer_after_fork()
            self.assertEqual(w.descriptor['supervisorPID'], os.getppid())
            os.kill(os.getppid(), 0)  # Actual live PID cannot override EOF.
            try:
                with self.assertRaisesRegex(F.FenceError, 'SUPERVISOR_EOF'):
                    w.check_ingress()
                self.assertFalse(w.check_drain()['drainAuthorityGranted'])
            finally:
                w.close()
            return 'PID_ALONE_NEVER_AUTHORITY'
        self.child(operation)

    def test_actual_supervisor_death_keeps_inflight_writer_lock(self):
        # All FDs/paths belong to this fixture. The forked supervisor is killed;
        # the inherited writer retains both OFDs across the EAGAIN-to-EOF race.
        s = self.acquire()
        d = s.descriptor()
        ready_r, ready_w = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(ready_r)
            os.close(s.read)
            os.write(ready_w, b'READY')
            os.close(ready_w)
            while True:
                signal.pause()
        os.close(ready_w)
        w = None
        try:
            self.assertEqual(receive(ready_r), b'READY')
            d['supervisorPID'] = pid
            s.close_signal()
            w = F.InheritedFence(d)
            s.read = None
            s.locks = []
            w.check_ingress()  # Ingress admitted before supervisor death.
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
            pid = None
            with self.assertRaisesRegex(F.FenceError, 'SUPERVISOR_EOF'):
                w.check_ingress()
            w.check_drain()  # No authority granted, locks retained in flight.
            for p in self.paths:
                contender = F._open_lock(str(p))
                try:
                    with self.assertRaises(OSError) as e:
                        fcntl.flock(contender, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self.assertIn(e.exception.errno, (errno.EACCES, errno.EAGAIN))
                finally:
                    os.close(contender)
            def third_contender():
                # It must not accidentally retain a copy of writer capability.
                for fd in [w.descriptor['readFD'], *w.descriptor['lockFDs']]:
                    os.close(fd)
                for p in self.paths:
                    fd = F._open_lock(str(p))
                    try:
                        with self.assertRaises(OSError):
                            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    finally:
                        os.close(fd)
                return 'THIRD_PROCESS_BLOCKED'
            self.child(third_contender)
            w.close()
            w = None
            # Last inherited descriptions are gone: both locks can be acquired.
            replacement = F.SupervisorFence.acquire(*map(str, self.paths), expected=self.expected)
            replacement.close()
        finally:
            os.close(ready_r)
            if w is not None:
                w.close()
            if pid is not None:
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                os.waitpid(pid, 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
