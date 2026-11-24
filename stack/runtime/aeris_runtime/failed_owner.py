"""Verify the original m5401 failure, preserving every earlier unresolved lease."""
from copy import deepcopy
import json,os
from .failed_owner_previous import original,canonical,sha,need

def previous_proof():return _oldest_epoch()['retained']['previous']

def previous_predecessor(base,manifest,sponsor):
 from .failed_owner_previous import predecessor as previous
 from .paths import repository
 from .metadata_campaign import Escrow
 from .handoff_registry import _read_registry
 from .member_pack import read_reference
 p=previous_proof();repo=repository();prior,prior_head,pids=previous(base,manifest,sponsor)
 need(sha(prior)==p['sponsorLedgerSHA256']and prior_head==p['sponsorEscrowSHA256'],'R2_SPONSOR_LINEAGE')
 frozen={name:original(repo,name,row)for name,row in p['files'].items()}
 raw=frozen[p['ledgerPath']];state=json.loads(raw)
 need(sha(raw)==p['failedLedgerSHA256']and state['sourceIdentity']==p['sourceIdentity']and state['rootPID']==p['rootPID']and state['mockOnly']is False and state['phase']=='FAILURE_DRAIN'and state['closed']is False and state['failed']=='ValueError:'+p['primaryFailure'],'R2_ORIGINAL_FAILURE_PHASE')
 plan=_oldest_epoch()['retained']['previousPlan']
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
  if prior_boot_source(pid,repo/p['ledgerPath'],p['failedLedgerSHA256']):continue
  try:os.kill(pid,0)
  except ProcessLookupError:continue
  raise ValueError('FAILED_OWNER_R2_PRODUCER_STILL_PRESENT')
 return raw,head,sorted(allpids)

def previous_handoff_owner(raw,head,registry_charge):
 p=previous_proof();need(sha(raw)==p['failedLedgerSHA256']and head==p['escrowSHA256'],'R2_HANDOFF_ORIGINAL_JOIN')
 state=json.loads(raw);prefix=p['quarantinePrefix'];need(not set(prefix)&set(state['inFlight']),'R2_QUARANTINE_DISJOINT')
 quarantine={**deepcopy(prefix),**deepcopy(state['inFlight'])};total=sum(sum(v.values())for v in quarantine.values())
 need(len(quarantine)==14==p['quarantineCount']and total==2285824==p['quarantineBytes']and sha(canonical(quarantine))==p['quarantineSHA256'],'R2_ALL_FOURTEEN_LEASES_HELD')
 owner={k:deepcopy(state[k])for k in('remaining','normalReserve','normalCleanupReserve','closureRemaining','closingOwners')}
 owner['remaining']['campaign']-=registry_charge;need(owner['remaining']['campaign']>=0,'R2_REGISTRY_DEBIT')
 owner.update(inFlight=quarantine,phase='LIVE')
 lineage={'version':3,'ledgerSHA256':p['failedLedgerSHA256'],'escrowSHA256':head,'quarantineSHA256':p['quarantineSHA256'],'quarantineCount':14,'quarantineBytes':total,'refundBytes':0,'historicalCounters':deepcopy(state['counters']),'counterOriginLedgerSHA256':p['failedLedgerSHA256'],'activeCountersScope':'NEW_DECLARED_ROLE_SAME_LIMITS_AS_CONTINUATION'}
 return owner,lineage


def retained_proof():return _oldest_epoch()['retained']
def retained_plan():return _oldest_epoch()['retainedPlan']

