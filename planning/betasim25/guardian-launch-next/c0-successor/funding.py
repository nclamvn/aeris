"""Conserve Guardian funds and evaluate the capacity of a serial allocation."""

BLOCK = 4096


def allocation(ledger, startup):
    """Use the same owner and two same-purpose holds, with no failed credit."""
    owner = 'guardian'
    general = ledger['remaining'][owner]
    normal = ledger['normalReserve'][owner]
    cleanup = ledger['normalCleanupReserve'][owner]
    owner_cap = startup['ownerCaps'][owner]
    failed = sum(amounts.get(owner, 0) for family in
                 (ledger['handoffLineage']['quarantine'], ledger['inFlight'])
                 for amounts in family.values())
    spent = owner_cap - general - normal - cleanup - failed
    if (spent < 0 or any(value < 0 or value % BLOCK for value in (general, normal, cleanup, failed))
            or set(ledger['handoffLineage']['quarantine']) & set(ledger['inFlight'])):
        raise ValueError('GUARDIAN_SAME_OWNER_CONSERVATION')
    if (normal != startup['samePurposeNormalHolds'][owner]
            or cleanup != startup['samePurposeCleanupHolds'][owner]
            or general != startup['perOwnerAvailableBytes'][owner]):
        raise ValueError('GUARDIAN_STARTUP_LEDGER_JOIN')

    profile = startup['guardianObligation']
    role_bytes = startup['normalGuardianRoleAllocatedBytes']
    phases = startup['guardianPhaseReservedBytes']
    windows = {}
    for phase, holds in phases.items():
        if (holds['normalClose'] != normal or holds['cleanup'] != cleanup
                or any(type(value) is not int or value <= 0 or value % BLOCK for value in holds.values())):
            raise ValueError('GUARDIAN_EXACT_PROTECTED_WINDOWS')
        windows[phase] = sum(holds.values()) - normal - cleanup
    live = windows['live']
    full_console = phases['live']['console']
    if live != max(windows.values()) or full_console < 500 * 1024:
        raise ValueError('GUARDIAN_EXACT_LIVE_CAPTURE_BOUND')
    prior = 0
    projections = {}
    for role in profile['remainingRoles']:
        # Optimistic alternative. Only earlier successful roles and this
        # role's active windows are counted at its failure boundary. Even
        # charging no current-role bytes outside the windows needs this much.
        projections[role] = {'precedingRoleBytes': prior, 'minimumForWindowsBytes': prior + live,
                             'minimumForConsoleOnlyBytes': prior + full_console}
        prior += role_bytes[role]
    if (prior != profile['normalRemainingAllocatedBytes']
            or prior + live != startup['guardianNetGeneralRequiredBytes']):
        raise ValueError('GUARDIAN_ROLE_PHASE_SOURCE_JOIN')
    worst = max(projections, key=lambda role: projections[role]['minimumForWindowsBytes'])
    return {
        'ownerCapBytes': owner_cap, 'availableGeneralBytes': general,
        'protectedNormalBytes': normal, 'protectedCleanupBytes': cleanup,
        'failedLeaseBytes': failed, 'regularAlreadySpentBytes': spent,
        'phaseGeneralWindowsBytes': windows, 'maximumConsoleLeaseBytes': full_console,
        'allNormalRoleBytes': prior, 'sourceRequiredBytes': prior + live,
        'sourceDeficitBytes': max(0, prior + live - general),
        'serialLimitingRole': worst, 'serialRoleProjections': projections,
        'serialWindowDeficitBytes': max(0, projections[worst]['minimumForWindowsBytes'] - general),
        'serialConsoleOnlyDeficitBytes': max(0, projections[worst]['minimumForConsoleOnlyBytes'] - general),
        'alternativeQualified': False, 'leaseRefundBytes': 0,
    }
