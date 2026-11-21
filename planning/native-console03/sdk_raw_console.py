"""One source-bound, prefunded SDK raw original; metadata stores only references."""
from pathlib import Path
import hashlib,json,os,secrets,selectors,stat,subprocess,threading,time
LIMIT=500*1024;CLAIM=LIMIT+16384;META=8192;FORMAT='AERIS_SDK_RAW_CONSOLE_V1';FIELD='sdkRawConsole'
def need(v,c):
 if not v:raise ValueError('SDK_RAW_'+c)
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def plan():
 from .integrated_release import roles
 from .policy import case_budget
 from .metadata_budget import LIMITS
 rows=roles();names=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon')
 need(tuple(rows)==names and all(r['seconds']==180 for r in rows.values()),'FINITE_SIX_ROLE_PLAN')
 need([n for n,r in rows.items()if r['driver']=='owner']==['polygon']and LIMITS['cases']==2,'EXACT_AP_ROLE_AND_TWO_CASE_LIMIT')
 cap=case_budget(maximum_seconds=180)['categories']['APRaw'];required=2*cap+len(rows)*CLAIM;need(cap==138240640 and required<=len(rows)*cap,'NORMAL_RAW_CAPACITY')
 return dict(format='aeris-sdk-raw-allocation',version=1,roles={n:r['slot']for n,r in rows.items()},rawAllowanceBytes=len(rows)*cap,APCases=2,APCaseCapBytes=cap,SDKClaimBytes=CLAIM,SDKTotalBytes=len(rows)*CLAIM,requiredBytes=required,repairLanesUntouched=2,metadataPerRoleBytes=META)
def _fork_charge(path):
 # macOS attaches an inline provenance attribute even to an empty new file.
 # Keep it, bound it and conservatively charge a full allocation block.
 if hasattr(os,'listxattr'):
  names=os.listxattr(path,follow_symlinks=False);getter=lambda n:os.getxattr(path,n,follow_symlinks=False)
 else:
  import ctypes,sys
  need(sys.platform=='darwin','XATTR_PLATFORM_SUPPORTED');lib=ctypes.CDLL(None,use_errno=True);fn=lib.listxattr;fn.argtypes=(ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int);fn.restype=ctypes.c_ssize_t
  n=fn(os.fsencode(path),None,0,1);need(0<=n<=128,'XATTR_NAMES_BOUND');buf=ctypes.create_string_buffer(n);need(fn(os.fsencode(path),buf,n,1)==n,'XATTR_STABLE_NAMES');names=[x.decode()for x in buf.raw.split(b'\0')if x]
  get=lib.getxattr;get.argtypes=(ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint32,ctypes.c_int);get.restype=ctypes.c_ssize_t
  def getter(name):
   size=get(os.fsencode(path),name.encode(),None,0,0,1);need(0<=size<=128,'XATTR_VALUE_BOUND');body=ctypes.create_string_buffer(size);need(get(os.fsencode(path),name.encode(),body,size,0,1)==size,'XATTR_STABLE_VALUE');return body.raw
 need(set(names)<= {'com.apple.provenance'},'UNEXPECTED_XATTR_OR_RESOURCE_FORK')
 for name in names:need(len(getter(name))<=128,'PROVENANCE_ATTR_BOUND')
 return 4096*len(names)
def _no_forks(path):_fork_charge(path);return True
def _raw_allocation(path,info):return info.st_blocks*512+Path(path).parent.stat().st_blocks*512+_fork_charge(path)+_fork_charge(Path(path).parent)

