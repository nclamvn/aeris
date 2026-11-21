"""One successor containing the tested Guardian05 funding fix; all caps fixed."""
import importlib.util,json,os,re,sys
from pathlib import Path
from io import BytesIO
from difflib import SequenceMatcher
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED,ZIP_BZIP2
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=AREA/'runtime';OLD=REPO/'planning/artifact-storage06/runtime';PREFIX='lock-contract07'
sys.path.insert(0,str(AREA))
from selected import selection,BASE_PATH,PIN as OLD_PIN
with selection()as(base,selected_source):source=dict(selected_source)
from polygon_capsule import parent_sources,canonical,sha
_,parent,_,_=parent_sources(BASE_PATH,base)
SLOTS=('m5701','m5702','m5703','r945','m5704','r946','r947','m5705','r948','r949','m5706','m5707','r950','m5708','r951')
def publish(path,raw,mode=0o444):
 if path.exists():assert path.read_bytes()==raw;return
 path.parent.mkdir(parents=True,exist_ok=True)
 fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,mode)
 with os.fdopen(fd,'wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
with ZipFile(OLD/'polygon-capsule.zip')as z:header=json.loads(z.read('manifest.json'));policy=z.read('policy.py')
for n,raw in list(source.items()):
 if n.endswith('.py')or n in('emulator-spec.json','avd-index.ini'):
  source[n]=raw.replace(b'artifact-storage06',PREFIX.encode())
cfg=json.loads(source['aeris_runtime/assets/integrated-release.json']);oldslots=tuple(r['slot']for r in cfg['steps'])
cfg.update(metadataRoot='evidence/betarc01/release-runtime-'+PREFIX,profileHome='.local/betaintegrated01/betasim-runtime-'+PREFIX,profileSpec='planning/'+PREFIX+'/runtime/emulator-spec.json')
for step,slot in zip(cfg['steps'],SLOTS,strict=True):step.update(slot=slot,run=step['run'].replace('artifact-storage06',PREFIX))
source['aeris_runtime/assets/integrated-release.json']=canonical(cfg)
source['aeris_runtime/polygon_admission.py']=source['aeris_runtime/polygon_admission.py'].replace(repr(oldslots).encode(),repr(SLOTS).encode())
source['aeris_runtime/raw_retention.py']=re.sub(rb'^ROLE_RUNS = .*$',('ROLE_RUNS = '+repr({r['slot']:r['run']for r in cfg['steps']})).encode(),source['aeris_runtime/raw_retention.py'],flags=re.M)
# Retain C4 and charge all its bootstrap allocations; it never spent an actor attempt.
block="""    area=repo/'planning/artifact-storage06/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='f5e5d77678c934a9773671d7a28a483b3ff30c8a9b4f10a70f2394070850b658','EXACT_RETAINED_C6')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C6_BOOTSTRAP');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/artifact-storage06-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False)
    require(sha(terminal)=='431496c6b3886436d1525fc3edced07ef1f250561a12c684fa08694f27d4c6b5','EXACT_RETAINED_C6_FAILURE')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'artifact-storage06','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
"""
assert source['aeris_runtime/launch_namespace.py'].count(b'    return result\n')==1
source['aeris_runtime/launch_namespace.py']=source['aeris_runtime/launch_namespace.py'].replace(b'    return result\n',block.encode()+b'    return result\n')
# Every byte of the immediate failed case and escrow remains in the retained inventory.
source['aeris_runtime/inventory.py']=source['aeris_runtime/inventory.py'].replace(b"'m5401'}))",b"'m5401','m5601'}))").replace(b"'release-runtime-beta-sim-integrated02-r2')",b"'release-runtime-beta-sim-integrated02-r2','release-runtime-artifact-storage06')")
loader=re.sub(rb'^SLOTS = .*$',('SLOTS = '+repr(SLOTS)).encode(),(OLD/'polygon_capsule.py').read_bytes(),flags=re.M)
publish(HERE/'polygon_capsule.py',loader,0o644);publish(HERE/'launcher.py',(OLD/'launcher.py').read_bytes(),0o644)
spec=importlib.util.spec_from_file_location('new_capsule',HERE/'polygon_capsule.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);sys.modules['polygon_capsule']=mod
specvalue=json.loads(source['emulator-spec.json']);specvalue['prerequisites']['avdIndex']['sha256']=sha(source['avd-index.ini']);source['emulator-spec.json']=canonical(specvalue)
with mod.use_selected(HERE/'polygon-capsule.zip',source):
 from aeris_runtime.integrated_release import compatible_plan,config
 plan=compatible_plan();config()
source['aeris_runtime/assets/release-plan-h13.json']=canonical(plan)
with mod.use_selected(HERE/'polygon-capsule.zip',source):
 from aeris_runtime.pipeline_contract import compact_writer_pins
 source['aeris_runtime/assets/pipeline-writer-pins.json']=compact_writer_pins()
header.update(rolePlan=sha(canonical(plan['roles'])),roles=[[n,s,sec]for(n,_,sec),s in zip(header['roles'],SLOTS,strict=True)],diagnostic={**header['diagnostic'],'slot':SLOTS[0]})
changes={}
for n,raw in source.items():
 before=parent.get(n)
 if before is None:
  p=BASE_PATH/'source'/n;before=p.read_bytes()if p.is_file()else b''
 if before==raw:continue
 a,b=before.splitlines(keepends=True),raw.splitlines(keepends=True)
 changes[n]=[[i,j,b''.join(b[k:l]).decode()]for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes()if tag!='equal']
parts={'changes.json':canonical(changes),'policy.py':policy}
manifest={**header,'bootstrap':{n:sha((HERE/n).read_bytes())for n in('launcher.py','polygon_capsule.py')},'members':{n:sha(v)for n,v in parts.items()},'resolved':{n:sha(v)for n,v in source.items()}}
out=BytesIO()
with ZipFile(out,'w',allowZip64=False)as z:
 z.writestr(ZipInfo('manifest.json'),canonical(manifest),compress_type=ZIP_DEFLATED,compresslevel=9)
 for n,raw in sorted(parts.items()):z.writestr(ZipInfo(n),raw,compress_type=ZIP_BZIP2,compresslevel=9)
raw=out.getvalue();PIN=sha(raw);seal,resolved,decoded=mod.unpack(raw,PIN,BASE_PATH,base)
assert resolved==source and decoded==policy and len(changes)<=32
with mod.use_selected(HERE/'polygon-capsule.zip',resolved):
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.launch_namespace import retained_campaigns
 contract=require_closed_contract();retained=retained_campaigns();baseBytes=allocated_artifact_union(BASE_PATH.parent)
wrappers=sum((HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py'));zipBytes=((len(raw)+4095)//4096)*4096
projected=baseBytes+sum(r['artifactBytes']for r in retained)+wrappers+zipBytes+5*2**20
result={'status':'DRAFT_MANIFEST_PINS_VERIFIED','candidateSHA256':PIN,'logicalBytes':len(raw),'deltaCount':len(changes),'sourceCount':len(source),'contract':contract,'artifact':{'baseAllocatedBytes':baseBytes,'retained':retained,'bootstrapBytes':wrappers,'zipAllocatedUpperBytes':zipBytes,'reserveBytes':5*2**20,'capBytes':42356736,'projectedBytes':projected,'marginBytes':42356736-projected,'fits':projected<=42356736},'guards':header['guards'],'authority':False}
(AREA/'qualification.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
assert result['artifact']['fits'],result['artifact']
for slot in SLOTS:assert not(REPO/'evidence/betarc01'/slot).exists()
publish(HERE/'emulator-spec.json',source['emulator-spec.json']);publish(HERE/'polygon-capsule.zip',raw)
assert mod.load(HERE/'polygon-capsule.zip',PIN,BASE_PATH,base)[1]==source
result.update(status='SEALED_NOT_ACTOR_ADMISSION',sourceSHA256=seal['resolved'],native=base['native'],candidatePath=str((HERE/'polygon-capsule.zip').relative_to(REPO)),roles=seal['roles'])
(AREA/'release-lock.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:result[k]for k in('status','candidateSHA256','logicalBytes','deltaCount','artifact')}))
