import fcntl
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rehearse import HERE, FENCE, package, read_package, load_inputs, load_overlay, sha, retained_owner


class Successor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.revision, cls.base, _ = load_inputs()
        cls.blob = package(cls.base, cls.revision)

    def test_verified_package_and_tampered_bytes(self):
        payload, modules = read_package(self.blob, sha(self.blob), self.base, self.revision)
        self.assertEqual(modules['aeris_runtime/fence_component.py'], payload[FENCE])
        self.assertLessEqual(len(self.blob), 52 * 1024)
        self.assertEqual(self.blob, package(self.base, self.revision))
        with self.assertRaisesRegex(ValueError, 'PACKAGE_SHA_OR_SIZE'):
            read_package(self.blob + b'x', sha(self.blob), self.base, self.revision)

    def test_reject_present_producer(self):
        with self.assertRaisesRegex(ValueError, 'M4901_PRODUCER_PRESENT_OR_UNPROVEN'):
            retained_owner(self.base, lambda _: 'PRESENT')

    def test_each_busy_lock_refuses_the_six_lock_set_and_releases_prefix(self):
        load_overlay(HERE / 'source', ('fence_component',))
        from aeris_runtime.fence_component import FenceError, SupervisorFence, observe_lock

        with tempfile.TemporaryDirectory(prefix='codex-tmp-six-lock-test-', dir=HERE) as temp:
            locks = [Path(temp) / str(i) for i in range(6)]
            for path in locks:
                path.touch(mode=0o600)
            rows = [observe_lock(path) for path in locks]
            for busy in locks:
                with self.subTest(busy=busy.name), busy.open('r+b') as contender:
                    fcntl.flock(contender, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    with self.assertRaisesRegex(FenceError, 'FENCE_LOCK_BUSY'):
                        SupervisorFence.acquire(*locks, expected=rows)
                    for free in (path for path in locks if path != busy):
                        with free.open('r+b') as released:
                            fcntl.flock(released, fcntl.LOCK_EX | fcntl.LOCK_NB)
            locks[-1].rename(locks[-1].with_suffix('.replaced'))
            locks[-1].touch(mode=0o600)
            with self.assertRaisesRegex(FenceError, 'FENCE_EXPECTED_LOCK_IDENTITY'):
                SupervisorFence.acquire(*locks, expected=rows)


if __name__ == '__main__':
    unittest.main(verbosity=2)
