"""Check the successor's producer bounds, offline package and failure handoff."""

import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify_capacity import load_inputs, load_overlay, mock_handoff, retained_owner

REVISION, PINS, BASE, MANIFEST = load_inputs()
from capsule import pack, unpack
from aeris_runtime import fence_component, handoff_registry, metadata_budget, member_pack

SOURCE = HERE / 'source'
load_overlay(SOURCE, ('campaign', 'resource_model', 'storage_profile', 'host_health'))
from aeris_runtime import campaign, host_health, resource_model, storage_profile


class Capacity(unittest.TestCase):
    def test_campaign_attempt_writes_the_original_receipt_in_one_block(self):
        with tempfile.TemporaryDirectory(prefix='codex-tmp-capacity-test-', dir=HERE) as tmp:
            root = Path(tmp)
            clock = root / 'campaign-clock.json'
            clock.write_text(json.dumps({'format': 'aeris-mission-campaign', 'version': 1,
                                         'startedHostNs': 1, 'maximumSeconds': 5400, 'maximumAttempts': 3}))
            ticks = []
            budget = SimpleNamespace(mock=False, tick=ticks.append,
                                     snapshot=lambda: {'releaseEscrow': {'release': BASE.name}})
            owner = campaign.Campaign(clock, now=lambda: 2, budget=budget)
            with patch.object(campaign, 'load') as load, patch.object(campaign, 'put') as put:
                result = owner.attempt(BASE, BASE.name)
                load.assert_called_once_with(BASE, BASE.name)
                path, raw = put.call_args.args
                self.assertEqual(path.name, 'campaign-attempt-01.json')
                self.assertEqual(json.loads(raw), {k: v for k, v in result.items() if k != 'path'})
                self.assertLessEqual(len(raw), 4096)
                self.assertEqual(ticks, ['campaignRecords'])
                self.assertEqual(put.call_args.kwargs, {'budget': budget, 'owner': 'campaign'})
                with self.assertRaisesRegex(ValueError, 'CAMPAIGN_SELECTED_ATTEMPT_SOURCE_BOUND'):
                    owner.attempt(root / BASE.name, BASE.name)
                put.assert_called_once()
            self.assertEqual(resource_model.campaign_producer_obligation()['requiredCampaignBytes'], 978944 - 21 * 4096)
            from aeris_runtime import paths
            with patch.object(paths, 'repository', return_value=Path('/' + '\u00e9' * 1024)):
                self.assertEqual(campaign.selected_attempt_allocation(), 8192)
                self.assertEqual(resource_model.campaign_producer_obligation()['requiredCampaignBytes'], 978944)

    def test_guardian_query_cannot_overlap_packed_launch_stage(self):
        with tempfile.TemporaryDirectory(prefix='codex-tmp-capacity-test-', dir=HERE) as tmp:
            case = Path(tmp) / 'm4901'
            root = case / 'guardian'
            root.mkdir(parents=True)
            budget = object.__new__(metadata_budget.MetadataBudget)
            budget.evidence, budget.root = case, case / 'metadata-budget'
            stages = {'memberStageActive': {'member': 'launch.json'}}
            with (patch.object(member_pack, 'selected_logical_path', return_value=True),
                  patch.object(storage_profile, 'selected_profile', return_value={}),
                  patch.object(metadata_budget.MetadataBudget, 'snapshot', return_value=stages),
                  patch.object(member_pack, 'read_reference') as read):
                with self.assertRaisesRegex(ValueError, 'PACKED_LAUNCH_STAGE_STILL_ACTIVE'):
                    host_health.GuardianClient(root, 'source', budget=budget)
                read.assert_not_called()
        profile = storage_profile.profile_contract()
        self.assertEqual(profile['guardianActivePeakBytes'], 860 * 1024)
        self.assertEqual(profile['guardianPhaseReservedBytes']['launch-query']['console'], 516 * 1024)
        self.assertEqual(sum(profile['guardianRoleAllocatedBytes'].values()), 2192 * 1024)

    def test_capsule_reconstructs_exact_bytes_and_rejects_suffix(self):
        blob = pack(BASE / 'source', SOURCE, REVISION)
        rebuilt = unpack(blob, BASE / 'source', REVISION)
        self.assertEqual(rebuilt, {name: (SOURCE / name).read_bytes() for name in rebuilt})
        self.assertLessEqual(len(blob), 4096)
        with self.assertRaisesRegex(ValueError, 'CAPSULE_EXACT_EOF'):
            unpack(blob + b'extra', BASE / 'source', REVISION)
        document = json.loads(zlib.decompress(blob))
        document['revisionSHA256'] = '0' * 64
        altered = zlib.compress(json.dumps(document, sort_keys=True, separators=(',', ':')).encode())
        with self.assertRaisesRegex(ValueError, 'CAPSULE_CONTEXT'):
            unpack(altered, BASE / 'source', REVISION)

    def test_m4901_handoff_retains_quarantine_and_refuses_busy_lock_or_live_producer(self):
        row = mock_handoff(BASE)
        self.assertEqual((row['fixtureLocks'], row['retainedLeases'], row['quarantineBytes']),
                         (6, 7, 1150976))
        self.assertEqual(row['refundedBytes'], 0)
        self.assertFalse(row['actorAuthorityGranted'])
        with self.assertRaisesRegex(fence_component.FenceError, 'FENCE_LOCK_BUSY'):
            mock_handoff(BASE, busy=True)
        with self.assertRaisesRegex(ValueError, 'M4901_PRODUCER_PRESENT_OR_UNPROVEN'):
            mock_handoff(BASE, live_pid=True)

    def test_m4901_handoff_rejects_modified_original(self):
        read = handoff_registry._read

        def changed(path, maximum):
            raw = read(path, maximum)
            return raw + b' ' if path.name == 'metadata-ledger.json' else raw

        with patch.object(handoff_registry, '_read', side_effect=changed):
            with self.assertRaisesRegex(ValueError, 'M4901_EXACT_FAILED_LEDGER'):
                retained_owner(BASE, lambda _: 'ABSENT')


spec = importlib.util.spec_from_file_location('guardian_startup_fixture', HERE.parent / 'test_startup.py')
startup_fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(startup_fixture)


class Startup(startup_fixture.Startup):
    @classmethod
    def setUpClass(cls):
        cls.module = host_health
        cls.manifest = {**MANIFEST, 'sourceSHA256': {
            **MANIFEST['sourceSHA256'],
            **{name: row['sha256'] for name, row in PINS['sourceReplacements'].items()},
        }}


if __name__ == '__main__':
    unittest.main(verbosity=2)
