"""Selected normal profile: finite roles, phase peaks, shared source hard pools.

Capacity permits an attempt; it never certifies a mission, compressed workload,
physical SDK close or a previous failure. Actual bytes/held funds remain in the
original Budget and Escrow. No owner cap is multiplied by sequential role count.
"""
import hashlib
from pathlib import Path

# Every metadata writer belongs to one existing pool. The selected profile adds
# no owner and cannot relocate metadata into raw/export/artifact domains.
OWNER_CATALOGUE={
 'dto':{'producers':['AndroidDevice DTO snapshots','ProductNativeProbe media DTO'],'logicalBounds':['snapshot16384','sourceProof5.5MiB','mediaReports4MiB','originalJPEG1MiB','replay256KiB','auxiliary512KiB']},
 'stream':{'producers':['AckObserver framed stream'],'logicalBounds':['source frame limits and counters','available(stream) lease excludes already-held normal reserve']},
 'commands':{'producers':['AndroidDevice command originals','native command bridge'],'logicalBounds':['local commands3700','original path/buffer caps']},
 'command_receipts':{'producers':['Android command/process receipts','DiagnosticJob close'],'logicalBounds':['source fixed receipt schemas','original pending/closed publication rules']},
 'requests':{'producers':['AckObserver request journal'],'logicalBounds':['local requests900','source finite request line']},
 'barriers':{'producers':['AckObserver durable barrier receipts'],'logicalBounds':['original ACK/barrier schemas']},
 'lifecycle':{'producers':['native lifecycle/store','normal closure diagnostics','media clock journals'],'logicalBounds':['normal reserve416KiB','mediaClock768KiB','source finite lifecycle names']},
 'host_queries':{'producers':['Commands host queries','RootIdentityQuery: two original ps receipts'],'logicalBounds':['local queries32','original command output/receipt limits']},
 'child_output':{'producers':['OwnedResources AP/backend and source-bound SDK console stdout/stderr'],'logicalBounds':['two children each two500KiB pipes plus16KiB lease slack']},
 'monitor':{'producers':['ResourceMonitor and Guardian host audit, plus power/terminal'],'logicalBounds':['audit1MiB','power16KiB','normal terminal128KiB','monitorRows2100']},
 'guardian':{'producers':['Guardian same-owner member pack','health socket','source prefunded failure tails'],'logicalBounds':['role allocated budget','Guardian control peak248KiB; producer-purpose holds counted separately','logical audit2MiB','console500KiB','guardianRows4200']},
 'campaign':{'producers':['Campaign attempt/AVD/case metadata'],'logicalBounds':['local campaignRecords32','source-owned case names']},
 'audit':{'producers':['original full-raw/restart audit reports'],'logicalBounds':['local auditRecords4','original audit schemas']},
 'external_task':{'producers':['DiagnosticJob Guardian/companion','runtime details/product reports'],'logicalBounds':['two16KiB pipes plus16KiB lease per job','runtime detail allocated64KiB','original fixed report buffers']}}

