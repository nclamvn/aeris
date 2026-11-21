"""Read candidate data directly from frozen R2 plus the selected capsule."""

import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
from polygon_capsule import BASE, FIRST, GUARDS, canonical, load, need, sha, use_selected

BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE
BUNDLE = HERE / 'polygon-capsule.zip'


def base_manifest():
    # Load the already qualified immutable base as the original R2 reader
    # does; no historical C0 archive or review input appears on this path.
    os.environ['AERIS_REPOSITORY_ROOT'] = str(REPO)
    os.environ['AERIS_CANDIDATE_DIR'] = str(BASE_PATH)
    os.environ['AERIS_CANDIDATE_SHA256'] = BASE
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    from aeris_runtime.candidate import load as load_base
    return load_base(BASE_PATH, BASE)


def read(digest, *, locked=False):
    base = base_manifest()
    seal, source, _, allocated = load(BUNDLE, digest, BASE_PATH, base)
    with use_selected(BUNDLE, source) as finder:
        from aeris_runtime import integrated_release, release_plan_h13
        from aeris_runtime import raw_retention, host_health
        from contextlib import ExitStack
        from aeris_runtime.fence_component import InheritedFence
        with ExitStack() as stack:
            if locked:
                fence = InheritedFence.from_environment()
                stack.callback(fence.close)
                need(len(fence.descriptor['lockFDs']) == 6, 'READER_EXACT_FENCE')
                fence.check_ingress()
            config = integrated_release.config()
            actual_roles = integrated_release.roles()
            need(tuple(actual_roles)[:len(FIRST)] == FIRST and sha(canonical(actual_roles)) == seal['rolePlan']
                 and config['guards'] == GUARDS, 'LIVE_ROLE_READER_EXACT_CONFIGURATION')
            need(all(release_plan_h13.role(name) == row for name, row in actual_roles.items()),
                 'LIVE_READER_ROLE_PLAN_JOIN')
            need(raw_retention.ROLE_RUNS == {row['slot']: row['run'] for row in actual_roles.values()},
                 'LIVE_RAW_RETENTION_ROLE_JOIN')
            imports = {}
            for module in (integrated_release, release_plan_h13, raw_retention, host_health):
                key = finder.names[module.__name__]
                original = module.__loader__.get_data(module.__file__)
                need(sha(original) == seal['resolved'][key], 'LIVE_IMPORT_SOURCE_PIN')
                imports[key] = sha(original)
            if locked:
                fence.check_ingress()
    return {'candidateSHA256': digest, 'baseCandidateSHA256': BASE,
            'capsuleAllocatedBytes': allocated, 'resolvedMembers': len(source), 'exercisedImports': imports,
            'rolePlanSHA256': seal['rolePlan'], 'roleCount': len(actual_roles), 'inheritedKernelLocks': 6 if locked else 0, 'authorityGranted': False}


if __name__ == '__main__':
    need(len(sys.argv) == 2 or len(sys.argv) == 3 and sys.argv[2] == '--inherited', 'EXPECTED_SHA_ARGUMENT')
    print(json.dumps(read(sys.argv[1], locked=len(sys.argv) == 3), sort_keys=True))
