"""Verify prospective manifest/pins entirely in memory, never an artifact write."""
import ast,hashlib,json,sys
from io import BytesIO
from difflib import SequenceMatcher
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED,ZIP_BZIP2
from selected import AREA,REPO,HERE,BASE_PATH,PIN,original,sha
from polygon_capsule import parent_sources,canonical,unpack,use_selected
base,source=original()
with ZipFile(HERE/'polygon-capsule.zip')as z:
 header=json.loads(z.read('manifest.json'));policy=z.read('policy.py')
_,parent,_,_=parent_sources(BASE_PATH,base)
for p in (AREA/'source').glob('*.py'):source['aeris_runtime/'+p.name]=p.read_bytes()
PINS='aeris_runtime/assets/pipeline-writer-pins.json'
with use_selected(HERE/'polygon-capsule.zip',source):
 from aeris_runtime.pipeline_contract import compact_writer_pins
 source[PINS]=compact_writer_pins()
changes={}
for name,after in source.items():
 before=parent.get(name)
 if before is None:
  p=BASE_PATH/'source'/name;before=p.read_bytes()if p.is_file()else b''
 if before==after:continue
 a,b=before.splitlines(keepends=True),after.splitlines(keepends=True)
 changes[name]=[[i,j,b''.join(b[k:l]).decode()]for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes()if tag!='equal']
parts={'changes.json':canonical(changes),'policy.py':policy}
manifest={**header,'members':{n:sha(v)for n,v in parts.items()},'resolved':{n:sha(v)for n,v in source.items()}}
buf=BytesIO()
with ZipFile(buf,'w',allowZip64=False)as z:
 z.writestr(ZipInfo('manifest.json'),canonical(manifest),compress_type=ZIP_DEFLATED,compresslevel=9)
 for n,v in sorted(parts.items()):z.writestr(ZipInfo(n),v,compress_type=ZIP_BZIP2,compresslevel=9)
raw=buf.getvalue();seal,resolved,decoded_policy=unpack(raw,sha(raw),BASE_PATH,base)
assert source==resolved and decoded_policy==policy and len(changes)<=32
with use_selected(HERE/'polygon-capsule.zip',resolved):
 from aeris_runtime.pipeline_contract import require_closed_contract
 contract=require_closed_contract()
assert seal['guards']==header['guards']
result={'status':'PASS_IN_MEMORY_MANIFEST_PINS_AND_CATALOGUE','provenance':'UNSTORED_DRAFT_BYTES_NOT_A_SELECTED_EXECUTABLE_CANDIDATE','draftSHA256':sha(raw),'draftLogicalBytes':len(raw),'minimumZIPAllocationBytes':((len(raw)+4095)//4096)*4096,'changedEntries':len(changes),'sourceEntries':len(source),'guardsUnchanged':True,'policyByteIdenticalToC4':True,'closedContract':contract,'artifactCapBytes':42356736,'currentAndReserveBytes':42356736,'minimumForecastBytesWithoutAnyNewBootstrap':42356736+((len(raw)+4095)//4096)*4096,'artifactFits':False,'candidateWritten':False,'actorAuthority':False}
(AREA/'draft-manifest-check.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:result[k]for k in ('status','changedEntries','sourceEntries','draftLogicalBytes','minimumZIPAllocationBytes','artifactFits','candidateWritten')}))
