"""Seal a small namespace guard delta over the exact approved A8."""

from difflib import SequenceMatcher
from io import BytesIO
import argparse
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_BZIP2, ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
from polygon_capsule import BASE, FIRST, LIMIT, PARENT, SLOTS, canonical, load, need, parent_sources, sha, use_selected

BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE
BUNDLE = HERE / 'polygon-capsule.zip'
PINS = 'aeris_runtime/assets/pipeline-writer-pins.json'
PLAN = 'aeris_runtime/assets/release-plan-h13.json'
PROFILE = HERE / 'emulator-spec.json'
OLD_SLOTS = ('m5101', 'm5102', 'm5103', 'r913', 'm5104', 'r914')
SCREEN_ONLY_SHA = '252a18fa2ce461d94cdc32d3b059bccd29b2710deea74b8a4886e5295c53efad'


def initialize():
    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(BASE_PATH),
                      AERIS_CANDIDATE_SHA256=BASE)
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    from aeris_runtime.candidate import load as directory
    return directory(BASE_PATH, BASE)


def exact(raw, before, after):
    need(raw.count(before.encode()) == 1, 'A9_EXACT_PREIMAGE:' + before[:65])
    return raw.replace(before.encode(), after.encode(), 1)


def source_for_a9(parent, *, authorized):
    swaps = (*zip(OLD_SLOTS, SLOTS, strict=True), ('betasim25-repair04', 'betasim25-repair05'),
             ('planning/beta-clean-01/a8/emulator-spec.json', 'planning/beta-clean-01/a9/emulator-spec.json'))
    source = {}
    for key, data in parent.items():
        for before, after in swaps:
            data = data.replace(before.encode(), after.encode())
        source[key] = data

    def edit(module, before, after):
        key = 'aeris_runtime/' + module + '.py'
        source[key] = exact(source[key], before, after)

    guard = HERE.parent / 'launch-transaction/namespace.py'
    fixture_pins = json.loads((guard.parent / 'verification.json').read_bytes())['suiteSHA256']
    guard_raw = guard.read_bytes()
    need(sha(guard_raw) == fixture_pins[guard.name], 'A9_TESTED_GUARD_PREIMAGE')
    source['aeris_runtime/launch_namespace.py'] = guard_raw + (HERE / 'namespace_integration.py').read_bytes()
    spec = json.loads(source['emulator-spec.json'])
    spec['prerequisites']['avdIndex']['sha256'] = sha(source['avd-index.ini'])
    source['emulator-spec.json'] = canonical(spec)

    edit('inventory', "'release-runtime-betasim25-repair03')",
         "'release-runtime-betasim25-repair03','release-runtime-betasim25-repair04')")
    edit('inventory', "'m3303'}))", "'m3303','m5101'}))")
    edit('admission_supervisor', '            namespace = observe_fresh_scope()',
         '''            from .launch_namespace import LaunchNamespace
            namespace = LaunchNamespace(home, role)''')
    start = source['aeris_runtime/admission_supervisor.py']
    a = start.index(b'                from .inventory import _absence_original', start.index(b'def recheck_originals'))
    b = start.index(b'            def recheck():', a)
    start = start[:a] + b'''                if not namespace.profile_recorded:
                    proof.check()
                namespace.revalidate()

''' + start[b:]
    source['aeris_runtime/admission_supervisor.py'] = start
    edit('admission_supervisor', 'def recheck_originals(*, allowed_created=()):', 'def recheck_originals():')
    edit('admission_supervisor',
         '''            if diagnostics != original_diagnostics.LIMIT or diagnostic_bound != scope.DIAGNOSTIC_BYTES:
                blockers.append('DIAGNOSTIC')''',
         '''            if diagnostics != original_diagnostics.LIMIT or diagnostic_bound != scope.DIAGNOSTIC_BYTES:
                blockers.append('DIAGNOSTIC')
            if policy.DIAGNOSTIC_AUTHORIZED is not True:
                blockers.append('DIAGNOSTIC_GRANT_NOT_ACTIVATED')''')
    start = source['aeris_runtime/admission_supervisor.py']
    a = start.index(b'                writer = scope.AdmissionWriter(')
    b = start.index(b'                def accept_writer', a)
    start = start[:a] + b'''                def registry_created():
                    namespace.registry_created()
                    recheck_originals()

                writer = scope.AdmissionWriter(role, inventory, cold, owner, lineage, recheck,
                                               registry_created, recheck_originals)
                writer.namespace = namespace
''' + start[b:]
    source['aeris_runtime/admission_supervisor.py'] = start
    edit('admission_supervisor', '''    from aeris_runtime.runtime_zip import retained_a7_campaign
    retained = retained_a7_campaign()''',
         '''    from aeris_runtime.launch_namespace import retained_campaigns
    retained = retained_campaigns()
    retained_artifacts = sum(row['artifactBytes'] for row in retained)''')
    edit('admission_supervisor', "allocated + retained['artifactBytes']", 'allocated + retained_artifacts')
    edit('admission_supervisor', "result['retainedA7'] = retained", "result['retainedCampaigns'] = retained")
    edit('admission_supervisor', "result['newDiagnosticGrantBytes'] = policy.DIAGNOSTIC_GRANT",
         """result['requiredDiagnosticBytes'] = policy.DIAGNOSTIC_GRANT
        result['newDiagnosticGrantBytes'] = policy.DIAGNOSTIC_GRANT if policy.DIAGNOSTIC_AUTHORIZED else 0
        result['artifactReserveBytes'] = policy.RESERVE""")
    edit('admission_supervisor',
         '        return on_received(runtime, permit, audit)',
         '''        if permit.role == FIRST[0]:
            permit.transfer.namespace.audit_consumed(audit)
        return on_received(runtime, permit, audit)''')
    edit('runtime_zip',
         '    return gate.verify_pre_guardian(repo, spec)',
         '''    profile = gate.verify_pre_guardian(repo, spec)
    permit.transfer.namespace.record_directory('profile', home)
    return profile''')
    edit('runtime_zip', '    source_driver_edits(edit, driver)\n', '    if driver == \'forensic\':\n        edit("    scope.mkdir(exist_ok=False)", "    scope.mkdir(exist_ok=False)\\n    from aeris_runtime.polygon_admission import require_execution_scope\\n    require_execution_scope(\'fresh-install\', a.candidate_sha).transfer.namespace.record_directory(\'slot\', scope)")\n    source_driver_edits(edit, driver)\n')
    edit('metadata_campaign',
         "    state=self.save(dict(release=self.release,planSHA256=self.plan_sha,mockOnly=self.mock,",
         """    if handoff is not None and hasattr(handoff, 'transfer'):
     handoff.transfer.namespace.record_directory('escrow', self.root)
    state=self.save(dict(release=self.release,planSHA256=self.plan_sha,mockOnly=self.mock,""")
    edit('runtime_zip', '    proof = current_predecessor(role)\n    repo = repository()',
         '''    scope.require(policy.DIAGNOSTIC_AUTHORIZED is True, 'DIAGNOSTIC_GRANT_NOT_ACTIVATED')
    proof = current_predecessor(role)
    repo = repository()''')
    if authorized:
        for module, count in (('admission_supervisor', 1), ('runtime_zip', 1), ('fresh_transport', 4)):
            name = 'aeris_runtime/' + module + '.py'
            bound = b'52 * 1024'
            if module == 'runtime_zip':
                bound = b'CAP = 40 * 2**20 + 52 * 1024'
            need(source[name].count(bound) == count, 'A9_EXACT_ARTIFACT_BOUND:' + module)
            source[name] = source[name].replace(bound, bound.replace(b'52 * 1024', b'84 * 1024'))
    return source


