"""Compile the successor's pinned modules from an archive without extracting."""

import argparse
from base64 import b64encode
from contextlib import ExitStack, contextmanager
import importlib
from importlib.abc import MetaPathFinder, SourceLoader
from importlib.util import spec_from_file_location, spec_from_loader, module_from_spec
from io import BytesIO
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / 'six-lock-successor'
sys.path.insert(0, str(PREVIOUS))
import rehearse as prior

MAX_ARCHIVE = 52 * 1024
MANIFEST = 'manifest.json'
NODE = 'node/node-fence.mjs'
BOOTSTRAP = 'archive_runtime.py'
REQUIRED = frozenset({
    'aeris_runtime/campaign.py', 'aeris_runtime/fence_component.py', 'aeris_runtime/host_health.py',
    'aeris_runtime/resource_model.py', 'aeris_runtime/storage_profile.py', 'aeris_runtime/startup_budget.py',
    'aeris_runtime/guardian_allocation.py', NODE, BOOTSTRAP,
})


def source_edit(raw, before, after):
    prior.require(raw.count(before) == 1, 'ARCHIVE_SOURCE_EDIT_CONTEXT')
    return raw.replace(before, after)


def build(base, revision):
    predecessor = PREVIOUS / 'successor-preflight.zip'
    receipt = json.loads((PREVIOUS / 'admission-probe.json').read_bytes())
    payload, modules = prior.read_package(predecessor.read_bytes(), receipt['packageSHA256'], base, revision)
    storage = 'aeris_runtime/storage_profile.py'
    health = 'aeris_runtime/host_health.py'
    startup = 'aeris_runtime/startup_budget.py'
    for name in (storage, health):
        modules[name] = source_edit(modules[name], b'Path(__file__).read_bytes()', b'__loader__.get_data(__file__)')
    modules[health] = source_edit(
        modules[health], b"Path(__file__).with_name('power_worker.py').read_bytes()",
        b"Path(__import__('aeris_runtime.paths',fromlist=['PACKAGE_ROOT']).PACKAGE_ROOT,'power_worker.py').read_bytes()")
    modules[startup] = source_edit(
        (base / 'source' / startup).read_bytes(),
        b"hashlib.sha256(Path(path).read_bytes()).hexdigest()for name,path in [('model',__file__),('profile',__import__('aeris_runtime.storage_profile',fromlist=['x']).__file__)]",
        b"hashlib.sha256(module.__loader__.get_data(module.__file__)).hexdigest() for name,module in [('model',__import__(__name__,fromlist=['x'])),('profile',__import__('aeris_runtime.storage_profile',fromlist=['x']))]")
    modules['aeris_runtime/guardian_allocation.py'] = (HERE / 'allocation.py').read_bytes()
    modules[NODE] = payload[prior.NODE]
    modules[BOOTSTRAP] = Path(__file__).read_bytes()
    manifest = {'format': 'aeris-direct-runtime-archive', 'version': 1, 'baseCandidateSHA256': base.name,
                'guardPlanSHA256': revision['baseGuardPlanSHA256'],
                'members': {name: prior.sha(raw) for name, raw in modules.items()}}
    prior.require(set(modules) == REQUIRED, 'ARCHIVE_BUILD_CLOSURE')
    target = BytesIO()
    with ZipFile(target, 'w', allowZip64=False) as archive:
        for name, raw in sorted({**modules, MANIFEST: prior.encode_json(manifest)}.items()):
            archive.writestr(ZipInfo(name, (1980, 1, 1, 0, 0, 0)), raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    blob = target.getvalue()
    prior.require(0 < len(blob) < MAX_ARCHIVE, 'ARCHIVE_52KIB')
    return blob


def verified_members(path, expected, base, revision):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as handle:
        initial = os.fstat(handle.fileno())
        prior.require(stat.S_ISREG(initial.st_mode) and 0 < initial.st_size < MAX_ARCHIVE, 'ARCHIVE_REGULAR_SIZE')
        blob = handle.read(MAX_ARCHIVE + 1)
        current = os.fstat(handle.fileno())
        def identity(row):
            return (row.st_dev, row.st_ino, row.st_size, row.st_mtime_ns, row.st_ctime_ns, row.st_blocks)
        prior.require(identity(initial) == identity(current) == identity(path.lstat())
                      and len(blob) == initial.st_size, 'ARCHIVE_OPEN_READ_DRIFT')
    prior.require(prior.sha(blob) == expected, 'ARCHIVE_SHA_OR_LIMIT')
    with ZipFile(BytesIO(blob), 'r') as archive:
        entries = archive.infolist()
        wanted = REQUIRED | {MANIFEST}
        prior.require(len(entries) == len(wanted) and {entry.filename for entry in entries} == wanted
                      and all(0 < entry.file_size <= 128 * 1024 and entry.compress_type == ZIP_DEFLATED
                              and not entry.flag_bits & 1 for entry in entries), 'ARCHIVE_EXACT_MEMBER_SET')
        members = {entry.filename: archive.read(entry) for entry in entries}
    manifest_raw = members.pop(MANIFEST)
    manifest = json.loads(manifest_raw)
    prior.require(manifest_raw == prior.encode_json({
        'format': 'aeris-direct-runtime-archive', 'version': 1, 'baseCandidateSHA256': base.name,
        'guardPlanSHA256': revision['baseGuardPlanSHA256'],
        'members': {name: prior.sha(raw) for name, raw in members.items()},
    }), 'ARCHIVE_MANIFEST_OR_PINS')
    prior.require(members[BOOTSTRAP] == Path(__file__).read_bytes(), 'ARCHIVE_BOOTSTRAP_PIN')
    return manifest, members


class ArchiveLoader(SourceLoader):
    def __init__(self, filename, data):
        self.filename = filename
        self.data = data

    def get_filename(self, fullname):
        return self.filename

    def get_data(self, path):
        if path != self.filename:
            raise OSError('ARCHIVE_SOURCE_PATH')
        return self.data


class ArchiveModules(MetaPathFinder):
    def __init__(self, path, members):
        self.prefix = str(path.resolve()) + '!/'
        self.modules = {name[:-3].replace('/', '.'): name for name in members if name.startswith('aeris_runtime/')}
        self.members = members

    def find_spec(self, fullname, path=None, target=None):
        if fullname not in self.modules:
            return None
        name = self.modules[fullname]
        return spec_from_loader(fullname, ArchiveLoader(self.prefix + name, self.members[name]))

    def receipt(self):
        result = {}
        for fullname, name in self.modules.items():
            if fullname not in sys.modules:
                continue
            module = sys.modules[fullname]
            loader = module.__loader__
            prior.require(type(loader) is ArchiveLoader and module.__file__ == self.prefix + name
                          and loader.get_data(module.__file__) == self.members[name], 'ARCHIVE_MODULE_ORIGIN')
            result[name] = prior.sha(loader.get_data(module.__file__))
        return result

    def frozen_origins(self, base, pins):
        root = base / 'source'
        frozen = {}
        for name, module in list(sys.modules.items()):
            if name != 'aeris_runtime' and not name.startswith('aeris_runtime.'):
                continue
            if name in self.modules:
                continue
            path = Path(module.__file__)
            prior.require(path.is_relative_to(root) and path.resolve() == path,
                          'ARCHIVE_UNPINNED_BASE_ORIGIN: ' + name)
            key = path.relative_to(root).as_posix()
            digest = prior.sha(path.read_bytes())
            prior.require(digest == pins.get(key) and not path.stat().st_mode & 0o222,
                          'ARCHIVE_UNPINNED_BASE_SOURCE: ' + name)
            frozen[key] = digest
        return frozen


@contextmanager
def installed(path, members):
    finder = ArchiveModules(path, members)
    prior.require(not set(finder.modules).intersection(sys.modules), 'ARCHIVE_PRELOADED_MODULE')
    sys.meta_path.insert(0, finder)
    try:
        yield finder
    finally:
        sys.meta_path.remove(finder)
        for fullname in finder.modules:
            module = sys.modules.pop(fullname, None)
            package, _, name = fullname.rpartition('.')
            parent = sys.modules.get(package)
            if module is not None and getattr(parent, name, None) is module:
                delattr(parent, name)


def original_context(path, digest):
    _, revision, base, base_manifest = prior.load_inputs()
    manifest, members = verified_members(path, digest, base, revision)
    return base, base_manifest, manifest, members


def python_fence_child(path, digest):
    from sys import stdin

    _, _, _, members = original_context(path, digest)
    with installed(path, members):
        from aeris_runtime.fence_component import InheritedFence, FenceError

        fence = InheritedFence.from_environment()
        try:
            prior.require(len(fence.descriptor['lockFDs']) == 6, 'ARCHIVE_CHILD_SIX_LOCKS')
            fence.check_ingress()
            print('READY', flush=True)
            prior.require(stdin.readline() == 'EOF\n', 'ARCHIVE_CHILD_EOF_TRIGGER')
            try:
                fence.check_ingress()
            except FenceError as error:
                prior.require(str(error) == 'FENCE_SUPERVISOR_EOF', 'ARCHIVE_CHILD_EOF_REASON')
            else:
                raise AssertionError('ARCHIVE_CHILD_INGRESS_AFTER_EOF')
            fence.check_drain()
        finally:
            fence.close()
    print('REVOKED_DRAIN_HELD', flush=True)


NODE_CHILD = prior.NODE_CHILD.replace(
    "import {pathToFileURL} from 'node:url';\n"
    "const {inheritedNodeFenceFromEnvironment} = await import(pathToFileURL(process.argv[1]));",
    "import {createHash} from 'node:crypto';\n"
    "const bytes = Buffer.from(process.argv[1], 'base64');\n"
    "if (createHash('sha256').update(bytes).digest('hex') !== process.argv[2]) throw Error('ARCHIVE_NODE_SHA');\n"
    "const {inheritedNodeFenceFromEnvironment} = await import('data:text/javascript;base64,' + process.argv[1]);")


def mock_six_lock_handoff(path, digest, members, base):
    from aeris_runtime.fence_component import SupervisorFence, observe_lock

    originals = prior.original_paths()
    facts = prior.check_original_lock_identities(originals, observe_lock)
    ledger, escrow, pids = prior.retained_owner(base, lambda _: 'ABSENT')
    quarantine = {**ledger['handoffLineage']['quarantine'], **ledger['inFlight']}
    with tempfile.TemporaryDirectory(prefix='codex-tmp-direct-locks-', dir=HERE) as temp, ExitStack() as stack:
        fixture = [Path(temp) / str(i) for i in range(6)]
        for lock in fixture:
            lock.touch(mode=0o600)
        fence = SupervisorFence.acquire(*fixture, expected=[observe_lock(lock) for lock in fixture])
        stack.callback(fence.close)
        kwargs = fence.spawn_kwargs()
        prior.require(len(kwargs['pass_fds']) == 7, 'ARCHIVE_SIX_LOCKS_AND_PIPE')
        commands = ([sys.executable, '-I', '-S', '-B', __file__, 'fence-child', str(path), digest],
                    ['node', '--input-type=module', '-e', NODE_CHILD, b64encode(members[NODE]).decode(),
                     prior.sha(members[NODE])])
        children = []
        for command in commands:
            child = stack.enter_context(subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                          stderr=subprocess.PIPE, **kwargs))
            def stop(process=child):
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
            stack.callback(stop)
            children.append(child)
            prior.await_ready(child)
        fence.check_ingress()
        fence.close_signal()
        for child in children:
            out, err = child.communicate(input=b'EOF\n', timeout=10)
            prior.require((child.returncode, out, err) == (0, b'REVOKED_DRAIN_HELD\n', b''), 'ARCHIVE_SIX_LOCK_EOF')
    prior.require(prior.check_original_lock_identities(originals, observe_lock) == facts
                  and prior.retained_owner(base, lambda _: 'ABSENT')[1] == escrow, 'ARCHIVE_HANDOFF_ORIGINALS')
    return ledger, {'fixtureLocks': 6, 'inheritedPythonAndNode': True, 'ingressRevokedAfterEOF': True,
                    'observedPIDs': sorted(pids), 'pidObservation': 'MOCK_ABSENT',
                    'quarantinedBytes': sum(sum(row.values()) for row in quarantine.values()),
                    'quarantinedLeases': len(quarantine), 'refundBytes': 0}


