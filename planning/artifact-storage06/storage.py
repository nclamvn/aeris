"""Exact-byte, single-link CAS compression transaction. No runtime authority."""
import hashlib,json,os,shutil,stat,subprocess
from pathlib import Path

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):
 raw=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
 with path.open('wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
def syncdir(path):
 fd=os.open(path,os.O_RDONLY)
 try:os.fsync(fd)
 finally:os.close(fd)
def identity(path,links=1):
 if path.resolve()!=path.absolute():raise ValueError('TARGET_PATH_SYMLINK')
 s=path.lstat()
 if not stat.S_ISREG(s.st_mode)or s.st_mode&0o222 or s.st_nlink!=links or s.st_flags:raise ValueError('TARGET_NOT_EXACT_READONLY_LINK_SET')
 return {'sha256':sha(path),'mode':stat.S_IMODE(s.st_mode),'bytes':s.st_size,'mtime_ns':s.st_mtime_ns,'atime_ns':s.st_atime_ns,'inode':s.st_ino,'dev':s.st_dev,'chargedBytes':s.st_blocks*512}
def matches(path,row,*,original=False):
 s=path.lstat()
 if not stat.S_ISREG(s.st_mode)or stat.S_IMODE(s.st_mode)!=row['mode']or s.st_size!=row['bytes']or s.st_mtime_ns!=row['mtime_ns']or sha(path)!=row['sha256']:raise ValueError('PLAINTEXT_OR_METADATA_DRIFT')
 if original and(s.st_ino!=row['inode']or s.st_dev!=row['dev']or s.st_flags):raise ValueError('PREIMAGE_INODE_DRIFT')
def prepare(target,stage,charge,aliases=None):
 if stage.exists():raise ValueError('STAGE_EXISTS')
 aliases=list(aliases or [target]);assert len(set(aliases))==len(aliases)and target==aliases[0]
 row=identity(target,len(aliases))
 for p in aliases:
  observed=identity(p,len(aliases))
  if any(observed[k]!=row[k]for k in observed if k!='atime_ns'):raise ValueError('ALIAS_SET_DRIFT')
 if not 16384<=row['bytes']<=131072:raise ValueError('SOURCE_BOUND')
 if shutil.disk_usage(target).free<10*2**30+256*2**20+2*2**20:raise ValueError('STAGING_DISK')
 stage.mkdir();row['target']=str(target.absolute());row['aliases']=[str(p.absolute())for p in aliases]
 try:
  subprocess.run(['/usr/bin/ditto','--hfsCompression','--noclone','--noextattr','--noqtn',str(target),str(stage/'compressed')],check=True,timeout=5,capture_output=True)
  out=stage/'compressed';out.chmod(row['mode']);os.utime(out,ns=(row['atime_ns'],row['mtime_ns']));matches(out,row)
  s=out.lstat();cost=charge(out,s)
  if not s.st_flags&32 or cost>=row['chargedBytes']:raise ValueError('NO_PROVEN_SAVING')
  if cost+row['chargedBytes']>2*2**20:raise ValueError('STAGING_BOUND')
  with out.open('rb')as f:os.fsync(f.fileno())
  row.update(newChargedBytes=cost,state='PREPARED',stagingPeakBytes=cost+row['chargedBytes'])
  write(stage/'transaction.json',row);syncdir(stage);return row
 except BaseException:
  shutil.rmtree(stage);raise
def recover(stage):
 row=json.loads((stage/'transaction.json').read_text());target=Path(row['target']);backup=stage/'original'
 if row['state']=='COMMITTED':
  for p in map(Path,row.get('aliases',[row['target']])):matches(p,row)
  if backup.exists():matches(backup,row,original=True);backup.unlink();syncdir(stage)
  return 'COMMITTED'
 if backup.exists():
  matches(backup,row,original=True)
  for i,p in enumerate(map(Path,row['aliases'])):
   if p.exists()and p.lstat().st_ino==row['inode']and p.lstat().st_dev==row['dev']:continue
   temporary=stage/('rollback-'+str(i));os.link(backup,temporary);os.replace(temporary,p);syncdir(p.parent)
  backup.unlink();syncdir(stage)
 for p in map(Path,row['aliases']):matches(p,row,original=True)
 row['state']='ROLLED_BACK';write(stage/'transaction.json',row);return 'ROLLED_BACK'
def apply(stage,charge,checkpoint=lambda name:None):
 row=json.loads((stage/'transaction.json').read_text());target=Path(row['target']);out=stage/'compressed'
 if row['state']!='PREPARED':raise ValueError('TRANSACTION_NOT_PREPARED')
 for p in map(Path,row['aliases']):
  observed=identity(p,len(row['aliases']))
  if any(observed[k]!=row[k]for k in observed if k!='atime_ns'):raise ValueError('PREIMAGE_DRIFT')
 matches(out,row)
 if charge(out,out.lstat())!=row['newChargedBytes']:raise ValueError('STAGED_CHARGE_DRIFT')
 os.link(target,stage/'original');syncdir(stage);checkpoint('BACKUP')
 row['state']='REPLACING';write(stage/'transaction.json',row)
 os.replace(out,target);syncdir(target.parent);checkpoint('REPLACED')
 for i,p in enumerate(map(Path,row['aliases'][1:])):
  temporary=stage/('alias-'+str(i));os.link(target,temporary);os.replace(temporary,p);syncdir(p.parent);checkpoint('ALIAS-'+str(i))
 for p in map(Path,row['aliases']):matches(p,row)
 if charge(target,target.lstat())!=row['newChargedBytes']:raise ValueError('COMMITTED_CHARGE_DRIFT')
 checkpoint('VERIFIED')
 row['state']='COMMITTED';write(stage/'transaction.json',row);syncdir(stage)
 (stage/'original').unlink();syncdir(stage);return row
