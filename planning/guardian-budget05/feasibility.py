"""Read-only host funds under six real locks; an unsealed source is NOT a permit."""
import os,json,sys,hashlib,importlib.util
from pathlib import Path
from selected import AREA,REPO,HERE,BASE_PATH,PIN,selection
from contextlib import ExitStack
with selection(),ExitStack()as stack:
 from aeris_runtime.handoff_registry import _asset,REGISTRY_CHARGE
 from aeris_runtime.fence_component import SupervisorFence,observe_lock
 from aeris_runtime.failed_owner import predecessor,handoff_owner,proof
 from aeris_runtime.polygon_admission import ESCROW_SHA
 from aeris_runtime.startup_budget import assess
 from aeris_runtime.metadata_budget import OWNERS,CAP,CLOSING_OWNERS,LIMITS
 from aeris_runtime.storage_profile import profile_contract,AUDIT_PERMITS,AUDIT_WINDOW,CONSOLE_WINDOW,MEMBER_LOGICAL_CAP
 from aeris_runtime.monitor import host_power
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 assets,_=_asset();locks=[Path(v['path'])for v in assets['locks']]+[REPO/'evidence/betarc01/m5401/metadata-budget/metadata-ledger.lock',REPO/'evidence/betarc01/release-runtime-beta-sim-integrated02-r2/lock']
 identities=[observe_lock(p)for p in locks];assert identities[:4]==assets['locks']and len({(v['dev'],v['ino'])for v in identities})==6
 fence=SupervisorFence.acquire(*locks,expected=identities);stack.callback(fence.close)
 sponsor=(REPO/'evidence/betarc01/m4901/metadata-budget/metadata-ledger.json').read_bytes()
 base=json.loads((BASE_PATH/'candidate.json').read_bytes())
 ledger,head,pids=predecessor(BASE_PATH,base,(sponsor,ESCROW_SHA,[]));owner,lineage=handoff_owner(ledger,head,REGISTRY_CHARGE)
 assert lineage['quarantineCount']==14 and lineage['quarantineBytes']==2285824 and lineage['refundBytes']==0
 profile=profile_contract();value=assess('fresh-install',remaining=owner['remaining'],normal_holds=owner['normalReserve'],cleanup_holds=owner['normalCleanupReserve'])
 assert value['capacityAdmitted']and value['guardianNetGeneralRequiredBytes']==1556480 and value['guardianNetMarginBytes']==44800,value['blockers']
 # All-purpose remaining balances and reservations are not enlarged or reset.
 assert AUDIT_PERMITS==64 and AUDIT_WINDOW==98304 and CONSOLE_WINDOW==528384 and MEMBER_LOGICAL_CAP['console.txt']==512000
 assert CAP==101*2**20 and OWNERS['guardian']==3*2**20 and LIMITS['guardianRows']==4200
 normalTotal=sum(profile['guardianRoleAllocatedBytes'].values())
 # Retain conservative cross-purpose funding bounds, not compression predictions.
 purpose={
  'child_output':{'futureGuardianNormalUpper':normalTotal,'activeConsoleHold':CONSOLE_WINDOW,'existingAPBackendPeak':2*(2*500*1024+16384)},
  'monitor':{'futureGuardianNormalUpper':normalTotal,'activeGuardianAuditHold':AUDIT_WINDOW,'existingMonitorPeak':128*1024+2**20+16384},
  'lifecycle':{'futureGuardianNormalUpper':normalTotal,'activeTerminalStageHold':132*1024,'existingNormalAndMediaClock':416*1024+768*1024}}
 for k,row in purpose.items():
  need=sum(row.values());available=owner['remaining'][k]+owner['normalReserve'].get(k,0)+owner['normalCleanupReserve'].get(k,0)
  row.update(grossRequiredBytes=need,availableSameOwnerBytes=available,capBytes=OWNERS[k],fits=need<=available and need<=OWNERS[k]);assert row['fits'],row
 wrappers=sum((HERE/n).stat().st_blocks*512 for n in ('launcher.py','polygon_capsule.py'))
 artifactCurrent=allocated_artifact_union(BASE_PATH.parent)+sum(r['artifactBytes']for r in retained_campaigns())+(HERE/'polygon-capsule.zip').stat().st_blocks*512+wrappers+5*2**20
 assert artifactCurrent==42356736
 source={str(p.relative_to(AREA)):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in sorted((AREA/'source').glob('*.py'))}
 result={'status':'GUARDIAN_SOURCE_FEASIBILITY_PASSED_EXECUTION_NOT_ADMITTED','selectedInputCandidateSHA256':PIN,'sourceIsUnsealed':True,'locksHeld':6,'sourceOverlay':source,'feasibility':value,'purposeBounds':purpose,'lineage':lineage,'artifact':{'retainedAndCurrentPlusReserveBytes':artifactCurrent,'capBytes':42356736,'remainingForNewCandidateBytes':0,'minimumNewFileBlockBytes':4096,'newCandidateWouldFit':False},'runtimeBlockers':['NEW_SOURCE_NOT_IN_SEALED_CANDIDATE','NO_ARTIFACT_HEADROOM_WITH_REQUIRED_5MIB_RESERVE'],'power':host_power(),'authorityIssued':False,'slotCreated':False,'actorStarted':False,'AndroidSITL':'NOT_CHECKED','runtimeQualification':'NOT_CHECKED','normalWorkloadCoverage':'Finite capacity and producer integrity, not all maximum-volume combinations across all future AP/SDK logs','capsRaised':False,'failedLeaseRefundBytes':0}
 (AREA/'admission-source.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print(json.dumps({'status':result['status'],'guardianRegularRequiredBytes':value['guardianNetGeneralRequiredBytes'],'guardianRegularAvailableBytes':owner['remaining']['guardian'],'guardianMarginBytes':value['guardianNetMarginBytes'],'otherPurposeBoundsFit':all(r['fits']for r in purpose.values()),'newArtifactHeadroomBytes':0,'executionAdmitted':False}))
