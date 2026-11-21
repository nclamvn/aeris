"""Pure cold-cut accounting. This module grants no actor or writer authority.

An original byte remains in Inventory forever. Only the *future allocation of
the same declared file* can be replaced by source-verified publication evidence.
Closing-owner subcaps are partitions of emergency, never additional funds.
"""
from dataclasses import dataclass
from typing import Tuple

BLOCK=4096
CAP=101*2**20
CLOSURE=2**20
LEDGER=128*1024
CONTROL=2**20
OWNER_CAPS=(('dto',15*2**20),('stream',4*2**20),('commands',9*2**20),
 ('command_receipts',5*2**20),('requests',2*2**20),('barriers',512*1024),
 ('lifecycle',8*2**20),('host_queries',2**20),('child_output',4*2**20),
 ('monitor',3*2**20),('guardian',3*2**20),('campaign',2**20),
 ('audit',256*1024),('external_task',2**20))
CLOSING_CAPS=(('lifecycle',192*1024),('guardian',136*1024),('monitor',128*1024),
 ('stream',256*1024),('commands',32*1024),('command_receipts',32*1024),('closure',224*1024))

def need(ok, code):
 if not ok: raise ValueError(code)
def uint(value,code):
 need(type(value)is int and value>=0,code);return value
def vector(value,caps,code):
 need(type(value)is dict and set(value)<=set(caps),code)
 return {k:uint(v,code)for k,v in value.items()}

@dataclass(frozen=True)
class Obligation:
 identity:str
 domain:str
 maximum:int
 path:str
 kind:str
 role:str=''
 slot:str=''
 producer_pid:int=0
 reservation_sha256:str=''
 reservation_token:str=''

@dataclass(frozen=True)
class Catalogue:
 source:str
 roles:Tuple[Tuple[str,str],...]
 obligations:Tuple[Obligation,...]
 candidate:str=''

 def __post_init__(self):
  need(type(self.source)is str and len(self.source)==64 and all(x in '0123456789abcdef'for x in self.source),'CATALOGUE_SOURCE')
  need(self.candidate==''or type(self.candidate)is str and len(self.candidate)==64 and all(x in '0123456789abcdef'for x in self.candidate),'CATALOGUE_CANDIDATE')
  need(len(self.roles)in(6,15) and len(set(self.roles))==len(self.roles) and len({x[0]for x in self.roles})==len(self.roles) and len({x[1]for x in self.roles})==len(self.roles),'CATALOGUE_EXACT_ROLES')
  need(len({o.identity for o in self.obligations})==len(self.obligations),'CATALOGUE_UNIQUE_OBLIGATION')
  need(len({o.path for o in self.obligations})==len(self.obligations),'CATALOGUE_UNIQUE_PATH')
  for o in self.obligations:
   need(o.domain in ('metadata','diagnostic')and type(o.maximum)is int and o.maximum>=0 and o.maximum%BLOCK==0,'CATALOGUE_BOUND')
   need(o.role==''or(o.role,o.slot)in self.roles,'CATALOGUE_ROLE_JOIN')
   uint(o.producer_pid,'CATALOGUE_PRODUCER_PID')

@dataclass(frozen=True)
class HeldReservation:
 identity:str
 source:str
 candidate:str
 role:str
 slot:str
 path:str
 producer_pid:int
 maximum:int
 original_sha256:str
 token:str
 cut_id:str

@dataclass(frozen=True)
class Observation:
 identity:str
 status:str
 physical:int=0
 logical:int=0
 sha256:str=''
 reason:str=''
 source:str=''
 role:str=''
 slot:str=''
 cut_id:str=''
 reservation:object=None

@dataclass(frozen=True)
class Cut:
 actual:int
 owner_remaining:int
 owner_held:int
 emergency:int
 future:int
 total:int
 cap:int
 blockers:Tuple[str,...]
 obligations:Tuple[Tuple[str,str,int],...]
 inventory_cut_id:str=''

 @property
 def admitted(self):return not self.blockers and self.total<=self.cap
 @property
 def capacity_fits(self):return self.total<=self.cap
 def as_dict(self):
  return {'format':'aeris-unified-resource-cut','version':1,'actualBytes':self.actual,
   'regularRemainingBytes':self.owner_remaining,'regularHeldBytes':self.owner_held,
   'emergencyRemainingBytes':self.emergency,'unfulfilledFileBytes':self.future,
   'projectedBytes':self.total,'capBytes':self.cap,'blockers':list(self.blockers),
   'admitted':self.admitted,'capacityFits':self.capacity_fits,'actorAuthorityGranted':False,
   'inventoryCutSHA256':self.inventory_cut_id,
   'obligations':[{'id':i,'status':s,'futureBytes':n}for i,s,n in self.obligations]}

