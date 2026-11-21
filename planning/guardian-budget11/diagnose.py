"""Budget feasibility and counterexamples. No owner credits or actor permits."""
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
import hashlib,importlib.util,json,os,sys
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/capture10'))
from sealed_selection import selection,BASE_PATH,PIN,HERE
sha=lambda raw:hashlib.sha256(raw).hexdigest()
with selection()as(base,source),ExitStack()as stack:
 from aeris_runtime.failed_owner import fence_contract,handoff_owner,proof
 from aeris_runtime.admission_supervisor import read_predecessor
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.handoff_registry import REGISTRY_CHARGE
 from aeris_runtime import startup_budget as startup,polygon_admission as permissions
 from aeris_runtime.storage_profile import profile_contract,PHASES_KIB,GUARDIAN_NORMAL_KIB
 contract=fence_contract();f=SupervisorFence.acquire(*(r['path']for r in contract['locks']),expected=contract['locks']);stack.callback(f.close)
 raw,head,pids=read_predecessor(BASE_PATH,base);funding,lineage=handoff_owner(raw,head,REGISTRY_CHARGE)
 protected=funding['normalReserve']['guardian']+funding['normalCleanupReserve']['guardian'];remaining=funding['remaining']['guardian']
 # Explicit mock of the permission check ONLY: the pure assessor is exercised
 # with a retained source-owned vector. This cannot create a Selection/permit.
 stack.enter_context(patch.object(permissions,'require_role',lambda name:name))
 def assess(add=0,holds=True):
  vector=dict(funding['remaining']);vector['guardian']+=add
  return startup.assess('fresh-install',remaining=vector,normal_holds=funding['normalReserve']if holds else{},cleanup_holds=funding['normalCleanupReserve']if holds else{})
 before=assess();assert before['blockers']==['SOURCE_PROFILE_REMAINING_GUARDIAN_AND_ACTIVE_PEAK']
 gap=-before['guardianNetMarginBytes'];assert gap==20736
 # These additions are hypothetical boundary values, never budget mutations.
 under=assess(gap-1);edge=assess(gap);noholds=assess(holds=False)
 assert not under['admitted']and under['guardianNetMarginBytes']==-1
 assert edge['admitted']and edge['guardianNetMarginBytes']==0
 assert noholds['guardianNetMarginBytes']==-(gap+protected)
 normal=sum(GUARDIAN_NORMAL_KIB.values())*1024;profile=profile_contract()
 phases={name:{kind:n*1024 for kind,n in costs.items()}for name,costs in PHASES_KIB.items()}
 phaseRows=[{'phase':k,'claims':v,'peakBytes':sum(v.values())}for k,v in phases.items()]
 exactQueries={k:dict(v)for k,v in phases.items()}
 for name in('launch-query','live'):exactQueries[name]['query']=128+128+12288
 exactPeak=max(sum(v.values())for v in exactQueries.values());exactGap=normal+exactPeak-protected-remaining
 assert exactPeak==232*1024 and exactGap==16640
 # Even deleting ALL query claims (invalid as a proposal) leaves the primed
 # record phase as the bound. This falsifies a query-only cure.
 noQueries={k:{a:n for a,n in v.items()if a!='query'}for k,v in phases.items()}
 zeroQueryPeak=max(sum(v.values())for v in noQueries.values());zeroQueryGap=normal+zeroQueryPeak-protected-remaining
 assert zeroQueryPeak==228*1024 and zeroQueryGap==12544
 # Unsupported minimum-foreign-owner credits are invalid: append allocation
 # growth can be zero when the new encoded frame fits an existing block.
 from aeris_runtime.metadata_budget import _bound
 import tempfile
 with tempfile.TemporaryDirectory(prefix='.guardian11-',dir=AREA)as temp:
  path=Path(temp)/'pack';path.write_bytes(b'x'*128)
  assert _bound(path,128,True)==0
 assert raw==(REPO/proof()['ledgerPath']).read_bytes()
 checks=[{'case':'original_actual_owner_vector','pass':True,'guardianGapBytes':gap},
 {'case':'hypothetical_one_byte_short_still_refused','pass':True,'actualCreditGranted':False},
 {'case':'hypothetical_exact_boundary_capacity_only','pass':True,'actualCreditGranted':False,'actorAuthority':False},
 {'case':'protected_holds_not_counted_twice','pass':True,'protectedBytes':protected},
 {'case':'exact_query_claim_does_not_solve_whole_peak','pass':True,'remainingGapBytes':exactGap},
 {'case':'zero_query_counterexample_still_insufficient','pass':True,'proposalAllowed':False,'remainingGapBytes':zeroQueryGap},
 {'case':'foreign_owner_minimum_credit_not_proven','pass':True,'appendGrowthCanBeZero':True},
 {'case':'29_failed_leases_and_original_ledger_unchanged','pass':len(funding['inFlight'])==29 and lineage['quarantineBytes']==4079872 and lineage['refundBytes']==0}]
 value={'status':'DIAGNOSIS_VERIFIED_NO_SAFE_COMPLETE_OPTIMIZATION_PROVEN','userBudgetFix':'NOT_IMPLEMENTED_NO_UNSUPPORTED_CREDIT','candidateSHA256':PIN,'candidateRebuilt':False,'guardThresholdsChanged':False,'capsIncreased':False,'currentRemainingGuardianBytes':remaining,'protectedGuardianHoldsBytes':protected,'normalFifteenRoleUpperBoundBytes':normal,'activePeakBytes':profile['guardianActivePeakBytes'],'requiredNetBytes':before['guardianNetGeneralRequiredBytes'],'gapBytes':gap,'exactQueryOnlyPeakBytes':exactPeak,'exactQueryOnlyGapBytes':exactGap,'phaseCosts':phaseRows,'roleCostsBytes':profile['guardianRoleAllocatedBytes'],'mockCases':checks,'mockPermissionBoundary':'require_role patched for pure assessor only, no runtime authority object','sourceSHA256':before['sourceSHA256'],'ledgerSHA256':sha(raw),'locksHeld':6,'failedLeasesHeld':29,'failedLeaseBytesHeld':4079872,'failedLeaseRefundBytes':0,'caps':before['ownerCaps'],'normalCloseAndCleanupUnchanged':True,'remainingRoles':before['remainingRoleNames'],'fullPureAssessment':before,'invalidShortcutsRejected':['refund/quarantine old leases','credit compressed data not bounded by source','credit future foreign-owner writes without mandatory lower bound','remove query claim','shrink role workload cap to force admission','borrow protected closure funds'],'limitation':'This proves infeasibility of the current declared upper-bound contract, not that a future verified storage/runtime architecture cannot fit. No reliable date for beta can be inferred.'}
 assert all(r['pass']for r in checks)
 (AREA/'diagnosis.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
 print(json.dumps({k:value[k]for k in('status','gapBytes','exactQueryOnlyGapBytes','failedLeasesHeld','candidateRebuilt')}))
