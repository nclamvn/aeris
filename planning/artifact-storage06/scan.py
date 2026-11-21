"""Read-only census; no permission, byte or namespace mutation."""
import hashlib,json,os,stat,sys
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/guardian-budget05'))
from selected import selection,BASE_PATH
with selection(patched=False):
 from aeris_runtime.candidate import artifact_roots,allocated_artifact_union
 roots=artifact_roots(BASE_PATH.parent);before=allocated_artifact_union(BASE_PATH.parent)
 inodes={};outside=[]
 for root in roots:
  for directory,names,files in os.walk(root,followlinks=False):
   for name in files:
    p=Path(directory)/name;s=p.lstat()
    if not stat.S_ISREG(s.st_mode):continue
    row=inodes.setdefault((s.st_dev,s.st_ino),{'paths':[],'bytes':s.st_size,'mode':stat.S_IMODE(s.st_mode),'flags':s.st_flags,'nlink':s.st_nlink,'blocks':s.st_blocks*512,'mtime_ns':s.st_mtime_ns})
    row['paths'].append(str(p.relative_to(REPO)))
 potential={}
 for key,row in inodes.items():
  # Only readonly source/CAS, never native, receipts, manifests, logs or compressed data.
  if row['mode']&0o222 or row['flags']or not 256<=row['bytes']<=128*1024 or row['nlink']!=len(row['paths']):continue
  if any('/source/aeris_runtime/'not in p and '/objects/'not in p for p in row['paths']):continue
  p=REPO/row['paths'][0];digest=hashlib.sha256(p.read_bytes()).hexdigest();row['sha256']=digest;row['inode']=list(key)
  potential.setdefault((digest,row['mode'],row['bytes']),[]).append(row)
 groups=[]
 for _,rows in potential.items():
  if len(rows)<2:continue
  # Preserve at least the original read-only mode and exact bytes on every path.
  rows.sort(key=lambda r:(r['blocks'],r['paths'][0]));origin=rows[0]
  groups.append({'sha256':origin['sha256'],'bytes':origin['bytes'],'origin':origin,'duplicates':rows[1:],'savings':sum(r['blocks']for r in rows[1:]),'sameMtime':all(r['mtime_ns']==origin['mtime_ns']for r in rows)})
 groups.sort(key=lambda g:g['savings'],reverse=True)
 result={'scope':'READONLY_IMMUTABLE_SOURCE_CAS_ONLY','beforeBytes':before,'artifactRoots':[str(p.relative_to(REPO))for p in roots],'regularInodes':len(inodes),'duplicateGroups':groups,'potentialSavingsBytes':sum(g['savings']for g in groups),'sameMtimeSavingsBytes':sum(g['savings']for g in groups if g['sameMtime'])}
 (AREA/'census.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print(json.dumps({k:result[k]for k in ('beforeBytes','regularInodes','potentialSavingsBytes','sameMtimeSavingsBytes')}));print(json.dumps([{'sha':g['sha256'],'bytes':g['bytes'],'saving':g['savings'],'paths':sum(len(r['paths'])for r in g['duplicates']),'sameMtime':g['sameMtime']}for g in groups[:12]],indent=2))