def _binding(budget,state,*,current=True):
 row=state.get(FIELD);need(type(row)is dict,'BINDING_REQUIRED')
 p=plan()if current else row.get('allocationPlan');need(type(p)is dict,'READONLY_HELD_PLAN')
 if not current:
  allowed=json.loads(__loader__.asset('aeris_runtime/assets/sdk-raw-plans.json'));need(sha(canonical(p))in{sha(canonical(x))for x in allowed},'SOURCE_HELD_READONLY_PLAN')
 role=next((n for n,s in p['roles'].items()if s==budget.evidence.name),None)
 need(type(row)is dict and row.get('format')==FORMAT and row.get('version')==1 and row.get('slot')==budget.evidence.name and row.get('role')==role and row.get('source')==state['sourceIdentity']and row.get('release')==state['releaseEscrow']['release']and row.get('planSHA256')==sha(canonical(p))and row.get('path')=='guardian-sdk-raw/console.raw'and row.get('claimBytes')==CLAIM and row.get('logicalMaximumBytes')==LIMIT,'EXACT_BINDING')
 need(type(row.get('parentPID'))is int and row['parentPID']>1 and type(row.get('nonce'))is str and len(row['nonce'])==32,'BINDING_PRODUCER')
 need(row.get('state')in('RESERVED','OPEN','RAW_CLOSED','SEALED','FAILED'),'BINDING_STATE')
 return row

def registered_file(tree):
 """Inventory excludes exactly this validated raw original, never its metadata."""
 path=Path(tree)/'metadata-budget/metadata-ledger.json'
 if not path.exists():return None
 need(path.is_file()and not path.is_symlink()and path.stat().st_nlink==1 and path.stat().st_size<=65536,'INVENTORY_LEDGER')
 original,_=_stable_read(path,65536,raw_domain=False);state=json.loads(original);row=state.get(FIELD)
 if row is None:return None
 from types import SimpleNamespace
 row=_binding(SimpleNamespace(evidence=Path(tree)),state,current=False);target=Path(tree)/row['path']
 if target.exists():
  st=target.lstat();need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size<=LIMIT and not any(q.is_symlink()for q in(target,*target.parents))and _no_forks(target),'INVENTORY_RAW_FILE')
  need(_raw_allocation(target,st)<=CLAIM,'RAW_PHYSICAL_CLAIM')
  if row['state']!='RESERVED':
   need((st.st_dev,st.st_ino)==(row['device'],row['inode']),'RAW_STORED_INODE');d=target.parent.stat();need((d.st_dev,d.st_ino)==(row['parentDevice'],row['parentInode']),'RAW_STORED_PARENT_INODE')
  need({q.name for q in target.parent.iterdir()}=={'console.raw'},'RAW_EXACT_MEMBERSHIP')
 return target

