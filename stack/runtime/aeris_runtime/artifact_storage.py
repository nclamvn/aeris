"""Measure and stage transparent APFS compression for new R2 source objects."""

from dataclasses import dataclass
import ctypes
from functools import cache
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
from .paths import PACKAGE_ROOT


COMPRESSED_FLAG = getattr(stat, 'UF_COMPRESSED', 32)
SOURCE_MAX = 128 * 1024
STAGE_MAX = 2 * 2**20
MINIMUM_FREE = 10 * 2**30 + 256 * 2**20
LEGACY_CUT = PACKAGE_ROOT / 'assets/legacy-compressed-artifact-cut.json'
LEGACY_CUT_SHA256 = '8dc342c31bd3b3afc6dae6400c463fca5d826fb1be8b1246987ff2f3eb3b9a10'
COMPRESSIBLE = frozenset(f'aeris_runtime/{name}' for name in (
    'candidate.py', 'inventory.py', 'product_runtime.py', 'handoff_registry.py',
    'metadata_budget.py', 'metadata_campaign.py', 'pipeline_contract.py',
    'assets/runtime-boundary.json',
))


@dataclass(frozen=True)
class CompressedObject:
    path: Path
    source: str
    bytes: int


def aligned(size):
    return (size + 4095) // 4096 * 4096


def is_compressed(value):
    return bool(getattr(value, 'st_flags', 0) & COMPRESSED_FLAG)


class _AttrList(ctypes.Structure):
    _fields_ = [('bitmapcount', ctypes.c_ushort), ('reserved', ctypes.c_ushort)] + [
        (name, ctypes.c_uint32) for name in ('common', 'volume', 'directory', 'file', 'fork')
    ]


def _checked(result):
    if result < 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    return result


def _fd_key(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_size, value.st_blocks,
            value.st_flags, value.st_mtime_ns, value.st_ctime_ns)

@cache
def _legacy_cut():
    raw = LEGACY_CUT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != LEGACY_CUT_SHA256:
        raise ValueError('R2_LEGACY_ARTIFACT_CUT_DRIFT')
    return frozenset(tuple(row) for row in json.loads(raw)['legacyPhysicalInodes'])


def artifact_charged_bytes(path, value):
    if not is_compressed(value):
        return value.st_blocks * 512
    key = (value.st_dev, value.st_ino, value.st_mode, value.st_size, value.st_blocks, value.st_mtime_ns)
    if key in _legacy_cut():
        return value.st_blocks * 512  # Same inode and allocation as the approved original cut.
    return charged_bytes(path, value)


@cache
def _darwin():
    library = ctypes.CDLL(None, use_errno=True)
    library.flistxattr.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    library.flistxattr.restype = ctypes.c_ssize_t
    library.fgetxattr.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_void_p,
                                 ctypes.c_size_t, ctypes.c_uint32, ctypes.c_int]
    library.fgetxattr.restype = ctypes.c_ssize_t
    library.fgetattrlist.argtypes = [ctypes.c_int, ctypes.POINTER(_AttrList), ctypes.c_void_p,
                                    ctypes.c_size_t, ctypes.c_ulong]
    library.fgetattrlist.restype = ctypes.c_int
    return library


