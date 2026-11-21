"""Exercise the R2 startup path with the next source and a mock Guardian process."""

from contextlib import ExitStack
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REVISION = json.loads((HERE / 'source-revision.json').read_bytes())
R2 = ROOT / REVISION['baseCandidatePath']
AREA = 'planning.betasimrc02.runtime-betasim25-repair02'
STAGE = ROOT / AREA.replace('.', '/')
REL = 'aeris_runtime/host_health.py'
GUARD_PLAN = 'aeris_runtime/assets/integrated-release.json'
sys.path[:0] = [str(R2 / 'source'), str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)

from aeris_runtime import candidate, darwin_disk11, emulator, input_roles10, ipc_trace10
from aeris_runtime import member_pack, monitor, paths, pipeline_contract, product_runtime
from aeris_runtime import release_plan_h13, startup_budget, storage_profile
from aeris_runtime.metadata_budget import MetadataBudget


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_source():
    manifest = candidate.load(R2, REVISION['baseCandidateSHA256'])
    source = HERE / 'source' / REL
    change = REVISION['sourceReplacements'][REL]
    assert manifest['sourceSHA256'][REL] == change['previousSHA256']
    assert sha(source.read_bytes()) == change['sha256']
    assert manifest['sourceSHA256'][GUARD_PLAN] == REVISION['baseGuardPlanSHA256']
    spec = importlib.util.spec_from_file_location('aeris_runtime.host_health', source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, {**manifest, 'sourceSHA256': {**manifest['sourceSHA256'], REL: change['sha256']}}


class Startup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module, cls.manifest = load_source()

    def run_bootstrap(self, *, corrupt=False):
        with tempfile.TemporaryDirectory(prefix='codex-tmp-guardian-start-', dir=HERE) as folder:
            fixture = Path(folder)
            guardian = fixture / 'evidence/betarc01/m4901/guardian'
            guardian.mkdir(parents=True)
            case = guardian.parent
            (case / 'reports').mkdir()
            spec_path = fixture / 'fresh-emulator-spec.json'
            spec_raw = (STAGE / spec_path.name).read_bytes()
            spec_path.write_bytes(spec_raw)
            spec = json.loads(spec_raw)
            baseline = {'path': spec['AVD'], 'fileAllocations': {}, 'observedHostNs': 10}
            (case / 'avd-baseline.json').write_text(json.dumps(baseline))
            held = {**self.manifest, 'productSourceSHA256': {
                **self.manifest['productSourceSHA256'], spec_path.name: sha(spec_raw),
            }}
            emulator_sha = held['sourceSHA256']['aeris_runtime/emulator.py']
            budget = object.__new__(MetadataBudget)
            budget.evidence, budget.root, budget.mock = case, case / 'metadata-budget', False
            state = {'sourceIdentity': '2' * 64, 'evidenceRoot': str(case),
                     'budgetRoot': str(budget.root), 'logicalMemberRefs': {}}
            start = 'Wed Nov 11 20:04:00 2026'
            binding = {
                'version': 1, 'instance': '1' * 32, 'pid': 321, 'processStart': start,
                'guardianSourceSHA256': emulator_sha, 'healthSourceSHA256': self.module.source_sha(),
                'budgetSourceIdentity': state['sourceIdentity'], 'evidenceRoot': str(case),
                'budgetRoot': str(budget.root),
            }
            owner = SimpleNamespace(repo=fixture, root=case, planned_seconds=180,
                                    candidate=R2, digest=REVISION['baseCandidateSHA256'],
                                    manifest=held, spec_path=spec_path, spec=spec, specSHA256=sha(spec_raw),
                                    planning=fixture / 'planning/betarc01', artifacts=R2.parent,
                                    budget=None, check_deadline=Mock(), event=Mock())
            owner.health = lambda: product_runtime.WorkbenchRuntime.health(owner)
            def claim():
                owner.budget = budget
                return {'fixtureOnly': True}
            owner.claim_baseline = Mock(side_effect=claim)

            def start_guardian(argv):
                self.assertEqual(argv[argv.index('--root') + 1], str(guardian))
                launch = {'healthBinding': binding, 'guardianPID': 321, 'guardianProcessStart': start}
                context = {'profile': member_pack.PROFILE, 'case': case.name, 'role': 'fresh-install',
                           'sourceSHA256': state['sourceIdentity'], 'owner': 'guardian'}
                encoder = member_pack.Encoder(context)
                raw = storage_profile.encode_member_value('launch.json', launch)
                token, _ = encoder.prepare('launch.json', raw, final=True)
                state['logicalMemberRefs']['launch.json'] = encoder.commit(token)
                pack = bytes(encoder.physical)
                if corrupt:
                    pack = pack[:-1] + bytes([pack[-1] ^ 1])
                (guardian / 'normal-evidence.pack').write_bytes(pack)
                # Bootstrap observes presence and identity before the first RPC.
                (guardian / 'health.sock').touch()

            job = SimpleNamespace(start=Mock(side_effect=start_guardian), process=SimpleNamespace(pid=321))
            history = importlib.import_module(AREA + '.history_phase')
            reader = importlib.import_module(AREA + '.reader_contract')
            avd = importlib.import_module(AREA + '.bootstrap.avd_gate')
            with ExitStack() as stack:
                def replace(obj, name, **kwargs):
                    return stack.enter_context(patch.object(obj, name, **kwargs))
                stack.enter_context(patch.dict(sys.modules, {'aeris_runtime.host_health': self.module}))
                stack.enter_context(patch.dict(os.environ))
                replace(paths, 'repository', return_value=fixture)
                replace(release_plan_h13, 'repository', return_value=fixture)
                replace(pipeline_contract, 'require_closed_contract')
                replace(pipeline_contract, 'artifact_cap_contract')
                replace(history, 'require_consumed')
                replace(startup_budget, 'require_budget')
                baseline_gate = replace(startup_budget, 'require_budget_after_baseline')
                replace(input_roles10, 'inputs')
                replace(product_runtime.Campaign, 'create', return_value=SimpleNamespace(attempt=Mock()))
                replace(darwin_disk11, 'HostDiskObserver')
                replace(product_runtime, 'DiagnosticJob', return_value=job)
                replace(reader, 'rehearse')
                replace(avd, 'verify_pre_guardian', return_value=baseline)
                replace(candidate, 'allocated_artifact_union', return_value=36646912)
                replace(monitor, 'host_power', return_value={'AC': True, 'batteryPercent': 100})
                replace(MetadataBudget, 'snapshot', return_value=state)
                replace(MetadataBudget, 'require_real_actor', return_value=state)
                replace(MetadataBudget, 'write', side_effect=lambda _, path, raw: path.write_bytes(raw))
                query = replace(emulator, '_query', return_value=start)
                ring = replace(ipc_trace10, 'client_ring')
                replace(emulator, '_HEALTH_CLIENTS', new={})
                rpc = replace(self.module.GuardianClient, '__call__', autospec=True, return_value={'alive': True})
                if corrupt:
                    with self.assertRaisesRegex(ValueError, 'MEMBER_PACK_PHYSICAL_PREFIX_SHA'):
                        product_runtime.WorkbenchRuntime.bootstrap(owner)
                    query.assert_not_called()
                    ring.assert_not_called()
                    rpc.assert_not_called()
                    owner.event.assert_not_called()
                else:
                    self.assertEqual(product_runtime.WorkbenchRuntime.bootstrap(owner), {'fixtureOnly': True})
                    query.assert_called_once_with(['ps', '-p', '321', '-o', 'lstart='],
                                                  budget, guardian, maximum=128)
                    client = rpc.call_args.args[0]
                    self.assertIs(type(client), self.module.GuardianClient)
                    self.assertEqual(client.binding, binding)
                    ring.assert_called_once()
                    owner.event.assert_called_once_with('GUARDIAN_READY', {
                        'PID': 321, 'admission': {'fixtureOnly': True},
                    })
                baseline_gate.assert_called_once_with('fresh-install', budget)
                job.start.assert_called_once()
                self.assertFalse((guardian / 'launch.json').exists())

    def test_fresh_bootstrap_reads_packed_launch_before_first_rpc(self):
        self.run_bootstrap()

    def test_corrupt_launch_stops_bootstrap_before_ready(self):
        self.run_bootstrap(corrupt=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