class Reservation:
 def __init__(self,budget,argv):
  from .metadata_budget import MetadataBudget
  from .integrated_release import config
  from .paths import repository
  need(type(budget)is MetadataBudget,'ACTUAL_METADATA_BUDGET');self.budget=budget;self.parent=os.getpid();self.fd=None;self.closed=False
  cfg=config();spec=repository()/cfg['profileSpec']
  # Mock test seam may supply the exact selected source spec; no live path relaxation.
  if budget.mock:expected=list(argv)
  else:expected=json.loads(spec.read_bytes())['argv']
  need(type(argv)is list and argv==expected and all(type(x)is str for x in argv),'EXACT_SOURCE_SDK_ARGV')
  p=plan();role=next((n for n,s in p['roles'].items()if s==budget.evidence.name),None);need(role is not None,'DECLARED_SLOT')
  preflight_allocation(budget)
  deadline=time.monotonic_ns()+200_000_000
  with budget._locked(deadline):
   state=budget._state();budget._ready(state);need(state['phase']=='LIVE'and FIELD not in state,'ONE_RESERVATION_BEFORE_POPEN')
   budget._check_member_writer(state) # Exact enrolled Guardian PID/PPID, before any new claim or raw path.
   self.metadata_lease=budget.reserve_lease({'guardian':META});state=budget._state()
   self.row=dict(format=FORMAT,version=1,slot=budget.evidence.name,role=role,source=state['sourceIdentity'],release=state['releaseEscrow']['release'],planSHA256=sha(canonical(p)),allocationPlan=p,path='guardian-sdk-raw/console.raw',claimBytes=CLAIM,logicalMaximumBytes=LIMIT,parentPID=self.parent,producerPID=None,argvSHA256=sha(canonical(argv)),nonce=secrets.token_hex(16),state='RESERVED',metadataLease=self.metadata_lease)
   need(len(canonical(self.row))<=2048,'BINDING_METADATA_2KiB');state[FIELD]=self.row;budget._save(state);budget._deadline(deadline)
  try:
   self.path=budget.evidence/self.row['path'];need(not self.path.parent.exists()and not self.path.exists(),'RAW_NO_REUSE')
   self.path.parent.mkdir(mode=0o700);self.fd=os.open(self.path,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
   os.fsync(self.fd);d=os.open(self.path.parent,os.O_RDONLY)
   try:os.fsync(d)
   finally:os.close(d)
   budget._deadline(deadline);d=self.path.parent.stat();self.directory_identity=(d.st_dev,d.st_ino);self.identity=self._identity()
  except BaseException:
   if self.fd is not None:os.close(self.fd);self.fd=None
   raise
 def _identity(self):
  a=os.fstat(self.fd);b=self.path.lstat();need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and(a.st_dev,a.st_ino)==(b.st_dev,b.st_ino)and not self.path.parent.is_symlink(),'ORIGINAL_RAW_OFD')
  need(a.st_size<=LIMIT and _raw_allocation(self.path,a)<=CLAIM and _no_forks(self.path),'RAW_CLAIM_ALLOCATION')
  d=self.path.parent.stat();need((d.st_dev,d.st_ino)==self.directory_identity,'RAW_PARENT_DIRECTORY_IDENTITY');return a.st_dev,a.st_ino
 def bind(self,process):
  need(type(process)is subprocess.Popen and self.parent==os.getpid()and process.pid>1 and sha(canonical(list(process.args)))==self.row['argvSHA256'],'ORIGINAL_POPEN_BIND')
  deadline=time.monotonic_ns()+200_000_000
  with self.budget._locked(deadline):
   state=self.budget._state();self.budget._ready(state);row=_binding(self.budget,state);need(row==self.row and row['state']=='RESERVED','ONE_PID_BIND')
   actor=state['leaseActors'].get(self.metadata_lease,{});need(actor.get('parentPID')==self.parent and actor.get('childPID')==process.pid,'METADATA_LEASE_PID_JOIN')
   self._identity();row.update(state='OPEN',producerPID=process.pid,device=self.identity[0],inode=self.identity[1],parentDevice=self.directory_identity[0],parentInode=self.directory_identity[1]);self.row=dict(row);self.budget._save(state);self.budget._deadline(deadline)
 def finish(self,receipt,*,failed):
  deadline=time.monotonic_ns()+200_000_000
  with self.budget._locked(deadline):
   state=self.budget._state();self.budget._ready(state,closing=failed or state['phase']=='NORMAL_DRAIN');row=_binding(self.budget,state)
   need(row==self.row and row['state']=='OPEN'and receipt['bindingNonce']==row['nonce'],'EXACT_OPEN_TO_CLOSE')
   row.update(state='RAW_CLOSED',receipt=receipt);need(len(canonical(row))<=4096,'TERMINAL_BINDING_4KiB');self.row=dict(row);self.budget._save(state);self.budget._deadline(deadline)
  os.fchmod(self.fd,0o400);os.fsync(self.fd);os.close(self.fd);self.fd=None;self.closed=True

def preflight_allocation(budget):
 p=plan();reserved=0
 for slot in p['roles'].values():
  tree=budget.evidence.parent/slot;ledger=tree/'metadata-budget/metadata-ledger.json'
  if not ledger.exists():
   need(not(tree/'guardian-sdk-raw').exists(),'UNREGISTERED_RAW_ROOT');continue
  need(ledger.is_file()and not ledger.is_symlink()and ledger.stat().st_nlink==1 and ledger.stat().st_size<=65536,'RAW_ALLOCATION_LEDGER')
  state=json.loads(ledger.read_bytes())
  if FIELD not in state:need(not(tree/'guardian-sdk-raw').exists(),'RAW_ROOT_WITHOUT_BINDING');continue
  from types import SimpleNamespace
  row=_binding(SimpleNamespace(evidence=tree),state);registered_file(tree);reserved+=CLAIM
  if tree!=budget.evidence:
   need(row['state']=='SEALED','PREVIOUS_RAW_PRODUCER_NOT_CLOSED');read_console(tree,{**row['receipt'],'logicalReference':row['reference']})
 need(reserved<=len(p['roles'])*CLAIM and p['APCases']*p['APCaseCapBytes']+len(p['roles'])*CLAIM<=p['rawAllowanceBytes'],'WHOLE_RAW_RESERVED_AND_PENDING')
 from .policy import case_budget
 need(case_budget(budget.free(),180)['admitted']is True,'ACTUAL_PRE_POPEN_DISK')
 return {'rawClaimedCeilingsBytes':reserved,'rawFutureCeilingsBytes':len(p['roles'])*CLAIM-reserved,'metadataExcludedFromRaw':True,'plan':p}

