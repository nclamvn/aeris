"""Verify failed m5701's pack, source/parent binding and full captured suffixes."""
def proof():return json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-proof.json'))
def current_plan():return json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-plan.json'))
def predecessor(base,manifest,sponsor):
 from .paths import repository
 from .metadata_campaign import Escrow
 from .handoff_registry import _read_registry
 from .member_pack import read_reference
 p=proof();repo=repository();old,prior,pids=retained_predecessor(base,manifest,sponsor)
 need(sha(old)==p['sponsorLedgerSHA256']and prior==p['sponsorEscrowSHA256'],'G7_SPONSOR_JOIN')
 frozen={n:original(repo,n,row)for n,row in p['files'].items()};raw=frozen[p['ledgerPath']];state=json.loads(raw);plan=current_plan()
 need(sha(raw)==p['failedLedgerSHA256']and state['rootPID']==p['rootPID']and state['sourceIdentity']==p['sourceIdentity']
      and state['mockOnly']is False and state['phase']=='FAILURE_DRAIN'and state['closed']is False
      and state['failed']==p['originalFailure'],'G7_ORIGINAL_LEDGER')
 active,head,count=Escrow(repo/plan['metadataRoot'],p['candidateSHA256'],plan).read()
 need(count==2 and head==p['escrowSHA256']and active['completed']==0 and active['active']['slot']==p['slot']
      and active['active']['ownerPID']==p['rootPID']and active['sourceIdentity']==p['sourceIdentity']
      and active['remaining']==state['releaseEscrow']['remaining'],'G7_ESCROW_JOIN')
 registry,rhead=_read_registry(repo/p['registryPath'],selected_slots=tuple(r['slot']for r in plan['steps']))
 need(rhead==state['handoffLineage']['registrySHA256']and registry['binding']['source']==p['sourceIdentity']
      and registry['binding']['candidate']==p['candidateSHA256'],'G7_REGISTRY_JOIN')
 terminal=json.loads(frozen[p['terminalPath']]);cap=json.loads(frozen[p['captureTerminalPath']]);close=json.loads(frozen[p['diagnosticClosePath']]);case=(repo/p['ledgerPath']).parents[1]
 need(cap['rootPID']==p['rootPID']and cap['controllerPID']==p['controllerPID']and cap['captureComplete']is True
      and cap['rootExit']==1 and cap['candidateSHA256']==p['candidateSHA256']and terminal['APStarted']is False
      and terminal['primaryFailure']==p['primaryFailure']and terminal['flightAcceptance']is False
      and terminal['normalCompletedClosureClaimed']is False,'G7_ORIGINAL_ROOT_FAILURE')
 for label,ref in cap['raw'].items():
  data=frozen[p['captureTerminalPath'].removesuffix('.terminal')+'.'+label]
  need(ref['offset']==0 and len(data)==ref['bytes']and sha(data)==ref['sha256'],'G7_ROOT_CAPTURE')
 need(close['exit']==1 and close['leaseReleased']is False and close['noAuthorityDischarge']is True
      and close['normalCloseQualified']is False,'G7_DIAGNOSTIC_FAILED_NO_DISCHARGE')
 for label,ref in close['capture'].items():
  need(ref['captureComplete']is True,'G7_EOF_REQUIRED');prefix=ref['normalPrefixRef']
  data=frozen[str((case/prefix['path']).relative_to(repo))][:prefix['bytes']]
  need(sha(data)==prefix['sha256'],'G7_NORMAL_PREFIX_SHA')
  suffix=ref.get('emergencySuffixRef')
  if suffix:
   extra=frozen[str((case/suffix['path']).relative_to(repo))];need(len(extra)==suffix['bytes']and sha(extra)==suffix['sha256'],'G7_EMERGENCY_SUFFIX_SHA');data+=extra
  need(len(data)==ref['observedBytes']and sha(data)==ref['logicalSHA256'],'G7_FULL_CAPTURE_SHA')
 reference=state['logicalMemberRefs']['closure.json'];need(reference['failureOnly']is True and reference['memberSealed']is True,'G7_FAILURE_ONLY_REFERENCE')
 closure=json.loads(read_reference(case/'guardian/normal-evidence.pack',reference,require_sealed=False))
 need(closure['failure']==p['originalFailure']and closure['APStarted']is False and closure['exit']is None
      and closure['SDKStop']is None and closure['flightAcceptance']is False,'G7_NO_SDK_AP_OR_NORMAL_CLOSE')
 writer=state['memberPackWriter'];need(writer['pid']==close['pid']and writer['parentPID']==p['rootPID']and writer['sourceIdentity']==p['sourceIdentity'],'G7_REAL_GUARDIAN_PARENT_SOURCE')
 allpids=set(pids)|{p['rootPID'],p['controllerPID'],close['pid']}
 worker=closure['health']['powerHelper'];need(worker['physicalClosed']is True and worker['commandProcessGroupGone']is True,'G7_POWER_PHYSICALLY_CLOSED');allpids.add(worker['pid'])
 for row in state['leaseActors'].values():
  allpids.add(row['parentPID'])
  if row['childPID']is not None:allpids.add(row['childPID'])
 for pid in allpids:
  need(type(pid)is int and pid>1,'G7_TYPED_PID')
  try:os.kill(pid,0)
  except ProcessLookupError:continue
  raise ValueError('FAILED_OWNER_G7_PRODUCER_STILL_PRESENT')
 return raw,head,sorted(allpids)

def handoff_owner(raw,head,registry_charge):
 p=proof();need(sha(raw)==p['failedLedgerSHA256']and head==p['escrowSHA256'],'G7_HANDOFF_JOIN');state=json.loads(raw)
 prefix=p['quarantinePrefix'];need(not set(prefix)&set(state['inFlight']),'G7_LEASES_DISJOINT')
 quarantine={**deepcopy(prefix),**deepcopy(state['inFlight'])};total=sum(sum(v.values())for v in quarantine.values())
 need(len(quarantine)==20==p['quarantineCount']and total==2920704==p['quarantineBytes']and sha(canonical(quarantine))==p['quarantineSHA256'],'G7_ALL_TWENTY_LEASES_HELD')
 owner={k:deepcopy(state[k])for k in('remaining','normalReserve','normalCleanupReserve','closureRemaining','closingOwners')}
 owner['remaining']['campaign']-=registry_charge;need(owner['remaining']['campaign']>=0,'G7_REGISTRY_DEBIT');owner.update(inFlight=quarantine,phase='LIVE')
 lineage={'version':3,'ledgerSHA256':p['failedLedgerSHA256'],'escrowSHA256':head,'quarantineSHA256':p['quarantineSHA256'],'quarantineCount':20,'quarantineBytes':total,'refundBytes':0,'historicalCounters':deepcopy(state['counters']),'counterOriginLedgerSHA256':p['failedLedgerSHA256'],'activeCountersScope':'NEW_DECLARED_ROLE_SAME_LIMITS_AS_CONTINUATION'}
 return owner,lineage
