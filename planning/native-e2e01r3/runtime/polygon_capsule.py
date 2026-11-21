"""Read the lossless polygon overlay against a digest-verified frozen base."""

from contextlib import contextmanager
import hashlib
from importlib.abc import MetaPathFinder, SourceLoader
from importlib.util import module_from_spec, spec_from_file_location, spec_from_loader
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
from zipfile import ZIP_BZIP2, ZIP_DEFLATED, ZipFile

LIMIT = 52 * 1024
SOURCE_LIMIT = 128 * 1024
DELTA_LIMIT = 512 * 1024
BASE = '99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
PARENT = '48dfc86857ce76bf93ce87614df949789462eae6abbefa1123d798644da159a6'
ESCROW = '83f192b8c9387aef884e93395c41aa50061e2229b916a5046f028bfa4e1aec67'
FIRST = ('fresh-install', 'sdk-first', 'sdk-second', 'native-gate', 'unused-maintenance', 'polygon')
SLOTS = ('m6901', 'm6902', 'm6903', 'r989', 'm6904', 'r990')
GUARDS = {'hostHealthMs': 100, 'writerMs': 200, 'inputFreshnessMs': 250, 'speedup': 1,
          'catchupCapMs': 500, 'diskFloorBytes': 10 * 2**30, 'dropFrames': False, 'fsyncBeforeSensor': True}
MEMBERS = {'manifest.json': 16 * 1024, 'changes.json': DELTA_LIMIT,
           'policy.py': 16 * 1024}
# A fixed allowlist of retained source preimages. The selected digest still
# authenticates the resulting bytes and the exact archive member set.
AREA = 'planning/betasimrc02/runtime-betasim25-repair02/'
PREIMAGES = {
    'aeris_runtime/avd_gate.py': AREA + 'bootstrap/avd_gate.py',
    'aeris_runtime/fresh_transport.py': AREA + 'bootstrap/guarded_transport.py',
    'aeris_runtime/selected_history.py': AREA + 'history_phase.py',
    'node/node-fence.mjs': AREA + 'node/node-fence.mjs',
    'node/companion.mjs': AREA + 'node/companion.mjs',
}
ASSETS = {'emulator-spec.json', 'avd-index.ini', 'node/node-fence.mjs', 'node/zip-ingress.mjs',
          'node/companion.mjs'}
ACTORS = {'aeris_runtime/' + name + '.py' for name in
          ('identity', 'resources', 'launch', 'sdk_shutdown05', 'backend', 'ap_supervisor', 'preview10')} | {
              'node/zip-ingress.mjs', 'node/companion.mjs'}


