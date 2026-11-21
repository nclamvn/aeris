"""Real host JVM processes exercise the same lock core as the Android probe."""
from pathlib import Path
import copy
import os
import select
import signal
import subprocess
import tempfile
import unittest

from verify_capture import verify

HERE = Path(__file__).resolve().parent
JAVA = Path('/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home/bin')
BOOT = '12345678-abcd-4321-9876-fedcba987654'


class ProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory(prefix='open13-jvm-', dir=HERE)
        cls.addClassCleanup(cls.scratch.cleanup)
        cls.classes = Path(cls.scratch.name)
        subprocess.run([JAVA / 'javac', '-d', cls.classes, 'LockProbe.java', 'JvmFence13.java'],
                       cwd=HERE, check=True, timeout=6, capture_output=True)

    def setUp(self):
        fixture = tempfile.TemporaryDirectory(prefix='fixture-', dir=self.classes)
        self.addCleanup(fixture.cleanup)
        self.lock = Path(fixture.name) / 'guard.lock'
        self.lock.touch(mode=0o600)
        self.initial = self.lock.stat()

    def argv(self, lease, lock=None, ino=None):
        return [JAVA / 'java', '-cp', self.classes, 'JvmFence13', lock or self.lock,
                str(self.initial.st_dev), str(self.initial.st_ino if ino is None else ino), str(lease)]

    def run_jvm(self, lease=0, **kwargs):
        return subprocess.run(self.argv(lease, **kwargs), text=True, capture_output=True, timeout=4)

    def start_holder(self):
        process = subprocess.Popen(self.argv(2000), text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        def close():
            if process.poll() is None:
                process.kill()
            process.communicate(timeout=3)
        self.addCleanup(close)
        self.assertTrue(select.select([process.stdout], [], [], 3)[0])
        line = process.stdout.readline()
        self.assertTrue(line.startswith('ACQUIRED '), line)
        return process, line

    def assert_unchanged(self):
        now = self.lock.stat()
        self.assertEqual((now.st_dev, now.st_ino, now.st_nlink, now.st_mode, now.st_size, now.st_mtime_ns),
                         (self.initial.st_dev, self.initial.st_ino, self.initial.st_nlink, self.initial.st_mode,
                          self.initial.st_size, self.initial.st_mtime_ns))

    def adapt(self, raw, mode, nonce, code):
        result = []
        for line in raw.splitlines():
            stage, pid, start, at, deadline = line.split(' ')
            result.append(f'FENCE13 {nonce} {mode} {stage} 10141 {BOOT} {pid} 197 '
                          f'{self.initial.st_dev} {self.initial.st_ino} {start} {at} {deadline}\n')
        return {'stdout': ''.join(result), 'stderr': '', 'exitCode': code, 'nonce': nonce}

    def test_independent_collision_then_expiry_then_reacquire(self):
        holder, acquired = self.start_holder()
        blocked = self.run_jvm()
        self.assertEqual((blocked.returncode, blocked.stderr), (3, ''))
        self.assertTrue(blocked.stdout.startswith('COLLISION '))
        rest, err = holder.communicate(timeout=4)
        self.assertEqual((holder.returncode, err), (0, ''))
        self.assertTrue(rest.startswith('RELEASED '))
        again = self.run_jvm()
        self.assertEqual((again.returncode, again.stderr), (0, ''))
        payload = {
            'expected': {'uid': 10141, 'bootUUID': BOOT, 'dev': self.initial.st_dev, 'ino': self.initial.st_ino},
            'holder': self.adapt(acquired + rest, 'HOLD', 'a' * 32, 0),
            'contender': self.adapt(blocked.stdout, 'CONTEND', 'b' * 32, 3),
            'after': self.adapt(again.stdout, 'CONTEND', 'c' * 32, 0),
        }
        self.assertEqual(verify(payload)['status'], 'LOCK_COMPATIBILITY_WINDOW_OBSERVED')
        for path, value in (
            (('contender', 'nonce'), 'a' * 32), (('contender', 'exitCode'), 0),
            (('after', 'stdout'), payload['after']['stdout'].replace(BOOT, '0' * 36)),
            (('holder', 'stdout'), payload['holder']['stdout'].splitlines()[0] + '\n'),
            (('expected', 'uid'), True), (('expected', 'ino'), self.initial.st_ino + 1),
        ):
            changed = copy.deepcopy(payload)
            changed[path[0]][path[1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                verify(changed)
        self.assert_unchanged()

    def test_kernel_releases_same_lock_on_owned_child_death(self):
        holder, acquired = self.start_holder()
        blocked = self.run_jvm()
        self.assertEqual((blocked.returncode, blocked.stderr), (3, ''))
        holder.kill()
        rest, err = holder.communicate(timeout=3)
        self.assertEqual((holder.returncode, rest, err), (-signal.SIGKILL, '', ''))
        again = self.run_jvm()
        self.assertEqual((again.returncode, again.stderr), (0, ''))
        _, holder_pid, _, acquired_ns, expiry_ns = acquired.split()
        _, again_pid, _, again_ns, _ = again.stdout.splitlines()[0].split()
        self.assertNotEqual(holder_pid, again_pid)
        self.assertLess(int(acquired_ns), int(again_ns))
        self.assertLess(int(again_ns), int(expiry_ns))
        self.assert_unchanged()

    def test_missing_alias_foreign_inode_and_excess_lease_refuse(self):
        missing = self.lock.with_name('missing.lock')
        alias = self.lock.with_name('alias.lock')
        alias.symlink_to(self.lock)
        for kwargs in ({'lock': missing}, {'lock': alias}, {'ino': self.initial.st_ino + 1}, {'lease': 2001}):
            with self.subTest(kwargs=kwargs):
                outcome = self.run_jvm(**kwargs)
                self.assertNotEqual(outcome.returncode, 0)
                self.assertEqual(outcome.stdout, '')
        self.assertFalse(missing.exists())
        alias.unlink()
        os.link(self.lock, alias)
        self.assertNotEqual(self.run_jvm().returncode, 0)
        alias.unlink()
        self.assert_unchanged()


if __name__ == '__main__':
    signal.alarm(20)
    unittest.main(verbosity=2)
