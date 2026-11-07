"""Read-only whole-milestone admission: never starts Android/AP or creates slots."""
from pathlib import Path
import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT/'planning/betaandroid01/runtime/source/aeris_runtime'
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
sys.path[:0] = [str(STAGE.parent),str(ROOT)]
from aeris_runtime.candidate import allocated_artifact_union, CAP
from aeris_runtime.pipeline_contract import artifact_cap_contract, require_closed_contract
from aeris_runtime.metadata_budget import observer_envelope
from planning.betasimrc01.control import forecast


def main():
    plan = json.loads(Path(__file__).with_name('campaign.json').read_bytes())
    policy = json.loads((STAGE/'assets/resource-policy.json').read_bytes())
    package = ROOT/'evidence/nativejournal17/candidates'
    actual = allocated_artifact_union(package)
    free = shutil.disk_usage(ROOT).free
    result = forecast(plan,policy,artifact_current=actual,free_bytes=free)
    result['artifactContract'] = artifact_cap_contract()
    result['sourceContract'] = require_closed_contract()
    result['powerOriginal'] = subprocess.check_output(['pmset','-g','batt'],text=True)
    result['sourceGuardCapBytes'] = CAP
    result['scope'] = 'READ_ONLY_G0_ARCHITECTURE_AND_RESOURCE_AUDIT_NOT_RUNTIME_ACCEPTANCE'
    # Positive checks on current code, not an invented list of future passes.
    roles = json.loads((STAGE/'assets/release-plan-h13.json').read_bytes())['roles']
    result['existingColdSlots'] = {k:roles[k]['slot'] for k in ('fresh-install','sdk-first','sdk-second','native-gate')}
    anchor = json.loads((STAGE/'assets/fresh-g1-anchor.json').read_bytes())
    result['currentGenesisBinding'] = dict(candidateSHA256=anchor['candidateSHA256'],
                                         store=anchor['store'], staticHistoricalInput=True)
    source = (STAGE/'fresh_qualification.py').read_text()
    result['releaseDerivedGenesisWiredIntoRuntime'] = 'planning.betasimrc01.genesis' in source
    expected_corpus = {'polygon-1','polygon-2','polygon-3','corridor-1','corridor-2','corridor-3'}
    result['corpusMissingLaunchRoles'] = sorted(expected_corpus-set(roles))
    ast_tree = ast.parse((STAGE/'metadata_budget.py').read_text())
    limits = next(ast.literal_eval(n.value) for n in ast_tree.body
                  if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='LIMITS' for t in n.targets))
    envelope = observer_envelope()['totalFutureBytes']
    result['metadataArchitecture'] = dict(
        currentPerOwnerFutureBytes=envelope,
        worstRetainedSeparateOwnerEnvelopesBytes=envelope*len(plan['steps']),
        globalCapBytes=plan['metadataCapBytes'],existingCasesPerOwner=limits['cases'],
        nominalOperations=len(plan['steps']),
        wholeMilestoneReservationImplemented=False,
        decision='SHARED_100_MIB_CAMPAIGN_ENVELOPE_REQUIRED_DO_NOT_INCREASE_CAP',
        note='Cap sum is not measured usage. Current fresh-owner-per-slot route cannot guarantee this full sequence.')
    blockers = []
    if not result['diskWholeMilestoneFits']: blockers.append('WHOLE_RETAINED_DISK_RESERVATION')
    if not result['artifactWholeMilestoneFits']: blockers.append('WHOLE_ARTIFACT_RESERVATION')
    if not result['releaseDerivedGenesisWiredIntoRuntime']: blockers.append('RUNTIME_GENESIS_STILL_HISTORICAL')
    if result['corpusMissingLaunchRoles']: blockers.append('FULL_CORPUS_NOT_BOUND_TO_SOURCE_HELD_LAUNCH_ROLES')
    blockers.append('SHARED_CAMPAIGN_METADATA_ENVELOPE_NOT_IMPLEMENTED')
    result.update(status='BLOCKED_G0_NOT_BETA_READY',blockers=blockers,
                  oldCandidatesEdited=False,ENDUREEdited=False,AndroidStarted=False,SITLStarted=False,
                  gates={g:'BLOCKED_G0' if g=='G0' else 'NOT_CHECKED_THIS_RELEASE'
                         for g in ('G0','G1','G2','G3','G4')})
    print(json.dumps(result,indent=2))


if __name__ == '__main__': main()
