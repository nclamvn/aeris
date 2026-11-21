"""Read the selected candidate and run its admission supervisor."""

import argparse
import json
import os
from pathlib import Path
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'a0'))
from polygon_capsule import BASE, load, use_selected

BUNDLE = HERE / 'polygon-capsule.zip'
REPO = HERE.parents[2]
BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE
LOADER = HERE.parent / 'a0/polygon_capsule.py'


def base_manifest():
    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(BASE_PATH),
                      AERIS_CANDIDATE_SHA256=BASE)
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    from aeris_runtime.candidate import load as load_base
    return load_base(BASE_PATH, BASE)


def launcher_allocated():
    return sum(p.stat().st_blocks * 512 for p in (Path(__file__), LOADER))


def run(digest):
    manifest = base_manifest()
    seal, source, raw, allocated = load(BUNDLE, digest, BASE_PATH, manifest)
    policy = ModuleType('selected_admission_policy')
    exec(compile(raw, str(BUNDLE) + '!/policy.py', 'exec', dont_inherit=True), vars(policy))

    def reread():
        return load(BUNDLE, digest, BASE_PATH, manifest) == (seal, source, raw, allocated)

    with use_selected(BUNDLE, source):
        from aeris_runtime.admission_supervisor import inspect
        from aeris_runtime.pipeline_contract import require_closed_contract
        require_closed_contract()
        return inspect(digest, BASE_PATH, manifest, seal, source,
                       allocated + launcher_allocated(), policy, reread)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--sha256', required=True)
    args = parser.parse_args()
    report = run(args.sha256)
    print(json.dumps(report, sort_keys=True, indent=2))
    raise SystemExit(0 if report['status'] == 'ADMISSION_SCREEN_PASSED' else 2)
