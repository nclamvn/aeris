"""Verify the R2 predecessor join, conserved funding, and disposable fence."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STAGE = ROOT / 'planning/betasimrc02/runtime-betasim25-repair02'
sys.path[:0] = [str(STAGE / 'runtime/source'), str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)

from aeris_runtime import handoff_registry as registry, startup_budget
from aeris_runtime.fence_component import FenceError, SupervisorFence, observe_lock
from aeris_runtime.metadata_budget import MetadataBudget
from aeris_runtime.resource_model import project_funding


class Handoff(unittest.TestCase):
    def setUp(self):
        self.asset, self.asset_sha = registry._asset()

    def fixture(self):
        return Path(self.enterContext(tempfile.TemporaryDirectory(prefix='.m4801-mock-', dir=HERE)))

    def test_originals_join_before_projection(self):
        model, latest = registry._originals(self.asset)
        owner = registry.source_projection_owner()
        self.assertEqual(model['version'], 2)
        self.assertEqual(model['writes'], 24)
        self.assertEqual(sum(model['spentByOwner'].values()), 94208)
        self.assertEqual(model['emergencyRemaining'], 987136)
        self.assertEqual(sum(sum(row.values()) for row in owner['inFlight'].values()), 282624)
        self.assertEqual(owner['remaining']['campaign'], 978944)
        self.assertEqual(latest['phase'], 'FAILURE_DRAIN')
        self.assertFalse(latest['closed'])
        self.assertEqual(latest['inFlight'], {'dc0b8c217cc8d5be': {'lifecycle': 245760}})
        self.assertEqual(len(self.asset['locks']), 4)
        projection = project_funding(0, owner, 0)
        self.assertTrue(projection.admitted)
        self.assertEqual(projection.owner_held, 1024000 + 65536 + 282624)

    def test_tampered_original_and_reused_pid_refuse(self):
        source_read = registry._read
        def read(path, maximum):
            raw = source_read(path, maximum)
            if str(path).endswith('m4801/reports/owner-terminal.json'):
                return raw[:-1] + b'x'
            return raw
        with patch.object(registry, '_read', side_effect=read):
            with self.assertRaisesRegex(ValueError, 'HANDOFF_M4801_ORIGINAL_DRIFT'):
                registry._originals(self.asset)
        def signal(pid, n):
            if pid != 47601:
                raise ProcessLookupError()
        with patch.object(registry.os, 'kill', side_effect=signal):
            with self.assertRaisesRegex(ValueError, 'HANDOFF_OLD_PID_PRESENT_OR_REUSED'):
                registry._originals(self.asset)

    def test_paid_baseline_receipt_never_refunds_owners(self):
        owner = registry.source_projection_owner()
        owners = dict(remaining=owner['remaining'], normal_holds=owner['normalReserve'],
                      cleanup_holds=owner['normalCleanupReserve'])
        self.assertTrue(startup_budget.require_budget('fresh-install', **owners)['capacityAdmitted'])
        directory = self.fixture()
        original = directory / 'avd-baseline.json'
        data = b'{"test":true}\n'
        original.write_bytes(data)
        state = {**owner, 'remaining': {**owner['remaining'], 'campaign': 974848},
                 'sourceIdentity': 'fixture', 'leaseActors': {}}
        row = {'path': original.name, 'rootPID': os.getpid(), 'sourceIdentity': 'fixture',
               'pending': False, 'durableComplete': True, 'activated': True,
               'publication': 'DURABLE_ORIGINAL_VERIFIED', 'lease': 'baseline-fixture',
               'originalBytes': len(data), 'originalSHA256': hashlib.sha256(data).hexdigest(),
               'chargedBytes': 4096, 'physicalBytes': original.stat().st_blocks * 512}
        state['baselineBootstrap'] = row
        budget = object.__new__(MetadataBudget)
        budget.evidence = directory
        budget.require_real_actor = lambda: state
        from aeris_runtime import release_plan_h13
        with patch.object(release_plan_h13, 'case_root', return_value=directory):
            result = startup_budget.require_budget_after_baseline('fresh-install', budget)
            self.assertEqual(result['campaignRemainingRequiredBytes'], 974848)
            self.assertEqual(result['campaignBaselineAlreadyChargedBytes'], 4096)
            self.assertEqual(state['remaining']['campaign'], 974848)
            original.write_bytes(data.replace(b'true', b'null'))
            with self.assertRaisesRegex(ValueError, 'PIPELINE_BASELINE_DURABLE_ORIGINAL_CHARGE'):
                startup_budget.require_budget_after_baseline('fresh-install', budget)

    def test_four_inherited_locks_and_compact_registry(self):
        directory = self.fixture()
        locks = [directory / f'lock-{n}' for n in range(4)]
        for p in locks:
            p.touch(mode=0o600)
        expected = [observe_lock(p) for p in locks]
        with locks[2].open('r+b') as busy:
            fcntl.flock(busy, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(FenceError, 'FENCE_LOCK_BUSY_OR_NOT_INHERITED'):
                SupervisorFence.acquire(*locks, expected=expected)
        fence = SupervisorFence.acquire(*locks, expected=expected)
        self.addCleanup(fence.close)
        binding = {'source': '1' * 64, 'candidate': '2' * 64, 'slots': list(registry.NEW_SLOTS),
                   'assetSHA256': self.asset_sha, 'predecessorLedgerSHA256': registry.LEDGER_SHA,
                   'supervisor': registry._fence_binding(fence, {'locks': expected})}
        model, _ = registry._originals(self.asset)
        destination = directory / 'registry'
        proof, token = registry._publish_registry_files(destination, binding, model, '3' * 64,
                                                         fence, lambda: None)
        prepared, head = registry._read_registry(destination)
        self.assertEqual(proof['registrySHA256'], head)
        self.assertEqual(prepared['registryChargeBytes'], 20480)
        self.assertNotIn('residual', prepared)
        self.assertEqual(prepared['residualSHA256'], registry._sha(registry.canonical(model)))
        self.assertEqual(len(token), 64)
        self.assertLessEqual(sum(p.stat().st_blocks * 512 for p in destination.iterdir()), 20480)
        with self.assertRaisesRegex(ValueError, 'HANDOFF_NO_REPLAY_OR_RESTART'):
            registry._publish_registry_files(destination, binding, model, '3' * 64, fence, lambda: None)
        node = shutil.which('node')
        self.assertIsNotNone(node, 'The existing Node runtime is required for the fence test')
        source = (STAGE / 'node/node-fence.mjs').as_uri()
        script = f'import {{inheritedNodeFenceFromEnvironment as acquire}} from {json.dumps(source)}; const f=acquire(); f.checkIngress(); f.close();'
        subprocess.run([node, '--input-type=module', '-e', script], timeout=5, check=True,
                       **fence.spawn_kwargs())


if __name__ == '__main__':
    unittest.main(verbosity=2)
