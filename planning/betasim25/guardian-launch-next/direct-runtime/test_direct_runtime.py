from copy import deepcopy
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import archive_runtime as runtime


class DirectRuntime(unittest.TestCase):
    def test_full_raw_console_and_commit_overlap(self):
        _, revision, base, _ = runtime.prior.load_inputs()
        blob = runtime.build(base, revision)
        with tempfile.TemporaryDirectory(prefix='codex-tmp-direct-test-', dir=HERE) as temp:
            path = Path(temp) / 'archive.zip'
            path.write_bytes(blob)
            _, members = runtime.verified_members(path, runtime.prior.sha(blob), base, revision)
            with runtime.installed(path, members) as finder:
                from aeris_runtime import guardian_allocation, member_pack, storage_profile

                envelope = guardian_allocation.GuardianEnvelope(2192 * 1024, 860 * 1024,
                                                                 storage_profile.CONSOLE_WINDOW,
                                                                 200 * 1024, 2220 * 1024)
                self.assertEqual(envelope.cut()['deficitBytes'], 632 * 1024)
                self.assertEqual(envelope.cut()['bestCaseDeficitAfterAllRemainingConsoleOverlapBytes'], 116 * 1024)
                source = 'a' * 64
                encoder = member_pack.Encoder({'profile': member_pack.PROFILE, 'role': 'fresh-install',
                                                'case': 'm4901', 'sourceSHA256': source, 'owner': 'guardian'})
                console = hashlib.shake_256(b'direct-runtime console fixture').digest(500 * 1024)
                evidence = Path(temp) / 'normal-evidence.pack'
                before = None
                with evidence.open('xb') as target:
                    for offset in range(0, len(console), 16384):
                        piece = console[offset:offset + 16384]
                        final = offset + len(piece) == len(console)
                        token, encoded = encoder.prepare('console.txt', piece, final=final, failure_only=offset >= 32768)
                        target.write(encoded)
                        target.flush()
                        os.fsync(target.fileno())
                        reference = encoder.commit(token)
                        charged = (reference['physicalBytes'] + 4095) // 4096 * 4096
                        after = {'phase': 'LIVE', 'sourceIdentity': source,
                                 'leaseActors': {'console': {'parentPID': 2, 'childPID': 3}},
                                 'logicalMemberRefs': {'console.txt': reference},
                                 'inFlight': {'console': {'guardian': storage_profile.CONSOLE_WINDOW - charged}},
                                 'normalProfileAllocatedBytes': charged}
                        if offset == 16384:
                            cut = envelope.after_console_commit(evidence, 'console', before, after)
                            self.assertEqual(cut['verifiedOverlapBytes'], 16384)
                            bad = deepcopy(after)
                            bad['normalProfileAllocatedBytes'] -= 4096
                            with self.assertRaisesRegex(ValueError, 'COMMIT_DEBIT_MISMATCH'):
                                envelope.after_console_commit(evidence, 'console', before, bad)
                        if offset == 32768:
                            with self.assertRaisesRegex(ValueError, 'COMMIT_IDENTITY'):
                                envelope.after_console_commit(evidence, 'console', before, after)
                        before = after
                self.assertEqual(member_pack.read_reference(evidence, reference), console)
                self.assertTrue(reference['failureOnly'])
                self.assertLessEqual(evidence.stat().st_size, storage_profile.CONSOLE_WINDOW)
                self.assertIn('aeris_runtime/guardian_allocation.py', finder.receipt())
            with self.assertRaisesRegex(ValueError, 'ARCHIVE_SHA_OR_LIMIT'):
                runtime.verified_members(path, '0' * 64, base, revision)


if __name__ == '__main__':
    unittest.main(verbosity=2)
