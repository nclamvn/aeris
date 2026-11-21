"""Measure the compact closed Guardian logs on all twenty predecessor roles."""

import hashlib
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'm5001-inventory')]
from inventory_c0 import C0_SHA, prior, selected
from closed_pack import compact, require, restore

KIB = 1024
LIMIT = 1560 * KIB


def fixture_pack(pack, role, case, seed, *, console=None, failure=False, seconds=330):
    from planning.betasimrc02.g0qualify12.qa.stream_fixture import rows, streamed_records

    root = prior.ROOT / 'evidence/betarc01/m3302/guardian'
    context = {'profile': pack.PROFILE, 'role': role, 'case': case,
               'sourceSHA256': C0_SHA, 'owner': 'guardian'}
    output = bytearray(pack._frame(0, 0, pack.canonical(context), b''))
    sequence = 0
    dictionary = b''

    def add(name, source):
        nonlocal sequence, dictionary
        digest = hashlib.sha256()
        if name not in pack.APPEND_MEMBERS:
            raw = b''.join(source)
            parts = [raw[at:at + pack.MAX_RECORD] for at in range(0, len(raw), pack.MAX_RECORD)] or [b'']
            for index, part in enumerate(parts):
                sequence += 1
                final = index == len(parts) - 1
                output.extend(pack._frame(pack.MEMBERS[name], sequence, part, dictionary,
                                          final=final, failure_only=failure,
                                          member_sha=hashlib.sha256(raw).digest() if final else None))
                dictionary = (dictionary + part)[-pack.DICT_BYTES:]
            return
        for raw in source:
            sequence += 1
            digest.update(raw)
            output.extend(pack._frame(pack.MEMBERS[name], sequence, raw, dictionary))
            dictionary = (dictionary + raw)[-pack.DICT_BYTES:]
        sequence += 1
        output.extend(pack._frame(pack.MEMBERS[name], sequence, b'', dictionary,
                                  final=True, failure_only=failure, member_sha=digest.digest()))

    for name in pack.MEMBERS:
        if name == 'health-audit.bin':
            source = (raw for _, raw in streamed_records(rows(seconds, seed=seed)))
        else:
            raw = (root / name).read_bytes() if name != 'console.txt' or console is None else console
            source = (raw[at:at + pack.MAX_RECORD] for at in range(0, len(raw), pack.MAX_RECORD))
        add(name, source)
    return bytes(output)


