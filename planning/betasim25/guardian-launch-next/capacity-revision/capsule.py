"""Offline source deltas bound to a verified predecessor and source revision."""

from base64 import b64decode, b64encode
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import PurePosixPath
import zlib

MAX_FILE_BYTES = 128 * 1024
MAX_DOCUMENT_BYTES = 512 * 1024


def sha(raw):
    return sha256(raw).hexdigest()


def encode_json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def source_pins(revision_raw):
    pins = json.loads(revision_raw)['sourceReplacements']
    require(type(pins) is dict and 0 < len(pins) <= 16, 'CAPSULE_MEMBER_COUNT')
    for name in pins:
        path = PurePosixPath(name)
        require(path.as_posix() == name and len(path.parts) == 2 and path.parts[0] == 'aeris_runtime'
                and path.suffix == '.py' and '\\' not in name, 'CAPSULE_SOURCE_PATH')
    return pins


def pack(base, overlay, revision_raw):
    files = {}
    for name, pins in source_pins(revision_raw).items():
        old, new = (base / name).read_bytes(), (overlay / name).read_bytes()
        require(sha(old) == pins['previousSHA256'] and sha(new) == pins['sha256'], 'CAPSULE_SOURCE_PIN')
        require(max(len(old), len(new)) <= MAX_FILE_BYTES, 'CAPSULE_FILE_SIZE')
        a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
        files[name] = [[i, j, b64encode(b''.join(b[k:l])).decode('ascii')]
                       for tag, i, j, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
                       if tag != 'equal']
    raw = encode_json({'format': 'aeris-source-delta', 'version': 1,
                       'revisionSHA256': sha(revision_raw), 'files': files})
    require(len(raw) <= MAX_DOCUMENT_BYTES, 'CAPSULE_DOCUMENT_SIZE')
    return zlib.compress(raw, level=9)


def unpack(blob, base, revision_raw):
    require(type(blob) is bytes and 0 < len(blob) <= MAX_DOCUMENT_BYTES, 'CAPSULE_ENCODED_SIZE')
    reader = zlib.decompressobj()
    raw = reader.decompress(blob, MAX_DOCUMENT_BYTES + 1)
    require(len(raw) <= MAX_DOCUMENT_BYTES and reader.eof and not reader.unused_data
            and not reader.unconsumed_tail, 'CAPSULE_EXACT_EOF')
    record = json.loads(raw)
    expected = source_pins(revision_raw)
    require(set(record) == {'format', 'version', 'revisionSHA256', 'files'}
            and record['format'] == 'aeris-source-delta' and type(record['version']) is int
            and record['version'] == 1 and record['revisionSHA256'] == sha(revision_raw)
            and set(record['files']) == set(expected) and encode_json(record) == raw, 'CAPSULE_CONTEXT')
    result = {}
    for name, pins in expected.items():
        old = (base / name).read_bytes()
        require(len(old) <= MAX_FILE_BYTES and sha(old) == pins['previousSHA256'], 'CAPSULE_BASE_PIN')
        lines = old.splitlines(keepends=True)
        cursor = 0
        rebuilt = bytearray()
        for i, j, payload in record['files'][name]:
            require(type(i) is int and type(j) is int and cursor <= i <= j <= len(lines), 'CAPSULE_HUNK_RANGE')
            rebuilt.extend(b''.join(lines[cursor:i]))
            rebuilt.extend(b64decode(payload, validate=True))
            require(len(rebuilt) <= MAX_FILE_BYTES, 'CAPSULE_OUTPUT_BOUND')
            cursor = j
        rebuilt.extend(b''.join(lines[cursor:]))
        require(len(rebuilt) <= MAX_FILE_BYTES and sha(rebuilt) == pins['sha256'], 'CAPSULE_OUTPUT_PIN')
        result[name] = bytes(rebuilt)
    return result
