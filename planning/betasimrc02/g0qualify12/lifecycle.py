"""Source-fenced completed diagnostics and one new physical-byte envelope.
No old evidence is deleted, discounted, archived or made execution authority.
"""
from pathlib import Path
from contextlib import contextmanager
import fcntl,hashlib,json,os,re,shutil,stat,subprocess,time,sys
ROOT=Path(__file__).resolve().parents[3]
ENVELOPE_ROOT=ROOT/'evidence/betasim-g3-life';EVIDENCE=ENVELOPE_ROOT/'qualify12';LIMIT=1152*1024;BLOCK=4096
SEAL='evidence/betasim-g3-life/closed-diagnostics01.json'
SEAL_SHA='7808a1047caa0ea07da5028253c35d5375f840792d6ee5b82a601e7a7a3b9330'
CLOSED={'evidence/betasim-g3-gate':2*2**20,'evidence/betasim-g3-reader':2**20}
_IMPORTED_SOURCE=Path(__file__).read_bytes()
if compile(_IMPORTED_SOURCE,__file__,'exec',dont_inherit=True,optimize=sys.flags.optimize)!=sys._getframe().f_code:raise RuntimeError('LIFE_LIFECYCLE_LOADED_SOURCE_DRIFT')
OLD_CLI=('planning/betasimrc02/g3gate/gate.py','planning/betasimrc02/g3reader/root.py','planning/betasimrc02/g3reader/fresh.py','planning/betasimrc02/g3merge/root.py','planning/betasimrc02/g3merge/fresh.py')
def need(v,n):
 if not v:raise ValueError('G3LIFE_LIFECYCLE_'+n)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def decode(raw):
 def pairs(items):
  out={}
  for k,v in items:need(k not in out,'DUPLICATE_KEY');out[k]=v
  return out
 return json.loads(raw,object_pairs_hook=pairs)
def regular(p):
 need(not any(x.is_symlink()for x in[p,*p.parents])and p.is_file(),'REGULAR_NO_ALIAS');return p

def physical(root):
 need(not any(q.is_symlink()for q in[root,*root.parents])and root.is_dir(),'DIAGNOSTIC_ROOT')
 total=0;seen=set()
 for p in root.rglob('*'):
  st=p.lstat();need(not stat.S_ISLNK(st.st_mode),'DIAGNOSTIC_ALIAS')
  need(stat.S_ISDIR(st.st_mode)or stat.S_ISREG(st.st_mode),'DIAGNOSTIC_MEMBER_TYPE')
  if stat.S_ISREG(st.st_mode):
   need(st.st_nlink==1,'DIAGNOSTIC_NO_HARDLINK');key=(st.st_dev,st.st_ino)
   if key not in seen:seen.add(key);total+=st.st_blocks*512
 return total

def closed_writers():
 raw=regular(ROOT/SEAL).read_bytes();need(len(raw)<=32768 and sha(raw)==SEAL_SHA,'SOURCE_HELD_CLOSED_SEAL')
 v=decode(raw);need(v['format']=='aeris-g3life-closed-diagnostic-writers'and type(v['version'])is int and v['version']==1 and v['scope']=='SOURCE_FENCED_COMPLETED_DIAGNOSTIC_WRITERS_ONLY'and type(v['futureBytes'])is int and v['futureBytes']==0 and set(v['roots'])==set(CLOSED),'CLOSED_SEAL_SCHEMA')
 obs=v['observation'];need(obs['activeOriginalSourceProcesses']==[]and obs['allActualBytesRemainCurrentMetadata']is True and obs['oldFailedEscrowRefundAuthorized']is False and obs['oldLocalLedgerClaimedClosed']is False,'NO_OLD_ESCROW_REFUND')
 entry=v['entryBaselineRef'];need(sha(regular(ROOT/entry['path']).read_bytes())==entry['sha256'],'ENTRY_BASELINE_SHA')
 result=[];pids=set()
 for name,maximum in CLOSED.items():
  row=v['roots'][name];need(row['capBytes']==maximum and type(row['files'])is dict and row['files'],'ORIGINAL_HARD_CAP')
  root=ROOT/name;actual={}
  for p in root.rglob('*'):
   st=p.lstat();need(not stat.S_ISLNK(st.st_mode)and(stat.S_ISREG(st.st_mode)or stat.S_ISDIR(st.st_mode)),'CLOSED_MEMBER_TYPE')
   if stat.S_ISREG(st.st_mode):actual[str(p.relative_to(ROOT))]=sha(regular(p).read_bytes())
  need(actual==row['files'],'CLOSED_MEMBERSHIP_OR_SHA_DRIFT:'+name);amount=physical(root);need(amount<=maximum,'ORIGINAL_DIAGNOSTIC_CAP')
  for ref in row['producerClosureRefs']:need(sha(regular(ROOT/ref['path']).read_bytes())==ref['sha256'],'PRODUCER_CLOSURE_ORIGINAL')
  need(type(row['producerPIDs'])is list and row['producerPIDs'],'PRODUCER_IDENTITY')
  for pid in row['producerPIDs']:need(type(pid)is int and pid>1,'PRODUCER_PID');pids.add(pid)
  result.append({'root':name,'allocatedBytes':amount,'capBytes':maximum,'remainingReserveBytes':0,'retiredFutureWriter':True})
 for pid in pids:
  try:os.kill(pid,0)
  except ProcessLookupError:pass
  else:raise ValueError('G3LIFE_LIFECYCLE_PRODUCER_STILL_PRESENT:'+str(pid))
 # Membership seals alone cannot prove producer closure. Recheck live process
 # arguments, while the new positive source graph never calls old writing CLI.
 q=subprocess.run(['/bin/ps','-axo','pid=,command='],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=2)
 need(q.returncode==0 and not q.stderr and len(q.stdout)<=2**20,'PRODUCER_PROCESS_OBSERVATION')
 for line in q.stdout.decode('utf-8','strict').splitlines():
  for name in OLD_CLI:need(re.search(r'(?:^|\s)(?:'+re.escape(str(ROOT))+r'/)?'+re.escape(name)+r'(?:\s|$)',line)is None,'OLD_WRITING_CLI_ACTIVE')
 return {'format':'aeris-g3drain-closed-writer-current-verification','roots':result,'futureBytes':0,'actualBytesStillCharged':True,'oldEscrowCredit':False}

