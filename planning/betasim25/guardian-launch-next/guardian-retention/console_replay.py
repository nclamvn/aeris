"""Measure the exact holdout and verify the lossless byte floor."""

from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cohort_pack
import console_cohort
from cohort_replay import BLOCK, C0_SHA, KIB, LIMIT, aligned, measure_archive, mostly_console_pack, require, selected


def source_bound(original, identity, pack):
    """Upper bound for the V2 pack for every possible same-length console."""
    value = pack.decode(original, expected_context=identity.context(pack))
    members = value['members']
    console_size = len(members['console.txt']['raw'])
    physical = len(pack.canonical(value['context'])) + pack.HEADER.size
    for record in members.values():
        size = len(record['raw'])
        require(record['sealed'] and not record['failureOnly'], 'GUARDIAN_CONSOLE_CLOSED_INPUT')
        frames = max(1, (size + pack.MAX_RECORD - 1) // pack.MAX_RECORD)
        physical += size + 32 + frames * pack.HEADER.size
    # V2 accepts arbitrary console bytes with this length and its raw
    # fallback never exceeds payload plus the frame and footer sizes.
    return console_size, aligned(physical) + BLOCK


def replay():
    baseline = json.loads((HERE / 'cohort-mock.json').read_bytes())
    with selected() as (_, _, candidate, _, _, _, pipeline):
        from aeris_runtime import integrated_release, member_pack, storage_profile

        pipeline.require_closed_contract()
        roles = list(integrated_release.roles())
        require(len(roles) == 21 and roles[-1] == 'integrated', 'GUARDIAN_CONSOLE_EXACT_ROLES')
        scope = [(role, candidate['roleSlots'][role], storage_profile.GUARDIAN_NORMAL_KIB[role] * KIB)
                 for role in roles[:-1]]
        packs = tuple(mostly_console_pack(member_pack, *row, index) for index, row in enumerate(scope))
        refs = tuple(cohort_pack.Original(role, slot, C0_SHA, hashlib.sha256(raw).hexdigest())
                     for (role, slot, _), raw in zip(scope, packs, strict=True))
        console_bytes = 0
        bound = {}
        for raw, ref, (_, _, cap) in zip(packs, refs, scope, strict=True):
            count, maximum = source_bound(raw, ref, member_pack)
            require(maximum <= cap and 0 < count <= console_cohort.MAX_CONSOLE_BYTES,
                    'GUARDIAN_CONSOLE_ALL_VALUES_FIT_LEGACY_CAP')
            bound[ref.role] = {'consoleBytes': count, 'worstCaseV2BytesWithDirectory': maximum,
                               'legacyRoleCapBytes': cap, 'packSHA256': ref.pack_sha256}
            console_bytes += count

        with TemporaryDirectory(prefix='codex-tmp-guardian-console-', dir=HERE) as temp:
            root = Path(temp)
            _, previous = measure_archive(root, 'baseline.gcc', packs, refs, member_pack)
            require(previous + BLOCK == baseline['holdoutChargedBytes'], 'GUARDIAN_CONSOLE_EXACT_BASELINE')
            encoded = console_cohort.compact(packs, refs, member_pack)
            path = root / 'console.gcs'
            with path.open('xb') as out:
                out.write(encoded)
                out.flush()
                os.fsync(out.fileno())
            fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            actual = path.read_bytes()
            require(console_cohort.restore(actual, refs, member_pack) == packs, 'GUARDIAN_CONSOLE_EXACT_DISK_REPLAY')
            charged = path.stat().st_blocks * 512 + BLOCK
            require(charged < previous + BLOCK, 'GUARDIAN_CONSOLE_MEASURED_IMPROVEMENT')

            _, _, metadata_size = console_cohort.HEADER.unpack_from(actual)
            console_start = console_cohort.HEADER.size + metadata_size
            wrong_console = actual[:-1] + bytes([actual[-1] ^ 1])
            wrong_metadata = bytearray(actual)
            wrong_metadata[console_start - 8] ^= 1
            wrong_hash = (replace(refs[0], pack_sha256='0' * 64), *refs[1:])
            attempts = ((wrong_console, refs), (bytes(wrong_metadata), refs),
                        (actual[:-1], refs), (actual + b'\0', refs), (actual, wrong_hash))
            for candidate_archive, expected in attempts:
                try:
                    console_cohort.restore(candidate_archive, expected, member_pack)
                except ValueError:
                    pass
                else:
                    raise AssertionError('GUARDIAN_CONSOLE_INVALID_ARCHIVE_ACCEPTED')

    # There are 256**console_bytes valid originals with the fixed metadata.
    # A decoder may know all original hashes. Give those hashes their full
    # byte capacity to keep the counting lower bound conservative.
    hash_side_information = len(refs) * hashlib.sha256().digest_size
    worst_case_floor = console_bytes - hash_side_information
    require(worst_case_floor > LIMIT, 'GUARDIAN_CONSOLE_UNIVERSAL_CAP_IMPOSSIBLE')
    return {'candidateC0SHA256': C0_SHA, 'fixtureRoles': len(refs), 'roles': bound,
            'baselineChargedBytes': previous + BLOCK, 'newChargedBytes': charged,
            'savedBytes': previous + BLOCK - charged, 'limitBytes': LIMIT,
            'residualBytes': max(0, charged - LIMIT), 'directoryChargeBytes': BLOCK,
            'exactConsoleBytes': console_bytes, 'hashSideInformationBytes': hash_side_information,
            'worstCaseLosslessFloorBytes': worst_case_floor,
            'worstCaseGapBytes': worst_case_floor - LIMIT,
            'rejectedInvalidReplays': len(attempts), 'productionBudgetCreditBytes': 0,
            'archiveSHA256': hashlib.sha256(actual).hexdigest(),
            'sourceSHA256': {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                             for name in ('closed_pack.py', 'cohort_pack.py', 'cohort_replay.py',
                                          'console_cohort.py', 'console_replay.py')}}


if __name__ == '__main__':
    print(json.dumps(replay(), indent=2, sort_keys=True))
