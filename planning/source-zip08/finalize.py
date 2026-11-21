"""Readonly post-failure verification. No actor, journal mutation or lease release."""
import hashlib,importlib.util,json,os,stat
from pathlib import Path
from sealed_selection import AREA,REPO,HERE,BASE_PATH,PIN,selection
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sp=importlib.util.spec_from_file_location('source08_baseline',REPO/'planning/beta-sim-integrated02/baseline.py');bl=importlib.util.module_from_spec(sp);sp.loader.exec_module(bl)
expected,missing,changed=bl.audit();assert not missing and not changed
prior_counts={}
for name in('artifact-storage06','lock-contract07'):
 prior=REPO/'planning'/name;rows=json.loads((prior/'files-sha256.json').read_text())['files'];assert all(sha(prior/n)==r['sha256']for n,r in rows.items());prior_counts[name]=len(rows)
release=json.loads((AREA/'release-lock.json').read_text());assert PIN==sha(HERE/'polygon-capsule.zip')and sha(REPO/release['supervisor']['path'])==release['supervisor']['sha256']
case=REPO/'evidence/betarc01/m5801';state=json.loads((case/'metadata-budget/metadata-ledger.json').read_text());owner=json.loads((case/'reports/owner-terminal.json').read_text());prefix=REPO/'evidence/betarc01/reports/source-zip08-supervisor';cap=json.loads(prefix.with_suffix('.terminal').read_text())
assert cap['rootExit']==1 and cap['captureComplete']and cap['status']=='FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'
for label,ref in cap['raw'].items():
 data=prefix.with_suffix('.'+label).read_bytes()[ref['offset']:ref['offset']+ref['bytes']];assert len(data)==ref['bytes']and hashlib.sha256(data).hexdigest()==ref['sha256']
close=json.loads((case/owner['guardianProcessClosurePath']).read_text());assert close['exit']==1 and close['leaseReleased']is False
for label,ref in close['capture'].items():
 assert ref['captureComplete'];normal=ref['normalPrefixRef'];data=(case/normal['path']).read_bytes()[:normal['bytes']];assert hashlib.sha256(data).hexdigest()==normal['sha256']
 tail=ref.get('emergencySuffixRef')
 if tail:
  raw=(case/tail['path']).read_bytes();assert len(raw)==tail['bytes']and hashlib.sha256(raw).hexdigest()==tail['sha256'];data+=raw
 assert len(data)==ref['observedBytes']and hashlib.sha256(data).hexdigest()==ref['logicalSHA256']
