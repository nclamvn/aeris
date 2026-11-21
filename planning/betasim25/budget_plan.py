"""BETA-SIM25 preparatory arithmetic, not admission, authority, or a runtime fork.

Reads the sealed CAPSULE24 source and its single source-only audit. The explicit user-approved
1608KiB policy is data only; it never grants actor authority. No actors or mutable runtime APIs.
"""
from pathlib import Path
import ast
import hashlib
import json
import shutil
import stat

ROOT = Path(__file__).resolve().parents[2]
STAGE = Path('planning/betasimrc02/runtime-capsule24')
RUNTIME = STAGE / 'runtime/source/aeris_runtime'
AUDIT = Path('planning/betasimrc02/capsule24-verification/admission24.json')
BLOCK = 4096
KIB = 1024
MIB = 1024 * KIB
OLD_DIAGNOSTIC = 1164 * KIB
RAW = 128 * KIB
TERMINAL = BLOCK
PROPOSED_COHORTS = 3
SOURCE_PATHS = (
    STAGE/'funding_scope.py', STAGE/'factored_control.py',
    STAGE/'diagnostic_pack.py', STAGE/'lifecycle.py', STAGE/'entry.py',
    RUNTIME/'assets/integrated-release.json', RUNTIME/'assets/release-plan-h13.json',
    RUNTIME/'resource_model.py', RUNTIME/'storage_profile.py',
    RUNTIME/'metadata_campaign.py', RUNTIME/'inventory.py',
    RUNTIME/'release_plan_h13.py', Path('planning/betasimrc02/g3live/scenario.py'),
    AUDIT,
)


def need(ok, code):
    if not ok:
        raise ValueError('BETASIM25_PLAN_' + code)


def round_block(n):
    need(type(n) is int and n >= 0, 'BYTE_INTEGER')
    return (n + BLOCK - 1) // BLOCK * BLOCK


