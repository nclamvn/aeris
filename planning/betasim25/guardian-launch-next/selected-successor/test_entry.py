import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import entry


class SelectedSuccessor(unittest.TestCase):
    def test_unpinned_digest_refused_before_open(self):
        with self.assertRaisesRegex(ValueError, 'SUCCESSOR_EXACT_CANDIDATE_SHA'):
            with entry.select(Path('missing.zip'), '0' * 64):
                self.fail('an unpinned archive must never be loaded')

    def test_present_producer_is_not_absent(self):
        self.assertEqual(entry.observe_pid(os.getpid()), 'PRESENT')
        with self.assertRaisesRegex(ValueError, 'HANDOFF_INVALID_PRODUCER_PID'):
            entry.observe_pid(0)

    def test_six_lock_epoch_refuses_busy_last_lock_and_unwinds(self):
        with entry.select(entry.DIRECT / 'successor-runtime.zip', entry.SELECTED_SHA):
            from aeris_runtime.fence_component import FenceError, SupervisorFence, observe_lock

            with TemporaryDirectory(prefix='codex-tmp-successor-locks-', dir=entry.HERE) as temp:
                paths = [Path(temp) / str(i) for i in range(6)]
                for path in paths:
                    path.touch(mode=0o600)
                expected = [observe_lock(path) for path in paths]

                with self.assertRaisesRegex(ValueError, 'SUCCESSOR_EXACT_SIX_LOCKS'):
                    with entry.six_lock_epoch(paths[:5], expected[:5], SupervisorFence):
                        self.fail('five locks must never enter the epoch')

                occupied = SupervisorFence.acquire(*paths[-2:], expected=expected[-2:])
                try:
                    with self.assertRaisesRegex(FenceError, 'FENCE_LOCK_BUSY_OR_NOT_INHERITED'):
                        with entry.six_lock_epoch(paths, expected, SupervisorFence):
                            self.fail('a busy lock must never enter the epoch')
                    first_four = SupervisorFence.acquire(*paths[:4], expected=expected[:4])
                    first_four.close()
                finally:
                    occupied.close()

                with entry.six_lock_epoch(paths, expected, SupervisorFence) as fence:
                    self.assertEqual(fence.descriptor()['locks'], expected)
                with self.assertRaisesRegex(FenceError, 'FENCE_SUPERVISOR_ACTIVE'):
                    fence.descriptor()


if __name__ == '__main__':
    unittest.main(verbosity=2)
