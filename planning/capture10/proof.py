"""Readonly original m5901 proof. Co-locate plan in the SHA-bound proof asset."""
import json,hashlib,sys
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/inventory09'))
from sealed_selection import selection,PIN
sha=lambda raw:hashlib.sha256(raw).hexdigest()
canonical=lambda value:(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
with selection()as(_,source):
 oldproof=json.loads(source['aeris_runtime/assets/failed-owner-proof.json']);oldplan=json.loads(source['aeris_runtime/assets/failed-owner-plan.json']);plan=json.loads(source['aeris_runtime/assets/integrated-release.json'])
 case=REPO/'evidence/betarc01/m5901';ledger=case/'metadata-budget/metadata-ledger.json';raw=ledger.read_bytes();state=json.loads(raw)
 files=dict(json.loads((REPO/'planning/inventory09/integrity.json').read_text())['failureEvidenceFiles'])
 for root in(Path(state['releaseEscrow']['root']),REPO/'evidence/betarc01/reports/inventory09-ownership'):
  for p in root.rglob('*'):
   if p.is_file():files[str(p.relative_to(REPO))]={'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'mode':p.stat().st_mode&511}
 for n,row in files.items():assert sha((REPO/n).read_bytes())==row['sha256']and(REPO/n).stat().st_nlink==1
 capturePath='evidence/betarc01/reports/inventory09-supervisor.terminal';cap=json.loads((REPO/capturePath).read_text());term=json.loads((case/'reports/owner-terminal.json').read_text())
 from aeris_runtime.metadata_campaign import Escrow
 from aeris_runtime.member_pack import read_reference
 _,head,count=Escrow(Path(state['releaseEscrow']['root']),PIN,plan).read();assert count==2
 prefix={**oldproof['quarantinePrefix'],**json.loads((REPO/oldproof['ledgerPath']).read_text())['inFlight']};allheld={**prefix,**state['inFlight']};assert len(allheld)==29 and sum(sum(v.values())for v in allheld.values())==4079872
 closure=json.loads(read_reference(case/'guardian/normal-evidence.pack',state['logicalMemberRefs']['closure.json'],require_sealed=False))
 proof={'lineageParent':oldproof,'lineageParentPlan':oldplan,'currentPlan':plan,'candidateSHA256':PIN,'prefix':'inventory09','slot':'m5901','sourceIdentity':state['sourceIdentity'],'rootPID':state['rootPID'],'controllerPID':cap['controllerPID'],'files':files,'ledgerPath':str(ledger.relative_to(REPO)),'failedLedgerSHA256':sha(raw),'terminalPath':'evidence/betarc01/m5901/reports/owner-terminal.json','captureTerminalPath':capturePath,'registryPath':'evidence/betarc01/reports/inventory09-ownership','diagnosticClosePath':'evidence/betarc01/m5901/'+term['guardianProcessClosurePath'],'escrowSHA256':head,'sponsorLedgerSHA256':oldproof['failedLedgerSHA256'],'sponsorEscrowSHA256':oldproof['escrowSHA256'],'quarantinePrefix':prefix,'quarantineCount':29,'quarantineBytes':4079872,'quarantineSHA256':sha(canonical(allheld)),'primaryFailure':term['primaryFailure'],'originalFailure':state['failed'],'closureFailure':closure['failure'],'SDKStartedThenDisposed':True,'refundBytes':0}
 out=AREA/'source';(out/'assets').mkdir(exist_ok=True);(out/'assets/failed-owner-proof.json').write_bytes(canonical(proof))
 t=source['aeris_runtime/failed_owner.py'].decode()
 t=t.replace("['lineageParent']['retained", "['lineageParent']['lineageParent']['retained")
 old="def current_plan():return json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-plan.json'))"
 assert t.count(old)==1;t=t.replace(old,"def current_plan():return proof()['currentPlan']")
 old=""" raw,head,pids=checked_epoch(p['lineageParent'],p['lineageParentPlan'],raw,head,pids)
 return checked_epoch(p,current_plan(),raw,head,pids)"""
 new=""" raw,head,pids=checked_epoch(p['lineageParent']['lineageParent'],p['lineageParent']['lineageParentPlan'],raw,head,pids)
 raw,head,pids=checked_epoch(p['lineageParent'],p['lineageParentPlan'],raw,head,pids)
 return checked_epoch(p,current_plan(),raw,head,pids)"""
 assert t.count(old)==1;t=t.replace(old,new)
 old=""" need(closure['failure']==p.get('closureFailure',p['originalFailure'])and closure['APStarted']is False and closure['exit']is None
      and closure['SDKStop']is None and closure['flightAcceptance']is False,'G7_NO_SDK_AP_OR_NORMAL_CLOSE')"""
 new=""" need(closure['failure']==p.get('closureFailure',p['originalFailure'])and closure['APStarted']is False and closure['flightAcceptance']is False,'G7_NO_AP_OR_FLIGHT_CLOSE')
 if p.get('SDKStartedThenDisposed')is True:
  stop=closure['SDKStop'];need(closure['exit']==0 and stop['forcedDisposal']is True and stop['requestAttempts']==0 and closure['durablyDrained']is False,'G9_FORCED_FAILURE_DISPOSAL_NOT_NORMAL_SDK_CLOSE')
 else:need(closure['exit']is None and closure['SDKStop']is None,'G7_NO_SDK_OR_NORMAL_CLOSE')"""
 assert t.count(old)==1;t=t.replace(old,new)
 t=t.replace('len(quarantine)==24==', 'len(quarantine)==29==').replace('total==3268864==','total==4079872==').replace("'quarantineCount':24", "'quarantineCount':29")
 compile(t,'failed_owner.py','exec',dont_inherit=True);(out/'failed_owner.py').write_text(t)
 (AREA/'proof-summary.json').write_text(json.dumps({'status':'ORIGINAL_PROOF_PREPARED_NO_RIGHTS','failedLeasesHeld':len(allheld),'heldBytes':4079872,'proofFiles':len(files),'planCoLocated':True,'planBytesSHA256':sha(canonical(plan)),'matchesOldPlanBytes':canonical(plan)==source['aeris_runtime/assets/integrated-release.json'],'refundBytes':0},indent=2)+'\n')
 print('Proof ready',len(files),'files; all 29 leases held')
