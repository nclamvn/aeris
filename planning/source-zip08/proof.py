"""Preserve and verify the real m5701 failure as the sole immediate predecessor."""
import hashlib,json,sys
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/lock-contract07'))
from sealed_selection import selection,PIN
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
with selection()as(base,s):
 oldproof=json.loads(s['aeris_runtime/assets/failed-owner-proof.json']);oldplan=json.loads(s['aeris_runtime/assets/failed-owner-plan.json']);plan=json.loads(s['aeris_runtime/assets/integrated-release.json'])
 case=REPO/'evidence/betarc01/m5701';ledger=case/'metadata-budget/metadata-ledger.json';raw=ledger.read_bytes();state=json.loads(raw);files=dict(json.loads((REPO/'planning/lock-contract07/integrity.json').read_text())['failureEvidenceFiles'])
 for root in(Path(state['releaseEscrow']['root']),REPO/'evidence/betarc01/reports/lock-contract07-ownership'):
  for p in root.rglob('*'):
   if p.is_file():files[str(p.relative_to(REPO))]={'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'mode':p.stat().st_mode&511}
 for n,row in files.items():assert sha((REPO/n).read_bytes())==row['sha256']and(REPO/n).stat().st_nlink==1
 capturePath='evidence/betarc01/reports/lock-contract07-supervisor.terminal';cap=json.loads((REPO/capturePath).read_text());term=json.loads((case/'reports/owner-terminal.json').read_text())
 from aeris_runtime.metadata_campaign import Escrow
 _,head,count=Escrow(Path(state['releaseEscrow']['root']),PIN,plan).read();assert count==2
 prefix={**oldproof['quarantinePrefix'],**json.loads((REPO/oldproof['ledgerPath']).read_text())['inFlight']};allheld={**prefix,**state['inFlight']};assert len(allheld)==20 and sum(sum(v.values())for v in allheld.values())==2920704
 proof={'retained':oldproof,'retainedPlan':oldplan,'candidateSHA256':PIN,'prefix':'lock-contract07','slot':'m5701','sourceIdentity':state['sourceIdentity'],'rootPID':state['rootPID'],'controllerPID':cap['controllerPID'],'files':files,'ledgerPath':str(ledger.relative_to(REPO)),'failedLedgerSHA256':sha(raw),'terminalPath':'evidence/betarc01/m5701/reports/owner-terminal.json','captureTerminalPath':capturePath,'registryPath':'evidence/betarc01/reports/lock-contract07-ownership','diagnosticClosePath':'evidence/betarc01/m5701/'+term['guardianProcessClosurePath'],'escrowSHA256':head,'sponsorLedgerSHA256':oldproof['failedLedgerSHA256'],'sponsorEscrowSHA256':oldproof['escrowSHA256'],'quarantinePrefix':prefix,'quarantineCount':20,'quarantineBytes':2920704,'quarantineSHA256':sha(canonical(allheld)),'primaryFailure':term['primaryFailure'],'originalFailure':state['failed'],'refundBytes':0}
 out=AREA/'source';(out/'assets').mkdir(exist_ok=True);(out/'assets/failed-owner-proof.json').write_bytes(canonical(proof));(out/'assets/failed-owner-plan.json').write_bytes(canonical(plan))
 (out/'failed_owner.py').write_text((AREA/'retained_owner.txt').read_text()+'\n'+(AREA/'current_owner.py').read_text())
 for p in out.glob('*.py'):compile(p.read_bytes(),str(p),'exec',dont_inherit=True)
 (AREA/'source-pins.json').write_text(json.dumps({str(p.relative_to(out)):{'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}for p in out.rglob('*')if p.is_file()},sort_keys=True,indent=2)+'\n')
 print(json.dumps({'status':'SOURCE_FAILURE_PROOF_PREPARED','files':len(files),'heldLeases':20,'heldLeaseBytes':2920704,'proofLogicalBytes':len(canonical(proof))}))
