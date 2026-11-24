"""Read-only host profile proof before Guardian can start the isolated emulator."""
from contextlib import ExitStack, contextmanager
import hashlib
import os
from pathlib import Path
import re
import stat
import time
NAME = 'aeris-beta-m1'
ADB_SHA256 = '1811e253b21b12cbfda7201ebaf86c10e7ddcb5c606a7a81f7c82b4c429c2d3b'
USERDATA_SEED_SHA256 = '30e14955ebf1352266dc2ff8067e68104607e750abb9d3b36582b8af909fcb58'
ARGV_TAIL = ('-avd', NAME, '-port', '5582', '-no-window', '-accel', 'on', '-gpu', 'host', '-no-snapshot', '-no-boot-anim', '-camera-back', 'none', '-camera-front', 'none', '-memory', '2048', '-cores', '4', '-no-metrics')
CONFIG_LINES = ('avd.ini.encoding = UTF-8', f'avd.name = {NAME}', 'abi.type = arm64-v8a', 'hw.cpu.arch = arm64', 'hw.cpu.ncore = 4', 'hw.ramSize = 2048', 'hw.lcd.width = 1280', 'hw.lcd.height = 800', 'hw.lcd.density = 160', 'hw.gpu.enabled = yes', 'hw.gpu.mode = host', 'hw.keyboard = yes', 'hw.camera.back = none', 'hw.camera.front = none', 'hw.audioInput = no', 'hw.sdCard = no', 'disk.dataPartition.size = 6442450944', 'disk.cachePartition.size = 32M', 'fastboot.forceColdBoot = yes', 'showDeviceFrame = no')

def _need(ok, name):
    if not ok:
        raise ValueError('FRESH_AVD_' + name)

def _paths(repo):
    _need(isinstance(repo, Path) and repo.is_absolute() and ('..' not in repo.parts) and (not any((char in str(repo) for char in '\r\n\x00'))), 'ABSOLUTE_REPO_PATH')
    from .integrated_release import config
    from .paths import repository
    from .polygon_admission import PROFILE
    _need(repo == repository() and config()['profileHome'] == PROFILE, 'SELECTED_PROFILE_NAMESPACE')
    home = repo / PROFILE
    sdk = repo / '.local/native86-android/sdk'
    return (home, home / 'avd' / (NAME + '.avd'), sdk, sdk / 'system-images/android-33/default/arm64-v8a')

def expected_config(repo):
    _, _, _, image = _paths(repo)
    return ('\n'.join((*CONFIG_LINES, 'image.sysdir.1 = ' + str(image))) + '\n').encode('utf-8')

def expected_index(repo):
    _, avd, _, _ = _paths(repo)
    return f'avd.ini.encoding=UTF-8\npath={avd}\ntarget=android-33\n'.encode('utf-8')

def expected_argv(repo):
    _, _, sdk, _ = _paths(repo)
    return [str(sdk / 'emulator/emulator'), *ARGV_TAIL]

def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_blocks)

@contextmanager
def _directory(path):
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:
        parent = os.open(path.anchor, flags)
        stack.callback(os.close, parent)
        for name in path.parts[1:]:
            parent = os.open(name, flags, dir_fd=parent)
            stack.callback(os.close, parent)
        yield parent

def _exact_entries(directory, allowed):
    observed = set()
    with os.scandir(directory) as entries:
        for entry in entries:
            _need(entry.name in allowed, 'UNEXPECTED_PREBOOT_ENTRY')
            observed.add(entry.name)
    _need(observed == allowed, 'MISSING_PREBOOT_ENTRY')

def _read_file(directory, name, maximum):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    with os.fdopen(fd, 'rb') as stream:
        initial = os.fstat(stream.fileno())
        _need(stat.S_ISREG(initial.st_mode) and initial.st_nlink == 1 and (0 < initial.st_size <= maximum), 'BOUNDED_SINGLE_LINK_FILE')
        raw = stream.read(maximum + 1)
        _need(len(raw) == initial.st_size and _identity(initial) == _identity(os.fstat(stream.fileno())) == _identity(os.stat(name, dir_fd=directory, follow_symlinks=False)), 'FILE_CHANGED_WHILE_READING')
    return (raw, initial)

def _pin(prerequisites, key, path):
    row = prerequisites.get(key)
    _need(type(row) is dict and row.get('path') == str(path) and (type(row.get('sha256')) is str) and (re.fullmatch('[a-f0-9]{64}', row['sha256']) is not None), 'INVALID_PIN_' + key)
    return row['sha256']

