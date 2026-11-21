"""Verify A7 control publication against the retained authorization schema."""

import importlib.util
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import BASE_PATH, BUNDLE, REPO, initialize
from polygon_capsule import FIRST, SLOTS, canonical, load, sha, use_selected


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def capture_fixture(supervisor, refuse):
    actual_popen = subprocess.Popen
    code_sha = sha(Path(supervisor.__file__).read_bytes())
    outputs = ('print(\'{"status":"MOCK_EXIT0"}\')', 'raise SystemExit(3)')
    result = []
    for script, expected in zip(outputs, (0, 1), strict=True):
        with TemporaryDirectory(prefix='a7-capture-', dir=HERE) as scratch:
            root = Path(scratch)
            (root / 'evidence/betarc01/reports').mkdir(parents=True)
            args = SimpleNamespace(role=FIRST[0], image=None, gate_proof=[], execute=True)
            with patch.object(supervisor, 'REPO', root), \
                 patch.object(supervisor, 'prepare', return_value={'host': {}}), \
                 patch.object(supervisor.subprocess, 'Popen',
                     side_effect=lambda _argv, **kw: actual_popen([sys.executable, '-I', '-S', '-B', '-c', script], **kw)), \
                 redirect_stdout(StringIO()) as output:
                assert supervisor.run_capture(args, code_sha) == expected
                receipt = json.loads(output.getvalue())
                paths = supervisor.capture_paths()
                assert paths['terminal'].exists() is (expected == 1)
                if expected == 0:
                    fds = {k: supervisor.capture_open(paths[k], create=False) for k in ('control', 'stdout', 'stderr')}
                    try:
                        import os
                        rows = supervisor.capture_rows(fds['control'])
                        supervisor.capture_prefix(rows, fds, 1)
                        with paths['stdout'].open('r+b') as handle:
                            handle.write(b'X')
                        refuse('A7_CAPTURE_ORIGINAL_RAW_SHA', lambda: supervisor.capture_prefix(rows, fds, 1))
                    finally:
                        for fd in fds.values():
                            os.close(fd)
                result.append(receipt['status'])
    return result


def main():
    supervisor = module('a7_supervisor_fixture', REPO / 'planning/betarc01/beta-clean-01-supervisor.py')
    previous_test = module('a6_control_fixture', HERE.parent / 'a6/test_chain.py')
    previous_test.HERE = HERE
    base = initialize()
    digest = sha(BUNDLE.read_bytes())
    seal, sources, _, _ = load(BUNDLE, digest, BASE_PATH, base)
    assert digest == supervisor.SELECTED
    result = []
    with use_selected(BUNDLE, sources):
        from aeris_runtime import control_publications as controls
        from aeris_runtime import polygon_admission as scope
        from aeris_runtime.fence_component import SupervisorFence, observe_lock
        from aeris_runtime.handoff_registry import _asset
        from aeris_runtime.integrated_release import config, roles
        from aeris_runtime.runtime_zip import driver_ingress, selected_context

        assets, _ = _asset()
        locks = [Path(row['path']) for row in assets['locks']]
        locks.extend((REPO / 'evidence/betarc01/m4901/metadata-budget/metadata-ledger.lock',
                      REPO / 'evidence/betarc01/release-runtime-betasim25-repair02/lock'))
        fence = SupervisorFence.acquire(*locks, expected=[observe_lock(p) for p in locks])
        try:
            selection = selected_context(digest, base, seal, sources, fence, HERE / 'launcher.py', 0)
            with scope.select(selection), TemporaryDirectory(prefix='a7-control-', dir=HERE) as scratch:
                roots = Path(scratch)
                (roots / 'evidence/betarc01/reports').mkdir(parents=True)
                prefix = previous_test.review_prefix(digest, selection.source)
                spec = REPO / config()['profileSpec']
                args = SimpleNamespace(image=None, gate_proof=[])
                for name, slot, prev in zip(FIRST, SLOTS, prefix, strict=True):
                    inputs = supervisor.role_inputs(name, base, args, dispatchable=False)
                    row = roles()[name]
                    with patch.object(supervisor, 'REPO', roots):
                        paths, bounds, host, host_ref, auth = supervisor.build_publication(
                            name, selection, prev, {}, inputs, sha(Path(supervisor.__file__).read_bytes()))
                        actual = supervisor.report_original(paths['host'], host, bounds['host'])
                        assert actual == host_ref
                        ref = supervisor.report_original(paths['authorization'], auth, bounds['authorization'])
                        original = json.loads(Path(ref['path']).read_bytes())
                        controls.validate_authorization(original, candidate=digest, role=name, slot=slot,
                                                        role_plan_sha=selection.role_asset_sha, host_ref=actual)
                        previous_test.refuse('A7_AUTHORITY_PUBLICATION_SCOPE',
                            lambda: supervisor.report_original(paths['authorization'], auth, bounds['authorization']))
                        previous_test.refuse('EXACT_NEXT_ROLE',
                            lambda: supervisor.build_publication(name, selection, {**prev, 'completed': 6},
                                                                 {}, inputs, '0' * 64))
                        previous_test.refuse('AUTHORIZATION_TYPED_candidateSHA256',
                            lambda: controls.validate_authorization(original, candidate='0' * 64, role=name,
                                slot=slot, role_plan_sha=selection.role_asset_sha))
                    argv = supervisor.driver_args(name, row, spec, inputs, ref)
                    driver = driver_ingress(name, BUNDLE, digest, argv)
                    result.append({'role': name, 'slot': slot, 'previousClosed': prev['completed'],
                                   'programSHA256': driver['programSHA256'], 'hostSHA256': sha(canonical(host)),
                                   'authorizationSHA256': ref['sha256']})
        finally:
            fence.close()
    captures = capture_fixture(supervisor, previous_test.refuse)
    print(json.dumps({'candidateSHA256': digest, 'checks': result, 'mockCaptureResults': captures, 'registryPublished': False,
                      'actorStarted': False, 'scope': 'DISPOSABLE_CONTROL_ORIGINALS_AND_CLOSED_PREFIX'},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
