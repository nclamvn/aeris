"""Derive an isolated successor from the exact A7 ZIP and the same R2 preimages."""

from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
A7 = HERE.parent / 'a7'
sys.path.insert(0, str(HERE))
from polygon_capsule import BASE, FIRST, LIMIT, PARENT, SLOTS, canonical, load, need, sha, use_selected

BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE
BUNDLE = HERE / 'polygon-capsule.zip'
PINS = 'aeris_runtime/assets/pipeline-writer-pins.json'
PLAN = 'aeris_runtime/assets/release-plan-h13.json'
PROFILE = HERE / 'emulator-spec.json'
OLD_SLOTS = ('m5001', 'm5002', 'm5003', 'r900', 'm5004', 'r901')


def original_module(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def initialize():
    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(BASE_PATH),
                      AERIS_CANDIDATE_SHA256=BASE)
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    from aeris_runtime.candidate import load as directory
    return directory(BASE_PATH, BASE)


def compose(base, source):
    new_names = [(x.encode(), y.encode()) for x, y in zip(OLD_SLOTS, SLOTS, strict=True)]
    new_names += [(b'betasim25-repair03', b'betasim25-repair04'),
                  (b'planning/beta-clean-01/draft/emulator-spec.json',
                   b'planning/beta-clean-01/a8/emulator-spec.json')]
    for key, raw in source.items():
        for before, after in new_names:
            raw = raw.replace(before, after)
        source[key] = raw
    raw = json.loads(source['emulator-spec.json'])
    raw['prerequisites']['avdIndex']['sha256'] = sha(source['avd-index.ini'])
    source['emulator-spec.json'] = canonical(raw)

    def patch(name, before, after):
        key = 'aeris_runtime/' + name + '.py'
        if key not in source:
            source[key] = (BASE_PATH / 'source' / key).read_bytes()
            need(sha(source[key]) == base['sourceSHA256'][key], 'A8_EXACT_PREIMAGE:' + name)
        need(source[key].count(before.encode()) == 1, 'A8_EXACT_REWRITE:' + name + ':' + before[:55])
        source[key] = source[key].replace(before.encode(), after.encode(), 1)

    patch('inventory', "'release-runtime-betasim25-repair02')",
          "'release-runtime-betasim25-repair02','release-runtime-betasim25-repair03')")
    patch('inventory', 'def observe_fresh_avd_absence():',
          'def observe_fresh_avd_absence(*, observation_role=None):')
    patch('inventory',
          """ value=FreshAVDAbsenceProof(os.getpid(),str(home),str(avd),spec_path,spec_sha,candidate,
  selection.source,'fresh-install',SLOTS[0],time.monotonic_ns(),_absence_original(avd),source_only)""",
          """ role=observation_role or 'fresh-install'
 if role not in tuple(rows)[:6]:raise ValueError('FRESH_AVD_READONLY_ROLE')
 value=FreshAVDAbsenceProof(os.getpid(),str(home),str(avd),spec_path,spec_sha,candidate,
  selection.source,role,rows[role]['slot'],time.monotonic_ns(),_absence_original(avd),source_only or observation_role is not None)""")
    patch('inventory', "   if not os.environ.get('AERIS_CANDIDATE_DIR')",
          """   archive=os.environ.get('AERIS_CANDIDATE_ARCHIVE')
   if archive:
    from .runtime_zip import archive_identity
    from polygon_capsule import BASE
    if Path(archive)!=archive_identity() or selected.name!=BASE:raise ValueError('EXACT_ARCHIVE_AND_ARTIFACT_PATHS')
   if not os.environ.get('AERIS_CANDIDATE_DIR')""")
    patch('preview10', 'validate_candidate=True,seconds=180):',
          'validate_candidate=True,seconds=180,path_only=False):')
    patch('preview10',
          "inputs(verify_hashes=True);config=json.loads(Path(spec).read_bytes());avd=Path(config['AVD']);rows=avd_allocations(avd)",
          """inputs(verify_hashes=True);config=json.loads(Path(spec).read_bytes());avd=Path(config['AVD'])
 absence=None
 if path_only and not avd.exists():
  from .inventory import observe_fresh_avd_absence
  from .release_plan_h13 import role_for_slot
  absence=observe_fresh_avd_absence(observation_role=role_for_slot(evidence.name)[0])
 rows=avd_allocations(avd) if absence is None else {}""")
    patch('preview10', 'Inventory(evidence,planning,avd,baseline,',
          'Inventory(evidence,planning,avd,absence or baseline,')
    patch('preview10', " inv=inventory();forecast=case_budget",
          """ inv=inventory()
 if path_only:
  return {'status':'DRIVER_ARTIFACT_PATHS_VERIFIED','slot':evidence.name,'candidateSHA256':digest,
          'artifactRoot':str(inventory.artifact_root),'artifactUnionBytes':inv['artifactBytes'],
          'metadataCurrentBytes':inv['metadataBytes'],'profileAbsent':absence is not None,
          'actorsStarted':False,'slotCreated':False}
 forecast=case_budget""")
    patch('runtime_zip', 'spec, *, seconds=180):\n    from .integrated_release',
          'spec, *, seconds=180, path_only=False):\n    from .integrated_release')
    patch('runtime_zip', """    report = preview(base, digest, evidence, planning, spec, validate_candidate=False, seconds=seconds)
    from .candidate import CAP""",
          """    require(os.environ.get('AERIS_CANDIDATE_ARCHIVE') == str(archive)
            and os.environ.get('AERIS_CANDIDATE_DIR') == str(base)
            and os.environ.get('AERIS_CANDIDATE_SHA256') == digest, 'DRIVER_BOUND_PATHS')
    report = preview(base, digest, evidence, planning, spec, validate_candidate=False,
                     seconds=seconds, path_only=path_only)
    if path_only:
        return {**report, 'candidateZIP': str(archive), 'artifactCandidateDirectory': str(base)}
    CAP = 40 * 2**20 + 52 * 1024""")
    patch('runtime_zip', '    return raw\n\n\ndef dispatch_driver',
          '    source_driver_edits(edit, driver)\n    return raw\n\n\ndef dispatch_driver')
    patch('admission_supervisor', '    verify_selected_spec(runtimes[FIRST[0]])',
          """    verify_selected_spec(runtimes[FIRST[0]])
    from aeris_runtime.runtime_zip import retained_a7_campaign
    retained = retained_a7_campaign()
    need(policy.ARTIFACT_CAP == 40 * 2**20 + 52 * 1024
         and policy.DIAGNOSTIC_GRANT == 148 * 1024, 'A8_AUTHORIZED_BUDGET')""")
    patch('admission_supervisor',
          """    return inspect(digest, base_path, base, seal, source, allocated, policy,
                   lambda: load(path, digest, base_path, base) == data,""",
          """    result = inspect(digest, base_path, base, seal, source, allocated + retained['artifactBytes'], policy,
                   lambda: load(path, digest, base_path, base) == data,""")
    patch('admission_supervisor',
          'writer_preflight=None if writer_authorization is None else preflight, launcher=launcher, requested_role=requested_role)',
          """writer_preflight=None if writer_authorization is None else preflight, launcher=launcher, requested_role=requested_role)
    if isinstance(result, dict):
        result['retainedA7'] = retained
        result['artifactCapBytes'] = policy.ARTIFACT_CAP
        result['newDiagnosticGrantBytes'] = policy.DIAGNOSTIC_GRANT
    return result""")
    patch('fresh_transport', '    require(artifact_bytes <= FRESH_ARTIFACT_CAP,',
          '    require(artifact_bytes <= FRESH_ARTIFACT_CAP + 52 * 1024,')
    patch('fresh_transport', '    assessment = assess_resources(case_budget(free, SECONDS), artifact_bytes, host_power())',
          """    assessment = assess_resources(case_budget(free, SECONDS),
                                  artifact_bytes - 52 * 1024, host_power())
    assessment.update(sharedArtifactBytes=artifact_bytes,
                      freshArtifactCapBytes=FRESH_ARTIFACT_CAP + 52 * 1024,
                      freshArtifactHeadroomBytes=FRESH_ARTIFACT_CAP + 52 * 1024 - artifact_bytes)""")
    key = 'aeris_runtime/runtime_zip.py'
    start = source[key].index(b'    original_argv, original_path = sys.argv, sys.path\n',
                              source[key].index(b'def dispatch_driver('))
    end = source[key].index(b'"""Recover only the next role', start)
    source[key] = (source[key][:start] + b'    execute_driver_program(code, spec, argv)\n\n\n'
                   + source[key][end:] + b'\n' + (HERE / 'driver_boundary.py').read_bytes())


