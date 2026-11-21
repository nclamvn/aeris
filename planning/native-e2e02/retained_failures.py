def failure_chain():
 rows=json.loads(__loader__.asset('aeris_runtime/assets/native-failure-chain.json'))
 need(type(rows)is list and len(rows)==2,'FRESH_FAILURE_FINITE_CHAIN')
 need(tuple(r['proof']['slot']for r in rows)==('m6801','m7001'),'FRESH_FAILURE_DECLARED_CHAIN')
 return rows

def proof():
 return failure_chain()[-1]['proof']

def current_plan():
 return failure_chain()[-1]['plan']

def _verify_fresh_failure(p,plan,prior,prior_head,oldpids):
 from .paths import repository
 from .metadata_campaign import Escrow
 from .handoff_registry import _read_registry
 from .product_runtime import resolve_guardian_failure_locator
 need(p['version']==1 and p['refundBytes']==0 and p['ActivityOpened']is False and p['SDKStopIsOnlyCleanupNotQualification']is True and p['normalAcceptance']is False,'FRESH_FAILURE_SCOPE_NO_CREDIT');repo=repository()
 need(sha(prior)==p['previousLedgerSHA256']and prior_head==p['previousEscrowSHA256'],'FRESH_FAILURE_SPONSOR_CHAIN')
 frozen={name:original(repo,name,row)for name,row in p['files'].items()};raw=frozen[p['ledgerPath']];state=json.loads(raw)
 need(sha(raw)==p['failedLedgerSHA256']and state['phase']=='FAILURE_DRAIN'and state['closed']is False and state['mockOnly']is False and state['failed']==p['failure']and state['sourceIdentity']==p['sourceIdentity']and state['rootPID']==p['rootPID'],'FRESH_FAILURE_EXACT_STATE')
 need(state['counters']==p['expectedCounters']and state['counters']['bootstraps']==state['counters']['children']==state['counters']['observerEpochs']==0 and state['counters']['commands']==8,'FRESH_FAILURE_BEFORE_INSTALL_ACTIVITY_AP')
 active,head,count=Escrow(repo/plan['metadataRoot'],p['candidateSHA256'],plan).read()
 need(count==2 and head==p['escrowSHA256']and active['completed']==0 and active['active']['slot']==p['slot']and active['active']['ownerPID']==p['rootPID']and active['remaining']==state['releaseEscrow']['remaining']and active['sourceIdentity']==p['sourceIdentity'],'FRESH_FAILURE_EXACT_ESCROW')
 record,rhead=_read_registry(repo/p['registryPath'],selected_slots=tuple(r['slot']for r in plan['steps']))
 need(rhead==p['registrySHA256']==state['handoffLineage']['registrySHA256']and record['binding']['source']==p['sourceIdentity']and record['binding']['candidate']==p['candidateSHA256'],'FRESH_FAILURE_EXACT_REGISTRY')
 terminal=json.loads(frozen[p['terminalPath']]);capture=json.loads(frozen[p['captureTerminalPath']]);case=(repo/p['ledgerPath']).parents[1]
 need(terminal['primaryFailure']==p['primaryFailure']and terminal['APStarted']is False and terminal['flightAcceptance']is False and terminal['normalCompletedClosureClaimed']is False and terminal['finalOriginalUIRef']is None,'FRESH_FAILURE_NOT_ACCEPTANCE')
 need(capture['rootPID']==p['rootPID']and capture['controllerPID']==p['controllerPID']and capture['captureComplete']is True and capture['rootExit']==1 and capture['candidateSHA256']==p['candidateSHA256'],'FRESH_FAILURE_ROOT_CAPTURE_COMPLETE')
 for kind in('stdout','stderr'):
  ref=capture['raw'][kind];name=p['captureTerminalPath'].removesuffix('.terminal')+'.'+kind
  need(ref['offset']==0 and sha(frozen[name])==ref['sha256']and len(frozen[name])==ref['bytes'],'FRESH_FAILURE_CAPTURE_BYTES')
 ref,body=resolve_guardian_failure_locator(case,terminal['guardianFailureClosureLocator'],expected_source=p['sourceIdentity'],expected_candidate=p['candidateSHA256']);close=json.loads(body)
 need(close['APStarted']is False and close['flightCommands']==0 and close['exceptionalPhysicalDisposal']is True and close['SDKStop']['SDKExit']==0 and close['flightAcceptance']is False,'FRESH_FAILURE_SDK_DISPOSAL_ONLY')
 process=json.loads(frozen[str((case/terminal['guardianProcessClosureRef']['path']).relative_to(repo))])
 need(process['exit']==1 and process['noAuthorityDischarge']is True and process['leaseReleased']is False and process['normalCloseQualified']is False,'FRESH_FAILURE_UNRELEASED_LEASE')
 newpids={p['rootPID'],p['controllerPID']}
 for row in state['leaseActors'].values():newpids.update(v for v in(row['parentPID'],row['childPID'])if v is not None)
 need(newpids==set(p['pids']),'FRESH_FAILURE_EXACT_PRODUCERS')
 for pid in newpids:
  need(type(pid)is int and pid>1,'FRESH_FAILURE_PID_TYPE')
  try:os.kill(pid,0)
  except ProcessLookupError:continue
  raise ValueError('FRESH_FAILURE_PRODUCER_PRESENT_NO_REENROLLMENT')
 for root in(case,repo/plan['metadataRoot'],repo/p['registryPath']):
  names={str(q.relative_to(repo))for q in root.rglob('*')if q.is_file()or q.is_symlink()}
  need(names=={n for n in p['files']if n.startswith(str(root.relative_to(repo))+'/')},'FRESH_FAILURE_EXACT_ORIGINAL_MEMBERSHIP')
 return raw,head,sorted(set(oldpids)|newpids)

