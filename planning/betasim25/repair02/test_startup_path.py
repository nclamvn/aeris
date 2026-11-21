"""R2 composed source path with explicit inert guard and subprocess seams."""
from contextlib import ExitStack
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REL = Path('planning/betasimrc02/runtime-betasim25-repair02')
STAGE = ROOT / REL
AREA = '.'.join(REL.parts)
ARTIFACT = ROOT / 'evidence/nativejournal17/candidates'
R1 = ARTIFACT / 'bf9139b37d36a773cf4403f6f392b4035a5554a37a615e541d354042629ea9f3'
FIXTURE_SHA = 'a' * 64
FIXTURE_CANDIDATE = ARTIFACT / FIXTURE_SHA
CASE = ROOT / 'evidence/betarc01/m4901'
R2_ESCROW = ROOT / 'evidence/betarc01/release-runtime-betasim25-repair02'
R2_REGISTRY = ROOT / 'evidence/betarc01/reports/betasim25-repair02-ownership'
SPEC = STAGE / 'fresh-emulator-spec.json'
PACKAGE = STAGE / 'runtime/source/aeris_runtime'
MIB = 2**20
sys.path[:0] = [str(PACKAGE.parent), str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)

from aeris_runtime import candidate, darwin_disk11, entry as runtime_entry, handoff_registry, input_roles10
from aeris_runtime import monitor, pipeline_contract, product_runtime, release_plan_h13
from aeris_runtime import startup_budget
from aeris_runtime.product_inputs import validate

E = importlib.import_module(AREA + '.entry')
X = importlib.import_module(AREA + '.early_epoch')
H = importlib.import_module(AREA + '.history_phase')
A = importlib.import_module(AREA + '.administrative')
L = importlib.import_module(AREA + '.lifecycle')
R = importlib.import_module(AREA + '.reader_contract')


