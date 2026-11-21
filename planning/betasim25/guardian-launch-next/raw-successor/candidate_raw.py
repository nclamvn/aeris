"""Build and select a compact source overlay over the unmodified C0 package."""

import ast
from contextlib import contextmanager
from io import BytesIO
import json
import os
from pathlib import Path
import stat
import sys
from types import SimpleNamespace
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'm5001-inventory'))
from inventory_c0 import C0_SHA, c0, prior, selected

PACKAGE = HERE / 'candidate-raw-overlay.zip'
MANIFEST = 'manifest.json'
SEAL = 'writer-seal.json'
LOADER = 'candidate_raw.py'
RETENTION = 'aeris_runtime/raw_retention.py'
IO = 'aeris_runtime/raw_console_io.py'
INVENTORY = 'aeris_runtime/inventory.py'
BUDGET = 'aeris_runtime/metadata_budget.py'
OWNER = 'aeris_runtime/product_runtime.py'
ORIGINAL = HERE.parent / 'guardian-retention' / 'raw_console.py'
TARGETS = {INVENTORY, BUDGET, OWNER}

EDITS = {
    INVENTORY: (
        (b'  for receipt in receipts:\n   self._check_scan_deadline()',
         b'  from .raw_retention import case_receipts,validate_case_receipt\n'
         b'  for receipt in case_receipts(tree,receipts):\n   self._check_scan_deadline()'),
        (b"   value=json.loads(receipt.read_bytes());run=value['context']['run']",
         b"   value=json.loads(receipt.read_bytes());validate_case_receipt(tree,receipt,value);run=value['context']['run']"),
    ),
    BUDGET: (
        (b"  for receipt in(self.evidence/'attempts').glob('attempt-*-cases/case-*.json'):\n"
         b"   value=json.loads(receipt.read_bytes())\n",
         b"  from .raw_retention import case_receipts,validate_case_receipt\n"
         b"  for receipt in case_receipts(self.evidence,(self.evidence/'attempts').glob('attempt-*-cases/case-*.json')):\n"
         b"   if receipt.is_symlink()or not receipt.is_file()or not 0<receipt.stat().st_size<=32768:raise ValueError('EXPORT_CASE_RECEIPT_BOUND')\n"
         b"   value=json.loads(receipt.read_bytes());validate_case_receipt(self.evidence,receipt,value)\n"),
    ),
    OWNER: (
        (b'   primary=cleanup(primary,ops)\n  if primary is not None:self.budget.begin_failure_drain(primary);',
         b"   primary=cleanup(primary,ops)\n"
         b"   if primary is None:\n"
         b"    from .raw_retention import retain\n"
         b"    def retain_guardian_console():\n"
         b"     proof=retain(self)\n"
         b"     if proof is not None:self.guardian_close_result['guardianRawConsole']=proof\n"
         b"    primary=cleanup(None,[('retain-raw-guardian-console',retain_guardian_console)])\n"
         b"  if primary is not None:self.budget.begin_failure_drain(primary);"),
    ),
}


def base_source(base, manifest, name):
    path = base / 'source' / name
    raw = path.read_bytes()
    c0.need(not path.stat().st_mode & 0o222 and c0.sha(raw) == manifest['sourceSHA256'][name],
            'RAW_OVERLAY_EXACT_BASE_SOURCE')
    return raw


def declared_roles(value):
    from aeris_runtime.integrated_release import roles

    return {value['roleSlots'][key]: row['run'].replace('-repair02-', '-repair03-', 1)
            for key, row in roles().items()}


def patch_source(name, raw):
    for old, new in EDITS[name]:
        c0.need(raw.count(old) == 1, 'RAW_OVERLAY_EXACT_PATCH_CONTEXT:' + name)
        raw = raw.replace(old, new, 1)
    return raw


def payload(value):
    original = ORIGINAL.read_bytes()
    source = original.decode().splitlines(keepends=True)
    functions = {'require', 'sha', 'allocated_size', 'read_exact', 'sync_directory', 'publish_file'}
    lines = ['import hashlib\nimport os\nimport stat\n\nBLOCK = 4096\n\n']
    for item in ast.parse(original).body:
        if isinstance(item, ast.FunctionDef) and item.name in functions:
            lines.extend(source[item.lineno - 1:item.end_lineno])
            lines.append('\n\n')
            functions.remove(item.name)
    c0.need(not functions, 'RAW_OVERLAY_REUSED_DURABLE_IO')
    roles = ('\nROLE_RUNS = ' + repr(declared_roles(value)) + '\n').encode()
    return {RETENTION: (HERE / 'raw_retention.py').read_bytes() + roles, IO: ''.join(lines).encode()}


