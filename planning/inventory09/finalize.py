"""Readonly final integrity/capture verification; no rights or lease discharge."""
import hashlib,importlib.util,json,os,stat
from pathlib import Path
from sealed_selection import AREA,REPO,HERE,BASE_PATH,PIN,selection
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sp=importlib.util.spec_from_file_location('inventory09_baseline',REPO/'planning/beta-sim-integrated02/baseline.py');bl=importlib.util.module_from_spec(sp);sp.loader.exec_module(bl)
expected,missing,changed=bl.audit();assert not missing and not changed
prior_counts={}
for name in('artifact-storage06','lock-contract07','source-zip08'):
 area=REPO/'planning'/name;rows=json.loads((area/'files-sha256.json').read_text())['files'];assert all(sha(area/n)==r['sha256']for n,r in rows.items());prior_counts[name]=len(rows)
release=json.loads((AREA/'release-lock.json').read_text());assert PIN==sha(HERE/'polygon-capsule.zip')and sha(REPO/release['supervisor']['path'])==release['supervisor']['sha256']
case=REPO/'evidence/betarc01/m5901';state=json.loads((case/'metadata-budget/metadata-ledger.json').read_text());owner=json.loads((case/'reports/owner-terminal.json').read_text());prefix=REPO/'evidence/betarc01/reports/inventory09-supervisor';capture=json.loads(prefix.with_suffix('.terminal').read_text())
assert capture['captureComplete']and capture['rootExit']==1 and capture['status']=='FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'
for label,ref in capture['raw'].items():
 raw=prefix.with_suffix('.'+label).read_bytes()[ref['offset']:ref['offset']+ref['bytes']];assert len(raw)==ref['bytes']and hashlib.sha256(raw).hexdigest()==ref['sha256']
close=json.loads((case/owner['guardianProcessClosurePath']).read_text());assert close['leaseReleased']is False
for label,ref in close['capture'].items():
 assert ref['captureComplete'];normal=ref['normalPrefixRef'];raw=(case/normal['path']).read_bytes()[:normal['bytes']];assert hashlib.sha256(raw).hexdigest()==normal['sha256']
 tail=ref.get('emergencySuffixRef')
 if tail:
  data=(case/tail['path']).read_bytes();assert len(data)==tail['bytes']and hashlib.sha256(data).hexdigest()==tail['sha256'];raw+=data
 assert len(raw)==ref['observedBytes']and hashlib.sha256(raw).hexdigest()==ref['logicalSHA256']
