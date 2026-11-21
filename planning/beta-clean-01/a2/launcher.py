"""Select the sealed ZIP for admission and verify its pinned actor ingress."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
LOADER = HERE.parent / 'a0/polygon_capsule.py'
BUNDLE = HERE.parent / 'a1/polygon-capsule.zip'
sys.path.insert(0, str(LOADER.parent))
from polygon_capsule import BASE, FIRST, SLOTS, load, need, read_regular, sha, use_selected

BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE
DRIVERS = {
    'forensic': 'planning/betasimrc02/runtime-betasim25-repair02/fresh.py',
    'sdk': 'planning/betaandroid02/runtime/sdk.py',
    'native': 'planning/betaandroid02/runtime/native.py',
    'maintenance': 'planning/betasimrc02/runtime/archive.py',
    'owner': 'planning/betasimrc02/g3live/owner.py',
}


@contextmanager
def selected(candidate, digest):
    path = Path(candidate).absolute()
    need(path == BUNDLE and path.resolve() == path, 'ZIP_LAUNCHER_EXACT_CANDIDATE_PATH')
    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(BASE_PATH),
                      AERIS_CANDIDATE_SHA256=BASE)
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    from aeris_runtime.candidate import load as load_base

    manifest = load_base(BASE_PATH, BASE)
    data = load(path, digest, BASE_PATH, manifest)
    seal, source, raw, allocation = data
    policy = ModuleType('zip_admission_policy')
    exec(compile(raw, str(path) + '!/policy.py', 'exec', dont_inherit=True), vars(policy))

    def reread():
        return load(path, digest, BASE_PATH, manifest) == data

    allocation_total = allocation + sum(p.stat().st_blocks * 512 for p in (Path(__file__), LOADER))
    with use_selected(path, source):
        from aeris_runtime.pipeline_contract import require_closed_contract
        require_closed_contract()
        yield manifest, seal, source, allocation_total, policy, reread


def verify_ingress(digest, names, manifest):
    from aeris_runtime import polygon_admission as scope
    from aeris_runtime.integrated_release import roles
    from aeris_runtime.release_plan_h13 import require_execution

    pins = manifest['productSourceSHA256']
    declared = roles()
    results = []
    for name in names:
        scope.require_role(name)
        row = declared[name]
        scope.require(row['slot'] == SLOTS[FIRST.index(name)], 'ZIP_LAUNCHER_SLOT_BINDING')
        path = DRIVERS[row['driver']]
        raw, _ = read_regular(REPO / path, 2**20, immutable=False)
        scope.require(pins.get(path) == sha(raw), 'ZIP_LAUNCHER_DRIVER_PIN')
        compile(raw, str(REPO / path), 'exec', dont_inherit=True)
        try:
            require_execution(name, digest, None, None)
        except ValueError as error:
            if str(error) != 'POLYGON_CURRENT_SELECTION_REQUIRED':
                raise
            gate = str(error)
        else:
            raise ValueError('ZIP_LAUNCHER_UNEXPECTED_EXECUTION_AUTHORITY')
        results.append({'role': name, 'slot': row['slot'], 'driver': path, 'driverSHA256': sha(raw),
                        'executionGate': gate})
    return results


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--role', choices=FIRST, action='append')
    args = parser.parse_args()
    with selected(args.candidate, args.sha256) as values:
        manifest, seal, source, allocation, policy, reread = values
        from aeris_runtime.admission_supervisor import inspect
        ingress = verify_ingress(args.sha256, args.role or FIRST, manifest)
        report = inspect(args.sha256, BASE_PATH, manifest, seal, source, allocation, policy, reread)
    report['driverIngress'] = ingress
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report['status'] == 'ADMISSION_SCREEN_PASSED' else 2


if __name__ == '__main__':
    raise SystemExit(main())
