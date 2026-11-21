"""Cold final verification, no actor permit, no writes to historical evidence."""
import hashlib,importlib.util,json,os,shutil,sys,time
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
sp=importlib.util.spec_from_file_location('baseline',REPO/'planning/beta-sim-integrated02/baseline.py');bl=importlib.util.module_from_spec(sp);sp.loader.exec_module(bl)
expected,missing,changed=bl.audit();assert not missing and not changed,(list(missing)[:3],changed[:3])
fingerprints={}
for name in ('artifact-storage06','lock-contract07','source-zip08','inventory09','capture10','guardian-budget11','shortqual12','package13','package13r1','package13r2'):
 area=REPO/'planning'/name;p=area/'files-sha256.json'
 if not p.exists():continue
 rows=json.loads(p.read_text());rows=rows.get('files',rows)
 for n,row in rows.items():
  path=area/n
  pin=row['sha256']if isinstance(row,dict)else row
  assert sha(path.read_bytes())==pin, str(path)
 fingerprints[name]=len(rows)
replay=json.loads((AREA/'replay.json').read_text())
for n,row in replay['originalFiles'].items():
 p=REPO/n;assert sha(p.read_bytes())==row['sha256']and p.stat().st_size==row['bytes']and p.stat().st_mode&511==row['mode']
sys.path.insert(0,str(AREA))
from sealed_selection import selection,BASE_PATH,HERE,PIN
with selection()as(base,source):
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 from aeris_runtime.integrated_release import roles,config
 from aeris_runtime.failed_owner import fence_contract,handoff_owner
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.admission_supervisor import read_predecessor
 from aeris_runtime.handoff_registry import REGISTRY_CHARGE
 fc=fence_contract();f=SupervisorFence.acquire(*(r['path']for r in fc['locks']),expected=fc['locks'])
 try:
  raw,head,pids=read_predecessor(BASE_PATH,base);owner,lineage=handoff_owner(raw,head,REGISTRY_CHARGE)
  assert len(owner['inFlight'])==35 and lineage['quarantineBytes']==4941826 and lineage['refundBytes']==0
 finally:f.close()
 artifacts=allocated_artifact_union(BASE_PATH.parent)+sum(r['artifactBytes']for r in retained_campaigns())+sum((HERE/n).stat().st_blocks*512 for n in ('launcher.py','polygon_capsule.py','polygon-capsule.zip','emulator-spec.json'))+5*2**20
 assert artifacts<=42356736
 selected=roles();assert len(selected)==6
 assert not(REPO/'evidence/betarc01/m6301').exists()and not(REPO/config()['profileHome']).exists()
 host=json.loads((AREA/'admission.stdout').read_text());assert host['candidateSHA256']==PIN and host['host']['admission']['diskWholeAdmitted']is True
 terminalPath=REPO/'evidence/betarc01/reports/hosthealth14-supervisor.terminal';terminal=json.loads(terminalPath.read_text());assert terminal['rootExit']==1 and terminal['captureComplete']is True and terminal['candidateSHA256']==PIN
 captures={}
 for label,row in terminal['raw'].items():
  p=terminalPath.with_suffix('.'+label);b=p.read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256'];captures[label]=row
 assert b'ValueError: POLYGON_CURRENT_DISK'in terminalPath.with_suffix('.stderr').read_bytes()
 absent=[]
 for pid in (terminal['rootPID'],terminal['controllerPID']):
  try:os.kill(pid,0)
  except ProcessLookupError:absent.append(pid);continue
  raise AssertionError('FAILED_CONTROLLER_OR_ROOT_PRESENT')
 registry=REPO/'evidence/betarc01/reports/hosthealth14-ownership';assert not registry.exists()
 rawlogs={}
 for p in (REPO/'evidence/betarc01/reports').glob('hosthealth14-*'):
  if p.is_file():rawlogs[str(p.relative_to(REPO))]={'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
 result={'status':'SOURCE_REPAIR_AND_MOCK_PASS_RUNTIME_BLOCKED_BEFORE_SLOT','candidateSHA256':PIN,'protectedFilesVerified':len(expected),'oldMilestoneFilesVerified':fingerprints,'oldOriginalM6201FilesVerified':len(replay['originalFiles']),'failedLeaseCount':35,'heldFailedLeaseBytes':4941826,'failedLeaseRefundBytes':0,'artifactTotalIncludingReserve':artifacts,'artifactCap':42356736,'artifactReserve':5*2**20,'capsRaised':False,'ENDUREChanged':False,'oldLogicalBytesChanged':False,'oldManifestInodesAndCompressionFlagsChanged':True,'guardsChanged':False,'SDKStarted':False,'APStarted':False,'slotCreated':False,'AVDCreated':False,'writerRegistryPublished':False,'hostAndAuthorizationReceiptsPublished':True,'qualifiedRoles':0,'qualificationRoles':list(selected),'rootFailure':'POLYGON_CURRENT_DISK','initialAdmissionFreeBytes':host['host']['admission']['actualFreeBytes'],'stageRequiredBytes':23115535360,'currentFreeBytesAtFinalization':shutil.disk_usage(REPO).free,'failureTimeExactFreeBytes':'NOT_RECORDED_DO_NOT_SUBSTITUTE_FINAL_SAMPLE','capturedRootLogs':captures,'rootAndControllerAbsent':absent,'newOriginalFiles':rawlogs,'automaticRetry':False,'APKSigning':False,'qualification':'NOT_READY','review':'SINGLE_AGENT_CONTRACTOR_BUILDER_VERIFY_NOT_INDEPENDENT_REVIEW','finalizedHostNs':time.monotonic_ns()}
(AREA/'integrity.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','protectedFilesVerified','failedLeaseCount','artifactTotalIncludingReserve','rootFailure','SDKStarted')}))
