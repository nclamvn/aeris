"""APFS fixtures, no historical artifact writes; outputs are scoped mock evidence."""
import json,os,shutil,sys
from pathlib import Path
from storage import prepare,apply,recover,sha,write
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/guardian-budget05'))
from selected import selection
with selection(patched=False):
 from aeris_runtime.artifact_storage import charged_bytes
 charge=charged_bytes
results=[];fixtures=AREA/'fixtures'
if fixtures.exists():raise ValueError('NO_FIXTURE_OVERWRITE')
fixtures.mkdir()
def fixture(name):
 p=fixtures/name;p.mkdir();target=p/'object';target.write_bytes((b'actual source plaintext / scope / sha / guard\n'*1800));target.chmod(0o444);return p,target
try:
 p,t=fixture('commit');head=sha(t);r=prepare(t,p/'stage',charge);out=apply(p/'stage',charge)
 assert sha(t)==head and recover(p/'stage')=='COMMITTED'and t.stat().st_nlink==1
 results.append({'case':'commit-readback-restart','PASS':True,'saving':r['chargedBytes']-r['newChargedBytes']})
 for at in('BACKUP','REPLACED','VERIFIED'):
  p,t=fixture('fault-'+at);old=t.stat().st_ino;head=sha(t);prepare(t,p/'stage',charge)
  def fault(name):
   if name==at:raise InterruptedError(at)
  try:apply(p/'stage',charge,fault)
  except InterruptedError:pass
  else:raise AssertionError('fault absent')
  assert recover(p/'stage')=='ROLLED_BACK'and t.stat().st_ino==old and sha(t)==head
  results.append({'case':'interrupted-'+at+'-restart-rollback','PASS':True})
 for at in('BACKUP','REPLACED','ALIAS-0','VERIFIED',None):
  p,t=fixture('multi-'+str(at));aliases=[t,p/'a',p/'b']
  for alias in aliases[1:]:os.link(t,alias)
  old=t.stat().st_ino;head=sha(t);prepare(t,p/'stage',charge,aliases)
  def fault(name):
   if name==at:raise InterruptedError(at)
  try:apply(p/'stage',charge,fault)
  except InterruptedError:assert recover(p/'stage')=='ROLLED_BACK'
  else:assert at is None and recover(p/'stage')=='COMMITTED'
  assert all(sha(x)==head and x.stat().st_nlink==3 for x in aliases)
  assert len({x.stat().st_ino for x in aliases})==1
  if at:assert t.stat().st_ino==old
  results.append({'case':'multi-alias-'+str(at),'PASS':True})
 for kind in('writable','extra-link','symlink','source-drift','charge-drift'):
  p,t=fixture(kind)
  if kind=='writable':t.chmod(0o644)
  if kind=='extra-link':os.link(t,p/'foreign')
  if kind=='symlink':os.rename(t,p/'real');t.symlink_to(p/'real')
  try:
   prepare(t,p/'stage',charge)
   if kind=='source-drift':t.chmod(0o644);t.write_bytes(b'corrupt');t.chmod(0o444)
   apply(p/'stage',(lambda path,value:charge(path,value)+4096)if kind=='charge-drift'else charge)
  except ValueError as e:results.append({'case':'refuse-'+kind,'PASS':True,'error':str(e)})
  else:raise AssertionError('not refused '+kind)
 write(AREA/'mock-storage-recheck.json',{'status':'PASS','scenarioCount':len(results),'scope':'REAL_APFS_FIXTURES_NO_RUNTIME_ACTORS','cases':results})
 print(json.dumps(results,indent=2))
finally:shutil.rmtree(fixtures)
