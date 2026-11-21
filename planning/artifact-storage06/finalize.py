"""Cold verification after the single failed launch. Never acquires writer rights."""
import hashlib,importlib.util,json,os,stat,sys
from pathlib import Path
from sealed_selection import AREA,REPO,HERE,BASE_PATH,PIN,selection
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(name,v):(AREA/name).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
sp=importlib.util.spec_from_file_location('storage_final_baseline',REPO/'planning/beta-sim-integrated02/baseline.py');b=importlib.util.module_from_spec(sp);sp.loader.exec_module(b)
expected,missing,changed=b.audit();assert not missing and not changed
release=json.loads((AREA/'release-lock.json').read_text());assert release['candidateSHA256']==PIN==sha(HERE/'polygon-capsule.zip')
assert sha(REPO/release['supervisor']['path'])==release['supervisor']['sha256']
with selection()as(base,source):
 from aeris_runtime.failed_owner import proof,original
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.launch_namespace import retained_campaigns
 from aeris_runtime.candidate import allocated_artifact_union
 p=proof();assert all(original(REPO,n,row)is not None for n,row in p['files'].items())
 contract=require_closed_contract();retained=retained_campaigns()
 artifact=allocated_artifact_union(BASE_PATH.parent)+sum(r['artifactBytes']for r in retained)+sum((HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py','polygon-capsule.zip'))+5*2**20
 assert artifact==42340352 and artifact<=42356736
 assert json.loads(source['aeris_runtime/assets/failed-owner-proof.json'])['quarantineCount']==14
 # Two inherited lock paths in the Root changed historically; Guardian consumer still expects the earlier pair.
 t=source['aeris_runtime/runtime_zip.py'].decode();root=source['aeris_runtime/admission_supervisor.py'].decode()
 assert "observe_lock(root / 'm4901/metadata-budget/metadata-ledger.lock')"in t
 assert "observe_lock(root / 'release-runtime-betasim25-repair02/lock')"in t
 assert "home / 'evidence/betarc01/m5401/metadata-budget/metadata-ledger.lock'"in root
 assert "home / 'evidence/betarc01/release-runtime-beta-sim-integrated02-r2/lock'"in root
caproot=REPO/'evidence/betarc01/reports';prefix=caproot/'artifact-storage06-supervisor'
terminal=json.loads(prefix.with_suffix('.terminal').read_text());assert terminal['status']=='FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'and terminal['captureComplete']and terminal['rootExit']==1
for label,ref in terminal['raw'].items():
 raw=prefix.with_suffix('.'+label).read_bytes()[ref['offset']:ref['offset']+ref['bytes']];assert len(raw)==ref['bytes']and hashlib.sha256(raw).hexdigest()==ref['sha256']
case=REPO/'evidence/betarc01/m5601';close=json.loads((case/'observer/diagnostic-131/close.json').read_text())
assert close['exit']==1 and close['leaseReleased']is False
for label,ref in close['capture'].items():
 assert ref['captureComplete']and ref['emergencySuffixRef']is None
 raw=(case/ref['normalPrefixRef']['path']).read_bytes();assert len(raw)==ref['observedBytes']and hashlib.sha256(raw).hexdigest()==ref['logicalSHA256']
owner=json.loads((case/'reports/owner-terminal.json').read_text());assert owner['APStarted']is False and owner['normalCompletedClosureClaimed']is False
ledger=json.loads((case/'metadata-budget/metadata-ledger.json').read_text());assert ledger['phase']=='FAILURE_DRAIN'and ledger['closed']is False and len(ledger['inFlight'])==2
old=REPO/'evidence/betarc01/m5401/metadata-budget/metadata-ledger.json';assert sha(old)=='b7a470a23908ef348920759d6be9a71540b2c4cd29cab4181000e2774d2aa4dc'
for pid in(terminal['rootPID'],terminal['controllerPID'],close['pid']):
 try:os.kill(pid,0)
 except ProcessLookupError:pass
 else:raise AssertionError('OWNED_PROCESS_STILL_PRESENT:'+str(pid))
for role,slot,_ in release['roles'][1:]:assert not(REPO/'evidence/betarc01'/slot).exists()
assert not list(REPO.glob('.as06-*'))
mock=json.loads((AREA/'mock-storage.json').read_text());sealed=json.loads((AREA/'sealed-mock.json').read_text());admission=json.loads((AREA/'admission.stdout').read_text());screen=json.loads((AREA/'supervisor-screen.stdout').read_text())
assert mock['scenarioCount']==14 and sealed['status']=='PASS'and len(sealed['cases'])==9 and admission['status']=='ADMISSION_SCREEN_PASSED'and len(screen['host']['proofs']['rolePrograms'])==15
assert not(AREA/'admission.stderr').read_bytes()and not(AREA/'supervisor-screen.stderr').read_bytes()
files={str(path.relative_to(REPO)):{'sha256':sha(path),'bytes':path.stat().st_size,'mode':stat.S_IMODE(path.stat().st_mode)}for path in case.rglob('*')if path.is_file()}
for path in caproot.glob('artifact-storage06-*'):
 if path.is_file():files[str(path.relative_to(REPO))]={'sha256':sha(path),'bytes':path.stat().st_size,'mode':stat.S_IMODE(path.stat().st_mode)}
alias=json.loads((AREA/'alias-result.json').read_text());storage=json.loads((AREA/'storage-result.json').read_text())
value={'status':'STORAGE_AND_PACKAGING_PASS_RUNTIME_QUALIFICATION_FAILED','candidateSHA256':PIN,'protectedFilesChecked':len(expected),'historicalMissing':0,'historicalPlaintextChanges':0,'predecessorProofFilesMatch':len(p['files']),'closedContract':contract,'storageSavedChargedBytes':alias['totalSavedBytes'],'storageTransparentCompressionInodes':3,'storageHistoricalPathsRetained':2+len(alias['aliases']),'storageFlagsAndInodesChanged':True,'artifactProjectedBytes':artifact,'artifactCapBytes':42356736,'artifactReserveBytes':5242880,'artifactMarginBytes':42356736-artifact,'metadataCapBytes':101*2**20,'storageMockCasesPassed':14,'sealedProducerMockCasesPassed':9,'actualDriverInspectOnlyPassed':15,'realAdmission':'ADMISSION_SCREEN_PASSED','rootWriterReceivedAndSlotCreated':'m5601','actualFreshInstallQualification':'FAILED_GUARDIAN_INHERITED_LOCK_SET_MISMATCH','primaryFailure':'PRODUCT_RUNTIME_GUARDIAN_DIED_BEFORE_ENDPOINT','innerFailure':'POLYGON_GUARDIAN_EXACT_PARENT_AND_SIX_LOCKS','oldQuarantinedLeaseCount':14,'oldQuarantinedLeaseBytes':2285824,'newFailedHeldLeases':len(ledger['inFlight']),'newFailedHeldBytes':sum(sum(v.values())for v in ledger['inFlight'].values()),'failedLeaseRefundBytes':0,'AndroidEmulatorStarted':False,'SITLStarted':False,'AndroidSITLShort':'NOT_CHECKED_PREREQUISITE_FAILED','automaticRetry':False,'actorProcessesAbsent':True,'productionSigned':False,'ENDUREHistoryModified':False,'capsRaised':False,'guardsChanged':False,'frozenCandidateLogicalBytesChanged':False,'sameAuthorVerify':True,'failureEvidenceFiles':files,'scratchDirectoriesRemaining':[],'requirementCoverage':{'optimizeStorage':'PASS','packageGuardianFix':'PASS','mockAndManifestPins':'PASS','realAdmission':'PASS','conditionalAndroidSITLShort':'NOT_CHECKED_G1_PREREQUISITE_FAILED'}}
dump('integrity.json',value);dump('completion.json',value)
print(json.dumps({k:value[k]for k in('status','storageSavedChargedBytes','artifactMarginBytes','protectedFilesChecked','actualFreshInstallQualification','AndroidSITLShort','newFailedHeldLeases')}))
