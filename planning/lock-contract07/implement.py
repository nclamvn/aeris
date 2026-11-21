"""Derive source-only patch and original m5601 failure proof; no live authority."""
import hashlib,json,sys
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/artifact-storage06'))
from sealed_selection import selection,PIN
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
with selection()as(base,source):
 oldproof=json.loads(source['aeris_runtime/assets/failed-owner-proof.json']);oldplan=json.loads(source['aeris_runtime/assets/failed-owner-plan.json'])
 plan=json.loads(source['aeris_runtime/assets/integrated-release.json']);case=REPO/'evidence/betarc01/m5601';ledger=case/'metadata-budget/metadata-ledger.json';raw=ledger.read_bytes();state=json.loads(raw)
 current=json.loads((REPO/'planning/artifact-storage06/integrity.json').read_text())
 files=dict(current['failureEvidenceFiles'])
 for p in Path(state['releaseEscrow']['root']).rglob('*'):
  if p.is_file():files[str(p.relative_to(REPO))]={'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'mode':p.stat().st_mode&511}
 registry='evidence/betarc01/reports/artifact-storage06-ownership'
 for p in(REPO/registry).rglob('*'):
  if p.is_file():files[str(p.relative_to(REPO))]={'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'mode':p.stat().st_mode&511}
 for name,row in files.items():
  p=REPO/name;assert sha(p.read_bytes())==row['sha256']and p.stat().st_nlink==1
 capturePath='evidence/betarc01/reports/artifact-storage06-supervisor.terminal';capture=json.loads((REPO/capturePath).read_text())
 from aeris_runtime.metadata_campaign import Escrow
 _,head,count=Escrow(Path(state['releaseEscrow']['root']),PIN,plan).read();assert count==2
 prefix={**oldproof['quarantinePrefix'],**json.loads((REPO/oldproof['ledgerPath']).read_text())['inFlight']}
 quarantine={**prefix,**state['inFlight']};assert len(quarantine)==16 and sum(sum(v.values())for v in quarantine.values())==2560256
 proof={'previous':oldproof,'previousPlan':oldplan,'candidateSHA256':PIN,'prefix':'artifact-storage06','slot':'m5601','sourceIdentity':state['sourceIdentity'],'rootPID':state['rootPID'],'controllerPID':capture['controllerPID'],'files':files,'ledgerPath':str(ledger.relative_to(REPO)),'failedLedgerSHA256':sha(raw),'terminalPath':'evidence/betarc01/m5601/reports/owner-terminal.json','captureTerminalPath':capturePath,'registryPath':registry,'diagnosticClosePath':'evidence/betarc01/m5601/observer/diagnostic-131/close.json','escrowSHA256':head,'sponsorLedgerSHA256':oldproof['failedLedgerSHA256'],'sponsorEscrowSHA256':oldproof['escrowSHA256'],'quarantinePrefix':prefix,'quarantineCount':16,'quarantineBytes':2560256,'quarantineSHA256':sha(canonical(quarantine)),'primaryFailure':'PRODUCT_RUNTIME_GUARDIAN_DIED_BEFORE_ENDPOINT','innerFailure':'POLYGON_GUARDIAN_EXACT_PARENT_AND_SIX_LOCKS','refundBytes':0}
 out=AREA/'source';(out/'assets').mkdir(exist_ok=True)
 (out/'assets/failed-owner-proof.json').write_bytes(canonical(proof));(out/'assets/failed-owner-plan.json').write_bytes(canonical(plan))
 old=source['aeris_runtime/failed_owner.py'].decode().replace('def proof():return json.loads(__loader__.asset(\'aeris_runtime/assets/failed-owner-proof.json\'))',"def previous_proof():return json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-proof.json'))['previous']")
 old=old.replace('def predecessor(','def previous_predecessor(').replace('def handoff_owner(','def previous_handoff_owner(').replace('p=proof()','p=previous_proof()')
 old=old.replace("plan=json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-plan.json'))","plan=json.loads(__loader__.asset('aeris_runtime/assets/failed-owner-proof.json'))['previousPlan']")
 (out/'failed_owner.py').write_text(old+'\n'+(AREA/'current_owner.py').read_text())
 root=source['aeris_runtime/admission_supervisor.py'].decode()
 before="""    locks = [Path(r['path']) for r in assets['locks']]
    locks += [home / 'evidence/betarc01/m5401/metadata-budget/metadata-ledger.lock',
              home / 'evidence/betarc01/release-runtime-beta-sim-integrated02-r2/lock']
    identities = [observe_lock(p) for p in locks]"""
 after="""    from .failed_owner import fence_contract
    identities = fence_contract()['locks']
    locks = [Path(r['path']) for r in identities]"""
 assert root.count(before)==1;root=root.replace(before,after);(out/'admission_supervisor.py').write_text(root)
 child=source['aeris_runtime/runtime_zip.py'].decode()
 before="""    asset, _ = _asset()
    root = repository() / 'evidence/betarc01'
    locks = [*asset['locks'], observe_lock(root / 'm4901/metadata-budget/metadata-ledger.lock'),
             observe_lock(root / 'release-runtime-betasim25-repair02/lock')]"""
 after="""    from .failed_owner import fence_contract
    locks = fence_contract()['locks']"""
 assert child.count(before)==1;child=child.replace(before,after);(out/'runtime_zip.py').write_text(child)
 for p in out.glob('*.py'):compile(p.read_bytes(),str(p),'exec',dont_inherit=True)
 (AREA/'source-pins.json').write_text(json.dumps({str(p.relative_to(out)):{'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}for p in out.rglob('*')if p.is_file()},sort_keys=True,indent=2)+'\n')
 print(json.dumps({'status':'SOURCE_PATCH_AND_FAILURE_PROOF_PREPARED','files':len(files),'failedLeasesRetained':16,'failedLeaseBytes':2560256,'authorityIssued':False}))
