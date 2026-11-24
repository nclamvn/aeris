"""Additional, single-slot admission for the isolated fresh Android profile."""
import hashlib
import json

MIB = 2 ** 20
SECONDS = 180
FRESH_ARTIFACT_CAP = 40 * MIB
FRESH_METADATA_CAP = 101 * MIB
REFERENCE_ARTIFACT_CAP = 20 * MIB
DATA_PARTITION_BYTES = 6144 * MIB
CACHE_PARTITION_BYTES = 32 * MIB

def selected_fresh_case(owner):
    """Join the held packaged plan to the runtime role and its exact case path."""
    from aeris_runtime import release_plan_h13 as release_plan
    from aeris_runtime.paths import PACKAGE_ROOT, repository

    role_name = 'fresh-install'
    path = PACKAGE_ROOT / 'assets/release-plan-h13.json'
    raw = path.read_bytes()
    expected_sha = owner.manifest.get('sourceSHA256', {}).get(release_plan.ASSET)
    if path.is_symlink() or hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError('FRESH_ADMISSION_HELD_ROLE_PLAN')
    held = json.loads(raw)['roles'][role_name]
    selected = release_plan.role(role_name)
    if (selected != held or selected['stepId'] != 'install' or selected['kind'] != 'forensic'
            or selected['driver'] != 'forensic' or selected['seconds'] != SECONDS):
        raise ValueError('FRESH_ADMISSION_SELECTED_ROLE_PLAN')
    repo = repository()
    root = release_plan.case_root(role_name)
    if owner.repo != repo or root != repo / 'evidence/betarc01' / selected['slot']:
        raise ValueError('FRESH_ADMISSION_SELECTED_CASE_ROOT')
    return root


def assess_resources(short, artifact_bytes, power):
    """Keep the old growth guard and reserve first-boot disk conservatively."""
    categories = short['categories']
    if categories['newIsolatedAPKAndArchiveReserve'] not in (REFERENCE_ARTIFACT_CAP, FRESH_ARTIFACT_CAP) or categories['globalMetadata'] != FRESH_METADATA_CAP or categories['nativeAVDAllocatedGrowth'] != 512 * MIB or (short['floorBytes'] != 10240 * MIB) or (short['maximumSeconds'] != SECONDS):
        raise ValueError('FRESH_ADMISSION_ORIGINAL_GUARDS')
    extra = DATA_PARTITION_BYTES + CACHE_PARTITION_BYTES - categories['nativeAVDAllocatedGrowth']
    artifact_extra = FRESH_ARTIFACT_CAP - categories['newIsolatedAPKAndArchiveReserve']
    required = short['requiredFreeBytes'] + extra + artifact_extra
    free = short['actualFreeBytes']
    blockers = []
    if short['admitted'] is not True or free < required:
        blockers.append('FRESH_AVD_DISK_BELOW_BOOTSTRAP_REQUIREMENT')
    if artifact_bytes > FRESH_ARTIFACT_CAP:
        blockers.append('FRESH_ARTIFACT_POOL_OVER_40_MIB')
    if not power['AC'] and power['batteryPercent'] < 30:
        blockers.append('POWER_BELOW_ENTRY_REQUIREMENT')
    return {'actualFreeBytes': free, 'freshRequiredFreeBytes': required, 'freshDiskDeficitBytes': max(0, required - free), 'freshBootReserveBeyondExistingBytes': extra, 'sharedArtifactBytes': artifact_bytes, 'freshArtifactCapBytes': FRESH_ARTIFACT_CAP, 'freshArtifactHeadroomBytes': FRESH_ARTIFACT_CAP - artifact_bytes, 'blockers': blockers}
