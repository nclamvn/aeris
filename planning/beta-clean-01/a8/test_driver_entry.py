"""Run all six selected driver programs through the real read-only inventory."""

from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import A7, BASE_PATH, BUNDLE, PROFILE, REPO, initialize, original_module
from polygon_capsule import FIRST, SLOTS, load, sha, use_selected


def assert_fresh():
    evidence = REPO / 'evidence/betarc01'
    paths = [*(evidence / slot for slot in SLOTS), evidence / 'release-runtime-betasim25-repair04',
             evidence / 'reports/betasim25-repair04-ownership',
             REPO / '.local/betaintegrated01/betasim-runtime-betasim25-repair04']
    assert not any(os.path.lexists(p) for p in paths)
    assert not list((evidence / 'reports').glob('betasim25-repair04-*'))


def args_for(driver, rows, role, digest):
    row = rows[role]
    argv = driver.argv_for(role, digest)
    if row['driver'] in ('native', 'maintenance', 'owner'):
        node = shutil.which('node')
        assert node and Path(node).is_file()
        argv += ['--node', node]
    if row['driver'] in ('maintenance', 'owner'):
        previous = SLOTS[FIRST.index(role) - 1]
        storage = REPO / 'evidence/betarc01' / previous / 'reports/native-storage-anchor-rc02.json'
        argv += ['--storage-anchor', str(storage), '--storage-anchor-sha', '0' * 64]
    if row['driver'] == 'owner':
        prior = json.loads((A7 / 'chain-rehearsal.json').read_bytes())
        argv += ['--image', prior['raw']['image']]
    return argv


def main():
    assert_fresh()
    base = initialize()
    digest = sha(BUNDLE.read_bytes())
    seal, sources, _, allocated = load(BUNDLE, digest, BASE_PATH, base)
    driver = original_module('a6_test_entry_source', HERE.parent / 'a6/test_chain.py')
    driver.BUNDLE = BUNDLE
    results = []
    with use_selected(BUNDLE, sources):
        from aeris_runtime.fence_component import SupervisorFence, observe_lock
        from aeris_runtime.handoff_registry import _asset
        from aeris_runtime.integrated_release import roles
        from aeris_runtime.polygon_admission import select
        from aeris_runtime.runtime_zip import dispatch_driver, inspect_driver, selected_context

        assets, _ = _asset()
        locks = [Path(row['path']) for row in assets['locks']]
        locks.extend((REPO / 'evidence/betarc01/m4901/metadata-budget/metadata-ledger.lock',
                      REPO / 'evidence/betarc01/release-runtime-betasim25-repair02/lock'))
        held = SupervisorFence.acquire(*locks, expected=[observe_lock(p) for p in locks])
        try:
            context = selected_context(digest, base, seal, sources, held, HERE / 'launcher.py', allocated)
            rows = roles()
            with select(context):
                for role, slot in zip(FIRST, SLOTS, strict=True):
                    argv = args_for(driver, rows, role, digest)
                    before = dict(os.environ)
                    with redirect_stdout(io.StringIO()) as output:
                        entry = inspect_driver(role, BUNDLE, digest, argv)
                    result = json.loads(output.getvalue())
                    assert result['status'] == 'DRIVER_ARTIFACT_PATHS_VERIFIED' and result['slot'] == slot
                    assert result['candidateSHA256'] == digest and result['candidateZIP'] == str(BUNDLE)
                    assert result['artifactCandidateDirectory'] == str(BASE_PATH)
                    assert result['artifactRoot'] == str(BASE_PATH.parent)
                    assert result['artifactUnionBytes'] > 0 and result['metadataCurrentBytes'] > 0
                    assert not result['actorsStarted'] and not result['slotCreated']
                    assert os.environ == before
                    driver.refuse('SAME_SUPERVISOR_WRITER_REQUIRED',
                                  lambda: dispatch_driver(role, BUNDLE, digest, argv))
                    wrong = argv[:]
                    wrong[wrong.index('--candidate') + 1] = str(BASE_PATH)
                    driver.refuse('EXACT_CANDIDATE_ARGV_SCOPE',
                                  lambda: inspect_driver(role, BUNDLE, digest, wrong))
                    results.append({**result, 'role': role, 'programSHA256': entry['programSHA256']})
                    assert_fresh()
        finally:
            held.close()
    print(json.dumps({'candidateSHA256': digest, 'profileSHA256': sha(PROFILE.read_bytes()),
                      'roles': results, 'actualDriverEntrypoints': True, 'registryPublished': False,
                      'writerAuthorityGranted': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