def predecessor(base,manifest,sponsor):
 raw,head,pids=predecessor_before_r2(base,manifest,sponsor)
 for row in failure_chain():raw,head,pids=_verify_fresh_failure(row['proof'],row['plan'],raw,head,pids)
 return raw,head,pids

def handoff_owner(raw,head,registry_charge):
 from .paths import repository
 repo=repository();rows=failure_chain();first=rows[0]['proof'];last=rows[-1]['proof']
 need(sha(raw)==last['failedLedgerSHA256']and head==last['escrowSHA256'],'FRESH_FAILURE_HANDOFF_ORIGINAL_JOIN')
 old=original(repo,first['previousLedgerPath'],{'sha256':first['previousLedgerSHA256'],'bytes':(repo/first['previousLedgerPath']).stat().st_size,'mode':0o600})
 prefix,lineage=handoff_before_r2(old,first['previousEscrowSHA256'],0);prior=old;prior_head=first['previousEscrowSHA256']
 for row in rows:
  p=row['proof'];need(sha(prior)==p['previousLedgerSHA256']and prior_head==p['previousEscrowSHA256'],'FRESH_FAILURE_HANDOFF_CHAIN')
  current=original(repo,p['ledgerPath'],p['files'][p['ledgerPath']]);state=json.loads(current)
  need(not set(prefix['inFlight'])&set(state['inFlight']),'FRESH_FAILURE_DISJOINT_LEASES')
  quarantine={**deepcopy(prefix['inFlight']),**deepcopy(state['inFlight'])};total=sum(sum(v.values())for v in quarantine.values())
  need(len(quarantine)==p['quarantineCount']and total==p['quarantineBytes']and sha(canonical(quarantine))==p['quarantineSHA256'],'FRESH_FAILURE_ALL_LEASES_HELD')
  prefix={'inFlight':quarantine};prior=current;prior_head=p['escrowSHA256']
 need(prior==raw and len(quarantine)==45,'FRESH_FAILURE_EXACT_FINAL_OWNER')
 owner={k:deepcopy(state[k])for k in('remaining','normalReserve','normalCleanupReserve','closureRemaining','closingOwners')}
 owner['remaining']['campaign']-=registry_charge;need(owner['remaining']['campaign']>=0,'FRESH_FAILURE_REGISTRY_DEBIT');owner.update(inFlight=quarantine,phase='LIVE')
 lineage={'version':4,'ledgerSHA256':last['failedLedgerSHA256'],'escrowSHA256':head,'quarantineSHA256':last['quarantineSHA256'],'quarantineCount':len(quarantine),'quarantineBytes':total,'refundBytes':0,'historicalCounters':deepcopy(state['counters']),'counterOriginLedgerSHA256':last['failedLedgerSHA256'],'activeCountersScope':'NEW_DECLARED_ROLE_SAME_LIMITS_AS_CONTINUATION'}
 return owner,lineage