def reserve_console(budget,argv):return Reservation(budget,argv)

def _stable_read(path,maximum,*,raw_domain=True):
 path=Path(path);need(not any(q.is_symlink()for q in(path,*path.parents)),'COLD_PATH_SYMLINK')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode)and a.st_nlink==1 and a.st_size<=maximum and(not raw_domain or _no_forks(path)),'COLD_REGULAR_BOUND')
  raw=os.read(fd,maximum+1);b=os.fstat(fd);c=path.lstat();key=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_blocks)
  need(key(a)==key(b)==key(c)and len(raw)==a.st_size,'COLD_STABLE_FD_PATH');return raw,a
 finally:os.close(fd)


class SDKRawConsoleOutput:
 def __init__(self,budget,owner,process,paths,*,maximum_each=LIMIT,lease=None,reservation=None):
  need(owner=='guardian'and maximum_each==LIMIT and paths=={'stdout':budget.evidence/'guardian/console.txt'}and type(reservation)is Reservation and reservation.budget is budget and lease==reservation.metadata_lease,'EXACT_CONSOLE_CONSTRUCTOR')
  self.budget=budget;self.owner=owner;self.process=process;self.paths=paths;self.maximum=LIMIT;self.lease=lease;self.reservation=reservation;self.funding_owner='guardian';self.raw_console_profile=True;self.released=False;self.captures={};self.eof=set();self.done=threading.Event();self.failure=None;self.failure_reserved_io=None;self.pending_reference=None;self.thread_reference=None;self.pending=None;self.bytes=0;self.observed=0;self.digest=hashlib.sha256();self.observed_digest=hashlib.sha256();self.receipt=None;self.parent=os.getpid();self.thread=threading.Thread(target=self._pump,name='aeris-sdk-raw-console',daemon=True);self.bootstrap_pending=True
  try:reservation.bind(process);budget.register_failure_producer(self)
  except BaseException:
   if reservation.fd is not None:os.close(reservation.fd);reservation.fd=None
   raise
  self.bootstrap_pending=False;self.thread.start()
 def _feed(self,raw):
  need(type(raw)is bytes and len(raw)<=32768,'ORIGINAL_PIPE_CHUNK');self.observed+=len(raw);self.observed_digest.update(raw);piece=raw[:max(0,LIMIT-self.bytes)];deadline=time.monotonic_ns()+200_000_000
  need(self.parent==os.getpid()and self.reservation._identity()==self.reservation.identity,'LIVE_RAW_OWNER')
  # The original raw reservation is fixed; no per-chunk ledger/inventory scan or owner credit.
  if not self.budget.mock:self.budget.handoff.check(ingress=False)
  if self.budget.free()-len(piece)<10*2**30+256*2**20:raise ValueError('SDK_RAW_PER_WRITE_DISK_FLOOR')
  self.pending=(self.bytes,len(piece),sha(piece));fd=self.reservation.fd;offset=self.bytes
  try:
   os.ftruncate(fd,offset+len(piece));os.lseek(fd,offset,os.SEEK_SET);view=memoryview(piece)
   while view:
    self.budget._deadline(deadline);n=os.write(fd,view);need(type(n)is int and 0<n<=len(view),'SHORT_OR_ZERO_WRITE');view=view[n:]
   os.fsync(fd);self.budget._deadline(deadline);self.reservation._identity();self.digest.update(piece);self.bytes+=len(piece);self.pending=None
  except BaseException:raise
  if len(piece)!=len(raw):raise ValueError('SDK_RAW_500KiB_OVERFLOW_INCOMPLETE')
 def _pump(self):
  selector=None
  try:
   selector=selectors.DefaultSelector();stream=self.process.stdout;need(stream is not None,'ORIGINAL_STDOUT_PIPE');os.set_blocking(stream.fileno(),False);selector.register(stream,selectors.EVENT_READ)
   while selector.get_map():
    for key,_ in selector.select(.05):
     raw=os.read(key.fileobj.fileno(),32768)
     if not raw:self.eof.add('stdout');selector.unregister(key.fileobj);continue
     self._feed(raw)
  except BaseException as error:
   self.failure=type(error).__name__+':'+str(error)
   try:self.budget.begin_failure_drain(error)
   except BaseException:pass
  finally:
   if selector is not None:selector.close()
   if self.process.stdout is not None:self.process.stdout.close()
   self.done.set()
 def check(self):
  if self.failure:raise RuntimeError('SDK_RAW_CAPTURE_FAILED:'+self.failure)
 def failure_reserved_request(self,raw):
  need(self.pending_reference is raw and type(raw)is bytes and len(raw)<=2048 and self.parent==os.getpid(),'EXACT_FAILURE_REFERENCE')
  return {'offset':0,'ticket':1}
 def _close(self,timeout,failed):
  if self.receipt is not None:
   read_console(self.budget.evidence,self.receipt,require_normal=self.receipt['normalCloseQualified']and not failed and self.budget.metadata_phase()!='FAILURE_DRAIN');return {'stdout':self.receipt}
  self.thread.join(timeout);need(not self.thread.is_alive(),'EOF_JOIN_DEADLINE');failed=failed or bool(self.failure)or self.budget.metadata_phase()=='FAILURE_DRAIN'
  self.reservation._identity();fd=self.reservation.fd;info=os.fstat(fd);os.lseek(fd,0,os.SEEK_SET);raw=os.read(fd,LIMIT+1)
  complete='stdout'in self.eof and self.failure is None and self.pending is None and len(raw)==self.bytes==self.observed and sha(raw)==self.digest.hexdigest()==self.observed_digest.hexdigest()
  failed=failed or not complete or type(self.process.poll())is not int or self.process.poll()!=0
  if failed and self.budget.metadata_phase()!='FAILURE_DRAIN':self.budget.begin_failure_drain(RuntimeError(self.failure or 'SDK_RAW_INCOMPLETE_OR_NONZERO_EXIT'))
  receipt=dict(format=FORMAT,version=1,path=str(self.reservation.path),logicalPath=str(self.paths['stdout']),storageLayout=FORMAT,bytes=len(raw),sha256=sha(raw),maximumBytes=LIMIT,allocatedBytes=_raw_allocation(self.reservation.path,info),bindingNonce=self.reservation.row['nonce'],sourceIdentity=self.reservation.row['source'],candidateSHA256=self.reservation.row['release'],slot=self.budget.evidence.name,parentPID=self.parent,producerPID=self.process.pid,captureComplete=complete and not failed,failure=self.failure if self.failure else None if not failed else'FAILURE_OR_INCOMPLETE_CAPTURE',EOF='stdout'in self.eof,observedBytes=self.observed,observedSHA256=self.observed_digest.hexdigest(),committedBytes=self.bytes,committedSHA256=self.digest.hexdigest(),pendingWrite=self.pending,normalCloseQualified=not failed,leaseReleased=False,SDKExit=self.process.poll())
  self.reservation.finish(receipt,failed=failed);body=canonical(receipt);need(len(body)<=2048,'REFERENCE_METADATA_2KiB');self.pending_reference=body
  try:
   with self.budget.use_lease(self.lease):
    if failed:self.budget.failure_reserved_write(self,body)
    else:
     # The pump is joined and EOF witnessed: the original parent may publish its exact bounded reference.
     self.thread_reference=body;self.budget.write('guardian',self.paths['stdout'],body,append=True,closing=self.budget.metadata_phase()=='NORMAL_DRAIN')
    ref=self.budget.seal_member('console.txt')
   self.pending_reference=None;receipt['logicalReference']=ref
   deadline=time.monotonic_ns()+200_000_000
   with self.budget._locked(deadline):
    state=self.budget._state();self.budget._ready(state,closing=failed or state['phase']=='NORMAL_DRAIN');row=_binding(self.budget,state)
    need(row['state']=='RAW_CLOSED'and row['receipt']=={k:v for k,v in receipt.items()if k!='logicalReference'},'EXACT_REFERENCE_COMMIT')
    row['state']='FAILED'if failed else'SEALED';row['reference']=ref;self.reservation.row=dict(row);self.budget._save(state);self.budget._deadline(deadline)
   self.receipt=receipt
   if not failed:self.budget.release_lease(self.lease);self.released=True
  except BaseException as error:
   self.failure='REFERENCE_PUBLICATION:'+type(error).__name__+':'+str(error)
   try:self.budget.begin_failure_drain(error)
   except BaseException:pass
   self.receipt={'format':'AERIS_SDK_RAW_REFERENCE_UNPUBLISHED_V1','version':1,'rawReceipt':{k:v for k,v in receipt.items()if k!='logicalReference'},'captureComplete':False,'normalCloseQualified':False,'failure':self.failure,'referencePublicationMayBePartial':True}
   return {'stdout':self.receipt}
  return {'stdout':receipt}
 def close(self,timeout=2):return self._close(timeout,False)
 def close_failed(self,timeout=2):return self._close(timeout,True)

