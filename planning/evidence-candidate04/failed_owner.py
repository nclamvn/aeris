"""Verify the original m5401 failure, preserving every earlier unresolved lease."""
from copy import deepcopy
import json,os
from .failed_owner_previous import original,canonical,sha,need

def proof():return json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-proof.json'))

def predecessor(base,manifest,sponsor):
 from .failed_owner_previous import predecessor as previous
 from .paths import repository
 from .metadata_campaign import Escrow
 from .handoff_registry import _read_registry
 from .member_pack import read_reference
 p=proof();repo=repository();prior,prior_head,pids=previous(base,manifest,sponsor)
 need(sha(prior)==p['sponsorLedgerSHA256']and prior_head==p['sponsorEscrowSHA256'],'R2_SPONSOR_LINEAGE')
 frozen={name:original(repo,name,row)for name,row in p['files'].items()}
 raw=frozen[p['ledgerPath']];state=json.loads(raw)
 need(sha(raw)==p['failedLedgerSHA256']and state['sourceIdentity']==p['sourceIdentity']and state['rootPID']==p['rootPID']and state['mockOnly']is False and state['phase']=='FAILURE_DRAIN'and state['closed']is False and state['failed']=='ValueError:'+p['primaryFailure'],'R2_ORIGINAL_FAILURE_PHASE')
 plan=json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-plan.json'))
 escrow,head,count=Escrow(repo/plan['metadataRoot'],p['candidateSHA256'],plan).read()
 need(count==2 and head==p['escrowSHA256']and escrow['completed']==0 and escrow['active']['slot']=='m5401'and escrow['active']['ownerPID']==p['rootPID']and escrow['sourceIdentity']==state['sourceIdentity']and escrow['remaining']==state['releaseEscrow']['remaining'],'R2_ESCROW_JOIN')
 record,registry_head=_read_registry(repo/p['registryPath'],selected_slots=tuple(r['slot']for r in plan['steps']))
 need(registry_head==state['handoffLineage']['registrySHA256']and record['binding']['source']==state['sourceIdentity']and record['binding']['candidate']==p['candidateSHA256'],'R2_REGISTRY_JOIN')
 terminal=json.loads(frozen[p['terminalPath']]);capture=json.loads(frozen[p['captureTerminalPath']])
 need(terminal['primaryFailure']==p['primaryFailure']and terminal['APStarted']is False and terminal['normalCompletedClosureClaimed']is False and terminal['flightAcceptance']is False and capture['rootPID']==p['rootPID']and capture['controllerPID']==p['controllerPID']and capture['captureComplete']is True and capture['rootExit']==1 and capture['candidateSHA256']==p['candidateSHA256'],'R2_FAILURE_NO_NORMAL_ACCEPTANCE')
 for kind in('stdout','stderr'):
  ref=capture['raw'][kind];name=p['captureTerminalPath'].removesuffix('.terminal')+'.'+kind
  need(ref['offset']==0 and sha(frozen[name])==ref['sha256']and len(frozen[name])==ref['bytes'],'R2_ROOT_CAPTURE_ORIGINAL')
 case=(repo/p['ledgerPath']).parents[1]
 launch=json.loads(read_reference(case/'guardian/normal-evidence.pack',state['logicalMemberRefs']['launch.json'],require_sealed=True))
 closure_ref=state['logicalMemberRefs']['closure.json'];need(closure_ref.get('memberSealed')is True and closure_ref.get('failureOnly')is True,'R2_EXPLICIT_FAILURE_ONLY_REFERENCE')
 closure=json.loads(read_reference(case/'guardian/normal-evidence.pack',closure_ref,require_sealed=False))
 need(closure.get('normalClosureAccepted')is not True and closure.get('failure')is not None,'R2_FAILURE_ONLY_GUARDIAN_CLOSURE')
 need(all(state['counters'][k]==0 for k in('bootstraps','cases','children','commands','observerEpochs')),'R2_BEFORE_NATIVE_AP_COUNTERS')
 allpids=set(pids)|{p['rootPID'],p['controllerPID'],launch['guardianPID'],launch['pid']}
 for row in state['leaseActors'].values():
  allpids.add(row['parentPID'])
  if row['childPID']is not None:allpids.add(row['childPID'])
 for pid in allpids:
  need(type(pid)is int and pid>1,'R2_TYPED_PID')
  try:os.kill(pid,0)
  except ProcessLookupError:continue
  raise ValueError('FAILED_OWNER_R2_PRODUCER_STILL_PRESENT')
 return raw,head,sorted(allpids)

def handoff_owner(raw,head,registry_charge):
 p=proof();need(sha(raw)==p['failedLedgerSHA256']and head==p['escrowSHA256'],'R2_HANDOFF_ORIGINAL_JOIN')
 state=json.loads(raw);prefix=p['quarantinePrefix'];need(not set(prefix)&set(state['inFlight']),'R2_QUARANTINE_DISJOINT')
 quarantine={**deepcopy(prefix),**deepcopy(state['inFlight'])};total=sum(sum(v.values())for v in quarantine.values())
 need(len(quarantine)==14==p['quarantineCount']and total==2285824==p['quarantineBytes']and sha(canonical(quarantine))==p['quarantineSHA256'],'R2_ALL_FOURTEEN_LEASES_HELD')
 owner={k:deepcopy(state[k])for k in('remaining','normalReserve','normalCleanupReserve','closureRemaining','closingOwners')}
 owner['remaining']['campaign']-=registry_charge;need(owner['remaining']['campaign']>=0,'R2_REGISTRY_DEBIT')
 owner.update(inFlight=quarantine,phase='LIVE')
 lineage={'version':3,'ledgerSHA256':p['failedLedgerSHA256'],'escrowSHA256':head,'quarantineSHA256':p['quarantineSHA256'],'quarantineCount':14,'quarantineBytes':total,'refundBytes':0,'historicalCounters':deepcopy(state['counters']),'counterOriginLedgerSHA256':p['failedLedgerSHA256'],'activeCountersScope':'NEW_DECLARED_ROLE_SAME_LIMITS_AS_CONTINUATION'}
 return owner,lineage