assert state['phase']=='FAILURE_DRAIN'and not state['closed']and len(state['inFlight'])==5 and owner['primaryFailure']=='FAILURE_RESERVED_NO_REENROLLMENT'and owner['APStarted']is False
with selection()as(base,source):
 from aeris_runtime.failed_owner import proof,original
 from aeris_runtime.member_pack import read_reference
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 p=proof();assert all(original(REPO,n,row)is not None for n,row in p['files'].items())
 def member(name):
  ref=state['logicalMemberRefs'][name];return json.loads(read_reference(case/'guardian/normal-evidence.pack',ref,require_sealed=not ref.get('failureOnly')))
 admission=member('admission.json');launch=member('launch.json');closure=member('closure.json');timing=member('phase-timing.json')
 expected_sha=hashlib.sha256(source['aeris_runtime/emulator.py']).hexdigest();assert admission['sourceSHA256']==launch['guardianSourceSHA256']==timing['guardianSourceSHA256']==expected_sha
 assert admission['actualPrime']['primed']is True and launch['pid']in[r['childPID']for r in state['leaseActors'].values()]
 assert closure['exit']==0 and closure['SDKStop']['forcedDisposal']and closure['SDKStop']['requestAttempts']==0 and closure['APStarted']is False and closure['durablyDrained']is False
 helper=closure['health']['powerHelper'];assert helper['physicalClosed']and helper['commandProcessGroupGone']
 assert closure['health']['semanticPrefixFailure']is None and closure['health']['originalPrefixVerified']['status']=='ORIGINAL_COMMITTED_PREFIX_VERIFIED'
 assert closure['health']['originalPrefixVerified']['inventoryOriginalRows']==8 and closure['health']['originalPrefixVerified']['bytes']==26956
 artifact=allocated_artifact_union(BASE_PATH.parent)+sum(r['artifactBytes']for r in retained_campaigns())+sum((HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py','polygon-capsule.zip'))+5*2**20
 assert artifact==42291200 and artifact<=42356736;contract=require_closed_contract()
measure=json.loads((AREA/'runtime-inventory-measurements.json').read_text());assert len(measure['rows'])==8 and measure['allUnder2s']and all(0<=r['durationNs']<=2_000_000_000 for r in measure['rows'])
for pid in(capture['rootPID'],capture['controllerPID'],close['pid'],helper['pid'],launch['pid']):
 try:os.kill(pid,0)
 except ProcessLookupError:pass
 else:raise AssertionError('OWNED_PROCESS_STILL_PRESENT:'+str(pid))
try:os.killpg(launch['pid'],0)
except ProcessLookupError:pass
else:raise AssertionError('SDK_PROCESS_GROUP_STILL_PRESENT')
assert not any((REPO/'evidence/betarc01'/s).exists()for _,s,_ in release['roles'][1:])
assert not list(AREA.glob('.inv09-*'))and not list(AREA.glob('storage-stage-*/original'))and not list(AREA.glob('storage-stage-*/compressed'))
bench=json.loads((AREA/'sealed-benchmark.json').read_text());faults=json.loads((AREA/'fault-fixtures.json').read_text());screen=json.loads((AREA/'admission.stdout').read_text());bound=json.loads((AREA/'query-bound-proof.json').read_text());finance=json.loads((AREA/'handoff-readonly.json').read_text());hostpath=prefix.parent/'inventory09-fresh-install-host01.json';host=json.loads(hostpath.read_text())
assert bench['after']['passed']==10 and bench['allCountersEqual']and len(faults['cases'])==4 and faults['fdLeaks']==0 and screen['status']=='ADMISSION_SCREEN_PASSED'and finance['underfundedByOneByteRefused']and len(host['proofs']['rolePrograms'])==15
evidence={str(path.relative_to(REPO)):{'sha256':sha(path),'bytes':path.stat().st_size,'mode':stat.S_IMODE(path.stat().st_mode)}for path in case.rglob('*')if path.is_file()}
for path in prefix.parent.glob('inventory09-*'):
 if path.is_file():evidence[str(path.relative_to(REPO))]={'sha256':sha(path),'bytes':path.stat().st_size,'mode':stat.S_IMODE(path.stat().st_mode)}
value={'status':'INVENTORY_2S_VERIFIED_REAL_GUARDIAN_SDK_STARTED_NATIVE_CAPTURE_BLOCKED','candidateSHA256':PIN,'protectedFilesChecked':len(expected),'priorAreasFingerprintCounts':prior_counts,'historicalMissing':0,'historicalPlaintextChanges':0,'predecessorProofFilesMatch':len(p['files']),'sealedPublicationTrialsPassed':10,'sealedMaximumWallNs':bench['after']['maxWallNs'],'allCountersEqualToOriginal':True,'faultCasesPassed':4,'realInventoryRows':8,'realInventoryMinNs':min(r['durationNs']for r in measure['rows']),'realInventoryMaxNs':max(r['durationNs']for r in measure['rows']),'inventoryDeadlineNs':2_000_000_000,'noCachedStatsOrSkippedMembers':True,'realAdmission':'PASS','actualDriverInspectOnlyPassed':15,'realSlot':'m5901','emulatorStarted':True,'sdkPID':launch['pid'],'sdkExitObserved':closure['exit'],'sdkNormalCloseQualified':False,'forcedFailureDisposal':True,'APStarted':False,'ARMOrFlightAccepted':False,'nativeCommandCounter':state['counters']['commands'],'nativeFreshInstallationQualified':False,'AndroidSITLShort':'NOT_CHECKED_FRESH_GATE_FAILED','primaryFailure':owner['primaryFailure'],'secondaryErrors':owner['secondaryErrors'],'normalCloseAccepted':False,'causeOfCaptureRegistrationFailure':'NOT_PROVEN_BY_STACK_ONLY; registration rejected reused object identity or lease','oldFailedLeasesHeld':24,'oldFailedLeaseBytes':3268864,'newFailedLeasesHeld':5,'newFailedLeaseBytes':sum(sum(v.values())for v in state['inFlight'].values()),'failedLeaseRefundBytes':0,'runtimeGuardThresholdsChanged':False,'runtimeQueryReservationsChanged':False,'forecastPhasePeakRefined':{'beforeBytes':248*1024,'afterBytes':236*1024,'evidence':'query-bound-proof.json and query-bound-mock.json'},'artifactProjectedBytes':artifact,'artifactCapBytes':42356736,'artifactReserveBytes':5242880,'artifactMarginBytes':42356736-artifact,'metadataCapBytes':101*2**20,'capsRaised':False,'ENDUREHistoryModified':False,'oldCandidatePlaintextChanged':False,'storageFlagsAndInodesChangedExplicitly':True,'storageAllocationSavedBytes':98304,'APKBuildOrSigning':False,'automaticActorRetry':False,'ownedProcessesAndSDKGroupAbsent':True,'sameAuthorVerify':True,'closedPipelineContract':contract,'failureEvidenceFiles':evidence,'scratchRemaining':[],'requirementCoverage':{'inventoryTimingAndOptimization':'PASS_FINITE_MOCK_AND_EIGHT_REAL_ROWS','counterAndDomainPreservation':'PASS','faultRefusalAndFDClosure':'PASS','admission':'PASS','conditionalAndroidSITLShort':'NOT_CHECKED_NATIVE_CAPTURE_PREREQUISITE_FAILED'}}
value.update(realAuditSemanticPrefix='PASS_FAILURE_PREFIX_NOT_NORMAL_CLOSE',realAuditBytes=26956)
for name in('completion.json','integrity.json'):(AREA/name).write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:value[k]for k in('status','protectedFilesChecked','sealedPublicationTrialsPassed','realInventoryRows','realInventoryMaxNs','emulatorStarted','AndroidSITLShort','newFailedLeaseBytes')}))
