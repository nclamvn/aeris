"""One fully source-bound short qualification candidate, with funded artifacts."""
import json,os,re,sys,importlib.util
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile,ZipInfo,ZIP_BZIP2,ZIP_DEFLATED
from difflib import SequenceMatcher
from selected import AREA,REPO,BASE_PATH,selection,old
HERE=AREA/'runtime';ROLES=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon');SLOTS=('m7001','m7002','m7003','r991','m7004','r992')
with selection()as(base,s):source=dict(s)
from polygon_capsule import canonical,sha,parent_sources
_,parent,_,_=parent_sources(BASE_PATH,base)
def publish(path,raw,mode=0o444):
 assert not path.exists();path.parent.mkdir(parents=True,exist_ok=True);fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,mode)
 with os.fdopen(fd,'wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
store=json.loads((AREA/'storage-result-prefund.json').read_text());assert store['headroomBytes']>=20*1024
loader=(HERE/'polygon_capsule.py').read_bytes();launcher=(HERE/'launcher.py').read_bytes()
assert len(loader)<=16384 and len(launcher)<=16384
sp=importlib.util.spec_from_file_location('shortqual_capsule',HERE/'polygon_capsule.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);sys.modules['polygon_capsule']=m
with m.use_selected(HERE/'polygon-capsule.zip',source):
 from aeris_runtime.integrated_release import compatible_plan
 from aeris_runtime.pipeline_contract import compact_writer_pins
 plan=compatible_plan();source['aeris_runtime/assets/release-plan-h13.json']=canonical(plan);source['aeris_runtime/assets/pipeline-writer-pins.json']=compact_writer_pins()
with ZipFile(old.HERE/'polygon-capsule.zip')as z:header=json.loads(z.read('manifest.json'));policy=z.read('policy.py').decode()
policy=policy.replace('len(declared) == 15','len(declared) == 6').replace("sum(row['seconds'] == 180 for row in declared.values()) == 14","sum(row['seconds'] == 180 for row in declared.values()) == 6")
policy=policy.replace("fixed + (len(FIRST) - 1 + 2) * lane_short + lane_long","fixed + (len(FIRST) + 2) * lane_short").replace("fixed + (14 + 2) * lane_short + lane_long","fixed + (len(FIRST) + 2) * lane_short")
changes={}
for n,raw in source.items():
 before=parent.get(n)
 if before is None:
  p=BASE_PATH/'source'/n;before=p.read_bytes()if p.is_file()else b''
 if raw==before:continue
 a,b=before.splitlines(keepends=True),raw.splitlines(keepends=True)
 changes[n]=[[i,j,b''.join(b[k:l]).decode()]for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes()if tag!='equal']
assert len(changes)<=32
parts={'changes.json':canonical(changes),'policy.py':policy.encode()}
header.update(parent=m.PARENT,scope='SHORT_NATIVE_SITL_QUALIFICATION_V1',rolePlan=sha(canonical(plan['roles'])),roles=[[r,s,180]for r,s in zip(ROLES,SLOTS)],diagnostic={**header['diagnostic'],'slot':SLOTS[0]},bootstrap={'launcher.py':sha(launcher),'polygon_capsule.py':sha(loader)},members={n:sha(v)for n,v in parts.items()},resolved={n:sha(v)for n,v in source.items()})
out=BytesIO()
with ZipFile(out,'w',allowZip64=False)as z:
 z.writestr(ZipInfo('manifest.json'),canonical(header),compress_type=ZIP_DEFLATED,compresslevel=9)
 for n,v in sorted(parts.items()):z.writestr(ZipInfo(n),v,compress_type=ZIP_BZIP2,compresslevel=9)
raw=out.getvalue();PIN=sha(raw);manifest,resolved,decoded=m.unpack(raw,PIN,BASE_PATH,base);assert source==resolved
with m.use_selected(HERE/'polygon-capsule.zip',source):
 from aeris_runtime.pipeline_contract import require_closed_contract
 from launcher import current_artifact_union as allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 contract=require_closed_contract();basebytes=allocated_artifact_union(BASE_PATH.parent);retained=retained_campaigns()
zipbytes=((len(raw)+4095)//4096)*4096;boots=sum(row.st_blocks*512 for row in{((HERE/n).stat().st_dev,(HERE/n).stat().st_ino):(HERE/n).stat()for n in('launcher.py','polygon_capsule.py')}.values());specbytes=0 # exact immutable inode is already charged in the retained R3 artifact
projected=4096+basebytes+sum(v['artifactBytes']for v in retained)+zipbytes+boots+specbytes+5*2**20
assert projected<=42356736 and len(raw)<=52*1024
for slot in SLOTS:assert not(REPO/'evidence/betarc01'/slot).exists()
assert source['emulator-spec.json']==(old.HERE/'emulator-spec.json').read_bytes()
os.link(old.HERE/'emulator-spec.json',HERE/'emulator-spec.json');publish(HERE/'polygon-capsule.zip',raw)
assets=HERE/PIN;assets.mkdir(mode=0o700);os.link(BASE_PATH/'native.apk',assets/'native.apk')
fd=os.open(assets,os.O_RDONLY)
try:os.fsync(fd)
finally:os.close(fd)
assert m.load(HERE/'polygon-capsule.zip',PIN,BASE_PATH,base)[1]==source
report={'status':'SEALED_NOT_ACTOR_ADMISSION','candidateSHA256':PIN,'candidatePath':str((HERE/'polygon-capsule.zip').relative_to(REPO)),'logicalBytes':len(raw),'deltaCount':len(changes),'sourceCount':len(source),'roles':manifest['roles'],'artifact':{'projectedBytes':projected,'capBytes':42356736,'reserveBytes':5*2**20,'marginBytes':42356736-projected,'bootstrapBytes':boots,'zipBytes':zipbytes,'specBytes':specbytes,'baseBytes':basebytes,'retained':retained},'contract':contract,'native':base['native'],'guards':header['guards'],'capsRaised':False}
(AREA/'release-lock.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:report[k]for k in('status','candidateSHA256','logicalBytes','deltaCount','artifact')}))