def verify_pre_guardian(repo, spec):
    """Check one source-attested spec and return the original profile observation."""
    return _verify_profile_files(repo, spec, _paths(repo))


def _verify_profile_files(repo, spec, paths):
    home, avd, sdk, image = paths
    avd_index = avd.parent / (NAME + '.ini')
    _need(type(spec) is dict and spec.get('argv') == expected_argv(repo) and (spec.get('SDK') == str(sdk)) and (spec.get('ANDROID_USER_HOME') == str(home)) and (spec.get('AVD') == str(avd)), 'EXACT_ISOLATED_SPEC')
    prerequisites = spec.get('prerequisites')
    adb = spec.get('ADB')
    _need(type(prerequisites) is dict and type(adb) is str and Path(adb).is_absolute() and ('..' not in Path(adb).parts) and (_pin(prerequisites, 'adb', Path(adb)) == ADB_SHA256), 'EXACT_EXISTING_ADB_PIN')
    _pin(prerequisites, 'emulator', sdk / 'emulator/emulator')
    _pin(prerequisites, 'systemImage', image / 'system.img')
    _pin(prerequisites, 'systemImageProperties', image / 'source.properties')
    index_sha = _pin(prerequisites, 'avdIndex', avd_index)
    _need(_pin(prerequisites, 'userdataSeed', image / 'userdata.img') == USERDATA_SEED_SHA256, 'EXACT_USERDATA_SEED_PIN')
    with _directory(image) as image_dir:
        for name in ('system.img', 'source.properties'):
            info = os.stat(name, dir_fd=image_dir, follow_symlinks=False)
            _need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and (info.st_size > 0), 'SDK_IMAGE_FILE_NOT_ALIASED')
        userdata, _ = _read_file(image_dir, 'userdata.img', 2 ** 20)
    _need(len(userdata) == 2 ** 20 and hashlib.sha256(userdata).hexdigest() == USERDATA_SEED_SHA256, 'EXACT_USERDATA_SEED_BYTES')
    with ExitStack() as stack:
        homes = {home: {'avd'}, avd.parent: {avd.name, avd_index.name}, avd: {'config.ini'}}
        folders = {path: stack.enter_context(_directory(path)) for path in homes}
        identities = {path: _identity(os.fstat(fd)) for path, fd in folders.items()}
        for path, fd in folders.items():
            _exact_entries(fd, homes[path])
        index, _ = _read_file(folders[avd.parent], avd_index.name, 16384)
        config, config_stat = _read_file(folders[avd], 'config.ini', 16384)
        actual_index = hashlib.sha256(index).hexdigest()
        actual_config = hashlib.sha256(config).hexdigest()
        want_index = f'avd.ini.encoding=UTF-8\npath={avd}\ntarget=android-33\n'.encode('utf-8')
        _need(index == want_index and actual_index == index_sha, 'EXACT_FRESH_AVD_INDEX')
        _need(config == expected_config(repo) and actual_config == spec.get('AVDConfigSHA256'), 'EXACT_FRESH_AVD_CONFIG')
        for path, fd in folders.items():
            _exact_entries(fd, homes[path])
            _need(identities[path] == _identity(os.fstat(fd)) == _identity(path.lstat()), 'PROFILE_CHANGED_DURING_CHECK')
    return {'format': 'aeris-fresh-avd-pre-guardian', 'version': 1, 'path': str(avd), 'observedHostNs': time.monotonic_ns(), 'argv': list(spec['argv']), 'AVDIndexSHA256': actual_index, 'AVDConfigSHA256': actual_config, 'userdataSeedSHA256': USERDATA_SEED_SHA256, 'fileAllocations': {'config.ini': {'device': config_stat.st_dev, 'inode': config_stat.st_ino, 'allocatedBytes': config_stat.st_blocks * 512}}, 'admission': False, 'actorStarted': False}

# Appended to the exact source-verified AVD guard by the capsule assembler.

