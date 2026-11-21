"""Read sealed predecessors; generate evidence-bound assets without actor or ledger writes."""
from pathlib import Path
import json,hashlib,sys,stat
A=Path(__file__).resolve().parent;R=A.parents[1]
sys.path.insert(0,str(R/'planning/native-e2e01r4'))
from sealed_selection import selection
sha=lambda b:hashlib.sha256(b).hexdigest()
canonical=lambda v:(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
with selection()as(base,s):
 from aeris_runtime import failed_owner as failed
 from aeris_runtime.integrated_release import config
 from aeris_runtime.metadata_campaign import Escrow
 from aeris_runtime.handoff_registry import _read_registry
 oldp=json.loads(s['aeris_runtime/assets/native-failure-proof.json']);oldplan=json.loads(s['aeris_runtime/assets/native-failure-plan.json'])
 prior=(R/oldp['ledgerPath']).read_bytes();prefix,lineage=failed.handoff_owner(prior,oldp['escrowSHA256'],0)
 slot='m7001';case=R/'evidence/betarc01'/slot;ledger=case/'metadata-budget/metadata-ledger.json';raw=ledger.read_bytes();state=json.loads(raw)
 plan=config();active,head,count=Escrow(R/plan['metadataRoot'],'e23325f97829dc4905fce3f7f60d4a6b20fcb32083ea1b9e0367f3e3afa85e69',plan).read();assert count==2
 registry=R/'evidence/betarc01/reports/native-e2e01r4-ownership';record,rhead=_read_registry(registry,selected_slots=tuple(x['slot']for x in plan['steps']))
 capture=R/'evidence/betarc01/reports/native-e2e01r4-supervisor.terminal';cap=json.loads(capture.read_bytes());terminal=case/'reports/owner-terminal.json';term=json.loads(terminal.read_bytes())
 files={}
 paths=[p for root in(case,R/plan['metadataRoot'],registry)for p in root.rglob('*')if p.is_file()or p.is_symlink()]
 paths += [capture.with_suffix('.'+n)for n in('control','stdout','stderr','terminal')]
 for p in paths:
  st=p.lstat();assert stat.S_ISREG(st.st_mode);body=p.read_bytes();files[str(p.relative_to(R))]=dict(bytes=len(body),mode=stat.S_IMODE(st.st_mode),sha256=sha(body))
 pids={state['rootPID'],cap['controllerPID']}
 for row in state['leaseActors'].values():pids.update(x for x in(row['parentPID'],row['childPID'])if x is not None)
 assert not set(prefix['inFlight'])&set(state['inFlight']);q={**prefix['inFlight'],**state['inFlight']}
 p=dict(version=1,slot=slot,prefix='native-e2e01r4',candidateSHA256=cap['candidateSHA256'],sourceIdentity=state['sourceIdentity'],failure=state['failed'],primaryFailure=term['primaryFailure'],expectedCounters=state['counters'],ledgerPath=str(ledger.relative_to(R)),failedLedgerSHA256=sha(raw),escrowSHA256=head,registryPath=str(registry.relative_to(R)),registrySHA256=rhead,terminalPath=str(terminal.relative_to(R)),captureTerminalPath=str(capture.relative_to(R)),rootPID=state['rootPID'],controllerPID=cap['controllerPID'],pids=sorted(pids),files=files,previousLedgerPath=oldp['ledgerPath'],previousLedgerSHA256=oldp['failedLedgerSHA256'],previousEscrowSHA256=oldp['escrowSHA256'],quarantineCount=len(q),quarantineBytes=sum(sum(v.values())for v in q.values()),quarantineSHA256=sha(canonical(q)),refundBytes=0,ActivityOpened=False,SDKStopIsOnlyCleanupNotQualification=True,normalAcceptance=False)
 # Canonical runtime helper does not append a newline; use its exact digest.
 p['quarantineSHA256']=failed.sha(failed.canonical(q));oldp['primaryFailure']='FRESH_INSTALL_EXACT_CANDIDATE_APK_PATH'
 assert p['quarantineCount']==45
 (A/'failure-chain.json').write_bytes(canonical([dict(proof=oldp,plan=oldplan),dict(proof=p,plan=plan)]))
 print(json.dumps(dict(status='READ_ONLY_CHAIN_PREPARED_NO_AUTHORITY',cases=2,quarantineCount=len(q),quarantineBytes=p['quarantineBytes'],latestEscrowSHA256=head,latestRegistrySHA256=rhead,files=len(files))))
