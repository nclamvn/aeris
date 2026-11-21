"""One actual whole-objective capacity audit, never native or actor authority."""
from pathlib import Path
import argparse,hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
PREFIX=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon','corridor')

def need(ok,code):
 if not ok:raise ValueError('LIFECYCLE23_AUDIT_'+code)
def required_roles(goal):
 need(type(goal)is str and goal in('polygon','corridor','integrated'),'EXACT_OBJECTIVE')
 return PREFIX[:6 if goal=='polygon'else 7]if goal!='integrated'else tuple(__import__(__package__+'.funding_scope',fromlist=['funded_roles']).funded_roles())
def assess(goal='integrated'):
 from . import funding_scope as S
 from .entry import admission_assess
 from aeris_runtime.integrated_release import roles,config,metadata_root
 from aeris_runtime.metadata_campaign import Escrow
 from aeris_runtime.resource_model import campaign_producer_obligation
 from aeris_runtime.release_plan_h13 import FUNDED_EXECUTION_ROLES
 from aeris_runtime.metadata_budget import OWNERS,CAP
 from aeris_runtime.candidate import R1_RESERVE_SHA256,R2_RESERVE_SHA256,r1_artifact_policy
 required=required_roles(goal);declared=roles();order=tuple(declared)
 need(order[:7]==PREFIX and len(order)==21,'SOURCE_ORDER_WITH_ARCHIVE')
 scope=S.scope_profile();permission=S.permission_provenance();ref=permission['authorizationRef']
 need(hashlib.sha256((ROOT/ref['path']).read_bytes()).hexdigest()==ref['sha256'],'CURRENT_PERMISSION_ORIGINAL')
 need(permission['oldBytes']==1164*1024 and permission['additionalBytes']==444*1024 and permission['newBytes']==1608*1024,'EXACT_EXISTING_AMENDMENT')
 complete=0;root=metadata_root()
 if root.exists():
  candidate=os.environ.get('AERIS_CANDIDATE_SHA256','');state,_,_=Escrow(root,candidate,config()).read()
  need(state is not None and state['active']is None,'NO_ACTIVE_OR_FAILED_OWNER_RETRY')
  complete=Escrow(root,candidate,config()).verify_closed_versions(state)
 need(complete<len(order),'RELEASE_COMPLETE_NO_ACTOR_REENTRY')
 next_role=order[complete];q=admission_assess(next_role)
 campaign=q['sourceEnforcedStorageProfile']['campaignProducerObligation']
 expected=campaign_producer_obligation(remaining_roles=21-complete)
 need(campaign==expected and campaign['ownerCapBytes']==OWNERS['campaign'],'SAME_EXECUTABLE_CAMPAIGN_PROFILE')
 proof=scope['sourceControlBound'];diagnostic=q['diagnosticNextDispatchBudget'];blockers=[]
 if tuple(S.funded_roles())!=order or tuple(FUNDED_EXECUTION_ROLES)!=order:blockers.append('SOURCE_EXECUTION_SCOPE_NOT_EXACT_21')
 if any(r not in S.funded_roles()for r in required):blockers.append('OBJECTIVE_ROLE_NOT_FUNDED')
 if complete>=len(required):blockers.append('OBJECTIVE_ALREADY_COMPLETE_NO_NEW_ATTEMPT')
 if scope['rawCaptureHardBytes']!=131072 or scope['cohortRawHardBytes']!=131072 or scope['controlTypedProfileBytes']!=16384 or scope['terminalTypedProfileBytes']!=4096 or scope['futurePhysicalBytes']!=148*1024:blockers.append('SOURCE_ENFORCED_LAYOUT_LIMIT_MISMATCH')
 if proof['wholePhysicalMaximumBytes']!=148*1024 or proof['wholeControlMaximumBytes']>16384:blockers.append('WHOLE_CONTROL_BOUND_NOT_PROVED')
 for key in('metadataSourceInventoryAdmitted','artifactWholeAdmitted','diskWholeAdmitted'):
  if q.get(key)is not True:blockers.append(key)
 if diagnostic['admitted']is not True:blockers.append('DIAGNOSTIC_OR_SOURCE_CUT_REFUSED')
 artifact_policy=r1_artifact_policy()
 r2 = q.get('artifactReserveBoundToR2') is True
 expected_reserve=artifact_policy['minimumRemainingReserveBytes' if r2 or q['artifactReserveBoundToR1'] is True else 'initialReserveBytes']
 expected_decision = R2_RESERVE_SHA256 if r2 else R1_RESERVE_SHA256
 if q['metadataCapBytes']!=CAP or q['artifactCapBytes']!=artifact_policy['artifactCapBytes'] or q['artifactVersionReserveBytes']!=expected_reserve or q['artifactReserveDecisionSHA256']!=expected_decision:blockers.append('ORIGINAL_CAP_OR_RESERVE_MISMATCH')
 return {'format':'aeris-betasim25-whole-objective-admission','version':1,'goal':goal,'requiredRoles':list(required),
  'completedRoles':complete,'nextRole':next_role,'actualFundedRoles':list(S.funded_roles()),'wholeAdmitted':not blockers,'blockers':blockers,
  'metadata':{k:q.get(k)for k in('currentHostMetadataBytes','futureSharedMetadataBytes','wholeMetadataWithGateReserveBytes','metadataCapBytes','metadataInventoryFailure')},
  'campaignProducerObligation':campaign,'baselineFunding':'EXISTING_CAMPAIGN_OWNER_CLAIM_BEFORE_PUBLICATION_ACTIVATE_AFTER_FSYNC_JOIN',
  'diagnostic':{'currentBytes':diagnostic['currentAllocatedBytes'],'futureBytes':diagnostic['futurePhysicalBoundBytes'],'capBytes':diagnostic['hardEnvelopeBytes'],'sourceControlBound':proof,'rawSemantics':'BOTH_COHORT_AND_ROLE128K_QUOTA_EXHAUSTION_INCOMPLETE_STOP'},
  'artifact':{k:q.get(k,False)for k in('artifactCurrentBytes','artifactCapBytes','artifactVersionReserveBytes','artifactReserveDecisionSHA256','artifactReserveBoundToR1','artifactReserveBoundToR2')},
  'disk':{k:q[k]for k in('actualFreeBytes','requiredWholeFreeBytes','diskWholeAdmitted')},
  'permission':permission,'normalWorkloadQualified':q['sourceEnforcedStorageProfile']['normalWorkloadQualified'],
  'qualificationScope':'FUNDED_SOURCE_PROFILE_ATTEMPT_NOT_SDK_NATIVE_OR_MISSION_ACCEPTANCE',
  'perStepAuthority':'ORIGINAL_CANDIDATE_GENESIS_COLD_PAIR_G1_ARCHIVE_AND_SAFETY_GATES_REQUIRED_AT_DISPATCH',
  'actorsStarted':False,'candidateCreated':False,'profileCreated':False,'authorityGranted':False,'oldEvidenceCreditBytes':0,'failedOwnerRefundBytes':0}

class WholeCampaignRefused(ValueError):
 def __init__(self,report):
  self.report=report;super().__init__('WHOLE_CAMPAIGN_NOT_ADMITTED:'+','.join(report['blockers']))
def require_whole(goal='integrated'):
 report=assess(goal)
 if not report['wholeAdmitted']:raise WholeCampaignRefused(report)
 return report
def main():
 parser=argparse.ArgumentParser(allow_abbrev=False);parser.add_argument('--goal',choices=('polygon','corridor','integrated'),default='integrated');args=parser.parse_args()
 sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)];os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
 report=assess(args.goal);print(json.dumps(report,sort_keys=True));return 0 if report['wholeAdmitted']else 2
if __name__=='__main__':
 if not __package__:sys.path.insert(0,str(ROOT));__package__='planning.betasimrc02.runtime-betasim25-repair02'
 raise SystemExit(main())