def read_console(root,cap,*,require_normal=True):
 root=Path(root)
 if type(cap)is dict and cap.get('format')=='AERIS_SDK_RAW_REFERENCE_UNPUBLISHED_V1':
  need(not require_normal and cap.get('captureComplete')is False and cap.get('normalCloseQualified')is False,'UNPUBLISHED_NOT_NORMAL')
  original=cap['rawReceipt'];path=registered_file(root);state=json.loads(_stable_read(root/'metadata-budget/metadata-ledger.json',65536,raw_domain=False)[0]);row=state[FIELD]
  need(row['state']=='RAW_CLOSED'and row['receipt']==original and path is not None and str(path)==original['path'],'UNPUBLISHED_ORIGINAL_LEDGER_JOIN')
  raw,info=_stable_read(path,LIMIT);need((info.st_dev,info.st_ino)==(row['device'],row['inode'])and len(raw)==original['bytes']and sha(raw)==original['sha256'],'UNPUBLISHED_ORIGINAL_RAW_SHA');return raw
 need(type(cap)is dict and cap.get('storageLayout')==FORMAT and cap.get('format')==FORMAT and cap.get('version')==1,'REFERENCE_FORMAT')
 path=registered_file(root);need(path is not None and str(path)==cap['path']and cap['logicalPath']==str(root/'guardian/console.txt'),'EXACT_ORIGINAL_PATH')
 state=json.loads(_stable_read(root/'metadata-budget/metadata-ledger.json',65536,raw_domain=False)[0]);from types import SimpleNamespace
 row=_binding(SimpleNamespace(evidence=root),state,current=False);stored=dict(row.get('receipt',{}));wanted={k:v for k,v in cap.items()if k!='logicalReference'};need(stored==wanted and row['nonce']==cap['bindingNonce']and row['producerPID']==cap['producerPID'],'ORIGINAL_RECEIPT_LEDGER_JOIN')
 if require_normal:need(state['phase']!='FAILURE_DRAIN'and row['state']=='SEALED'and cap.get('SDKExit')==0 and type(cap.get('SDKExit'))is int and cap['captureComplete']is True and cap['failure']is None and cap['normalCloseQualified']is True,'NORMAL_ONLY')
 raw,st=_stable_read(path,LIMIT);need((st.st_dev,st.st_ino)==(row['device'],row['inode'])and not st.st_mode&0o222 and len(raw)==cap['bytes']<=LIMIT and sha(raw)==cap['sha256'],'ORIGINAL_RAW_SHA_LENGTH')
 from .member_pack import read_reference
 metadata=read_reference(root/'guardian/normal-evidence.pack',cap['logicalReference'],require_sealed=require_normal);need(json.loads(metadata)==wanted,'SEALED_REFERENCE_BYTES')
 return raw
