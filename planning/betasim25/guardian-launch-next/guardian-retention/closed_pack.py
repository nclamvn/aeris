"""Lossless storage of sealed Guardian packs with exact V2 prefix recovery."""

import hashlib
import lzma
import struct

MAGIC = b'GCR1'
ARCHIVE = struct.Struct('<4sIH32s')
FRAME = struct.Struct('<BBH')
ROW = struct.Struct('<IBH')
SHAPE = struct.Struct('<BH')
LENGTH = struct.Struct('<I')
BODY_LIMIT = 16 * 1024**2
ROW_LIMIT = 4200
ROW_MAX = 1024
MEMBER_LIMIT = 8 * 1024**2
XZ_MEMORY_LIMIT = 32 * 1024**2


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def audit_rows(raw):
    position = 0
    for index in range(1, ROW_LIMIT + 1):
        if position == len(raw):
            return
        require(len(raw) - position >= ROW.size, 'GUARDIAN_AUDIT_TORN_ROW')
        sequence, kind, size = ROW.unpack_from(raw, position)
        position += ROW.size
        require(sequence == index and kind in (1, 2, 3)
                and size <= min(ROW_MAX, len(raw) - position), 'GUARDIAN_AUDIT_ROW_SHAPE')
        yield kind, raw[position:position + size]
        position += size
    require(position == len(raw), 'GUARDIAN_AUDIT_ROW_LIMIT')