def need(ok, code):
    if not ok:
        raise ValueError('A0_' + code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def read_regular(path, maximum, *, immutable):
    path = Path(path).absolute()
    need(path.resolve() == path, 'READ_PATH')
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        first = os.fstat(stream.fileno())
        need(stat.S_ISREG(first.st_mode) and 0 < first.st_size <= maximum
             and (not immutable or not first.st_mode & 0o222), 'READ_FILE_TYPE_OR_SIZE')
        raw = stream.read(maximum + 1)
        def identity(s):
            return (s.st_dev, s.st_ino, s.st_size, s.st_mode, s.st_nlink, s.st_ctime_ns, s.st_blocks)
        need(identity(first) == identity(os.fstat(stream.fileno())) == identity(path.lstat())
             and len(raw) == first.st_size, 'READ_FILE_DRIFT')
    return raw, first


def source_path(name):
    path = PurePosixPath(name)
    if not path.parts:
        return False
    return (path.as_posix() == name and not path.is_absolute() and not ({'.', '..'} & set(path.parts))
            and (name in ASSETS or (path.parts[0] == 'aeris_runtime' and path.suffix in {'.py', '.json'})))


def restore(record, before):
    lines = before.splitlines(keepends=True)
    cursor = 0
    out = bytearray()
    for start, stop, payload in record:
        need(type(start) is int and type(stop) is int and cursor <= start <= stop <= len(lines),
             'DELTA_RANGE')
        out.extend(b''.join(lines[cursor:start]))
        need(type(payload) is str, 'DELTA_UTF8_PAYLOAD')
        out.extend(payload.encode('utf-8'))
        need(len(out) <= SOURCE_LIMIT, 'DELTA_OUTPUT_BOUND')
        cursor = stop
    out.extend(b''.join(lines[cursor:]))
    need(0 < len(out) <= SOURCE_LIMIT, 'DELTA_RESULT_BOUND')
    return bytes(out)


def parent_sources(base, base_manifest):
    area = Path(__file__).resolve().parents[3] / 'planning/native-e2e01r2/runtime'
    path = area / 'polygon_capsule.py'
    raw, _ = read_regular(path, 16 * 1024, immutable=False)
    need(sha(raw) == 'df4141810715e8a1fcf8824ee01c00b20a8e36d1d9148a2a5e9107bc23bb2823', 'RETAINED_A8_LOADER_SHA')
    spec = spec_from_file_location('_integrated02_retained_a9_loader', path)
    loader = module_from_spec(spec)
    exec(compile(raw, str(path), 'exec', dont_inherit=True), vars(loader))
    return loader.load(area / 'polygon-capsule.zip', PARENT, base, base_manifest)


def unpack(raw, expected, base, base_manifest):
    need(re.fullmatch('[a-f0-9]{64}', expected) and sha(raw) == expected and 0 < len(raw) <= LIMIT,
         'CAPSULE_EXACT_SHA_AND_BOUND')
    with ZipFile(BytesIO(raw)) as package:
        entries = package.infolist()
        need(len(entries) == len(MEMBERS) and {i.filename for i in entries} == set(MEMBERS)
             and all(0 < i.file_size <= MEMBERS[i.filename] and i.compress_type == (ZIP_DEFLATED if i.filename == 'manifest.json' else ZIP_BZIP2)
                     and i.flag_bits & 1 == 0 for i in entries), 'EXACT_MEMBER_SET')
        parts = {i.filename: package.read(i) for i in entries}
    manifest_raw = parts.pop('manifest.json')
    manifest = json.loads(manifest_raw)
    need(canonical(manifest) == manifest_raw
         and set(manifest) == {'version', 'base', 'parent', 'apk', 'escrow', 'rolePlan', 'roles',
                               'guards', 'members', 'resolved', 'diagnostic', 'scope', 'bootstrap'}
         and type(manifest['version']) is int and manifest['version'] == 1 and manifest['base'] == base.name == BASE
         and manifest['parent'] == PARENT and manifest['escrow'] == ESCROW
         and manifest['guards'] == GUARDS and manifest['scope'] == 'SHORT_NATIVE_SITL_QUALIFICATION_V1'
         and manifest['apk'] == base_manifest['native']['APK_SHA256']
         and manifest['diagnostic'] in ({'additionalBytes': 0, 'attempts': 0, 'slot': SLOTS[0]},
                                        {'additionalBytes': 148 * 1024, 'attempts': 1, 'slot': SLOTS[0]})
         and manifest['members'] == {name: sha(v) for name, v in parts.items()}, 'MANIFEST_CONTEXT')
    need(manifest['roles'] == [[name, slot, 760 if name == 'integrated' else 180] for name, slot in zip(FIRST, SLOTS, strict=True)],
         'EXACT_STAGE_ROLES')
    here = Path(__file__)
    bootstrap = {p.name: sha(read_regular(p, 16 * 1024, immutable=False)[0])
                 for p in (here, here.with_name('launcher.py'))}
    need(manifest['bootstrap'] == bootstrap, 'EXECUTING_LOADER_AND_LAUNCHER_BYTES')
    delta = json.loads(parts['changes.json'])
    need(canonical(delta) == parts['changes.json'] and set(delta) <= set(manifest['resolved'])
         and 'aeris_runtime/launch_namespace.py' in delta and 1 <= len(delta) <= 32, 'DELTA_CATALOGUE')
    pins = base_manifest['sourceSHA256']
    _, parent, _, _ = parent_sources(base, base_manifest)
    resolved = dict(parent)
    for name, edits in delta.items():
        need(type(name) is str and bool(name) and source_path(name) and type(edits) is list
             and 0 < len(edits) <= 4096, 'DELTA_MEMBER')
        old = b''
        if name in parent:
            old = parent[name]
        elif name in pins:
            old, _ = read_regular(base / 'source' / name, SOURCE_LIMIT, immutable=True)
            need(sha(old) == pins[name], 'DELTA_BASE_DRIFT:' + name)
        elif name in PREIMAGES:
            relative = PREIMAGES[name]
            old, info = read_regular(base.parents[3] / relative, SOURCE_LIMIT, immutable=False)
            need(info.st_nlink == 1 and sha(old) == base_manifest['productInputClosure']['pins'][relative],
                 'DELTA_EXTERNAL_BASE_DRIFT:' + name)
        data = restore(edits, old)
        need(sha(data) == manifest['resolved'][name], 'DELTA_RESOLVED_DRIFT:' + name)
        if name.endswith('.py'):
            compile(data, name, 'exec', dont_inherit=True)
        resolved[name] = data
    need(ACTORS <= resolved.keys() and {name: sha(data) for name, data in resolved.items()} == manifest['resolved'],
         'COMPLETE_SELECTED_SOURCE_JOIN')
    roles = json.loads(resolved['aeris_runtime/assets/release-plan-h13.json'])['roles']
    need(len(roles) == 6 and sha(canonical(roles)) == manifest['rolePlan']
         and all((roles[name]['slot'], roles[name]['seconds']) == (slot, sec)
                 for name, slot, sec in manifest['roles']), 'COMPLETE_ROLE_PLAN_BINDING')
    return manifest, resolved, parts['policy.py']


def load(path, expected, base, base_manifest):
    raw, info = read_regular(path, LIMIT, immutable=True)
    need(info.st_nlink == 1 and 0 < info.st_blocks * 512 <= LIMIT, 'CAPSULE_ALLOCATION')
    apk=Path(__file__).parent/expected/'native.apk'
    body,asset=read_regular(apk,156275,immutable=True)
    original,prior=read_regular(base/'native.apk',156275,immutable=True)
    need(sha(body)==sha(original)==base_manifest['native']['APK_SHA256']and len(body)==156275,'NATIVE_ASSET_BYTE_IDENTITY')
    need((asset.st_dev,asset.st_ino)==(prior.st_dev,prior.st_ino),'NATIVE_ASSET_EXISTING_CHARGED_INODE')
    need({p.name for p in apk.parent.iterdir()}=={'native.apk'}and apk.parent.stat().st_blocks*512<=4096,'NATIVE_ASSET_SINGLE_MEMBER')
    return (*unpack(raw, expected, base, base_manifest), info.st_blocks * 512+apk.parent.stat().st_blocks*512)


class _Loader(SourceLoader):
    def __init__(self, path, name, source):
        self.path = str(path) + '!/' + name
        self.raw = source[name]
        self.source = source

    def get_filename(self, fullname):
        return self.path

    def get_data(self, path):
        if path != self.path:
            raise OSError('A0_OUTSIDE_SELECTED_MODULE')
        return self.raw

    def asset(self, name):
        need(name in self.source and name.startswith('aeris_runtime/assets/'), 'MODULE_ASSET_ALLOWLIST')
        return self.source[name]


class _Finder(MetaPathFinder):
    def __init__(self, path, source):
        self.names = {k[:-3].replace('/', '.'): k for k in source
                      if k.startswith('aeris_runtime/') and k.endswith('.py')}
        self.path = path
        self.source = source

    def find_spec(self, fullname, path=None, target=None):
        if fullname in self.names:
            return spec_from_loader(fullname, _Loader(self.path, self.names[fullname], self.source))


@contextmanager
def use_selected(path, source):
    """Exercise selected imports after base candidate validation in a fresh process."""
    finder = _Finder(path, source)
    need(not set(sys.modules).intersection(finder.names), 'MODULE_PRELOADED')
    # New host projection; the original module and function globals stay intact.
    import launcher
    from types import ModuleType
    from aeris_runtime import product_inputs as prior_inputs
    import aeris_runtime as package
    projected = ModuleType(prior_inputs.__name__)
    projected.__dict__.update(vars(prior_inputs))
    projected.validate = launcher.current_product_validate
    sys.modules[prior_inputs.__name__] = projected
    package.product_inputs = projected
    sys.meta_path.insert(0, finder)
    try:
        yield finder
    finally:
        sys.meta_path.remove(finder)
        sys.modules[prior_inputs.__name__] = prior_inputs
        package.product_inputs = prior_inputs
        for name in finder.names:
            module = sys.modules.pop(name, None)
            parent, _, child = name.rpartition('.')
            package = sys.modules.get(parent)
            if module is not None and getattr(package, child, None) is module:
                delattr(package, child)


def load_base(path, *, linux_ap=False):
    """Use host allocation checks on the host and content checks in the raw guest."""
    from aeris_runtime import candidate

    if not linux_ap:
        from launcher import current_base
        return current_base(path)
    root = Path('/src')
    need(sys.platform == 'linux' and path == root / 'evidence/nativejournal17/candidates' / BASE
         and os.statvfs(root).f_flag & os.ST_RDONLY, 'AP_REQUIRES_READONLY_LINUX_SOURCE_MOUNT')
    manifest = candidate.read_manifest(path)
    need(sha(canonical(manifest)[:-1]) == BASE, 'AP_RETAINED_LOGICAL_MANIFEST')
    module = path / 'source/aeris_runtime/candidate.py'
    raw, _ = read_regular(module, SOURCE_LIMIT, immutable=True)
    need(Path(candidate.__file__) == module
         and sha(raw) == manifest['sourceSHA256']['aeris_runtime/candidate.py'], 'AP_RETAINED_LOADER_SOURCE')
    # Reuse the exact retained loader. APFS charges are decided by the host
    # before spawning; Linux can verify recorded bounds and the original bytes.
    import types
    code = next(c for c in compile(raw, str(module), 'exec', dont_inherit=True).co_consts
                if isinstance(c, types.CodeType) and c.co_name == 'load')
    need(candidate.load.__code__ == code, 'AP_RETAINED_LOADER_CODE')
    header = b'def load(path,expected_sha):\n'
    check = b"not is_compressed(value)or row!={'sha256':v['sourceSHA256'][name],'chargedBytes':charged_bytes(original,value)}"
    content = b"type(row)is not dict or set(row)!={'sha256','chargedBytes'} or row['sha256']!=v['sourceSHA256'][name] or type(row['chargedBytes'])is not int or row['chargedBytes']<=0"
    need(raw.count(header) == raw.count(check) == 1, 'AP_EXACT_PHYSICAL_CHECK_PREIMAGE')
    body = header + raw.split(header, 1)[1]
    code = next(c for c in compile(body.replace(check, content, 1), str(module), 'exec',
                                   dont_inherit=True).co_consts if isinstance(c, types.CodeType))
    return types.FunctionType(code, vars(candidate))(path, BASE)

from functools import cache
@cache
def kernel_boot_ns():
    import subprocess
    from launcher import host_receipt
    host_receipt()
    raw=subprocess.check_output(['/usr/sbin/sysctl','-n','kern.boottime'],text=True,timeout=2)
    values=re.fullmatch(r'\{ sec = (\d+), usec = (\d+) \}.*',raw.strip())
    need(values is not None,'CURRENT_KERNEL_BOOT_TIME')
    return int(values[1])*10**9+int(values[2])*1000

def prior_boot_source(pid,path,expected):
    """Old identity only, no permission, lease refund, archive or writer grant."""
    from launcher import REPO
    need(type(pid)is int and pid>1 and re.fullmatch('[a-f0-9]{64}',expected),'OLD_ACTOR_SOURCE_ARGUMENTS')
    anchor=REPO/'planning/nativecockpit15r1/runtime/polygon-capsule.zip'
    raw,item=read_regular(anchor,LIMIT,immutable=True)
    need(sha(raw)=='088065d8fc71caf9340a91031318475323e81f657eba38cb83933b874bbc0a0b'and 0<item.st_mtime_ns<kernel_boot_ns(),'PREBOOT_ORIGINAL_HISTORY_ANCHOR')
    raw,item=read_regular(path,SOURCE_LIMIT,immutable=False)
    need(sha(raw)==expected and item.st_dev==REPO.stat().st_dev,'OLD_ACTOR_ORIGIN_SHA_VOLUME')
    return 0<item.st_mtime_ns<kernel_boot_ns()
