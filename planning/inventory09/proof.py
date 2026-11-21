"""Preserve and verify the real m5701 failure as the sole immediate predecessor."""
import hashlib,json,sys
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/source-zip08'))
from sealed_selection import selection,PIN
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
with selection()as(base,s):
 oldproof=json.loads(s['aeris_runtime/assets/failed-owner-proof.json']);oldplan=json.loads(s['aeris_runtime/assets/failed-owner-plan.json']);plan=json.loads(s['aeris_runtime/assets/integrated-release.json'])
 case=REPO/'evidence/betarc01/m5801';ledger=case/'metadata-budget/metadata-ledger.json';raw=ledger.read_bytes();state=json.loads(raw);files=dict(json.loads((REPO/'planning/source-zip08/integrity.json').read_text())['failureEvidenceFiles'])
 for root in(Path(state['releaseEscrow']['root']),REPO/'evidence/betarc01/reports/source-zip08-ownership'):
  for p in root.rglob('*'):
   if p.is_file():files[str(p.relative_to(REPO))]={'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'mode':p.stat().st_mode&511}
 for n,row in files.items():assert sha((REPO/n).read_bytes())==row['sha256']and(REPO/n).stat().st_nlink==1
 capturePath='evidence/betarc01/reports/source-zip08-supervisor.terminal';cap=json.loads((REPO/capturePath).read_text());term=json.loads((case/'reports/owner-terminal.json').read_text())
 from aeris_runtime.metadata_campaign import Escrow
 _,head,count=Escrow(Path(state['releaseEscrow']['root']),PIN,plan).read();assert count==2
 prefix={**oldproof['quarantinePrefix'],**json.loads((REPO/oldproof['ledgerPath']).read_text())['inFlight']};allheld={**prefix,**state['inFlight']};assert len(allheld)==24 and sum(sum(v.values())for v in allheld.values())==3268864
 proof={'lineageParent':oldproof,'lineageParentPlan':oldplan,'candidateSHA256':PIN,'prefix':'source-zip08','slot':'m5801','sourceIdentity':state['sourceIdentity'],'rootPID':state['rootPID'],'controllerPID':cap['controllerPID'],'files':files,'ledgerPath':str(ledger.relative_to(REPO)),'failedLedgerSHA256':sha(raw),'terminalPath':'evidence/betarc01/m5801/reports/owner-terminal.json','captureTerminalPath':capturePath,'registryPath':'evidence/betarc01/reports/source-zip08-ownership','diagnosticClosePath':'evidence/betarc01/m5801/'+term['guardianProcessClosurePath'],'escrowSHA256':head,'sponsorLedgerSHA256':oldproof['failedLedgerSHA256'],'sponsorEscrowSHA256':oldproof['escrowSHA256'],'quarantinePrefix':prefix,'quarantineCount':24,'quarantineBytes':3268864,'quarantineSHA256':sha(canonical(allheld)),'primaryFailure':term['primaryFailure'],'originalFailure':state['failed'],'refundBytes':0}
 out=AREA/'source';(out/'assets').mkdir(exist_ok=True);(out/'assets/failed-owner-proof.json').write_bytes(canonical(proof));(out/'assets/failed-owner-plan.json').write_bytes(canonical(plan))
 from aeris_runtime.member_pack import read_reference
 closure=json.loads(read_reference(case/'guardian/normal-evidence.pack',state['logicalMemberRefs']['closure.json'],require_sealed=False))
 proof['closureFailure']=closure['failure']
 (out/'assets/failed-owner-proof.json').write_bytes(canonical(proof))
 (out/'failed_owner.py').write_text((AREA/'owner.txt').read_text())
 for p in out.glob('*.py'):compile(p.read_bytes(),str(p),'exec',dont_inherit=True)
 (AREA/'source-pins.json').write_text(json.dumps({str(p.relative_to(out)):{'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}for p in out.rglob('*')if p.is_file()},sort_keys=True,indent=2)+'\n')
 print(json.dumps({'status':'SOURCE_FAILURE_PROOF_PREPARED','files':len(files),'heldLeases':24,'heldLeaseBytes':3268864,'proofLogicalBytes':len(canonical(proof))}))