def replay():
    started = time.monotonic()
    results = {}
    with selected() as (_, _, c0, _, _, _, pipeline):
        from aeris_runtime import integrated_release, member_pack, storage_profile

        pipeline.require_closed_contract()
        names = list(integrated_release.roles())
        require(names[-1] == 'integrated' and len(names) == 21, 'GUARDIAN_EXACT_CAMPAIGN_ROLES')
        with TemporaryDirectory(prefix='codex-tmp-guardian-retention-', dir=HERE) as temp:
            scratch = Path(temp)
            for index, role in enumerate(names[:-1]):
                original = fixture_pack(member_pack, role, c0['roleSlots'][role], seed=910031 + index * 17)
                encoded = compact(original, member_pack)
                before = scratch / (role + '.pack')
                after = scratch / (role + '.gcr')
                before.write_bytes(original)
                after.write_bytes(encoded)
                require(restore(after.read_bytes(), member_pack) == before.read_bytes(),
                        'GUARDIAN_DISK_ROUNDTRIP_ORIGINAL')
                results[role] = {'sourceLogicalBytes': len(original),
                                 'sourceAllocatedBytes': before.stat().st_blocks * 512,
                                 'retainedAllocatedBytes': after.stat().st_blocks * 512,
                                 'sha256': hashlib.sha256(original).hexdigest()}

            stress_bytes = 0
            for index, role in enumerate(names[:-1]):
                case = c0['roleSlots'][role]
                cap = storage_profile.GUARDIAN_NORMAL_KIB[role] * KIB
                base = fixture_pack(member_pack, role, case, 12, console=b'', seconds=0)
                # Include a block for the pack directory and room for raw frame
                # headers. Each original stays inside its selected role cap.
                seed = 702001 + index
                console = random.Random(seed).randbytes(cap - len(base) - 4608)
                original = fixture_pack(member_pack, role, case, 12, console=console, seconds=0)
                over = len(original) - (cap - 4096)
                if over > 0:
                    # Incompressible console changes the following V2 dictionary.
                    console = random.Random(seed).randbytes(len(console) - over - 128)
                    original = fixture_pack(member_pack, role, case, 12, console=console, seconds=0)
                require(((len(original) + 4095) // 4096) * 4096 + 4096 <= cap,
                        'GUARDIAN_ENTROPY_ORIGINAL_WITHIN_ROLE_CAP')
                encoded = compact(original, member_pack)
                measured = scratch / ('stress-' + role + '.gcr')
                measured.write_bytes(encoded)
                stress_bytes += measured.stat().st_blocks * 512
            require(stress_bytes > LIMIT, 'GUARDIAN_WITHIN_ROLE_CAP_ENTROPY_COUNTEREXAMPLE')

            hard = random.Random(940021).randbytes(500 * KIB)
            adversarial = fixture_pack(member_pack, names[0], c0['firstSlot'], seed=920015, console=hard)
            compressed = compact(adversarial, member_pack)
            decoded = member_pack.decode(restore(compressed, member_pack))
            require(decoded['members']['console.txt']['raw'] == hard, 'GUARDIAN_HIGH_ENTROPY_LOG_LOSS')
            require(len(compressed) >= len(hard) - 4096, 'GUARDIAN_HIGH_ENTROPY_EXPECTED')
            # Four such normal sealed inputs would exhaust the proposed
            # aggregate, independent of the nominal fixture's compression.
            require(4 * len(compressed) > LIMIT, 'GUARDIAN_HIGH_ENTROPY_CAP_COUNTEREXAMPLE')
            for damaged in (compressed[:-1], compressed + b'\0',
                            compressed[:10] + bytes([compressed[10] ^ 1]) + compressed[11:]):
                try:
                    restore(damaged, member_pack)
                except (ValueError, OSError):
                    pass
                else:
                    raise AssertionError('GUARDIAN_DAMAGED_ARCHIVE_ACCEPTED')
            try:
                compact(fixture_pack(member_pack, names[0], c0['firstSlot'], 12, failure=True), member_pack)
            except ValueError as error:
                require(str(error) == 'GUARDIAN_ARCHIVE_REQUIRES_FULL_NORMAL_CLOSE', 'GUARDIAN_FAILURE_REFUSAL')
            else:
                raise AssertionError('GUARDIAN_FAILURE_PACK_ACCEPTED_FOR_COMPACTION')
    source = sum(row['sourceAllocatedBytes'] for row in results.values())
    retained = sum(row['retainedAllocatedBytes'] for row in results.values())
    require(retained <= LIMIT, 'GUARDIAN_MOCK_COHORT_1560_KIB')
    return {'scope': '330-second synthetic audit rows and retained member originals for each role',
            'roles': results, 'sourceAllocatedBytes': source, 'retainedAllocatedBytes': retained,
            'limitBytes': LIMIT, 'headroomBytes': LIMIT - retained,
            'highEntropyCohortWithinOriginalRoleCapsBytes': stress_bytes,
            'highEntropyConsoleBytesRestored': len(hard), 'highEntropyArchiveBytes': len(compressed),
            'failurePackRefused': True, 'damagedArchivesRefused': 3,
            'productionBudgetCreditBytes': 0, 'seconds': round(time.monotonic() - started, 3)}


if __name__ == '__main__':
    print(json.dumps(replay(), indent=2, sort_keys=True))