def retained_predecessor(base,manifest,sponsor):
 from .paths import repository
 from .metadata_campaign import Escrow
 from .handoff_registry import _read_registry
 p=retained_proof();repo=repository();old,oldhead,pids=previous_predecessor(base,manifest,sponsor)
 need(sha(old)==p['sponsorLedgerSHA256']and oldhead==p['sponsorEscrowSHA256'],'G6_SPONSOR_JOIN')
 frozen={name:original(repo,name,row)for name,row in p['files'].items()}
 raw=frozen[p['ledgerPath']];state=json.loads(raw);plan=retained_plan()
 need(sha(raw)==p['failedLedgerSHA256']and state['rootPID']==p['rootPID']
      and state['sourceIdentity']==p['sourceIdentity']and state['mockOnly']is False
      and state['phase']=='FAILURE_DRAIN'and state['closed']is False
      and state['failed']=='RuntimeError:'+p['primaryFailure'],'G6_ORIGINAL_FAILURE')
 active,head,count=Escrow(repo/plan['metadataRoot'],p['candidateSHA256'],plan).read()
 need(count==2 and head==p['escrowSHA256']and active['completed']==0
      and active['active']['slot']==p['slot']and active['active']['ownerPID']==p['rootPID']
      and active['sourceIdentity']==state['sourceIdentity']
      and active['remaining']==state['releaseEscrow']['remaining'],'G6_ESCROW_JOIN')
 registry,registry_head=_read_registry(repo/p['registryPath'],selected_slots=tuple(r['slot']for r in plan['steps']))
 need(registry_head==state['handoffLineage']['registrySHA256']and registry['binding']['source']==state['sourceIdentity']
      and registry['binding']['candidate']==p['candidateSHA256'],'G6_REGISTRY_JOIN')
 capture=json.loads(frozen[p['captureTerminalPath']]);terminal=json.loads(frozen[p['terminalPath']])
 need(capture['rootPID']==p['rootPID']and capture['controllerPID']==p['controllerPID']
      and capture['captureComplete']is True and capture['rootExit']==1
      and capture['candidateSHA256']==p['candidateSHA256']and terminal['primaryFailure']==p['primaryFailure']
      and terminal['APStarted']is False and terminal['normalCompletedClosureClaimed']is False
      and terminal['flightAcceptance']is False,'G6_FAILED_CAPTURE_AND_NO_ACCEPTANCE')
 for label in('stdout','stderr'):
  ref=capture['raw'][label];data=frozen[p['captureTerminalPath'].removesuffix('.terminal')+'.'+label]
  need(ref['offset']==0 and len(data)==ref['bytes']and sha(data)==ref['sha256'],'G6_ROOT_CAPTURE')
 close=json.loads(frozen[p['diagnosticClosePath']]);case=(repo/p['ledgerPath']).parents[1]
 need(close['exit']==1 and close['leaseReleased']is False and close['normalCloseQualified']is False
      and close['noAuthorityDischarge']is True,'G6_CHILD_NO_RELEASE')
 for label,ref in close['capture'].items():
  need(ref['captureComplete']is True and ref['emergencySuffixRef']is None,'G6_COMPLETE_DIAGNOSTIC')
  data=frozen[str((case/ref['normalPrefixRef']['path']).relative_to(repo))]
  need(len(data)==ref['observedBytes']and sha(data)==ref['logicalSHA256'],'G6_CHILD_CAPTURE')
 need(p['innerFailure'].encode()in frozen[str((case/'diagnostics/guardian-process/stderr').relative_to(repo))]
      and state.get('logicalMemberRefs',{})=={}
      and all(state['counters'][k]==0 for k in('bootstraps','cases','children','commands','observerEpochs')),
      'G6_PRE_ENDPOINT_NO_NORMAL_WRITER')
 allpids=set(pids)|{p['rootPID'],p['controllerPID'],close['pid']}
 for row in state['leaseActors'].values():
  allpids.add(row['parentPID'])
  if row['childPID']is not None:allpids.add(row['childPID'])
 for pid in allpids:
  need(type(pid)is int and pid>1,'G6_TYPED_PID')
  if prior_boot_source(pid,repo/p['ledgerPath'],p['failedLedgerSHA256']):continue
  try:os.kill(pid,0)
  except ProcessLookupError:continue
  raise ValueError('FAILED_OWNER_G6_PRODUCER_STILL_PRESENT')
 return raw,head,sorted(allpids)

