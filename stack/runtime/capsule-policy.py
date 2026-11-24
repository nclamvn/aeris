"""Capacity checks for the exact first polygon; intentionally no writer permit."""

from copy import deepcopy

from polygon_capsule import FIRST, SLOTS, need

ARTIFACT_CAP = 40 * 2**20 + 404 * 1024
RESERVE = 5 * 2**20
META_CAP = 101 * 2**20
DIAGNOSTIC_GRANT = 148 * 1024
DIAGNOSTIC_AUTHORIZED = True
LANES = ('APRaw', 'clockJournalQuota', 'hostMainJournalQuota', 'transport')


def disk_requirements(short, long, declared):
    need(tuple(declared)[:len(FIRST)] == FIRST and len(declared) == 6
         and sum(row['seconds'] == 180 for row in declared.values()) == 6
         and all((declared[r]['slot'], declared[r]['seconds']) == (s, 760 if r == 'integrated' else 180)
                 for r, s in zip(FIRST, SLOTS, strict=True)), 'DISK_EXACT_ROLE_PLAN')
    lane_short = sum(short['categories'][name] for name in LANES)
    lane_long = sum(long['categories'][name] for name in LANES)
    # Same fixed APFS, shared runtime, AVD, floor and reserve as R2.
    fixed = (short['floorBytes'] + short['reserveBytes'] + short['taskHardPeakBytes']
             - lane_short + (6144 + 32 - 512) * 2**20)
    need(short['floorBytes'] == 10 * 2**30 and fixed > 0, 'DISK_FLOOR')
    return {'fixedBytes': fixed, 'shortLaneBytes': lane_short, 'longLaneBytes': lane_long,
            'repairLanes': 2, 'stageRequiredBytes': fixed + (len(FIRST) + 2) * lane_short,
            'integratedRequiredBytes': fixed + (len(FIRST) + 2) * lane_short}