class InertBoundary(RuntimeError):
    pass


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class StartupPath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = validate()
        cls.contract = pipeline_contract.require_closed_contract()
        cls.eligibility = H.support_contract(cls.graph)
        cls.manifest = {**json.loads((R1 / 'candidate.json').read_bytes()),
                        'label': 'betasim25-repair02-fixture-only',
                        'sourceSHA256': {str(p.relative_to(PACKAGE.parent)): sha(p.read_bytes())
                                         for p in PACKAGE.rglob('*') if p.is_file()},
                        'productInputClosure': cls.graph, 'productSourceSHA256': cls.graph['pins']}

    def setUp(self):
        self.enterContext(patch.dict(os.environ, clear=False))
        self.addCleanup(setattr, E, '_ATTEMPT_READY', None)
        self.assertFalse(any(p.exists() for p in (CASE, R2_ESCROW, R2_REGISTRY, L.EVIDENCE, FIXTURE_CANDIDATE)))
        self.addCleanup(self.assert_protected_absence)

    def assert_protected_absence(self):
        self.assertFalse(any(p.exists() for p in (CASE, R2_ESCROW, R2_REGISTRY, L.EVIDENCE, FIXTURE_CANDIDATE)))

    def owner(self, root=CASE):
        owner = SimpleNamespace(
            repo=ROOT, root=root, planned_seconds=180, candidate=FIXTURE_CANDIDATE,
            digest=FIXTURE_SHA, manifest=self.manifest, planning=ROOT / 'planning/betarc01',
            artifacts=ARTIFACT, spec_path=SPEC, spec=json.loads(SPEC.read_bytes()),
            specSHA256=sha(SPEC.read_bytes()), budget=None, check_deadline=Mock(),
        )
        return owner

    def test_old_exact_guard_is_red_with_selected_r2_slot(self):
        old = importlib.import_module('planning.betasimrc02.runtime-betasim25-repair01.bootstrap.guarded_transport')
        owner = self.owner()
        owner.budget = SimpleNamespace(mock=False, require_real_actor=Mock())
        self.assertEqual(old.SLOT, 'm4701')
        self.assertEqual(release_plan_h13.case_root('fresh-install'), CASE)
        with self.assertRaisesRegex(ValueError, 'FRESH_OWNER_FRESH_SLOT_AND_CAPS'):
            old.require_fresh_capacity(owner, preboot=True)
        owner.budget.require_real_actor.assert_not_called()

    def test_real_owner_bootstrap_dispatches_r2_adapter_until_host_power(self):
        owner = self.owner()
        budget = SimpleNamespace(root=CASE / 'metadata-budget', mock=False, snapshot=Mock(return_value={
            'remaining': {}, 'normalReserve': {}, 'normalCleanupReserve': {}}),
            require_real_actor=Mock())
        def claim():
            owner.budget = budget
            return {'fixtureOnly': True}
        owner.claim_baseline = Mock(side_effect=claim)
        campaign = SimpleNamespace(attempt=Mock(return_value='fixture'))
        guardian = SimpleNamespace(start=Mock(side_effect=AssertionError('Guardian must not start')))
        with ExitStack() as stack:
            stack.enter_context(patch.object(H, 'require_consumed'))
            stack.enter_context(patch.object(startup_budget, 'require_budget'))
            paid_baseline_gate = stack.enter_context(patch.object(startup_budget, 'require_budget_after_baseline'))
            stack.enter_context(patch.object(input_roles10, 'inputs'))
            stack.enter_context(patch.object(product_runtime.Campaign, 'create', return_value=campaign))
            stack.enter_context(patch.object(darwin_disk11, 'HostDiskObserver'))
            stack.enter_context(patch.object(product_runtime, 'DiagnosticJob', return_value=guardian))
            artifact = stack.enter_context(patch.object(candidate, 'allocated_artifact_union', return_value=35 * MIB))
            power = stack.enter_context(patch.object(monitor, 'host_power', side_effect=InertBoundary('HOST_POWER')))
            with self.assertRaisesRegex(InertBoundary, 'HOST_POWER'):
                product_runtime.WorkbenchRuntime.bootstrap(owner)
        power.assert_called_once_with()
        paid_baseline_gate.assert_called_once_with('fresh-install', budget)
        self.assertEqual(artifact.call_args_list, [call(ARTIFACT), call(ARTIFACT)])
        budget.require_real_actor.assert_called_once_with()
        guardian.start.assert_not_called()
        self.assertEqual(owner.storage_profile['role'], 'fresh-install')
        self.assertEqual(Path(R.adapter.__file__), STAGE / 'bootstrap/guarded_transport.py')

    def test_held_driver_dispatch_resolves_exact_case_before_owner_creation(self):
        from aeris_runtime import preview10
        argv = [str(STAGE / 'fresh.py'), '--candidate', str(FIXTURE_CANDIDATE),
                '--candidate-sha', FIXTURE_SHA, '--spec', str(SPEC)]
        with ExitStack() as stack:
            stack.enter_context(patch.object(candidate, 'load', return_value=self.manifest))
            stack.enter_context(patch.object(runtime_entry, 'module_origin_receipt'))
            stack.enter_context(patch.object(preview10, 'preview', return_value={
                'metadataAdmitted': True, 'artifactAdmitted': True, 'diskAdmitted': True,
                'fixtureOnly': True}))
            execution = stack.enter_context(patch.object(release_plan_h13, 'require_execution'))
            owner = stack.enter_context(patch.object(product_runtime, 'WorkbenchRuntime',
                                                      side_effect=InertBoundary('OWNER_CONSTRUCTOR')))
            with self.assertRaisesRegex(InertBoundary, 'OWNER_CONSTRUCTOR'):
                E.owned_driver_dispatch('fresh-install', argv, self.graph)
        execution.assert_called_once_with('fresh-install', FIXTURE_SHA, None, None)
        owner.assert_called_once_with(FIXTURE_CANDIDATE, FIXTURE_SHA, evidence=CASE,
                                      planning=ROOT / 'planning/betarc01', spec=SPEC, seconds=180)

    def test_same_reader_and_capacity_reject_wrong_slot_or_guard(self):
        owner = self.owner()
        owner.budget = SimpleNamespace(mock=False, require_real_actor=Mock())
        proof = R.rehearse(owner)
        self.assertTrue(proof['loadedReaderSourceVerifiedBeforeUse'])
        self.assertFalse(proof['executionAuthorized'])
        self.assertEqual(R.admission.selected_fresh_case(owner), CASE)
        for name in ('m4701', 'm4801', 'm4902', 'r880'):
            foreign = self.owner(CASE.with_name(name))
            foreign.budget = owner.budget
            with self.subTest(slot=name), self.assertRaisesRegex(ValueError, 'FRESH_SLOT_AND_CAPS'):
                R.adapter.require_fresh_capacity(foreign, preboot=True)
        owner.budget.require_real_actor.assert_not_called()
        with patch.object(candidate, 'allocated_artifact_union', return_value=40 * MIB + 1):
            with self.assertRaisesRegex(ValueError, 'LIVE_ARTIFACT_CAP'):
                R.adapter.require_fresh_capacity(owner, preboot=True)
        with patch.object(candidate, 'allocated_artifact_union', return_value=35 * MIB),              patch.object(monitor, 'host_power', return_value={'AC': False, 'batteryPercent': 29}):
            with self.assertRaisesRegex(ValueError, 'POWER_BELOW_ENTRY_REQUIREMENT'):
                R.adapter.require_fresh_capacity(owner, preboot=True)

    def test_supervisor_builds_owned_dispatch_and_stops_at_popen(self):
        self.assertTrue(self.eligibility['supported'], self.eligibility['reasons'])
        self.assertFalse(self.eligibility['actorAuthorityGranted'])
        args = ['entry.py', '--candidate', FIXTURE_SHA, '--role', 'fresh-install',
                '--through', 'fresh-install']
        cap = {'path': str(HERE / 'fixture-unused-authorization.json'), 'sha256': 'c' * 64}
        host = {'path': str(HERE / 'fixture-unused-host.json'), 'sha256': 'd' * 64}
        journal = SimpleNamespace(state={'rows': []}, context={})
        def append(kind, raw, *, role, encoded_limit):
            journal.state['rows'].append({'kind': kind, 'raw': raw, 'role': role,
                                          'encodedBytes': len(raw), 'failure': False})
        journal.append = Mock(side_effect=append)
        admission = {'diskWholeAdmitted': True, 'artifactWholeAdmitted': True,
                     'metadataSourceInventoryAdmitted': True, 'actualFreeBytes': 45 * 2**30,
                     'requiredWholeFreeBytes': 34 * 2**30, 'currentHostMetadataBytes': 50 * MIB,
                     'futureSharedMetadataBytes': 50 * MIB, 'metadataCapBytes': 101 * MIB,
                     'artifactCurrentBytes': 35 * MIB, 'fixtureOnly': True}
        offsets = {'stdout': 0, 'stderr': 0}
        with ExitStack() as stack:
            def replace(obj, field, **opts):
                return stack.enter_context(patch.object(obj, field, **opts))
            replace(sys, 'argv', new=args)
            replace(X, 'acquire_supervisor')
            replace(X, 'prepare_registry')
            replace(X, 'root_spawn_kwargs', return_value={'env': {'FIXTURE_NO_AUTHORITY': '1'}})
            replace(L, 'arm_attempt')
            replace(L, 'initialize_cohort')
            replace(E, 'require_whole_objective', return_value={'fixtureOnly': True})
            replace(E, 'admission_assess', return_value=admission)
            replace(E, 'owned_preserved_failed_slot', return_value={'fixtureOnly': True})
            replace(E, 'supervisor_publish_control', return_value=(host, cap))
            replace(E, 'supervisor_prefix_budget', return_value={'admitted': True, 'fixtureOnly': True})
            replace(A, 'open_journal', return_value=journal)
            replace(A, 'progress', return_value=[])
            replace(A, 'normal_layout_allocated', return_value=0)
            replace(A, 'offsets', return_value=offsets)
            replace(A, 'record_capture_observation')
            replace(H, 'support_contract', return_value=self.eligibility)
            replace(candidate, 'load', return_value=self.manifest)
            replace(runtime_entry, 'module_origin_receipt', return_value={'fixtureOnly': True})
            replace(monitor, 'host_power', return_value={'AC': True, 'batteryPercent': 100})
            arena = importlib.import_module(AREA + '.raw_arena')
            replace(arena.Arena, 'ensure')
            popen = replace(subprocess, 'Popen', side_effect=InertBoundary('OWNED_ROOT_POPEN'))
            with self.assertRaisesRegex(InertBoundary, 'OWNED_ROOT_POPEN'):
                E.supervisor_main()
        popen.assert_called_once()
        argv = popen.call_args.args[0]
        self.assertEqual(argv[:7], [sys.executable, '-I', '-S', '-B', str(STAGE / 'entry.py'),
                                    '--mode', 'owned'])
        self.assertEqual(argv[argv.index('--candidate') + 1], str(FIXTURE_CANDIDATE))
        self.assertEqual(argv[argv.index('--role') + 1], 'fresh-install')
        self.assertEqual(popen.call_args.kwargs['env'], {'FIXTURE_NO_AUTHORITY': '1'})
        self.assertEqual(len(journal.state['rows']), 1)

    def test_real_successor_asset_binds_both_predecessors(self):
        asset, _ = handoff_registry._asset()
        owner = handoff_registry.source_projection_owner()
        self.assertEqual(asset['slots'][0], 'm4901')
        self.assertEqual(len(asset['locks']), 4)
        self.assertEqual(owner['remaining']['campaign'], 978944)
        self.assertEqual(sum(sum(row.values()) for row in owner['inFlight'].values()), 282624)
        self.assertEqual(L.verify_retained_history()['retainedFiles'], 117)


if __name__ == '__main__':
    unittest.main(verbosity=2)