def selected_spec(owner):
    """Bind the profile document and index to the exact Workbench ZIP."""
    from polygon_capsule import read_regular
    from .integrated_release import config
    from .runtime_zip import selected_candidate
    base, manifest, spec_raw = selected_candidate(owner.candidate_archive, owner.digest)
    _need(base == owner.candidate and owner.spec_path == owner.repo / config()['profileSpec'],
          'SELECTED_RUNTIME_AND_SPEC_PATH')
    _need(owner.manifest == manifest and owner.spec_raw == spec_raw
          and owner.specSHA256 == hashlib.sha256(spec_raw).hexdigest(),
          'SELECTED_RUNTIME_AND_SPEC_SHA')
    original, info = read_regular(owner.spec_path, 131072, immutable=False)
    _need(info.st_nlink == 1 and original == spec_raw, 'SELECTED_PROFILE_ORIGINAL_DRIFT')
    import json
    spec = json.loads(spec_raw)
    _need(spec == owner.spec, 'SELECTED_PROFILE_DATA_DRIFT')
    return spec


def verify_selected_spec(owner):
    from importlib import import_module
    import sys
    module = sys.modules[__name__]
    contract = import_module('planning.betasimrc02.runtime-betasim25-repair02.profile_contract')
    relative = str(Path(contract.__file__).relative_to(owner.repo))
    _need(hashlib.sha256(Path(contract.__file__).read_bytes()).hexdigest() ==
          owner.manifest['productInputClosure']['pins'][relative], 'HELD_PROFILE_CONTRACT')
    spec = selected_spec(owner)
    result = contract.validate_spec(spec, owner.repo, module)
    archived_index = __loader__.source['avd-index.ini']
    _need(archived_index == expected_index(owner.repo), 'SELECTED_INDEX_EXACT_BYTES')
    return result


def verify_selected_pre_guardian(owner):
    verify_selected_spec(owner)
    return verify_pre_guardian(owner.repo, owner.spec)


def selected_spec_raw(owner):
    selected_spec(owner)
    return owner.spec_raw


def selected_fresh_case(owner):
    from .paths import repository
    from .release_plan_h13 import ASSET, case_root, role

    _need(owner.repo == repository(), 'EXACT_FRESH_REPOSITORY')
    from . import release_plan_h13 as release
    raw = release.__loader__.asset(ASSET)
    _need(hashlib.sha256(raw).hexdigest() == owner.manifest['sourceSHA256'][ASSET],
          'HELD_FRESH_ROLE_PLAN')
    import json
    held = json.loads(raw)['roles']['fresh-install']
    _need(held == role('fresh-install') and held['kind'] == held['driver'] == 'forensic'
          and held['stepId'] == 'install' and held['seconds'] == 180, 'FRESH_ROLE_AND_SECONDS')
    return case_root('fresh-install')


def rehearse(owner):
    """Reverify the retained reader origins and the selected profile bytes."""
    from importlib import import_module
    import sys
    readers = import_module('planning.betasimrc02.runtime-betasim25-repair02.reader_contract')
    graph = owner.manifest['productInputClosure']
    _need(owner.manifest['productSourceSHA256'] == graph['pins'], 'ORIGINAL_READER_GRAPH')
    self_raw = readers._bootstrap_module_bytes(owner, Path(readers.__file__))
    adapter, protocol, replay, admission = readers.adapter, readers.protocol, readers.replay, readers.admission
    _need(adapter.protocol is protocol and adapter.Contract is protocol.Contract
          and adapter.FreshInstallRunner is protocol.FreshInstallRunner
          and adapter.Original is protocol.Original and adapter.read_index is replay.read_index
          and adapter.selected_fresh_case is admission.selected_fresh_case, 'HELD_READER_OBJECTS')
    _need(admission.SECONDS == 180 and admission.FRESH_ARTIFACT_CAP == 40 * 2**20
          and admission.FRESH_METADATA_CAP == 101 * 2**20, 'ORIGINAL_FRESH_GUARDS')
    readers._verify_loaded(readers, readers.__name__, Path(readers.__file__), self_raw)
    for name, relative in readers.MODULES:
        path = owner.repo / relative
        raw = readers._bootstrap_module_bytes(owner, path)
        readers._verify_loaded(sys.modules[name], name, path, raw)
        _need(readers.held_read(owner, path) == raw, 'ORIGINAL_READER_CHANGED')
    dynamic = Path(protocol.__file__).absolute().with_name('replay.py')
    _need(dynamic == owner.repo / 'planning/betaandroid01/fresh/replay.py', 'RUNNER_DYNAMIC_REPLAY_ORIGIN')
    readers.held_read(owner, dynamic)
    from .fresh_transport import verify_selected_receiver
    receiver = owner.repo / readers.RECEIVER
    readers.held_read(owner, receiver, 16384)
    verify_selected_receiver(owner)
    _need(owner.root == selected_fresh_case(owner), 'EXACT_FRESH_CASE')
    return verify_selected_spec(owner)
