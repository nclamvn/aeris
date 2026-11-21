"""Admission and writer reception for the sealed audit candidate."""

import argparse
import json
import os
from pathlib import Path
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BUNDLE = HERE / 'polygon-capsule.zip'
LOADER = HERE.parent / 'a4/polygon_capsule.py'
sys.path.insert(0, str(LOADER.parent))
from polygon_capsule import BASE, FIRST, load, need, sha, use_selected

BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE


def run(path, digest, *, writer_authorization=None, on_received=None):
    path = path.absolute()
    need(path == BUNDLE and path.resolve() == path, 'ZIP_EXACT_CANDIDATE_PATH')
    need((writer_authorization is None) == (on_received is None), 'RECEIVER_REQUIRES_CONTINUATION')
    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(BASE_PATH),
                      AERIS_CANDIDATE_SHA256=BASE)
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    from aeris_runtime.candidate import load as load_base

    base = load_base(BASE_PATH, BASE)
    data = load(path, digest, BASE_PATH, base)
    seal, source, raw, allocated = data
    policy = ModuleType('zip_admission_policy')
    exec(compile(raw, str(path) + '!/policy.py', 'exec', dont_inherit=True), vars(policy))

    with use_selected(path, source):
        from aeris_runtime.admission_supervisor import inspect
        from aeris_runtime.integrated_release import config, roles
        from aeris_runtime.pipeline_contract import require_closed_contract
        from aeris_runtime.product_runtime import WorkbenchRuntime

        from aeris_runtime.avd_gate import verify_selected_spec
        require_closed_contract()
        spec = REPO / config()['profileSpec']
        planning = REPO / 'planning/betarc01'
        runtimes = {}
        declared = roles()
        for name in FIRST:
            plan = declared[name]
            runtime = WorkbenchRuntime(path, digest, evidence=REPO / 'evidence/betarc01' / plan['slot'],
                                       planning=planning, spec=spec, seconds=plan['seconds'])
            need(runtime.manifest['candidateCapsule'] == {'sha256': digest, 'baseSHA256': BASE,
                                                        'apkSHA256': seal['apk']}, 'ZIP_RUNTIME_MANIFEST')
            runtimes[name] = runtime
        verify_selected_spec(runtimes[FIRST[0]])
        allocated += sum(p.stat().st_blocks * 512 for p in (Path(__file__), LOADER))

        def preflight(role):
            from aeris_runtime.history_bridge import preflight
            preflight(runtimes[role], role, writer_authorization)

        def consume(permit):
            from aeris_runtime.history_bridge import receive
            runtime = runtimes[permit.role]
            audit = receive(runtime, permit.role, permit, writer_authorization)
            return on_received(runtime, permit, audit)

        return inspect(digest, BASE_PATH, base, seal, source, allocated, policy,
                       lambda: load(path, digest, BASE_PATH, base) == data,
                       writer_consumer=None if writer_authorization is None else consume,
                       writer_preflight=None if writer_authorization is None else preflight)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--sha256', required=True)
    args = parser.parse_args()
    result = run(args.candidate, args.sha256)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result['status'] == 'ADMISSION_SCREEN_PASSED' else 2


if __name__ == '__main__':
    raise SystemExit(main())
