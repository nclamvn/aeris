"""Run the patched GuardianClient constructor against original and fixture packs."""

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
R2 = '99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
CANDIDATE = ROOT / 'evidence/nativejournal17/candidates' / R2
CASE = ROOT / 'evidence/betarc01/m4901'
SOURCE = 'aeris_runtime/host_health.py'
FROZEN_SHA = '32467df2f4c3dbe549bb754987a793153f9678568550381c7fde07600c02d856'
PACK_SHA = 'e475bbf8292bcd8b9b62c320639028afb2d4902ef5c7f1d694060e1337059185'
sys.path[:0] = [str(CANDIDATE / 'source'), str(ROOT)]
os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT), AERIS_CANDIDATE_DIR=str(CANDIDATE),
                  AERIS_CANDIDATE_SHA256=R2)
from aeris_runtime import candidate, emulator, host_health, ipc_trace10, member_pack, paths
from aeris_runtime.metadata_budget import MetadataBudget


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def budget_for(case):
    # The test supplies the immutable ledger snapshot without opening its lock.
    budget = object.__new__(MetadataBudget)
    budget.evidence = case
    budget.root = case / 'metadata-budget'
    return budget


class GuardianLaunchMember(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = CANDIDATE / 'source' / SOURCE
        assert sha(cls.original.read_bytes()) == FROZEN_SHA
        scratch = tempfile.TemporaryDirectory(prefix='codex-tmp-guardian-launch-', dir=HERE)
        cls.addClassCleanup(scratch.cleanup)
        cls.workspace = Path(scratch.name)
        target = cls.workspace / SOURCE
        target.parent.mkdir()
        target.write_bytes(cls.original.read_bytes())
        subprocess.run(['patch', '-s', '-p1', '-i', str(HERE / 'guardian-launch-member.patch')],
                       cwd=cls.workspace, check=True)
        spec = importlib.util.spec_from_file_location('aeris_runtime.guardian_launch_overlay', target)
        cls.fixed = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.fixed)
        cls.emulator_sha = candidate.read_manifest(CANDIDATE)['sourceSHA256']['aeris_runtime/emulator.py']

    def setUp(self):
        self.repo = self.workspace / self._testMethodName
        self.case = self.repo / 'evidence/betarc01/m4901'
        self.guardian = self.case / 'guardian'
        self.guardian.mkdir(parents=True)
        self.budget = budget_for(self.case)
        self.binding = {
            'version': 1, 'instance': 'a' * 32, 'pid': 321,
            'processStart': 'Wed Nov 11 20:04:00 2026',
            'guardianSourceSHA256': self.emulator_sha,
            'healthSourceSHA256': self.fixed.source_sha(),
            'budgetSourceIdentity': 'b' * 64,
            'budgetRoot': str(self.budget.root), 'evidenceRoot': str(self.case),
        }
        self.launch = {'healthBinding': self.binding, 'guardianPID': self.binding['pid'],
                       'guardianProcessStart': self.binding['processStart']}
        self.state = {
            'sourceIdentity': self.binding['budgetSourceIdentity'],
            'budgetRoot': str(self.budget.root), 'evidenceRoot': str(self.case),
            'logicalMemberRefs': {},
        }
        self.enterContext(patch.object(paths, 'repository', return_value=self.repo))
        self.enterContext(patch.object(MetadataBudget, 'snapshot', side_effect=lambda _: self.state,
                                       autospec=True))
        self.query = self.enterContext(patch.object(emulator, '_query', return_value=self.binding['processStart']))
        self.ring = self.enterContext(patch.object(ipc_trace10, 'client_ring'))
        self.mock_socket_identity(self.guardian)

    def mock_socket_identity(self, guardian):
        original = Path.lstat
        def lstat(path):
            if path == guardian / 'health.sock':
                return SimpleNamespace(st_dev=123, st_ino=456)
            return original(path)
        self.enterContext(patch.object(Path, 'lstat', lstat))

    def create_pack(self, *, failure_only=False, context_changes=None):
        context = {'profile': member_pack.PROFILE, 'role': 'fresh-install', 'case': 'm4901',
                   'sourceSHA256': self.state['sourceIdentity'], 'owner': 'guardian'}
        context.update(context_changes or {})
        encoder = member_pack.Encoder(context)
        token, _ = encoder.prepare('launch.json', self.fixed._json(self.launch),
                                   final=True, failure_only=failure_only)
        self.state['logicalMemberRefs']['launch.json'] = encoder.commit(token)
        pack = self.guardian / 'normal-evidence.pack'
        pack.write_bytes(encoder.physical)
        return pack

    def open_client(self):
        return self.fixed.GuardianClient(self.guardian, self.emulator_sha, budget=self.budget)

    def test_m4901_original_replay_reads_the_exact_sealed_prefix(self):
        receipt = json.loads((HERE.parent / 'r2-compact-runtime-verification.json').read_bytes())
        ledger = (CASE / 'metadata-budget/metadata-ledger.json').read_bytes()
        pack = CASE / 'guardian/normal-evidence.pack'
        self.assertEqual(sha(ledger), receipt['ledgerSHA256'])
        self.assertEqual(sha(pack.read_bytes()), PACK_SHA)
        self.state = json.loads(ledger)
        ref = self.state['logicalMemberRefs']['launch.json']
        self.assertEqual(ref, receipt['launchReference'])
        self.assertGreater(pack.stat().st_size, ref['physicalBytes'])
        # The suffix includes failure evidence appended after the original launch.
        self.assertTrue(member_pack.decode(pack.read_bytes())['members']['closure.json']['failureOnly'])
        launch = json.loads(member_pack.read_reference(pack, ref, require_sealed=True))
        self.assertEqual(launch['guardianPID'], receipt['guardianPID'])
        self.assertEqual(launch['healthBinding']['healthSourceSHA256'], FROZEN_SHA)
        guardian = CASE / 'guardian'
        budget = budget_for(CASE)
        self.mock_socket_identity(guardian)
        self.query.return_value = launch['guardianProcessStart']
        with patch.object(paths, 'repository', return_value=ROOT):
            with self.assertRaises(FileNotFoundError):
                host_health.GuardianClient(guardian, self.emulator_sha, budget=budget)
            # Historical launch bytes correctly bind the old source, not the overlay.
            with patch.object(self.fixed, 'source_sha', return_value=FROZEN_SHA):
                client = self.fixed.GuardianClient(guardian, self.emulator_sha, budget=budget)
        self.assertEqual(client.binding, launch['healthBinding'])
        self.query.assert_called_once_with(
            ['ps', '-p', str(launch['guardianPID']), '-o', 'lstart='], budget, guardian, maximum=128)
        self.ring.assert_called_once()
        self.assertEqual(sha(pack.read_bytes()), PACK_SHA)

    def test_fresh_member_passes_source_budget_and_process_start(self):
        self.create_pack()
        client = self.open_client()
        self.assertEqual(client.binding, self.binding)
        self.assertEqual(client.socket_identity, (123, 456))
        self.query.assert_called_once_with(
            ['ps', '-p', '321', '-o', 'lstart='], self.budget, self.guardian, maximum=128)
        self.ring.assert_called_once_with(self.binding, self.guardian / 'health.sock', (123, 456),
                                          budget=self.budget)

    def test_packed_path_rejects_a_standalone_launch_even_if_valid(self):
        self.create_pack()
        (self.guardian / 'launch.json').write_bytes(self.fixed._json(self.launch))
        with self.assertRaisesRegex(ValueError, 'PACKED_LAUNCH_STANDALONE_CONFLICT'):
            self.open_client()
        self.query.assert_not_called()

    def test_packed_path_requires_exact_budget_and_committed_reference(self):
        self.create_pack()
        with self.assertRaisesRegex(ValueError, 'PACKED_LAUNCH_EXACT_BUDGET'):
            self.fixed.GuardianClient(self.guardian, self.emulator_sha, allow_mock=True)
        ref = self.state['logicalMemberRefs'].pop('launch.json')
        with self.assertRaisesRegex(ValueError, 'PACKED_LAUNCH_COMMITTED_REFERENCE'):
            self.open_client()
        for field, value in (('member', 'closure.json'), ('logicalBytes', 4097),
                             ('physicalBytes', 65537)):
            with self.subTest(field=field):
                self.state['logicalMemberRefs']['launch.json'] = {**ref, field: value}
                with self.assertRaisesRegex(ValueError, 'PACKED_LAUNCH_COMMITTED_REFERENCE'):
                    self.open_client()
        self.query.assert_not_called()

    def test_pack_rejects_wrong_source_context_and_bad_prefix(self):
        self.create_pack(context_changes={'sourceSHA256': 'c' * 64})
        with self.assertRaisesRegex(ValueError, 'PACKED_LAUNCH_COMMITTED_REFERENCE'):
            self.open_client()
        pack = self.create_pack()
        raw = pack.read_bytes()
        pack.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
        with self.assertRaisesRegex(ValueError, 'MEMBER_PACK_PHYSICAL_PREFIX_SHA'):
            self.open_client()
        self.query.assert_not_called()

    def test_failure_only_member_is_never_a_valid_launch(self):
        self.create_pack(failure_only=True)
        with self.assertRaisesRegex(ValueError, 'MEMBER_PACK_NORMAL_MEMBER_NOT_SEALED'):
            self.open_client()
        self.query.assert_not_called()

    def test_original_identity_guards_still_refuse(self):
        for field, value, reason in (
            ('healthSourceSHA256', '1' * 64, 'ORIGINAL_SOURCE_START_BINDING'),
            ('guardianSourceSHA256', '2' * 64, 'ORIGINAL_SOURCE_START_BINDING'),
            ('budgetRoot', str(self.repo / 'foreign'), 'EXACT_CAMPAIGN_FULL_SOURCE_BINDING'),
            ('pid', 322, 'ORIGINAL_SOURCE_START_BINDING'),
            ('processStart', 'different record', 'ORIGINAL_SOURCE_START_BINDING'),
        ):
            with self.subTest(field=field):
                launch = copy.deepcopy(self.launch)
                launch['healthBinding'][field] = value
                with patch.object(self, 'launch', launch):
                    self.create_pack()
                    with self.assertRaisesRegex(RuntimeError, reason):
                        self.open_client()
        self.query.assert_not_called()
        self.create_pack()
        self.query.return_value = 'PID reused'
        with self.assertRaisesRegex(RuntimeError, 'INITIAL_ACTUAL_PROCESS_START'):
            self.open_client()
        self.ring.assert_not_called()

    def test_legacy_slot_reads_standalone_original(self):
        guardian = self.repo / 'legacy' / 'guardian'
        guardian.mkdir(parents=True)
        (guardian / 'launch.json').write_bytes(self.fixed._json(self.launch))
        self.mock_socket_identity(guardian)
        client = self.fixed.GuardianClient(guardian, self.emulator_sha, allow_mock=True)
        self.assertEqual(client.binding, self.binding)
        self.query.assert_not_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)
