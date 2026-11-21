"""Share an XZ dictionary across closed Guardian packs and recover exact V2 bytes."""

from dataclasses import dataclass
import hashlib
import lzma
import struct

import closed_pack

MAGIC = b'GCC1'
HEADER = struct.Struct('<4sB')
MAX_ROLES = 20
MAX_BODY_BYTES = 32 * 1024**2


@dataclass(frozen=True)
class Original:
    role: str
    slot: str
    source_sha256: str
    pack_sha256: str

    def context(self, pack):
        return {'profile': pack.PROFILE, 'role': self.role, 'case': self.slot,
                'sourceSHA256': self.source_sha256, 'owner': 'guardian'}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unpack_xz(encoded, limit):
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=closed_pack.XZ_MEMORY_LIMIT)
    try:
        raw = decoder.decompress(encoded, max_length=limit + 1)
    except lzma.LZMAError as error:
        raise ValueError('GUARDIAN_COHORT_INVALID_XZ') from error
    require(decoder.eof and not decoder.unused_data and len(raw) <= limit,
            'GUARDIAN_COHORT_XZ_BOUND')
    return raw


def require_members(originals):
    require(0 < len(originals) <= MAX_ROLES
            and len({entry.role for entry in originals}) == len(originals)
            and len({entry.slot for entry in originals}) == len(originals),
            'GUARDIAN_COHORT_DISTINCT_ROLES_AND_SLOTS')


def compact(packs, originals, pack):
    """Put each normalized pack into one compression stream in the sealed order."""
    require_members(originals)
    require(len(packs) == len(originals), 'GUARDIAN_COHORT_COMPLETE_INPUT')
    body = bytearray()
    for raw, entry in zip(packs, originals, strict=True):
        require(hashlib.sha256(raw).hexdigest() == entry.pack_sha256,
                'GUARDIAN_COHORT_INPUT_SHA')
        pack.decode(raw, expected_context=entry.context(pack))
        separate = closed_pack.compact(raw, pack)
        index = closed_pack.ARCHIVE.size
        normalized = unpack_xz(separate[index:], closed_pack.BODY_LIMIT)
        section_size = index + len(normalized)
        require(len(body) + closed_pack.LENGTH.size + section_size <= MAX_BODY_BYTES,
                'GUARDIAN_COHORT_BODY_BOUND')
        body.extend(closed_pack.LENGTH.pack(section_size))
        body.extend(separate[:index])
        body.extend(normalized)
    encoded = lzma.compress(body, preset=3)
    require(len(encoded) <= MAX_BODY_BYTES, 'GUARDIAN_COHORT_ENCODED_BOUND')
    return HEADER.pack(MAGIC, len(originals)) + encoded


def restore(archive, originals, pack):
    """Check each exact V2 SHA against the expected originals held by the caller."""
    require_members(originals)
    require(HEADER.size < len(archive) <= HEADER.size + MAX_BODY_BYTES, 'GUARDIAN_COHORT_INPUT_BOUND')
    magic, count = HEADER.unpack_from(archive)
    require(magic == MAGIC and count == len(originals), 'GUARDIAN_COHORT_HEADER')
    body = unpack_xz(archive[HEADER.size:], MAX_BODY_BYTES)
    result = []
    offset = 0
    index = closed_pack.ARCHIVE.size
    for entry in originals:
        require(offset + closed_pack.LENGTH.size <= len(body), 'GUARDIAN_COHORT_SECTION_HEADER')
        section_size, = closed_pack.LENGTH.unpack_from(body, offset)
        offset += closed_pack.LENGTH.size
        end = offset + section_size
        require(index < section_size <= index + closed_pack.BODY_LIMIT and end <= len(body),
                'GUARDIAN_COHORT_SECTION_BOUND')
        separate = body[offset:offset + index] + lzma.compress(body[offset + index:end], preset=3)
        raw = closed_pack.restore(separate, pack)
        require(hashlib.sha256(raw).hexdigest() == entry.pack_sha256, 'GUARDIAN_COHORT_ORIGINAL_SHA')
        pack.decode(raw, expected_context=entry.context(pack))
        result.append(raw)
        offset = end
    require(offset == len(body), 'GUARDIAN_COHORT_TRAILING_DATA')
    return tuple(result)