def assess(role_name,*,remaining=None,normal_holds=None,cleanup_holds=None,_paid_baseline_bytes=0):
 from .integrated_release import roles,config
 from .metadata_budget import OWNERS,CLOSING_OWNERS,NORMAL_CLEANUP_GUARDIAN,CAP,CLOSURE,LEDGER,normal_reserve_requirements,LIMITS
 from .storage_profile import guardian_obligation,profile_contract
 from .metadata_campaign import future_plan
 declared=roles();order=list(declared)
 if role_name not in declared:raise ValueError('PIPELINE_STARTUP_FOREIGN_ROLE')
 if remaining is None:remaining=dict(OWNERS)
 if type(remaining)is not dict or set(remaining)!=set(OWNERS)or any(type(v)is not int or not 0<=v<=OWNERS[k]for k,v in remaining.items()):raise ValueError('PIPELINE_STARTUP_REMAINING_SCHEMA')
 if set(OWNER_CATALOGUE)!=set(OWNERS):raise ValueError('PIPELINE_PROFILE_ALL_OWNERS_REQUIRED')
 profile=profile_contract();guardian=guardian_obligation(role_name);normal=normal_reserve_requirements()
 normal_holds={}if normal_holds is None else normal_holds;cleanup_holds={}if cleanup_holds is None else cleanup_holds
 if type(normal_holds)is not dict or any(k not in normal or type(n)is not int or not 0<=n<=normal[k]for k,n in normal_holds.items()):raise ValueError('PIPELINE_SOURCE_SAME_PURPOSE_NORMAL_HOLDS')
 if type(cleanup_holds)is not dict or any(k!='guardian'or type(n)is not int or not 0<=n<=NORMAL_CLEANUP_GUARDIAN for k,n in cleanup_holds.items()):raise ValueError('PIPELINE_SOURCE_SAME_PURPOSE_CLEANUP_HOLDS')
 from .polygon_admission import ROLES, require_role
 require_role(role_name)
 future=list(ROLES[ROLES.index(role_name):]);selected=declared[role_name]
 # These are simultaneous source lifetimes. A source available(stream) claim
 # uses the post-reserve available balance, not a second copy of the pool.
 peak={k:normal.get(k,0)for k in OWNERS};peak['guardian']=profile['guardianActivePeakBytes']
 peak['guardian']+=8192
 peak['external_task']=49152+(49152 if selected['driver']in('native','owner')else 0)+65536
 if selected['driver']in('native','owner'):
  peak['monitor']+=2**20+16384
 if selected['driver']=='owner':peak['child_output']=2*(2*500*1024+16384)
 peak['host_queries']=32768
 peak['command_receipts']+=4*16384
 peak['child_output']+=profile['otherOwnerSourceHoldsBytes']['child_output']
 peak['monitor']+=profile['otherOwnerSourceHoldsBytes']['monitor']
 peak['lifecycle']+=profile['otherOwnerSourceHoldsBytes']['lifecycle']
 peak['stream']=remaining['stream'] # Includes, rather than adds to, its normal reserve.
 from .resource_model import campaign_producer_obligation
 campaign=campaign_producer_obligation(remaining_roles=len(future))
 if type(_paid_baseline_bytes)is not int or _paid_baseline_bytes not in (0,4096,8192,12288):
  raise ValueError('PIPELINE_EXACT_BASELINE_CHARGE')
 campaign_due=campaign['requiredCampaignBytes']-_paid_baseline_bytes
 blockers=[]
 if campaign_due>remaining['campaign']:blockers.append('SOURCE_CAMPAIGN_BASELINE_AND_ALL_RECORDS_LIFETIME')
 protected=normal_holds.get('guardian',0)+cleanup_holds.get('guardian',0)
 guardian_net=max(0,guardian['requiredGuardianBytes']-protected)
 if guardian_net>remaining['guardian']:blockers.append('SOURCE_PROFILE_REMAINING_GUARDIAN_AND_ACTIVE_PEAK')
 for owner,n in peak.items():
  net=max(0,n-normal_holds.get(owner,0)-cleanup_holds.get(owner,0))
  if net>remaining[owner]:blockers.append('SOURCE_SIMULTANEOUS_OWNER:'+owner)
 multiplicity={owner:sum(owner=='guardian'or(row['driver']in('native','owner')if owner in('dto','stream','commands','command_receipts','requests','barriers','monitor','host_queries','audit')else row['driver']=='owner'if owner=='child_output'else True)for row in declared.values())for owner in OWNERS}
 catalogue={owner:{**row,'campaignHardCapBytes':OWNERS[owner],'currentAvailableBytes':remaining[owner],'rolesUsingPool':multiplicity[owner],'reservedOnceNotPerRole':True}for owner,row in OWNER_CATALOGUE.items()}
 completed=order.index(role_name);obligations=future_plan(config(),completed=completed,snapshots=2*completed+1,lock_present=True)
 from .audit_receipt import normal_writer_qualification
 workload=normal_writer_qualification();capacity=not blockers
 return {'format':'aeris-full-pipeline-preactor-feasibility','version':2,'role':role_name,'slot':selected['slot'],
  'admitted':capacity,'capacityAdmitted':capacity,'normalWorkloadQualified':workload['qualified'],'normalWorkloadStatus':workload['status'],'qualificationScope':'FUNDED_BOUNDED_RUNTIME_COST_OBSERVATION_NOT_NOMINAL21_ACCEPTANCE','actorsAuthorized':False,'blockers':blockers,
  'profile':profile['id'],'capacityNotMissionAcceptance':True,'compressionRatioCredited':False,
  'perOwnerAvailableBytes':dict(remaining),'knownConcurrentStartupClaimsBytes':peak,
  'remainingOwnerLifetimeUpperBoundBytes':dict(remaining),'ownerCatalogue':catalogue,
  'remainingRoles':len(future),'remainingRoleNames':future,'guardianObligation':guardian,'campaignProducerObligation':campaign,
  'campaignBaselineAlreadyChargedBytes':_paid_baseline_bytes,'campaignRemainingRequiredBytes':campaign_due,
  'samePurposeNormalHolds':dict(normal_holds),'samePurposeCleanupHolds':dict(cleanup_holds),'guardianGrossRequiredBytes':guardian['requiredGuardianBytes'],'guardianNetGeneralRequiredBytes':guardian_net,'guardianNetMarginBytes':remaining['guardian']-guardian_net,
  'normalGuardianRoleAllocatedBytes':profile['guardianRoleAllocatedBytes'],'guardianPhaseReservedBytes':profile['guardianPhaseReservedBytes'],
  'sourceCounters':dict(LIMITS),'counterScope':'ORIGINAL_LOCAL_CASE_COUNTERS_NOT_GLOBAL_RESET_CREDIT',
  'sourceLedgerAndControlFuture':obligations,'metadataCapBytes':CAP,'ownerCaps':dict(OWNERS),
  'emergencyBytes':CLOSURE,'emergencySubcaps':dict(CLOSING_OWNERS),'ledgerHardCapBytes':LEDGER,
  'normalReservesFromSameOwners':normal,'normalCleanupGuardianBytes':NORMAL_CLEANUP_GUARDIAN,
  'physicsSeconds':selected['seconds'],'physicsSecondsIsGuardianLifetimeBound':False,
  'normalWorkloadQualification':workload,
  'sourceSHA256':{name:hashlib.sha256(module.__loader__.get_data(module.__file__)).hexdigest() for name,module in [('model',__import__(__name__,fromlist=['x'])),('profile',__import__('aeris_runtime.storage_profile',fromlist=['x']))]},
  'guardChanges':False,'authorityRestorable':False}

