"""One source-pinned failed-owner handoff. Read originals; never close or refund them."""
from copy import deepcopy
import hashlib,json,os,stat
from pathlib import Path


def need(value,reason):
 if not value:raise ValueError('FAILED_OWNER_'+reason)

def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def proof():return json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-previous-proof.json'))

def original(repo,name,expected):
 from .handoff_registry import _read
 path=repo/name
 need(not any(x.is_symlink()for x in(path,*path.parents)),'NO_ALIAS')
 before=path.stat();raw=_read(path,max(1,expected['bytes']))
 need(stat.S_ISREG(before.st_mode)and before.st_nlink==1 and before.st_size==expected['bytes']and stat.S_IMODE(before.st_mode)==expected['mode']and sha(raw)==expected['sha256'],'ORIGINAL_BYTES:'+name)
 return raw

def predecessor(base,manifest,sponsor):
 from .paths import repository
 from .metadata_campaign import Escrow
 from .handoff_registry import _read_registry
 p=proof();repo=repository();old_raw,old_head,old_pids=sponsor
 need(sha(old_raw)==p['sponsorLedgerSHA256']and old_head==p['sponsorEscrowSHA256'],'SPONSOR_LINEAGE')
 frozen={name:original(repo,name,row)for name,row in p['files'].items()}
 raw=frozen[p['ledgerPath']];state=json.loads(raw)
 need(sha(raw)==p['failedLedgerSHA256']and state['sourceIdentity']==p['sourceIdentity']and state['rootPID']==p['rootPID']and state['mockOnly']is False and state['phase']=='FAILURE_DRAIN'and state['closed']is False and state['failed']=='ValueError:CAMPAIGN_SELECTED_ATTEMPT_SOURCE_BOUND','FAILED_LEDGER_SOURCE_PHASE')
 plan=json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-previous-plan.json'))
 escrow,head,count=Escrow(repo/plan['metadataRoot'],p['candidateSHA256'],plan).read()
 need(head==p['escrowSHA256']and count==2 and escrow['completed']==0 and escrow['active']['slot']=='m5301'and escrow['active']['ownerPID']==p['rootPID']and escrow['sourceIdentity']==state['sourceIdentity']and escrow['remaining']==state['releaseEscrow']['remaining'],'ACTIVE_ESCROW')
 record,registry_head=_read_registry(repo/p['registryPath'],selected_slots=tuple(row['slot']for row in plan['steps']))
 need(registry_head==state['handoffLineage']['registrySHA256']and record['binding']['source']==state['sourceIdentity']and record['binding']['candidate']==p['candidateSHA256'],'REGISTRY_JOIN')
 terminal=json.loads(frozen[p['terminalPath']]);capture=json.loads(frozen[p['captureTerminalPath']])
 need(terminal['primaryFailure']=='CAMPAIGN_SELECTED_ATTEMPT_SOURCE_BOUND'and terminal['APStarted']is False and terminal['normalCompletedClosureClaimed']is False and terminal['commandRoot']is None and capture['rootPID']==p['rootPID']and capture['controllerPID']==p['controllerPID']and capture['rootExit']==1 and capture['captureComplete']is True and capture['candidateSHA256']==p['candidateSHA256'],'COMPLETE_FAILURE_NO_NORMAL_CLOSURE')
 need(not any(state['counters'][k]for k in('bootstraps','cases','children','commands','observerEpochs')),'BEFORE_ACTOR_COUNTERS')
 need(all(row['childPID']is None and row['parentPID']==p['rootPID']for row in state['leaseActors'].values()),'NO_CHILD_LEASE')
 pids=set(old_pids)|{p['rootPID'],p['controllerPID']}
 for row in state['leaseActors'].values():pids.add(row['parentPID'])
 for pid in pids:
  need(type(pid)is int and pid>1,'PID_SHAPE')
  if prior_boot_source(pid,repo/p['ledgerPath'],p['failedLedgerSHA256']):continue
  try:os.kill(pid,0)
  except ProcessLookupError:continue
  raise ValueError('FAILED_OWNER_PRODUCER_STILL_PRESENT')
 return raw,head,sorted(pids)

def handoff_owner(raw,head,registry_charge):
 p=proof();need(sha(raw)==p['failedLedgerSHA256']and head==p['escrowSHA256'],'HANDOFF_ORIGINAL_JOIN')
 state=json.loads(raw);prefix=p['quarantinePrefix']
 need(not set(prefix)&set(state['inFlight']),'QUARANTINE_DISJOINT')
 quarantine={**deepcopy(prefix),**deepcopy(state['inFlight'])}
 total=sum(sum(v.values())for v in quarantine.values())
 need(len(quarantine)==8 and total==1400832 and sha(canonical(quarantine))==p['quarantineSHA256'],'ALL_OLD_AND_NEW_LEASES_HELD')
 owner={k:deepcopy(state[k])for k in('remaining','normalReserve','normalCleanupReserve','closureRemaining','closingOwners')}
 owner['remaining']['campaign']-=registry_charge
 need(owner['remaining']['campaign']>=0,'REGISTRY_DEBIT')
 owner.update(inFlight=quarantine,phase='LIVE')
 lineage={'version':3,'ledgerSHA256':p['failedLedgerSHA256'],'escrowSHA256':head,'quarantineSHA256':p['quarantineSHA256'],'quarantineCount':8,'quarantineBytes':total,'refundBytes':0,
          'historicalCounters':deepcopy(state['counters']),'counterOriginLedgerSHA256':p['failedLedgerSHA256'],'activeCountersScope':'NEW_DECLARED_ROLE_SAME_LIMITS_AS_CONTINUATION'}
 return owner,lineage

from polygon_capsule import prior_boot_source