def retained_handoff_owner(raw,head,registry_charge):
 p=retained_proof();need(sha(raw)==p['failedLedgerSHA256']and head==p['escrowSHA256'],'G6_HANDOFF_JOIN')
 state=json.loads(raw);prefix=p['quarantinePrefix'];need(not set(prefix)&set(state['inFlight']),'G6_LEASES_DISJOINT')
 quarantine={**deepcopy(prefix),**deepcopy(state['inFlight'])};total=sum(sum(v.values())for v in quarantine.values())
 need(len(quarantine)==16==p['quarantineCount']and total==2560256==p['quarantineBytes']
      and sha(canonical(quarantine))==p['quarantineSHA256'],'G6_ALL_SIXTEEN_LEASES_HELD')
 owner={k:deepcopy(state[k])for k in('remaining','normalReserve','normalCleanupReserve','closureRemaining','closingOwners')}
 owner['remaining']['campaign']-=registry_charge;need(owner['remaining']['campaign']>=0,'G6_REGISTRY_DEBIT')
 owner.update(inFlight=quarantine,phase='LIVE')
 lineage={'version':3,'ledgerSHA256':p['failedLedgerSHA256'],'escrowSHA256':head,
          'quarantineSHA256':p['quarantineSHA256'],'quarantineCount':16,'quarantineBytes':total,
          'refundBytes':0,'historicalCounters':deepcopy(state['counters']),
          'counterOriginLedgerSHA256':p['failedLedgerSHA256'],
          'activeCountersScope':'NEW_DECLARED_ROLE_SAME_LIMITS_AS_CONTINUATION'}
 return owner,lineage

def fence_contract():
 from pathlib import PurePosixPath
 from .paths import repository
 from .handoff_registry import _asset
 from .fence_component import observe_lock
 p=proof();plan=current_plan();home=repository();asset,asset_sha=_asset()
 ledger=PurePosixPath(p['ledgerPath']);root=PurePosixPath(plan['metadataRoot'])
 need(ledger.parts==('evidence','betarc01',p['slot'],'metadata-budget','metadata-ledger.json')
      and root.parts[:2]==('evidence','betarc01')and len(root.parts)==3
      and root.name=='release-runtime-'+p['prefix']and len(plan['steps'])==6
      and plan['steps'][0]['slot']==p['slot'],'FENCE_SOURCE_PREDECESSOR_SCOPE')
 paths=[home/row['path']for row in asset['locks']]
 need(len(paths)==4,'FENCE_FOUR_SOURCE_LOCKS')
 paths += [home/str(ledger.parent/'metadata-ledger.lock'),home/str(root/'lock')]
 records=[observe_lock(path)for path in paths]
 need(records[:4]==__import__('launcher').current_locks(asset['locks'])and len({(r['dev'],r['ino'])for r in records})==6,'FENCE_EXACT_SIX_SOURCE_IDENTITIES')
 return {'version':1,'predecessorCandidateSHA256':p['candidateSHA256'],
         'predecessorLedgerSHA256':p['failedLedgerSHA256'],'predecessorEscrowSHA256':p['escrowSHA256'],
         'proofSHA256':sha(canonical(p)),'planSHA256':sha(canonical(plan)),
         'assetSHA256':asset_sha,'locks':records}


