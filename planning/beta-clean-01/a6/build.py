"""Compose the next sealed capsule against authenticated local preimages."""

from difflib import SequenceMatcher
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_BZIP2, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
from polygon_capsule import BASE, LIMIT, PREIMAGES, canonical, load, need, sha, use_selected

BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE
PRIOR = HERE.parent / 'a5/polygon-capsule.zip'
PRIOR_SHA = '7066bd9cd4a1c4b572089dca6a89925e1014afbccf79c44bb824df929a2a6937'
BUNDLE = HERE / 'polygon-capsule.zip'
PINS = 'aeris_runtime/assets/pipeline-writer-pins.json'


def initialize():
    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(BASE_PATH),
                      AERIS_CANDIDATE_SHA256=BASE)
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    from aeris_runtime.candidate import load as directory
    return directory(BASE_PATH, BASE)


def prior(base):
    spec = spec_from_file_location('retained_a5_loader', HERE.parent / 'a4/polygon_capsule.py')
    old = module_from_spec(spec)
    spec.loader.exec_module(old)
    return old.load(PRIOR, PRIOR_SHA, BASE_PATH, base)[:3]


def replace(raw, old, new):
    old = old.encode()
    need(raw.count(old) == 1, 'EXACT_PREIMAGE:' + old[:72].decode())
    return raw.replace(old, new.encode(), 1)


def bundle(base, manifest, source, policy):
    changes = {}
    for name, after in source.items():
        old = b''
        if name in base['sourceSHA256']:
            old = (BASE_PATH / 'source' / name).read_bytes()
            need(sha(old) == base['sourceSHA256'][name], 'HELD_SOURCE:' + name)
        elif name in PREIMAGES:
            ref = PREIMAGES[name]
            old = (REPO / ref).read_bytes()
            need(sha(old) == base['productInputClosure']['pins'][ref], 'HELD_EXTERNAL_SOURCE:' + name)
        a, b = old.splitlines(keepends=True), after.splitlines(keepends=True)
        changes[name] = [[i, j, b''.join(b[k:l]).decode()]
                         for tag, i, j, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
                         if tag != 'equal']
        need(bool(changes[name]), 'EMPTY_OVERLAY:' + name)
    parts = {'policy.py': policy, 'changes.json': canonical(changes),
             'polygon_capsule.py': (HERE / 'polygon_capsule.py').read_bytes()}
    manifest = {**manifest, 'members': {name: sha(raw) for name, raw in parts.items()},
                'resolved': {name: sha(raw) for name, raw in source.items()}}
    output = BytesIO()
    with ZipFile(output, 'w', allowZip64=False) as z:
        for name, raw in sorted({**parts, 'manifest.json': canonical(manifest)}.items()):
            z.writestr(ZipInfo(name), raw, compress_type=ZIP_BZIP2, compresslevel=9)
    return output.getvalue()


