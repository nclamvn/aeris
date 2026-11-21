"""Isolated raw-console publication transaction for closed, registered cases."""

from dataclasses import dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat

import console_cohort

BLOCK = 4096
CONSOLE = 'guardian-console.raw'
METADATA = 'guardian-cohort.gcs'
LEDGER = 'raw-console-ledger.json'
LEDGER_MAX_BYTES = 32 * 1024


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


def allocated_size(size):
    return (size + BLOCK - 1) // BLOCK * BLOCK


def read_exact(path, size, digest):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_size == size, 'RAW_CONSOLE_FILE_SHAPE')
        data = stream.read(size + 1)
        after = path.lstat()
    identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    require(identity(before) == identity(after) and len(data) == size and sha(data) == digest,
            'RAW_CONSOLE_SHA_MISMATCH')
    return data, after.st_blocks * 512


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish_file(path, data):
    """Install once, or adopt an exact complete file left by an interrupted commit."""
    digest = sha(data)
    try:
        path.lstat()
    except FileNotFoundError:
        pending = path.with_name('.' + path.name + '.pending')
        fd = os.open(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(data)
                stream.flush()
                os.fchmod(stream.fileno(), 0o400)
                os.fsync(stream.fileno())
            read_exact(pending, len(data), digest)
            os.link(pending, path, follow_symlinks=False)
        finally:
            pending.unlink()
    sync_directory(path.parent)
    return read_exact(path, len(data), digest)


@dataclass(frozen=True)
class ClosedCase:
    """Inputs from a verified case close. Replay supplies controlled witnesses."""

    run: str
    receipt: Path
    receipt_sha256: str
    ap_remaining_bytes: int


def campaign_raw_domains(slot, session, receipt, registered):
    """Join the sealed campaign writer's top-level receipt to the raw census."""
    if receipt.parent == slot and re.fullmatch(r'campaign-attempt-01-case-0[12]\.json', receipt.name):
        return registered | {session / 'raw', session / 'simulation' / 'AP-state'}
    return registered


def case_cut(root, ref, case, role, raw_domains, walk_allocations):
    require(role['run'] == case.run and role['slot'] == ref.slot
            and re.fullmatch(r'beta-rc01-[a-z0-9-]{1,72}', case.run),
            'RAW_CONSOLE_CASE_IDENTITY')
    slot = root / ref.slot
    receipt = case.receipt
    require(receipt.is_relative_to(slot) and '..' not in receipt.parts
            and 0 < receipt.lstat().st_size <= 32768,
            'RAW_CONSOLE_RECEIPT_SCOPE')
    require(all(not path.is_symlink() for path in receipt.parents if path.is_relative_to(root)),
            'RAW_CONSOLE_RECEIPT_ALIAS')
    value = json.loads(read_exact(receipt, receipt.lstat().st_size, case.receipt_sha256)[0])
    require(value.get('format') == 'aeris-product-case' and value.get('version') == 1
            and value['context']['run'] == case.run and value['candidateSHA256'] == ref.source_sha256,
            'RAW_CONSOLE_RECEIPT_IDENTITY')
    session = slot / 'sessions' / case.run
    raw, ap = session / 'raw', session / 'simulation' / 'AP-state'
    require(not any(path.is_symlink() for path in (slot, session.parent, session, ap.parent)),
            'RAW_CONSOLE_CASE_ALIAS')
    registered = campaign_raw_domains(slot, session, receipt, raw_domains(slot))
    require({raw, ap} <= registered, 'RAW_CONSOLE_CASE_UNREGISTERED')
    total = 0

    def visit(_, info):
        nonlocal total
        directory = stat.S_ISDIR(info.st_mode)
        require(directory or (stat.S_ISREG(info.st_mode) and info.st_nlink == 1),
                'RAW_CONSOLE_ALLOCATION_ALIAS')
        allocation = info.st_blocks * 512
        total += max(BLOCK, allocation) if directory else allocation

    for directory in (raw, ap):
        walk_allocations(directory, visit)
    require(type(case.ap_remaining_bytes) is int and case.ap_remaining_bytes >= 0,
            'RAW_CONSOLE_AP_RESERVATION')
    return raw / CONSOLE, total


def publish(root, packs, refs, pack, cases, roles, *, raw_domains, walk_allocations,
            case_budget, guardian_cap_bytes, verify_case_close, check_write, before_commit):
    """Fence a replay ledger cut. Each raw case keeps its own existing AP cap."""
    archive = console_cohort.compact(packs, refs, pack)
    _, _, compressed_size = console_cohort.HEADER.unpack_from(archive)
    split = console_cohort.HEADER.size + compressed_size
    head = archive[:split]
    streams = tuple(pack.decode(raw, expected_context=ref.context(pack))['members']['console.txt']['raw']
                    for raw, ref in zip(packs, refs, strict=True))
    require(archive[split:] == b''.join(streams), 'RAW_CONSOLE_CODEC_SPLIT')
    require(set(cases) <= {ref.role for ref in refs}, 'RAW_CONSOLE_FOREIGN_CASE')
    require(root.resolve() == root and all(ref.source_sha256 == refs[0].source_sha256 for ref in refs),
            'RAW_CONSOLE_ROOT_OR_COHORT_IDENTITY')
    with os.fdopen(os.open(root / 'ledger.lock', os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as lock:
        lock_info = os.fstat(lock.fileno())
        require(stat.S_ISREG(lock_info.st_mode) and lock_info.st_nlink == 1, 'RAW_CONSOLE_LEDGER_LOCK_TYPE')
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger = root / LEDGER
        ledger_info = ledger.lstat()
        require(stat.S_ISREG(ledger_info.st_mode) and ledger_info.st_nlink == 1
                and 0 < ledger_info.st_size <= LEDGER_MAX_BYTES, 'RAW_CONSOLE_LEDGER_SHAPE')
        prior = ledger.read_bytes()
        current = json.loads(prior)
        require(prior == encoded(current) and type(current['generation']) is int
                and current['generation'] in (0, 1), 'RAW_CONSOLE_LEDGER_GENERATION')
        rows = {}
        inline = bytearray(head)
        targets = {}
        raw_extra = 0
        for ref, data in zip(refs, streams, strict=True):
            case = cases.get(ref.role)
            row = {'slot': ref.slot, 'bytes': len(data), 'sha256': sha(data),
                   'originalPackSHA256': ref.pack_sha256}
            if case is None:
                row['inlineOffset'] = len(inline)
                inline.extend(data)
            else:
                role = roles[ref.role]
                target, retained = case_cut(root, ref, case, role, raw_domains, walk_allocations)
                budget = case_budget(maximum_seconds=role['seconds'])
                cap = budget['categories']['APRaw']
                try:
                    _, present = read_exact(target, len(data), row['sha256'])
                    extra = 0
                except FileNotFoundError:
                    present, extra = 0, allocated_size(len(data))
                raw_extra += extra
                require(retained + extra + case.ap_remaining_bytes <= cap, 'RAW_CONSOLE_AP_CAP')
                require(case.ap_remaining_bytes == 0, 'RAW_CONSOLE_AP_NOT_CLOSED')
                verify_case_close(case, ref)
                row.update(path=str(target.relative_to(root)), rawCapBytes=cap,
                           rawBytesBeforeConsole=retained - present)
                targets[ref.role] = (case, role, target)
            rows[ref.role] = row
        metadata = bytes(inline)
        try:
            _, metadata_reserved = read_exact(root / METADATA, len(metadata), sha(metadata))
            metadata_extra = 0
        except FileNotFoundError:
            metadata_reserved = metadata_extra = allocated_size(len(metadata))
        control_charge = (max(BLOCK, root.stat().st_blocks * 512)
                          + lock_info.st_blocks * 512 + ledger_info.st_blocks * 512)
        ledger_reserve = LEDGER_MAX_BYTES if current['generation'] == 0 else 0
        require(control_charge + metadata_reserved + ledger_reserve <= guardian_cap_bytes,
                'RAW_CONSOLE_GUARDIAN_CAP')
        check_write(raw_extra + metadata_extra + ledger_reserve)
        for ref, data in zip(refs, streams, strict=True):
            if ref.role in targets:
                publish_file(targets[ref.role][2], data)
        publish_file(root / METADATA, metadata)

        # Fault tests exercise this boundary after durable writes and before
        # final reads. A valid ledger always refers to the post-write readback.
        before_commit(root)
        stored, metadata_charge = read_exact(root / METADATA, len(metadata), sha(metadata))
        restored = []
        for ref in refs:
            row = rows[ref.role]
            if ref.role in targets:
                case, role, target = targets[ref.role]
                data, charge = read_exact(target, row['bytes'], row['sha256'])
                _, observed = case_cut(root, ref, case, role, raw_domains, walk_allocations)
                verify_case_close(case, ref)
                require(observed == row['rawBytesBeforeConsole'] + charge
                        and observed <= row['rawCapBytes'], 'RAW_CONSOLE_ALLOCATION_CHANGED')
                row.update(consoleAllocatedBytes=charge, rawTotalAllocatedBytes=observed)
            else:
                start = row['inlineOffset']
                data = stored[start:start + row['bytes']]
            restored.append(data)
        require(console_cohort.restore(stored[:split] + b''.join(restored), refs, pack) == packs,
                'RAW_CONSOLE_EXACT_PACK_REPLAY')
        result = {'generation': 1, 'candidateC0SHA256': refs[0].source_sha256,
                  'metadataSHA256': sha(stored), 'metadataAllocatedBytes': metadata_charge,
                  'roles': rows}
        payload = encoded(result)
        if current['generation'] == 1:
            require(prior == payload, 'RAW_CONSOLE_ALREADY_COMMITTED_DIFFERENT_CUT')
            return result
        require(len(payload) <= LEDGER_MAX_BYTES, 'RAW_CONSOLE_LEDGER_BOUND')
        check_write(allocated_size(len(payload)))
        require((root / LEDGER).read_bytes() == prior, 'RAW_CONSOLE_LEDGER_CHANGED')
        pending = root / (LEDGER + '.next')
        _, pending_charge = publish_file(pending, payload)
        require(control_charge + metadata_charge + pending_charge <= guardian_cap_bytes,
                'RAW_CONSOLE_GUARDIAN_ACTUAL_CAP')
        os.replace(pending, root / LEDGER)
        sync_directory(root)
        return result
