"""Verify the immediate, pre-endpoint failure without releasing its writer claims."""
def proof():return json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-proof.json'))
def current_plan():return json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-plan.json'))

def fence_contract():
 from pathlib import PurePosixPath
 from .paths import repository
 from .handoff_registry import _asset
 from .fence_component import observe_lock
 p=proof();plan=current_plan();home=repository();asset,asset_sha=_asset()
 ledger=PurePosixPath(p['ledgerPath']);root=PurePosixPath(plan['metadataRoot'])
 need(ledger.parts==('evidence','betarc01',p['slot'],'metadata-budget','metadata-ledger.json')
      and root.parts[:2]==('evidence','betarc01')and len(root.parts)==3
      and root.name=='release-runtime-'+p['prefix']and len(plan['steps'])==15
      and plan['steps'][0]['slot']==p['slot'],'FENCE_SOURCE_PREDECESSOR_SCOPE')
 paths=[home/row['path']for row in asset['locks']]
 need(len(paths)==4,'FENCE_FOUR_SOURCE_LOCKS')
 paths += [home/str(ledger.parent/'metadata-ledger.lock'),home/str(root/'lock')]
 records=[observe_lock(path)for path in paths]
 need(records[:4]==asset['locks']and len({(r['dev'],r['ino'])for r in records})==6,'FENCE_EXACT_SIX_SOURCE_IDENTITIES')
 return {'version':1,'predecessorCandidateSHA256':p['candidateSHA256'],
         'predecessorLedgerSHA256':p['failedLedgerSHA256'],'predecessorEscrowSHA256':p['escrowSHA256'],
         'proofSHA256':sha(canonical(p)),'planSHA256':sha(canonical(plan)),
         'assetSHA256':asset_sha,'locks':records}

def predecessor(base,manifest,sponsor):
 from .paths import repository
 from .metadata_campaign import Escrow
 from .handoff_registry import _read_registry
 p=proof();repo=repository();old,oldhead,pids=previous_predecessor(base,manifest,sponsor)
 need(sha(old)==p['sponsorLedgerSHA256']and oldhead==p['sponsorEscrowSHA256'],'G6_SPONSOR_JOIN')
 frozen={name:original(repo,name,row)for name,row in p['files'].items()}
 raw=frozen[p['ledgerPath']];state=json.loads(raw);plan=current_plan()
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
  try:os.kill(pid,0)
  except ProcessLookupError:continue
  raise ValueError('FAILED_OWNER_G6_PRODUCER_STILL_PRESENT')
 return raw,head,sorted(allpids)

def handoff_owner(raw,head,registry_charge):
 p=proof();need(sha(raw)==p['failedLedgerSHA256']and head==p['escrowSHA256'],'G6_HANDOFF_JOIN')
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