def charged_bytes(path, value):
    blocks = value.st_blocks * 512
    if not is_compressed(value):
        return blocks
    if (sys.platform != 'darwin' or not stat.S_ISREG(value.st_mode) or
            value.st_mode & 0o222 or not 0 < value.st_size <= SOURCE_MAX):
        raise ValueError('ARTIFACT_COMPRESSED_STORAGE_SCOPE')
    # Darwin fd APIs read the hidden compression metadata on the exact inode.
    library = _darwin()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        if _fd_key(os.fstat(fd)) != _fd_key(value):
            raise ValueError('ARTIFACT_COMPRESSED_INODE_DRIFT')
        show_compression = 0x0020
        length = _checked(library.flistxattr(fd, None, 0, show_compression))
        if not 0 < length <= 4096:
            raise ValueError('ARTIFACT_COMPRESSED_XATTR_NAMES')
        names = ctypes.create_string_buffer(length)
        if _checked(library.flistxattr(fd, names, length, show_compression)) != length:
            raise ValueError('ARTIFACT_COMPRESSED_XATTR_DRIFT')
        sizes = {
            name: _checked(library.fgetxattr(fd, name, None, 0, 0, show_compression))
            for name in names.raw.split(b'\0') if name
        }
        resource = sizes.get(b'com.apple.ResourceFork', 0)
        if (sizes.get(b'com.apple.decmpfs') != 16 or not 0 < resource <= SOURCE_MAX or
                sum(sizes.values()) > SOURCE_MAX + 4096):
            raise ValueError('ARTIFACT_COMPRESSED_XATTR_BOUNDS')
        header = ctypes.create_string_buffer(16)
        if (_checked(library.fgetxattr(fd, b'com.apple.decmpfs', header, 16, 0, show_compression)) != 16 or
                struct.unpack('<4sIQ', header.raw) != (b'fpmc', 8, value.st_size)):
            raise ValueError('ARTIFACT_COMPRESSED_FORMAT')
        attributes = _AttrList(bitmapcount=5, file=4)  # ATTR_FILE_ALLOCSIZE, all forks
        allocation = ctypes.create_string_buffer(12)
        _checked(library.fgetattrlist(fd, ctypes.byref(attributes), allocation, 12, 0))
        returned, all_forks = struct.unpack('=Iq', allocation.raw)
        if returned != 12 or not 0 <= all_forks <= aligned(SOURCE_MAX):
            raise ValueError('ARTIFACT_COMPRESSED_ALLOCATION')
        if _fd_key(os.fstat(fd)) != _fd_key(value) or _fd_key(os.lstat(path)) != _fd_key(value):
            raise ValueError('ARTIFACT_COMPRESSED_INODE_DRIFT')
        return max(blocks, all_forks, aligned(resource)) + sum(
            aligned(size) for name, size in sizes.items() if name != b'com.apple.ResourceFork'
        )
    finally:
        os.close(fd)


def stage_objects(root, stage, package, payload, origins):
    if sys.platform != 'darwin':
        return {}, {'physicalStagingPeakBytes': 0, 'logicalStagingPeakBytes': 0}
    if stage.stat().st_dev != root.stat().st_dev or stage.is_symlink():
        raise ValueError('R2_COMPRESSED_STAGING_VOLUME')
    if shutil.disk_usage(stage).free < MINIMUM_FREE + STAGE_MAX:
        raise ValueError('R2_COMPRESSED_STAGING_DISK')
    staged = {}
    logical_peak = physical_peak = 0
    for name in sorted(COMPRESSIBLE & payload.keys()):
        raw = payload[name]
        digest = hashlib.sha256(raw).hexdigest()
        if digest in origins or digest in staged or not 16 * 1024 <= len(raw) <= SOURCE_MAX:
            continue
        source = package / name.removeprefix('aeris_runtime/')
        if any(node.is_symlink() for node in (source, *source.parents)):
            raise ValueError('R2_COMPRESSED_SOURCE_NO_SYMLINK')
        destination = stage / digest
        subprocess.run(
            ['/usr/bin/ditto', '--hfsCompression', '--noclone', '--noextattr', '--noqtn',
             str(source), str(destination)],
            env={'TMPDIR': str(stage), 'DITTOABORT': '1'}, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, check=True, timeout=5,
        )
        destination.chmod(0o444)
        value = destination.lstat()
        if (not stat.S_ISREG(value.st_mode) or value.st_nlink != 1 or
                value.st_size != len(raw) or destination.read_bytes() != raw):
            raise ValueError('R2_COMPRESSED_PLAINTEXT_DRIFT')
        charge = charged_bytes(destination, value)
        physical_peak = max(physical_peak, sum(item.bytes for item in staged.values()) + charge)
        logical_peak = max(logical_peak, sum(item.path.stat().st_size for item in staged.values()) + value.st_size)
        if max(physical_peak, logical_peak) > STAGE_MAX:
            raise ValueError('R2_COMPRESSED_STAGING_BOUND')
        if not is_compressed(value) or charge >= aligned(len(raw)):
            destination.unlink()
            continue
        with destination.open('rb') as handle:
            os.fsync(handle.fileno())
        staged[digest] = CompressedObject(destination, name, charge)
    if shutil.disk_usage(stage).free < MINIMUM_FREE:
        raise ValueError('R2_COMPRESSED_STAGING_DISK')
    return staged, {'physicalStagingPeakBytes': physical_peak, 'logicalStagingPeakBytes': logical_peak,
                    'stagingBoundBytes': STAGE_MAX, 'artifactPoolWritesDuringCompression': False,
                    'measurement': 'OWNED_FILES_AFTER_EACH_DITTO_EXIT'}
