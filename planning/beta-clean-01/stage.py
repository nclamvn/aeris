"""Budget the exact C0 delivery prefix through the first polygon."""

from copy import deepcopy
import importlib

from identity import need

R2 = 'planning.betasimrc02.runtime-betasim25-repair02'


def selected_roles(parent, declared):
    auditor = importlib.import_module(R2 + '.campaign_admission')
    prefix = auditor.required_roles('polygon')
    need(tuple(declared)[:len(prefix)] == prefix and set(declared) == set(parent['roleSlots']),
         'STAGE_EXACT_SOURCE_PREFIX')
    return [{'role': name, 'slot': parent['roleSlots'][name], 'seconds': declared[name]['seconds']}
            for name in prefix]


def budget(*, roles, full, short, long, ledger, startup, guardian, census, diagnostics, artifact_delta):
    from aeris_runtime.handoff_registry import REGISTRY_CHARGE
    from aeris_runtime.integrated_release import config
    from aeris_runtime.metadata_campaign import future_plan
    from aeris_runtime.resource_model import campaign_producer_obligation, project_funding

    need(len(roles) == 6 and all(row['seconds'] == 180 for row in roles),
         'STAGE_EXACT_SIX_SHORT_ROLES')
    lanes = ('APRaw', 'clockJournalQuota', 'hostMainJournalQuota', 'transport')
    short_lane = sum(short['categories'][name] for name in lanes)
    long_lane = sum(long['categories'][name] for name in lanes)
    all_steps = config()['steps']
    short_count = sum(row['seconds'] == 180 for row in all_steps)
    need(len(all_steps) == 21 and short_count == 20, 'STAGE_WHOLE_SOURCE_PLAN')
    fixed = full['requiredWholeFreeBytes'] - (short_count + 2) * short_lane - long_lane
    disk_required = fixed + (len(roles) + 2) * short_lane

    guardian_stage = sum(startup['normalGuardianRoleAllocatedBytes'][row['role']] for row in roles)
    guardian_stage += max(guardian['phaseGeneralWindowsBytes'].values())
    campaign_stage = campaign_producer_obligation(remaining_roles=len(roles))['requiredCampaignBytes']

    # Reserve the same existing owner funds in the cold model. Charge failed
    # leases once and keep the failed phase so it cannot pass owner admission.
    owner = {key: deepcopy(ledger[key]) for key in (
        'remaining', 'normalReserve', 'normalCleanupReserve', 'inFlight',
        'closureRemaining', 'closingOwners', 'phase', 'failed')}
    owner['remaining']['campaign'] -= REGISTRY_CHARGE
    need(startup['perOwnerAvailableBytes'] == owner['remaining'], 'STAGE_OWNER_BALANCE_JOIN')
    quarantine = ledger['handoffLineage']['quarantine']
    need(not set(quarantine).intersection(owner['inFlight']), 'STAGE_QUARANTINE_DISTINCT')
    owner['inFlight'].update(deepcopy(quarantine))
    # Retain the full 21-role metadata precharge. The shorter disk/owner
    # forecast does not imply a discount for these control files.
    future = future_plan(config(), completed=0, snapshots=0, lock_present=False)
    files = future['ledgerVersionBytes'] + future['controlBytes']
    metadata = project_funding(census['currentMetadataBytes'], owner, files + REGISTRY_CHARGE + diagnostics)
    need('FAILED_OWNERSHIP_RETAINED' in metadata.blockers and not metadata.admitted,
         'STAGE_RETAIN_FAILED_OWNERSHIP')

    campaign_available = owner['remaining']['campaign']
    guardian_available = owner['remaining']['guardian']
    artifact = census['artifactIncludingReserveBytes'] + artifact_delta
    cap = config()['artifactCapBytes']
    return {
        'scope': 'C0_FIRST_POLYGON_PREACTOR',
        'roles': roles,
        'disk': {'requiredBytes': disk_required, 'freeBytes': full['actualFreeBytes'],
                 'marginBytes': full['actualFreeBytes'] - disk_required,
                 'wholeCampaignRequiredBytes': full['requiredWholeFreeBytes']},
        'guardian': {'requiredBytes': guardian_stage, 'availableBytes': guardian_available,
                     'marginBytes': guardian_available - guardian_stage,
                     'wholeCampaignDeficitBytes': guardian['sourceDeficitBytes']},
        'campaign': {'requiredBytes': campaign_stage, 'availableAfterRegistryBytes': campaign_available,
                     'registryPrechargeBytes': REGISTRY_CHARGE,
                     'marginBytes': campaign_available - campaign_stage},
        'metadata': metadata.as_dict(),
        'artifact': {'c0WithReserveBytes': census['artifactIncludingReserveBytes'], 'capBytes': cap,
                     'measuredPackageBytes': artifact_delta, 'minimumProjectedBytes': artifact,
                     'minimumDeficitBytes': max(0, artifact - cap)},
        'diagnosticAdditionalPrechargeBytes': diagnostics,
        'failedLeaseCreditBytes': 0,
        'authorityGranted': False,
    }
