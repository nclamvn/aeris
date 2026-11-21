"""Pure in-memory assembly forecast. Refuses publication when any role is unfunded."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED,ZIP_BZIP2
from difflib import SequenceMatcher
import json,hashlib
from selected import AREA,REPO,HERE,BASE_PATH,PARENT_HERE,PARENT,SLOTS,ROLES,draft_sources,load,canonical
sha=lambda b:hashlib.sha256(b).hexdigest()
def assemble():
 base,s=draft_sources();_,parent,_,_=load(PARENT_HERE/'polygon-capsule.zip',PARENT,BASE_PATH,base)
 # Reuse the verified full engine through a small digest-bound dispatcher; never duplicate 32 KiB.
 prior=REPO/'planning/native-e2e01r3/runtime'
 old_dispatch=(PARENT_HERE/'launcher.py').read_text();prefix=old_dispatch[:old_dispatch.index('_ENGINE_RECORDS=')]
 start=prefix.index('def _engine_spec_charge():');prefix=prefix[:start]+'''def _engine_spec_charge():
 current=_ENGINE_HERE/'emulator-spec.json'
 _engine_read(current,'''+repr(sha(s['emulator-spec.json']))+''')
 item=current.stat()
 if item.st_nlink!=1:raise ValueError('SPEC_EXCLUSIVE_INODE')
 return item.st_blocks*512

'''
 raw_launcher=(prior/'launcher.py').read_bytes();raw_loader=(prior/'polygon_capsule.py').read_bytes()
 effective_launcher=raw_launcher.decode().replace("    allocated += (HERE/'emulator-spec.json').stat().st_blocks * 512\n    allocated += sum(p.stat().st_blocks * 512 for p in (Path(__file__), LOADER))\n","    allocated += _engine_spec_charge()\n    allocated += _engine_bootstrap_charge()\n")
 assert effective_launcher!=raw_launcher.decode()
 loader=raw_loader.decode().replace("PARENT = '48dfc86857ce76bf93ce87614df949789462eae6abbefa1123d798644da159a6'","PARENT = "+repr(PARENT)).replace("SLOTS = ('m6901', 'm6902', 'm6903', 'r989', 'm6904', 'r990')","SLOTS = "+repr(SLOTS)).replace("'planning/native-e2e01r2/runtime'",repr(str(PARENT_HERE.relative_to(REPO)))).replace("'df4141810715e8a1fcf8824ee01c00b20a8e36d1d9148a2a5e9107bc23bb2823'",repr(sha((PARENT_HERE/'polygon_capsule.py').read_bytes())))
 records={}
 for name,before,after in(('launcher.py',raw_launcher,effective_launcher.encode()),('polygon_capsule.py',raw_loader,loader.encode())):
  a,b=before.splitlines(keepends=True),after.splitlines(keepends=True);edits=[[i,j,b''.join(b[k:l]).decode()]for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes()if tag!='equal']
  compile(after,name,'exec',dont_inherit=True)
  records[name]=dict(parentSHA256=sha(before),effectiveSHA256=sha(after),edits=edits,effectiveBytes=len(after))
 suffix=old_dispatch[old_dispatch.index('\n_name=_Path(__file__).name'):]
 bootstrap=(prefix+'_ENGINE_RECORDS='+repr(records)+suffix).encode();assert len(bootstrap)<=16384
 changes={}
 for n,raw in s.items():
  before=parent.get(n)
  if before is None:
   p=BASE_PATH/'source'/n;before=p.read_bytes()if p.is_file()else b''
  if raw==before:continue
  a,b=before.splitlines(keepends=True),raw.splitlines(keepends=True)
  changes[n]=[[i,j,b''.join(b[k:l]).decode()]for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes()if tag!='equal']
 assert len(changes)<=32
 with ZipFile(PARENT_HERE/'polygon-capsule.zip')as z:header=json.loads(z.read('manifest.json'));policy=z.read('policy.py')
 parts={'changes.json':canonical(changes),'policy.py':policy};plan=json.loads(s['aeris_runtime/assets/release-plan-h13.json'])
 header.update(parent=PARENT,rolePlan=sha(canonical(plan['roles'])),roles=[[r,q,180]for r,q in zip(ROLES,SLOTS)],diagnostic={**header['diagnostic'],'slot':SLOTS[0]},bootstrap={n:sha(bootstrap)for n in('launcher.py','polygon_capsule.py')},members={n:sha(v)for n,v in parts.items()},resolved={n:sha(v)for n,v in s.items()})
 out=BytesIO()
 with ZipFile(out,'w',allowZip64=False)as z:
  z.writestr(ZipInfo('manifest.json'),canonical(header),compress_type=ZIP_DEFLATED,compresslevel=9)
  for n,v in sorted(parts.items()):z.writestr(ZipInfo(n),v,compress_type=ZIP_BZIP2,compresslevel=9)
 raw=out.getvalue();assert len(raw)<=52*1024
 # Independent lossless delta reconstruction, without pretending a nonexistent ZIP was executed.
 from polygon_capsule import restore
 resolved=dict(parent)
 for n,edits in changes.items():
  before=parent.get(n)
  if before is None:
   p=BASE_PATH/'source'/n;before=p.read_bytes()if p.is_file()else b''
  resolved[n]=restore(edits,before)
 assert resolved==s
 for n,v in s.items():
  if n.endswith('.py'):compile(v,n,'exec',dont_inherit=True)
 return raw,bootstrap,s,dict(candidateSHA256=sha(raw),candidateLogicalBytes=len(raw),bootstrapLogicalBytes=len(bootstrap),deltaCount=len(changes),sourceCount=len(s),zipPhysicalForecastBytes=((len(raw)+4095)//4096)*4096,bootstrapPhysicalForecastBytes=((len(bootstrap)+4095)//4096)*4096,specPhysicalForecastBytes=4096,apkAliasForecastBytes=0)
if __name__=='__main__':
 raw,bootstrap,source,report=assemble();report['ownArtifactPhysicalForecastBytes']=sum(report[n]for n in('zipPhysicalForecastBytes','bootstrapPhysicalForecastBytes','specPhysicalForecastBytes','apkAliasForecastBytes'))
 report.update(status='ASSEMBLED_IN_MEMORY_NOT_PUBLISHED',sealed=False,admission=False,reason='Integrated live raw console source; independent fault gates and actual sealed admission still required.',actorsStarted=False,capsRaised=False,reserveRequiredBytes=5*2**20)
 (AREA/'assembly-forecast.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report))
