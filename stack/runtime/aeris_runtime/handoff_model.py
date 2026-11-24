"""Read-only handoff arithmetic. DATA, never a writer/actor capability.

This is the executable planning model for the finite m4701 predecessor.  It does
not implement a lock, transfer a reservation, admit a successor, or create files.
Every amount is derived from the original ledger, including purpose-held money.
"""
import copy, hashlib, json

FIRST_CANDIDATE='19493346618306db86024d017840d586c92f48fa50a251181bcbf1b4f687a8f3'
FIRST_LEDGER_SHA='1c0f8393d8da1941a588f68fcfad0d33aa08667bb4757d9ff50d414fa63bd6a8'
FIRST_QUARANTINE='c58b80177da3481e'
CANDIDATE='bf9139b37d36a773cf4403f6f392b4035a5554a37a615e541d354042629ea9f3'
LEDGER_SHA='ca6295de3f0d50ae690a3b559065a10cff8c84287bc708a398b021cd8ea64c85'
QUARANTINE={'dc0b8c217cc8d5be':{'lifecycle':245760},FIRST_QUARANTINE:{'external_task':36864}}
PRIOR_REGISTRY_HEAD='279313e4027c129b09ff3ad8132917fdab8c2ab75f5c33bb9eb78e4a0ac6eba3'
METADATA_CAP=101*2**20

def need(ok,code):
    if not ok:raise ValueError('HANDOFF_MODEL_'+code)

def vector(value,keys,code):
    need(type(value)is dict and set(value)==set(keys),code+'_OWNERS')
    need(all(type(n)is int and n>=0 for n in value.values()),code+'_NONNEGATIVE_INTS')
    return dict(value)

def sum_vectors(keys,*rows):
    return {k:sum(row.get(k,0)for row in rows)for k in keys}

def residual_from_first_original(raw):
    """Exact original input required; an edited clone cannot become authority."""
    need(type(raw)is bytes and hashlib.sha256(raw).hexdigest()==FIRST_LEDGER_SHA,'ORIGINAL_LEDGER_SHA')
    state=json.loads(raw)
    need(state['format']=='aeris-metadata-budget'and state['version']==3,'SCHEMA')
    need(state['phase']=='FAILURE_DRAIN'and state['closed']is False and state['failed']is not None,'FAILED_NOT_NORMAL_CLOSED')
    need(state['releaseEscrow']['release']==FIRST_CANDIDATE and state['releaseEscrow']['slot']=='m4701','EXACT_PREDECESSOR')
    initial=state['envelope']['owners'];keys=tuple(sorted(initial))
    initial=vector(initial,keys,'INITIAL');general=vector(state['remaining'],keys,'GENERAL')
    normal=state['normalReserve'];cleanup=state['normalCleanupReserve']
    for row in(normal,cleanup):
        need(type(row)is dict and set(row)<=set(keys)and all(type(n)is int and n>=0 for n in row.values()),'TAGGED_VECTOR')
    need(state['inFlight']=={FIRST_QUARANTINE:{'external_task':36864}},'EXACT_UNDISCHARGED_QUARANTINE')
    held=sum_vectors(keys,*state['inFlight'].values())
    retained=sum_vectors(keys,general,normal,cleanup,held)
    spent={k:initial[k]-retained[k]for k in keys}
    need(all(n>=0 for n in spent.values())and sum(spent.values())==40960,'NO_REFUND_REGULAR_CONSERVATION')
    need(sum(initial.values())==59506688 and sum(general.values())==58339328,'ORIGINAL_VECTOR_TOTALS')
    need(sum(normal.values())==1024000 and sum(cleanup.values())==65536,'ORIGINAL_PURPOSE_TAGS')
    emergency=state['closureRemaining'];emergency_initial=state['envelope']['shutdownReserveBytes']
    need(emergency==995328 and emergency_initial-emergency==53248,'NO_REFUND_EMERGENCY_CONSERVATION')
    need(state['counters']['campaignRecords']==2 and state['counters']['diagnosticChildren']==1 and state['failureRecords']==2 and state['writes']==17,'COUNTERS_CARRIED_NOT_REINITIALIZED')
    return {'format':'aeris-handoff-residual-model','version':1,
        'scope':'READ_ONLY_PLANNING_NOT_CAPABILITY','actorAuthority':False,
        'originalLedgerSHA256':FIRST_LEDGER_SHA,'predecessorCandidate':FIRST_CANDIDATE,
        'general':general,'normalPurposeHolds':dict(normal),'cleanupPurposeHolds':dict(cleanup),
        'quarantine':copy.deepcopy(state['inFlight']),'spentByOwner':spent,
        'regularInitial':sum(initial.values()),'regularRetained':sum(retained.values()),
        'emergencyInitial':emergency_initial,'emergencyRemaining':emergency,
        'emergencySpent':emergency_initial-emergency,
        'closingSubcaps':dict(state['closingOwners']),
        'roleLocalCounters':dict(state['counters']),'failureRecords':state['failureRecords'],
        'writes':state['writes'],'fileHighWater':dict(state['fileHighWater'])}


