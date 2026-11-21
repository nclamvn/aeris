"""Read R1's original state for the R2 capacity and handoff review."""

import hashlib
import importlib
import json
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[3]
REPAIR01 = ROOT / 'planning/betasim25/repair01'
ARTIFACT_CAP = 40 * 2**20
RETAINED_RESERVE = 5 * 2**20


def screen():
    receipt = json.loads((REPAIR01 / 'r1-packaged.json').read_bytes())
    candidate = Path(receipt['path'])
    sys.path[:0] = [str(candidate / 'source'), str(ROOT)]
    os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
    from aeris_runtime.candidate import allocated_artifact_union, load
    from aeris_runtime.handoff_registry import REGISTRY_CHARGE
    from aeris_runtime.resource_model import campaign_producer_obligation
    from aeris_runtime.startup_budget import assess

    load(candidate, receipt['sha256'])
    current = allocated_artifact_union(candidate.parent)
    profile = importlib.import_module('planning.betasimrc02.runtime-betasim25-repair01.lifecycle')
    current_diagnostic = profile.physical(profile.ENVELOPE_ROOT)
    predecessor = json.loads((REPAIR01 / 'r1-readonly-verification.json').read_bytes())
    raw_ledger = (ROOT / 'evidence/betarc01/m4801/metadata-budget/metadata-ledger.json').read_bytes()
    if hashlib.sha256(raw_ledger).hexdigest() != predecessor['ledgerSHA256']:
        raise ValueError('The retained R1 ledger does not match its verified original')
    ledger = json.loads(raw_ledger)
    if ledger['phase'] != 'FAILURE_DRAIN' or ledger['closed']:
        raise ValueError('The R1 predecessor is not in the verified failure state')
    campaign_balance = ledger['remaining']['campaign']
    campaign_required = campaign_producer_obligation()['requiredCampaignBytes']
    existing_profile = assess(
        'fresh-install',
        remaining={**ledger['remaining'], 'campaign': campaign_balance - REGISTRY_CHARGE},
        normal_holds=ledger['normalReserve'],
        cleanup_holds=ledger['normalCleanupReserve'],
    )

    available = ARTIFACT_CAP - RETAINED_RESERVE - current
    diagnostic_next = 148 * 1024
    return {
        'format': 'aeris-betasim25-successor-predecessor-capacity-screen',
        'scope': 'ORIGINAL_R1_STATE_WITH_EXISTING_R2_PRODUCER_OBLIGATION',
        'R1CandidateSHA256': receipt['sha256'],
        'artifactCapBytes': ARTIFACT_CAP,
        'artifactCurrentBytes': current,
        'artifactMinimumReserveBytes': RETAINED_RESERVE,
        'availableAdditionalArtifactBytes': available,
        'diagnosticCurrentBytes': current_diagnostic,
        'diagnosticThirdCohortBytes': diagnostic_next,
        'diagnosticCapBytes': profile.LIMIT,
        'diagnosticMarginBytes': profile.LIMIT - current_diagnostic - diagnostic_next,
        'campaignBalanceBytes': campaign_balance,
        'existingRegistryPrechargeBytes': REGISTRY_CHARGE,
        'campaignAfterRegistryBytes': campaign_balance - REGISTRY_CHARGE,
        'campaignRequiredBeforeBaselineBytes': campaign_required,
        'campaignDeficitBeforeBaselineBytes': max(0, campaign_required + REGISTRY_CHARGE - campaign_balance),
        'existingProfileCapacityAdmitted': existing_profile['capacityAdmitted'],
        'existingProfileBlockers': existing_profile['blockers'],
        'R1InFlightLeaseBytes': sum(sum(row.values()) for row in ledger['inFlight'].values()),
        'predecessorRefundBytes': 0,
        'actorAuthorityGranted': False,
    }


if __name__ == '__main__':
    print(json.dumps(screen(), indent=2, sort_keys=True))