def publish(path, raw):
    if path.exists():
        need(path.read_bytes() == raw, 'NO_REPLACEMENT_OF_SEALED_OUTPUT')
        return
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o444)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def compose(base, source):
    area = 'planning/betasimrc02/runtime-betasim25-repair02/'
    relative = area + 'driver_loader.py'
    original = (REPO / relative).read_bytes()
    need(sha(original) == base['productInputClosure']['pins'][relative], 'HELD_DRIVER_LOADER')
    start = original.index(b'def validate_argv(')
    stop = original.index(b'def execute_driver(', start)
    validator = original[start:stop]
    validator = replace(validator, 'def validate_argv(resolved,argv):',
                        'def validate_driver_argv(resolved,argv,archive,selected_sha):')
    validator = replace(validator,
        "candidate==repo/'evidence/nativejournal17/candidates'/digest",
        'candidate==Path(archive).absolute()==archive_identity() and digest==selected_sha')
    validator = replace(validator, ' need(type(argv)', ' from .polygon_admission import require as need\n need(type(argv)')

    def patch(name, *edits):
        key = 'aeris_runtime/' + name + '.py'
        raw = source[key]
        for before, after in edits:
            raw = replace(raw, before, after)
        source[key] = raw

    key = 'aeris_runtime/runtime_zip.py'
    source[key] += b'\n' + (HERE / 'guardian_ingress.py').read_bytes() + b'\n' + validator + (HERE / 'driver_chain.py').read_bytes() + b'\n' + (HERE / 'continuation.py').read_bytes()
    patch('polygon_admission',
        ('        self.transfer = transfer\n        self.selection', '        self.transfer = transfer\n        self.slots = transfer.slots\n        self.selection'),
        ('    artifactAllocation: int', '    artifactAllocation: int\n    launcher: str'),
        ("len(selection.fence.descriptor()['locks'])",
         "len((selection.fence.descriptor() if callable(selection.fence.descriptor) else selection.fence.descriptor)['locks'])"),
        ('def current():\n', 'def current(*, check_ingress=True):\n'),
        ('    _ACTIVE.fence.check_ingress()\n    return _ACTIVE',
         '    if check_ingress:\n        _ACTIVE.fence.check_ingress()\n    return _ACTIVE'),
        ('    require(_WRITER is not None and _WRITER.selection is selection and _WRITER.role == role,',
         '''    from .runtime_zip import ContinuationPermit
    require(type(_WRITER) in (_WriterPermit, ContinuationPermit) and _WRITER.selection is selection and _WRITER.role == role,'''),
        ("        require(current() is self.selection and require_role(role) == self.role and not self.consumed,",
         """        from .runtime_zip import current_predecessor
        require(current() is self.selection and require_role(role) == self.role and not self.consumed,"""),
        ('        self.recheck()\n        self.inventory.freshAVDAbsence.check()',
         '        self.recheck()\n        current_predecessor(role)\n        self.inventory.freshAVDAbsence.check()'),
        ('def control_context(role):', """@contextmanager
def guardian_epoch(permit):
    from .runtime_zip import GuardianPermit

    global _WRITER
    require(_WRITER is None and type(permit) is GuardianPermit
            and permit.selection is current(), 'GUARDIAN_PERMIT_CONTEXT')
    _WRITER = permit.check()
    try:
        yield
    finally:
        _WRITER = None


@contextmanager
def continuation_epoch(permit):
    from .runtime_zip import ContinuationPermit

    global _WRITER
    require(_WRITER is None and type(permit) is ContinuationPermit
            and permit.selection is current() and not permit.seeded, 'CONTINUATION_PERMIT_CONTEXT')
    _WRITER = permit.check()
    try:
        yield
    finally:
        _WRITER = None


def registry_slots(role):
    return tuple(slot for _, slot in control_context(role).roles)


def control_context(role):"""))
    patch('admission_supervisor',
        ('*, writer_consumer=None, writer_preflight=None):',
         '*, writer_consumer=None, writer_preflight=None, launcher, requested_role=None):'),
        ('    role = scope.ROLES[0]', '    role = scope.require_role(requested_role or scope.ROLES[0])'),
        ('        with scope.select(selected):\n            namespace', '''        with scope.select(selected):
            if role != scope.ROLES[0]:
                from .runtime_zip import continue_writer
                return continue_writer(role, base, ledger_raw, head, policy, reread, writer_preflight, writer_consumer)
            namespace'''),
        ('writer_pins, allocation + policy.RESERVE)',
         'writer_pins, allocation + policy.RESERVE, str(launcher))'))
    source['aeris_runtime/admission_supervisor.py'] += b'\n' + (HERE / 'host_entry.py').read_bytes()
    patch('product_runtime',
        ("  if __import__('aeris_runtime.release_plan_h13',fromlist=['is_role']).is_role(self.root.name,'fresh-install'):",
         """  if self.candidate_archive is not None:
   from .runtime_zip import guardian_args
   argv=guardian_args(self)
  if __import__('aeris_runtime.release_plan_h13',fromlist=['is_role']).is_role(self.root.name,'fresh-install'):"""))
    patch('metadata_campaign', ('registry_permit.transfer.slots','registry_permit.slots'))
    patch('fence_component',
        ('    def spawn_kwargs(self, environment=None):\n        self.check_ingress()',
         '''    def check_drain(self):
        d = self.descriptor()
        _need(_pipe_info(self.read) == self.read_identity and
              _pipe_info(self.write) == self.write_identity, 'FENCE_SUPERVISOR_PIPE_IDENTITY')
        for fd, original in zip(self.locks, d['locks']):
            _verify_lock(fd, original)
        return {'locksHeld': True, 'drainAuthorityGranted': False}

    def spawn_kwargs(self, environment=None):
        self.check_ingress()'''))
    patch('fresh_transport',
        ("    require(argv == expected_argv, 'EXACT_GUARDIAN_DRIVER_ARGV')",
         """    from .runtime_zip import guardian_args
    require(argv == guardian_args(owner), 'EXACT_GUARDIAN_DRIVER_ARGV')"""))


def main():
    base = initialize()
    manifest, source, policy = prior(base)
    compose(base, source)
    source[PINS] = b'{"draft":true}\n'
    with TemporaryDirectory(prefix='seal-', dir=HERE) as temp:
        path = Path(temp) / 'draft.zip'
        raw = bundle(base, manifest, source, policy)
        publish(path, raw)
        _, payload, _, _ = load(path, sha(raw), BASE_PATH, base)
        with use_selected(path, payload):
            from aeris_runtime.pipeline_contract import compact_writer_pins
            source[PINS] = compact_writer_pins()
    raw = bundle(base, manifest, source, policy)
    wrapper = sum(p.stat().st_blocks * 512 for p in (HERE / 'launcher.py', HERE / 'polygon_capsule.py'))
    need((len(raw) + 4095) // 4096 * 4096 + wrapper <= LIMIT, 'ARTIFACT_WITH_RESERVE:' + str(len(raw)))
    publish(BUNDLE, raw)
    fd = os.open(HERE, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    _, _, _, allocated = load(BUNDLE, sha(raw), BASE_PATH, base)
    print(sha(raw), len(raw), allocated, wrapper)


if __name__ == '__main__':
    main()
