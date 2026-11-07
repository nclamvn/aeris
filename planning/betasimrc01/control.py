"""Pure release sequencing and reservation rules, with no device/flight authority.

This module never treats a serialized PASS as evidence. Actual G0--G4 credits
remain with the source-held raw verifiers. Its output is a launch prerequisite,
not an execution permit or a replacement for the existing Guardian admission.
"""
from copy import deepcopy
from hashlib import sha256
import json

MIB = 2**20
GIB = 2**30
ORDER = ('G1', 'G2', 'G3', 'G4')
REQUIRED = (
    ('install', 'install', 0), ('cold-first', 'sdk', 0),
    ('cold-second', 'sdk', 0), ('native-journey', 'native', 2),
    ('archive-native', 'archive-unused', 0),
    ('short-polygon', 'polygon', 2), ('short-corridor', 'corridor', 2),
    ('polygon-1', 'polygon', 2), ('polygon-2', 'polygon', 2),
    ('archive-auto-first', 'archive-unused', 0), ('polygon-3', 'polygon', 2),
    ('corridor-1', 'corridor', 2), ('corridor-2', 'corridor', 2),
    ('corridor-3', 'corridor', 2), ('archive-auto-second', 'archive-unused', 0),
    ('link-loss', 'link-loss', 1), ('ap-reboot', 'ap-reboot', 1),
    ('app-restart', 'native-restart', 2), ('integrated-600', 'integrated', 2),
)
GUARDS = dict(hostHealthMs=100, writerMs=200, inputFreshnessMs=250, speedup=1,
              catchupCapMs=500, diskFloorBytes=10*GIB, dropFrames=False,
              fsyncBeforeSensor=True)


def need(ok, name):
    if not ok:
        raise ValueError('BETA_SIM_RC01_' + name)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'),
                       allow_nan=False) + '\n').encode()


def digest(value):
    return sha256(canonical(value)).hexdigest()


def validate(plan):
    need(plan['format'] == 'aeris-integrated-beta-campaign'
         and type(plan['version']) is int and plan['version'] == 1, 'SCHEMA')
    need(plan['sameReleaseAcrossGates'] is True and all(plan[k] is False for k in
         ('automaticRetries', 'automaticArchive', 'authorityRestorable')), 'AUTHORITY')
    need(canonical(plan['guards']) == canonical(GUARDS), 'GUARDS_UNCHANGED')
    for k, value in dict(artifactCapBytes=32*MIB, metadataCapBytes=100*MIB,
                        newCandidateMaximumBytes=2*MIB, repairVersionReservations=2,
                        repairVersionMaximumBytes=2*MIB, shortDiagnosticReservations=2,
                        freshAVDDataBytes=6144*MIB, freshAVDCacheBytes=32*MIB).items():
        need(type(plan[k]) is int and plan[k] == value, 'AUTHORIZED_BUDGET:' + k)
    need([(s['id'], s['kind'], s['generations']) for s in plan['steps']]
         == list(REQUIRED), 'COMPLETE_SEQUENCE_NO_SKIPPED_CORPUS')
    previous = 0
    for i, step in enumerate(plan['steps']):
        need(type(step['generations']) is int, 'GENERATION_TYPE')
        gate = 'G1' if i < 5 else 'G2' if i < 15 else 'G3' if i < 18 else 'G4'
        need(step['gate'] == gate and ORDER.index(gate) >= previous, 'GATE_ORDER')
        previous = ORDER.index(gate)
        need(type(step['seconds']) is int and step['seconds'] ==
             (760 if step['kind'] == 'integrated' else 180), 'DURATION')
        if step['kind'] == 'archive-unused':
            need(type(step['selectedCount']) is int and step['selectedCount'] ==
                 (2 if step['id'] == 'archive-native' else 8), 'ARCHIVE_BOUNDARY')
    return plan


def schedule(plan):
    """Worst-case generation *reservations*, explicitly not actual journal proof."""
    validate(plan)
    active = archived = batches = 0
    rows = []
    for step in plan['steps']:
        active += step['generations']
        need(active <= 8, 'NATIVE_GENERATIONS_BEFORE_ARCHIVE')
        boundary = step['kind'] == 'archive-unused'
        if boundary:
            need(active == step['selectedCount'], 'BOUNDARY_EXACT_COLD_SET')
            archived += active
            active = 0
            batches += 1
        need(archived <= 64 and batches <= 8, 'ARCHIVE_LIMITS')
        rows.append(dict(step=step['id'], directReserved=active,
                         archivedReserved=archived, batchesReserved=batches,
                         requiresOriginalUnusedProof=boundary))
    return dict(scope='RESERVATIONS_ONLY_NOT_JOURNAL_VERIFICATION', rows=rows,
                finalDirect=active, finalArchived=archived, finalBatches=batches,
                automaticArchive=False)