@contextmanager
def execute(path, sources, old_finder, base, manifest, seal):
    """Run one candidate graph in an isolated process before any actor starts."""
    finder = prior.archive.ArchiveModules(path, sources)
    modules = {**{key: old_finder.members[key] for key in old_finder.modules.values()}, **sources}
    combined = SimpleNamespace(modules={**old_finder.modules, **finder.modules}, members=modules,
                               receipt=lambda: {**old_finder.receipt(), **finder.receipt()})
    parent = sys.modules['aeris_runtime']
    removed = {}
    for key in (*TARGETS, 'aeris_runtime/pipeline_contract.py'):
        name = key.removesuffix('.py').replace('/', '.')
        module = sys.modules.pop(name, None)
        if module is not None:
            short = name.rsplit('.', 1)[1]
            removed[name] = module
            if getattr(parent, short, None) is module:
                delattr(parent, short)
    sys.meta_path.insert(0, finder)
    try:
        bound = prior.Sources(base, manifest['sourceSHA256'],
                              {key: c0.sha(raw) for key, raw in modules.items()}, combined)
        pin = prior.WriterSeal(seal, c0.sha(seal))
        with prior.installed(bound, pin) as pipeline:
            yield pipeline, finder
    finally:
        sys.meta_path.remove(finder)
        for key in (*sources, 'aeris_runtime/pipeline_contract.py'):
            name = key.removesuffix('.py').replace('/', '.')
            module = sys.modules.pop(name, None)
            short = name.rsplit('.', 1)[1]
            if module is not None and getattr(parent, short, None) is module:
                delattr(parent, short)
        for name, module in removed.items():
            sys.modules[name] = module
            setattr(parent, name.rsplit('.', 1)[1], module)


def resolved(base, manifest, small):
    return {**small, **{name: patch_source(name, base_source(base, manifest, name)) for name in TARGETS}}


def binding(base, manifest, value, small, sources, seal):
    return {'format': 'aeris-c0-raw-console-candidate-overlay', 'version': 1, 'parentC0SHA256': C0_SHA,
            'baseCandidateSHA256': base.name, 'nativeAPKSHA256': value['nativeAPKSHA256'],
            'firstSlot': value['firstSlot'], 'rolePlanSHA256': value['rolePlanSHA256'],
            'predecessorEscrowSHA256': value['predecessorEscrowSHA256'], 'guards': value['guards'],
            'sourceLoaderSHA256': c0.sha(Path(__file__).read_bytes()),
            'baseSourceSHA256': {k: manifest['sourceSHA256'][k] for k in sorted(TARGETS)},
            'modulesSHA256': {k: c0.sha(v) for k, v in sorted(sources.items())},
            'membersSHA256': {k: c0.sha(v) for k, v in sorted({**small, SEAL: seal}.items())},
            'actorAuthorityGranted': False}


def build(base, manifest, value, finder):
    small = payload(value)
    sources = resolved(base, manifest, small)
    with execute(PACKAGE, sources, finder, base, manifest, b'') as (pipeline, _):
        seal = pipeline.compact_writer_pins()
    members = {**small, SEAL: seal, LOADER: Path(__file__).read_bytes(),
               MANIFEST: c0.canonical(binding(base, manifest, value, small, sources, seal))}
    output = BytesIO()
    with ZipFile(output, 'w', allowZip64=False) as archive:
        for name, raw in sorted(members.items()):
            archive.writestr(ZipInfo(name, (1980, 1, 1, 0, 0, 0)), raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    return output.getvalue()


def read_overlay(path, expected, base, manifest, value):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        c0.need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not info.st_mode & 0o222
                and 0 < info.st_size <= 16 * 1024, 'RAW_OVERLAY_REGULAR_BOUND')
        raw = stream.read(16 * 1024 + 1)
        after = path.lstat()
        identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mode, s.st_ctime_ns)
        c0.need(identity(info) == identity(after) and len(raw) == info.st_size
                and c0.sha(raw) == expected, 'RAW_OVERLAY_EXPECTED_SHA')
    with ZipFile(BytesIO(raw)) as archive:
        entries = archive.infolist()
        c0.need(len(entries) == 5 and {v.filename for v in entries} == {RETENTION, IO, SEAL, LOADER, MANIFEST}
                and all(0 < v.file_size <= 32768 and v.compress_type == ZIP_DEFLATED
                        and not v.flag_bits & 1 for v in entries), 'RAW_OVERLAY_EXACT_MEMBER_SET')
        c0.need(archive.read(LOADER) == Path(__file__).read_bytes(), 'RAW_OVERLAY_LOADER_SHA')
        small = {key: archive.read(key) for key in (RETENTION, IO)}
        seal, evidence = archive.read(SEAL), archive.read(MANIFEST)
    sources = resolved(base, manifest, small)
    recorded = binding(base, manifest, value, small, sources, seal)
    c0.need(c0.canonical(recorded) == evidence, 'RAW_OVERLAY_EXACT_BINDING')
    return sources, seal, recorded, info.st_blocks * 512


if __name__ == '__main__':
    c0.need(sys.argv[1:] == ['build'], 'RAW_OVERLAY_BUILD_COMMAND')
    with selected() as (base, manifest, value, _, _, finder, _):
        raw = build(base, manifest, value, finder)
        with PACKAGE.open('xb') as out:
            out.write(raw)
            out.flush()
            os.fchmod(out.fileno(), 0o444)
            os.fsync(out.fileno())
        fd = os.open(PACKAGE.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        print(json.dumps({'sha256': c0.sha(raw), 'logicalBytes': len(raw),
                          'allocatedBytes': PACKAGE.stat().st_blocks * 512}))
