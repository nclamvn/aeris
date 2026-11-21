"""Source-enforced preactor feasibility, not an optimistic runtime forecast.

This revision intentionally refuses the current full21 contract. A source
maximum is not measured use; case180/760 does not bound a Guardian lifetime.
"""
import hashlib
import json
import struct
from pathlib import Path


def _canonical(value):
 return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def assess(role_name,*,remaining=None):
 from .integrated_release import roles,config
 from .metadata_budget import OWNERS,CLOSING_OWNERS,NORMAL_CLEANUP_GUARDIAN,CAP,CLOSURE,normal_reserve_requirements
 from .host_health import AUDIT_LEASE,ROW_LIMIT,INVENTORY_ROW_LIMIT,ROW_BYTES,HEADER,DISK_ROW,POWER_ROW
 from .power_worker import LIFETIME_LEASE,BINDING,STDOUT_MAX
 declared=roles();order=list(declared)
 if role_name not in declared:raise ValueError('PIPELINE_STARTUP_FOREIGN_ROLE')
 if remaining is None:remaining=dict(OWNERS)
 if (type(remaining)is not dict or set(remaining)!=set(OWNERS)or
     any(type(v)is not int or not 0<=v<=OWNERS[k]for k,v in remaining.items())):
  raise ValueError('PIPELINE_STARTUP_REMAINING_SCHEMA')
 # Constants imported from the actual producers, with no caller-supplied plan.
 normal=normal_reserve_requirements();guardian_peak=(AUDIT_LEASE['guardian']+
  500*1024+16384+LIFETIME_LEASE+normal['guardian']+NORMAL_CLEANUP_GUARDIAN)
 peak={k:normal.get(k,0)for k in OWNERS}
 peak['guardian']=guardian_peak
 peak['external_task']=2*16384+16384 # Actual DiagnosticJob Guardian child.
 row=declared[role_name]
 if row['driver']in('native','owner'):
  peak['external_task']+=2*16384+16384 # Simultaneous original companion.
  peak['monitor']+=AUDIT_LEASE['monitor']+LIFETIME_LEASE
 # Preparation operations finish before the health/console lifetime. They are
 # a separate peak, never summed as concurrent leases. The admission/launch
 # JSON paths have no tighter explicit buffer cap than their original owner;
 # use that actual enforced cap, rather than guessing a small receipt size.
 startup_phases={
  'preparation':normal['guardian']+NORMAL_CLEANUP_GUARDIAN+max(32768,4096+128+12288),
  'primedAdmissionReport':normal['guardian']+NORMAL_CLEANUP_GUARDIAN+AUDIT_LEASE['guardian']+LIFETIME_LEASE+OWNERS['guardian'],
  'consoleAndLaunchReport':guardian_peak+OWNERS['guardian']}
 peak['guardian']=max(startup_phases.values())
 disk_frame=HEADER.size+DISK_ROW.size
 power_frame=HEADER.size+POWER_ROW.size+STDOUT_MAX+BINDING.size
 inventory_frame=HEADER.size+ROW_BYTES
 audit_max=(ROW_LIMIT['guardian']*(disk_frame+power_frame)+
            INVENTORY_ROW_LIMIT['guardian']*inventory_frame)
 future=order[order.index(role_name):]
 guardian_lifetime_components={'auditPermittedLogicalUpperBound':audit_max,
  'consolePermittedLogicalUpperBound':500*1024,'phaseDiagnosticPermittedLogicalUpperBound':131072,
  'otherStartupAndClosureWrites':'COVERED_CONSERVATIVELY_BY_ORIGINAL_OWNER_HARDCAP'}
 # These are declared-writer logical maxima. Physical allocation can be larger;
 # no compression, deduplication, refund or possible future time saving credited.
 lifetime_lower_envelope=len(future)*(audit_max+500*1024+131072)
 reasons=[]
 for owner,n in peak.items():
  if n>remaining[owner]:reasons.append('STARTUP_SIMULTANEOUS_OWNER:'+owner)
 if lifetime_lower_envelope>remaining['guardian']:
  reasons.append('REMAINING_ROLE_DECLARED_WRITER_ENVELOPES:guardian')
 # Every physical metadata write must debit one of these source-enforced
 # owners. Their hard caps are a safe finite upper bound for all remaining
 # unspecified launch/query/delivery/closure paths, not a tight role estimate.
 # Repeated full owner envelopes are intentionally conservative; tighter
 # profiles require an actually enforced source contract, not caller guesses.
 lifetime={owner:len(future)*cap for owner,cap in OWNERS.items()}
 for owner,n in lifetime.items():
  if n>remaining[owner]:reasons.append('CONSERVATIVE_REMAINING_OWNER_LIFETIME:'+owner)
 catalogue=[{'role':name,'slot':declared[name]['slot'],'driver':declared[name]['driver'],
  'actorDomains':['root','guardian','power','sdk']+
   (['companion','native','monitor']if declared[name]['driver']in('native','owner')else[])+
   (['backend','ap','scene']if declared[name]['driver']in('owner','observe')else[]),
  'allMetadataOwnersUpperBoundBytes':dict(OWNERS)}for name in future]
 source={name:hashlib.sha256(Path(path).read_bytes()).hexdigest()for name,path in
  [('model',__file__),('metadata',__import__('aeris_runtime.metadata_budget',fromlist=['x']).__file__),
   ('health',__import__('aeris_runtime.host_health',fromlist=['x']).__file__),
   ('power',__import__('aeris_runtime.power_worker',fromlist=['x']).__file__)]}
 return {'format':'aeris-full-pipeline-preactor-feasibility','version':1,'role':role_name,
  'slot':row['slot'],'remainingRoles':len(future),'remainingRoleNames':future,
  'admitted':not reasons,'actorsAuthorized':False,'blockers':reasons,
  'perOwnerAvailableBytes':dict(remaining),'knownConcurrentStartupClaimsBytes':peak,
  'startupBoundScope':'PHASE_PEAKS_WITH_COARSE_ORIGINAL_OWNER_BUFFER_CAPS',
  'guardianStartupPhaseUpperBoundBytes':startup_phases,
  'guardianProvedConcurrentLeaseLowerBoundBytes':guardian_peak,
  'guardianPerRoleDeclaredWriterComponents':guardian_lifetime_components,
  'remainingOwnerLifetimeUpperBoundBytes':lifetime,'remainingRoleCatalogue':catalogue,
  'modelCoverage':'ALL_METADATA_OWNERS_COARSE_SOURCE_HARDCAPS_NOT_TIGHT_ROLE_STORAGE_PROFILE',
  'knownConcurrentStartupIsLowerBound':False,
  'remainingGuardianDeclaredLogicalEnvelopeBytes':lifetime_lower_envelope,
  'declaredEnvelopeIsActualUsageOrMinimum':False,'physicalExpansionCreditBytes':0,
  'guardianAuditFrameMaxBytes':{'disk':disk_frame,'normalPower':power_frame,'inventory':inventory_frame},
  'counterScope':'LOCAL_PER_LEDGER_NOT_SHARED_ESCROW_LIFETIME',
  'localGuardianRows':ROW_LIMIT['guardian'],'localInventoryRows':INVENTORY_ROW_LIMIT['guardian'],
  'physicsSeconds':row['seconds'],'rootOwnerDeadlineSeconds':1800,
  'physicsSecondsIsGuardianLifetimeBound':False,'metadataCapBytes':CAP,
  'ownerCaps':dict(OWNERS),'emergencyBytes':CLOSURE,'emergencySubcaps':dict(CLOSING_OWNERS),
  'normalReservesFromSameOwners':normal,'normalCleanupGuardianBytes':NORMAL_CLEANUP_GUARDIAN,
  'sourceSHA256':source,'guardChanges':False,'authorityRestorable':False}


def require_budget(role_name,*,remaining=None):
 value=assess(role_name,remaining=remaining)
 if not value['admitted']:
  raise ValueError('PIPELINE_STARTUP_BUDGET_REFUSED:'+','.join(value['blockers']))
 return value
