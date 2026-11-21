"""Read-only measurements using the exact A9 Inventory and publication deadline."""

from contextlib import contextmanager
import cProfile
import json
import os
from pathlib import Path
import pstats
import sys
import threading
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepared_admission

AREA = Path(__file__).resolve().parent
REPO = AREA.parents[1]
A9 = REPO / 'planning/beta-clean-01/a9'
sys.path[:0] = [str(A9), str(REPO)]
from build import BASE_PATH, BUNDLE, initialize
from polygon_capsule import canonical, load, sha, use_selected

PIN = '8b466a64e6a32f6eda692240b2c4e9fb9027efda5d15bc7e2e7de5e50421e1b8'


def main():
    stages = []

    def measure(name, fn):
        wall, cpu = time.monotonic_ns(), time.process_time_ns()
        try:
            value = fn()
        except BaseException as error:
            stages.append({'stage': name, 'wallNs': time.monotonic_ns() - wall,
                           'cpuNs': time.process_time_ns() - cpu, 'error': type(error).__name__ + ':' + str(error)})
            (AREA / 'runtime-failed-trace.json').write_text(json.dumps(stages, indent=2) + '\n')
            raise
        stages.append({'stage': name, 'wallNs': time.monotonic_ns() - wall,
                       'cpuNs': time.process_time_ns() - cpu})
        return value

    base = measure('candidate_full_validation', initialize)
    seal, sources, _, allocation = measure('a9_zip_load', lambda: load(BUNDLE, PIN, BASE_PATH, base))
    with use_selected(BUNDLE, sources):
        from aeris_runtime import polygon_admission as scope
        from aeris_runtime.admission_supervisor import read_predecessor
        from aeris_runtime.fence_component import SupervisorFence, observe_lock
        from aeris_runtime.handoff_registry import _asset, REGISTRY_CHARGE
        from aeris_runtime.integrated_release import config, roles
        from aeris_runtime.inventory import Inventory, observe_avd_baseline
        from aeris_runtime.metadata_budget import MetadataBudget, _Publication, _BaselineClaim
        from aeris_runtime.metadata_campaign import _read_cut, future_preview
        from aeris_runtime.startup_budget import require_budget
        from aeris_runtime.audit_receipt import normal_writer_qualification
        from aeris_runtime.handoff_registry import _read_registry, _read
        from aeris_runtime.obligation_reader import recheck_cut_originals, snapshot_from_cut
        from aeris_runtime.runtime_zip import selected_context

        asset, _ = _asset()
        locks = [Path(row['path']) for row in asset['locks']]
        locks += [REPO / 'evidence/betarc01/m4901/metadata-budget/metadata-ledger.lock',
                  REPO / 'evidence/betarc01/release-runtime-betasim25-repair02/lock']
        fence = SupervisorFence.acquire(*locks, expected=[observe_lock(p) for p in locks])
        try:
            selected = measure('selected_context', lambda: selected_context(PIN, base, seal, sources, fence,
                                                                           A9 / 'launcher.py', allocation))
            with scope.select(selected):
                raw, head, _ = measure('read_predecessor', lambda: read_predecessor(BASE_PATH, base))
                funding, _ = scope.cold_owner(raw, head, REGISTRY_CHARGE)
                case = REPO / 'evidence/betarc01' / roles()['fresh-install']['slot']
                spec = json.loads((REPO / config()['profileSpec']).read_bytes())
                baseline, baseline_raw = measure('observe_real_avd_baseline', lambda: observe_avd_baseline(spec['AVD']))
                inv = measure('real_inventory_construct', lambda: Inventory(case, REPO / 'planning/betarc01',
                              spec['AVD'], baseline, artifact_root=BASE_PATH.parent))
                cold = measure('real_cold_cut_with_inventory', lambda: _read_cut(inv, 'fresh-install', handoff_owner=funding))
                measure('real_cold_originals_recheck', lambda: recheck_cut_originals(REPO, cold['catalogue'], cold['filesystemCut']))
                measure('real_cold_projection_recompute', lambda: snapshot_from_cut(cold['catalogue'], cold['filesystemCut'],
                        cold['fundingOwner'], cold['observations'], expected_current=cold['currentBytes']))
                # No constructor, lock acquisition, claim or ledger mutation.
                # The real scan validates a typed publication capability and
                # its unchanged 2-second deadline against the original case.
                observer = object.__new__(MetadataBudget)
                observer.root = case / 'metadata-budget'
                observer.evidence = case
                observer.local = threading.local()
                observer.inventory = inv
                observer.inventory_fault = None
                observer._inventory_fault_error = None
                observer.mock = False
                observer._baseline_claim = _BaselineClaim(observer, spec['AVD'], baseline, baseline_raw)
                observer._baseline_original = observer._baseline_claim
                measure('real_source_epoch', observer._baseline_source_epoch)
                measure('real_fence_recheck', fence.check_ingress)
                measure('real_registry_recheck', lambda: _read_registry(REPO / scope.REGISTRY,
                                                                       selected_slots=tuple(s for _, s in cold['catalogue'].roles)))
                measure('real_future_preview', lambda: future_preview(case.name, cold['currentBytes'], inventory=inv, cold_cut=cold))
                measure('real_startup_require_budget', lambda: require_budget('fresh-install', remaining={
                    key: funding['remaining'][key] + funding['normalReserve'].get(key, 0)
                         + funding['normalCleanupReserve'].get(key, 0) for key in funding['remaining']}))
                measure('real_normal_writer_qualification', normal_writer_qualification)
                scan_start = time.monotonic_ns()
                token = _Publication(observer, scan_start + 2_000_000_000)
                observer.local.publication = token
                try:
                    measure('real_scan_under_2s', lambda: observer._scan_inventory(inv, scan_start, token))
                except TimeoutError:
                    pass
                finally:
                    token.active = False
                    observer.local.publication = None
                prepared = measure('prepared_cold_inventory_namespace_bracket', lambda: prepared_admission.prepare(
                    observer, lambda: _read_cut(inv, 'fresh-install', handoff_owner=funding),
                    observer._baseline_source_epoch, cold_deadline_ns=time.monotonic_ns() + 30_000_000_000))
                recovered = measure('prepared_commit_consume_under_2s', lambda: prepared_admission.consume(
                    observer, prepared, deadline_ns=time.monotonic_ns() + 2_000_000_000))
                assert recovered['metadataBytes'] == prepared.cold['currentBytes']
                try:
                    prepared_admission.consume(observer, prepared, deadline_ns=time.monotonic_ns() + 2_000_000_000)
                except ValueError as error:
                    assert str(error) == 'PREPARE_GENUINE_SINGLE_CONSUMPTION'
                else:
                    raise AssertionError('PREPARED_ADMISSION_REUSED')
                prepared_nodes = len(prepared.epoch)
                profiler = cProfile.Profile()
                profiler.enable()
                inv()
                profiler.disable()
                stats = pstats.Stats(profiler)
                calls = sorted(({'file': str(key[0]), 'line': key[1], 'function': key[2], 'calls': row[1],
                                  'selfSeconds': row[2], 'cumulativeSeconds': row[3]}
                                 for key, row in stats.stats.items()), key=lambda row: row['cumulativeSeconds'], reverse=True)
                projection = cold['cut'].as_dict()
        finally:
            fence.close()
    result = {'candidateSHA256': PIN, 'measurement': 'REAL_HOST_READONLY_NO_ACTORS_NO_LEDGER_WRITES',
              'stages': stages, 'profileInstrumentedForAttributionOnly': calls[:35],
              'coldProjection': projection, 'preparedNamespaceNodes': prepared_nodes, 'deadlineNs': 2_000_000_000,
              'producerPermitGranted': False, 'inventorySubstitution': False}
    (AREA / 'runtime-trace.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    print(json.dumps(stages, indent=2))


if __name__ == '__main__':
    main()
