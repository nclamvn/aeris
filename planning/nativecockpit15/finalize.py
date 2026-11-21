"""Verify both preparations and the original refused transaction; no actors."""
import hashlib,importlib.util,json,os,sys,time
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];R1=REPO/'planning/nativecockpit15r1'
sha=lambda b:hashlib.sha256(b).hexdigest()
spec=importlib.util.spec_from_file_location('baseline',REPO/'planning/beta-sim-integrated02/baseline.py');baseline=importlib.util.module_from_spec(spec);spec.loader.exec_module(baseline)
expected,missing,changed=baseline.audit();assert not missing and not changed,(list(missing)[:3],changed[:3])
verified={}
for name in ('artifact-storage06','lock-contract07','source-zip08','inventory09','capture10','guardian-budget11','shortqual12','package13','package13r1','package13r2','hosthealth14'):
 area=REPO/'planning'/name;p=area/'files-sha256.json'
 if not p.exists():continue
 rows=json.loads(p.read_text());rows=rows.get('files',rows)
 for n,row in rows.items():assert sha((area/n).read_bytes())==(row['sha256']if isinstance(row,dict)else row),str(area/n)
 verified[name]=len(rows)
for name,row in json.loads((REPO/'planning/hosthealth14/replay.json').read_text())['originalFiles'].items():
 p=REPO/name;assert sha(p.read_bytes())==row['sha256']and p.stat().st_mode&511==row['mode']
terminalPath=REPO/'evidence/betarc01/reports/nativecockpit15-supervisor.terminal';terminal=json.loads(terminalPath.read_bytes());assert terminal['rootExit']==1 and terminal['captureComplete']is True and terminal['candidateSHA256']==json.loads((AREA/'release-lock.json').read_text())['candidateSHA256']
originals={}
for p in (REPO/'evidence/betarc01/reports').glob('nativecockpit15-*'):
 if p.is_file():originals[str(p.relative_to(REPO))]={'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'mode':p.stat().st_mode&511}
for label,row in terminal['raw'].items():
 raw=terminalPath.with_suffix('.'+label).read_bytes();assert len(raw)==row['bytes']and sha(raw)==row['sha256']
assert b'ValueError: POLYGON_CURRENT_DISK'in terminalPath.with_suffix('.stderr').read_bytes()
absent=[]
for pid in (terminal['rootPID'],terminal['controllerPID']):
 try:os.kill(pid,0)
 except ProcessLookupError:absent.append(pid);continue
 raise AssertionError('ORIGINAL_PUBLISHER_PRESENT')
sys.path.insert(0,str(R1))
from sealed_selection import selection,BASE_PATH,HERE,PIN
with selection()as(base,source):
 from aeris_runtime.failed_owner import fence_contract,handoff_owner
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.admission_supervisor import read_predecessor
 from aeris_runtime.handoff_registry import REGISTRY_CHARGE
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 contract=fence_contract();f=SupervisorFence.acquire(*(r['path']for r in contract['locks']),expected=contract['locks'])
 try:
  raw,head,pids=read_predecessor(BASE_PATH,base);owner,lineage=handoff_owner(raw,head,REGISTRY_CHARGE);assert len(owner['inFlight'])==35 and lineage['quarantineBytes']==4941826 and lineage['refundBytes']==0
 finally:f.close()
 actual=allocated_artifact_union(BASE_PATH.parent)+sum(r['artifactBytes']for r in retained_campaigns())+sum((HERE/n).stat().st_blocks*512 for n in('polygon-capsule.zip','launcher.py','polygon_capsule.py','emulator-spec.json'))+5*2**20
 assert actual<=42356736
for name,slots in [('nativecockpit15',('m6401','m6402','m6403','r979','m6404','r980')),('nativecockpit15r1',('m6501','m6502','m6503','r981','m6504','r982'))]:
 assert not(REPO/'evidence/betarc01/reports'/(name+'-ownership')).exists()
 assert not(REPO/'evidence/betarc01'/('release-runtime-'+name)).exists()
 assert not(REPO/'.local/betaintegrated01'/('betasim-runtime-'+name)).exists()
 for slot in slots:assert not(REPO/'evidence/betarc01'/slot).exists()
for name in ('admission.stdout','fresh-install-execute.json'):assert not(R1/name).exists()
product=json.loads((R1/'product-manifest.json').read_text());assert product['hostCandidateSHA256']==PIN and product['runtimeAcceptance']=='NOT_CHECKED'and product['userSteering']=='PREPARATION_ONLY_NO_ANDROID_OR_SITL'
for name,row in product['files'].items():assert sha((REPO/name).read_bytes())==row['sha256']
for folder in (AREA,R1):
 leftovers=[p.name for p in folder.iterdir()if p.name.startswith(('.capture10-','.cold-reader-','.walk-','.guard-','.storage-','.launch-','.receiver-'))];assert not leftovers,leftovers
report={'status':'PREPARATION_VERIFIED_EMULATOR_MILESTONE_NOT_READY','userSteering':'PREPARATION_ONLY','protectedFilesVerified':len(expected),'oldMilestoneFingerprintsVerified':verified,'originalFailedAttempt':'nativecockpit15','originalFailure':'POLYGON_CURRENT_DISK','originalRootAndControllerAbsent':absent,'originalFailureFiles':originals,'sourceOnlyAdmissionHadPassed':True,'failureTimeExactFreeBytes':'NOT_RECORDED','requiredStageFreeBytes':23115535360,'failedLeaseCountRetained':35,'failedLeaseBytesRetained':4941826,'failedLeaseRefundBytes':0,'artifactBytesIncludingReserve':actual,'artifactCapBytes':42356736,'reserveBytes':5*2**20,'artifactMarginBytes':42356736-actual,'capsRaised':False,'oldLogicalBytesChanged':False,'oldManifestInodesCompressionFlagsChanged':True,'ENDUREChanged':False,'runtimeGuardsChanged':False,'successorCandidateSHA256':PIN,'APK_SHA256':product['APK_SHA256'],'APKSourceAndHostBindingVerified':True,'nativeProjectionViews':product['ui']['views'],'mockNativeBridgeIncluded':False,'successorAdmissionExecuted':False,'successorActorsStarted':False,'AndroidScreensRuntimeAccepted':False,'allFeatureRuntimeAcceptance':'NOT_CHECKED','newAPKBuildOrSigning':False,'scratchRemaining':[],'independentReview':False,'finalizedHostNs':time.monotonic_ns()}
(AREA/'integrity.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');(R1/'integrity.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:report[k]for k in('status','protectedFilesVerified','failedLeaseCountRetained','artifactBytesIncludingReserve','successorActorsStarted')}))
