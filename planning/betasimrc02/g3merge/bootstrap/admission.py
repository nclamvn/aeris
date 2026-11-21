"""Additional, single-slot admission for the isolated fresh Android profile."""

MIB = 2**20
SLOT = "m2801"
SECONDS = 180
FRESH_ARTIFACT_CAP = 40 * MIB
FRESH_METADATA_CAP = 100 * MIB
REFERENCE_ARTIFACT_CAP = 20 * MIB
DATA_PARTITION_BYTES = 6144 * MIB
CACHE_PARTITION_BYTES = 32 * MIB


def assess_resources(short, artifact_bytes, power):
    """Keep the old growth guard and reserve first-boot disk conservatively."""
    categories = short["categories"]
    if (categories["newIsolatedAPKAndArchiveReserve"] not in (REFERENCE_ARTIFACT_CAP, FRESH_ARTIFACT_CAP)
            or categories["globalMetadata"] != FRESH_METADATA_CAP
            or categories["nativeAVDAllocatedGrowth"] != 512 * MIB
            or short["floorBytes"] != 10240 * MIB
            or short["maximumSeconds"] != SECONDS):
        raise ValueError("FRESH_ADMISSION_ORIGINAL_GUARDS")
    # The existing case includes 512 MiB of AVD growth. Account for the rest
    # of the configured data/cache capacity without crediting sparse files.
    extra = DATA_PARTITION_BYTES + CACHE_PARTITION_BYTES - categories["nativeAVDAllocatedGrowth"]
    artifact_extra = FRESH_ARTIFACT_CAP - categories["newIsolatedAPKAndArchiveReserve"]
    required = short["requiredFreeBytes"] + extra + artifact_extra
    free = short["actualFreeBytes"]
    blockers = []
    if short["admitted"] is not True or free < required:
        blockers.append("FRESH_AVD_DISK_BELOW_BOOTSTRAP_REQUIREMENT")
    if artifact_bytes > FRESH_ARTIFACT_CAP:
        blockers.append("FRESH_ARTIFACT_POOL_OVER_40_MIB")
    if not power["AC"] and power["batteryPercent"] < 30:
        blockers.append("POWER_BELOW_ENTRY_REQUIREMENT")
    return {
        "actualFreeBytes": free,
        "freshRequiredFreeBytes": required,
        "freshDiskDeficitBytes": max(0, required - free),
        "freshBootReserveBeyondExistingBytes": extra,
        "sharedArtifactBytes": artifact_bytes,
        "freshArtifactCapBytes": FRESH_ARTIFACT_CAP,
        "freshArtifactHeadroomBytes": FRESH_ARTIFACT_CAP - artifact_bytes,
        "blockers": blockers,
    }
