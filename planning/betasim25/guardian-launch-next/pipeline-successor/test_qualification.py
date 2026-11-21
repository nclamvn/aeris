from contextlib import ExitStack
from unittest.mock import patch
import unittest

from qualify import (DIRECT, HERE, SELECTED_SHA, WRITER_SEAL_SHA, archive,
                     guardian_admission, select)
from guardian_bounds import reconcile
from source_boundary import Sources, WriterSeal, installed


class PipelineQualification(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.base, base_manifest, manifest, self.members, self.finder, _ = stack.enter_context(
            select(DIRECT / 'successor-runtime.zip', SELECTED_SHA))
        self.sources = Sources(self.base, base_manifest['sourceSHA256'], manifest['members'], self.finder)
        seal = WriterSeal((HERE / 'writer-seal.json').read_bytes(), WRITER_SEAL_SHA)
        self.pipeline = stack.enter_context(installed(self.sources, seal))

    def test_contract_hashes_zip_predicate_and_full_writer_set(self):
        contract = self.pipeline.require_closed_contract()
        self.assertTrue(contract['metadataBoundaryClosed'])
        self.assertTrue(contract['allOtherRuntimeGatesStillRequired'])
        self.assertEqual((contract['sourceFiles'], contract['sites'], contract['owners']), (201, 323, 14))
        cap = self.pipeline.artifact_cap_contract()
        host = next(row for row in cap['actorSourceBindings'] if row['module'] == 'host_health')
        self.assertEqual(host['sourceSHA256'], self.sources.zip_pins['aeris_runtime/host_health.py'])
        self.assertEqual(cap['capBytes'], 40 * 2**20)
        self.assertEqual(self.pipeline.metadata_cap_contract()['capBytes'], 101 * 2**20)

    def test_modified_member_is_refused(self):
        name = 'aeris_runtime/host_health.py'
        with patch.dict(self.finder.members, {name: self.members[name] + b'\n'}):
            with self.assertRaisesRegex(ValueError, 'ZIP_PIPELINE_MEMBER_SHA'):
                self.sources.zip_bytes(name)

    def test_replaced_executing_predicate_is_refused(self):
        from aeris_runtime import host_health

        with patch.object(host_health, '_inventory_counters', lambda: {}):
            with self.assertRaisesRegex(ValueError, 'ZIP_PIPELINE_EXECUTED_CAP_PREDICATE'):
                self.pipeline.artifact_cap_contract()

    def test_changed_writer_seal_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'ZIP_PIPELINE_SEAL_SHA'):
            WriterSeal((HERE / 'writer-seal.json').read_bytes() + b'\n', WRITER_SEAL_SHA)

    def test_guardian_does_not_credit_phase_estimates_or_failed_leases(self):
        ledger, _, _ = archive.prior.retained_owner(self.base, lambda _: 'ABSENT')
        cut, startup = guardian_admission(ledger)
        bounds = reconcile(cut, startup)
        self.assertEqual(cut['deficitBytes'], 632 * 1024)
        self.assertEqual(bounds['optimisticSerialRoleDeficitBytes'], 248 * 1024)
        self.assertFalse(bounds['hypotheticalSerialAccountingUsedForAdmission'])
        self.assertEqual(bounds['quarantinedCreditBytes'], 0)
        self.assertFalse(startup['admitted'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
