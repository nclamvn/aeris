"""Capacity checks for the exact first polygon; intentionally no writer permit."""

from copy import deepcopy

from polygon_capsule import FIRST, SLOTS, need

ARTIFACT_CAP = 40 * 2**20
RESERVE = 5 * 2**20
META_CAP = 101 * 2**20
DIAGNOSTIC_GRANT = 148 * 1024
LANES = ('APRaw', 'clockJournalQuota', 'hostMainJournalQuota', 'transport')


def disk_requirements(short, long, declared):
    need(tuple(declared)[:len(FIRST)] == FIRST and len(declared) == 21
         and sum(row['seconds'] == 180 for row in declared.values()) == 20
         and all((declared[r]['slot'], declared[r]['seconds']) == (s, 180)
                 for r, s in zip(FIRST, SLOTS, strict=True)), 'DISK_EXACT_ROLE_PLAN')
    lane_short = sum(short['categories'][name] for name in LANES)
    lane_long = sum(long['categories'][name] for name in LANES)
    # Same fixed APFS, shared runtime, AVD, floor and reserve as R2.
    fixed = (short['floorBytes'] + short['reserveBytes'] + short['taskHardPeakBytes']
             - lane_short + (6144 + 32 - 512) * 2**20)
    need(short['floorBytes'] == 10 * 2**30 and fixed > 0, 'DISK_FLOOR')
    return {'fixedBytes': fixed, 'shortLaneBytes': lane_short, 'longLaneBytes': lane_long,
            'repairLanes': 2, 'stageRequiredBytes': fixed + (len(FIRST) + 2) * lane_short,
            'integratedRequiredBytes': fixed + (20 + 2) * lane_short + lane_long}


def admit_capacity(*, declared, short, long, free, power, existing_artifact, capsule_allocated,
                   historical_review_allocation, metadata_actual, ledger, profile, campaign_need,
                   registry_charge, future_files, project_funding, diagnostics_old, diagnostics_used,
                   diagnostic_bound):
    need(ledger['phase'] == 'FAILURE_DRAIN' and ledger['closed'] is False
         and ledger['mockOnly'] is False, 'ORIGINAL_OWNER_NOT_FAILED')
    owners = {k: deepcopy(ledger[k]) for k in ('phase', 'failed', 'remaining', 'inFlight',
              'normalReserve', 'normalCleanupReserve', 'closureRemaining', 'closingOwners')}
    old_held = ledger['handoffLineage']['quarantine']
    need(not (set(old_held) & set(owners['inFlight'])), 'ORIGINAL_LEASES_DISJOINT')
    owners['inFlight'].update(deepcopy(old_held))
    owners['remaining']['campaign'] -= registry_charge
    need(owners['remaining']['campaign'] >= 0, 'REGISTRY_PRECHARGE')
    # Keep all 21 future control/ledger slots in the metadata calculation. The
    # failed owner stays failed. The capacity predicate must not grant ownership.
    metadata = project_funding(metadata_actual, owners, future_files + registry_charge + diagnostic_bound)
    need(metadata.cap == META_CAP and not metadata.admitted
         and 'FAILED_OWNERSHIP_RETAINED' in metadata.blockers, 'RETAIN_FAILED_OWNERSHIP')
    guardian_need = sum(profile['normalGuardianRoleAllocatedBytes'][r] for r in FIRST)
    phase_windows = profile['guardianPhaseReservedBytes']
    normal = owners['normalReserve']['guardian']
    cleanup = owners['normalCleanupReserve']['guardian']
    need(all((row['normalClose'], row['cleanup']) == (normal, cleanup)
             for row in phase_windows.values()), 'EXACT_GUARDIAN_TAGGED_HOLDS')
    guardian_need += max(sum(row.values()) - normal - cleanup for row in phase_windows.values())
    disk = disk_requirements(short, long, declared)
    disk['freeBytes'] = free
    artifact_projected = existing_artifact + capsule_allocated + RESERVE
    diagnostic_total = diagnostics_used + diagnostic_bound
    blockers = {
        'DISK_STAGE': free < disk['stageRequiredBytes'],
        'POWER': not (power['AC'] or power['batteryPercent'] >= 30),
        'ARTIFACT_STAGE': artifact_projected > ARTIFACT_CAP,
        'METADATA_STAGE': metadata.total > META_CAP or any(b != 'FAILED_OWNERSHIP_RETAINED'
                                                             for b in metadata.blockers),
        'GUARDIAN_STAGE': guardian_need > owners['remaining']['guardian'],
        'CAMPAIGN_STAGE': campaign_need > owners['remaining']['campaign'],
        'DIAGNOSTIC_STAGE': diagnostics_used != diagnostics_old
                            or diagnostic_bound != DIAGNOSTIC_GRANT,
    }
    rejected = [name for name, reject in blockers.items() if reject]
    return {'capacityAdmitted': not rejected, 'capacityBlockers': rejected, 'disk': disk,
            'artifact': {'existingBytes': existing_artifact, 'minimumReserveBytes': RESERVE,
                         'capsuleAllocatedBytes': capsule_allocated, 'capBytes': ARTIFACT_CAP,
                         'projectedBytes': artifact_projected,
                         'withHistoricalReviewInputsBytes': artifact_projected + historical_review_allocation,
                         'scope': 'ONE_SELECTED_CAPSULE_PLUS_EXISTING_ARTIFACT_UNION'},
            'metadata': metadata.as_dict(), 'campaign': {'availableBytes': owners['remaining']['campaign'],
                'requiredBytes': campaign_need, 'registryPrechargeBytes': registry_charge},
            'guardian': {'availableBytes': owners['remaining']['guardian'], 'requiredBytes': guardian_need},
            'diagnostic': {'priorCapBytes': diagnostics_old, 'actualBytes': diagnostics_used,
                           'reservedBytes': diagnostic_bound, 'totalWithReservationBytes': diagnostic_total,
                           'spentOrActivated': False},
            'quarantine': {'leaseCount': len(owners['inFlight']),
                           'bytes': sum(sum(v.values()) for v in owners['inFlight'].values()),
                           'refundBytes': 0},
            'writerAuthority': False}
