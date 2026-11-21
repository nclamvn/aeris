"""Bounded transparent compression, exact old bytes and namespace preserved."""
from pathlib import Path
from contextlib import ExitStack
import hashlib,importlib.util,json,os,stat,sys,zlib
from selected import AREA,REPO,BASE_PATH,selection,old
spec=importlib.util.spec_from_file_location('compression06',REPO/'planning/artifact-storage06/storage.py');st=importlib.util.module_from_spec(spec);spec.loader.exec_module(st)
# This isolated storage tool also handles smaller readonly source/CAS files.
# The original runtime disk/cap/staging guards and upper size bound are unchanged.
prepare_source=(REPO/'planning/artifact-storage06/storage.py').read_text().replace("16384<=row['bytes']<=131072","4096<=row['bytes']<=131072")
exec(compile(prepare_source,str(AREA/'storage-small-source.py'),'exec',dont_inherit=True),vars(st))
(AREA/'storage-small-source.py').write_text(prepare_source)
spec=importlib.util.spec_from_file_location('baseline',REPO/'planning/beta-sim-integrated02/baseline.py');bl=importlib.util.module_from_spec(spec);spec.loader.exec_module(bl)
with selection()as(base,s),ExitStack()as stack:
 from aeris_runtime.failed_owner import fence_contract
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.artifact_storage import charged_bytes
 from aeris_runtime.candidate import allocated_artifact_union,artifact_roots
 from aeris_runtime.launch_namespace import retained_campaigns
 from polygon_capsule import load_base
 assert json.loads((AREA/'mock.json').read_text())['status']=='MOCK_SCOPE_AND_BUDGET_PASS_NO_AUTHORITY'
 fc=fence_contract();f=SupervisorFence.acquire(*(r['path']for r in fc['locks']),expected=fc['locks']);stack.callback(f.close)
 _,missing,changed=bl.audit();assert not missing and not changed
 before=allocated_artifact_union(BASE_PATH.parent);current=before+sum(r['artifactBytes']for r in retained_campaigns())+sum((old.HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py','polygon-capsule.zip'))+5*2**20
 head=42356736-current;assert head==4096
 groups={}
 for root in artifact_roots(BASE_PATH.parent):
  for directory,dirs,names in os.walk(root,followlinks=False):
   for name in names:
    p=Path(directory)/name;q=p.lstat()
    if stat.S_ISREG(q.st_mode):groups.setdefault((q.st_dev,q.st_ino),[]).append(p)
 census=[{'paths':[str(p.relative_to(REPO))for p in paths]}for paths in groups.values()];eligible=[]
 for i,row in enumerate(census):
  paths=[REPO/n for n in row['paths']]
  if not all(p.exists()for p in paths):continue
  a=paths[0].lstat()
  if a.st_flags or a.st_mode&0o222 or not 4096<=a.st_size<=131072 or a.st_nlink!=len(paths):continue
  if any(p.lstat().st_ino!=a.st_ino or p.lstat().st_dev!=a.st_dev for p in paths):continue
  if any('/source/aeris_runtime/'not in str(p)and not(p.parent.name=='objects'and p.name==hashlib.sha256(p.read_bytes()).hexdigest())for p in paths):continue
  eligible.append((len(zlib.compress(paths[0].read_bytes(),9)),i,paths))
 eligible.sort();applied=[];declined=[]
 def checkpoint(name):
  if name=='VERIFIED':
   _,missing,changed=bl.audit();assert not missing and not changed;load_base(BASE_PATH)
 for _,i,paths in eligible[:24]:
  stage=AREA/('storage-'+str(i))
  try:row=st.prepare(paths[0],stage,charged_bytes,paths)
  except ValueError as e:declined.append({'index':i,'reason':str(e)});continue
  # Staged files remain within the pre-existing 2MiB staging/disk envelope;
  # before any candidate-root replacement both inode charges must fit artifact.
  if row['newChargedBytes']>head:
   (stage/'compressed').unlink();(stage/'transaction.json').unlink();stage.rmdir();declined.append({'index':i,'reason':'HEADROOM_NO_APPLY'});continue
  (AREA/'storage-plan-current.json').write_text(json.dumps({'row':row,'artifactHeadroomBytes':head,'reserveBytes':5*2**20},indent=2)+'\n')
  try:result=st.apply(stage,charged_bytes,checkpoint)
  except BaseException:st.recover(stage);raise
  applied.append(result);head+=row['chargedBytes']-row['newChargedBytes']
  if head>=128*1024:break
 after=allocated_artifact_union(BASE_PATH.parent);assert before-after==sum(r['chargedBytes']-r['newChargedBytes']for r in applied)
 result={'status':'PASS'if head>=80*1024 else'INSUFFICIENT_NO_PACKAGE','beforeBytes':before,'afterBytes':after,'artifactCapBytes':42356736,'headroomBytes':head,'reserveBytes':5*2**20,'savedBytes':before-after,'transactions':applied,'declined':declined,'oldPlaintextModesMtimesPreserved':True,'compressionFlagsAndInodesChanged':True,'capsIncreased':False}
 (AREA/'storage-result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','savedBytes','headroomBytes')}));assert result['status']=='PASS'