def residual_from_original(raw, first, registry, registry_head):
    """Join both failed ledgers and the completed original R1 handoff."""
    need(type(raw) is bytes and hashlib.sha256(raw).hexdigest() == LEDGER_SHA,
         'M4801_ORIGINAL_LEDGER_SHA')
    state = json.loads(raw)
    need(state['format'] == 'aeris-metadata-budget' and state['version'] == 3
         and state['phase'] == 'FAILURE_DRAIN' and state['closed'] is False
         and state['failed'] == 'ValueError:FRESH_OWNER_FRESH_SLOT_AND_CAPS'
         and state['mockOnly'] is False, 'M4801_PRE_GUARDIAN_FAILURE')
    binding = registry['binding']
    need(registry_head == PRIOR_REGISTRY_HEAD and registry['residual'] == first
         and binding['predecessorLedgerSHA256'] == FIRST_LEDGER_SHA
         and binding['candidate'] == CANDIDATE and binding['source'] == state['sourceIdentity'],
         'M4801_PREDECESSOR_CHAIN')
    need(state['handoffLineage'] == {
        'version': 1, 'epoch': registry['epoch'], 'registrySHA256': registry_head,
        'predecessorLedgerSHA256': FIRST_LEDGER_SHA, 'quarantine': first['quarantine'],
        'oldSpentRegularBytes': 40960, 'oldSpentEmergencyBytes': 53248,
        'registrySpentCampaignBytes': 24576, 'oldWrites': 17, 'oldFailureRecords': 2,
    }, 'M4801_UNCHANGED_ORIGINAL_LINEAGE')
    need(state['releaseEscrow']['release'] == CANDIDATE
         and state['releaseEscrow']['slot'] == 'm4801'
         and state['inFlight'] == {k: v for k, v in QUARANTINE.items() if k != FIRST_QUARANTINE}
         and set(state['leaseActors']) == set(state['inFlight'])
         and all(row['childPID'] is None for row in state['leaseActors'].values()),
         'M4801_QUARANTINED_LEASES')
    keys = tuple(sorted(first['general']))
    initial = vector(state['envelope']['owners'], keys, 'INITIAL')
    general = vector(state['remaining'], keys, 'GENERAL')
    normal = state['normalReserve']
    cleanup = state['normalCleanupReserve']
    need(normal == first['normalPurposeHolds'] and cleanup == first['cleanupPurposeHolds'],
         'M4801_SAME_PURPOSE_HOLDS')
    held = sum_vectors(keys, *QUARANTINE.values())
    retained = sum_vectors(keys, general, normal, cleanup, held)
    spent = {owner: initial[owner] - retained[owner] for owner in keys}
    need(all(general[k] <= first['general'][k] and spent[k] >= first['spentByOwner'][k]
             for k in keys) and sum(spent.values()) == 94208 and sum(initial.values()) == 59506688,
         'M4801_REGULAR_NO_REFUND')
    emergency = state['closureRemaining']
    emergency_initial = state['envelope']['shutdownReserveBytes']
    need(emergency == 987136 and emergency_initial - emergency == 61440
         and all(n <= first['closingSubcaps'][k] for k, n in state['closingOwners'].items()),
         'M4801_EMERGENCY_NO_REFUND')
    need(state['writes'] == 24 and state['failureRecords'] == 4
         and state['counters']['diagnosticChildren'] == first['roleLocalCounters']['diagnosticChildren'],
         'M4801_COUNTERS_CARRIED_NO_GUARDIAN')
    return {
        'format': 'aeris-handoff-residual-model', 'version': 2,
        'scope': 'READ_ONLY_PLANNING_NOT_CAPABILITY', 'actorAuthority': False,
        'originalLedgerSHA256': LEDGER_SHA, 'predecessorCandidate': CANDIDATE,
        'priorRegistrySHA256': registry_head, 'priorLedgerSHA256': FIRST_LEDGER_SHA,
        'general': general, 'normalPurposeHolds': dict(normal), 'cleanupPurposeHolds': dict(cleanup),
        'quarantine': copy.deepcopy(QUARANTINE), 'spentByOwner': spent,
        'regularInitial': sum(initial.values()), 'regularRetained': sum(retained.values()),
        'emergencyInitial': emergency_initial, 'emergencyRemaining': emergency,
        'emergencySpent': emergency_initial - emergency,
        'closingSubcaps': dict(state['closingOwners']), 'roleLocalCounters': dict(state['counters']),
        'failureRecords': state['failureRecords'], 'writes': state['writes'],
        'fileHighWater': dict(state['fileHighWater']),
    }

