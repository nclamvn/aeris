"""Preserve exact Guardian packs while storing opaque console bytes directly."""

import hashlib
import lzma
import struct

import closed_pack
from cohort_pack import MAX_BODY_BYTES, require_members, unpack_xz

MAGIC = b'GCS1'
HEADER = struct.Struct('<4sBI')
SECTION = struct.Struct('<III')
MAX_CONSOLE_BYTES = 500 * 1024


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def console_offsets(normalized, frame_count, pack):
    offset = frame_count * closed_pack.FRAME.size
    for name in ('context', *pack.MEMBERS):
        require(offset + closed_pack.LENGTH.size <= len(normalized), 'GUARDIAN_CONSOLE_MEMBER_HEADER')
        size, = closed_pack.LENGTH.unpack_from(normalized, offset)
        start = offset + closed_pack.LENGTH.size
        offset = start + size
        require(offset <= len(normalized), 'GUARDIAN_CONSOLE_MEMBER_BOUND')
        if name == 'console.txt':
            require(size <= MAX_CONSOLE_BYTES, 'GUARDIAN_CONSOLE_SOURCE_BOUND')
            return start, offset
    raise ValueError('GUARDIAN_CONSOLE_MEMBER_MISSING')


def compact(packs, originals, pack):
    require_members(originals)
    require(len(packs) == len(originals), 'GUARDIAN_CONSOLE_COMPLETE_INPUT')
    metadata = bytearray()
    console = bytearray()
    archive_size = closed_pack.ARCHIVE.size
    for raw, expected in zip(packs, originals, strict=True):
        require(hashlib.sha256(raw).hexdigest() == expected.pack_sha256, 'GUARDIAN_CONSOLE_INPUT_SHA')
        pack.decode(raw, expected_context=expected.context(pack))
        separate = closed_pack.compact(raw, pack)
        archive_header = separate[:archive_size]
        _, _, frames, _ = closed_pack.ARCHIVE.unpack(archive_header)
        normalized = unpack_xz(separate[archive_size:], closed_pack.BODY_LIMIT)
        start, end = console_offsets(normalized, frames, pack)
        size = end - start
        suffix_size = len(normalized) - end
        require(len(metadata) + SECTION.size + archive_size + start + suffix_size
                <= MAX_BODY_BYTES, 'GUARDIAN_CONSOLE_METADATA_BOUND')
        metadata.extend(SECTION.pack(start, suffix_size, size))
        metadata.extend(archive_header)
        metadata.extend(normalized[:start])
        metadata.extend(normalized[end:])
        console.extend(normalized[start:end])
    encoded = lzma.compress(metadata, preset=3)
    require(len(encoded) <= MAX_BODY_BYTES, 'GUARDIAN_CONSOLE_METADATA_ENCODED_BOUND')
    return HEADER.pack(MAGIC, len(originals), len(encoded)) + encoded + console


def restore(archive, originals, pack):
    require_members(originals)
    require(HEADER.size < len(archive) <= HEADER.size + MAX_BODY_BYTES
            + MAX_CONSOLE_BYTES * len(originals), 'GUARDIAN_CONSOLE_ARCHIVE_BOUND')
    magic, count, metadata_size = HEADER.unpack_from(archive)
    console_offset = HEADER.size + metadata_size
    require(magic == MAGIC and count == len(originals)
            and 0 < metadata_size <= MAX_BODY_BYTES and console_offset <= len(archive),
            'GUARDIAN_CONSOLE_ARCHIVE_HEADER')
    metadata = unpack_xz(archive[HEADER.size:console_offset], MAX_BODY_BYTES)
    meta_offset = 0
    result = []
    for expected in originals:
        require(meta_offset + SECTION.size + closed_pack.ARCHIVE.size <= len(metadata),
                'GUARDIAN_CONSOLE_SECTION_HEADER')
        prefix_size, suffix_size, console_size = SECTION.unpack_from(metadata, meta_offset)
        meta_offset += SECTION.size
        prefix_offset = meta_offset + closed_pack.ARCHIVE.size
        suffix_offset = prefix_offset + prefix_size
        meta_end = suffix_offset + suffix_size
        console_end = console_offset + console_size
        require(prefix_size + suffix_size + console_size <= closed_pack.BODY_LIMIT
                and console_size <= MAX_CONSOLE_BYTES and meta_end <= len(metadata)
                and console_end <= len(archive), 'GUARDIAN_CONSOLE_SECTION_BOUND')
        archive_header = metadata[meta_offset:prefix_offset]
        _, _, frames, _ = closed_pack.ARCHIVE.unpack(archive_header)
        normalized = (metadata[prefix_offset:suffix_offset] + archive[console_offset:console_end]
                      + metadata[suffix_offset:meta_end])
        require(console_offsets(normalized, frames, pack) == (prefix_size, prefix_size + console_size),
                'GUARDIAN_CONSOLE_SECTION_SCOPE')
        raw = closed_pack.restore(archive_header + lzma.compress(normalized, preset=3), pack)
        require(hashlib.sha256(raw).hexdigest() == expected.pack_sha256, 'GUARDIAN_CONSOLE_ORIGINAL_SHA')
        pack.decode(raw, expected_context=expected.context(pack))
        result.append(raw)
        meta_offset = meta_end
        console_offset = console_end
    require(meta_offset == len(metadata) and console_offset == len(archive),
            'GUARDIAN_CONSOLE_TRAILING_DATA')
    return tuple(result)