def literal_assignment(raw, name):
    matches = [n.value for n in ast.parse(raw).body
               if isinstance(n, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    need(len(matches) == 1, 'ONE_SOURCE_CONSTANT_' + name)
    return ast.literal_eval(matches[0])


def literal_return(raw, function):
    methods = [n for n in ast.parse(raw).body
               if isinstance(n, ast.FunctionDef) and n.name == function]
    need(len(methods) == 1, 'ONE_SOURCE_FUNCTION_' + function)
    rows = [n for n in methods[0].body if isinstance(n, ast.Return)]
    need(len(rows) == 1, 'ONE_LITERAL_RETURN_' + function)
    return ast.literal_eval(rows[0].value)


def control_bound(role_count):
    need(type(role_count) is int and 1 <= role_count <= 21, 'ROLE_COUNT')
    # Same source-held conservative 160/80 bounds, no compression credit.
    # The single failure terminates the cohort; no retry can append another.
    frames = 2 * role_count + 1
    failure = 512 + 512 + frames * 64 + role_count * 160 + (role_count-1) * 80 + 4096
    normal = 512 + 512 + (2 * role_count) * 64 + role_count * (160+80)
    maximum = max(failure, normal)
    control = round_block(maximum)
    return {'roles': role_count, 'contextBytes': 512, 'twoCursorBytes': 512,
            'maximumFrames': frames, 'frameBytes': 64, 'intentBoundBytes': 160,
            'normalResultBoundBytes': 80, 'oneFailureCanonicalBytes': 4096,
            'maximumFailureCountPerCohort': 1, 'failurePathControlBytes': failure,
            'normalPathControlBytes': normal, 'maximumControlBytes': maximum,
            'controlPhysicalBytes': control, 'rawPhysicalBytes': RAW,
            'terminalPhysicalBytes': TERMINAL,
            'cohortPhysicalBytes': control + RAW + TERMINAL,
            'context512For21RolesProved': False, 'roundtripFor21RolesProved': False,
            'basis': 'CONSERVATIVE_LAYOUT_ARITHMETIC_REQUIRES_REAL_CODEC_PROOF'}


def diagnostic_proposal(repairs=2):
    need(type(repairs) is int and 0 <= repairs <= 2, 'REPAIR_BOUND_0_1_2')
    bound = control_bound(21)
    count = 1 + repairs
    future = count * bound['cohortPhysicalBytes']
    return {'scopeAmendment': 'APPROVED_EXPLICIT_CHAT_BUDGET_ONLY',
            'oldRoot': 'evidence/betasim-g3-life', 'oldRootImmutableInPlace': True,
            'oldPhysicalBytes': OLD_DIAGNOSTIC, 'maximumCohorts': count,
            'initialCohorts': 1, 'repairCohortsReservedNotAutomatic': repairs,
            'perCohort': bound, 'futurePhysicalBytes': future,
            'proposedCombinedDiagnosticCapBytes': OLD_DIAGNOSTIC + future,
            'oldEvidenceCreditBytes': 0, 'failedOwnerRefundBytes': 0,
            'moveOldBytes': False, 'deleteOldBytes': False,
            'oldAndNewBothChargedToGlobalMetadataAndDisk': True,
            'newRootLocation': 'UNASSIGNED_UNTIL_REVIEWED_RUNTIME_DESIGN',
            'newRootMustBeCountedByInventoryBeforeCreation': True,
            'repairRuntimeOwnerBudget': 'NOT_PROVED_BY_DIAGNOSTIC_RESERVATION',
            'perRepairRequiresNewSourceProofAndResidualGlobalLedgerCut': True,
            'automaticRetry': False, 'actorAuthorityGranted': False}


def raw_failure_bound(normal_prefix=20, failed_role_bytes=RAW):
    need(type(normal_prefix) is int and 0 <= normal_prefix <= 20, 'NORMAL_PREFIX')
    need(type(failed_role_bytes) is int and 0 <= failed_role_bytes <= RAW, 'FAILURE_RAW')
    required = normal_prefix * 4096 + failed_role_bytes
    return {'normalPrefixRoles': normal_prefix, 'normalStdoutPerRoleMaximum': 4096,
            'failureRoleRawMaximum': failed_role_bytes, 'requestedWorstCaseBytes': required,
            'globalRawCapBytes': RAW, 'allWorstCaseRawFits': required <= RAW,
            'quotaExhaustionOutcome': 'INCOMPLETE_STOP_PRESERVE_CAPTURED_BYTES_NO_RETRY',
            'allFailureBytesGuaranteed': required <= RAW}


def historical_evidence(refs):
    need(type(refs) is list and all(type(v) is dict and set(v) == {'path', 'sha256'}
         and type(v['path']) is str and type(v['sha256']) is str
         and len(v['sha256']) == 64 for v in refs), 'HISTORY_REFERENCES')
    return {'references': refs, 'scope': 'HISTORICAL_INTEGRITY_ONLY',
            'oldProofRestoresAuthority': False, 'actorAuthorityGranted': False,
            'newGenesisRequired': True, 'newColdBootsRequired': True}


def physical(root):
    need(root.is_dir() and not root.is_symlink(), 'OBSERVED_ROOT')
    total = 0
    for p in root.rglob('*'):
        st = p.lstat()
        need(not stat.S_ISLNK(st.st_mode), 'NO_SYMLINK')
        if stat.S_ISDIR(st.st_mode):
            continue
        need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, 'ORIGINAL_REGULAR_FILE')
        total += st.st_blocks * 512
    return total


def propose(audit, integrated, release, funded, *, repairs=2):
    need(type(audit) is dict and audit.get('actorsStarted') is False
         and audit.get('authorityGranted') is False, 'SOURCE_ONLY_AUDIT')
    steps = integrated['steps']
    need(len(steps) == len(release['roles']) == 21, 'FULL_21_PLAN')
    aliases = {'install': 'fresh-install', 'cold-first': 'sdk-first',
               'cold-second': 'sdk-second', 'native-journey': 'native-gate',
               'archive-native': 'unused-maintenance', 'short-polygon': 'polygon',
               'short-corridor': 'corridor', 'app-restart': 'native-restart',
               'integrated-600': 'integrated', 'ap-reboot-observation': 'ap-observation'}
    roles = [aliases.get(s['id'], s['id']) for s in steps]
    need(set(roles) == set(release['roles']) and len(set(roles)) == 21, 'ROLE_MAPPING')
    diagnostic = diagnostic_proposal(repairs)
    d = audit['diagnostic']
    need(d['currentBytes'] == d['capBytes'] == OLD_DIAGNOSTIC
         and d['futureBytes'] == 140*KIB, 'ACTUAL_FULL_OLD_ENVELOPE')
    metadata = audit['metadata']; artifact = audit['artifact']
    need(metadata['metadataCapBytes'] == 101*MIB
         and artifact['artifactCapBytes'] == 40*MIB
         and artifact['artifactVersionReserveBytes'] == 6*MIB, 'EXISTING_GLOBAL_GUARDS')
    current = metadata['currentHostMetadataBytes']; future = metadata['futureSharedMetadataBytes']
    need(current + future == metadata['wholeMetadataWithGateReserveBytes'], 'AUDIT_SAME_CUT_CONSERVATION')
    projected = current + future + diagnostic['futurePhysicalBytes']
    artifact_head = artifact['artifactCapBytes'] - artifact['artifactCurrentBytes'] - 6*MIB
    integrated_step = next(s for s in steps if s['kind'] == 'integrated')
    matrix = []
    for index, (role, step) in enumerate(zip(roles, steps)):
        declared = release['roles'][role]
        need(declared['stepId'] == step['id'] and declared['seconds'] == step['seconds'], 'ROLE_DURATION_JOIN')
        matrix.append({'index': index, 'role': role, 'gate': step['gate'],
                       'driver': declared['driver'], 'physicsSeconds': step['seconds'],
                       'supervisorMaximumSeconds': 1200 if step['kind']=='integrated' else 600,
                       'currentlyFunded': role in funded, 'slot': step['slot'],
                       'newGenerations': step['generations']})
    return {'format': 'aeris-betasim25-preparatory-budget-proposal', 'version': 1,
            'status': 'POLICY_APPROVED_RUNTIME_NOT_QUALIFIED',
            'wholeCampaignAdmitted': False, 'actorsAuthorized': False,
            'policyReference': {'path':'planning/betasim25/TIP.md', 'sha256':hashlib.sha256((ROOT/'planning/betasim25/TIP.md').read_bytes()).hexdigest()},
            'candidateCreated': False, 'runtimeAssemblyCreated': False,
            'scopeAmendment': diagnostic, 'roleMatrix': matrix,
            'currentlyFundedRoleCount': len(funded), 'wholeRequiredRoleCount': 21,
            'unfundedRoles': [r for r in roles if r not in funded],
            'decoderCurrentRoleCount': 7,
            'integratedClockContract': {'physicsSeconds': integrated_step['seconds'],
                'requiredContinuousAirborneVideoSeconds': 600,
                'actualSupervisorMaximumSeconds': 1200,
                'existingCodecMaximumSeconds': 600, 'compatible': False},
            'metadataSameCutProjection': {'historicalActualBytes': current,
                'existingAll21FutureBytes': future, 'additionalDiagnosticFutureBytes': diagnostic['futurePhysicalBytes'],
                'projectedBytes': projected, 'capBytes': 101*MIB,
                'headroomBytes': 101*MIB-projected,
                'initialAndRepairAdditionalOwnerMetadata': 'NOT_PROVED_NOT_CREDITED',
                'snapshotOnlyNotNewAdmission': True,
                'diagnosticInSavedFuture': 'SEPARATE_SAVED143360B_CAPACITY_TEST_NOT_AN_ADMITTED_METADATA_HOLD',
                'projectionMethod': 'CONSERVATIVE_ADD_ALL_PROPOSED_DIAGNOSTIC_FUTURE_NO_RELEASE_CREDIT'},
            'artifactSnapshot': {**artifact, 'headroomAfterOriginalReserveBytes': artifact_head,
                'previewExampleBytesPerVersion': 651264,
                'onePreviewExampleFitsSnapshot': 651264 <= artifact_head,
                'threePreviewExampleBytes': 3*651264,
                'threePreviewExampleFitsSnapshot': 3*651264 <= artifact_head,
                'previewExampleIsNewCandidateProof': False},
            'diskSnapshot': {**audit['disk'], 'newAVDStarted': False, 'snapshotOnlyNotAdmission': True},
            'campaignProducer': audit['campaignProducerObligation'],
            'rawFailureCompleteness': raw_failure_bound(),
            'productEvidenceLimits': ['MOCK_PAYLOAD_READBACK_NOT_REAL_CAMERA_EXECUTION',
                'SYNTHETIC_CAPTURE_ACTUAL_IMAGES_ZERO', 'ANDROID_INJECTED_TOUCH_NOT_HERA_HID',
                'TEN_MINUTE_INTERVAL_IS_AIRBORNE_VIDEO_HELD_NOT_TEN_MINUTE_MANUAL_INPUT',
                'FAULT_CASES_MUST_REMAIN_INCOMPLETE_AND_REQUIRE_COLD_ORIGINAL_REPLAY'],
            'blockingCodeWorkBeforeRuntime': ['ONE_21_ROLE_FUNDING_CONTEXT_AND_DECODER_CONTRACT',
                'REAL_CONTEXT512_AND_CONTROL16K_ROUNDTRIP_BOUND',
                'ROLE_BOUND_600_OR1200_INTENT_ROUNDTRIP',
                'INPLACE_OLD_ROOT_SEAL_AND_CLOSED_WRITER_FENCE',
                'ONE_GLOBAL_DIAGNOSTIC_UNION_OBSERVED_WITHOUT_REFUNDS',
                'EXPLICIT_REPAIR_RESIDUAL_LEDGER_QUALIFICATION_NO_OWNER_RESET',
                'ONE_LOCKED_APK_HOST_PROFILE_AND_NEW_COLD_GENESIS',
                'ALL21_GATE_RESULTS_AND_RAW_SAF_RECIPIENT_JOIN'],
            'oldEvidenceCreditBytes': 0, 'failedOwnerRefundBytes': 0,
            'historyProofCanAuthorizeNewActor': False}


def main():
    read = lambda p: (ROOT/p).read_bytes()
    audit = json.loads(read(AUDIT))
    integrated = json.loads(read(RUNTIME/'assets/integrated-release.json'))
    release = json.loads(read(RUNTIME/'assets/release-plan-h13.json'))
    funded = literal_return(read(STAGE/'funding_scope.py'), 'funded_roles')
    result = propose(audit, integrated, release, funded)
    result['sourceReferences'] = [{'path': p.as_posix(), 'sha256': hashlib.sha256(read(p)).hexdigest()}
                                  for p in SOURCE_PATHS]
    result['currentReadOnlyObservation'] = {'diagnosticPhysicalBytes': physical(ROOT/'evidence/betasim-g3-life'),
        'diskFreeBytes': shutil.disk_usage(ROOT).free, 'notSameCutAsSavedAudit': True,
        'wholeInventoryExecuted': False, 'actorsStarted': False}
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
