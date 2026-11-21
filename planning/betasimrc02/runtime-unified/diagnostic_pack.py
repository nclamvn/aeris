"""STORE10 exact diagnostic byte members, without actor or authority semantics.

A dictionary is only original prior bytes. Every fresh proof is executed before
publication and is compared with its independently decoded original bytes.
"""
from pathlib import Path
import hashlib, json, os, re, stat, struct, zlib
HEADER = struct.Struct('<4sBBBBQIII32sB3x')
MAGIC = b'AD10'
VERSION = 1
KINDS = {'context': 0, 'intent': 1, 'history': 2, 'result': 3}
DICT = 32768
MAX_LOGICAL = 131072
MAX_PACK = 224 * 1024
BASE_BOUND = 12288
HISTORY_DELTA = 128
ADMIN_BOUNDS = {'fresh-install': 2048, 'sdk-first': 768, 'sdk-second': 768, 'native-gate': 768, 'unused-maintenance': 1024, 'archive-auto-first': 1024, 'archive-auto-second': 1024, 'archive-auto-third': 1024, 'polygon': 640, 'corridor': 640, 'polygon-1': 640, 'polygon-2': 640, 'polygon-3': 640, 'corridor-1': 640, 'corridor-2': 640, 'corridor-3': 640, 'link-loss': 1280, 'ap-reboot': 1280, 'native-restart': 1280, 'ap-observation': 1280, 'integrated': 768}

def need(ok, name):
    if not ok:
        raise ValueError('STORE10_DIAGNOSTIC_' + name)

def identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()
CLOCK_KEYS = ('startedHostNs', 'finishedHostNs', 'classifiedHostNs')

def history_clock_delta(raw, prior):
    """Only exact source-known clock leaves differ; never fresh PASS reuse."""
    try:
        old = json.loads(prior)
        new = json.loads(raw)
        if canonical(old) != prior or canonical(new) != raw:
            return None
        before = old['result']['runtime']['capture']
        after = new['result']['runtime']['capture']
        values = [after[key] for key in CLOCK_KEYS]
        if not all((type(x) is int and 0 <= x < 2 ** 64 for x in values)) or values != sorted(values):
            return None
        if not all((type(before[key]) is int and 0 <= before[key] < 2 ** 64 for key in CLOCK_KEYS)):
            return None
        for key, value in zip(CLOCK_KEYS, values):
            before[key] = value
        if canonical(old) != raw:
            return None
        return struct.pack('<QQQ', *values)
    except (KeyError, TypeError, ValueError, UnicodeError):
        return None

def _decode_clock_delta(body, prior):
    need(len(body) == 24 and bool(prior), 'CLOCK_DELTA_LENGTH_OR_BASE')
    try:
        old = json.loads(prior)
        need(canonical(old) == prior, 'CLOCK_BASE_CANONICAL')
        values = struct.unpack('<QQQ', body)
        need(list(values) == sorted(values), 'CLOCK_DELTA_ORDER')
        capture = old['result']['runtime']['capture']
        need(all((type(capture[key]) is int and 0 <= capture[key] < 2 ** 64 for key in CLOCK_KEYS)), 'CLOCK_BASE_SOURCE_SHAPE')
        for key, value in zip(CLOCK_KEYS, values):
            capture[key] = value
        return canonical(old)
    except (KeyError, TypeError, ValueError, UnicodeError) as error:
        raise ValueError('STORE10_DIAGNOSTIC_CLOCK_SOURCE_SHAPE') from error

def _frame(kind, sequence, raw, prior, *, role_index=255, failure=False):
    need(kind in KINDS and type(raw) is bytes and (len(raw) <= MAX_LOGICAL), 'SOURCE_MEMBER_BOUND')
    c = zlib.compressobj(6, zlib.DEFLATED, -15, zdict=prior) if prior else zlib.compressobj(6, zlib.DEFLATED, -15)
    packed = c.compress(raw) + c.flush()
    codec = int(len(packed) < len(raw))
    body = packed if codec else raw
    clock = history_clock_delta(raw, prior) if kind == 'history' and prior else None
    if clock is not None:
        codec = 2
        body = clock
    return HEADER.pack(MAGIC, VERSION, KINDS[kind], codec, int(failure), sequence, len(raw), len(body), zlib.crc32(body), hashlib.sha256(raw).digest(), role_index) + body

