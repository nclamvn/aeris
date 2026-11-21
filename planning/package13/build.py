"""One fully source-bound short qualification candidate, with funded artifacts."""
import json,os,re,sys,importlib.util
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile,ZipInfo,ZIP_BZIP2,ZIP_DEFLATED
from difflib import SequenceMatcher
from selected import AREA,REPO,BASE_PATH,selection,old
HERE=AREA/'runtime';ROLES=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon');SLOTS=('m6101','m6102','m6103','r973','m6104','r974')
with selection()as(base,s):source=dict(s)
from polygon_capsule import canonical,sha,parent_sources
_,parent,_,_=parent_sources(BASE_PATH,base)
def publish(path,raw,mode=0o444):
 assert not path.exists();path.parent.mkdir(parents=True,exist_ok=True);fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,mode)
 with os.fdopen(fd,'wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
store=json.loads((AREA/'storage-result.json').read_text());assert store['status']=='PASS'and store['headroomBytes']>=52*1024+2*16384+4096
loader=(old.HERE/'polygon_capsule.py').read_bytes();loader=re.sub(rb'^FIRST = .*$',('FIRST = '+repr(ROLES)).encode(),loader,flags=re.M);loader=re.sub(rb'^SLOTS = .*$',('SLOTS = '+repr(SLOTS)).encode(),loader,flags=re.M)
loader=loader.replace(b"'BETA_SIM_INTEGRATED_G0_G4_15'",b"'SHORT_NATIVE_SITL_QUALIFICATION_V1'").replace(b'len(roles) == 15',b'len(roles) == 6')
launcher=(old.HERE/'launcher.py').read_bytes()
# Charge the standalone source-bound spec too in this new format's launch cut.
launcher=launcher.replace(b'allocated += sum(p.stat()',b"allocated += (HERE/'emulator-spec.json').stat().st_blocks * 512\n    allocated += sum(p.stat()")
publish(HERE/'polygon_capsule.py',loader,0o644);publish(HERE/'launcher.py',launcher,0o644)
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
header.update(scope='SHORT_NATIVE_SITL_QUALIFICATION_V1',rolePlan=sha(canonical(plan['roles'])),roles=[[r,s,180]for r,s in zip(ROLES,SLOTS)],diagnostic={**header['diagnostic'],'slot':SLOTS[0]},bootstrap={'launcher.py':sha(launcher),'polygon_capsule.py':sha(loader)},members={n:sha(v)for n,v in parts.items()},resolved={n:sha(v)for n,v in source.items()})
out=BytesIO()
with ZipFile(out,'w',allowZip64=False)as z:
 z.writestr(ZipInfo('manifest.json'),canonical(header),compress_type=ZIP_DEFLATED,compresslevel=9)
 for n,v in sorted(parts.items()):z.writestr(ZipInfo(n),v,compress_type=ZIP_BZIP2,compresslevel=9)
raw=out.getvalue();PIN=sha(raw);manifest,resolved,decoded=m.unpack(raw,PIN,BASE_PATH,base);assert source==resolved
with m.use_selected(HERE/'polygon-capsule.zip',source):
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 contract=require_closed_contract();basebytes=allocated_artifact_union(BASE_PATH.parent);retained=retained_campaigns()
zipbytes=((len(raw)+4095)//4096)*4096;boots=sum((HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py'));specbytes=((len(source['emulator-spec.json'])+4095)//4096)*4096
projected=basebytes+sum(v['artifactBytes']for v in retained)+zipbytes+boots+specbytes+5*2**20
assert projected<=42356736 and len(raw)<=52*1024
for slot in SLOTS:assert not(REPO/'evidence/betarc01'/slot).exists()
publish(HERE/'emulator-spec.json',source['emulator-spec.json']);publish(HERE/'polygon-capsule.zip',raw)
assert m.load(HERE/'polygon-capsule.zip',PIN,BASE_PATH,base)[1]==source
report={'status':'SEALED_NOT_ACTOR_ADMISSION','candidateSHA256':PIN,'candidatePath':str((HERE/'polygon-capsule.zip').relative_to(REPO)),'logicalBytes':len(raw),'deltaCount':len(changes),'sourceCount':len(source),'roles':manifest['roles'],'artifact':{'projectedBytes':projected,'capBytes':42356736,'reserveBytes':5*2**20,'marginBytes':42356736-projected,'bootstrapBytes':boots,'zipBytes':zipbytes,'specBytes':specbytes,'baseBytes':basebytes,'retained':retained},'contract':contract,'native':base['native'],'guards':header['guards'],'capsRaised':False}
(AREA/'release-lock.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:report[k]for k in('status','candidateSHA256','logicalBytes','deltaCount','artifact')}))
