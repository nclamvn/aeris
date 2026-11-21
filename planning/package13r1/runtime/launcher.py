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
LOADER = HERE / 'polygon_capsule.py'
sys.path.insert(0, str(LOADER.parent))
from polygon_capsule import BASE, FIRST, load, load_base, need, use_selected

BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE


def run(path, digest, *, writer_authorization=None, on_received=None, guardian_role=None, probe=False, requested_role=None, raw=None):
    path = path.absolute()
    need(path == BUNDLE and path.resolve() == path, 'ZIP_EXACT_CANDIDATE_PATH')
    need((writer_authorization is None) == (on_received is None), 'RECEIVER_REQUIRES_CONTINUATION')
    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(BASE_PATH),
                      AERIS_CANDIDATE_SHA256=BASE)
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    base = load_base(BASE_PATH, linux_ap=raw is not None and raw[0] == 'ap_supervisor')
    data = load(path, digest, BASE_PATH, base)
    seal, source, policy_bytes, allocated = data
    policy = ModuleType('zip_admission_policy')
    exec(compile(policy_bytes, str(path) + '!/policy.py', 'exec', dont_inherit=True), vars(policy))
    need(seal['diagnostic']['attempts'] == int(policy.DIAGNOSTIC_AUTHORIZED)
         and seal['diagnostic']['additionalBytes'] == policy.DIAGNOSTIC_GRANT * int(policy.DIAGNOSTIC_AUTHORIZED),
         'A9_EXACT_DIAGNOSTIC_GRANT')

    allocated += (HERE/'emulator-spec.json').stat().st_blocks * 512
    allocated += sum(p.stat().st_blocks * 512 for p in (Path(__file__), LOADER))
    need(probe or (raw is None and guardian_role is None) or policy.DIAGNOSTIC_AUTHORIZED is True,
         'A9_NO_ACTOR_WITHOUT_DIAGNOSTIC_AUTHORIZATION')
    with use_selected(path, source):
        if raw is not None:
            from aeris_runtime.runtime_zip import raw_actor
            return raw_actor(path, digest, *raw, probe=probe)
        if guardian_role is not None:
            from aeris_runtime.runtime_zip import guardian
            return guardian(path, digest, BASE_PATH, base, seal, source, Path(__file__),
                            allocated + policy.RESERVE + sum(row['artifactBytes'] for row in __import__('aeris_runtime.launch_namespace', fromlist=['retained_campaigns']).retained_campaigns()), guardian_role, probe=probe)
        from aeris_runtime.admission_supervisor import host_entry
        return host_entry(path, digest, BASE_PATH, base, data, allocated, policy, Path(__file__),
                          writer_authorization, on_received, requested_role)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--guardian-role', choices=FIRST)
    parser.add_argument('--probe', action='store_true')
    parser.add_argument('--raw-role', choices=('backend','ap_supervisor'))
    parser.add_argument('--raw-config', type=Path)
    parser.add_argument('--raw-config-sha')
    args = parser.parse_args()
    raw = (args.raw_role, args.raw_config, args.raw_config_sha)
    need(all(raw) or not any(raw), 'EXACT_RAW_ARGV')
    need(not(args.raw_role and args.guardian_role), 'ONE_COMPONENT')
    raw = raw if args.raw_role else None
    need(not args.probe or (args.guardian_role is not None or raw is not None), 'PROBE_REQUIRES_COMPONENT')
    result = run(args.candidate, args.sha256, guardian_role=args.guardian_role, probe=args.probe, raw=raw)
    if (args.guardian_role is not None or raw is not None) and not args.probe:
        return result
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if args.probe or result['status'] == 'ADMISSION_SCREEN_PASSED' else 2


if __name__ == '__main__':
    raise SystemExit(main())
