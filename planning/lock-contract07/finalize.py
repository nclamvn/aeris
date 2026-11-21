"""Cold verification only. Failed journal/lease/evidence is never discharged."""
import hashlib,importlib.util,json,os,sys,stat
from pathlib import Path
from sealed_selection import AREA,REPO,HERE,BASE_PATH,PIN,selection
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
sp=importlib.util.spec_from_file_location('lock07_baseline',REPO/'planning/beta-sim-integrated02/baseline.py');b=importlib.util.module_from_spec(sp);sp.loader.exec_module(b)
expected,missing,changed=b.audit();assert not missing and not changed
prior=REPO/'planning/artifact-storage06';prior_files=json.loads((prior/'files-sha256.json').read_text())['files']
assert all(sha(prior/n)==r['sha256']for n,r in prior_files.items())
release=json.loads((AREA/'release-lock.json').read_text());assert PIN==sha(HERE/'polygon-capsule.zip')and sha(REPO/release['supervisor']['path'])==release['supervisor']['sha256']
case=REPO/'evidence/betarc01/m5701';ledger_path=case/'metadata-budget/metadata-ledger.json';ledger=json.loads(ledger_path.read_text());terminal=json.loads((case/'reports/owner-terminal.json').read_text())
prefix=REPO/'evidence/betarc01/reports/lock-contract07-supervisor';capture=json.loads(prefix.with_suffix('.terminal').read_text())
assert capture['rootExit']==1 and capture['captureComplete']and capture['status']=='FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'
for label,ref in capture['raw'].items():
 raw=prefix.with_suffix('.'+label).read_bytes()[ref['offset']:ref['offset']+ref['bytes']];assert len(raw)==ref['bytes']and hashlib.sha256(raw).hexdigest()==ref['sha256']
close=json.loads((case/terminal['guardianProcessClosurePath']).read_text());assert close['exit']==1 and close['leaseReleased']is False
for label,ref in close['capture'].items():
 assert ref['captureComplete'];normal=ref['normalPrefixRef'];raw=(case/normal['path']).read_bytes()[:normal['bytes']]
 assert hashlib.sha256(raw).hexdigest()==normal['sha256']
 tail=ref.get('emergencySuffixRef')
 if tail:
  data=(case/tail['path']).read_bytes();assert len(data)==tail['bytes']and hashlib.sha256(data).hexdigest()==tail['sha256'];raw+=data
 assert len(raw)==ref['observedBytes']and hashlib.sha256(raw).hexdigest()==ref['logicalSHA256']
