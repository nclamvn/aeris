"""One whole-milestone forecast, keeping original domain ceilings and old attempts."""
import json
from pathlib import Path
import shutil
import sys

AREA = Path(__file__).resolve().parent
REPO = AREA.parents[1]
sys.path.insert(0, str(REPO / 'planning/beta-clean-01/a9'))
from build import BASE_PATH, BUNDLE, initialize
from polygon_capsule import load, sha, use_selected


def main():
    base = initialize()
    pin = sha(BUNDLE.read_bytes())
    _, sources, raw_policy, capsule = load(BUNDLE, pin, BASE_PATH, base)
    with use_selected(BUNDLE, sources):
        from aeris_runtime.candidate import allocated_artifact_union
        from aeris_runtime.launch_namespace import retained_campaigns
        from aeris_runtime.integrated_release import config, roles
        from aeris_runtime.policy import case_budget
        from aeris_runtime.metadata_budget import OWNERS
        from aeris_runtime.storage_profile import profile_contract
        from aeris_runtime.resource_model import campaign_producer_obligation
        from aeris_runtime.polygon_admission import cold_owner, ESCROW_SHA
        from aeris_runtime.handoff_registry import REGISTRY_CHARGE

        retained = retained_campaigns()
        retained.append({'name': 'a9', 'artifactBytes': capsule + sum(
            (REPO / 'planning/beta-clean-01/a9' / n).stat().st_blocks * 512
            for n in ('launcher.py', 'polygon_capsule.py')), 'spentAttempts': 1,
            'diagnosticActualBytes': 16384})
        original = allocated_artifact_union(BASE_PATH.parent)
        current = original + sum(row['artifactBytes'] for row in retained)
        cap = 40 * 2**20 + 84 * 1024
        reserve = 5 * 2**20
        # One initial build and two bounded repair versions. None is an automatic retry.
        versions = 3
        package_each = 52 * 1024
        diagnostic_each = 148 * 1024
        minimum_new_package = 4096
        artifact_projected = current + reserve + versions * package_each
        spec = config()
        declared = roles()
        short, long = case_budget(maximum_seconds=180), case_budget(maximum_seconds=760)
        lanes = ('APRaw', 'clockJournalQuota', 'hostMainJournalQuota', 'transport')
        short_bytes = sum(short['categories'][n] for n in lanes)
        long_bytes = sum(long['categories'][n] for n in lanes)
        fixed = short['floorBytes'] + short['reserveBytes'] + short['taskHardPeakBytes'] - short_bytes + (6144 + 32 - 512) * 2**20
        disk_required = fixed + (20 + 2) * short_bytes + long_bytes
        old = (REPO / 'evidence/betarc01/m4901/metadata-budget/metadata-ledger.json').read_bytes()
        owner, _ = cold_owner(old, ESCROW_SHA, REGISTRY_CHARGE)
        profile = profile_contract()
        guardian_total = sum(profile['guardianRoleAllocatedBytes'].values()) + profile['guardianActivePeakBytes']
        guardian_held = owner['normalReserve'].get('guardian', 0) + owner['normalCleanupReserve'].get('guardian', 0)
        guardian_general = max(0, guardian_total - guardian_held)
        campaign = campaign_producer_obligation(remaining_roles=len(declared))
        trace = json.loads((AREA / 'runtime-trace.json').read_bytes())
        cold = trace['coldProjection']
        metadata_projected = cold['projectedBytes'] + versions * diagnostic_each
        blockers = []
        if artifact_projected > cap:
            blockers.append('WHOLE_MILESTONE_ARTIFACT')
        if metadata_projected > 101 * 2**20:
            blockers.append('WHOLE_MILESTONE_METADATA')
        if shutil.disk_usage(REPO).free < disk_required:
            blockers.append('WHOLE_MILESTONE_DISK')
        if guardian_general > owner['remaining']['guardian']:
            blockers.append('WHOLE_MILESTONE_GUARDIAN')
        if campaign['requiredCampaignBytes'] > owner['remaining']['campaign']:
            blockers.append('WHOLE_MILESTONE_CAMPAIGN')
        result = {'format': 'aeris-betasim-g0-g4-whole-budget', 'baseCandidateSHA256': pin,
          'actorAdmission': False, 'status': 'BLOCKED' if blockers else 'FORECAST_FITS_PENDING_RUNTIME_GATES',
          'blockers': blockers, 'maximumVersions': versions, 'maximumRepairRounds': 2,
          'artifact': {'capBytes': cap, 'oldActualBytes': current, 'reserveBytes': reserve,
            'availableNewBytes': cap-current-reserve, 'perVersionMaximumBytes': package_each,
            'maximumNewVersionBytes': versions * package_each, 'projectedBytes': artifact_projected,
            'shortfallBytes': max(0, artifact_projected-cap),
            'minimumOneBlockSuccessorFits': current+reserve+minimum_new_package <= cap,
            'retained': retained, 'basePoolsActualBytes': original},
          'metadata': {'capBytes': 101 * 2**20, 'coldProjectedBytes': cold['projectedBytes'],
            'newDiagnosticBytes': versions * diagnostic_each, 'projectedBytes': metadata_projected,
            'shortfallBytes': max(0, metadata_projected-101*2**20),
            'basis': 'SAME_COLD_CUT_PLUS_THREE_FINITE_DIAGNOSTIC_ENVELOPES',
            'newSourceAndLifecycleControlMustBeMeasuredBeforeSeal': True},
          'ownerChecks': {'guardianGrossNeedBytes': guardian_total, 'guardianGeneralNeedBytes': guardian_general,
            'guardianGeneralRemainingBytes': owner['remaining']['guardian'],
            'campaignNeedBytes': campaign['requiredCampaignBytes'], 'campaignRemainingBytes': owner['remaining']['campaign']},
          'disk': {'requiredWholeBytes': disk_required, 'freeBytes': shutil.disk_usage(REPO).free,
            'shortLaneBytes': short_bytes, 'integratedLaneBytes': long_bytes, 'floorBytes': 10*2**30},
          'guards': spec['guards'], 'roles': [{'index': i, 'role': n, **r} for i,(n,r) in enumerate(declared.items())],
          'signedProduction': False, 'oldEvidenceCreditBytes': 0}
    (AREA / 'budget-whole.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({k:result[k] for k in ('status','blockers','artifact','metadata','ownerChecks','disk')}, indent=2))


if __name__ == '__main__':
    main()