def same_purpose_requirement(model,owner,gross,*,normal,cleanup):
    """Tagged holds lower only the SAME purpose's free-money requirement.

    A negative free amount, changed tag, or borrowing another owner is refused.
    The output is a capacity calculation, not a transfer/admission decision.
    """
    need(type(gross)is int and gross>=0 and type(normal)is int and type(cleanup)is int and normal>=0 and cleanup>=0,'TYPED_SOURCE_REQUIREMENT')
    need(normal<=model['normalPurposeHolds'].get(owner,0)and cleanup<=model['cleanupPurposeHolds'].get(owner,0),'NO_TAG_REPURPOSE_OR_GROWTH')
    net=max(0,gross-normal-cleanup);available=model['general'][owner]
    return {'owner':owner,'grossBytes':gross,'samePurposeNormalBytes':normal,
        'samePurposeCleanupBytes':cleanup,'netGeneralRequiredBytes':net,
        'generalAvailableBytes':available,'marginBytes':available-net,
        'capacityFits':available>=net,'actorAuthority':False}

def failure_tail(model,*,phase,pre_funded=(),emergency=()):
    """Publish exact phase obligations, never sum unrelated owners as credit.

    Each tuple is (owner, physical bytes, source call site).  Pre-funded data
    entries describe required live leases, NOT the quarantined old lease.  A
    requested emergency overrun remains a visible blocker; no automatic reroute.
    """
    need(phase in('PRE_ACTOR','ACTIVE_CAPTURE','FAILED_DATA_DRAIN','CORE_TERMINAL'),'PHASE')
    need(all(type(row)is tuple and len(row)==3 and type(row[1])is int and row[1]>=0 and type(row[2])is str and row[2]for row in(*pre_funded,*emergency)),'TAIL_SOURCE_TUPLES')
    allocated={};blockers=[]
    for owner,n,site in emergency:
        allocated[owner]=allocated.get(owner,0)+n
        if allocated[owner]>model['closingSubcaps'].get(owner,0):blockers.append('EMERGENCY_SUBCAP:'+owner+':'+site)
    if sum(allocated.values())>model['emergencyRemaining']:blockers.append('EMERGENCY_GLOBAL_RESIDUAL')
    return {'phase':phase,'preFundedRequirements':[{'owner':o,'bytes':n,'callsite':s,'requiresLiveOriginalLease':True}for o,n,s in pre_funded],
        'emergencyRequirements':[{'owner':o,'bytes':n,'callsite':s}for o,n,s in emergency],
        'emergencyAllocatedBytes':sum(allocated.values()),'blockers':blockers,
        'capacityFits':not blockers,'originalQuarantineReusable':False,
        'runtimeImplemented':False,'actorAuthority':False,'normalWorkloadQualified':False}

def ledger_headroom(*,ordinary_state_bytes,original_terminal_bytes,entry_overhead_bytes,pending_copy=True):
    """Exact serialized bounds must be supplied by the source contract.

    This deliberately refuses an unknown source ceiling; current observed size
    is not a proof of the largest future ledger. No compression ratio assumed.
    """
    for n in(ordinary_state_bytes,original_terminal_bytes,entry_overhead_bytes):
        need(type(n)is int and n>=0,'FINITE_LEDGER_BOUND_REQUIRED')
    final=ordinary_state_bytes+original_terminal_bytes+entry_overhead_bytes
    return {'ledgerLogicalBytes':final,'ledgerMaximumBytes':65536,
        'pendingAndOriginalMaximumBytes':2*65536 if pending_copy else 65536,
        'fits':final<=65536,'ordinaryStateMaximumBytes':65536-original_terminal_bytes-entry_overhead_bytes,
        'sourceBoundQualified':False,'actorAuthority':False}