def _owner_funding(owner_state):
 caps=dict(OWNER_CAPS);closing=dict(CLOSING_CAPS);blockers=[]
 if owner_state is None:
  remaining=caps;held={};emergency=CLOSURE
 else:
  need(type(owner_state)is dict,'CUT_OWNER_STATE')
  remaining=vector(owner_state['remaining'],caps,'CUT_OWNER_VECTOR')
  need(set(remaining)==set(caps),'CUT_ALL_14_OWNERS')
  held={k:0 for k in caps}
  for name in ('normalReserve','normalCleanupReserve'):
   for k,v in vector(owner_state.get(name,{}),caps,'CUT_HELD_VECTOR').items():held[k]+=v
  flights=owner_state.get('inFlight',{})
  need(type(flights)is dict,'CUT_INFLIGHT')
  for claim in flights.values():
   for k,v in vector(claim,caps,'CUT_INFLIGHT_VECTOR').items():held[k]+=v
  lineage=owner_state.get('handoffLineage')
  if type(lineage) is dict and lineage.get('version')==3:
   from .polygon_admission import selected_quarantine
   quarantine=selected_quarantine(lineage)
   need(not set(quarantine).intersection(flights),'CUT_QUARANTINE_COUNTED_ONCE')
   for claim in quarantine.values():
    for owner,n in claim.items():held[owner]+=n
  elif lineage is not None:
   from .handoff_model import FIRST_LEDGER_SHA, FIRST_QUARANTINE, LEDGER_SHA, PRIOR_REGISTRY_HEAD, QUARANTINE
   from .handoff_registry import REGISTRY_CHARGE
   need(type(lineage)is dict and lineage.get('version') in (1,2),'CUT_HANDOFF_LINEAGE_SCHEMA')
   if lineage['version']==1:
    expected={'predecessorLedgerSHA256':FIRST_LEDGER_SHA,'quarantine':{FIRST_QUARANTINE:{'external_task':36864}},
              'oldSpentRegularBytes':40960,'oldSpentEmergencyBytes':53248,'registrySpentCampaignBytes':24576}
   else:
    expected={'predecessorLedgerSHA256':LEDGER_SHA,'priorLedgerSHA256':FIRST_LEDGER_SHA,
              'priorRegistrySHA256':PRIOR_REGISTRY_HEAD,'quarantine':QUARANTINE,
              'oldSpentRegularBytes':94208,'oldSpentEmergencyBytes':61440,'registrySpentCampaignBytes':REGISTRY_CHARGE}
   need(all(lineage.get(k)==v for k,v in expected.items()),'CUT_EXACT_FINITE_HANDOFF_LINEAGE')
   quarantine=expected['quarantine']
   need(not set(quarantine).intersection(flights),'CUT_QUARANTINE_COUNTED_ONCE')
   for claim in quarantine.values():
    for owner,n in claim.items():held[owner]+=n
  need(all(remaining[k]+held[k]<=caps[k]for k in caps),'CUT_NO_OWNER_GROWTH')
  emergency=uint(owner_state['closureRemaining'],'CUT_EMERGENCY')
  need(emergency<=CLOSURE,'CUT_EMERGENCY_CAP')
  sub=vector(owner_state['closingOwners'],closing,'CUT_CLOSING_SUBCAP')
  need(set(sub)==set(closing)and all(sub[k]<=closing[k]for k in closing),'CUT_CLOSING_SUBCAP')
  phase=owner_state.get('phase')
  need(phase in ('LIVE','NORMAL_DRAIN','FAILURE_DRAIN','CLOSED'),'CUT_PHASE')
  if phase=='FAILURE_DRAIN'or owner_state.get('failed'):blockers.append('FAILED_OWNERSHIP_RETAINED')
  if phase=='CLOSED':
   need(not flights and not owner_state.get('normalReserve')and not owner_state.get('normalCleanupReserve'),'CUT_CLOSED_NO_HELD')
  if owner_state.get('publicationUncertain'):blockers.append('OWNER_PUBLICATION_UNCERTAIN')
 return sum(remaining.values()),sum(held.values()),emergency,blockers

def _project(actual,owner_state,future,blockers=(),rows=(),cut_id=''):
 remaining,held,emergency,owner_blockers=_owner_funding(owner_state)
 blockers=list(blockers)+owner_blockers
 total=actual+remaining+held+emergency+future
 if total>CAP:blockers.append('GLOBAL_METADATA_CAP')
 return Cut(actual,remaining,held,emergency,future,total,CAP,tuple(blockers),tuple(rows),cut_id)

def project_funding(actual,owner_state,future_file_bytes):
 """Source-fixed planned precharge; it does not validate publications."""
 return _project(uint(actual,'CUT_ACTUAL'),owner_state,uint(future_file_bytes,'CUT_FUTURE_FILE_BYTES'))