def mock_guardian_bootstrap(base_manifest, member_pins):
    import unittest
    from aeris_runtime import host_health

    original_test = HERE.parent / 'test_startup.py'
    spec = spec_from_file_location('direct_guardian_startup_fixture', original_test)
    test = module_from_spec(spec)
    spec.loader.exec_module(test)

    class PackedStartup(test.Startup):
        @classmethod
        def setUpClass(cls):
            cls.module = host_health
            cls.manifest = {**base_manifest, 'sourceSHA256': {**base_manifest['sourceSHA256'], **member_pins}}

    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromTestCase(PackedStartup).run(result)
    prior.require(result.wasSuccessful(), 'ARCHIVE_GUARDIAN_BOOTSTRAP: ' + str(result.errors + result.failures))
    return result.testsRun


def assess(path, digest):
    base, base_manifest, manifest, members = original_context(path, digest)
    from aeris_runtime import candidate

    used = candidate.allocated_artifact_union(base.parent)
    available = candidate.CAP - candidate.r2_artifact_policy()['minimumRemainingReserveBytes'] - used
    physical = path.stat().st_blocks * 512
    prior.require(physical < MAX_ARCHIVE and physical <= available, 'ARCHIVE_PHYSICAL_RESERVE')
    with installed(path, members) as finder:
        from aeris_runtime import storage_profile, startup_budget, guardian_allocation, handoff_registry

        ledger, handoff = mock_six_lock_handoff(path, digest, members, base)
        remaining = dict(ledger['remaining'])
        remaining['campaign'] -= handoff_registry.REGISTRY_CHARGE
        projection = startup_budget.assess('fresh-install', remaining=remaining, normal_holds=ledger['normalReserve'],
                                           cleanup_holds=ledger['normalCleanupReserve'])
        obligation = projection['guardianObligation']
        envelope = guardian_allocation.GuardianEnvelope(
            obligation['normalRemainingAllocatedBytes'], obligation['activePeakBytes'], storage_profile.CONSOLE_WINDOW,
            ledger['normalReserve']['guardian'] + ledger['normalCleanupReserve']['guardian'], remaining['guardian'])
        budget = envelope.cut()
        prior.require(budget['requiredGeneralBytes'] == projection['guardianNetGeneralRequiredBytes'],
                      'ARCHIVE_GUARDIAN_ORIGINAL_CUT')
        bootstrap_count = mock_guardian_bootstrap(base_manifest, manifest['members'])
        loaded = finder.receipt()
        prior.require(set(loaded) == REQUIRED - {NODE, BOOTSTRAP}, 'ARCHIVE_FULL_PACKED_PYTHON_COVERAGE')
        frozen = finder.frozen_origins(base, base_manifest['sourceSHA256'])
    return {'status': 'REFUSED', 'archiveSHA256': digest, 'allocatedBytes': physical,
            'artifactAvailableBytes': available, 'packedPythonModules': loaded, 'packedNodeSHA256': manifest['members'][NODE],
            'packedBootstrapSHA256': manifest['members'][BOOTSTRAP], 'verifiedFrozenPythonModules': len(frozen),
            'packedGuardianBootstrapTests': bootstrap_count, 'guardianAllocation': budget,
            'handoffMock': handoff,
            'blockers': [*projection['blockers'], 'LIVE_CANDIDATE_ORIGIN_AND_PRODUCT_PINS_NOT_QUALIFIED',
                         'LIVE_M4901_HANDOFF_NOT_QUALIFIED'], 'androidSITLStarted': False}


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('mode', choices=('mock', 'fence-child'))
    parser.add_argument('archive', type=Path)
    parser.add_argument('sha256')
    args = parser.parse_args()
    if args.mode == 'fence-child':
        python_fence_child(args.archive, args.sha256)
        return 0
    print(json.dumps(assess(args.archive, args.sha256), indent=2, sort_keys=True))
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
