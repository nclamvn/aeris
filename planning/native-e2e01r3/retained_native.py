def proof():
 return json.loads(__loader__.asset('aeris_runtime/assets/native-failure-proof.json'))

def current_plan():
 return json.loads(__loader__.asset('aeris_runtime/assets/native-failure-plan.json'))

def predecessor(base,manifest,sponsor):
 from .paths import repository
 from .metadata_campaign import Escrow
 from .handoff_registry import _read_registry
 from .product_runtime import resolve_guardian_failure_locator
 p=proof();need(p['version']==1 and p['refundBytes']==0 and p['ActivityOpened']is False and p['SDKStopIsOnlyCleanupNotQualification']is True,'NATIVE_R2_PROOF_SCOPE_NO_CREDIT');repo=repository();prior,prior_head,oldpids=predecessor_before_r2(base,manifest,sponsor)
 need(sha(prior)==p['previousLedgerSHA256']and prior_head==p['previousEscrowSHA256'],'NATIVE_R2_SPONSOR_CHAIN')
 frozen={name:original(repo,name,row)for name,row in p['files'].items()}
 raw=frozen[p['ledgerPath']];state=json.loads(raw)
 need(sha(raw)==p['failedLedgerSHA256']and state['phase']=='FAILURE_DRAIN'and state['closed']is False and state['mockOnly']is False and state['failed']==p['failure']and state['sourceIdentity']==p['sourceIdentity']and state['rootPID']==p['rootPID'],'NATIVE_R2_EXACT_FAILED_STATE')
 need(state['counters']==p['expectedCounters']and state['counters']['bootstraps']==state['counters']['children']==state['counters']['observerEpochs']==0 and state['counters']['commands']==8,'NATIVE_R2_BEFORE_INSTALL_ACTIVITY_AND_AP')
 plan=current_plan();active,head,count=Escrow(repo/plan['metadataRoot'],p['candidateSHA256'],plan).read()
 need(count==2 and head==p['escrowSHA256']and active['completed']==0 and active['active']['slot']==p['slot']and active['active']['ownerPID']==p['rootPID']and active['remaining']==state['releaseEscrow']['remaining']and active['sourceIdentity']==p['sourceIdentity'],'NATIVE_R2_EXACT_ESCROW')
 record,rhead=_read_registry(repo/p['registryPath'],selected_slots=tuple(r['slot']for r in plan['steps']))
 need(rhead==p['registrySHA256']==state['handoffLineage']['registrySHA256']and record['binding']['source']==p['sourceIdentity']and record['binding']['candidate']==p['candidateSHA256'],'NATIVE_R2_EXACT_REGISTRY')
 terminal=json.loads(frozen[p['terminalPath']]);capture=json.loads(frozen[p['captureTerminalPath']]);case=(repo/p['ledgerPath']).parents[1]
 need(terminal['primaryFailure']=='FRESH_INSTALL_EXACT_CANDIDATE_APK_PATH'and terminal['APStarted']is False and terminal['flightAcceptance']is False and terminal['normalCompletedClosureClaimed']is False and terminal['finalOriginalUIRef']is None,'NATIVE_R2_FAILURE_NOT_NATIVE_ACCEPTANCE')
 need(capture['rootPID']==p['rootPID']and capture['controllerPID']==p['controllerPID']and capture['captureComplete']is True and capture['rootExit']==1 and capture['candidateSHA256']==p['candidateSHA256'],'NATIVE_R2_ROOT_CAPTURE_COMPLETE')
 for kind in('stdout','stderr'):
  ref=capture['raw'][kind];name=p['captureTerminalPath'].removesuffix('.terminal')+'.'+kind
  need(ref['offset']==0 and sha(frozen[name])==ref['sha256']and len(frozen[name])==ref['bytes'],'NATIVE_R2_CAPTURE_BYTES')
 ref,body=resolve_guardian_failure_locator(case,terminal['guardianFailureClosureLocator'],expected_source=p['sourceIdentity'],expected_candidate=p['candidateSHA256']);close=json.loads(body)
 need(close['APStarted']is False and close['flightCommands']==0 and close['exceptionalPhysicalDisposal']is True and close['SDKStop']['SDKExit']==0 and close['flightAcceptance']is False,'NATIVE_R2_SDK_DISPOSAL_ONLY')
 process=json.loads(frozen[str((case/terminal['guardianProcessClosureRef']['path']).relative_to(repo))])
 need(process['exit']==1 and process['noAuthorityDischarge']is True and process['leaseReleased']is False and process['normalCloseQualified']is False,'NATIVE_R2_UNRELEASED_DIAGNOSTIC_LEASE')
 newpids={p['rootPID'],p['controllerPID']}
 for row in state['leaseActors'].values():newpids.update(v for v in(row['parentPID'],row['childPID'])if v is not None)
 need(newpids==set(p['pids']),'NATIVE_R2_EXACT_PRODUCER_SET')
 for pid in newpids:
  need(type(pid)is int and pid>1,'NATIVE_R2_PID_TYPE')
  try:os.kill(pid,0)
  except ProcessLookupError:continue
  raise ValueError('NATIVE_R2_PRODUCER_PRESENT_NO_REENROLLMENT')
 for root in(case,repo/plan['metadataRoot'],repo/p['registryPath']):
  names={str(q.relative_to(repo))for q in root.rglob('*')if q.is_file()or q.is_symlink()}
  need(names=={n for n in p['files']if n.startswith(str(root.relative_to(repo))+'/')},'NATIVE_R2_EXACT_ORIGINAL_MEMBERSHIP')
 return raw,head,sorted(set(oldpids)|newpids)

def handoff_owner(raw,head,registry_charge):
 from .paths import repository
 p=proof();repo=repository();need(sha(raw)==p['failedLedgerSHA256']and head==p['escrowSHA256'],'NATIVE_R2_HANDOFF_ORIGINAL_JOIN')
 old=original(repo,p['previousLedgerPath'],{'sha256':p['previousLedgerSHA256'],'bytes':(repo/p['previousLedgerPath']).stat().st_size,'mode':0o600})
 prefix,lineage=handoff_before_r2(old,p['previousEscrowSHA256'],0);state=json.loads(raw)
 need(not set(prefix['inFlight'])&set(state['inFlight']),'NATIVE_R2_DISJOINT_LEASES')
 quarantine={**deepcopy(prefix['inFlight']),**deepcopy(state['inFlight'])};total=sum(sum(v.values())for v in quarantine.values())
 need(len(quarantine)==p['quarantineCount']==40 and total==p['quarantineBytes']==5752834 and sha(canonical(quarantine))==p['quarantineSHA256'],'NATIVE_R2_ALL_FORTY_LEASES_HELD')
 owner={k:deepcopy(state[k])for k in('remaining','normalReserve','normalCleanupReserve','closureRemaining','closingOwners')}
 owner['remaining']['campaign']-=registry_charge;need(owner['remaining']['campaign']>=0,'NATIVE_R2_REGISTRY_DEBIT');owner.update(inFlight=quarantine,phase='LIVE')
 lineage={'version':3,'ledgerSHA256':p['failedLedgerSHA256'],'escrowSHA256':head,'quarantineSHA256':p['quarantineSHA256'],'quarantineCount':40,'quarantineBytes':total,'refundBytes':0,'historicalCounters':deepcopy(state['counters']),'counterOriginLedgerSHA256':p['failedLedgerSHA256'],'activeCountersScope':'NEW_DECLARED_ROLE_SAME_LIMITS_AS_CONTINUATION'}
 return owner,lineage