def live_projection(state):
 """No scan/hash/IO: the same projection over the existing durable ledger.

 The cold cut is frozen at claim. usedUpperBound preserves the original
 conservative precharge rule; live writes cannot earn publication credit.
 """
 need(type(state)is dict,'CUT_OWNER_STATE')
 actual=uint(state['usedUpperBound'],'CUT_ACTUAL')
 future=LEDGER+uint(state.get('campaignFutureOtherBytes',0),'CUT_LIVE_FUTURE')
 escrow=state.get('releaseEscrow')or{}
 proof=escrow.get('unifiedColdCut')
 if proof is not None:
  need(type(proof)is dict and proof.get('version')==1 and proof.get('sourceIdentity')==state.get('sourceIdentity')and proof.get('futureOtherBytes')==state.get('campaignFutureOtherBytes')and type(proof.get('pid'))is int and proof['pid']>1,'CUT_LIVE_COLD_BINDING')
 return _project(actual,state,future,rows=(('live-ledger-and-campaign','HELD',future),))

def campaign_file_future(*,role_count=15,completed=0,snapshots=0,lock_present=False,authority_hold_blocks=None,state_encoding='JSON8K'):
 """The fixed 21-role/43-checkpoint file catalogue, without filesystem claims.

The 21 four-element masks contain *unfulfilled* 4-KiB allocation units, not
authority flags. Callers may derive them only from the source-bound cold cut.
"""
 need(type(role_count)is int and role_count in(6,15),'CUT_PLAN_SOURCE_ROLE_COUNT')
 need(type(completed)is int and 0<=completed<=role_count,'CUT_PLAN_COMPLETED')
 need(type(snapshots)is int and 0<=snapshots<=2*role_count+1,'CUT_PLAN_SNAPSHOTS')
 need(type(lock_present)is bool,'CUT_PLAN_LOCK')
 if authority_hold_blocks is None:
  authority_hold_blocks=tuple((0,0,0,0)if i<completed else(2,1,1,1)for i in range(role_count))
 need(type(authority_hold_blocks)in(tuple,list)and len(authority_hold_blocks)==role_count,'CUT_PLAN_21_PUBLICATIONS')
 rows=[]
 for row in authority_hold_blocks:
  need(type(row)in(tuple,list)and len(row)==4,'CUT_PLAN_FOUR_PUBLICATIONS')
  need(all(type(n)is int and 0<=n<=maximum for n,maximum in zip(row,(2,1,1,1))),'CUT_PLAN_PUBLICATION_HOLD')
  rows.append(tuple(row))
 need(state_encoding in('JSON8K','AERIS_ESCROW_TYPED20'),'CUT_SOURCE_STATE_ENCODING')
 state_bytes=4096 if state_encoding=='AERIS_ESCROW_TYPED20' else 8192
 remaining=role_count-completed
 ledger=(remaining+1)*(LEDGER//2)if remaining else 0
 control=(2*role_count+1-snapshots)*(state_bytes+BLOCK)+(0 if lock_present else BLOCK)+BLOCK*sum(sum(row)for row in rows)
 need(control<=CONTROL,'CUT_PLAN_CONTROL_CAP')
 return {'ledgerVersionBytes':ledger,'controlBytes':control,'futureLocalLedgers':remaining,
  'maximumActivePendingVersions':1 if remaining else 0,'normalStatePhysicalBytes':state_bytes,
  'authorityPerRoleBytes':12288,'eligibilityHandoffPerRoleBytes':8192,
  'ledgerHardGuardBytes':LEDGER,'controlHardGuardBytes':CONTROL,
  'authorityHoldBlocks':[list(row)for row in rows]}


def campaign_producer_obligation(*,remaining_roles=15):
 """Finite selected normal production plus ONE already observed larger baseline.
 No new pool: every byte below is held/debited from campaign1MiB.
 """
 need(type(remaining_roles)is int and 0<=remaining_roles<=15,'CAMPAIGN_EXACT_REMAINING_ROLE_COUNT')
 from .campaign import selected_attempt_allocation
 baseline=12*1024;clock=4096;attempt=selected_attempt_allocation();cases=2*8192;outer=128*1024
 total=remaining_roles*(baseline+clock+attempt+cases)+(outer-baseline if remaining_roles else 0)
 need(total<=dict(OWNER_CAPS)['campaign'],'CAMPAIGN_PRODUCER_LIFETIME_CAP')
 return {'format':'aeris-source-campaign-producer-envelope','version':1,'remainingRoles':remaining_roles,
  'baselineNormalPhysicalBytes':baseline,'baselineOriginalLogicalHardBytes':outer,'baselineMaximumActivePhysicalBytes':outer,
  'clockPerRolePhysicalBytes':clock,'attemptPerRolePhysicalBytes':attempt,'maximumSameCandidateAttemptsPerRole':1,
  'casePerRolePhysicalBytes':cases,'maximumCasesPerRole':2,'normalPerRolePhysicalBytes':baseline+clock+attempt+cases,
  'oneActiveBaselineExtraPhysicalBytes':outer-baseline if remaining_roles else 0,'requiredCampaignBytes':total,
  'ownerCapBytes':dict(OWNER_CAPS)['campaign'],'outsideOwnerFutureBytes':0,'failedOwnerRefundBytes':0,
  'baselineNormalOverflow':'PRESERVE_ORIGINAL_UP_TO128K_FROM_PREEXISTING_HELD_LEASE_THEN_STOP_BEFORE_ACTOR'}

def snapshot(catalogue,actual_bytes,owner_state=None,observations=(),*,inventory_cut_id='',cap=CAP):
 """One arithmetic implementation for preview, claim, close and restart.

 `observations` must be produced at the same bounded cold Inventory cut by the
 source-owned reader. These records are data, not execution capabilities.
 """
 need(type(catalogue)is Catalogue,'CUT_CATALOGUE')
 actual=uint(actual_bytes,'CUT_ACTUAL');need(cap==CAP,'CUT_UNCHANGED_CAP');blockers=[]
 observed={}
 for row in observations:
  need(type(row)is Observation and row.identity not in observed,'CUT_UNIQUE_OBSERVATION')
  observed[row.identity]=row
 declared={o.identity:o for o in catalogue.obligations}
 need(set(observed)<=set(declared),'CUT_FOREIGN_OBLIGATION')
 future=0;physical_seen=0;rows=[]
 for o in catalogue.obligations:
  row=observed.get(o.identity,Observation(o.identity,'UNPUBLISHED'))
  uint(row.physical,'CUT_PHYSICAL');uint(row.logical,'CUT_LOGICAL')
  need(row.status in ('UNPUBLISHED','MATERIALIZED','PUBLISHED','UNCERTAIN','INVALID'),'CUT_STATUS')
  if row.status=='UNPUBLISHED':need(row.physical==0 and row.logical==0,'CUT_ABSENT_HAS_BYTES')
  if row.status in ('MATERIALIZED','PUBLISHED'):
   need(row.physical<=o.maximum and len(row.sha256)==64 and all(x in '0123456789abcdef'for x in row.sha256),'CUT_VERIFIED_FILE_BOUND')
   need(row.source==catalogue.source and row.role==o.role and row.slot==o.slot,'CUT_ORIGINAL_SOURCE_ROLE_JOIN')
   need(type(inventory_cut_id)is str and len(inventory_cut_id)==64 and all(x in '0123456789abcdef'for x in inventory_cut_id)and row.cut_id==inventory_cut_id,'CUT_ORIGINAL_INVENTORY_JOIN')
  if row.status=='PUBLISHED':hold=0
  elif row.status=='MATERIALIZED':hold=o.maximum-row.physical
  else:hold=o.maximum
  if row.status=='UNCERTAIN'and type(row.reservation)is HeldReservation:
   proof=row.reservation
   joined=(row.source==catalogue.source and row.role==o.role and row.slot==o.slot and
    type(inventory_cut_id)is str and len(inventory_cut_id)==64 and row.cut_id==inventory_cut_id and
    proof.cut_id==inventory_cut_id and proof.identity==o.identity and proof.path==o.path and
    proof.source==catalogue.source and catalogue.candidate!=''and proof.candidate==catalogue.candidate and
    proof.role==o.role and proof.slot==o.slot and type(proof.producer_pid)is int and proof.producer_pid>0 and proof.producer_pid==o.producer_pid and
    proof.maximum==o.maximum and row.physical<=o.maximum and
    len(o.reservation_sha256)==64 and all(x in '0123456789abcdef'for x in o.reservation_sha256)and proof.original_sha256==o.reservation_sha256 and
    type(o.reservation_token)is str and 0<len(o.reservation_token)<=128 and proof.token==o.reservation_token)
   if joined:hold=o.maximum-row.physical
   else:blockers.append('UNCERTAIN_RESERVATION_UNJOINED:'+o.identity)
  if row.status in ('UNCERTAIN','INVALID'):blockers.append(row.status+':'+o.identity+':'+row.reason)
  physical_seen+=row.physical;future+=hold;rows.append((o.identity,row.status,hold))
 need(actual>=physical_seen,'CUT_INVENTORY_MUST_INCLUDE_EVERY_ORIGINAL')
 return _project(actual,owner_state,future,blockers,rows,inventory_cut_id)