@contextmanager
def locked():
 need(not any(p.is_symlink()for p in[EVIDENCE,*EVIDENCE.parents])and EVIDENCE.is_dir(),'NEW_ROOT_EXISTS')
 need(physical(ENVELOPE_ROOT)<=LIMIT,'NEW_CUMULATIVE_DIAGNOSTIC_CAP')
 fd=os.open(ENVELOPE_ROOT/'writer.lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and st.st_nlink==1,'WRITER_LOCK_IDENTITY');fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);yield
 finally:os.close(fd)
def publish(name,files):
 need(type(name)is str and re.fullmatch('[a-z0-9-]{1,100}',name)and type(files)is dict and 0<len(files)<=8,'FINITE_DIAGNOSTIC_PUBLICATION')
 for n,raw in files.items():need(re.fullmatch('[a-z0-9.-]{1,64}',n)and n not in ('.','..')and type(raw)is bytes and len(raw)<=LIMIT,'DIAGNOSTIC_BOUNDED_BYTES')
 with locked():
  charge=sum(((len(raw)+BLOCK-1)//BLOCK)*BLOCK for raw in files.values())
  need(physical(ENVELOPE_ROOT)+charge<=LIMIT,'NEW_CUMULATIVE_DIAGNOSTIC_CAP');need(shutil.disk_usage(ROOT).free-charge>=10*2**30+256*2**20,'ORIGINAL_DISK_FLOOR')
  out=EVIDENCE/name;need(not out.exists()and not out.is_symlink(),'EXCLUSIVE_DIAGNOSTIC_NO_RETRY');out.mkdir()
  fd=os.open(EVIDENCE,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
  refs={}
  for n,raw in files.items():
   need(physical(ENVELOPE_ROOT)+((len(raw)+BLOCK-1)//BLOCK)*BLOCK<=LIMIT,'NEW_CUMULATIVE_DIAGNOSTIC_CAP')
   path=out/n;fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
   with os.fdopen(fd,'wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
   fd=os.open(out,os.O_RDONLY|os.O_DIRECTORY)
   try:os.fsync(fd)
   finally:os.close(fd)
   refs[n]={'path':str(path.relative_to(ROOT)),'bytes':len(raw),'sha256':sha(raw)}
  need(physical(ENVELOPE_ROOT)<=LIMIT,'NEW_CUMULATIVE_DIAGNOSTIC_CAP');return refs

def write_new(path,raw,*,append=False):
 """Administrative bounded launch capture; every append charged before write.
 No replace/overwrite, cross-root path, alias, or quota exception is permitted.
 """
 path=Path(path).absolute();need(type(raw)is bytes and len(raw)<=LIMIT and type(append)is bool,'FINITE_ADMIN_BYTES')
 need(path.is_relative_to(EVIDENCE)and path!=EVIDENCE and len(path.relative_to(EVIDENCE).parts)<=3 and not any(x.is_symlink()for x in[path,*path.parents]),'ADMIN_FIXED_DIAGNOSTIC_SCOPE')
 with locked():
  charge=((len(raw)+BLOCK-1)//BLOCK)*BLOCK;need(physical(ENVELOPE_ROOT)+charge<=LIMIT,'NEW_CUMULATIVE_DIAGNOSTIC_CAP')
  need(shutil.disk_usage(ROOT).free-charge>=10*2**30+256*2**20,'ORIGINAL_DISK_FLOOR')
  if append:
   need(path.is_file()and path.stat().st_nlink==1 and path.stat().st_size+len(raw)<=LIMIT,'APPEND_EXISTING_ORIGINAL')
  else:need(not path.exists(),'EXCLUSIVE_DIAGNOSTIC_NO_RETRY')
  path.parent.mkdir(parents=True,exist_ok=True)
  flags=os.O_WRONLY|os.O_NOFOLLOW|(os.O_APPEND if append else os.O_CREAT|os.O_EXCL)
  fd=os.open(path,flags,0o600)
  with os.fdopen(fd,'ab'if append else'wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
  parent=path.parent
  while True:
   fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY)
   try:os.fsync(fd)
   finally:os.close(fd)
   if parent==EVIDENCE:break
   parent=parent.parent
  need(physical(ENVELOPE_ROOT)<=LIMIT,'NEW_CUMULATIVE_DIAGNOSTIC_CAP')
  return {'path':str(path.relative_to(ROOT)),'bytes':path.stat().st_size,'sha256':sha(path.read_bytes())}