def bundle(header, parent, source, policy):
    changes = {}
    for name, after in source.items():
        old = parent.get(name, b'')
        if old == after:
            continue
        a, b = old.splitlines(keepends=True), after.splitlines(keepends=True)
        changes[name] = [[i, j, b''.join(b[k:l]).decode()]
                         for tag, i, j, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
                         if tag != 'equal']
    parts = {'policy.py': policy, 'changes.json': canonical(changes)}
    manifest = {**header, 'bootstrap': {name: sha((HERE / name).read_bytes())
                                        for name in ('polygon_capsule.py', 'launcher.py')},
                'members': {name: sha(raw) for name, raw in parts.items()},
                'resolved': {name: sha(data) for name, data in source.items()}}
    output = BytesIO()
    with ZipFile(output, 'w', allowZip64=False) as archive:
        archive.writestr(ZipInfo('manifest.json'), canonical(manifest), compress_type=ZIP_DEFLATED, compresslevel=9)
        for name, raw in sorted(parts.items()):
            archive.writestr(ZipInfo(name), raw, compress_type=ZIP_BZIP2, compresslevel=9)
    return output.getvalue()


def publish(path, raw):
    if path.exists():
        need(path.read_bytes() == raw, 'A9_NO_REPLACEMENT_OF_SEALED_OUTPUT')
        return
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o444)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--authorized', action='store_true')
    args = parser.parse_args()
    base = initialize()
    header, parent, policy, _ = parent_sources(BASE_PATH, base)
    source = source_for_a9(parent, authorized=args.authorized)
    policy = exact(policy, 'DIAGNOSTIC_GRANT = 148 * 1024',
                   f'DIAGNOSTIC_GRANT = 148 * 1024\nDIAGNOSTIC_AUTHORIZED = {args.authorized!r}')
    if args.authorized:
        policy = exact(policy, 'ARTIFACT_CAP = 40 * 2**20 + 52 * 1024',
                       'ARTIFACT_CAP = 40 * 2**20 + 84 * 1024')
    diagnostic = {'additionalBytes': 148 * 1024 if args.authorized else 0,
                  'attempts': int(args.authorized), 'slot': SLOTS[0]}
    header = {**header, 'parent': PARENT, 'diagnostic': diagnostic,
              'roles': [[name, slot, 180] for name, slot in zip(FIRST, SLOTS, strict=True)],
              'rolePlan': sha(canonical(json.loads(source[PLAN])['roles']))}
    publish(PROFILE, source['emulator-spec.json'])
    source[PINS] = b'{"draft":true}\n'
    with TemporaryDirectory(prefix='.seal-', dir=HERE) as temp:
        path = Path(temp) / 'draft.zip'
        raw = bundle(header, parent, source, policy)
        publish(path, raw)
        _, payload, _, _ = load(path, sha(raw), BASE_PATH, base)
        with use_selected(path, payload):
            from aeris_runtime.pipeline_contract import compact_writer_pins
            source[PINS] = compact_writer_pins()
    raw = bundle(header, parent, source, policy)
    wrappers = sum((HERE / name).stat().st_blocks * 512 for name in ('launcher.py', 'polygon_capsule.py'))
    allowance = 32 * 1024 if args.authorized else LIMIT
    need((len(raw) + 4095) // 4096 * 4096 + wrappers <= allowance, 'A9_PER_CAPSULE_BOUND')
    if BUNDLE.is_file() and sha(BUNDLE.read_bytes()) == SCREEN_ONLY_SHA and args.authorized:
        # The preauthorization ZIP occupied the exact same candidate allocation.
        # Replace only that unexecuted A9 preview, after testing the sealed bytes.
        with TemporaryDirectory(prefix='.activate-', dir=HERE) as temp:
            replacement = Path(temp) / BUNDLE.name
            publish(replacement, raw)
            _, _, _, held = load(replacement, sha(raw), BASE_PATH, base)
            need(held + wrappers <= allowance and sha(BUNDLE.read_bytes()) == SCREEN_ONLY_SHA,
                 'A9_PREVIEW_REPLACEMENT_EXACT')
            os.replace(replacement, BUNDLE)
    else:
        publish(BUNDLE, raw)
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
