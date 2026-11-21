from pathlib import Path
import importlib.util,json,tempfile,sys,hashlib
from contextlib import ExitStack
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/capture10'))
from sealed_selection import selection
sp=importlib.util.spec_from_file_location('storage06',REPO/'planning/artifact-storage06/storage.py');st=importlib.util.module_from_spec(sp);sp.loader.exec_module(st)
rows=[]
with selection():
 from aeris_runtime.artifact_storage import charged_bytes
 from aeris_runtime.candidate import read_manifest
 for failure in(None,'BACKUP','REPLACED','VERIFIED','STAGED_BYTES'):
  with tempfile.TemporaryDirectory(prefix='.package13-',dir=AREA)as tmp:
   h=Path(tmp);c=h/'candidate';c.mkdir();target=c/'candidate.json';v={'format':'mock-storage-fixture-not-runtime-candidate','items':{str(i):'same source original '*6 for i in range(400)}};raw=(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode();target.write_bytes(raw);target.chmod(0o444);origin=target.stat();oldcharge=charged_bytes(target,origin);stage=h/'staging';r=st.prepare(target,stage,charged_bytes)
   assert target.stat().st_nlink==1 and r['newChargedBytes']<oldcharge and r['newChargedBytes']>4096
   assert r['stagingPeakBytes']<=2*2**20
   cap=oldcharge+4096;trace=[]
   def checkpoint(name):
    current=charged_bytes(target,target.stat());assert current<=cap;assert target.read_bytes()==raw and read_manifest(c)==v
    trace.append({'phase':name,'artifactBytes':current,'cap':cap})
    if name==failure:raise RuntimeError('INJECTED_'+failure)
   if failure=='STAGED_BYTES':
    (stage/'compressed').chmod(0o644);(stage/'compressed').write_bytes(b'bad');(stage/'compressed').chmod(0o444)
    try:st.apply(stage,charged_bytes,checkpoint)
    except(ValueError,OSError):pass
    else:raise AssertionError('WRONG_STAGE_ACCEPTED')
   else:
    try:st.apply(stage,charged_bytes,checkpoint)
    except RuntimeError as e:assert str(e)=='INJECTED_'+failure;st.recover(stage)
   assert target.read_bytes()==raw and target.stat().st_mode&511==origin.st_mode&511 and target.stat().st_mtime_ns==origin.st_mtime_ns and target.stat().st_nlink==1
   if failure in('BACKUP','REPLACED','VERIFIED'):assert target.stat().st_ino==origin.st_ino and not target.stat().st_flags
   rows.append({'case':failure or'COMMIT','pass':True,'oldBytes':oldcharge,'compressedBytes':r['newChargedBytes'],'headroomBytes':4096,'checkpointTrace':trace,'runtimeAuthority':False})
result={'status':'PASS','cases':rows,'oldLogicalBytesPreserved':True,'scratchRemaining':[],'guardChanges':False};(AREA/'storage-mock.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print('storage mock PASS',len(rows))
