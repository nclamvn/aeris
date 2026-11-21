from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import c0
from funding import allocation
from qualify_c0 import DIRECT, HERE, SELECTED_SHA, archive, guardian_admission, select, source_document


class SuccessorC0(unittest.TestCase):
    def test_seal_refuses_reuse_and_binds_every_slot(self):
        with select(DIRECT / 'successor-runtime.zip', SELECTED_SHA) as (base, manifest, _, _, _, identity):
            value = source_document(base, manifest, identity)
            with TemporaryDirectory(prefix='codex-tmp-successor-c0-', dir=HERE) as temp:
                path = Path(temp) / 'c0.json'
                digest = c0.write_seal(path, value)
                self.assertEqual(c0.read_seal(path, digest, value), c0.BLOCK)
                self.assertEqual(value['firstSlot'], 'm5001')
                self.assertEqual(len(value['roleSlots']), 21)
                with self.assertRaises(FileExistsError):
                    c0.write_seal(path, value)
                with self.assertRaisesRegex(ValueError, 'C0_SEAL_DIGEST_OR_CONTEXT'):
                    c0.read_seal(path, digest, {**value, 'firstSlot': 'm4901'})

    def test_actual_namespace_observation_refuses_a_taken_slot(self):
        with select(DIRECT / 'successor-runtime.zip', SELECTED_SHA) as (base, manifest, _, _, _, identity):
            value = source_document(base, manifest, identity)
            with TemporaryDirectory(prefix='codex-tmp-successor-ns-', dir=HERE) as temp:
                root = Path(temp)
                self.assertEqual(len(c0.observe_namespaces(root, value)), 25)
                slot = root / 'evidence/betarc01' / value['firstSlot']
                slot.mkdir(parents=True)
                with self.assertRaisesRegex(ValueError, 'FRESH_AVD_ALREADY_PRESENT_NOT_ABSENCE'):
                    c0.observe_namespaces(root, value)

    def test_quarantined_guardian_is_never_counted_as_new_capacity(self):
        with select(DIRECT / 'successor-runtime.zip', SELECTED_SHA) as (base, _, _, _, _, _):
            ledger, _, _ = archive.prior.retained_owner(base, lambda _: 'ABSENT')
            _, startup = guardian_admission(ledger)
            actual = allocation(ledger, startup)
            self.assertEqual(actual['sourceDeficitBytes'], 632 * 1024)
            self.assertEqual(actual['serialWindowDeficitBytes'], 248 * 1024)
            self.assertEqual(actual['serialConsoleOnlyDeficitBytes'], 104 * 1024)
            self.assertEqual(actual['leaseRefundBytes'], 0)
            self.assertEqual(actual['ownerCapBytes'], sum(actual[name] for name in (
                'availableGeneralBytes', 'protectedNormalBytes', 'protectedCleanupBytes',
                'failedLeaseBytes', 'regularAlreadySpentBytes')))
            with self.assertRaisesRegex(ValueError, 'GUARDIAN_SAME_OWNER_CONSERVATION'):
                allocation({**ledger, 'remaining': {**ledger['remaining'],
                           'guardian': ledger['remaining']['guardian'] + actual['failedLeaseBytes']}}, startup)


if __name__ == '__main__':
    unittest.main(verbosity=2)