assert state['phase']=='FAILURE_DRAIN'and state['closed']is False and len(state['inFlight'])==4
with selection()as(base,source):
 from aeris_runtime.failed_owner import proof,original
 from aeris_runtime.member_pack import read_reference
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 p=proof();assert all(original(REPO,n,row)is not None for n,row in p['files'].items())
 def member(name):
  ref=state['logicalMemberRefs'][name];return json.loads(read_reference(case/'guardian/normal-evidence.pack',ref,require_sealed=not ref.get('failureOnly')))
 closure=member('closure.json');timing=member('phase-timing.json')
 assert closure['failure']=='TimeoutError:HOST_REQUIRED_INVENTORY_INFLIGHT_STALE'and closure['exit']is None and closure['SDKStop']is None and closure['APStarted']is False
 assert timing['guardianSourceSHA256']==hashlib.sha256(source['aeris_runtime/emulator.py']).hexdigest()
 assert timing['firstPhaseFailure']['phase']=='real_health_prime'
 fault=timing['hostHealthTraces']['inventoryFault'];assert fault['reason']=='PUBLICATION_TOTAL_DEADLINE'and fault['failedHostNs']-fault['startedHostNs']>2_000_000_000
 assert closure['health']['producedAuditBytes']==closure['health']['committedAuditBytes']==6478
 helper=closure['health']['powerHelper'];assert helper['physicalClosed']and helper['commandProcessGroupGone']
 audit_ref=state['logicalMemberRefs']['health-audit.bin'];assert len(read_reference(case/'guardian/normal-evidence.pack',audit_ref,require_sealed=False))==6478
 artifact=allocated_artifact_union(BASE_PATH.parent)+sum(v['artifactBytes']for v in retained_campaigns())+sum((HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py','polygon-capsule.zip'))+5*2**20
 assert artifact==42332160 and artifact<=42356736;contract=require_closed_contract()
for pid in(cap['rootPID'],cap['controllerPID'],close['pid'],helper['pid']):
 try:os.kill(pid,0)
 except ProcessLookupError:pass
 else:raise AssertionError('OWNED_PROCESS_STILL_PRESENT:'+str(pid))
assert not list(AREA.glob('.source08-*'))and not any((REPO/'evidence/betarc01'/s).exists()for _,s,_ in release['roles'][1:])
mock=json.loads((AREA/'sealed-startup.json').read_text());admission=json.loads((AREA/'admission.stdout').read_text());replay=json.loads((AREA/'audit-replay.json').read_text());host=REPO/'evidence/betarc01/reports/source-zip08-fresh-install-host01.json';hostrow=json.loads(host.read_text())
assert mock['status']=='PASS'and len(mock['cases'])==4 and admission['status']=='ADMISSION_SCREEN_PASSED'and not admission['blockers']and replay['status']=='PASS_READONLY_HISTORICAL_FAILURE_PREFIX'and len(hostrow['proofs']['rolePrograms'])==15
evidence={str(path.relative_to(REPO)):{'sha256':sha(path),'bytes':path.stat().st_size,'mode':stat.S_IMODE(path.stat().st_mode)}for path in case.rglob('*')if path.is_file()}
for path in prefix.parent.glob('source-zip08-*'):
 if path.is_file():evidence[str(path.relative_to(REPO))]={'sha256':sha(path),'bytes':path.stat().st_size,'mode':stat.S_IMODE(path.stat().st_mode)}
value={'status':'SOURCE_ZIP_FIX_VERIFIED_MOCK_ADMISSION_PASS_G1_INVENTORY_TIMEOUT','candidateSHA256':PIN,'protectedFilesChecked':len(expected),'historicalMissing':0,'historicalPlaintextChanges':0,'priorAreasFingerprintCounts':prior_counts,'predecessorProofFilesMatch':len(p['files']),'sealedStartupCasesPassed':4,'mockReachedActualGuardianRunAdmissionWriteAndSDKSpawnSeam':True,'mockSeams':mock['mockSeams'],'realSourceHashInFailureDiagnosticMatchesZIP':True,'realGuardianStartupAdmissionWrite':'NOT_REACHED_INVENTORY_PRIME_FAILED','selfHashCallSitesFixed':4,'binaryConfigHashCallsUnchanged':True,'auditReferenceCallSitesFixed':2,'historicalAuditReplayBytes':9912,'historicalAuditSemanticReplay':'PASS_READONLY_NOT_NORMAL_ACCEPTANCE','realAdmission':'PASS','actualDriverInspectOnlyPassed':15,'realSlot':'m5801','runtimeQualification':'FAILED_BEFORE_EMULATOR_START','outerFailure':owner['primaryFailure'],'innerFailure':closure['failure'],'inventoryPublicationFault':fault,'inventoryFaultElapsedNs':fault['failedHostNs']-fault['startedHostNs'],'inventoryDeadlineNs':2_000_000_000,'causeOfScanLatency':'NOT_ESTABLISHED_BY_STACK_CAPTURE_ALONE','realAuditBytesPreserved':6478,'realAuditSemanticAcceptance':False,'realAuditSemanticRefusal':closure['health'].get('semanticPrefixFailure'),'normalCloseAccepted':False,'SDKColdBoot':'NOT_CHECKED','AndroidSITLShort':'NOT_CHECKED_G1_FAILED','emulatorStarted':False,'APStarted':False,'oldFailedLeasesHeld':20,'oldFailedLeaseBytes':2920704,'newFailedLeasesHeld':4,'newFailedLeaseBytes':sum(sum(v.values())for v in state['inFlight'].values()),'failedLeaseRefundBytes':0,'artifactProjectedBytes':artifact,'artifactCapBytes':42356736,'artifactReserveBytes':5242880,'artifactMarginBytes':42356736-artifact,'metadataCapBytes':101*2**20,'capsRaised':False,'guardsChanged':False,'ENDUREHistoryModified':False,'oldCandidateBytesChanged':False,'APKBuildOrSigning':False,'automaticActorRetry':False,'ownedActorProcessesAbsent':True,'sameAuthorVerify':True,'closedPipelineContract':contract,'failureEvidenceFiles':evidence,'scratchRemaining':[],'requirementCoverage':{'readAndHashZIPSource':'PASS_MOCK_AND_REAL_FAILURE_DIAGNOSTIC','GuardianStartupAdmissionMock':'PASS','rejectSourceOriginDrift':'PASS','admission':'PASS','conditionalAndroidSITLShort':'NOT_CHECKED_PREREQUISITE_FAILED'}}
for name in('completion.json','integrity.json'):(AREA/name).write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:value[k]for k in('status','sealedStartupCasesPassed','protectedFilesChecked','realSourceHashInFailureDiagnosticMatchesZIP','artifactMarginBytes','inventoryFaultElapsedNs','AndroidSITLShort','newFailedLeaseBytes')}))
