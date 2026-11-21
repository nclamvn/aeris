"""Replay the pinned launch transaction suite on A9 through its ZIP launcher."""

from contextlib import contextmanager
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SUITE = HERE.parent / 'launch-transaction'
sys.path.insert(0, str(HERE))
sys.path.append(str(SUITE))
import launcher
from build import BASE_PATH, BUNDLE, exact, initialize
from polygon_capsule import load, parent_sources, sha, use_selected

PIN = '8b466a64e6a32f6eda692240b2c4e9fb9027efda5d15bc7e2e7de5e50421e1b8'


def worker(home, mode, exercise):
    """Select the real package; substitute test I/O at the host actor boundary."""
    chosen = launcher.use_selected

    @contextmanager
    def selected(path, sources):
        with chosen(path, sources):
            from aeris_runtime import admission_supervisor
            from aeris_runtime.launch_namespace import LaunchNamespace, Namespace

            def fixture_host(archive, digest, base_path, base, data, allocation, policy, entry,
                             authorization, on_received, requested_role):
                assert archive == BUNDLE and digest == PIN and base_path == BASE_PATH
                assert entry == HERE / 'launcher.py' and policy.DIAGNOSTIC_AUTHORIZED is True
                assert policy.ARTIFACT_CAP == 40 * 2**20 + 84 * 1024 and policy.DIAGNOSTIC_GRANT == 148 * 1024
                assert authorization is None and on_received is None and requested_role is None
                assert LaunchNamespace.__module__ == 'aeris_runtime.launch_namespace'
                assert Namespace.__module__ == 'aeris_runtime.launch_namespace'
                result = exercise(home, mode)
                result['launcherSHA256'] = sha(entry.read_bytes())
                result['a9SHA256'] = digest
                result['hostActorBoundary'] = 'FIXTURE'
                return result

            with patch.object(admission_supervisor, 'host_entry', fixture_host):
                yield

    with patch.object(launcher, 'use_selected', selected):
        return launcher.run(BUNDLE, PIN)


def suite_source():
    original = SUITE / 'test_transaction.py'
    raw = original.read_bytes()
    pins = json.loads((SUITE / 'verification.json').read_bytes())['suiteSHA256']
    assert sha(raw) == pins[original.name]

    def change(before, after):
        nonlocal raw
        raw = exact(raw, before, after)

    change("A8 = HERE.parent / 'a8'", 'A8 = HERE')
    change("PIN = '762c57d46eaf15ede9bc6dc1a7da830f08d3b471a91e604a2f736146b27670a6'", f'PIN = {PIN!r}')
    change("    from aeris_runtime.handoff_registry import REGISTRY_CHARGE, _read_registry",
           """    from aeris_runtime.handoff_registry import REGISTRY_CHARGE, _read_registry
    from aeris_runtime.launch_namespace import LaunchNamespace
    from polygon_capsule import parent_sources""")
    change("""    check_a8 = sealed_a8_loop(selected['aeris_runtime/admission_supervisor.py'],""",
           """    _, prior, _, _ = parent_sources(BASE_PATH, manifest)
    check_a8 = sealed_a8_loop(prior['aeris_runtime/admission_supervisor.py'],""")
    change('    def check(expected):', '    live_namespace = None\n\n    def check(expected):')
    change('            observed.check(expected)', '            live_namespace.revalidate()')
    change("""            observed.adopt(scope.REGISTRY)
        check(expected_registry)""", """            observed.adopt(scope.REGISTRY)
        live_namespace.registry_created()
        check(expected_registry)""")
    change("""            if obj.created_root:
                observed.adopt(scope.ROOT)
            yield""", """            yield""")
    change("""        for marker in markers:
            observed.adopt(marker, regular=True)
        assert audit""", """        live_namespace.audit_consumed(audit)
        assert audit""")
    change("""        observed.adopt(scope.PROFILE)
        case.mkdir()
        observed.adopt(SCOPE + '/' + current_slot)""",
           """        live_namespace.record_directory('profile', home / scope.PROFILE)
        case.mkdir()
        live_namespace.record_directory('slot', case)""")
    change("""        result['checkpoints'].append('ledger-and-baseline-durable')""",
           """        assert live_namespace.created[-1] == scope.ROOT
        result['checkpoints'].append('ledger-and-baseline-durable')""")
    change("""                def execute():
                    check(())""",
           """                def execute():
                    nonlocal live_namespace
                    live_namespace = LaunchNamespace(home, CURRENT)
                    check(())""")
    change("""                    return transfer.publish_and_consume(CURRENT, home / scope.REGISTRY, old, consume)""",
           """                    transfer.namespace = live_namespace
                    return transfer.publish_and_consume(CURRENT, home / scope.REGISTRY, old, consume)""")
    change("""def child(home, mode):
    base = initialize()
    _, selected, _, _ = load(BUNDLE, PIN, BASE_PATH, base)
    with use_selected(BUNDLE, selected):
        return same_process(home, mode)
""", """def child(home, mode):
    return launch_fixture_worker(home, mode, same_process)
""")
    return raw


if __name__ == '__main__':
    # Execute the pinned regression suite with exact, fixture-only substitutions.
    launch_fixture_worker = worker
    exec(compile(suite_source(), __file__, 'exec'), globals())