def decode(raw, *, expected_context=None):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_PACK, 'PHYSICAL_BOUND')
    at = 0
    sequence = 0
    dictionaries = {}
    rows = []
    reverse = {v: k for k, v in KINDS.items()}
    while at < len(raw):
        start = at
        need(len(raw) - at >= 64, 'TORN_HEADER')
        need(raw[at + 61:at + 64] == b'\x00' * 3, 'RESERVED_BYTES')
        magic, version, member, codec, flags, n, size, encoded, crc, digest, role_index = HEADER.unpack_from(raw, at)
        at += 64
        need(magic == MAGIC and version == VERSION and (member in reverse) and (codec in (0, 1, 2)) and (flags in (0, 1)), 'HEADER_SCHEMA')
        need(n == sequence and size <= MAX_LOGICAL and (encoded <= size) and (encoded <= len(raw) - at), 'SEQUENCE_OR_LENGTH')
        kind = reverse[member]
        body = raw[at:at + encoded]
        at += encoded
        need(zlib.crc32(body) == crc, 'CRC')
        prior = dictionaries.get(kind, b'')
        if codec == 2:
            need(kind == 'history', 'CLOCK_ONLY_HISTORY')
            logical = _decode_clock_delta(body, prior)
        elif codec:
            d = zlib.decompressobj(-15, zdict=prior) if prior else zlib.decompressobj(-15)
            try:
                logical = d.decompress(body, size + 1)
            except zlib.error as error:
                raise ValueError('STORE10_DIAGNOSTIC_DICTIONARY') from error
            need(d.eof and (not d.unconsumed_tail) and (not d.unused_data), 'EXACT_DEFLATE_EOF')
        else:
            logical = body
        need(len(logical) == size and hashlib.sha256(logical).digest() == digest, 'LOGICAL_SHA_LENGTH')
        if sequence == 0:
            need(kind == 'context' and role_index == 255 and (not flags) and (size <= 4096), 'FIRST_CONTEXT')
            context = json.loads(logical)
            need(canonical(context) == logical and set(context) == {'format', 'version', 'candidateSHA256', 'profileSHA256', 'roles'} and (context['format'] == 'aeris-unified13-diagnostic-context') and (type(context['version']) is int) and (context['version'] == 1), 'CONTEXT_SCHEMA')
            need(type(context['candidateSHA256']) is str and re.fullmatch('[a-f0-9]{64}', context['candidateSHA256']) is not None and (type(context['profileSHA256']) is str) and (re.fullmatch('[a-f0-9]{64}', context['profileSHA256']) is not None) and (type(context['roles']) is list) and (len(context['roles']) == 21) and all((type(x) is str and re.fullmatch('[a-z][a-z0-9-]{0,63}', x) is not None for x in context['roles'])) and (len(set(context['roles'])) == 21), 'FINITE_CONTEXT')
            if expected_context is not None:
                need(context == expected_context, 'CONTEXT_IDENTITY')
        else:
            need(kind != 'context' and 0 <= role_index < 21, 'MEMBER_ROLE_OR_CONTEXT')
        dictionaries[kind] = logical[-DICT:]
        rows.append({'kind': kind, 'raw': logical, 'failure': bool(flags), 'sequence': sequence, 'offset': start, 'encodedBytes': at - start, 'role': None if kind == 'context' else context['roles'][role_index]})
        sequence += 1
    return {'context': context, 'rows': rows, 'dictionaries': dictionaries, 'physicalBytes': len(raw), 'physicalSHA256': sha(raw)}