def main():
    base = initialize()
    old = original_module('retained_a7_loader', A7 / 'polygon_capsule.py')
    pack = original_module('retained_a7_builder', A7 / 'build.py')
    parent, source, policy, _ = old.load(A7 / 'polygon-capsule.zip', PARENT, BASE_PATH, base)
    compose(base, source)
    prior_cap = b'ARTIFACT_CAP = 40 * 2**20\n'
    need(policy.count(prior_cap) == 1, 'A8_ORIGINAL_ARTIFACT_CAP')
    policy = policy.replace(prior_cap, b'ARTIFACT_CAP = 40 * 2**20 + 52 * 1024\n', 1)
    pack.HERE = HERE
    header = {**parent, 'parent': PARENT,
              'roles': [[name, slot, 180] for name, slot in zip(FIRST, SLOTS, strict=True)],
              'diagnostic': {**parent['diagnostic'], 'slot': SLOTS[0]},
              'rolePlan': sha(canonical(json.loads(source[PLAN])['roles']))}
    pack.publish(PROFILE, source['emulator-spec.json'])
    source[PINS] = b'{"draft":true}\n'
    with TemporaryDirectory(prefix='seal-', dir=HERE) as temp:
        path = Path(temp) / 'draft.zip'
        raw = pack.bundle(base, header, source, policy)
        pack.publish(path, raw)
        _, payload, _, _ = load(path, sha(raw), BASE_PATH, base)
        with use_selected(path, payload):
            from aeris_runtime.pipeline_contract import compact_writer_pins
            source[PINS] = compact_writer_pins()
    raw = pack.bundle(base, header, source, policy)
    wrappers = sum((HERE / name).stat().st_blocks * 512 for name in ('launcher.py', 'polygon_capsule.py'))
    need((len(raw) + 4095) // 4096 * 4096 + wrappers <= LIMIT,
         'A8_ARTIFACT_PER_CAPSULE_BOUND:' + str(len(raw)))
    pack.publish(BUNDLE, raw)
    fd = os.open(HERE, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    _, _, _, allocated = load(BUNDLE, sha(raw), BASE_PATH, base)
    print(json.dumps({'sha256': sha(raw), 'logicalBytes': len(raw), 'allocatedBytes': allocated,
                      'wrapperBytes': wrappers}, sort_keys=True))


if __name__ == '__main__':
    main()