def forecast(plan, policy, *, artifact_current, free_bytes):
    """Full retention cap sum; shared pools charged once, evidence never deleted.

    Every 180s operation is conservatively charged its original full lane even
    when it will not start AP. This avoids guessing smaller native/SDK budgets.
    An existing single-operation admission is still required at each launch.
    """
    validate(plan)
    for n in (artifact_current, free_bytes):
        need(type(n) is int and n >= 0, 'OBSERVED_BYTES_INTEGER')
    short = policy['cases']['180']['budget']
    long = policy['cases']['760']['budget']
    keys = ('APRaw', 'clockJournalQuota', 'hostMainJournalQuota', 'transport')
    lane = lambda b: sum(b['categories'][k] for k in keys)
    for b in (short, long):
        need(b['floorBytes'] == 10*GIB and b['reserveBytes'] == 256*MIB, 'DISK_POLICY')
        need(b['taskHardPeakBytes'] == sum(b['categories'].values()), 'POLICY_CAP_SUM')
    shared = short['taskHardPeakBytes'] - lane(short)
    # The full 32MiB artifact domain is already in shared pools. Do not add it
    # again; old actual allocations are already reflected by live df as well.
    need(short['categories']['newIsolatedAPKAndArchiveReserve'] == plan['artifactCapBytes'],
         'ARTIFACT_POLICY_COHERENT')
    fresh_extra = (plan['freshAVDDataBytes'] + plan['freshAVDCacheBytes']
                   - policy['campaign']['globalAVDPositiveGrowthBytes'])
    need(fresh_extra >= 0, 'AVD_INITIAL_PLUS_GROWTH')
    short_cases = sum(s['seconds'] == 180 for s in plan['steps'])
    long_cases = sum(s['seconds'] == 760 for s in plan['steps'])
    short_reserve = plan['shortDiagnosticReservations']
    artifact_versions = (plan['newCandidateMaximumBytes'] +
                         plan['repairVersionReservations'] * plan['repairVersionMaximumBytes'])
    artifact_margin = plan['artifactCapBytes'] - artifact_current - artifact_versions
    required = (10*GIB + short['reserveBytes'] + shared + fresh_extra
                + (short_cases + short_reserve)*lane(short) + long_cases*lane(long))
    return dict(scope='FULL_RETAINED_CAP_SUM_NOT_LIVE_GUARDIAN_ADMISSION',
                planSHA256=digest(plan), artifactCurrentBytes=artifact_current,
                artifactCapBytes=plan['artifactCapBytes'],
                allVersionGrowthReserveBytes=artifact_versions,
                artifactUnassignedMarginBytes=artifact_margin,
                artifactWholeMilestoneFits=artifact_margin >= 0,
                shortCases=short_cases, shortDiagnosticReservations=short_reserve,
                longCases=long_cases, shortLaneBytes=lane(short), longLaneBytes=lane(long),
                sharedPoolsBytes=shared, additionalFreshAVDBytes=fresh_extra,
                requiredFreeBytes=required, actualFreeBytes=free_bytes,
                remainingDeficitBytes=max(0, required-free_bytes),
                diskWholeMilestoneFits=free_bytes >= required,
                nativeSchedule=schedule(plan), metadataCapBytes=plan['metadataCapBytes'],
                actualMetadataAdmission='REQUIRED_NOT_INFERRED_FROM_THIS_FORECAST',
                actualSignatureAndSourceAdmission='REQUIRED', actorsStarted=False)


class ReleaseSequence:
    """One-shot sequencing, not an acceptance oracle or flight command dispatcher.

    restart() latches any uncertain active operation. Verified gate results must
    be computed outside this object from raw bytes by held runtime verifiers.
    The object is deliberately not exposed as an HTTP grant/PASS ingestion API.
    """
    def __init__(self, plan, release):
        validate(plan)
        need(set(release) == {'candidate', 'apk', 'profile', 'firmware', 'policy', 'corpus'},
             'RELEASE_BINDING_FIELDS')
        need(all(type(v) is str and len(v) == 64 and
                 all(c in '0123456789abcdef' for c in v) for v in release.values()),
             'RELEASE_BINDING_SHA')
        self.plan, self.release = deepcopy(plan), deepcopy(release)
        self.index, self.active, self.failure = 0, None, None

    def reserve(self, step, release):
        need(self.failure is None and self.active is None, 'LATCHED_OR_ACTIVE')
        need(release == self.release, 'RELEASE_CHANGED_REQUALIFY_ALL_GATES')
        need(self.index < len(self.plan['steps']) and
             self.plan['steps'][self.index]['id'] == step, 'ONE_SEQUENCE_NO_SKIP')
        self.active = step

    def complete_verified_step(self, step):
        # Caller is the held verifier adapter, never a serialized user summary.
        need(self.failure is None and self.active == step, 'NO_OUTSTANDING_OPERATION')
        self.active = None
        self.index += 1

    def reject(self, reason):
        need(type(reason) is str and bool(reason), 'FAILURE_REASON')
        if self.failure is None:
            self.failure = reason

    def restart(self):
        if self.active is not None:
            self.reject('UNCERTAIN_OPERATION_AFTER_RESTART:' + self.active)
        return dict(nextIndex=self.index, active=self.active, failure=self.failure,
                    authorityRestored=False, runtimeAcceptance=False)