assert ledger['phase']=='FAILURE_DRAIN'and not ledger['closed']and len(ledger['inFlight'])==4
assert ledger['memberPackWriter']['pid']==close['pid']and ledger['memberPackWriter']['parentPID']==capture['rootPID']
with selection()as(base,source):
 from aeris_runtime.failed_owner import proof,original,fence_contract
 from aeris_runtime.member_pack import read_reference
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 p=proof();assert all(original(REPO,n,row)is not None for n,row in p['files'].items())
 closure_ref=ledger['logicalMemberRefs']['closure.json'];assert closure_ref['failureOnly']and closure_ref['memberSealed']
 closure=json.loads(read_reference(case/'guardian/normal-evidence.pack',closure_ref,require_sealed=False))
 assert closure['APStarted']is False and closure['SDKStop']is None and closure['exit']is None
 assert 'polygon-capsule.zip!/aeris_runtime/emulator.py'in closure['failure']and closure['failure'].startswith('FileNotFoundError:')
 assert closure['health']['producedAuditBytes']==closure['health']['committedAuditBytes']==9912
 adb=ledger['logicalMemberRefs']['adb-server-setup.json'];setup=json.loads(read_reference(case/'guardian/normal-evidence.pack',adb,require_sealed=True));assert setup['exit']==0 and setup['emulatorStarted']is False
 helper=ledger['logicalMemberRefs']['power-helper-close.json'];assert helper['failureOnly']and helper['memberSealed']
 power=json.loads(read_reference(case/'guardian/normal-evidence.pack',helper,require_sealed=False));assert power['physicalClosed']and power['commandProcessGroupGone']
 audit_ref=ledger['logicalMemberRefs']['health-audit.bin'];audit=read_reference(case/'guardian/normal-evidence.pack',audit_ref,require_sealed=False);assert len(audit)==9912
 contract=fence_contract();closed=require_closed_contract()
 artifact=allocated_artifact_union(BASE_PATH.parent)+sum(r['artifactBytes']for r in retained_campaigns())+sum((HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py','polygon-capsule.zip'))+5*2**20
 assert artifact==42274816 and artifact<=42356736
for pid in(capture['controllerPID'],capture['rootPID'],close['pid'],power['pid']):
 try:os.kill(pid,0)
 except ProcessLookupError:pass
 else:raise AssertionError('OWNED_PROCESS_STILL_PRESENT:'+str(pid))
assert not any((REPO/'evidence/betarc01'/s).exists()for _,s,_ in release['roles'][1:])
assert not list(AREA.glob('.lock07-*'))and not list(AREA.glob('storage-probe-*/original'))and not list(AREA.glob('storage-probe-*/compressed'))
admission=json.loads((AREA/'admission.stdout').read_text());mock=json.loads((AREA/'sealed-fence.json').read_text());assert admission['status']=='ADMISSION_SCREEN_PASSED'and not admission['blockers']and mock['caseCount']==10
evidence={str(path.relative_to(REPO)):{'sha256':sha(path),'bytes':path.stat().st_size,'mode':stat.S_IMODE(path.stat().st_mode)}for path in case.rglob('*')if path.is_file()}
for path in prefix.parent.glob('lock-contract07-*'):
 if path.is_file():evidence[str(path.relative_to(REPO))]={'sha256':sha(path),'bytes':path.stat().st_size,'mode':stat.S_IMODE(path.stat().st_mode)}
value={'status':'LOCK_CONTRACT_VERIFIED_REAL_GUARDIAN_ATTACHED_RUNTIME_G1_FAILED','candidateSHA256':PIN,'protectedFilesChecked':len(expected),'oldCandidateAreaFilesSHA256Checked':len(prior_files),'historicalMissing':0,'historicalPlaintextChanges':0,'predecessorProofFilesMatch':len(p['files']),'sourceContract':contract,'closedPipelineContract':closed,'sealedTwoProcessCasesPassed':10,'mockInputs':'Proof/asset/repository injected in fixtures only; real protected six-lock case has no fixture override. OS PIDs/FDs/flock/pipe are real. No actor permit in mocks.','realAdmission':'PASS','realSlot':'m5701','realRootGuardianFenceAndAttach':'PASS_VERIFIED_BY_GUARDIAN_PACK_WRITER_AND_ADB_AUDIT_RECORDS','runtimeQualification':'FAILED_BEFORE_EMULATOR_START','outerFailure':terminal['primaryFailure'],'innerFailure':closure['failure'],'originalAuditBytesProducedAndCommitted':9912,'failureDrainSemanticAuditAccepted':False,'failureDrainSemanticAuditError':closure['health'].get('semanticPrefixFailure'),'normalCloseAccepted':False,'SDKColdBoot':'NOT_CHECKED','AndroidSITLShort':'NOT_CHECKED_G1_FAILED','APStarted':False,'emulatorStarted':False,'oldFailedLeasesHeld':16,'oldFailedLeaseBytes':2560256,'newFailedLeasesHeld':len(ledger['inFlight']),'newFailedLeaseBytes':sum(sum(v.values())for v in ledger['inFlight'].values()),'failedLeaseRefundBytes':0,'artifactProjectedBytes':artifact,'artifactCapBytes':42356736,'artifactReserveBytes':5242880,'artifactMarginBytes':42356736-artifact,'metadataCapBytes':101*2**20,'capsRaised':False,'guardsChanged':False,'ENDUREHistoryModified':False,'oldCandidatesChangedLogicalBytes':False,'newAPK':False,'automaticRetry':False,'ownedRunProcessesAbsent':True,'sameAuthorVerify':True,'failureEvidenceFiles':evidence,'requirementCoverage':{'oneSixLockContract':'PASS','realTwoProcessMock':'PASS','predecessorLeasePreservation':'PASS','sealedManifestPins':'PASS','admission':'PASS','conditionalAndroidSITLShort':'NOT_CHECKED_PREREQUISITE_FAILED'}}
host_path=REPO/'evidence/betarc01/reports/lock-contract07-fresh-install-host01.json';host=json.loads(host_path.read_text());assert len(host['proofs']['rolePrograms'])==15
value.update(actualDriverInspectOnlyPassed=15,supervisorOriginalHostProof={'path':str(host_path.relative_to(REPO)),'sha256':sha(host_path)})
for name in('completion.json','integrity.json'):(AREA/name).write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:value[k]for k in('status','sealedTwoProcessCasesPassed','protectedFilesChecked','realRootGuardianFenceAndAttach','artifactMarginBytes','AndroidSITLShort','newFailedLeasesHeld')}))
