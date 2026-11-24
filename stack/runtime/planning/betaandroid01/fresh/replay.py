"""Verify a zero-generation Registry17 index captured before Activity start."""

import argparse
import base64
import binascii
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import tarfile

MAGIC = b"AERIS_JOURNAL_REGISTRY17_V1\n"
ZERO = b"0" * 64
MAX_BYTES = 4096 + len(MAGIC)
MAX_TAR_BYTES = 32768
INDEX = "files/product-input-registry17/highwater.aj17"
LOCK = "files/product-input-lifecycle17/guard.lock"
DIRECTORIES = {"files", "files/product-input-registry17", "files/product-input-lifecycle17"}


def checked_sha(value, field):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(field)
    result = value.encode("ascii")
    if result == ZERO:
        raise ValueError(field)
    return result


def replay(raw, authorization_sha, expected_head=None):
    authorization = checked_sha(authorization_sha, "EXACT_AUTHORIZATION_SHA_REQUIRED")
    if not raw.startswith(MAGIC) or not raw.endswith(b"\n") or len(raw) > MAX_BYTES:
        raise ValueError("FRESH_INDEX_FRAMING")
    record = raw[len(MAGIC):-1]
    if b"\n" in record:
        raise ValueError("FRESH_INDEX_EXACTLY_ONE_ROW")
    fields = record.split(b"\t")
    if len(fields) != 5 or fields[:3] != [b"1", ZERO, b"FRESH_INIT"]:
        raise ValueError("FRESH_INDEX_FIRST_ROW")
    try:
        decoded = base64.b64decode(fields[3], validate=True)
    except binascii.Error as error:
        raise ValueError("FRESH_INDEX_BASE64") from error
    if base64.b64encode(decoded) != fields[3] or decoded != authorization:
        raise ValueError("FRESH_INDEX_AUTHORIZATION_MISMATCH")
    head = hashlib.sha256(b"\t".join(fields[:4])).hexdigest()
    if fields[4] != head.encode("ascii"):
        raise ValueError("FRESH_INDEX_ROW_SHA")
    if expected_head is not None and head.encode("ascii") != checked_sha(expected_head, "EXACT_HEAD_REQUIRED"):
        raise ValueError("FRESH_INDEX_EXTERNAL_HEAD_MISMATCH")
    return {
        "status": "VERIFIED_FRESH_INIT_INDEX",
        "authorizationSHA256": authorization_sha,
        "registryHead": head,
        "indexSHA256": hashlib.sha256(raw).hexdigest(),
        "indexBytes": len(raw),
        "reservedGenerations": 0,
        "committedGenerations": 0,
        "reservedRecords": 0,
        "committedRecords": 0,
        "reservedArchives": 0,
        "committedArchives": 0,
        "reservedRequests": 0,
        "committedReceipts": 0,
        "pending": False,
        "scope": "INDEX_BYTES_ONLY",
    }


def replay_private_tar(raw, expected_tar_sha, authorization_sha, expected_head=None):
    expected = checked_sha(expected_tar_sha, "EXACT_PRIVATE_TAR_SHA_REQUIRED")
    if not 0 < len(raw) <= MAX_TAR_BYTES or len(raw) % 512:
        raise ValueError("FRESH_PRIVATE_TAR_BOUND")
    actual = hashlib.sha256(raw).hexdigest()
    if actual.encode("ascii") != expected:
        raise ValueError("FRESH_PRIVATE_TAR_SHA")
    found = set()
    offset = 0
    index = None
    try:
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
            for member in archive:
                name = member.name
                if (name in found or member.offset != offset or member.offset_data != offset + 512
                        or member.pax_headers):
                    raise ValueError("FRESH_PRIVATE_TAR_MEMBER_IDENTITY")
                if name in DIRECTORIES:
                    valid = member.isdir() and member.size == 0
                elif name == LOCK:
                    valid = member.type == tarfile.REGTYPE and member.size == 0
                elif name == INDEX:
                    valid = member.type == tarfile.REGTYPE and 0 < member.size <= MAX_BYTES
                    if valid:
                        with archive.extractfile(member) as source:
                            index = source.read(MAX_BYTES + 1)
                        if len(index) != member.size:
                            raise ValueError("FRESH_PRIVATE_TAR_INDEX_TRUNCATED")
                else:
                    valid = False
                if not valid:
                    raise ValueError("FRESH_PRIVATE_TAR_UNEXPECTED_MEMBER")
                found.add(name)
                payload_end = member.offset_data + member.size
                offset = member.offset_data + ((member.size + 511) // 512) * 512
                if offset > len(raw) or any(raw[payload_end:offset]):
                    raise ValueError("FRESH_PRIVATE_TAR_NONZERO_MEMBER_PADDING")
    except tarfile.TarError as error:
        raise ValueError("FRESH_PRIVATE_TAR_FORMAT") from error
    if found != DIRECTORIES | {LOCK, INDEX} or len(raw) - offset < 1024 or any(raw[offset:]):
        raise ValueError("FRESH_PRIVATE_TAR_COMPLETE_SCOPE")
    result = replay(index, authorization_sha, expected_head)
    return {**result, "privateTARSHA256": actual, "privateTARBytes": len(raw),
            "privateMembers": len(found), "scope": "PRIVATE_CAPTURE_BYTES_ONLY"}


def read_index(path, maximum=MAX_BYTES):
    path = path.absolute()
    if any(item.is_symlink() for item in (path, *path.parents)):
        raise ValueError("FRESH_INDEX_SYMLINK")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or not 0 < before.st_size <= maximum:
            raise ValueError("FRESH_INDEX_FILE_SCOPE")
        raw = stream.read(maximum + 1)
        after = os.fstat(stream.fileno())
        if len(raw) != before.st_size or (after.st_size, after.st_mtime_ns, after.st_ctime_ns) != (
            before.st_size, before.st_mtime_ns, before.st_ctime_ns
        ):
            raise ValueError("FRESH_INDEX_CHANGED_DURING_READ")
        return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--authorization-sha", required=True)
    parser.add_argument("--expected-head")
    parser.add_argument("--private-tar-sha")
    args = parser.parse_args()
    try:
        if args.private_tar_sha is None:
            result = replay(read_index(args.capture), args.authorization_sha, args.expected_head)
        else:
            result = replay_private_tar(read_index(args.capture, MAX_TAR_BYTES),
                                        args.private_tar_sha, args.authorization_sha, args.expected_head)
    except (OSError, ValueError) as error:
        parser.exit(2, f"REFUSED {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
