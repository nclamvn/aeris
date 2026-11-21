"""Reproducible isolated 15-role capsule, with a draft round-trip before publish."""
from difflib import SequenceMatcher
from io import BytesIO
import json,os,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED,ZIP_BZIP2
AREA=Path(__file__).resolve().parent
HERE=AREA/'runtime-r2';REPO=AREA.parents[1]
sys.path[:0]=[str(HERE),str(AREA)]
from polygon_capsule import BASE,PARENT,FIRST,SLOTS,sha,canonical,load,parent_sources,use_selected,need,LIMIT
from r2_model import apply
from model15 import ARTIFACT_CAP
BASE_PATH=REPO/'evidence/nativejournal17/candidates'/BASE
PINS='aeris_runtime/assets/pipeline-writer-pins.json'
PLAN='aeris_runtime/assets/release-plan-h13.json'


def initialize():
 os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE,PYTHONDONTWRITEBYTECODE='1')
 sys.path[:0]=[str(BASE_PATH/'source'),str(REPO)]
 from aeris_runtime.candidate import load as directory
 return directory(BASE_PATH,BASE)

def bundle(header,parent,source,policy):
 changes={}
 for name,after in source.items():
  before=parent.get(name)
  if before is None:
   original=BASE_PATH/'source'/name
   before=original.read_bytes() if original.is_file() else b''
  if before==after:continue
  a,b=before.splitlines(keepends=True),after.splitlines(keepends=True)
  changes[name]=[[i,j,b''.join(b[k:l]).decode()]for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes()if tag!='equal']
 parts={'changes.json':canonical(changes),'policy.py':policy}
 manifest={**header,'bootstrap':{n:sha((HERE/n).read_bytes())for n in('polygon_capsule.py','launcher.py')},'members':{n:sha(v)for n,v in parts.items()},'resolved':{n:sha(v)for n,v in source.items()}}
 result=BytesIO()
 with ZipFile(result,'w',allowZip64=False)as z:
  z.writestr(ZipInfo('manifest.json'),canonical(manifest),compress_type=ZIP_DEFLATED,compresslevel=9)
  for n,v in sorted(parts.items()):z.writestr(ZipInfo(n),v,compress_type=ZIP_BZIP2,compresslevel=9)
 return result.getvalue()

def publish(path,raw):
 if path.exists():need(path.read_bytes()==raw,'INTEGRATED02_NO_REPLACEMENT');return
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o444)
 with os.fdopen(fd,'wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())

def draft():
 base=initialize();header,parent,policy,_=parent_sources(BASE_PATH,base);source=apply(parent,BASE_PATH)
 policy=policy.replace(b'84 * 1024',b'404 * 1024').replace(b'len(declared) == 21',b'len(declared) == 15').replace(b'== 20',b'== 14').replace(b'(20 + 2)',b'(14 + 2)')
 policy=policy.replace(b'(s, 180)',b"(s, 760 if r == 'integrated' else 180)")
 # The 760-second integrated role already occupies the long lane, not a short lane.
 policy=policy.replace(b'(len(FIRST) + 2) * lane_short',b'(len(FIRST) - 1 + 2) * lane_short + lane_long')
 header={**header,'parent':PARENT,'scope':'BETA_SIM_INTEGRATED_G0_G4_15',
   'diagnostic':{'additionalBytes':148*1024,'attempts':1,'slot':SLOTS[0]},
   'roles':[[n,s,760 if n=='integrated'else 180]for n,s in zip(FIRST,SLOTS,strict=True)]}
 # Generate the plan from the selected production schema before its own pins.
 with use_selected(HERE/'polygon-capsule.zip',source):
  from aeris_runtime.integrated_release import compatible_plan,config
  plan=compatible_plan();config()
 source[PLAN]=canonical(plan);header['rolePlan']=sha(canonical(plan['roles']))
 source[PINS]=b'{"draft":true}\n'
 # No source/candidate mutation: test actual ZIP decoding from a disposable file.
 with TemporaryDirectory(prefix='.seal-',dir=AREA)as temp:
  path=Path(temp)/'draft.zip';raw=bundle(header,parent,source,policy);publish(path,raw)
  _,resolved,_,_=load(path,sha(raw),BASE_PATH,base)
  with use_selected(path,resolved):
   from aeris_runtime.pipeline_contract import compact_writer_pins
   source[PINS]=compact_writer_pins()
 raw=bundle(header,parent,source,policy)
 need(len(raw)<=LIMIT,'INTEGRATED02_ZIP_LOGICAL_LIMIT')
 return base,header,source,policy,raw

def main():
 base,header,source,policy,raw=draft()
 wrappers=sum((HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py'))
 allocation=((len(raw)+4095)//4096)*4096+wrappers
 need(allocation<=52*1024,'INTEGRATED02_PER_VERSION_BUDGET')
 for slot in SLOTS:need(not os.path.lexists(REPO/'evidence/betarc01'/slot),'INTEGRATED02_UNUSED_SLOT:'+slot)
 publish(HERE/'emulator-spec.json',source['emulator-spec.json'])
 publish(HERE/'polygon-capsule.zip',raw)
 seal,resolved,_,held=load(HERE/'polygon-capsule.zip',sha(raw),BASE_PATH,base)
 result={'status':'SEALED_PENDING_G0_QUALIFICATION','candidateSHA256':sha(raw),'logicalBytes':len(raw),'allocatedBytes':held+wrappers,'roles':seal['roles'],'moduleChanges':len(set(source)),'actorAdmission':False,'artifactCapBytes':ARTIFACT_CAP}
 (AREA/'sealed-r2.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print(json.dumps(result))
if __name__=='__main__':main()