def audit_transpose(raw):
    shapes = bytearray()
    groups = {kind: [] for kind in (1, 2, 3)}
    for kind, payload in audit_rows(raw):
        shapes.extend(SHAPE.pack(kind, len(payload)))
        groups[kind].append(payload)
    columns = bytearray()
    for group in groups.values():
        width = max(map(len, group), default=0)
        last = b'\0' * width
        deltas = []
        for payload in group:
            padded = payload.ljust(width, b'\0')
            deltas.append(bytes(a ^ b for a, b in zip(padded, last)))
            last = padded
        for column in zip(*deltas):
            columns.extend(column)
    return LENGTH.pack(len(shapes) // SHAPE.size) + shapes + columns


def audit_restore(raw):
    require(len(raw) >= LENGTH.size, 'GUARDIAN_AUDIT_ARCHIVE_HEADER')
    count, = LENGTH.unpack_from(raw)
    start = LENGTH.size
    end = start + count * SHAPE.size
    require(count <= ROW_LIMIT and end <= len(raw), 'GUARDIAN_AUDIT_ARCHIVE_ROWS')
    shapes = list(SHAPE.iter_unpack(raw[start:end]))
    groups = {kind: [] for kind in (1, 2, 3)}
    for index, (kind, size) in enumerate(shapes):
        require(kind in groups and size <= ROW_MAX, 'GUARDIAN_AUDIT_ARCHIVE_ROW')
        groups[kind].append((index, size))
    restored = [b''] * count
    for kind, group in groups.items():
        width = max((size for _, size in group), default=0)
        stride = len(group)
        offset = end
        end += width * stride
        require(end <= len(raw), 'GUARDIAN_AUDIT_ARCHIVE_COLUMNS')
        previous = bytearray(width)
        for row, (index, size) in enumerate(group):
            for column in range(width):
                previous[column] ^= raw[offset + column * stride + row]
            require(not any(previous[size:]), 'GUARDIAN_AUDIT_ARCHIVE_PADDING')
            restored[index] = ROW.pack(index + 1, kind, size) + bytes(previous[:size])
    require(end == len(raw), 'GUARDIAN_AUDIT_ARCHIVE_TRAILING')
    return b''.join(restored)


def compact(original, pack):
    """Check all originals before offering a compact terminal representation."""
    value = pack.decode(original)
    members = value['members']
    require(set(members) == set(pack.MEMBERS)
            and all(m['sealed'] and not m['failureOnly'] for m in members.values()),
            'GUARDIAN_ARCHIVE_REQUIRES_FULL_NORMAL_CLOSE')
    descriptors = bytearray()
    position = 0
    while position < len(original):
        _, member, bits, _, size, compressed_size, _ = pack.HEADER.unpack_from(original, position)
        descriptors.extend(FRAME.pack(member, bits & 6, size))
        position += pack.HEADER.size + compressed_size
    frame_count = len(descriptors) // FRAME.size
    require(0 < frame_count <= 65535, 'GUARDIAN_ARCHIVE_FRAME_COUNT')
    parts = [pack.canonical(value['context']), *(
        audit_transpose(members[name]['raw']) if name == 'health-audit.bin' else members[name]['raw']
        for name in pack.MEMBERS)]
    content = bytes(descriptors) + b''.join(LENGTH.pack(len(part)) + part for part in parts)
    require(len(content) <= BODY_LIMIT, 'GUARDIAN_ARCHIVE_BODY_BOUND')
    encoded = ARCHIVE.pack(MAGIC, len(original), frame_count, hashlib.sha256(original).digest())
    encoded += lzma.compress(content, preset=3)
    require(len(encoded) <= BODY_LIMIT and restore(encoded, pack) == original,
            'GUARDIAN_ARCHIVE_EXACT_ROUNDTRIP')
    return encoded


def restore(archive, pack):
    require(type(archive) is bytes and ARCHIVE.size < len(archive) <= BODY_LIMIT,
            'GUARDIAN_ARCHIVE_INPUT_BOUND')
    magic, original_size, frame_count, digest = ARCHIVE.unpack_from(archive)
    require(magic == MAGIC and 0 < original_size <= pack.MAX_PHYSICAL and frame_count > 0,
            'GUARDIAN_ARCHIVE_HEADER')
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=XZ_MEMORY_LIMIT)
    try:
        content = decoder.decompress(archive[ARCHIVE.size:], max_length=BODY_LIMIT + 1)
    except lzma.LZMAError as error:
        raise ValueError('GUARDIAN_ARCHIVE_INVALID_XZ') from error
    position = frame_count * FRAME.size
    require(decoder.eof and not decoder.unused_data and position <= len(content) <= BODY_LIMIT,
            'GUARDIAN_ARCHIVE_EXACT_XZ_EOF')
    descriptors = list(FRAME.iter_unpack(content[:position]))
    members = {}
    for member, name in ((0, 'context'), *((number, name) for name, number in pack.MEMBERS.items())):
        require(position + LENGTH.size <= len(content), 'GUARDIAN_ARCHIVE_MEMBER_HEADER')
        size, = LENGTH.unpack_from(content, position)
        position += LENGTH.size
        require(size <= min(MEMBER_LIMIT, len(content) - position), 'GUARDIAN_ARCHIVE_MEMBER_BOUND')
        raw = content[position:position + size]
        position += size
        members[member] = audit_restore(raw) if name == 'health-audit.bin' else raw
    require(position == len(content) and descriptors[0] == (0, 0, len(members[0])),
            'GUARDIAN_ARCHIVE_MEMBERS_EXACT')
    output = bytearray()
    dictionary = b''
    offsets = dict.fromkeys(members, 0)
    for sequence, (member, flags, size) in enumerate(descriptors):
        require(member in members and flags in (0, 2) and size <= pack.MAX_RECORD
                and (sequence == 0) == (member == 0), 'GUARDIAN_ARCHIVE_FRAME_SHAPE')
        end = offsets[member] + size
        raw = members[member][offsets[member]:end]
        require(len(raw) == size, 'GUARDIAN_ARCHIVE_FRAME_BOUNDS')
        final = flags == 2
        footer = hashlib.sha256(members[member]).digest() if final else None
        output.extend(pack._frame(member, sequence, raw, dictionary, final=final, member_sha=footer))
        require(len(output) <= original_size, 'GUARDIAN_ARCHIVE_ORIGINAL_SIZE')
        if member:
            dictionary = (dictionary + raw)[-pack.DICT_BYTES:]
        offsets[member] = end
    require(all(offsets[member] == len(raw) for member, raw in members.items())
            and len(output) == original_size and hashlib.sha256(output).digest() == digest,
            'GUARDIAN_ARCHIVE_ORIGINAL_SHA')
    return bytes(output)
