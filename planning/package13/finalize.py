"""Readonly aggregate verification of packing, admissions and the stopped run."""
from pathlib import Path
import hashlib,importlib.util,json,os,stat,sys
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sha=lambda raw:hashlib.sha256(raw).hexdigest()
sp=importlib.util.spec_from_file_location('baseline',REPO/'planning/beta-sim-integrated02/baseline.py');bl=importlib.util.module_from_spec(sp);sp.loader.exec_module(bl)
expected,missing,changed=bl.audit();assert not missing and not changed
oldcounts={}
for name in('artifact-storage06','lock-contract07','source-zip08','inventory09','capture10','guardian-budget11','shortqual12'):
 root=REPO/'planning'/name;rows=json.loads((root/'files-sha256.json').read_text())['files']
 for n,v in rows.items():assert sha((root/n).read_bytes())==v['sha256']and(root/n).stat().st_size==v['bytes']
 oldcounts[name]=len(rows)
for name in('package13','package13r1','package13r2'):
 root=REPO/'planning'/name;lock=json.loads((root/'release-lock.json').read_text());assert sha((root/'runtime/polygon-capsule.zip').read_bytes())==lock['candidateSHA256']and sha((REPO/lock['supervisor']['path']).read_bytes())==lock['supervisor']['sha256']
 assert lock['deltaCount']==32 and lock['artifact']['reserveBytes']==5242880 and lock['artifact']['projectedBytes']<=42356736
for name in('package13','package13r1'):
 s=json.loads((REPO/'planning'/name/'storage-result.json').read_text());assert s['status']=='PASS'
 for result in s['transactions']:
  row=result['transaction'];path=Path(row['target']);st=path.stat();assert sha(path.read_bytes())==row['sha256']and stat.S_IMODE(st.st_mode)==row['mode']and st.st_mtime_ns==row['mtime_ns']and st.st_nlink==1
  assert all(r['actualArtifactBytes']<=r['artifactCapBytes']for r in result['checkpoints'])
  assert not list((REPO/'planning'/name).glob('manifest-stage-*/original'))and not list((REPO/'planning'/name).glob('manifest-stage-*/compressed'))
R=REPO/'planning/package13r2';sys.path.insert(0,str(R))
from sealed_selection import selection,BASE_PATH,HERE,PIN
case=REPO/'evidence/betarc01/m6201';state=json.loads((case/'metadata-budget/metadata-ledger.json').read_text());owner=json.loads((case/'reports/owner-terminal.json').read_text())
assert state['phase']=='FAILURE_DRAIN'and not state['closed']and len(state['inFlight'])==6 and sum(sum(v.values())for v in state['inFlight'].values())==861954
assert owner['primaryFailure']=='timed out'and owner['APStarted']is False and owner['flightAcceptance']is False and not owner['normalCompletedClosureClaimed']
prefix=REPO/'evidence/betarc01/reports/shortqual12r2-supervisor';terminal=json.loads(prefix.with_suffix('.terminal').read_text());assert terminal['candidateSHA256']==PIN and terminal['rootExit']==1 and terminal['captureComplete']and terminal['wrapperFailure']is None
for label,ref in terminal['raw'].items():
 data=prefix.with_suffix('.'+label).read_bytes()[ref['offset']:ref['offset']+ref['bytes']];assert len(data)==ref['bytes']and sha(data)==ref['sha256']
close=json.loads((case/owner['guardianProcessClosurePath']).read_text());assert close['leaseReleased']is False and close['normalCloseQualified']is False
for label,ref in close['capture'].items():
 assert ref['captureComplete'];r=ref['normalPrefixRef'];raw=(case/r['path']).read_bytes()[:r['bytes']];assert sha(raw)==r['sha256']
 tail=ref.get('emergencySuffixRef')
 if tail:
  extra=(case/tail['path']).read_bytes();assert len(extra)==tail['bytes']and sha(extra)==tail['sha256'];raw+=extra
 assert len(raw)==ref['observedBytes']and sha(raw)==ref['logicalSHA256']