class Journal:

    def __init__(self, path, context, *, publish):
        self.path = Path(path)
        self.context = context
        self.publish = publish
        self.poisoned = False
        if self.path.exists():
            need(not any((q.is_symlink() for q in [self.path, *self.path.parents])) and self.path.is_file() and (self.path.stat().st_nlink == 1), 'ORIGINAL_NO_ALIAS')
            fd = os.open(self.path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
            with os.fdopen(fd, 'rb') as stream:
                before = os.fstat(stream.fileno())
                need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and (before.st_size <= MAX_PACK), 'ORIGINAL_READ_BOUND')
                self.original = stream.read(MAX_PACK + 1)
                need(identity(os.fstat(stream.fileno())) == identity(before) and len(self.original) == before.st_size, 'ORIGINAL_STABLE_PREFIX')
            self.state = decode(self.original, expected_context=context)
        else:
            self.original = b''
            self.state = {'rows': [], 'dictionaries': {}, 'physicalBytes': 0}

    def encoded_size(self, kind, raw, *, role, failure=False):
        need(role in self.context['roles'], 'DECLARED_ROLE')
        return len(_frame(kind, max(1, len(self.state['rows'])), raw, self.state['dictionaries'].get(kind, b''), role_index=self.context['roles'].index(role), failure=failure))

    def append(self, kind, raw, *, role, failure=False, encoded_limit=None):
        need(not self.poisoned, 'UNCERTAIN_NO_RETRY')
        need(role in self.context['roles'], 'DECLARED_ROLE')
        sequence = len(self.state['rows'])
        prefix = b''
        if not sequence:
            prefix = _frame('context', 0, canonical(self.context), b'')
            need(len(prefix) <= 512, 'SOURCE_CONTEXT512')
            sequence = 1
        frame = _frame(kind, sequence, raw, self.state['dictionaries'].get(kind, b''), role_index=self.context['roles'].index(role), failure=failure)
        need(encoded_limit is None or len(frame) <= encoded_limit, 'NORMAL_SOURCE_PROFILE_BOUND')
        combined = prefix + frame
        need(len(self.original) + len(combined) <= MAX_PACK, 'PHYSICAL_HARD_BOUND')
        proposed = self.original + combined
        checked = decode(proposed, expected_context=self.context)
        need(checked['rows'][-1]['raw'] == raw, 'INDEPENDENT_PREPUBLICATION_ROUNDTRIP')
        try:
            self.publish(self.path, combined, append=bool(self.original))
        except BaseException:
            self.poisoned = True
            raise
        self.original = proposed
        self.state = checked
        row = checked['rows'][-1]
        return {'format': 'aeris-unified13-diagnostic-prefix', 'version': 1, 'path': str(self.path), 'physicalBytes': len(proposed), 'physicalSHA256': sha(proposed), 'sequence': row['sequence'], 'kind': kind, 'role': role, 'logicalBytes': len(raw), 'logicalSHA256': sha(raw), 'candidateSHA256': self.context['candidateSHA256'], 'profileSHA256': self.context['profileSHA256']}

