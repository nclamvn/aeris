"""Inspect a ZIP candidate through WorkbenchRuntime before runtime publication."""

import argparse
import json
import os
from pathlib import Path
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BUNDLE = HERE / 'polygon-capsule.zip'
LOADER = HERE.parent / 'a0/polygon_capsule.py'
sys.path.insert(0, str(LOADER.parent))
from polygon_capsule import BASE, FIRST, load, need, sha, use_selected

BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE


def run(path, digest):
    path = path.absolute()
    need(path == BUNDLE and path.resolve() == path, 'ZIP_EXACT_CANDIDATE_PATH')
    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(BASE_PATH),
                      AERIS_CANDIDATE_SHA256=BASE)
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    from aeris_runtime.candidate import load as load_base

    base = load_base(BASE_PATH, BASE)
    data = load(path, digest, BASE_PATH, base)
    seal, source, raw, allocated = data
    policy = ModuleType('zip_admission_policy')
    exec(compile(raw, str(path) + '!/policy.py', 'exec', dont_inherit=True), vars(policy))

    def reread():
        return load(path, digest, BASE_PATH, base) == data

    with use_selected(path, source):
        from aeris_runtime.admission_supervisor import inspect
        from aeris_runtime.integrated_release import config, roles
        from aeris_runtime.pipeline_contract import require_closed_contract
        from aeris_runtime.product_runtime import WorkbenchRuntime

        require_closed_contract()
        spec = REPO / config()['profileSpec']
        planning = REPO / 'planning/betarc01'
        slots = roles()
        runtimes = []
        for name in FIRST:
            plan = slots[name]
            runtime = WorkbenchRuntime(path, digest, evidence=REPO / 'evidence/betarc01' / plan['slot'],
                                       planning=planning, spec=spec, seconds=plan['seconds'])
            need(runtime.manifest['candidateCapsule'] == {'sha256': digest, 'baseSHA256': BASE,
                                                        'apkSHA256': seal['apk']}, 'ZIP_RUNTIME_MANIFEST')
            runtimes.append(runtime)
        allocated += sum(p.stat().st_blocks * 512 for p in (Path(__file__), LOADER))
        report = inspect(digest, BASE_PATH, base, seal, source, allocated, policy, reread)
        first = runtimes[0]
        try:
            first.bootstrap()
        except ValueError as error:
            if str(error) != 'QUALIFY12_PHASE_ROOT_PRIVATE_SESSION_REQUIRED':
                raise
            report['bootstrapGate'] = str(error)
        else:
            raise ValueError('UNEXPECTED_BOOTSTRAP_WITHOUT_HISTORY_HANDOFF')
    report['workbenchConstructed'] = [v.root.name for v in runtimes]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--sha256', required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.candidate, args.sha256), indent=2, sort_keys=True))
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
