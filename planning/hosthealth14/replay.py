"""Cold m6201 trace and all retained bytes: read only, no runtime authority."""
import hashlib,json,os,sys
from pathlib import Path
from patch import previous,selection,AREA,REPO
sha=lambda raw:hashlib.sha256(raw).hexdigest()
with previous()as(base,before):
 from aeris_runtime.ipc_trace10 import decode,correlate
 case=REPO/'evidence/betarc01/m6201'
 c=decode((case/'reports/hosthealth-ipc-client.bin').read_bytes());s=decode((case/'guardian/hosthealth-ipc-server.bin').read_bytes());last=c['rows'][-1];server=s['rows'][-1]
 assert c['header']['firstFailedSequence']==249 and last['flags']['timeout']and last['times']['first_recv']is None
 assert last['metadata']['p']==s['header']['pid']and c['header']['expectedBinding']==s['header']['expectedBinding']
 assert server['metadata']['s']==249 and server['metadata']['n']is None
 assert server['times']['begin']>last['times']['finish']
 joins=correlate(c,s);assert all(r['status']=='EXACT_NONCE_AND_RAW_BYTES_JOINED'for r in joins[:-1])
 state=json.loads((case/'metadata-budget/metadata-ledger.json').read_bytes());old=json.loads(before['aeris_runtime/assets/failed-owner-proof.json']);older=json.loads((REPO/old['ledgerPath']).read_bytes());held={**old['quarantinePrefix'],**older['inFlight']};assert len(held)==29
 assert not set(held)&set(state['inFlight']);held.update(state['inFlight']);assert len(held)==35 and sum(sum(v.values())for v in held.values())==4941826
 with selection()as(_,after):
  unchanged={n:sha(before[n])for n in before if n in after and before[n]==after[n]}
  changes=[n for n in after if before.get(n)!=after[n]];assert changes==['aeris_runtime/inventory.py']
  for n in ('aeris_runtime/host_health.py','aeris_runtime/emulator.py','aeris_runtime/metadata_budget.py','aeris_runtime/failed_owner.py'):assert n in unchanged
 originals={}
 for root in (case,REPO/'evidence/betarc01/release-runtime-shortqual12r2',REPO/'evidence/betarc01/reports/shortqual12r2-ownership'):
  for p in root.rglob('*'):
   if p.is_file():originals[str(p.relative_to(REPO))]={'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'mode':p.stat().st_mode&511}
 for label in ('control','stdout','stderr','terminal'):
  p=REPO/('evidence/betarc01/reports/shortqual12r2-supervisor.'+label);originals[str(p.relative_to(REPO))]={'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'mode':p.stat().st_mode&511}
 report={'status':'PASS_ORIGINAL_REPLAY_NO_AUTHORITY','clientFailedSequence':249,'responseReceived':False,'connectUs':(last['times']['connect_end']-last['times']['connect_begin'])/1000,'serverBeginAfterClientConnectMs':(server['times']['begin']-last['times']['connect_end'])/1e6,'serverBeginAfterClientFailureMs':(server['times']['begin']-last['times']['finish'])/1e6,'pairedOriginalSuccessfulExchanges':len(joins)-1,'historicalGCCause':'NOT_RECORDED_CANNOT_RETROACTIVELY_PROVE','failedLeases':held,'failedLeaseCount':35,'heldBytes':4941826,'failedLeaseRefundBytes':0,'sourceChanges':changes,'unchangedGuardModuleSHAs':unchanged,'originalFiles':originals,'qualification':'NOT_RUN_MOCK_STRESS_GATE_NOT_PASSED'}
 (AREA/'replay.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:report[k]for k in ('status','serverBeginAfterClientConnectMs','failedLeaseCount','heldBytes','sourceChanges')}))