def read_reference(ref, *, expected_path, expected_context):
    need(type(ref) is dict and set(ref) == {'format', 'version', 'path', 'physicalBytes', 'physicalSHA256', 'sequence', 'kind', 'role', 'logicalBytes', 'logicalSHA256', 'candidateSHA256', 'profileSHA256'} and (ref['format'] == 'aeris-unified13-diagnostic-prefix') and (type(ref['version']) is int) and (ref['version'] == 1), 'REFERENCE_SCHEMA')
    need(type(ref['path']) is str and type(ref['kind']) is str and (ref['kind'] in KINDS) and (type(ref['role']) is str) and (ref['role'] in expected_context['roles']) and (type(ref['logicalBytes']) is int) and (0 <= ref['logicalBytes'] <= MAX_LOGICAL) and all((type(ref[k]) is str and re.fullmatch('[a-f0-9]{64}', ref[k]) is not None for k in ('physicalSHA256', 'logicalSHA256', 'candidateSHA256', 'profileSHA256'))), 'REFERENCE_TYPES')
    path = Path(ref['path'])
    need(path == Path(expected_path) and (not any((q.is_symlink() for q in [path, *path.parents]))), 'REFERENCE_FIXED_SCOPE')
    need(ref['candidateSHA256'] == expected_context['candidateSHA256'] and ref['profileSHA256'] == expected_context['profileSHA256'], 'REFERENCE_CONTEXT')
    need(type(ref['physicalBytes']) is int and 0 < ref['physicalBytes'] <= MAX_PACK, 'REFERENCE_PREFIX_BOUND')
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
    with os.fdopen(fd, 'rb') as stream:
        st = os.fstat(stream.fileno())
        need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and (st.st_size >= ref['physicalBytes']), 'REFERENCE_ORIGINAL')
        raw = stream.read(ref['physicalBytes'])
        need(identity(os.fstat(stream.fileno())) == identity(st), 'REFERENCE_STABLE')
    need(sha(raw) == ref['physicalSHA256'], 'REFERENCE_PREFIX_SHA')
    value = decode(raw, expected_context=expected_context)
    need(type(ref['sequence']) is int and 0 < ref['sequence'] < len(value['rows']), 'REFERENCE_SEQUENCE')
    row = value['rows'][ref['sequence']]
    need(row['kind'] == ref['kind'] and row['role'] == ref['role'] and (len(row['raw']) == ref['logicalBytes']) and (sha(row['raw']) == ref['logicalSHA256']), 'REFERENCE_LOGICAL_JOIN')
    return row['raw']

def full_campaign_budget(*, allocated, cap, source_eligibility=None):
    need(type(allocated) is int and type(cap) is int and (0 <= allocated <= cap) and (cap == 1152 * 1024), 'EXACT_ENVELOPE')
    later = sum(ADMIN_BOUNDS.values()) - ADMIN_BOUNDS['fresh-install']
    history = 20 * HISTORY_DELTA
    need(later == 17408 and history == 2560, 'FINITE_NORMAL_MULTIPLICITY')
    normal = (later + history + 4095) // 4096 * 4096
    eligible = type(source_eligibility) is dict and source_eligibility.get('format') == 'aeris-unified13-preactor-source-eligibility' and (type(source_eligibility.get('version')) is int) and (source_eligibility['version'] == 1) and (source_eligibility.get('supported') is True)
    refined=eligible and source_eligibility.get('fixedAdministrativeAllocationProfile140KiB')is True
    failure=max(140*1024,32*1024+32*1024)if refined else(max(160*1024,32*1024+32*1024)if eligible else 160*1024+32*1024)
    future = BASE_BOUND + normal + failure + 8192 + 4096
    return {'format': 'aeris-unified13-admin-whole-profile', 'version': 1, 'normalBaseBoundBytes': BASE_BOUND, 'normalLaterAdminBytes': later, 'normalLaterHistoryBytes': history, 'normalLaterPhysicalBoundBytes': normal, 'sourceBoundPhaseEligible': eligible,'sourceBoundPhysicalFailureProfile140KiB':refined, 'phaseEligibility': source_eligibility, 'failureGroupFutureBytes': failure, 'historyRootCaptureProfileBytes': 32768 if eligible else None, 'failureGroupsMutuallyExclusive': eligible, 'oneFailureAdminBytes': 160 * 1024, 'oneHistoryFailureBytes': 32 * 1024, 'finalBytes': 8192, 'appendSlackBytes': 4096, 'futurePhysicalBoundBytes': future, 'currentAllocatedBytes': allocated, 'hardEnvelopeBytes': cap, 'projectedBytes': allocated + future, 'admitted': allocated + future <= cap, 'stopAtFirstFailure': True, 'ratioAssumption': False, 'actorsAuthorized': False}
