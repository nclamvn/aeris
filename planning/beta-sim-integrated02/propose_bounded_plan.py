"""A complete G0–G4 corpus option with the existing 3-MiB Guardian ceiling."""
import json
from pathlib import Path
import sys

AREA=Path(__file__).resolve().parent
REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/beta-clean-01/a9'))
from build import initialize,BASE_PATH,BUNDLE
from polygon_capsule import load,sha,use_selected

ORDER=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance',
       'polygon','corridor','archive-auto-first','link-loss','ap-reboot','ap-observation',
       'archive-auto-second','native-restart','archive-auto-third','integrated')


def main():
    original=json.loads((AREA/'budget-whole.json').read_bytes())
    base=initialize()
    _,sources,_,_=load(BUNDLE,sha(BUNDLE.read_bytes()),BASE_PATH,base)
    with use_selected(BUNDLE,sources):
        from aeris_runtime.integrated_release import config,roles
        from aeris_runtime.storage_profile import profile_contract
        from aeris_runtime.resource_model import campaign_producer_obligation
        rows=roles()
        profile=profile_contract()
        active=0
        plan=[]
        for index,role in enumerate(ORDER):
            item=dict(rows[role])
            if item['driver']=='maintenance':
                archive=active
                active=0
            else:
                archive=0
                active+=item['newGenerations']
            assert active+2<=8
            plan.append({'index':index,'role':role,'proposedSlot':f'beta-sim-integrated02-step-{index+1:02d}',
                         'driver':item['driver'],'seconds':item['seconds'],'generations':item['newGenerations'],
                         'archiveSelectedCount':archive,'activeAfter':active,'activeWithRepairReserve':active+2})
        declared=config()
    assert len(plan)==15 and len({row['role']for row in plan})==15
    assert set(row['driver']for row in plan)==set(row['driver']for row in rows.values())
    # The source contract requires real native and nominal/fault proofs before
    # the final integrated flight. Keep those prerequisites in this proposal.
    assert all(ORDER.index(name)<ORDER.index('integrated') for name in
               ('native-gate','polygon','corridor','link-loss','ap-reboot','native-restart'))
    guardian=sum(profile['guardianRoleAllocatedBytes'][r]for r in ORDER)+profile['guardianActivePeakBytes']
    old=original['ownerChecks']
    same_holds=old['guardianGrossNeedBytes']-old['guardianGeneralNeedBytes']
    need=max(0,guardian-same_holds)
    assert need<=old['guardianGeneralRemainingBytes']
    removed=set(rows)-set(ORDER)
    assert removed=={'polygon-1','polygon-2','polygon-3','corridor-1','corridor-2','corridor-3'}
    # Source formula uses one 64-KiB closed ledger per role, one 64-KiB
    # active version, two 4+4-KiB escrow commits per role, and 20-KiB authority.
    saved=len(removed)*(65536+2*(4096+4096)+20480)
    revised_metadata=original['metadata']['projectedBytes']-saved
    result={'status':'PROPOSAL_REQUIRES_SOURCE_ADAPTER_AND_ADMISSION_VERIFICATION','roles':plan,
       'coverage':{'twoSDKColdBoots':True,'nativeJourneyAndPersistence':True,'polygonAndCorridor':True,
                   'sameSessionVideoPayload':True,'linkLossAndAPReboot':True,'nativeRestart':True,
                   'finalIntegratedAirborneMinimumSeconds':600,'SAFAndReceiver':True},
       'existingRuntimeImplementsThisPlan':False,'oldAttemptsReusableAsPass':False,
       'removedRepeatedNominalRoles':sorted(removed),'guardianGrossNeedBytes':guardian,
       'guardianGeneralNeedBytes':need,'guardianGeneralRemainingBytes':old['guardianGeneralRemainingBytes'],
       'guardianGeneralMarginBytes':old['guardianGeneralRemainingBytes']-need,
       'estimatedReducedFutureMetadataBytes':saved,'estimatedMetadataProjectedBytes':revised_metadata,
       'metadataCapBytes':original['metadata']['capBytes'],
       'artifactWholeCapNeededBytes':original['artifact']['projectedBytes'],
       'artifactCurrentCapBytes':original['artifact']['capBytes'],
       'oneWholeArtifactIncreaseBytes':original['artifact']['shortfallBytes'],
       'newDiagnosticTotalBytes':original['metadata']['newDiagnosticBytes'],
       'maximumVersions':3,'automaticRetry':False,'guardChanges':False,'runtimeSlotsIssued':False}
    (AREA/'bounded-plan-proposal.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps({k:result[k]for k in ('guardianGeneralNeedBytes','guardianGeneralRemainingBytes',
         'guardianGeneralMarginBytes','estimatedMetadataProjectedBytes','oneWholeArtifactIncreaseBytes')}))


if __name__=='__main__':
    main()