def require_budget(role_name,*,remaining=None,normal_holds=None,cleanup_holds=None):
 value=assess(role_name,remaining=remaining,normal_holds=normal_holds,cleanup_holds=cleanup_holds)
 if not value['capacityAdmitted']:raise ValueError('PIPELINE_STARTUP_BUDGET_REFUSED:'+','.join(value['blockers']))
 return value


def require_budget_after_baseline(role_name,budget):
 """Reconcile one durably paid baseline with its still-active original owner."""
 from .metadata_budget import MetadataBudget
 from .metadata_campaign import _read_fixed
 from .release_plan_h13 import case_root
 import os
 if type(budget) is not MetadataBudget or budget.evidence != case_root(role_name):
  raise ValueError('PIPELINE_BASELINE_EXACT_ROLE_OWNER')
 state=budget.require_real_actor()
 row=state['baselineBootstrap']
 if (row['path']!='avd-baseline.json' or row['rootPID']!=os.getpid()
     or row['sourceIdentity']!=state['sourceIdentity'] or row['pending'] is not False
     or row['durableComplete'] is not True or row['activated'] is not True
     or row['publication']!='DURABLE_ORIGINAL_VERIFIED'
     or row['lease'] in state['inFlight'] or row['lease'] in state['leaseActors']):
  raise ValueError('PIPELINE_BASELINE_ACTIVE_ORIGINAL_RECEIPT')
 path=budget.evidence/row['path']
 raw=_read_fixed(path,12288,'PAID_BASELINE')
 paid=((len(raw)+4095)//4096)*4096
 if (len(raw)!=row['originalBytes'] or hashlib.sha256(raw).hexdigest()!=row['originalSHA256']
     or paid!=row['chargedBytes'] or path.stat().st_blocks*512!=row['physicalBytes']
     or not 0<row['physicalBytes']<=paid):
  raise ValueError('PIPELINE_BASELINE_DURABLE_ORIGINAL_CHARGE')
 value=assess(role_name,remaining=state['remaining'],normal_holds=state['normalReserve'],
              cleanup_holds=state['normalCleanupReserve'],_paid_baseline_bytes=paid)
 if not value['capacityAdmitted']:
  raise ValueError('PIPELINE_STARTUP_BUDGET_REFUSED:'+','.join(value['blockers']))
 return value
