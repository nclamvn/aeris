"""Evaluate which Guardian reservations can be reduced with exact log retention."""


def serial_cut(funding):
    current = funding['availableGeneralBytes']
    limiting = funding['serialLimitingRole']
    prefix = funding['serialRoleProjections'][limiting]['precedingRoleBytes']
    retained_console = 500 * 1024
    console_lease = funding['maximumConsoleLeaseBytes']
    other_live = funding['phaseGeneralWindowsBytes']['live'] - console_lease
    if not 0 < retained_console <= console_lease or other_live < 0:
        raise ValueError('C0_GUARDIAN_SOURCE_WINDOWS')
    # A dedicated append-only raw file has telescoping allocation growth in a
    # pre-existing directory. Its console payload needs no member pack headers.
    # The historical pack format remains selected until a full replacement is qualified.
    raw_lane_requirement = prefix + retained_console + other_live
    return {'retainedConsoleBytes': retained_console, 'earlierRoleBoundBytes': prefix,
            'maximumEarlierRoleBytesWithOriginalWindows': current - console_lease - other_live,
            'hypotheticalRawLaneSavingsBytes': console_lease - retained_console,
            'hypotheticalRawLaneResidualBytes': max(0, raw_lane_requirement - current),
            'minimumEarlierRoleReductionEvenWithoutOtherWindowsBytes':
                max(0, prefix + retained_console - current),
            'selectedLedgerCreditBytes': 0}