with selection()as(base,s):
 from aeris_runtime.member_pack import read_reference
 from aeris_runtime.handoff_registry import _read_registry
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.once_reader import read_receipts,read_ref
 contract=require_closed_contract()
 def member(n):
  r=state['logicalMemberRefs'][n];return json.loads(read_reference(case/'guardian/normal-evidence.pack',r,require_sealed=not r.get('failureOnly')))
 launch=member('launch.json');closure=member('closure.json');admission=member('admission.json');assert closure['APStarted']is False and closure['exit']==0 and closure['SDKStop']['forcedDisposal']and closure['SDKStop']['requestAttempts']==0 and closure['durablyDrained']is False
 registry,head=_read_registry(REPO/'evidence/betarc01/reports/shortqual12r2-ownership',selected_slots=tuple(r[1]for r in json.loads((R/'release-lock.json').read_text())['roles']))
 assert registry['binding']['candidate']==PIN and registry['binding']['source']==state['sourceIdentity']and head==state['handoffLineage']['registrySHA256']
 assert state['handoffLineage']['quarantineCount']==29 and state['handoffLineage']['quarantineBytes']==4079872 and state['handoffLineage']['refundBytes']==0
 oldproof=json.loads(s['aeris_runtime/assets/failed-owner-proof.json']);assert sha((REPO/oldproof['ledgerPath']).read_bytes())==oldproof['failedLedgerSHA256']
 commandroot=case/owner['commandRoot'];commands=read_receipts(commandroot,'command');argv=[]
 for row in commands:argv.append(json.loads(read_ref(commandroot,row['argvRef'])))
 assert len(argv)==2 and not any('install'in a for a in argv)
 artifact=allocated_artifact_union(BASE_PATH.parent)+sum(r['artifactBytes']for r in retained_campaigns())+sum((HERE/n).stat().st_blocks*512 for n in('polygon-capsule.zip','launcher.py','polygon_capsule.py','emulator-spec.json'))+5242880
 assert artifact==42344448<=42356736
 helper=closure['health']['powerHelper'];assert helper['physicalClosed']and helper['commandProcessGroupGone']
 pids={terminal['rootPID'],terminal['controllerPID'],close['pid'],launch['pid'],helper['pid']}
 for pid in pids:
  try:os.kill(pid,0)
  except ProcessLookupError:continue
  raise AssertionError('OWNED_PROCESS_STILL_PRESENT:'+str(pid))
 try:os.killpg(launch['pid'],0)
 except ProcessLookupError:pass
 else:raise AssertionError('SDK_GROUP_STILL_PRESENT')
 for name in('package13r1','package13r2'):
  a=json.loads((REPO/'planning'/name/'admission.stdout').read_text());assert a['actorStarted']is False and a['registryPublished']is False and all(a['host']['admission'].values())
 r1=json.loads((REPO/'evidence/betarc01/reports/package13r1-supervisor.terminal').read_text());assert r1['rootExit']==1 and r1['captureComplete']and not(REPO/'evidence/betarc01/m6101').exists()
 for _,slot,_ in json.loads((R/'release-lock.json').read_text())['roles'][1:]:assert not(REPO/'evidence/betarc01'/slot).exists()
casefiles={str(p.relative_to(REPO)):{'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'mode':stat.S_IMODE(p.stat().st_mode)}for p in case.rglob('*')if p.is_file()}
for p in prefix.parent.glob('shortqual12r2-*'):
 if p.is_file():casefiles[str(p.relative_to(REPO))]={'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'mode':stat.S_IMODE(p.stat().st_mode)}
sourcefreeze={}
for p in prefix.parent.glob('shortqual12-*'):
 if p.is_file():sourcefreeze[str(p.relative_to(REPO))]=sha(p.read_bytes())
report={'status':'PACKAGING_AND_ADMISSION_PASS_QUALIFICATION_FAILED_HOSTHEALTH_TIMEOUT','candidateSHA256':PIN,'artifactCapBytes':42356736,'artifactActualBytesIncludingReserve':artifact,'artifactReserveBytes':5242880,'artifactMarginBytes':42356736-artifact,'storageSavedBytes':204800,'protectedFilesVerified':len(expected),'oldMilestoneFilesVerified':oldcounts,'oldLogicalBytesOrModesChanged':False,'oldManifestInodesAndCompressionFlagsChanged':True,'SDKStarted':True,'SDKPID':launch['pid'],'SDKExitObserved':closure['exit'],'SDKNormalCloseQualified':False,'SDKForcedFailureDisposal':True,'AndroidReadinessQualified':False,'APKInstallationQualified':False,'APStarted':False,'flightAcceptance':False,'qualificationSixStepsComplete':False,'qualificationRemaining':'sdk-first/sdk-second/native-gate/unused-maintenance/polygon NOT_CHECKED','newFailedLeaseCount':6,'newFailedLeaseBytes':861954,'historicalLeaseCount':29,'historicalLeaseBytes':4079872,'totalFailedLeaseCountRetained':35,'failedLeaseRefundBytes':0,'rootFailure':owner['primaryFailure'],'ledgerFailure':state['failed'],'guardianClosureFailure':closure['failure'],'rootSecondaryErrors':owner['secondaryErrors'],'cleanupPIDsAbsent':sorted(pids),'SDKProcessGroupAbsent':True,'caseOriginalFiles':casefiles,'oldPartialPublicationsPreserved':sourcefreeze,'normalCloseAccepted':False,'capsIncreased':False,'runtimeGuardsChanged':False,'ENDUREChanged':False,'APKBuildOrSigning':False,'automaticActorRetry':False,'distinctPreactorFailedAttemptR1Retained':True,'independentReview':False,'contract':contract}
(AREA/'integrity.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');(R/'completion.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:report[k]for k in('status','storageSavedBytes','artifactMarginBytes','protectedFilesVerified','historicalLeaseCount','newFailedLeaseCount','SDKStarted','qualificationSixStepsComplete')}))
