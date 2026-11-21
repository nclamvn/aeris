"""Exercise the overlay and frozen role plan with fixture-only actor boundaries."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
AREA = Path('planning/betasimrc02/runtime-betasim25-repair01')
AREA_IMPORT = '.'.join(AREA.parts)
CANDIDATE = ROOT / 'evidence/nativejournal17/candidates/bf9139b37d36a773cf4403f6f392b4035a5554a37a615e541d354042629ea9f3'
FILES = (
    AREA / 'bootstrap/admission.py',
    AREA / 'bootstrap/avd_gate.py',
    AREA / 'bootstrap/guarded_transport.py',
    AREA / 'reader_contract.py',
    AREA / 'fresh-emulator-spec.json',
    Path('planning/betaandroid01/fresh/runner.py'),
    Path('planning/betaandroid01/fresh/replay.py'),
    Path('planning/betaandroid01/native/src/vn/rtr/aeris/mission/FreshRegistryReceiver17.java'),
)
MIB = 2**20


class InertBoundary(RuntimeError):
    pass


class FreshSlotOverlay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory(prefix='codex-tmp-slot-proof-', dir=HERE)
        cls.addClassCleanup(scratch.cleanup)
        cls.fixture = Path(scratch.name)
        for rel in FILES:
            dest = cls.fixture / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((ROOT / rel).read_bytes())
        subprocess.run(
            ['patch', '-s', '-p1', '-i', str(HERE / 'slot-binding.patch')],
            cwd=cls.fixture / AREA, check=True,
        )
        original_sys_path = sys.path[:]
        cls.addClassCleanup(sys.path.__setitem__, slice(None), original_sys_path)
        sys.path[:0] = [str(cls.fixture), str(CANDIDATE / 'source'), str(ROOT)]
        environment = patch.dict(os.environ, {'AERIS_REPOSITORY_ROOT': str(ROOT)})
        environment.start()
        cls.addClassCleanup(environment.stop)
        from aeris_runtime import candidate, metadata_budget, monitor, paths, release_plan_h13
        cls.candidate = candidate
        cls.monitor = monitor
        cls.paths = paths
        cls.plan = release_plan_h13
        cls.metadata = metadata_budget
        cls.reader = importlib.import_module(AREA_IMPORT + '.reader_contract')
        cls.adapter = cls.reader.adapter
        cls.spec_path = cls.fixture / AREA / 'fresh-emulator-spec.json'
        spec = json.loads(cls.spec_path.read_bytes())
        home = cls.fixture / '.local/betaintegrated01/betasim-runtime-betasim25-repair01'
        spec.update(ANDROID_USER_HOME=str(home), AVD=str(home / 'avd/aeris-beta-m1.avd'),
                    argv=cls.reader.avd_gate.expected_argv(cls.fixture))
        cls.spec_path.write_text(json.dumps(spec, sort_keys=True) + '\n')
        cls.spec = spec
        cls.held = json.loads((CANDIDATE / 'candidate.json').read_bytes())
        cls.pins = {str(rel): hashlib.sha256((cls.fixture / rel).read_bytes()).hexdigest()
                    for rel in FILES}

    def setUp(self):
        for module in (self.paths, self.plan):
            self.enterContext(patch.object(module, 'repository', return_value=self.fixture))

    def owner(self, slot):
        manifest = {**self.held, 'productSourceSHA256': self.pins,
                    'productInputClosure': {'pins': self.pins}}
        return SimpleNamespace(
            repo=self.fixture, root=self.fixture / 'evidence/betarc01' / slot,
            manifest=manifest, spec_path=self.spec_path, spec=self.spec,
            specSHA256=hashlib.sha256(self.spec_path.read_bytes()).hexdigest(),
            candidate=CANDIDATE, planned_seconds=180,
            budget=SimpleNamespace(mock=False, require_real_actor=Mock()),
            case={'phase': 'CREATED', 'APStarted': False, 'companion': None,
                  'device': SimpleNamespace(sequence=0)},
            guardian=SimpleNamespace(start=Mock(side_effect=AssertionError('no actor may start'))),
            check=Mock(),
        )

    def test_guardian_reaches_power_boundary_only_for_fresh_slot(self):
        for slot in ('m4701', 'm4802', 'r860'):
            with self.subTest(slot=slot), patch.object(self.monitor, 'host_power') as power:
                owner = self.owner(slot)
                with self.assertRaisesRegex(ValueError, 'FRESH_SLOT_AND_CAPS'):
                    self.adapter.start_guardian(owner, [])
                power.assert_not_called()
                owner.budget.require_real_actor.assert_not_called()
                owner.guardian.start.assert_not_called()
        owner = self.owner('m4801')
        with patch.object(self.candidate, 'allocated_artifact_union', return_value=35 * MIB) as artifact,              patch.object(self.monitor, 'host_power', side_effect=InertBoundary('HOST_POWER')) as power:
            with self.assertRaisesRegex(InertBoundary, 'HOST_POWER'):
                self.adapter.start_guardian(owner, [])
        artifact.assert_called_once_with(CANDIDATE.parent)
        power.assert_called_once_with()
        owner.budget.require_real_actor.assert_called_once_with()
        owner.guardian.start.assert_not_called()

    def test_install_reaches_live_artifact_boundary_only_for_fresh_slot(self):
        for slot in ('m4701', 'm4802', 'r860', 'm4801'):
            with self.subTest(slot=slot), patch.object(
                self.candidate, 'allocated_artifact_union', side_effect=InertBoundary('ARTIFACT_WALK'),
            ) as artifact:
                owner = self.owner(slot)
                if slot == 'm4801':
                    with self.assertRaisesRegex(InertBoundary, 'ARTIFACT_WALK'):
                        self.adapter.run_owned(owner, 'fixture')
                    artifact.assert_called_once_with(CANDIDATE.parent)
                    owner.budget.require_real_actor.assert_called_once_with()
                else:
                    with self.assertRaisesRegex(ValueError, 'EXACT_FRESH_ROLE_ONLY'):
                        self.adapter.run_owned(owner, 'fixture')
                    artifact.assert_not_called()
                    owner.budget.require_real_actor.assert_not_called()
                owner.guardian.start.assert_not_called()
        owner = self.owner('m4801')
        owner.root = self.fixture / 'other/m4801'
        with self.assertRaisesRegex(ValueError, 'EXACT_FRESH_ROLE_ONLY'):
            self.adapter.run_owned(owner, 'fixture')

    def test_real_reader_and_held_slot_plan_refuse_drift(self):
        owner = self.owner('m4801')
        proof = self.reader.rehearse(owner)
        self.assertTrue(proof['loadedReaderSourceVerifiedBeforeUse'])
        self.assertFalse(proof['executionAuthorized'])
        self.assertFalse(proof['actorStarted'])
        selected = self.reader.admission.selected_fresh_case(owner)
        self.assertEqual(selected, self.fixture / 'evidence/betarc01/m4801')
        self.assertEqual((self.reader.admission.SECONDS, self.reader.admission.FRESH_ARTIFACT_CAP,
                          self.reader.admission.FRESH_METADATA_CAP), (180, 40 * MIB, 101 * MIB))
        actual = self.plan.role('fresh-install')
        with patch.object(self.plan, 'role', return_value={**actual, 'slot': 'm4701'}):
            with self.assertRaisesRegex(ValueError, 'SELECTED_ROLE_PLAN'):
                self.reader.rehearse(owner)
        owner.manifest['sourceSHA256'] = {**self.held['sourceSHA256'], self.plan.ASSET: '0' * 64}
        with self.assertRaisesRegex(ValueError, 'HELD_ROLE_PLAN'):
            self.reader.rehearse(owner)

    def test_existing_capacity_and_actor_guards_still_refuse(self):
        owner = self.owner('m4801')
        with patch.object(self.metadata, 'CAP', 100 * MIB):
            with self.assertRaisesRegex(ValueError, 'FRESH_SLOT_AND_CAPS'):
                self.adapter.require_fresh_capacity(owner, preboot=True)
            owner.budget.require_real_actor.assert_not_called()
        owner.budget.require_real_actor.side_effect = InertBoundary('ACTOR_BUDGET')
        with self.assertRaisesRegex(InertBoundary, 'ACTOR_BUDGET'):
            self.adapter.require_fresh_capacity(owner, preboot=True)
        owner.budget.require_real_actor.side_effect = None
        with patch.object(self.candidate, 'allocated_artifact_union', return_value=40 * MIB + 1):
            with self.assertRaisesRegex(ValueError, 'LIVE_ARTIFACT_CAP'):
                self.adapter.require_fresh_capacity(owner, preboot=True)
        with patch.object(self.candidate, 'allocated_artifact_union', return_value=40 * MIB),              patch.object(self.monitor, 'host_power', return_value={'AC': False, 'batteryPercent': 29}):
            with self.assertRaisesRegex(ValueError, 'POWER_BELOW_ENTRY_REQUIREMENT'):
                self.adapter.require_fresh_capacity(owner, preboot=True)
        with patch.object(self.candidate, 'allocated_artifact_union', return_value=40 * MIB), \
             patch.object(self.monitor, 'host_power', return_value={'AC': True, 'batteryPercent': 100}), \
             patch('shutil.disk_usage', return_value=SimpleNamespace(free=10 * MIB)):
            with self.assertRaisesRegex(ValueError, 'FRESH_AVD_DISK_BELOW_BOOTSTRAP_REQUIREMENT'):
                self.adapter.require_fresh_capacity(owner, preboot=True)
        owner.guardian.start.assert_not_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)