def checked_epoch(p,plan,old,prior,pids):
 from .paths import repository
 from .metadata_campaign import Escrow
 from .handoff_registry import _read_registry
 from .member_pack import read_reference
 repo=repository()
 need(sha(old)==p['sponsorLedgerSHA256']and prior==p['sponsorEscrowSHA256'],'G7_SPONSOR_JOIN')
 frozen={n:original(repo,n,row)for n,row in p['files'].items()};raw=frozen[p['ledgerPath']];state=json.loads(raw)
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
 need(closure['failure']==p.get('closureFailure',p['originalFailure'])and closure['APStarted']is False and closure['flightAcceptance']is False,'G7_NO_AP_OR_FLIGHT_CLOSE')
 if p.get('SDKStartedThenDisposed')is True:
  stop=closure['SDKStop'];need(closure['exit']==0 and stop['forcedDisposal']is True and stop['requestAttempts']==0 and closure['durablyDrained']is False,'G9_FORCED_FAILURE_DISPOSAL_NOT_NORMAL_SDK_CLOSE')
 else:need(closure['exit']is None and closure['SDKStop']is None,'G7_NO_SDK_OR_NORMAL_CLOSE')
 writer=state['memberPackWriter'];need(writer['pid']==close['pid']and writer['parentPID']==p['rootPID']and writer['sourceIdentity']==p['sourceIdentity'],'G7_REAL_GUARDIAN_PARENT_SOURCE')
 allpids=set(pids)|{p['rootPID'],p['controllerPID'],close['pid']}
 worker=closure['health']['powerHelper'];need(worker['physicalClosed']is True and worker['commandProcessGroupGone']is True,'G7_POWER_PHYSICALLY_CLOSED');allpids.add(worker['pid'])
 for row in state['leaseActors'].values():
  allpids.add(row['parentPID'])
  if row['childPID']is not None:allpids.add(row['childPID'])
 for pid in allpids:
  need(type(pid)is int and pid>1,'G7_TYPED_PID')
  if prior_boot_source(pid,repo/p['ledgerPath'],p['failedLedgerSHA256']):continue
  try:os.kill(pid,0)
  except ProcessLookupError:continue
  raise ValueError('FAILED_OWNER_G7_PRODUCER_STILL_PRESENT')
 return raw,head,sorted(allpids)

def legacy_proof():return json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-proof.json'))
def legacy_current_plan():return legacy_proof()['currentPlan']
def _oldest_epoch():
 p=legacy_proof()
 while 'lineageParent'in p:p=p['lineageParent']
 return p
def predecessor_before_r2(base,manifest,sponsor):
 p=legacy_proof();epochs=[(p,legacy_current_plan())]
 while 'lineageParent'in p:
  epochs.append((p['lineageParent'],p['lineageParentPlan']));p=p['lineageParent']
 raw,head,pids=retained_predecessor(base,manifest,sponsor)
 for row,plan in reversed(epochs):raw,head,pids=checked_epoch(row,plan,raw,head,pids)
 return raw,head,pids

def handoff_before_r2(raw,head,registry_charge):
 p=legacy_proof();need(sha(raw)==p['failedLedgerSHA256']and head==p['escrowSHA256'],'G7_HANDOFF_JOIN');state=json.loads(raw)
 prefix=p['quarantinePrefix'];need(not set(prefix)&set(state['inFlight']),'G7_LEASES_DISJOINT')
 quarantine={**deepcopy(prefix),**deepcopy(state['inFlight'])};total=sum(sum(v.values())for v in quarantine.values())
 need(len(quarantine)==35==p['quarantineCount']and total==4941826==p['quarantineBytes']and sha(canonical(quarantine))==p['quarantineSHA256'],'G14_ALL_THIRTY_FIVE_LEASES_HELD')
 owner={k:deepcopy(state[k])for k in('remaining','normalReserve','normalCleanupReserve','closureRemaining','closingOwners')}
 owner['remaining']['campaign']-=registry_charge;need(owner['remaining']['campaign']>=0,'G7_REGISTRY_DEBIT');owner.update(inFlight=quarantine,phase='LIVE')
 lineage={'version':3,'ledgerSHA256':p['failedLedgerSHA256'],'escrowSHA256':head,'quarantineSHA256':p['quarantineSHA256'],'quarantineCount':35,'quarantineBytes':total,'refundBytes':0,'historicalCounters':deepcopy(state['counters']),'counterOriginLedgerSHA256':p['failedLedgerSHA256'],'activeCountersScope':'NEW_DECLARED_ROLE_SAME_LIMITS_AS_CONTINUATION'}
 return owner,lineage

from polygon_capsule import prior_boot_source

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
