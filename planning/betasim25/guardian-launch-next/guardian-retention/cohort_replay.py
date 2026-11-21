"""Measure the original hard cohort with one shared-dictionary archive."""

from dataclasses import replace
import hashlib
import json
import os
import random
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import closed_pack
import cohort_pack
from replay import C0_SHA, KIB, LIMIT, fixture_pack, require, selected

BLOCK = 4096


def aligned(size):
    return ((size + BLOCK - 1) // BLOCK) * BLOCK


def original_stress_pack(pack, role, slot, cap, index):
    """Replay the exact console and bound from the first retention experiment."""
    base = fixture_pack(pack, role, slot, 12, console=b'', seconds=0)
    seed = 702001 + index
    console = random.Random(seed).randbytes(cap - len(base) - 4608)
    original = fixture_pack(pack, role, slot, 12, console=console, seconds=0)
    over = len(original) - (cap - BLOCK)
    if over > 0:
        console = random.Random(seed).randbytes(len(console) - over - 128)
        original = fixture_pack(pack, role, slot, 12, console=console, seconds=0)
    return original


def mostly_console_pack(pack, role, slot, cap, index):
    """Codec stress input with minimal structured members and unique console."""
    from planning.betasimrc02.g0qualify12.qa.stream_fixture import rows

    context = {'profile': pack.PROFILE, 'role': role, 'case': slot,
               'sourceSHA256': C0_SHA, 'owner': 'guardian'}
    encoder = pack.Encoder(context)
    for name in pack.MEMBERS:
        if name == 'health-audit.bin':
            raw = b''.join(frame for _, _, frame in rows(0, seed=120000 + index))
        elif name == 'console.txt':
            raw = random.Random(725401 + index).randbytes(cap - 2 * BLOCK)
        else:
            raw = b'' if name in pack.APPEND_MEMBERS else b'{}'
        token, _ = encoder.prepare(name, raw, final=True)
        encoder.commit(token)
    return bytes(encoder.physical)


def measure_archive(directory, name, packs, originals, pack):
    encoded = cohort_pack.compact(packs, originals, pack)
    path = directory / name
    with path.open('xb') as out:
        out.write(encoded)
        out.flush()
        os.fsync(out.fileno())
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    persisted = path.read_bytes()
    require(cohort_pack.restore(persisted, originals, pack) == packs, 'GUARDIAN_COHORT_EXACT_DISK_REPLAY')
    return persisted, path.stat().st_blocks * 512


def replay():
    baseline = json.loads((HERE / 'retention-mock.json').read_bytes())
    with selected() as (_, _, c0, _, _, _, pipeline):
        from aeris_runtime import integrated_release, member_pack, storage_profile

        pipeline.require_closed_contract()
        roles = list(integrated_release.roles())
        require(len(roles) == 21 and roles[-1] == 'integrated', 'GUARDIAN_COHORT_EXACT_ROLES')
        scope = [(role, c0['roleSlots'][role], storage_profile.GUARDIAN_NORMAL_KIB[role] * KIB)
                 for role in roles[:-1]]
        with TemporaryDirectory(prefix='codex-tmp-guardian-cohort-', dir=HERE) as temp:
            root = Path(temp)
            packs = tuple(original_stress_pack(member_pack, *row, index) for index, row in enumerate(scope))
            originals = tuple(cohort_pack.Original(role, slot, C0_SHA, hashlib.sha256(raw).hexdigest())
                              for (role, slot, _), raw in zip(scope, packs, strict=True))
            separate_bytes = 0
            console_bytes = 0
            for entry, (_, _, cap), raw in zip(originals, scope, packs, strict=True):
                require(aligned(len(raw)) + BLOCK <= cap, 'GUARDIAN_COHORT_SOURCE_CAP')
                legacy = closed_pack.compact(raw, member_pack)
                path = root / (entry.slot + '.gcr')
                path.write_bytes(legacy)
                separate_bytes += path.stat().st_blocks * 512
                console_bytes += len(member_pack.decode(raw)['members']['console.txt']['raw'])
            require(separate_bytes == baseline['highEntropyCohortWithinOriginalRoleCapsBytes'],
                    'GUARDIAN_COHORT_BASELINE_REPRODUCTION')
            persisted, shared = measure_archive(root, 'hard.gcc', packs, originals, member_pack)
            charged = shared + BLOCK
            require(charged <= LIMIT and separate_bytes - charged >= 88 * KIB,
                    'GUARDIAN_COHORT_REQUESTED_STORAGE_TARGET')

            altered = bytearray(persisted)
            altered[-8] ^= 1
            wrong_hash = (replace(originals[0], pack_sha256='0' * 64), *originals[1:])
            attempts = ((persisted[:-1], originals), (bytes(altered), originals),
                        (persisted, wrong_hash), (persisted, tuple(reversed(originals))))
            for archive, expected in attempts:
                try:
                    cohort_pack.restore(archive, expected, member_pack)
                except ValueError:
                    pass
                else:
                    raise AssertionError('GUARDIAN_COHORT_INVALID_REPLAY_ACCEPTED')

            holdout = tuple(mostly_console_pack(member_pack, *row, index) for index, row in enumerate(scope))
            require(all(aligned(len(raw)) + BLOCK <= cap for raw, (_, _, cap) in zip(holdout, scope, strict=True)),
                    'GUARDIAN_COHORT_HOLDOUT_SOURCE_CAP')
            holdout_refs = tuple(replace(entry, pack_sha256=hashlib.sha256(raw).hexdigest())
                                 for entry, raw in zip(originals, holdout, strict=True))
            _, holdout_bytes = measure_archive(root, 'holdout.gcc', holdout, holdout_refs, member_pack)
            require(holdout_bytes + BLOCK > LIMIT, 'GUARDIAN_COHORT_HOLDOUT_EXCEEDS_TARGET')
    return {'candidateC0SHA256': C0_SHA, 'fixtureRoles': len(originals),
            'originalPackSHA256': {entry.role: entry.pack_sha256 for entry in originals},
            'archiveSHA256': hashlib.sha256(persisted).hexdigest(), 'hardConsoleBytes': console_bytes,
            'separateAllocatedBytes': separate_bytes, 'sharedAllocatedBytes': shared,
            'directoryChargeBytes': BLOCK, 'sharedChargedBytes': charged,
            'savedBytes': separate_bytes - charged, 'limitBytes': LIMIT,
            'headroomBytes': LIMIT - charged, 'rejectedInvalidReplays': len(attempts),
            'holdoutChargedBytes': holdout_bytes + BLOCK,
            'holdoutExcessBytes': holdout_bytes + BLOCK - LIMIT,
            'productionBudgetCreditBytes': 0,
            'sourceSHA256': {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                             for name in ('closed_pack.py', 'replay.py', 'cohort_pack.py', 'cohort_replay.py')}}


if __name__ == '__main__':
    print(json.dumps(replay(), indent=2, sort_keys=True))
