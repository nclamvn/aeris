"""Compute the fixed Guardian obligations and an optimistic serial-role bound."""


def reconcile(cut, startup):
    from aeris_runtime.storage_profile import CONSOLE_WINDOW

    obligation = startup['guardianObligation']
    roles = obligation['remainingRoles']
    by_role = startup['normalGuardianRoleAllocatedBytes']
    phases = startup['guardianPhaseReservedBytes']
    peaks = {phase: sum(windows.values()) for phase, windows in phases.items()}
    active_peak = max(peaks.values())
    normal = sum(by_role[role] for role in roles)
    protected = (startup['samePurposeNormalHolds'].get('guardian', 0)
                 + startup['samePurposeCleanupHolds'].get('guardian', 0))
    available = cut['availableGeneralBytes']
    required = normal + active_peak - protected
    if (normal != obligation['normalRemainingAllocatedBytes']
            or active_peak != obligation['activePeakBytes']
            or required != cut['requiredGeneralBytes']
            or phases['live']['console'] != CONSOLE_WINDOW):
        raise ValueError('GUARDIAN_PHASE_AND_SOURCE_OBLIGATION_DRIFT')

    # Sensitivity only. Even dropping the whole current-role normal charge
    # during each peak and every later role from that failure branch is not
    # sufficient with the existing role budgets and enforced phase peaks.
    prior = 0
    serial_peaks = {}
    for role in roles:
        serial_peaks[role] = prior + active_peak - protected
        prior += by_role[role]
    worst_role = max(serial_peaks, key=serial_peaks.get)
    return {
        'perPhaseReservedBytes': peaks,
        'protectedSamePurposeBytes': protected,
        'remainingNormalRoleBytes': normal,
        'unchangedSourceDeficitBytes': max(0, required - available),
        'optimisticSerialRole': worst_role,
        'optimisticSerialRoleDeficitBytes': max(0, serial_peaks[worst_role] - available),
        'hypotheticalSerialAccountingUsedForAdmission': False,
        'quarantinedCreditBytes': 0,
    }
