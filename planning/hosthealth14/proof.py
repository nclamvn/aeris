"""Extend the original failed-owner chain to m6201; never refund a lease."""
import hashlib,json,sys
from pathlib import Path
from patch import previous,AREA,REPO
sha=lambda raw:hashlib.sha256(raw).hexdigest()
canonical=lambda value:(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
with previous()as(_,s):
 from aeris_runtime.metadata_campaign import Escrow
 from aeris_runtime.member_pack import read_reference
 old=json.loads(s['aeris_runtime/assets/failed-owner-proof.json']);plan=json.loads(s['aeris_runtime/assets/integrated-release.json']);case=REPO/'evidence/betarc01/m6201';ledger=case/'metadata-budget/metadata-ledger.json';raw=ledger.read_bytes();state=json.loads(raw)
 files=json.loads((AREA/'replay.json').read_text())['originalFiles']
 for n,row in files.items():assert sha((REPO/n).read_bytes())==row['sha256']
 capPath='evidence/betarc01/reports/shortqual12r2-supervisor.terminal';cap=json.loads((REPO/capPath).read_text());term=json.loads((case/'reports/owner-terminal.json').read_text());pin=cap['candidateSHA256'];_,head,count=Escrow(Path(state['releaseEscrow']['root']),pin,plan).read();assert count==2
 older=json.loads((REPO/old['ledgerPath']).read_bytes());prefix={**old['quarantinePrefix'],**older['inFlight']};held={**prefix,**state['inFlight']};assert len(held)==35 and sum(sum(v.values())for v in held.values())==4941826
 closure=json.loads(read_reference(case/'guardian/normal-evidence.pack',state['logicalMemberRefs']['closure.json'],require_sealed=False))
 proof={'lineageParent':old,'lineageParentPlan':old['currentPlan'],'currentPlan':plan,'candidateSHA256':pin,'prefix':'shortqual12r2','slot':'m6201','sourceIdentity':state['sourceIdentity'],'rootPID':state['rootPID'],'controllerPID':cap['controllerPID'],'files':files,'ledgerPath':str(ledger.relative_to(REPO)),'failedLedgerSHA256':sha(raw),'terminalPath':'evidence/betarc01/m6201/reports/owner-terminal.json','captureTerminalPath':capPath,'registryPath':'evidence/betarc01/reports/shortqual12r2-ownership','diagnosticClosePath':'evidence/betarc01/m6201/'+term['guardianProcessClosurePath'],'escrowSHA256':head,'sponsorLedgerSHA256':old['failedLedgerSHA256'],'sponsorEscrowSHA256':old['escrowSHA256'],'quarantinePrefix':prefix,'quarantineCount':35,'quarantineBytes':4941826,'quarantineSHA256':sha(canonical(held)),'primaryFailure':term['primaryFailure'],'originalFailure':state['failed'],'closureFailure':closure['failure'],'SDKStartedThenDisposed':True,'refundBytes':0}
 out=AREA/'source';(out/'assets').mkdir(parents=True,exist_ok=True);(out/'assets/failed-owner-proof.json').write_bytes(canonical(proof))
 t=s['aeris_runtime/failed_owner.py'].decode()
 for name,tail in [('previous_proof',"['retained']['previous']"),('retained_proof',"['retained']"),('retained_plan',"['retainedPlan']")]:
  lines=t.splitlines(keepends=True);hits=[i for i,l in enumerate(lines)if l.startswith('def '+name+'():return ')];assert len(hits)==1;lines[hits[0]]='def '+name+'():return _oldest_epoch()'+tail+'\n';t=''.join(lines)
 t=t.replace("json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-proof.json'))['lineageParent']['lineageParent']['retained']['previousPlan']","_oldest_epoch()['retained']['previousPlan']")
 start=t.index('def predecessor(base,manifest,sponsor):\n');end=t.index('\ndef handoff_owner(',start)
 t=t[:start]+'''def _oldest_epoch():
 p=proof()
 while 'lineageParent'in p:p=p['lineageParent']
 return p
def predecessor(base,manifest,sponsor):
 p=proof();epochs=[(p,current_plan())]
 while 'lineageParent'in p:
  epochs.append((p['lineageParent'],p['lineageParentPlan']));p=p['lineageParent']
 raw,head,pids=retained_predecessor(base,manifest,sponsor)
 for row,plan in reversed(epochs):raw,head,pids=checked_epoch(row,plan,raw,head,pids)
 return raw,head,pids
''' + t[end:]
 assert 'len(plan[\'steps\'])==15'in t;t=t.replace("len(plan['steps'])==15","len(plan['steps'])==6")
 t=t.replace('len(quarantine)==29==','len(quarantine)==35==').replace('total==4079872==','total==4941826==').replace("'quarantineCount':29","'quarantineCount':35").replace('G7_ALL_TWENTY_FOUR_LEASES_HELD','G14_ALL_THIRTY_FIVE_LEASES_HELD')
 compile(t,'failed_owner.py','exec',dont_inherit=True);(out/'failed_owner.py').write_text(t)
 print('Prepared original m6201 proof:',len(files),'files, 35 leases held; no authority')
