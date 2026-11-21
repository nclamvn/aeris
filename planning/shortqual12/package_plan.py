"""Construct candidate bytes in memory; never publish a package without capacity."""
import hashlib,json,re,sys,shutil
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED,ZIP_BZIP2
from io import BytesIO
from difflib import SequenceMatcher
from contextlib import ExitStack
from selected import AREA,REPO,BASE_PATH,selection,old
ROLES=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon');SLOTS=('m6101','m6102','m6103','r973','m6104','r974')
with selection()as(base,source),ExitStack()as stack:
 from polygon_capsule import parent_sources,canonical,sha
 from aeris_runtime.failed_owner import fence_contract
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 from aeris_runtime.integrated_release import compatible_plan,config
 from aeris_runtime.pipeline_contract import compact_writer_pins
 fc=fence_contract();f=SupervisorFence.acquire(*(r['path']for r in fc['locks']),expected=fc['locks']);stack.callback(f.close)
 base_config=config();assert tuple(compatible_plan()['roles'])==ROLES
 source['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan());source['aeris_runtime/assets/pipeline-writer-pins.json']=compact_writer_pins()
 # All remaining namespace text is redirected in the proposed source only.
 for n,raw in list(source.items()):
  if n.endswith('.py')or n in('emulator-spec.json','avd-index.ini'):source[n]=raw.replace(b'capture10',b'shortqual12')
 spec=json.loads(source['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=sha(source['avd-index.ini']);source['emulator-spec.json']=canonical(spec)
 source['aeris_runtime/raw_retention.py']=re.sub(rb'^ROLE_RUNS = .*$',('ROLE_RUNS = '+repr({s['slot']:s['run']for s in base_config['steps']})).encode(),source['aeris_runtime/raw_retention.py'],flags=re.M)
 loader=(old.HERE/'polygon_capsule.py').read_bytes();loader=re.sub(rb'^FIRST = .*$',('FIRST = '+repr(ROLES)).encode(),loader,flags=re.M);loader=re.sub(rb'^SLOTS = .*$',('SLOTS = '+repr(SLOTS)).encode(),loader,flags=re.M)
 loader=loader.replace(b"'BETA_SIM_INTEGRATED_G0_G4_15'",b"'SHORT_NATIVE_SITL_QUALIFICATION_V1'").replace(b'len(roles) == 15',b'len(roles) == 6')
 launcher=(old.HERE/'launcher.py').read_bytes()
 # The old package is retained and charged even though its source admission
 # never published a registry or spent an actor attempt.
 retained=retained_campaigns();oldcharge=sum((old.HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py','polygon-capsule.zip'))
 retained.append({'name':'capture10','artifactBytes':oldcharge,'spentAttempts':0,'diagnosticActualBytes':0,'failedOwnerRefundBytes':0})
 _,parent,_,_=parent_sources(BASE_PATH,base);changes={}
 for n,raw in source.items():
  before=parent.get(n)
  if before is None:
   p=BASE_PATH/'source'/n;before=p.read_bytes()if p.is_file()else b''
  if before==raw:continue
  a,b=before.splitlines(keepends=True),raw.splitlines(keepends=True)
  changes[n]=[[i,j,b''.join(b[k:l]).decode()]for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes()if tag!='equal']
 assert len(changes)<=32
 with ZipFile(old.HERE/'polygon-capsule.zip')as z:header=json.loads(z.read('manifest.json'));policy=z.read('policy.py').decode()
 policy=policy.replace('len(declared) == 15','len(declared) == 6').replace("sum(row['seconds'] == 180 for row in declared.values()) == 14","sum(row['seconds'] == 180 for row in declared.values()) == 6")
 policy=policy.replace("fixed + (len(FIRST) - 1 + 2) * lane_short + lane_long","fixed + (len(FIRST) + 2) * lane_short").replace("fixed + (14 + 2) * lane_short + lane_long","fixed + (len(FIRST) + 2) * lane_short")
 # This forecast draft is not selected by a loader and grants no source permit.
 parts={'changes.json':canonical(changes),'policy.py':policy.encode()};header.update(scope='SHORT_NATIVE_SITL_QUALIFICATION_V1',rolePlan=sha(canonical(json.loads(source['aeris_runtime/assets/release-plan-h13.json'])['roles'])),roles=[[r,s,180]for r,s in zip(ROLES,SLOTS)],diagnostic={**header['diagnostic'],'slot':SLOTS[0]},bootstrap={'launcher.py':sha(launcher),'polygon_capsule.py':sha(loader)},resolved={n:sha(raw)for n,raw in source.items()},members={n:sha(raw)for n,raw in parts.items()})
 out=BytesIO()
 with ZipFile(out,'w',allowZip64=False)as z:
  z.writestr(ZipInfo('manifest.json'),canonical(header),compress_type=ZIP_DEFLATED,compresslevel=9)
  for n,raw in sorted(parts.items()):z.writestr(ZipInfo(n),raw,compress_type=ZIP_BZIP2,compresslevel=9)
 raw=out.getvalue();allocated=allocated_artifact_union(BASE_PATH.parent)+sum(r['artifactBytes']for r in retained)+5*2**20
 # No assumption of deduplication or compression ratio for a new bootstrap.
 bootstrap=sum(((len(raw)+4095)//4096)*4096 for raw in(loader,launcher));zipbound=((len(raw)+4095)//4096)*4096;required=bootstrap+zipbound
 cap=42356736;headroom=cap-allocated
 value={'status':'PREPACKAGE_ADMISSION_REFUSED_ARTIFACT'if required>headroom else'PREPACKAGE_CAPACITY_FITS_NOT_ACTOR_ADMISSION','scope':'SHORT_NATIVE_SITL_QUALIFICATION_V1','roles':list(ROLES),'slots':list(SLOTS),'locksHeld':6,'oldArtifactAndReserveBytes':allocated,'artifactCapBytes':cap,'artifactHeadroomBytes':headroom,'reserveBytes':5*2**20,'proposedZIPLogicalBytes':len(raw),'proposedZIPAllocationBoundBytes':zipbound,'proposedBootstrapAllocationBoundBytes':bootstrap,'proposedIncrementalArtifactBytes':required,'artifactDeficitBytes':max(0,required-headroom),'deltaCount':len(changes),'deltaCap':32,'logicalZIPCap':52*1024,'candidateBytesPublished':False,'candidateFormatActuallyLoaded':False,'actorAuthorityGranted':False,'allOldCandidatesRetained':True,'capsIncreased':False,'diskFreeBytes':shutil.disk_usage(REPO).free,'budgetBoundLimits':'Exact in-memory prototype size, before adding an executing retention checker for the predecessor. This is a lower bound on final work, not a certified package or actor admission.'}
 assert len(raw)<=52*1024
 (AREA/'prepackage-admission.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n');print(json.dumps(value))
