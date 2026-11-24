"""Campaign-wide explicit metadata ownership, durable reservations and bounded IO.

All reservations are source constants. Raw/AP-state/native/export/artifact domains
keep their original Inventory classification and their existing quota writers.
"""
from pathlib import Path
from .cleanup import cleanup,finish_cleanup,close_fd
from .stage_trace import span as trace_span
from contextlib import contextmanager
import errno,fcntl,hashlib,json,os,re,selectors,shutil,stat,subprocess,threading,time,secrets,traceback,weakref
MIB=2**20;CAP=101*MIB;CLOSURE=MIB;LEDGER=128*1024;BLOCK=4096
FAILURE_ENTRY_BYTES=23844
FAILURE_STATE_GROWTH_BYTES=4096
DIAGNOSTIC_TAIL_BYTES=256*1024
DIAGNOSTIC_PATHS={'reports/hosthealth-ipc-client.bin':49152,'guardian/hosthealth-ipc-server.bin':49152,'reports/host-disk-attribution.bin':65536,'reports/product-writer-stage15.bin':4096,'reports/ui-failure-final.json':32768,'reports/owner-error.txt':16384,'reports/owner-terminal.json':4096}
CLOSING_OWNERS={'lifecycle':192*1024,'guardian':136*1024,'monitor':128*1024,'stream':256*1024,'commands':32*1024,'command_receipts':32*1024,'closure':224*1024}
LIMITS={'requests':900,'commands':3700,'dtoSnapshots':900,'preparationCommands':24,'bootstraps':2,'observerEpochs':4,'cases':2,'children':4,'diagnosticChildren':4,'queries':32,'monitorRows':4200,'guardianRows':4200,'campaignRecords':32,'auditRecords':4}
OWNERS={'dto':15*MIB,'stream':4*MIB,'commands':9*MIB,'command_receipts':5*MIB,'requests':2*MIB,'barriers':512*1024,'lifecycle':8*MIB,'host_queries':MIB,'child_output':4*MIB,'monitor':3*MIB,'guardian':3*MIB,'campaign':MIB,'audit':256*1024,'external_task':MIB}

NORMAL_CLEANUP_GUARDIAN=65536 # Original request_stop group; no terminal-subcap increase.

def normal_reserve_requirements():
 result={}
 for logical,n in CLOSING_OWNERS.items():
  billed='lifecycle'if logical=='closure'else logical
  result[billed]=result.get(billed,0)+n
 return result
def require_normal_reserve(remaining):
 for owner,required in normal_reserve_requirements().items():
  if type(remaining.get(owner))is not int or remaining[owner]<required+(NORMAL_CLEANUP_GUARDIAN if owner=='guardian'else 0):raise ValueError('NORMAL_DRAIN_SOURCE_RESERVE:'+owner)
 return normal_reserve_requirements()

def observer_envelope():
 return {'format':'aeris-campaign-io-envelope','version':3,'maximumRequests':900,'maximumCommands':3700,'snapshotAcceptedBytes':16384,'ackLineBytes':2048,'streamBytes':4*MIB,'owners':dict(OWNERS),'shutdownReserveBytes':CLOSURE,'ledgerReserveBytes':LEDGER,'closureSubEnvelopes':dict(CLOSING_OWNERS),'closureUnassignedBytes':CLOSURE-sum(CLOSING_OWNERS.values()),'totalFutureBytes':sum(OWNERS.values())+CLOSURE+LEDGER,'globalWritersIntegrated':True,'sourceEnforcedCounts':dict(LIMITS)}
def encoded(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()+b'\n'
def _sync_dir(path):
 fd=os.open(path,os.O_RDONLY)
 try:os.fsync(fd)
 finally:close_fd(fd)
def _bound(path,n,append):
 old=path.stat().st_size if append and path.exists()else 0
 return max(0,((old+n+BLOCK-1)//BLOCK)*BLOCK-((old+BLOCK-1)//BLOCK)*BLOCK)+sum(BLOCK for p in path.parents if not p.exists())
def _product_dto_domain(path,evidence,owner):
 if owner!='dto':return None
 relative=str(Path(path).relative_to(evidence))
 m=re.fullmatch(r'sessions/[^/]+/product/media/([^/]+)',relative)
 if m is None:return None
 name=m[1]
 if re.fullmatch(r'video-[a-f0-9-]{36}-proof-s[0-9]{2}\.ajz01',name):return('sourceProof',11*MIB//2)
 if re.fullmatch(r'video-[a-f0-9-]{36}-report-0[1-8]\.json',name):return('reports',4*MIB)
 if re.fullmatch(r'capture-[a-f0-9-]{36}-original\.jpg',name):return('originalJPEG',MIB)
 if re.fullmatch(r'replay-[a-f0-9]{64}\.json\.gz',name):return('replayGZIP',256*1024)
 return('auxiliaryMediaMetadata',512*1024)

def _product_lifecycle_domain(path,evidence,owner):
 if owner!='lifecycle':return None
 relative=str(Path(path).relative_to(evidence))
 if re.fullmatch(r'sessions/[^/]+/product/journal/media-clock-[a-f0-9-]{36}-s[0-9]{2}\.ajz01',relative):return('mediaClock',768*1024)
 return None

class _Publication:
 def __init__(self,owner,deadline):self.owner=owner;self.pid=os.getpid();self.thread=threading.get_ident();self.active=True;self.deadline=deadline;self.evidence=owner.evidence.resolve()
 def check(self,inventory,deadline):
  if not self.active or self.owner.local.publication is not self or self.pid!=os.getpid()or self.thread!=threading.get_ident()or inventory.evidence!=self.evidence or self.owner.evidence!=self.evidence:raise RuntimeError('INVENTORY_PUBLICATION_CAPABILITY')
  if self.owner.root.name!='metadata-budget'or self.deadline is not None and deadline>self.deadline or deadline>time.monotonic_ns()+2_000_000_000:raise RuntimeError('INVENTORY_PUBLICATION_ROOT_DEADLINE')
  self.owner._deadline(deadline)
 def fast_check(self,deadline):
  # Full exact root/capability validation surrounds the scan. This per-entry
  # check retains live ownership/thread and the original monotonic deadline.
  if not self.active or self.owner.local.publication is not self or self.pid!=os.getpid()or self.thread!=threading.get_ident():raise RuntimeError('INVENTORY_PUBLICATION_CAPABILITY')
  self.owner._deadline(deadline)
class _AuditFundingTicket:
 """Process-local, one-use evidence of a durable joint locator/fund commit."""
 def __init__(self,budget,producer,state,reference,first,last,offset,replenished):
  self.budget=weakref.ref(budget);self.producer=weakref.ref(producer);self.pid=os.getpid();self.thread=threading.get_ident()
  self.lease=producer.lease;self.source=state['sourceIdentity'];self.root=state['evidenceRoot'];self.phase=state['phase']
  self.first=first;self.last=last;self.offset=offset;self.replenished=replenished
  self.reference=json.loads(json.dumps(reference));self.used=False
 def fingerprint(self):
  return hashlib.sha256(encoded({k:getattr(self,k)for k in('pid','thread','lease','source','root','phase','first','last','offset','replenished','reference')})).hexdigest()

_BASELINE_ACTIVATIONS: weakref.WeakValueDictionary = weakref.WeakValueDictionary()

class _BaselineClaim:
 """One original RAM observation; only its owning Budget may spend the hold."""
 def __init__(self,budget,avd,value,raw):
  self.budget=weakref.ref(budget);self.pid=os.getpid();self.thread=threading.get_ident();self.avd=Path(avd).resolve()
  from pilot.betaintegrated01.runtime.ap_stage import canonical
  if type(value)is not dict or type(raw)is not bytes or not 0<len(raw)<=131072 or canonical(value)+b'\n'!=raw:raise ValueError('BASELINE_EXACT_ORIGINAL_CANONICAL_DATA')
  self.value=value;self.raw=raw;self.digest=hashlib.sha256(raw).hexdigest();self.source=budget.source_identity()
  self.path=budget.evidence/'avd-baseline.json';self.token='baseline-'+secrets.token_hex(16);self.used=False;self.cold=None;self.epoch=None;self.prepared=None


class MetadataBudget:
 def __init__(self,root,inventory=None,*,free=None,mock=False):
  self.root=Path(root).absolute();self.evidence=self.root.parent;self.inventory=inventory;self.free=free if mock and free is not None else(lambda:shutil.disk_usage(self.evidence).free);self.mock=mock;self.thread_lock=threading.RLock();self.local=threading.local();self._verified_identity=None;self.state_path=self.root/'metadata-ledger.json';self.lock_path=self.root/'metadata-ledger.lock';self._failure_producers={};self._member_encoder=None;self._member_writer_nonce=None;self._audit_funding_tickets={};self._audit_funding_snapshots={};self._baseline_claim=None;self._baseline_original=None;self._baseline_activation=None
  self.fence=None;self.handoff=None;self._failure_latched=None;self._diagnostic_producers={};self._diagnostic_owner=None
  if not mock:
   from .metadata_campaign import attach_handoff_epoch
   self.fence,self.handoff=attach_handoff_epoch(self.root)
   self.fence.check_ingress()
  if '..'in self.root.parts or any(p.is_symlink()for p in[self.root,*self.root.parents]):raise ValueError('METADATA_OWNED_ROOT')
  if not self.evidence.is_dir():raise ValueError('METADATA_EXISTING_OWNER_REQUIRED')
  self.root.mkdir(exist_ok=True);_sync_dir(self.root);_sync_dir(self.evidence)
 @classmethod
 def attach(cls,root,*,allow_mock=False):
  value=cls(root,mock=allow_mock);deadline=time.monotonic_ns()+2_000_000_000
  def binding(state):
   escrow=state.get('releaseEscrow')or{}
   return(state['sourceIdentity'],state['rootPID'],state['evidenceRoot'],state['budgetRoot'],state['mockOnly'],
    escrow.get('release'),escrow.get('root'),escrow.get('slot'),escrow.get('planSHA256'),value._baseline_binding(state))
  while True:
   with value._locked(deadline):
    state=value._state()
    if not state['admitted']or state.get('baselineBootstrap',{}).get('pending')or state.get('closed')or state['mockOnly']and not allow_mock:raise ValueError('METADATA_ATTACH_REFUSED')
    if state.get('evidenceRoot')!=str(value.evidence.resolve())or state.get('budgetRoot')!=str(value.root.resolve())or state.get('sourceIdentity')!=value.source_identity():raise ValueError('METADATA_OWNER_OR_SOURCE_IDENTITY')
    ready=value._baseline_activation_ok(state)
    if not ready:
     pending=state['rootPID']!=os.getpid()and any(row.get('parentPID')==os.getppid()and row.get('childPID')is None and row.get('baselineGrant')==value._baseline_binding(state)for row in state.get('leaseActors',{}).values())
     if not pending or time.monotonic_ns()>=deadline:raise ValueError('BASELINE_ACTIVATION_NOT_SOURCE_WITNESSED')
    else:
     original_binding=binding(state);value._verified_identity=state['sourceIdentity'];break
   # Release the original budget lock so the source parent can bind its child.
   time.sleep(.001)
  if not state['mockOnly']:
   # Full cold source validation is unchanged. It must never stall a live
   # Guardian100ms/write200ms publication while compiling the transitive graph.
   before=value._baseline_source_epoch()
   from .pipeline_contract import require_closed_contract
   require_closed_contract()
   after=value._baseline_source_epoch()
   if before!=after:raise ValueError('ATTACH_SOURCE_CHANGED_DURING_COLD_VALIDATION')
   with value._locked(time.monotonic_ns()+2_000_000_000):
    current=value._state()
    if binding(current)!=original_binding or after!=value._baseline_source_epoch():raise ValueError('ATTACH_CURRENT_SOURCE_OR_OWNER_CHANGED')
    value._ready(current,closing=current['phase']!='LIVE')
    if current['sourceIdentity']!=value.source_identity():raise ValueError('ATTACH_CURRENT_SOURCE_IDENTITY')
  return value
 @contextmanager
 def _ledger_directory(self):
  owner=os.open(self.evidence,os.O_RDONLY|os.O_DIRECTORY|getattr(os,'O_NOFOLLOW',0))
  try:
   directory=os.open(self.root.name,os.O_RDONLY|os.O_DIRECTORY|getattr(os,'O_NOFOLLOW',0),dir_fd=owner)
   try:yield directory
   finally:close_fd(directory)
  finally:close_fd(owner)
 @contextmanager
 def trace_stages(self,trace):
  previous=getattr(self.local,'stage_trace',None);self.local.stage_trace=trace
  try:yield
  finally:self.local.stage_trace=previous
 def _span(self,code):return trace_span(getattr(self.local,'stage_trace',None),code)
 def _deadline(self,deadline_ns):
  if deadline_ns is not None and time.monotonic_ns()>=deadline_ns:raise TimeoutError('PUBLICATION_TOTAL_DEADLINE')
 @contextmanager
 def _locked(self,deadline_ns=None):
  if not self.mock:self.handoff.check(ingress=False)
  held=getattr(self.local,'publication',None)
  if held is not None:
   if held.owner is not self or held.pid!=os.getpid()or held.thread!=threading.get_ident()or not held.active:raise RuntimeError('PUBLICATION_CAPABILITY_IDENTITY')
   self._deadline(deadline_ns)
   try:yield held
   except BaseException as primary:self._normal_error_locked(primary);raise
   return
  acquired=False
  try:
   with self._span('lock_thread'):
    if deadline_ns is None:self.thread_lock.acquire();acquired=True
    else:
     self._deadline(deadline_ns);acquired=self.thread_lock.acquire(timeout=max(0,(deadline_ns-time.monotonic_ns())/1e9))
     if not acquired:raise TimeoutError('PUBLICATION_THREAD_LOCK_DEADLINE')
   with self._span('lock_hold'):
    with self._ledger_directory()as directory:
     fd=os.open('metadata-ledger.lock',os.O_RDWR|os.O_CREAT|getattr(os,'O_NOFOLLOW',0),0o600,dir_fd=directory)
     try:
      lock_stat=os.fstat(fd)
      if not stat.S_ISREG(lock_stat.st_mode)or lock_stat.st_nlink!=1 or lock_stat.st_size or lock_stat.st_blocks*512:raise ValueError('METADATA_LOCK_REGULAR_SINGLE_LINK_ZERO_ALLOCATION')
      with self._span('lock_file'):
       if deadline_ns is None:fcntl.flock(fd,fcntl.LOCK_EX)
       else:
        while True:
         self._deadline(deadline_ns)
         try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);break
         except OSError as error:
          if error.errno not in(errno.EACCES,errno.EAGAIN):raise
          time.sleep(min(.005,max(0,(deadline_ns-time.monotonic_ns())/1e9)))
      token=_Publication(self,deadline_ns);self.local.publication=token
      try:
       self._deadline(deadline_ns);yield token
      except BaseException as primary:self._normal_error_locked(primary);raise
      finally:token.active=False;self.local.publication=None
     finally:finish_cleanup([('ledger-unlock',lambda:fcntl.flock(fd,fcntl.LOCK_UN)),('ledger-close',lambda:os.close(fd))])
  finally:
   if acquired:self.thread_lock.release()
 @contextmanager
 def publication(self,*,deadline_ns=None):
  started=time.monotonic_ns();end=started+2_000_000_000
  if deadline_ns is not None:
   if type(deadline_ns)is not int:raise ValueError('TYPED_PUBLICATION_DEADLINE')
   end=min(end,deadline_ns)
  with self._locked(end)as token:
   yield token;self._deadline(end)
 def _inventory_fault(self,error,started):
  if getattr(self,'_inventory_fault_error',None)is error:return
  def short(value,maximum):return str(value).encode('unicode_escape').decode('ascii')[:maximum]
  self._inventory_fault_error=error;self.inventory_fault={'type':short(type(error).__name__,48),'reason':short(error,192),'path':short(str(getattr(error,'filename',''))[-160:],160),'frames':[{'file':short(f.filename[-160:],160),'line':f.lineno,'function':short(f.name,48)}for f in traceback.extract_tb(error.__traceback__)[-6:]],'startedHostNs':started,'failedHostNs':time.monotonic_ns(),'noMissingFileSkipped':True}
  error.add_note('ORIGINAL_INVENTORY_FAULT:'+json.dumps(self.inventory_fault,separators=(',',':')))
 def _scan_inventory(self,inventory,started,token):
  from .inventory import Inventory
  if type(inventory)is not Inventory or inventory.evidence!=self.evidence.resolve():raise ValueError('EXACT_ORIGINAL_INVENTORY_SCAN_ROOT')
  deadline=min(started+2_000_000_000,token.deadline)if token.deadline is not None else started+2_000_000_000
  try:
   self._deadline(deadline)
   with inventory.publication_snapshot(token,deadline):value=inventory()
   self._deadline(deadline);return value
  except BaseException as error:self._inventory_fault(error,started);raise
 def snapshot_inventory(self,inventory=None,*,closing=False):
  if type(closing)is not bool:raise TypeError('INVENTORY_CLOSING_MODE_BOOL')
  started=time.monotonic_ns();inventory=self.inventory if inventory is None else inventory
  if self.root.name!='metadata-budget':raise ValueError('EXACT_CAMPAIGN_PUBLICATION_ROOT')
  try:
   with self._locked(started+2_000_000_000)as token:
    value=self._scan_inventory(inventory,started,token)
    if self.state_path.exists():
     state=self._state();self._ready(state,closing=closing)
     if value['metadataBytes']>state['usedUpperBound']+LEDGER:raise ValueError('UNACCOUNTED_OUT_OF_DOMAIN_METADATA_WRITER')
     value={**value,'metadataAccountingUpperBoundAtScan':state['usedUpperBound']+LEDGER,'metadataAccountingWriteSequenceAtScan':state['writes']}
    self._deadline(started+2_000_000_000);return value
  except BaseException as error:self._inventory_fault(error,started);raise
 def live_inventory(self,inventory,*,trace=None):
  """Keep only the campaign-owned namespace census under publication lock.

  This is a current-case cut plus independent external observations. Published
  case allocations are paired with their exact ledger under the original lock.
  Other trees never share that writer's authority and remain checked in full.
  """
  from .inventory import Inventory
  started=time.monotonic_ns()
  deadline=started+2_000_000_000
  if type(inventory)is not Inventory or inventory.evidence!=self.evidence or self.root.name!='metadata-budget' or getattr(self.local,'publication',None)is not None:raise ValueError('EXACT_LIVE_CENSUS_ROOT')
  cut=None
  @contextmanager
  def current_publication():
   nonlocal cut
   if cut is not None:raise RuntimeError('LIVE_CENSUS_CURRENT_CUT_ONCE')
   with trace_span(trace,'barrier'),self._locked(deadline) as token:
    token.check(inventory,deadline)
    state=self._state();self._ready(state)
    with inventory.publication_snapshot(token,deadline):yield
    cut=(state['usedUpperBound'],state['writes'])
  try:
   with inventory.live_snapshot(self,deadline,current_publication):
    value=inventory()
   if cut is None:raise RuntimeError('LIVE_CENSUS_CURRENT_CUT_REQUIRED')
   upper,sequence=cut
   observed=value['metadataBytes']
   if observed>upper+LEDGER:raise ValueError('UNACCOUNTED_OUT_OF_DOMAIN_METADATA_WRITER')
   # A concurrent writer failure or ledger regression cannot publish an OK
   # observation. Readiness still checks the full unchanged ledger envelope.
   with self._locked(deadline):
    state=self._state();self._ready(state)
    delta=state['usedUpperBound']-upper
    if delta<0 or state['writes']<sequence:raise ValueError('LIVE_CENSUS_LEDGER_REGRESSION')
    self._deadline(deadline)
   return {**value,'metadataAccountingUpperBoundAtScan':upper+LEDGER,'metadataAccountingWriteSequenceAtScan':sequence}
  except BaseException as error:self._inventory_fault(error,started);raise
 def _state(self):
  with self._ledger_directory()as directory:
   fd=os.open('metadata-ledger.json',os.O_RDONLY|getattr(os,'O_NOFOLLOW',0),dir_fd=directory)
   try:
    st=os.fstat(fd)
    if not stat.S_ISREG(st.st_mode)or st.st_nlink!=1 or st.st_size>LEDGER//2 or st.st_blocks*512>LEDGER//2:raise ValueError('METADATA_LEDGER_REGULAR_BOUND')
    with os.fdopen(fd,'rb',closefd=False)as f:return json.loads(f.read(LEDGER//2+1))
   finally:close_fd(fd)
 def _save(self,v):
  if not self.mock:self.handoff.check(ingress=False)
  with self._span('ledger_save'):
   with self._span('ledger_serial'):raw=encoded(v)
   entry=v.get('failureTerminalOriginal')
   if entry is not None:
    if len(encoded({'failureTerminalOriginal':entry}))>FAILURE_ENTRY_BYTES:raise ValueError('METADATA_FAILURE_ORIGINAL_SOURCE_BOUND_INCOMPLETE')
   else:
    # Preserve the full accepted failure original BEFORE any new operation may
    # read or dispatch. No observed small-ledger assumption or compression.
    reserve=FAILURE_ENTRY_BYTES+(0 if v.get('phase')=='FAILURE_DRAIN'else FAILURE_STATE_GROWTH_BYTES)
    if len(raw)+reserve>LEDGER//2:raise ValueError('METADATA_PRE_DISPATCH_FAILURE_HEADROOM_INCOMPLETE')
   if len(raw)>LEDGER//2:raise ValueError('METADATA_LEDGER_BOUND')
   with self._ledger_directory()as directory:
    fd=os.open('metadata-ledger.pending',os.O_WRONLY|os.O_CREAT|getattr(os,'O_NOFOLLOW',0),0o600,dir_fd=directory)
    try:
     if not stat.S_ISREG(os.fstat(fd).st_mode)or os.fstat(fd).st_nlink!=1:raise ValueError('METADATA_LEDGER_HARDLINK')
     with self._span('ledger_write'):
      os.ftruncate(fd,len(raw));os.lseek(fd,0,os.SEEK_SET);view=memoryview(raw)
      while view:
       n=os.write(fd,view)
       if not 0<n<=len(view):raise OSError('METADATA_LEDGER_SHORT_WRITE')
       view=view[n:]
     with self._span('ledger_fsync'),self._span('ledger_file_fsync'):os.fsync(fd)
     if os.fstat(fd).st_blocks*512>LEDGER//2:raise ValueError('METADATA_LEDGER_PHYSICAL64KiB_BOUND')
    finally:close_fd(fd)
    with self._span('ledger_publish'):os.replace('metadata-ledger.pending','metadata-ledger.json',src_dir_fd=directory,dst_dir_fd=directory)
    with self._span('ledger_fsync'),self._span('ledger_dir_fsync'):os.fsync(directory)
 @staticmethod
 def _write_all(f,raw):
  view=memoryview(raw)
  while view:
   n=f.write(view)
   if type(n)is not int or not 0<n<=len(view):raise OSError('METADATA_PARTIAL_WRITE')
   view=view[n:]
 def source_identity(self):
  from .polygon_admission import current
  return current().source
 def _original_source_identity(self):
  from .paths import PACKAGE_ROOT
  rows={str(p.relative_to(PACKAGE_ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(PACKAGE_ROOT.rglob('*'))if p.is_file()and p.suffix in('.py','.json','.txt')and '__pycache__'not in p.parts}
  return hashlib.sha256(encoded(rows)).hexdigest()
 def admit(self):
  from .inventory import Inventory
  started=time.monotonic_ns()
  with self._locked(started+2_000_000_000)as publication:
   if self.state_path.exists():raise ValueError('METADATA_ONE_ENTRY_NO_RESET')
   if self.inventory is None:raise ValueError('METADATA_FULL_INVENTORY_REQUIRED')
   if not self.mock:
    from .inventory import Inventory
    if type(self.inventory)is not Inventory or self.inventory.evidence!=self.evidence.resolve()or not(getattr(self.inventory,'baselinePersisted',False)or self._baseline_claim_valid()):raise ValueError('EXACT_ORIGINAL_INVENTORY_CAMPAIGN_ROOT_REQUIRED')
   cap=self._baseline_claim
   if not self.mock and cap is not None and cap.prepared is not None:
    from .prepared_admission import consume
    current=consume(self,cap.prepared,deadline_ns=started+2_000_000_000)
   else:current=self._scan_inventory(self.inventory,started,publication)if type(self.inventory)is Inventory else self.inventory()
   n=current['metadataBytes'];plan=observer_envelope();future=plan['totalFutureBytes'];reason=None
   from .integrated_release import enabled as integrated_enabled
   from .metadata_campaign import claim as release_claim,future_preview
   cold_preview=None
   if integrated_enabled():
    if self.mock:
     from .metadata_campaign import mock_future_preview
     cold_preview=mock_future_preview(self,n)
    else:
     cap=self._baseline_claim
     held=cap.cold if self._baseline_claim_valid()and cap.epoch is not None and cap.epoch==self._baseline_source_epoch()else None
     if cap is not None and held is None:raise ValueError('BASELINE_PREVALIDATED_SOURCE_EPOCH_DRIFT')
     cold_preview=future_preview(self.evidence.name,n,inventory=self.inventory,cold_cut=held)
    future=cold_preview['futureBytes']
    self._deadline(started+2_000_000_000)
    if not cold_preview['admitted']:reason='METADATA_SOURCE_COLD_MODEL_REFUSAL'
   if type(n)is not int or n<0:raise ValueError('METADATA_TYPED_CURRENT_INVENTORY')
   from .resource_model import project_funding
   entry_projection=project_funding(n,None,LEDGER)if cold_preview is None else(cold_preview['mockProjection']if self.mock else cold_preview['coldCut']['cut'])
   if not entry_projection.capacity_fits:reason='METADATA_CURRENT_PLUS_SOURCE_ENVELOPES_AND_CLOSURE'
   if self.free()-future<10*2**30+256*MIB:reason='METADATA_DISK10GiB_PLUS256MiB'
   if not self.mock:
    from .inventory import Inventory
    if type(self.inventory)is not Inventory or self.inventory.evidence!=self.evidence.resolve()or not(getattr(self.inventory,'baselinePersisted',False)or self._baseline_claim_valid()):raise ValueError('EXACT_ORIGINAL_INVENTORY_CAMPAIGN_ROOT_REQUIRED')
    from .pipeline_contract import require_closed_contract
    try:
     cap=self._baseline_claim
     if cap is None:require_closed_contract()
     elif not(self._baseline_claim_valid()and cap.cold is not None and cap.epoch==self._baseline_source_epoch()and cap.cold['sourceIdentity']==cap.source):raise ValueError('BASELINE_EXACT_SOURCE_COLD_REVALIDATION')
    except BaseException as e:reason='WRITER_CONTRACT:'+str(e)
   value={'format':'aeris-metadata-budget','version':3,'entryInventory':current,'envelope':plan,'remaining':dict(OWNERS),'closureRemaining':CLOSURE,'closingOwners':dict(CLOSING_OWNERS),'failureRecords':0,'usedUpperBound':n,'admitted':reason is None,'refusal':reason,'writes':0,'counters':{k:0 for k in LIMITS},'mockOnly':self.mock,'evidenceRoot':str(self.evidence.resolve()),'budgetRoot':str(self.root.resolve()),'sourceIdentity':self.source_identity(),'inFlight':{},'leaseActors':{},'fileHighWater':{},'failed':None,'closed':False,'phase':'LIVE','rootPID':os.getpid(),'normalDrain':None}
   if n+LEDGER>CAP or self.free()-LEDGER<10*2**30+256*MIB:raise ValueError('METADATA_UNDURABLE_ENTRY_CAPACITY')
   if reason is None and integrated_enabled():
    escrow=release_claim(self,n,cold_cut=cold_preview['coldCut']);value.update(remaining=dict(escrow['remaining']),closureRemaining=escrow['closureRemaining'],closingOwners=dict(escrow['closingOwners']),campaignFutureOtherBytes=escrow['futureOtherBytes'],releaseEscrow=escrow,campaignPriorExportBytes=escrow['priorExportBytes'],usedUpperBound=n+escrow['entryChargeBytes'])
   seeded=reason is None and self.handoff is not None and self.handoff.seed_ledger(self,value,value.get('releaseEscrow'))
   if reason is None and not seeded:
    reserve=require_normal_reserve(value['remaining']);value['normalReserve']=reserve;value['normalLogicalRemaining']=dict(CLOSING_OWNERS)
    for owner,n in reserve.items():value['remaining'][owner]-=n
    value['normalCleanupReserve']={'guardian':NORMAL_CLEANUP_GUARDIAN};value['remaining']['guardian']-=NORMAL_CLEANUP_GUARDIAN
   elif reason is not None:value['normalReserve']={};value['normalLogicalRemaining']={};value['normalCleanupReserve']={}
   if reason is None:
    from .storage_profile import selected_profile
    profile=selected_profile(self.evidence,mock_budget=self if self.mock else None)
    value['storageProfile']={'id':profile['id'],'role':profile['role'],'case':profile['case'],'normalAllocatedBytes':profile['normalAllocatedBytes'],'sourceSHA256':profile['sourceSHA256']}
    value['normalProfileAllocatedBytes']=0;value['logicalMemberRefs']={}
   if reason is None and self._baseline_claim is not None:self._prepare_baseline_state(value)
   self._save(value);self._verified_identity=value['sourceIdentity']
   if reason:raise ValueError(reason)
   return value
 def _baseline_source_epoch(self):
  """Exact immutable source cut; no AST or hashing inside the2s publication."""
  from .paths import PACKAGE_ROOT,repository
  from .product_inputs import CONTRACT
  graph=json.loads(CONTRACT.read_bytes());paths={repository()/n for n in graph['pins']}
  paths.update(p for p in PACKAGE_ROOT.rglob('*')if p.is_file()and '__pycache__'not in p.parts)
  rows=[]
  for p in sorted(paths):
   st=p.lstat()
   if not stat.S_ISREG(st.st_mode)or p.is_symlink():raise ValueError('BASELINE_SOURCE_EPOCH_REGULAR')
   rows.append((str(p),st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_size,st.st_blocks,st.st_mtime_ns,st.st_ctime_ns))
  return tuple(rows)

 def _baseline_claim_valid(self):
  cap=self._baseline_claim
  from .inventory import Inventory
  return(type(cap)is _BaselineClaim and cap is self._baseline_original and cap.budget()is self and cap.pid==os.getpid()and cap.thread==threading.get_ident()and not cap.used and
   type(self.inventory)is Inventory and self.inventory.evidence==self.evidence.resolve()and self.inventory.avd==cap.avd and
   self.inventory.baseline==cap.value and type(cap.raw)is bytes and 0<len(cap.raw)<=131072 and hashlib.sha256(cap.raw).hexdigest()==cap.digest and
   cap.path==self.evidence/'avd-baseline.json')
 def _prepare_baseline_state(self,state):
  cap=self._baseline_claim
  if type(cap)is not _BaselineClaim or cap is not self._baseline_original or cap.budget()is not self or cap.pid!=os.getpid()or cap.thread!=threading.get_ident()or cap.used or cap.source!=state['sourceIdentity']:raise ValueError('BASELINE_SOURCE_CLAIM_IDENTITY')
  if state['phase']!='LIVE'or state.get('failed')or not state['admitted']or state['remaining']['campaign']<131072:raise ValueError('BASELINE_ORIGINAL_CAMPAIGN128K_HOLD')
  if cap.path.exists()or cap.path.is_symlink():raise ValueError('BASELINE_EXCLUSIVE_ORIGINAL_NO_RETRY')
  state['remaining']['campaign']-=131072;state['inFlight'][cap.token]={'campaign':131072}
  state['leaseActors'][cap.token]={'parentPID':os.getpid(),'childPID':None,'bootstrapBaseline':True}
  state['baselineBootstrap']={'version':1,'pending':True,'path':'avd-baseline.json','originalSHA256':cap.digest,'originalBytes':len(cap.raw),
   'sourceIdentity':cap.source,'rootPID':cap.pid,'lease':cap.token,'normalPhysicalBytes':12288,'maximumOriginalBytes':131072,
   'publication':'CLAIMED_NOT_PUBLISHED','durableComplete':False,'activated':False}
  state['admitted']=False;state['refusal']='BASELINE_PENDING_ACTIVATION_NO_ACTORS'
 def admit_with_baseline(self,avd,*,planning,artifact_root):
  """Observe -> genuine claim/held owner -> original fsync/readback -> activate.
  This API never grants a new actor while its baseline is merely RAM DATA.
  """
  from .inventory import Inventory,observe_avd_baseline
  if self._baseline_claim is not None or self.state_path.exists():raise ValueError('BASELINE_ONE_CLAIM_NO_REENTRY')
  if not self.mock:
   from .integrated_release import config,bound_candidate
   from .paths import repository
   bound_candidate();spec=json.loads((repository()/config()['profileSpec']).read_bytes())
   if Path(avd).resolve()!=Path(spec['AVD']).resolve():raise ValueError('BASELINE_SELECTED_PROFILE_AVD')
  value,raw=observe_avd_baseline(avd)
  self.inventory=Inventory(self.evidence,planning,avd,value,artifact_root=artifact_root)
  self._baseline_claim=_BaselineClaim(self,avd,value,raw);self._baseline_original=self._baseline_claim
  if not self.mock:
   from .metadata_campaign import read_cut
   from .release_plan_h13 import role_for_slot
   # Create the original zero-allocation lock before observing the namespace.
   # This remains a bounded cold operation with no actor or ledger authority.
   with self._locked(time.monotonic_ns()+2_000_000_000):
    if self.state_path.exists():raise ValueError('METADATA_ONE_ENTRY_NO_RESET')
   from .prepared_admission import prepare
   cap=self._baseline_claim
   cap.prepared=prepare(self,lambda:read_cut(self.inventory,role_for_slot(self.evidence.name)[0]),
                        self._baseline_source_epoch,cold_deadline_ns=time.monotonic_ns()+30_000_000_000)
   cap.cold=cap.prepared.cold;cap.epoch=cap.prepared.source_epoch
  self.admit()
  return self._publish_baseline_claim(planning=planning,artifact_root=artifact_root)
 def _publish_baseline_claim(self,*,planning=None,artifact_root=None):
  """Sole finite bootstrap publisher, including its prefunded failure tail."""
  cap=self._baseline_claim
  if type(cap)is not _BaselineClaim or cap is not self._baseline_original or cap.budget()is not self or cap.pid!=os.getpid()or cap.thread!=threading.get_ident()or cap.used:raise ValueError('BASELINE_SINGLE_ORIGINAL_SOURCE_PRODUCER')
  path=cap.path;charge=((len(cap.raw)+4095)//4096)*4096;unsupported=charge>12288
  primary=ValueError('BASELINE_NORMAL12KiB_UNSUPPORTED_ORIGINAL_PRESERVED')if unsupported else None
  with self.publication()as publication:
   state=self._state();row=state.get('baselineBootstrap')or{};lease=state['inFlight'].get(cap.token,{})
   if state['phase']!='LIVE'or state.get('failed')or state['admitted']or not row.get('pending')or row.get('originalSHA256')!=cap.digest or row.get('sourceIdentity')!=cap.source or row.get('rootPID')!=cap.pid or row.get('lease')!=cap.token or row.get('publication')!='CLAIMED_NOT_PUBLISHED'or lease.get('campaign')!=131072:raise ValueError('BASELINE_HELD_ORIGINAL_ONLY')
   if path.exists()or any(q.is_symlink()for q in[path,*path.parents]):raise ValueError('BASELINE_PATH_OR_ORIGINAL_EXISTS')
   if self.free()-charge<10*2**30+256*MIB:raise ValueError('BASELINE_ORIGINAL_DISK_FLOOR')
   # Exact hold->precharged actual transfer. No normal or emergency borrowing.
   lease['campaign']-=charge;state['usedUpperBound']+=charge;row['publication']='PRECHARGED_ORIGINAL';row['chargedBytes']=charge
   if primary is not None:self._failure_state(state,primary)
   cap.used=True
   try:self._save(state)
   except BaseException as primary:
    primary.add_note('BASELINE_PRECHARGE_UNCERTAIN_NO_PUBLICATION_OR_REENTRY');raise
   fd=None;returned_unused=None
   try:
    fd=os.open(path,os.O_RDWR|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600)
    os.ftruncate(fd,len(cap.raw));at=0
    while at<len(cap.raw):
     n=os.pwrite(fd,cap.raw[at:],at)
     if type(n)is not int or not 0<n<=len(cap.raw)-at:raise OSError('BASELINE_SHORT_WRITE')
     at+=n
    os.fsync(fd);before=os.fstat(fd);original=os.pread(fd,len(cap.raw)+1,0);after=os.fstat(fd)
    key=lambda v:(v.st_dev,v.st_ino,v.st_mode,v.st_nlink,v.st_size,v.st_blocks,v.st_mtime_ns,v.st_ctime_ns)
    if not stat.S_ISREG(before.st_mode)or before.st_nlink!=1 or before.st_size!=len(cap.raw)or before.st_blocks*512>charge or original!=cap.raw or key(before)!=key(after)or key(after)!=key(path.lstat()):raise OSError('BASELINE_DURABLE_EXACT_ORIGINAL_UNKNOWN')
    _sync_dir(self.evidence);row['durableComplete']=True;row['physicalBytes']=after.st_blocks*512;row['publication']='DURABLE_ORIGINAL_VERIFIED'
    if primary is not None:
     self._save(state);raise primary
    from .inventory import Inventory
    if self.mock and planning is None:
     # Existing funded mock lifetime only; require_real_actor still rejects it.
     observed=self.inventory()
    else:
     current=Inventory(self.evidence,planning,cap.avd,path,artifact_root=artifact_root)
     if type(current)is not Inventory or not current.baselinePersisted or current.baseline!=cap.value:raise ValueError('BASELINE_PERSISTED_ORIGINAL_JOIN')
     observed=self._scan_inventory(current,time.monotonic_ns(),publication);self.inventory=current
    if observed['metadataBytes']>state['usedUpperBound']+LEDGER:raise ValueError('BASELINE_UNACCOUNTED_METADATA_AT_ACTIVATION')
    # Return only unused normal held capacity after exact activation joins.
    left=state['inFlight'].pop(cap.token)['campaign'];state['remaining']['campaign']+=left;returned_unused=left;state['leaseActors'].pop(cap.token)
    row['pending']=False;row['activated']=True;state['admitted']=True;state['refusal']=None;self._save(state)
    self._baseline_activation=self._baseline_binding(state);_BASELINE_ACTIVATIONS[(str(self.root),os.getpid())]=self
    return state
   except BaseException as error:
    self._baseline_activation=None;_BASELINE_ACTIVATIONS.pop((str(self.root),os.getpid()),None)
    if returned_unused is not None:
     state['remaining']['campaign']-=returned_unused;state['inFlight'][cap.token]={'campaign':returned_unused};state['leaseActors'][cap.token]={'parentPID':cap.pid,'childPID':None,'bootstrapBaseline':True}
    if state['phase']!='FAILURE_DRAIN':self._failure_state(state,error)
    row['pending']=True;row['activated']=False;row['publication']='UNCERTAIN_NO_RETRY'if not row.get('durableComplete')else'DURABLE_FAILURE_ONLY'
    state['admitted']=False
    try:self._save(state)
    except BaseException as secondary:error.add_note('BASELINE_FAILURE_LEDGER_UNCERTAIN:'+type(secondary).__name__)
    raise
   finally:
    if fd is not None:os.close(fd)

 def _baseline_binding(self,state):
  row=state.get('baselineBootstrap')or{}
  return {'rootPID':state['rootPID'],'sourceIdentity':state['sourceIdentity'],'evidenceRoot':state['evidenceRoot'],'originalSHA256':row.get('originalSHA256'),'mockOnly':state['mockOnly']}
 def _baseline_activation_ok(self,state):
  row=state.get('baselineBootstrap')
  if row is None:return True
  if row.get('pending')or row.get('activated')is not True or row.get('durableComplete')is not True:return False
  binding=self._baseline_binding(state)
  if os.getpid()==state['rootPID']:
   original=_BASELINE_ACTIVATIONS.get((str(self.root),os.getpid()))
   return(type(original)is MetadataBudget and original._baseline_activation==binding)
  # A source-enrolled descendant may attach only through actual PID/PPID joins.
  current=os.getpid();parent=os.getppid();visited=set()
  for depth in range(16):
   matches=[(token,r)for token,r in state.get('leaseActors',{}).items()if r.get('childPID')==current and r.get('baselineGrant')==binding and token in state.get('inFlight',{})]
   if len(matches)!=1 or current in visited:return False
   visited.add(current);actor=matches[0][1]
   if depth==0 and actor.get('parentPID')!=parent:return False
   current=actor.get('parentPID')
   if current==state['rootPID']:return True
  return False

 def metadata_phase(self):
  with self._locked():
   state=self._state();self._phase_state(state);return state['phase']
 def _phase_state(self,state):
  if state.get('phase')not in ('LIVE','NORMAL_DRAIN','FAILURE_DRAIN','CLOSED')or type(state.get('rootPID'))is not int or state['rootPID']<=1:raise ValueError('DRAIN_SOURCE_PHASE_STATE')
  if (state['phase']=='CLOSED')is not (state.get('closed')is True):raise ValueError('DRAIN_CLOSED_PHASE_JOIN')
 def _normal_actor(self,state):
  pid=os.getpid();cap=state.get('normalDrain')or{}
  if cap.get('rootPID')!=state['rootPID']or cap.get('sourceIdentity')!=state.get('sourceIdentity')or cap.get('slot')!=self.evidence.name or cap.get('release')!=state.get('releaseEscrow',{}).get('release'):return False
  if pid==state['rootPID']:return True
  token=cap.get('enrolled',{}).get(str(pid));row=state.get('leaseActors',{}).get(token)
  return type(row)is dict and row.get('parentPID')==state['rootPID']==os.getppid()and row.get('childPID')==pid and token in state.get('inFlight',{})
 def _failure_state(self,state,error):
  if self._failure_latched is None:self._failure_latched=error
  self._phase_state(state)
  if state['phase']=='CLOSED':raise ValueError('DRAIN_NO_REOPEN_CLOSED')
  if state.get('normalDrain')is not None and 'normalDrainRevoked'not in state:state['normalDrainRevoked']=state['normalDrain']
  state['phase']='FAILURE_DRAIN';state['normalDrain']=None
  if not state.get('failed'):state['failed']=type(error).__name__+':'+str(error)[:512]
 def _normal_error_locked(self,primary):
  try:
   state=self._state()
   if state.get('phase')=='NORMAL_DRAIN'and self._normal_actor(state):self._failure_state(state,primary);self._save(state)
  except BaseException as secondary:primary.add_note('DRAIN_REVOCATION_UNDURABLE:'+type(secondary).__name__+':'+str(secondary)[:192])
 def begin_failure_drain(self,primary):
  if not isinstance(primary,BaseException):raise ValueError('DRAIN_ORIGINAL_FAILURE_REQUIRED')
  with self._locked():
   state=self._state();self._phase_state(state)
   if state['phase']=='CLOSED':raise ValueError('DRAIN_CLOSED_NOT_FAILURE_REOPEN')
   pid=os.getpid();owned=pid==state['rootPID']or any(row.get('childPID')==pid and row.get('parentPID')==os.getppid() for row in state.get('leaseActors',{}).values())
   if not owned:raise ValueError('DRAIN_FAILURE_OWNED_PROCESS_ONLY')
   self._failure_state(state,primary);self._save(state)
   return {'phase':'FAILURE_DRAIN','normalCapabilityRevoked':True,'authorityRestored':False}
 def begin_normal_drain(self,owner):
  from .product_runtime import WorkbenchRuntime,maintenance_role
  from .product_writer import ProductWriter
  from .paths import PACKAGE_ROOT
  if type(owner)is not WorkbenchRuntime or owner.budget is not self or owner.root!=self.evidence or getattr(owner,'rootPID',None)!=os.getpid()or owner.failure is not None:raise ValueError('DRAIN_EXACT_ROOT_OWNER')
  held=owner.manifest['sourceSHA256'];source=PACKAGE_ROOT/'product_runtime.py'
  if held.get('aeris_runtime/product_runtime.py')!=hashlib.sha256(source.read_bytes()).hexdigest():raise ValueError('DRAIN_ROOT_SOURCE_BINDING')
  c=owner.case
  if type(c)is not dict or c.get('admissionRevoked')is not True:raise ValueError('DRAIN_INPUT_INGRESS_NOT_REVOKED')
  writer=c.get('writer')
  if type(writer)is not ProductWriter or writer.budget is not self:raise ValueError('DRAIN_EXACT_SOURCE_WRITER')
  from .release_plan_h13 import role_for_slot
  name,role=role_for_slot(owner.root.name)
  administrative=role['driver']in ('sdk','forensic','maintenance')
  observation=name=='ap-observation'and role['kind']=='ap-observation'
  with writer.data_condition:
   if writer.ending is not True or writer.inflight is not None or writer.active_data_frame is not None or writer.failure is not None or writer.observer_failure is not None:raise ValueError('DRAIN_WRITER_PENDING_OR_FAILED')
   started=writer.thread is not None or writer.server is not None
   if started:
    boundary=c.get('normalDrainBoundary')
    if writer.managed_closing is not True or type(boundary)is not dict or boundary.get('commandAdmissionClosed')is not True or boundary.get('originalDataFrameDrained')is not True or boundary.get('inflight')is not None:raise ValueError('DRAIN_ORIGINAL_WRITER_BOUNDARY')
   if administrative:
    maintenance_role(owner.root.name);process=c['device'].observer.process
    if c.get('APStarted')is not False or c['resources'].children or c.get('companion')is not None or(process is not None and process.poll()is None)or c['native'].latest is not None:raise ValueError('DRAIN_COLD_ACTOR_NOT_ABSENT')
   elif observation:
    from .g3_reboot import normal_drain_observation
    normal_drain_observation(owner)
   elif role['kind']in ('link-loss','ap-reboot','native-restart'):
    from .g3_lifecycle import normal_drain_interruption
    proof=normal_drain_interruption(owner)
    if proof.get('productiveIngressRevoked')is not True or proof.get('originalFaultPathFenced')is not True or proof.get('privateJournalHealthClaimed')is not False or proof.get('privateJournalVerificationDeferredUntilAfterSDKExit0')is not True:raise ValueError('DRAIN_EXPECTED_RETIREMENT_WITNESS')
   else:
    if not started:raise ValueError('DRAIN_PRODUCTIVE_WRITER_NEVER_STARTED')
    latest=c['native'].latest
    if type(latest)is not dict or type(latest.get('input'))is not dict:raise ValueError('DRAIN_NATIVE_INPUT_MISSING')
    inp=latest['input']
    if not(inp.get('closed')is True and inp.get('configured')is False and inp.get('pending')is False and inp.get('failed')is False and inp.get('workerTerminated')is True and inp.get('journal',{}).get('durablyDrained')is True):raise ValueError('DRAIN_NATIVE_INPUT_NOT_DURABLE_QUIESCENT')
  with self._locked():
   state=self._state();self._ready(state);self._phase_state(state)
   if state['phase']!='LIVE'or state['rootPID']!=os.getpid()or state['sourceIdentity']!=self.source_identity()or state.get('releaseEscrow',{}).get('release')!=owner.digest:raise ValueError('DRAIN_ROOT_PHASE_SOURCE_SLOT_IDENTITY')
   if state.get('releaseEscrow',{}).get('slot')!=owner.root.name:raise ValueError('DRAIN_ROOT_SLOT_BINDING')
   enrolled={}
   for token,row in state.get('leaseActors',{}).items():
    if row.get('parentPID')==state['rootPID']and type(row.get('childPID'))is int:
     if token not in state['inFlight']or row['childPID']<=1:raise ValueError('DRAIN_ORIGINAL_CHILD_LEASE')
     enrolled[str(row['childPID'])]=token
   from .diagnostic_job import DiagnosticJob
   guardian=owner.guardian
   if type(guardian)is not DiagnosticJob or guardian.budget is not self or guardian.process is None or str(guardian.process.pid)not in enrolled or guardian.lease!=enrolled[str(guardian.process.pid)]:raise ValueError('DRAIN_ORIGINAL_GUARDIAN_OWNED_LEASE')
   if not self.mock and type(guardian.process)is not subprocess.Popen:raise ValueError('DRAIN_ORIGINAL_GUARDIAN_PROCESS')
   if len(enrolled)>16:raise ValueError('DRAIN_FINITE_CHILD_ENROLLMENT')
   state['phase']='NORMAL_DRAIN';state['normalDrain']={'rootPID':state['rootPID'],'slot':owner.root.name,'release':owner.digest,'sourceIdentity':state['sourceIdentity'],'grantedHostNs':time.monotonic_ns(),'enrolled':enrolled,'chargedBytesByOwner':{},'logicalBytesByOwner':{}}
   self._save(state);return {'phase':'NORMAL_DRAIN','rootPID':state['rootPID'],'enrolledChildren':len(enrolled),'authorityRestored':False}
 def _normal_close_billing(self,state,owner,path):
  if not self._normal_actor(state):raise ValueError('DRAIN_NORMAL_UNENROLLED_PROCESS')
  cap=state.get('normalDrain')or{}
  if cap.get('rootPID')!=state['rootPID']or cap.get('sourceIdentity')!=state['sourceIdentity']or cap.get('slot')!=self.evidence.name or cap.get('release')!=state.get('releaseEscrow',{}).get('release'):raise ValueError('DRAIN_NORMAL_CAPABILITY_BINDING')
  if path is None:raise ValueError('DRAIN_NORMAL_CLOSE_EXACT_PATH_REQUIRED')
  text=Path(path).relative_to(self.evidence).as_posix()
  if owner=='closure':
   if text not in ('reports/hosthealth-ipc-client.bin','guardian/hosthealth-ipc-server.bin','reports/host-disk-attribution.bin','reports/product-writer-stage15.bin','reports/owner-terminal.json'):raise ValueError('DRAIN_NORMAL_DIAGNOSTIC_ALLOWLIST')
   return 'lifecycle'
  patterns={'guardian':r'guardian/(?:closure\.json|phase-timing\.json|health-audit\.bin|query-output\.raw|queries\.jsonl|console\.txt|guest-sync-h4\.json|power-helper-close\.json)',
   'monitor':r'sessions/[A-Za-z0-9_-]{1,64}/resources/(?:resource-close\.json|health-audit\.bin|power-helper-close\.json)',
   'stream':r'(?:sessions/[A-Za-z0-9_-]{1,64}/android-api(?:-restart-[0-9]+)?|observer/[A-Za-z0-9_-]{1,64})/ack-stream\.raw',
   'commands':r'(?:sessions/[A-Za-z0-9_-]{1,64}/android-api(?:-restart-[0-9]+)?|observer/[A-Za-z0-9_-]{1,64})/command-stream\.raw',
   'command_receipts':r'(?:sessions/[A-Za-z0-9_-]{1,64}/android-api(?:-restart-[0-9]+)?|observer/[A-Za-z0-9_-]{1,64})/receipts/(?:close|command|diagnostic)\.jsonl',
   'lifecycle':r'sessions/[A-Za-z0-9_-]{1,64}/(?:lifecycle|lifecycle-proofs|product/journal|product/state)/.+'}
  if owner not in patterns or re.fullmatch(patterns[owner],text)is None:raise ValueError('DRAIN_NORMAL_CLOSE_OWNER_PATH')
  return owner
 def _normal_payload(self,state,path,raw):
  if state['phase']!='NORMAL_DRAIN'or Path(path).relative_to(self.evidence).as_posix()not in ('guardian/closure.json','reports/owner-terminal.json'):return
  def pairs(items):
   result={}
   for key,value in items:
    if key in result:raise ValueError('DRAIN_NORMAL_TERMINAL_DUPLICATE_KEY')
    result[key]=value
   return result
  value=json.loads(raw,object_pairs_hook=pairs)
  if type(value)is not dict:raise ValueError('DRAIN_NORMAL_TERMINAL_OBJECT')
  status=value.get('status','')
  bad=type(status)is not str or 'FAILED'in status or any(value.get(k)is not None for k in ('failure','primaryFailure','guardianCause'))or any(value.get(k)is True for k in ('exceptionalPhysicalDisposal','forcedDisposal','authorityRestored','authorityRestorable','flightAcceptance'))or bool(value.get('secondaryErrors'))or bool(value.get('cleanupNotes'))
  bad=bad or any(k in value and value[k]is False for k in ('normalExitZero','normalCompletedClosureClaimed','durablyDrained'))
  if 'exit'in value:bad=bad or type(value['exit'])is not int or value['exit']!=0
  if bad:raise ValueError('DRAIN_NORMAL_TERMINAL_FAILURE_MARKER')
 def _release_normal_reserve(self,state):
  if state.get('phase')!='NORMAL_DRAIN'or state.get('failed')or state.get('inFlight')or state.get('leaseActors'):raise ValueError('DRAIN_NORMAL_UNUSED_RETURN_PROOF')
  for owner,left in state['normalReserve'].items():
   if type(left)is not int or left<0:raise ValueError('DRAIN_NORMAL_UNUSED_TYPED')
   state['remaining'][owner]+=left
  for owner,left in state.get('normalCleanupReserve',{}).items():
   if type(left)is not int or left<0 or left>NORMAL_CLEANUP_GUARDIAN:raise ValueError('DRAIN_NORMAL_CLEANUP_UNUSED_TYPED')
   state['remaining'][owner]+=left
  state['normalCleanupReturned']=dict(state.get('normalCleanupReserve',{}));state['normalCleanupReserve']={}
  state['normalReserveReturned']=dict(state['normalReserve']);state['normalReserve']={};state['normalLogicalRemaining']={}
 def require_real_actor(self):
  with self._locked():
   state=self._state();self._ready(state)
   if state['phase']!='LIVE':raise ValueError('DRAIN_NO_NEW_ACTOR_AFTER_INGRESS_REVOKED')
   if self._verified_identity is None:self._verified_identity=self.source_identity()
   if self.mock or state['mockOnly']or state['sourceIdentity']!=self._verified_identity:raise ValueError('REAL_ACTOR_REQUIRES_SOURCE_BOUND_NONMOCK_LEDGER')
  return state
 def _ready(self,state,closing=False):
  self._phase_state(state)
  if self._failure_latched is not None and not closing:raise ValueError('DRAIN_LOCAL_FAILURE_STICKY_NO_PRODUCTIVE_INGRESS')
  if not self.mock:
   self.handoff.check(ingress=not(closing and state['phase']=='FAILURE_DRAIN'))
  if state['phase']=='NORMAL_DRAIN'and not self._normal_actor(state):raise ValueError('DRAIN_NORMAL_UNENROLLED_PROCESS')
  if state['phase']=='FAILURE_DRAIN'and not closing:raise ValueError('DRAIN_FAILURE_NO_NORMAL_IO')
  if state.get('mockOnly')and not self.mock:raise ValueError('MOCK_LEDGER_NOT_RUNTIME_AUTHORITY')
  if state.get('evidenceRoot')!=str(self.evidence.resolve())or state.get('budgetRoot')!=str(self.root.resolve()):raise ValueError('METADATA_OWNER_ROOT_IDENTITY')
  if not state['admitted']or state.get('baselineBootstrap',{}).get('pending')or state.get('closed')or state.get('failed')and not closing:raise ValueError('METADATA_REFUSED_OR_POISONED')
  if not self._baseline_activation_ok(state):raise ValueError('BASELINE_ACTIVATION_NOT_SOURCE_WITNESSED')
  from .resource_model import live_projection
  if not live_projection(state).capacity_fits:raise ValueError('METADATA_LEDGER_SUM_CAP')
 def _path(self,path,owner=None,closing=False):
  path=Path(path).absolute()
  if '..'in path.parts or not path.is_relative_to(self.evidence)or any(p.is_symlink()for p in[path,*path.parents]):raise ValueError('METADATA_PATH_ESCAPE_OR_SYMLINK')
  rel=path.relative_to(self.evidence);parts=rel.parts
  if parts and parts[0]=='candidates'or 'raw'in parts or 'AP-state'in parts or path.name in('native-closed.tar','native-restart-metadata.tar','native-original-before-quarantine.tar','product-full-raw.tar.gz','native-journal17-after-migration.tar','native-journal17-after-first-close.tar'):raise ValueError('METADATA_DO_NOT_RECLASSIFY_ORIGINAL_RAW_EXPORT_ARTIFACT')
  if owner is not None:
   text=rel.as_posix();session=r'sessions/[A-Za-z0-9_-]{1,64}/'
   api=session+r'android-api(?:-restart-[0-9]+)?/'
   observer=r'observer/[A-Za-z0-9_-]{1,64}/'
   patterns={}
   for name in('dto','stream','commands','command_receipts','requests','barriers'):patterns[name]=r'(?:'+api+'|'+observer+').+'
   patterns['dto']=r'(?:'+api+'|'+observer+'|'+session+r'product/media/).+'
   for name in('commands','command_receipts'):patterns[name]=r'(?:'+api+'|'+session+r'android-api-retained/|'+observer+').+'
   patterns.update(lifecycle=session+r'(?:lifecycle|lifecycle-proofs|product/journal|product/state)/.+',host_queries=session+r'host-queries/.+',child_output=session+r'processes/(?:ap|backend)\.(?:stdout|stderr)\.log',monitor=session+r'resources/.+',guardian=r'(?:guardian[^/]*|emulator[^/]*)/.+',campaign=r'(?:attempts/.+|campaign[^/]*\.json|avd-baseline\.json|sessions/[^/]+/(?:simulation|metadata)/.+)',audit=session+r'(?:full-raw-audit\.json|audit[^/]*|restart[^/]*)',external_task=r'(?:(?:diagnostics|reports)/.+|sessions/[^/]+/assisted-progress\.jsonl|'+session+r'product/(?:reports|writer)/.+)')
   if closing and owner=='closure'and text in('reports/owner-terminal.json','reports/owner-error.txt','reports/ui-failure-final.json','reports/hosthealth-ipc-client.bin','guardian/hosthealth-ipc-server.bin','reports/host-disk-attribution.bin','reports/product-writer-stage15.bin'):pass
   elif closing and path.is_relative_to(self.root)and path.name.startswith('failure'):pass
   elif owner not in patterns or re.fullmatch(patterns[owner],text)is None:raise ValueError('METADATA_OWNER_PATH_DOMAIN:'+str(owner))
  return path
 @contextmanager
 def _parent(self,path,create=False,namespace_changes=None):
  # Directory fd traversal prevents final/ancestor symlink substitution between
  # path validation and open. Every opened component is O_NOFOLLOW.
  fds=[os.open(self.evidence,os.O_RDONLY|os.O_DIRECTORY|getattr(os,'O_NOFOLLOW',0))]
  try:
   for part in path.relative_to(self.evidence).parts[:-1]:
    if create:
     try:os.mkdir(part,0o700,dir_fd=fds[-1])
     except FileExistsError:pass
     else:
      if namespace_changes is not None:namespace_changes.add(fds[-1])
    fds.append(os.open(part,os.O_RDONLY|os.O_DIRECTORY|getattr(os,'O_NOFOLLOW',0),dir_fd=fds[-1]))
   yield fds[-1],fds
  finally:
   finish_cleanup([('parent-close',lambda fd=fd:os.close(fd))for fd in reversed(fds)])
 def prepare_directory(self,owner,path):
  path=Path(path).absolute();probe=self._path(path/'.directory-budget-marker',owner)
  with self._locked():
   state=self._state();self._ready(state);self._path(probe,owner);charge=sum(4096 for p in[path,*path.parents]if p.is_relative_to(self.evidence)and not p.exists())
   self._spend(state,owner,charge,False);state['writes']+=1;self._save(state)
   try:
    with self._parent(probe,create=True)as(parent,fds):
     for fd in reversed(fds):os.fsync(fd)
   except BaseException as error:
    self._failure_state(state,error)
    try:self._save(state)
    except BaseException:error.add_note('DIRECTORY_FAILURE_LEDGER_UNDURABLE')
    raise
  return {'directory':str(path),'chargedBytes':charge,'durableParentChain':True}
 def secure_open(self,owner,path,*,closing=False):
  if self.handoff is not None:raise ValueError('UNDECLARED_LEGACY_FILEIO_NOT_IN_SELECTED21_DRIVERS')
  path=self._path(path,owner,closing)
  with self._locked():
   self._ready(self._state(),closing);self._path(path,owner,closing)
   with self._parent(path,create=False)as(parent,fds):
    fd=os.open(path.name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600,dir_fd=parent)
    state=self._state();key=str(path.relative_to(self.evidence));state['fileHighWater'][key]={'owner':owner,'bytes':0}
    try:self._save(state)
    except BaseException:close_fd(fd);raise
    return fd
 def prepare_diagnostic_tail(self,owner):
  """One same-pool regular reservation before any rich recorder can capture."""
  from .product_runtime import WorkbenchRuntime
  if type(owner)is not WorkbenchRuntime or owner.budget is not self or owner.root!=self.evidence:raise ValueError('TAIL_EXACT_RUNTIME_OWNER')
  with self._locked():
   state=self._state();self._ready(state)
   if state['rootPID']!=os.getpid()or owner.digest!=state.get('releaseEscrow',{}).get('release')or state.get('diagnosticTail')is not None:raise ValueError('TAIL_ONE_PREDISPATCH_ROOT_SOURCE')
   token=self.reserve_lease({'lifecycle':DIAGNOSTIC_TAIL_BYTES})
   state=self._state();state['diagnosticTail']={'lease':token,'sourceIdentity':state['sourceIdentity'],'rootPID':state['rootPID'],'maximumBytes':DIAGNOSTIC_TAIL_BYTES,'preparedBeforeCapture':True,'released':False};self._save(state)
  self._diagnostic_owner=weakref.ref(owner)
  return token
 def _tail_actor(self,state):
  if os.getpid()==state['rootPID']:return True
  return any(row.get('parentPID')==os.getppid()==state['rootPID']and row.get('childPID')==os.getpid()and token in state['inFlight']for token,row in state['leaseActors'].items())
 def enroll_diagnostic_producer(self,producer):
  from .ipc_trace10 import TraceRing
  from .darwin_disk11 import HostDiskObserver
  from .product_trace15 import WriterTrace
  if type(producer)is TraceRing:
   if producer.total!=0 or producer.flushed or producer.pid!=os.getpid()or producer.role not in('client','server'):raise ValueError('TAIL_TRACE_BEFORE_FIRST_OBSERVATION')
   name='reports/hosthealth-ipc-client.bin'if producer.role=='client'else'guardian/hosthealth-ipc-server.bin'
  elif type(producer)is HostDiskObserver:
   if producer.total!=0 or producer.thread is not None or producer.started is not None or producer.flushed:raise ValueError('TAIL_DISK_BEFORE_THREAD_AND_CAPTURE')
   name='reports/host-disk-attribution.bin'
  elif type(producer)is WriterTrace:
   if producer.total!=0 or producer.rows or producer.pid!=os.getpid()or producer.flushed:raise ValueError('TAIL_WRITER_BEFORE_FIRST_OPERATION')
   name='reports/product-writer-stage15.bin'
  else:raise ValueError('TAIL_EXACT_BINARY_SOURCE_PRODUCER')
  with self._locked():
   state=self._state();self._ready(state);tail=state.get('diagnosticTail')or{}
   if state['phase']!='LIVE'or tail.get('preparedBeforeCapture')is not True or tail.get('released')is not False or tail.get('sourceIdentity')!=state['sourceIdentity']or not self._tail_actor(state)or tail.get('lease')not in state['inFlight']:raise ValueError('TAIL_ORIGINAL_PREDISPATCH_RESERVATION')
   if not self.mock and producer.candidate!=state.get('releaseEscrow',{}).get('release'):raise ValueError('TAIL_PRODUCER_CANDIDATE')
   if type(producer)is TraceRing and (producer.endpoint!=str(self.evidence/'guardian/health.sock')or any(producer.binding.get(k)!=state[field]for k,field in(('budgetSourceIdentity','sourceIdentity'),('budgetRoot','budgetRoot'),('evidenceRoot','evidenceRoot')))):raise ValueError('TAIL_TRACE_EXACT_SOURCE_CASE_ENDPOINT')
   if type(producer)is WriterTrace:
    from .release_plan_h13 import role_for_slot
    if type(producer.context)is not dict or producer.context.get('run')!=role_for_slot(self.evidence.name)[1]['run']:raise ValueError('TAIL_WRITER_SELECTED_ROLE_CONTEXT')
   if id(producer)in self._diagnostic_producers or any(row['path']==self.evidence/name for row in self._diagnostic_producers.values()):raise ValueError('TAIL_NO_PRODUCER_REENROLLMENT')
   self._diagnostic_producers[id(producer)]={'producer':weakref.ref(producer),'path':self.evidence/name,'source':state['sourceIdentity'],'pid':os.getpid(),'thread':threading.get_ident(),'lease':tail['lease'],'attempted':False}
 def _write_diagnostic(self,path,raw,*,producer=None,owner=None):
  path=Path(path).absolute();name=path.relative_to(self.evidence).as_posix();raw=bytes(raw)
  if name not in DIAGNOSTIC_PATHS or len(raw)>DIAGNOSTIC_PATHS[name]:raise ValueError('TAIL_FIXED_SOURCE_ORIGINAL_BOUND')
  with self._locked():
   state=self._state();self._ready(state,closing=True);tail=state.get('diagnosticTail')or{}
   if state['phase']!='FAILURE_DRAIN'or tail.get('released')is not False or tail.get('sourceIdentity')!=state['sourceIdentity']or not self._tail_actor(state):raise ValueError('TAIL_FAILURE_ONLY_SOURCE_ACTOR')
   token=tail['lease'];row=state['leaseActors'].get(token,{})
   if row.get('parentPID')!=state['rootPID']or row.get('childPID')is not None or 'lifecycle'not in state['inFlight'].get(token,{}):raise ValueError('TAIL_EXACT_ORIGINAL_ROOT_HELD_LEASE')
   if producer is not None:
    cap=self._diagnostic_producers.get(id(producer))
    if cap is None or cap['producer']()is not producer or cap['path']!=path or cap['source']!=state['sourceIdentity']or cap['pid']!=os.getpid()or cap['thread']!=threading.get_ident()or cap['lease']!=token or cap['attempted']:raise ValueError('TAIL_EXACT_ENROLLED_CAPTURE_ONCE')
    cap['attempted']=True
   else:
    if self._diagnostic_owner is None or self._diagnostic_owner()is not owner or owner.budget is not self or owner.root!=self.evidence or owner.digest!=state.get('releaseEscrow',{}).get('release')or name not in('reports/owner-error.txt','reports/ui-failure-final.json','reports/owner-terminal.json'):raise ValueError('TAIL_EXACT_REGISTERED_ROOT_OWNER_ORIGINAL')
   if path.exists():raise ValueError('TAIL_NO_OVERWRITE_OR_RETRY')
   active={'kind':'diagnostic-tail','owner':'closure','fundingOwner':'lifecycle','path':path,'lease':token,'parent':os.getpid(),'source':state['sourceIdentity'],'maximum':DIAGNOSTIC_PATHS[name]}
  previous=getattr(self.local,'failure_reserved',None)
  if previous is not None:raise ValueError('TAIL_NO_NESTED_DRAIN_CAPABILITY')
  self.local.failure_reserved=(active,raw,{'offset':0,'ticket':object()})
  try:return self.write('closure',path,raw,closing=True)
  finally:self.local.failure_reserved=previous
 def write_diagnostic_original(self,producer,path):
  from .ipc_trace10 import TraceRing
  from .darwin_disk11 import HostDiskObserver
  from .product_trace15 import WriterTrace
  if type(producer)is TraceRing:raw=TraceRing.export(producer)
  elif type(producer)is HostDiskObserver:raw=HostDiskObserver.export(producer)
  elif type(producer)is WriterTrace:raw=WriterTrace.snapshot(producer)
  else:raise ValueError('TAIL_EXACT_BINARY_SOURCE_PRODUCER')
  return raw,self._write_diagnostic(path,raw,producer=producer)
 def write_owner_diagnostic(self,owner,path,raw):
  return self._write_diagnostic(path,raw,owner=owner)
 def release_diagnostic_tail(self,owner):
  from .product_runtime import WorkbenchRuntime
  if type(owner)is not WorkbenchRuntime or owner.budget is not self or not owner.closed or owner.guardian_close_result.get('normalSDKAndGuardianExitZero')is not True:raise ValueError('TAIL_ALL_NORMAL_PRODUCERS_CLOSED')
  with self._locked():
   state=self._state();self._ready(state,closing=True);tail=state.get('diagnosticTail')or{}
   if state['phase']!='NORMAL_DRAIN'or state.get('failed')or state['rootPID']!=os.getpid()or self._diagnostic_owner is None or self._diagnostic_owner()is not owner or tail.get('released')is not False:raise ValueError('TAIL_NORMAL_ONLY_RELEASE_AFTER_PRODUCER_CLOSE')
   token=tail['lease'];left=state['inFlight'][token]
   if left!={'lifecycle':DIAGNOSTIC_TAIL_BYTES}:raise ValueError('TAIL_NORMAL_PATH_NO_FAILURE_SPEND')
   self.release_lease(token);state=self._state();state['diagnosticTail']['released']=True;state['diagnosticTail']['unusedReturnedBytes']=DIAGNOSTIC_TAIL_BYTES;self._save(state)
 def charge_ephemeral_socket(self,owner,path):
  """Source-fixed Unix health socket allocation charged before bind, no refund."""
  path=self._path(path,owner)
  if not(owner=='guardian'and path.name=='health.sock'or owner=='external_task'and re.fullmatch(r'reports/pw0[12]\.sock',path.relative_to(self.evidence).as_posix())):raise ValueError('SOURCE_PRIVATE_HEALTH_OR_PRODUCT_WRITER_SOCKET_ONLY')
  with self._locked():
   state=self._state();self._ready(state);self._path(path,owner);names=state.setdefault('ephemeralNamespaces',[]);name=str(path.relative_to(self.evidence))
   if name in names or len(names)>=3 or path.exists():raise ValueError('SOURCE_HEALTH_SOCKET_FRESH_BOUND')
   self._spend(state,owner,4096,False);names.append(name);state['writes']+=1;self._save(state)
  return {'path':name,'chargedBytes':4096,'sourceMaximumSockets':3,'durableBeforeBind':True}
 def publish_lifecycle_proof(self,pending,target,io):
  pending=self._path(pending,'lifecycle');target=self._path(target,'lifecycle')
  if pending.parent!=target.parent or not re.fullmatch(r'[a-f0-9]{64}\.json',target.name)or pending.name!=target.name+'.pending':raise ValueError('SOURCE_LIFECYCLE_PROOF_PUBLICATION')
  with self.publication():os.replace(pending,target);io.dirsync(target.parent)
 def ensure(self,owner,charge,*,closing=False):
  with self._locked():
   state=self._state();self._ready(state,closing)
   token=getattr(self.local,'claim',None);pool=(state['normalReserve']if state['phase']=='NORMAL_DRAIN'else state['closingOwners'])if closing else(state['inFlight'][token]if token is not None and owner in state['inFlight'].get(token,{})else state['remaining'])
   if closing and state['phase']=='LIVE':raise ValueError('DRAIN_EMERGENCY_PHASE_REQUIRED')
   if closing and state['phase']=='NORMAL_DRAIN':
    if not self._normal_actor(state):raise ValueError('DRAIN_NORMAL_UNENROLLED_PROCESS')
    logical=owner;owner='lifecycle'if owner=='closure'else owner
    if state['normalLogicalRemaining'].get(logical,-1)<charge:raise ValueError('DRAIN_NORMAL_LOGICAL_PRE_DISPATCH_CAP:'+logical)
   if owner not in pool or type(charge)is not int or charge<0 or pool[owner]<charge:raise ValueError('METADATA_OWNER_PRE_DISPATCH_CAP:'+owner)
   if self.free()-charge<10*2**30+256*MIB:raise ValueError('METADATA_PER_WRITE_DISK_FLOOR')
 def available(self,owner):
  with self._locked():
   state=self._state();self._ready(state);return state['remaining'][owner]
 def reserve_diagnostic(self,job):
  from .diagnostic_job import DiagnosticJob
  if type(job)is not DiagnosticJob or job.budget is not self or job.process is not None or job.lease is not None or job.prefix.parent!=self.evidence/'diagnostics':raise ValueError('DIAGNOSTIC_ORIGINAL_PREDISPATCH_JOB')
  name=job.prefix.name
  if name!='guardian-process'and re.fullmatch(r'product-[A-Za-z0-9_-]{1,64}',name)is None:raise ValueError('DIAGNOSTIC_FIXED_SOURCE_ROLE')
  token=self.reserve_lease({'external_task':2*16384+16384,'command_receipts':16384})
  with self._locked():
   state=self._state();self._ready(state);row=state['leaseActors'][token]
   if row['parentPID']!=state['rootPID']or row['childPID']is not None:raise ValueError('DIAGNOSTIC_ROOT_BEFORE_SPAWN_ONLY')
   row['evidenceRole']='guardian'if name=='guardian-process'else'companion';self._save(state)
  return token
 def _create_member_stage(self,name):
  from .member_stage import MemberStage
  from .storage_profile import MEMBER_LOGICAL_CAP
  maximum=min(128*1024 if name in('admission.json','closure.json','phase-timing.json')else 4096,MEMBER_LOGICAL_CAP[name])
  plan={'member':name,'maximum':maximum,'funding':((maximum+4095)//4096)*4096+4096,'owner':'lifecycle'if name in('closure.json','phase-timing.json')else'guardian','consumed':False}
  if getattr(self.local,'stage_funding_plan',None)is not None:raise ValueError('STAGE_FUNDING_ONE_FACTORY')
  self.local.stage_funding_plan=plan
  try:return MemberStage(self,name)
  finally:self.local.stage_funding_plan=None
 def reserve_lease(self,claims):
  plan=getattr(self.local,'stage_funding_plan',None)
  if plan is not None:
   original=132*1024 if plan['member']in('admission.json','closure.json','phase-timing.json')else 8*1024
   if plan['consumed']or claims!={'guardian':original}:raise ValueError('STAGE_FUNDING_EXACT_FACTORY_CLAIM')
   plan['consumed']=True;claims={plan['owner']:plan['funding']}
  with self._span('reserve'):
   token=secrets.token_hex(8)
   with self._locked():
    state=self._state();self._ready(state)
    if len(state['inFlight'])>=16:raise ValueError('METADATA_INFLIGHT_BOUND')
    for owner,n in claims.items():
     if owner not in state['remaining']or type(n)is not int or n<0 or state['remaining'][owner]<n:raise ValueError('METADATA_PRE_DISPATCH_RESERVATION:'+owner)
    for owner,n in claims.items():state['remaining'][owner]-=n
    state['inFlight'][token]=dict(claims);state['leaseActors'][token]={'parentPID':os.getpid(),'reservedHostNs':time.monotonic_ns(),'childPID':None}
    if state.get('baselineBootstrap'):state['leaseActors'][token]['baselineGrant']=self._baseline_binding(state)
    self._save(state)
   return token

 def bind_lease_child(self,token,pid):
  if type(pid)is not int or pid<=0:raise ValueError('LEASE_ACTUAL_PID')
  with self._locked():
   state=self._state();self._ready(state);row=state['leaseActors'][token]
   if row['parentPID']!=os.getpid()or row['childPID']is not None:raise ValueError('LEASE_CHILD_OWNERSHIP')
   row['childPID']=pid;row['spawnedHostNs']=time.monotonic_ns();self._save(state)
 @contextmanager
 def use_lease(self,token):
  previous=getattr(self.local,'claim',None)
  with self._locked():
   if token not in self._state()['inFlight']:raise ValueError('METADATA_LEASE_NOT_OWNED')
  self.local.claim=token
  try:yield
  finally:self.local.claim=previous
 def release_lease(self,token):
  with self._span('release'):
   with self._locked():
    state=self._state()
    if state.get('phase')=='FAILURE_DRAIN':raise ValueError('FAILED_LEASE_NO_REFUND')
    if state.get('memberStageActive',{} )is not None and state.get('memberStageActive',{}).get('lease')==token and getattr(self.local,'stage_finalize',None)!=token:raise ValueError('MEMBER_STAGE_SOURCE_FINALIZATION_REQUIRED')
    if token not in state['inFlight']:raise ValueError('METADATA_LEASE_NO_DOUBLE_RELEASE')
    left=state['inFlight'].pop(token);state['leaseActors'].pop(token,None)
    for owner,n in left.items():state['remaining'][owner]+=n
    self._save(state)

 def register_failure_producer(self,producer):
  """Enroll an actual funded source object, never a caller owner/path grant."""
  from .host_health import AuditQueue,AUDIT_LEASE
  from .emulator import SDKConsoleOutput as OwnedOutput
  from .member_stage import MemberStage
  from .once_store import CapturedOperation
  from .evidence_ownership import RootIdentityQuery,DiagnosticCloseReceipt
  if producer.budget is not self:raise ValueError('FAILURE_RESERVED_FOREIGN_BUDGET')
  if type(producer)is AuditQueue:
   owner=producer.owner;path=producer.path;lease=producer.lease;maximum=AUDIT_LEASE[owner]
   rel=str(Path(path).relative_to(self.evidence))
   pattern=r'guardian/health-audit\.bin'if owner=='guardian'else r'sessions/[A-Za-z0-9_-]{1,64}/resources/health-audit\.bin'
   if owner not in('guardian','monitor')or re.fullmatch(pattern,rel)is None:raise ValueError('FAILURE_RESERVED_AUDIT_DOMAIN')
   if Path(path).exists():raise ValueError('FAILURE_RESERVED_AUDIT_NO_REUSE')
   child=None;kind='audit'
  elif type(producer)is OwnedOutput:
   if producer.owner!='guardian'or producer.maximum!=500*1024 or producer.paths!={'stdout':self.evidence/'guardian/console.txt'}:raise ValueError('FAILURE_RESERVED_CONSOLE_DOMAIN')
   if not self.mock and type(producer.process)is not subprocess.Popen:raise ValueError('FAILURE_RESERVED_ORIGINAL_POPEN')
   owner='guardian';path=producer.paths['stdout'];lease=producer.lease;maximum=producer.maximum;child=producer.process.pid;kind='console'
  elif type(producer)is MemberStage:
   owner='guardian';path=producer.path;lease=producer.lease;maximum=producer.maximum;child=None;kind='member-stage'
   if producer.parent!=os.getpid()or producer.thread_id!=threading.get_ident()or producer.raw is not None or path!=self.evidence/'guardian'/producer.name:raise ValueError('FAILURE_MEMBER_STAGE_ORIGINAL_ENROLLMENT')
  elif type(producer)is CapturedOperation:
   producer.validate_source();owner=producer.owner;path=producer.path;lease=producer.lease;maximum=producer.maximum;child=producer.lease_child_pid();kind='store-capture'
  elif type(producer)in(RootIdentityQuery,DiagnosticCloseReceipt):
   producer.validate_source();owner=producer.owner;path=producer.path;lease=producer.lease;maximum=producer.maximum;child=producer.child_pid();kind='root-identity'if type(producer)is RootIdentityQuery else'diagnostic-close'
  else:raise ValueError('FAILURE_RESERVED_EXACT_SOURCE_PRODUCER')
  if kind=='member-stage':
   plan=getattr(self.local,'stage_funding_plan',None)
   if plan is None or plan['member']!=producer.name or not plan['consumed']or producer.raw is not None:raise ValueError('STAGE_FUNDING_EXACT_CONSTRUCTOR_SCOPE')
   producer.maximum=plan['maximum'];producer.funding=plan['funding'];producer.funding_owner=plan['owner'];maximum=producer.maximum
  funding_owner=('guardian'if kind=='console'and self.snapshot().get('storageProfile')else'monitor'if kind=='audit'and owner=='guardian'and self.snapshot().get('storageProfile')else'lifecycle'if kind=='member-stage'and producer.name in('closure.json','phase-timing.json')else owner)
  if getattr(producer,'funding_owner',owner)!=funding_owner:raise ValueError('SOURCE_FIXED_FUNDING_OWNER')
  with self._locked():
   state=self._state();row=state['leaseActors'].get(lease)
   allowed_phase=state.get('phase')=='LIVE'or kind in('member-stage','store-capture')and state.get('phase')=='NORMAL_DRAIN'and self._normal_actor(state)
   funded=state['inFlight'].get(lease,{})
   if not allowed_phase or state.get('failed')or not isinstance(row,dict)or row.get('parentPID')!=os.getpid()or row.get('childPID')!=child or funding_owner not in funded:raise ValueError('FAILURE_RESERVED_ORIGINAL_LIVE_FUNDED_LEASE')
   if id(producer)in self._failure_producers or any(v['lease']==lease for v in self._failure_producers.values()):raise ValueError('FAILURE_RESERVED_NO_REENROLLMENT')
   self._path(path,owner,True)
   self._failure_producers[id(producer)]={'producer':weakref.ref(producer),'lease':lease,'owner':owner,'path':Path(path),'maximum':maximum,'child':child,'parent':os.getpid(),'source':state['sourceIdentity'],'kind':kind,'fundingOwner':funding_owner,'lastTicket':None,'uncertain':False}
   if kind=='store-capture':self._failure_producers[id(producer)].update(sourceNonce=producer.source_nonce,observedOriginals=[],captureSource=producer)

 def failure_reserved_write(self,producer,raw):
  """Finish exact already-observed bytes from that producer's original lease.
  No normal remaining pool or emergency pool is available through this API.
  A failed/ambiguous write is sticky; its original reservation is never refunded.
  """
  from .host_health import AuditQueue
  from .emulator import SDKConsoleOutput as OwnedOutput
  from .member_stage import MemberStage
  from .once_store import CapturedOperation
  from .evidence_ownership import RootIdentityQuery,DiagnosticCloseReceipt
  cap=self._failure_producers.get(id(producer))
  if cap is None or cap['producer']()is not producer or cap['parent']!=os.getpid()or cap['uncertain']:raise ValueError('FAILURE_RESERVED_NOT_ENROLLED_OR_UNCERTAIN')
  if type(raw)is not bytes:raise ValueError('FAILURE_RESERVED_ORIGINAL_BYTES')
  if type(producer)is AuditQueue:request=AuditQueue.failure_reserved_request(producer,raw)
  elif type(producer)is OwnedOutput:request=OwnedOutput.failure_reserved_request(producer,raw)
  elif type(producer)is MemberStage:request=MemberStage.failure_reserved_request(producer,raw)
  elif type(producer)is CapturedOperation:request=CapturedOperation.failure_reserved_request(producer,raw)
  elif type(producer)in(RootIdentityQuery,DiagnosticCloseReceipt):request=producer.failure_reserved_request(raw)
  else:raise ValueError('FAILURE_RESERVED_EXACT_SOURCE_PRODUCER')
  if cap['kind']=='store-capture':
   producer.validate_source()
   cap={**cap,'owner':request['owner'],'path':request['path'],'child':producer.lease_child_pid()}
  ticket=(str(cap['path']),request['offset'],request['ticket'],hashlib.sha256(raw).hexdigest())
  end=len(raw)if cap['kind']=='store-capture'else request['offset']+len(raw)
  if ticket==cap['lastTicket']or end>cap['maximum']:raise ValueError('FAILURE_RESERVED_REPLAY_OR_BOUND')
  previous=getattr(self.local,'failure_reserved',None)
  if previous is not None:raise ValueError('FAILURE_RESERVED_NO_NESTED_GRANT')
  cap['lastTicket']=ticket
  self._failure_producers[id(producer)]['lastTicket']=ticket
  self.local.failure_reserved=(cap,raw,request)
  try:return self.write(cap['owner'],cap['path'],raw,append=request.get('append',cap['kind']!='member-stage'),closing=True)
  except BaseException as error:
   cap['uncertain']=True;self._failure_producers[id(producer)]['uncertain']=True;path=cap['path'];observed=None
   try:observed=path.stat().st_size if path.exists()and not path.is_symlink()else None
   except BaseException as secondary:error.add_note('FAILURE_RESERVED_OBSERVATION_SECONDARY:'+type(secondary).__name__+':'+str(secondary)[:128])
   producer.failure_reserved_io={'offset':request['offset'],'pendingBytes':len(raw),'pendingSHA256':ticket[-1],'observedFileBytes':observed,'durableCommitProven':False,'IOOutcomeUnknown':True,'failure':type(error).__name__+':'+str(error)[:256]}
   raise
  finally:self.local.failure_reserved=previous

 def _failure_reserved_validate(self,state,owner,path,raw):
  active=getattr(self.local,'failure_reserved',None)
  if active is None:return None
  cap,wanted,request=active;row=state['leaseActors'].get(cap['lease'],{})
  if cap['kind']=='diagnostic-tail':
   tail=state.get('diagnosticTail')or{}
   if state['phase']!='FAILURE_DRAIN'or cap['parent']!=os.getpid()or cap['source']!=state['sourceIdentity']or owner!='closure'or Path(path)!=cap['path']or raw is not wanted or len(raw)>cap['maximum']or tail.get('lease')!=cap['lease']or tail.get('released')is not False or row.get('parentPID')!=state['rootPID']or row.get('childPID')is not None or not self._tail_actor(state):raise ValueError('TAIL_EXACT_SOURCE_FAILURE_PUBLICATION')
   return cap
  publication=getattr(self.local,'member_publication',None)
  if publication is not None:
   if type(publication)is not tuple or len(publication)!=4:raise ValueError('FAILURE_MEMBER_PUBLICATION_SCHEMA')
   logical,original,_,encoded_original=publication
   if Path(path)!=self.evidence/'guardian/normal-evidence.pack'or raw is not encoded_original:raise ValueError('FAILURE_MEMBER_PHYSICAL_SCOPE')
   path=logical;raw=original
  if state['phase']!='FAILURE_DRAIN'or not state.get('failed')or cap['parent']!=os.getpid()or state['sourceIdentity']!=cap['source']or owner!=cap['owner']or Path(path)!=cap['path']or raw!=wanted or row.get('parentPID')!=cap['parent']or row.get('childPID')!=cap['child']or cap.get('fundingOwner',owner)not in state['inFlight'].get(cap['lease'],{}):raise ValueError('FAILURE_RESERVED_SCOPE_OR_LEASE_DRIFT')
  if cap['kind']=='console'and cap['producer']().process.pid!=cap['child']:raise ValueError('FAILURE_RESERVED_PID_DRIFT')
  path=Path(path)
  if publication is not None:
   pack=self.evidence/'guardian/normal-evidence.pack'
   physical_size=pack.stat().st_size if pack.exists()else 0
   if physical_size!=len(self._member_encoder.physical):raise ValueError('FAILURE_MEMBER_PHYSICAL_PREFIX_UNKNOWN')
   size=len(self._member_encoder.members.get(path.name,{}).get('raw',b''))
  else:size=path.stat().st_size if path.exists()else 0
  if size!=request['offset']:raise ValueError('FAILURE_RESERVED_PREFIX_OFFSET_UNKNOWN')
  return cap

 @contextmanager
 def cleanup_operation(self,claims):
  """One bounded normal Guardian cleanup group from protected regular funds.
  This cannot grant NORMAL_DRAIN, start actors, borrow terminal/emergency quota,
  or persist outputs using a temporary capture allowance.
  """
  if type(claims)is not dict or set(claims)!={'guardian'}or type(claims['guardian'])is not int or not 0<claims['guardian']<=NORMAL_CLEANUP_GUARDIAN:raise ValueError('DRAIN_NORMAL_CLEANUP_SOURCE_CLAIM')
  previous=getattr(self.local,'claim',None);token=secrets.token_hex(8);primary=None
  with self._locked():
   state=self._state();self._ready(state)
   if state['phase']!='NORMAL_DRAIN'or not self._normal_actor(state):raise ValueError('DRAIN_NORMAL_CLEANUP_CAPABILITY')
   if len(state['inFlight'])>=16 or state['normalCleanupReserve'].get('guardian',0)<claims['guardian']:raise ValueError('DRAIN_NORMAL_CLEANUP_PROTECTED_CAP')
   state['normalCleanupReserve']['guardian']-=claims['guardian'];state['inFlight'][token]=dict(claims);state['leaseActors'][token]={'parentPID':os.getpid(),'reservedHostNs':time.monotonic_ns(),'childPID':None,'normalCleanup':True};self._save(state)
  self.local.claim=token
  try:yield token
  except BaseException as error:
   primary=error
   try:self.begin_failure_drain(error)
   except BaseException as secondary:error.add_note('CLEANUP_OPERATION_REVOCATION_SECONDARY:'+str(secondary)[:192])
   raise
  finally:
   self.local.claim=previous
   try:
    with self._locked():
     state=self._state()
     if state['phase']=='FAILURE_DRAIN':continue_failure=True
     else:continue_failure=False
     if continue_failure:
      if token not in state['inFlight']:raise ValueError('FAILED_CLEANUP_ORIGINAL_LEASE_MISSING')
     else:
      left=state['inFlight'].pop(token);row=state['leaseActors'].pop(token)
      if row.get('normalCleanup')is not True or set(left)!={'guardian'}or not 0<=left['guardian']<=claims['guardian']:raise ValueError('DRAIN_NORMAL_CLEANUP_ORIGINAL_RESERVATION')
      state['normalCleanupReserve']['guardian']+=left['guardian']
      if state['normalCleanupReserve']['guardian']>NORMAL_CLEANUP_GUARDIAN:raise ValueError('DRAIN_NORMAL_CLEANUP_NO_REFUND_OR_GROWTH')
      self._save(state)
   except BaseException as secondary:
    if primary is None:raise
    primary.add_note('CLEANUP_OPERATION_RELEASE_SECONDARY:'+str(secondary)[:192])

 @contextmanager
 def operation(self,claims):
  """Atomic multi-owner predispatch reservation, bound to this thread's writes."""
  previous=getattr(self.local,'claim',None)
  token=secrets.token_hex(8)
  with self._span('reserve'):
   with self._locked():
    state=self._state();self._ready(state)
    if len(state['inFlight'])>=16:raise ValueError('METADATA_INFLIGHT_BOUND')
    for owner,n in claims.items():
     if owner not in state['remaining']or type(n)is not int or n<0 or state['remaining'][owner]<n:raise ValueError('METADATA_PRE_DISPATCH_RESERVATION:'+owner)
    for owner,n in claims.items():state['remaining'][owner]-=n
    state['inFlight'][token]=dict(claims);state['leaseActors'][token]={'parentPID':os.getpid(),'reservedHostNs':time.monotonic_ns(),'childPID':None}
    if state.get('baselineBootstrap'):state['leaseActors'][token]['baselineGrant']=self._baseline_binding(state)
    self._save(state)
  self.local.claim=token
  primary=None
  try:yield token
  except BaseException as error:primary=error;raise
  finally:
   self.local.claim=previous
   try:
    with self._span('release'):
     with self._locked():
      state=self._state()
      if state['phase']!='FAILURE_DRAIN':
       retired=[]
       if primary is None:
        from .once_store import CapturedOperation
        for key,cap in self._failure_producers.items():
         if cap['lease']!=token or cap['kind']!='store-capture':continue
         source=cap['producer']()
         if type(source)is not CapturedOperation or cap.get('captureSource')is not source or key!=id(source)or source.budget is not self or source.lease!=token or source.parent!=os.getpid()or source.thread_id!=threading.get_ident()or cap['source']!=state['sourceIdentity']or cap['sourceNonce']!=source.source_nonce or source.active or not source.completed or source.pending is not None or source.failure_reserved_io is not None or cap['uncertain']or any(v is not None for v in cap['observedOriginals'])or source.dto_counter_reserved!=source.dto_counter_consumed:raise ValueError('CAPTURE_TERMINAL_RELEASE_NOT_PROVEN')
         retired.append((key,cap))
       left=state['inFlight'].pop(token,{});state['leaseActors'].pop(token,None)
       for owner,n in left.items():state['remaining'][owner]+=n
       self._save(state)
       # Only a successful capture plus the original durable lease release
       # revokes this RAM capability. Failed/uncertain entries stay enrolled.
       for key,cap in retired:
        if self._failure_producers.get(key)is not cap:raise ValueError('CAPTURE_RETIRE_IDENTITY_DRIFT')
        del self._failure_producers[key]
   except BaseException as release:
    if primary is not None:primary.add_note('OPERATION_RELEASE_UNDURABLE:'+str(release))
    else:raise
 def _spend_member_producer(self,state,path,charge,closing):
  from .emulator import SDKConsoleOutput as OwnedOutput
  from .host_health import AuditQueue
  lease=getattr(self.local,'claim',None);kind='console'if path.name=='console.txt'else'audit';billed='guardian'if kind=='console'else'monitor'
  found=[cap for cap in self._failure_producers.values()if cap['kind']==kind and cap['owner']=='guardian'and cap['lease']==lease]
  if len(found)!=1:raise ValueError('MEMBER_FUNDING_EXACT_SOURCE_REQUIRED')
  cap=found[0];producer=cap['producer']();row=state['leaseActors'].get(lease,{})
  if cap['fundingOwner']!=billed or cap['source']!=state['sourceIdentity']or cap['parent']!=os.getpid()or cap['path']!=path or producer is None or producer.budget is not self or producer.funding_owner!=billed or row.get('parentPID')!=os.getpid()or row.get('childPID')!=cap['child']:raise ValueError('MEMBER_FUNDING_SOURCE_OR_LEASE_DRIFT')
  if kind=='console':
   if type(producer)is not OwnedOutput or producer.process.pid!=cap['child']:raise ValueError('CONSOLE_FUNDING_ORIGINAL_CHILD')
  elif type(producer)is not AuditQueue:raise ValueError('AUDIT_FUNDING_ORIGINAL_PRODUCER')
  bootstrap=(kind=='console'and getattr(producer,'bootstrap_pending',False)is True and producer.thread.ident is None and not producer.captures and self.local.member_publication[1]==b'')
  raw_parent_reference=(kind=='console'and type(producer)is OwnedOutput and producer.raw_console_profile is True and producer.thread_reference is self.local.member_publication[1]and producer.done.is_set()and not producer.thread.is_alive()and producer.eof=={'stdout'}and len(producer.thread_reference)<=2048)
  if producer.thread.ident!=threading.get_ident()and not bootstrap and self.local.member_publication[1]!=b''and not raw_parent_reference:raise ValueError('MEMBER_FUNDING_PARENT_SEAL_ONLY')
  if not bootstrap and producer.thread.ident!=threading.get_ident()and(producer.thread.is_alive()or (kind=='console'and 'stdout'not in producer.eof)or(kind=='audit'and(not producer.done.is_set()or producer.committed!=producer.produced))):raise ValueError('MEMBER_FUNDING_WRITER_OR_VERIFIED_EOF_ONLY')
  pool=state['inFlight'].get(lease,{})
  if pool.get(billed,-1)<charge:raise ValueError('MEMBER_FUNDING_ORIGINAL_BALANCE')
  if closing and state['phase']=='NORMAL_DRAIN':
   self._normal_close_billing(state,'guardian',path)
   if state['normalLogicalRemaining'].get('guardian',-1)<charge:raise ValueError('MEMBER_FUNDING_NORMAL_LOGICAL_CAP')
   state['normalLogicalRemaining']['guardian']-=charge
  pool[billed]-=charge;state['usedUpperBound']+=charge
  state.setdefault('memberFundingDebits',{}).setdefault(path.name,{}).setdefault(billed,0);state['memberFundingDebits'][path.name][billed]+=charge
 def _spend(self,state,owner,charge,closing,path=None):
  logical=owner
  publication=getattr(self.local,'member_publication',None)
  if publication is not None:
   logical_path,wanted,*_=publication
   if owner!='guardian'or Path(path)!=self.evidence/'guardian/normal-evidence.pack':raise ValueError('MEMBER_PUBLICATION_OWNER_PATH')
   path=logical_path
  if owner=='guardian'and state.get('storageProfile')and state['phase']!='FAILURE_DRAIN':
   used=state.get('normalProfileAllocatedBytes',0)
   if type(used)is not int or used<0 or used+charge>state['storageProfile']['normalAllocatedBytes']:raise ValueError('STORAGE_PROFILE_NORMAL_ALLOCATED_EXHAUSTED')
   state['normalProfileAllocatedBytes']=used+charge
  active=getattr(self.local,'failure_reserved',None)
  if active is not None:
   cap,_,_=active;pool=state['inFlight'].get(cap['lease'],{})
   billed=cap.get('fundingOwner',owner)
   if not closing or state['phase']!='FAILURE_DRAIN'or owner!=cap['owner']or Path(path)!=cap['path']or pool.get(billed,-1)<charge:raise ValueError('FAILURE_RESERVED_ORIGINAL_BALANCE_EXHAUSTED')
   pool[billed]-=charge;state['usedUpperBound']+=charge
   if publication is not None and Path(path).name in('console.txt','health-audit.bin','closure.json','phase-timing.json'):
    state.setdefault('memberFundingDebits',{}).setdefault(Path(path).name,{}).setdefault(billed,0);state['memberFundingDebits'][Path(path).name][billed]+=charge
   return
  stage=getattr(self.local,'member_stage',None)
  if stage is not None:
   from .member_stage import MemberStage
   cap=self._failure_producers.get(id(stage));row=state['leaseActors'].get(stage.lease,{})
   if publication is None or type(stage)is not MemberStage or cap is None or cap['producer']()is not stage or stage.parent!=os.getpid()or stage.thread_id!=threading.get_ident()or stage.raw is not wanted or owner!='guardian'or Path(path)!=stage.path or row.get('parentPID')!=os.getpid()or row.get('childPID')is not None:raise ValueError('MEMBER_STAGE_EXACT_SOURCE_PUBLICATION')
   pool=state['inFlight'].get(stage.lease,{})
   if cap.get('fundingOwner')!=stage.funding_owner or pool.get(stage.funding_owner,-1)<charge:raise ValueError('MEMBER_STAGE_ORIGINAL_BALANCE')
   if closing and state['phase']=='NORMAL_DRAIN':
    self._normal_close_billing(state,owner,path)
    if state['normalLogicalRemaining'].get(owner,-1)<charge:raise ValueError('MEMBER_STAGE_NORMAL_LOGICAL_CAP')
    state['normalLogicalRemaining'][owner]-=charge
   pool[stage.funding_owner]-=charge;state['usedUpperBound']+=charge
   state.setdefault('memberFundingDebits',{}).setdefault(stage.name,{}).setdefault(stage.funding_owner,0);state['memberFundingDebits'][stage.name][stage.funding_owner]+=charge;return
  if publication is not None and Path(path).name in('console.txt','health-audit.bin'):
   self._spend_member_producer(state,Path(path),charge,closing);return
  token=getattr(self.local,'claim',None)
  if not closing and state.get('leaseActors',{}).get(token,{}).get('normalCleanup')is True:raise ValueError('DRAIN_CLEANUP_DURABLE_OUTPUT_REQUIRES_CLOSING_PATH')
  if closing:
   if state['phase']=='NORMAL_DRAIN':
    billed=self._normal_close_billing(state,owner,path)
    if state['normalLogicalRemaining'].get(logical,-1)<charge or state['normalReserve'].get(billed,-1)<charge:raise ValueError('DRAIN_NORMAL_RESERVED_CAP:'+logical)
    state['normalLogicalRemaining'][logical]-=charge;state['normalReserve'][billed]-=charge
    cap=state['normalDrain'];cap['chargedBytesByOwner'][billed]=cap['chargedBytesByOwner'].get(billed,0)+charge;cap['logicalBytesByOwner'][logical]=cap['logicalBytesByOwner'].get(logical,0)+charge
    state['usedUpperBound']+=charge;return
   elif state['phase']!='FAILURE_DRAIN':raise ValueError('DRAIN_EMERGENCY_PHASE_REQUIRED')
  if closing:
   if state['closureRemaining']<charge or state['closingOwners'].get(owner,0)<charge:raise ValueError('METADATA_CLOSURE_RESERVE_EXHAUSTED:'+owner)
   state['closureRemaining']-=charge;state['closingOwners'][owner]-=charge
  else:
   token=getattr(self.local,'claim',None);pool=state['inFlight'][token]if token is not None and owner in state['inFlight'].get(token,{})else state['remaining']
   if pool.get(owner,-1)<charge:raise ValueError('METADATA_OWNER_WORST_CASE_EXHAUSTED:'+owner)
   pool[owner]-=charge
  state['usedUpperBound']+=charge
 def reserve_counter(self,kind,n):
  """Pre-fund source-fixed local health credits; no hot ledger calls or reset."""
  if type(n)is not int or(kind,n)not in(('guardianRows',4200),('monitorRows',2100)):raise ValueError('SOURCE_FIXED_HEALTH_COUNTER_CREDITS')
  with self._locked():
   state=self._state();self._ready(state)
   if state['counters'][kind]+n>LIMITS[kind]:raise ValueError('METADATA_SOURCE_COUNTER:'+kind)
   state['counters'][kind]+=n;self._save(state)
  return {'kind':kind,'reservedCredits':n,'globalCeiling':LIMITS[kind],'reservedNotProduced':True,'refunded':False}
 def tick(self,kind):
  with self._locked():
   state=self._state();self._ready(state)
   if kind not in LIMITS or state['counters'][kind]>=LIMITS[kind]:raise ValueError('METADATA_SOURCE_COUNTER:'+kind)
   state['counters'][kind]+=1;self._save(state);return state['counters'][kind]
 def write(self,owner,path,raw,*,append=False,closing=False,_failure=False):
  try:
   if owner=='guardian'and not _failure and getattr(self.local,'member_publication',None)is None:
    from .member_pack import MEMBERS
    p=Path(path).absolute()
    if p.parent==self.evidence/'guardian'and p.name in MEMBERS:
     with self._locked():selected=self._state().get('storageProfile')
     if selected:return self._member_write(p,bytes(raw),append=append,closing=closing)
   return self._write(owner,path,raw,append=append,closing=closing,_failure=_failure)
  except BaseException as primary:
   try:self.begin_failure_drain(primary)
   except BaseException as secondary:primary.add_note('DRAIN_WRITE_REVOCATION_SECONDARY:'+type(secondary).__name__+':'+str(secondary)[:192])
   raise
 def _audit_writer_locked(self,state,producer):
  from .host_health import AuditQueue
  cap=self._failure_producers.get(id(producer))
  path=self.evidence/'guardian/health-audit.bin'
  if type(producer)is not AuditQueue or producer.budget is not self or producer.owner!='guardian'or producer.path!=path or producer.root!=path.parent or cap is None or cap['producer']()is not producer or cap['kind']!='audit'or cap['path']!=path or cap['owner']!='guardian'or cap['lease']!=producer.lease or cap['parent']!=os.getpid()or cap['source']!=state['sourceIdentity']or producer.thread.ident!=threading.get_ident():raise ValueError('AUDIT_PUBLICATION_EXACT_WRITER_SOURCE_PATH')
  row=state['leaseActors'].get(producer.lease,{})
  if row.get('parentPID')!=os.getpid()or row.get('childPID')is not None or producer.funding_owner!='monitor'or cap.get('fundingOwner')!='monitor'or 'monitor'not in state['inFlight'].get(producer.lease,{}):raise ValueError('AUDIT_PUBLICATION_ORIGINAL_HELD_LEASE')
  return cap
 def audit_writer_phase(self,producer):
  """The original phase read also validates the exact producer before any IO."""
  with self._locked():
   state=self._state();self._ready(state,state['phase']=='FAILURE_DRAIN');self._audit_writer_locked(state,producer)
   if getattr(self.local,'claim',None)!=producer.lease:raise ValueError('AUDIT_PUBLICATION_ORIGINAL_LEASE_SCOPE')
   return state['phase']
 def _audit_publication_producer(self,state,path,raw):
  """Source proof for the one writer entitled to replenish its own window."""
  from .host_health import AuditQueue,HEADER,ROW_BYTES
  if Path(path)!=self.evidence/'guardian/health-audit.bin'or not raw or state['phase']=='FAILURE_DRAIN':return None
  lease=getattr(self.local,'claim',None)
  found=[cap for cap in self._failure_producers.values()if cap['kind']=='audit'and cap['lease']==lease and cap['owner']=='guardian']
  if not found:return None # An ordinary member write never receives funding.
  if len(found)!=1:raise ValueError('AUDIT_PUBLICATION_UNIQUE_SOURCE_LEASE')
  cap=found[0];producer=cap['producer']();self._audit_writer_locked(state,producer)
  pending=producer.failure_pending
  if type(pending)is not tuple or pending[0]is not raw or pending[1]!=producer.committed_bytes or pending[2]<=producer.committed:raise ValueError('AUDIT_PUBLICATION_ORIGINAL_PENDING_BATCH')
  if id(producer)in self._audit_funding_tickets:raise ValueError('AUDIT_PUBLICATION_PREVIOUS_TICKET_NOT_CONSUMED')
  at=0;seq=producer.committed;first=seq+1;count=0
  while at<len(raw):
   if at+HEADER.size>len(raw):raise ValueError('AUDIT_PUBLICATION_TORN_HEADER')
   n,kind,size=HEADER.unpack_from(raw,at);at+=HEADER.size
   if n!=seq+1 or kind not in(1,2,3)or size>ROW_BYTES or at+size>len(raw):raise ValueError('AUDIT_PUBLICATION_SEQUENCE_KIND_LENGTH')
   seq=n;at+=size;count+=1
  if not 1<=count<=8 or seq!=pending[2]or seq>producer.produced:raise ValueError('AUDIT_PUBLICATION_SOURCE_BATCH_BOUND')
  previous=state.get('logicalMemberRefs',{}).get('health-audit.bin',{})
  if previous.get('logicalBytes',0)!=pending[1]:raise ValueError('AUDIT_PUBLICATION_PREVIOUS_DURABLE_PREFIX')
  return producer,first,seq,pending[1]
 def claim_guardian_pack(self):
  """One enrolled child and one budget instance; never reconstruct an encoder."""
  deadline=time.monotonic_ns()+2_000_000_000
  while True:
   with self._locked(deadline):
    state=self._state();self._ready(state)
    if not state.get('storageProfile'):return None
    pending=any(row.get('evidenceRole')=='guardian'and row.get('parentPID')==os.getppid()==state['rootPID']and row.get('childPID')is None for row in state['leaseActors'].values())
    if not pending or time.monotonic_ns()>=deadline:break
   time.sleep(.001)
  with self._locked(deadline):
   state=self._state();self._ready(state)
   actors=[(key,row)for key,row in state['leaseActors'].items()if row.get('evidenceRole')=='guardian'and row.get('parentPID')==state['rootPID']==os.getppid()and row.get('childPID')==os.getpid()and key in state['inFlight']]
   if os.getpid()==state['rootPID']or len(actors)!=1:raise ValueError('MEMBER_ENROLLED_GUARDIAN_CHILD_ONLY')
   if state.get('memberPackWriter')is not None or (self.evidence/'guardian/normal-evidence.pack').exists():raise ValueError('MEMBER_NO_REATTACH_OR_UNCERTAIN_REUSE')
   self._member_writer_nonce=secrets.token_hex(16)
   state['memberPackWriter']={'pid':os.getpid(),'parentPID':os.getppid(),'lease':actors[0][0],'sourceIdentity':state['sourceIdentity'],'instance':self._member_writer_nonce}
   self._save(state);return dict(state['memberPackWriter'])
 def _check_member_writer(self,state):
  cap=state.get('memberPackWriter')or{};row=state['leaseActors'].get(cap.get('lease'),{})
  if (self._member_writer_nonce is None or cap.get('instance')!=self._member_writer_nonce or cap.get('pid')!=os.getpid()or cap.get('parentPID')!=os.getppid()or cap.get('sourceIdentity')!=state['sourceIdentity']or row.get('childPID')!=os.getpid()or row.get('parentPID')!=state['rootPID']or row.get('evidenceRole')!='guardian'or cap.get('lease')not in state['inFlight']):raise ValueError('MEMBER_SINGLE_GUARDIAN_WRITER_REQUIRED')
 def _member_write(self,logical_path,raw,*,append,closing):
  from .member_pack import Encoder,PROFILE,APPEND_MEMBERS
  from .storage_profile import check_member_shape,MEMBER_LOGICAL_CAP
  logical_path=self._path(logical_path,'guardian',closing)
  check_member_shape(logical_path.name,raw)
  with self._locked():
   state=self._state();self._ready(state,closing);profile=state.get('storageProfile')
   self._check_member_writer(state)
   if not profile or profile['id']!=PROFILE or profile['case']!=self.evidence.name:raise ValueError('MEMBER_SELECTED_PROFILE_REQUIRED')
   if self._member_encoder is None:
    if (self.evidence/'guardian/normal-evidence.pack').exists():raise ValueError('MEMBER_NO_REATTACH_OR_UNCERTAIN_REUSE')
    self._member_encoder=Encoder({'profile':PROFILE,'role':profile['role'],'case':profile['case'],'sourceSHA256':state['sourceIdentity'],'owner':'guardian'})
   encoder=self._member_encoder;name=logical_path.name
   if append!=(name in APPEND_MEMBERS):raise ValueError('MEMBER_SOURCE_APPEND_MODE')
   if len(encoder.members.get(name,{}).get('raw',b''))+len(raw)>MEMBER_LOGICAL_CAP[name]:raise ValueError('MEMBER_LOGICAL_OUTER_CAP')
   audit=self._audit_publication_producer(state,logical_path,raw)
   token,encoded_raw=encoder.prepare(name,raw,final=not append,failure_only=state['phase']=='FAILURE_DRAIN')
   previous=getattr(self.local,'member_publication',None);previous_io=getattr(self.local,'member_publication_io_started',False);self.local.member_publication=(logical_path,raw,token,encoded_raw);self.local.member_publication_io_started=False
   funding_failure=None;ticket=None
   try:
    self._normal_payload(state,logical_path,raw)
    result=self._write('guardian',self.evidence/'guardian/normal-evidence.pack',encoded_raw,append=True,closing=closing)
    ref=encoder.preview_reference(token)
    state=self._state();state.setdefault('logicalMemberRefs',{})[name]=ref
    replenished=None
    if audit is not None:
     producer,first,last,offset=audit
     if state['phase']=='FAILURE_DRAIN':funding_failure=RuntimeError('AUDIT_PUBLICATION_ORIGINAL_FENCE:'+str(state.get('failed')))
     else:
      self._ready(state)
      from .storage_profile import AUDIT_WINDOW
      balance=state['inFlight'].get(producer.lease,{}).get(producer.funding_owner)
      if type(balance)is not int or not 0<=balance<=AUDIT_WINDOW:raise ValueError('AUDIT_WINDOW_ORIGINAL_HELD_BALANCE')
      need=AUDIT_WINDOW-balance
      if state['remaining'][producer.funding_owner]<need:
       funding_failure=ValueError('AUDIT_WINDOW_PRE_ACQUISITION_FUNDING');self._failure_state(state,funding_failure)
      else:
       state['remaining'][producer.funding_owner]-=need;state['inFlight'][producer.lease][producer.funding_owner]+=need;replenished=need
    # This single durable publication couples the actual data locator and next
    # acquisition funding. No memory commit or semaphore grant precedes it.
    self._save(state)
    committed=encoder.commit(token)
    if committed!=ref:raise ValueError('AUDIT_PUBLICATION_PREVIEW_COMMIT_DRIFT')
    if audit is not None and funding_failure is None:
     ticket=_AuditFundingTicket(self,producer,state,ref,first,last,offset,replenished)
     self._audit_funding_tickets[id(producer)]=ticket
     self._audit_funding_snapshots[id(producer)]=_AuditFundingTicket.fingerprint(ticket)
    return{**result,'logicalReference':ref,'physicalPath':str(self.evidence/'guardian/normal-evidence.pack'),'logicalPath':str(logical_path),'logicalBytes':len(raw),'auditFundingTicket':ticket,'auditFundingFailure':funding_failure}
   except BaseException as error:
    if not self.local.member_publication_io_started and str(error)in('STORAGE_PROFILE_NORMAL_ALLOCATED_EXHAUSTED','DRAIN_FAILURE_NO_NORMAL_IO','DRAIN_NORMAL_TERMINAL_FAILURE_MARKER','MEMBER_STAGE_NORMAL_LOGICAL_CAP'):encoder.pending=None
    else:
     try:encoder.abandon_uncertain(token)
     except BaseException as secondary:error.add_note('MEMBER_UNCERTAIN_STATE_SECONDARY:'+type(secondary).__name__+':'+str(secondary))
    if funding_failure is not None and error is not funding_failure:
     funding_failure.add_note('AUDIT_FENCE_PUBLICATION_UNCERTAIN:'+type(error).__name__+':'+str(error));raise funding_failure from error
    raise
   finally:self.local.member_publication=previous;self.local.member_publication_io_started=previous_io
 def uncertain_member_publication(self):
  encoder=self._member_encoder
  return encoder is not None and encoder.pending is not None and encoder.pending[0]=='UNCERTAIN'
 def member_reference(self,name):
  with self._locked():
   state=self._state();ref=state.get('logicalMemberRefs',{}).get(name)
   if not state.get('storageProfile')or ref is None:raise ValueError('MEMBER_EXACT_COMMITTED_REFERENCE_REQUIRED')
   return json.loads(json.dumps(ref))
 def member_size(self,path):
  path=Path(path).absolute()
  with self._locked():
   state=self._state()
   if state.get('storageProfile')and path.parent==self.evidence/'guardian':
    ref=state.get('logicalMemberRefs',{}).get(path.name);return 0 if ref is None else ref['logicalBytes']
   return path.stat().st_size if path.exists()else 0
 def member_exists(self,path):
  path=Path(path).absolute()
  with self._locked():
   state=self._state()
   if state.get('storageProfile')and path.parent==self.evidence/'guardian':return path.name in state.get('logicalMemberRefs',{})
   return path.exists()
 def replenished_audit_window(self,producer,*,ticket=None):
  """Consume the already durable joint publication; never save or fund twice."""
  from .host_health import AuditQueue
  from .storage_profile import AUDIT_WINDOW
  cap=self._failure_producers.get(id(producer))
  if type(producer)is not AuditQueue or cap is None or cap['producer']()is not producer or producer.owner!='guardian'or producer.thread.ident!=threading.get_ident()or cap['parent']!=os.getpid():raise ValueError('AUDIT_WINDOW_ORIGINAL_WRITER_ONLY')
  if type(ticket)is not _AuditFundingTicket or self._audit_funding_tickets.get(id(producer))is not ticket or ticket.used is not False or ticket.budget()is not self or ticket.producer()is not producer or ticket.pid!=os.getpid()or ticket.thread!=threading.get_ident()or ticket.lease!=producer.lease:raise ValueError('AUDIT_WINDOW_EXACT_ONCE_DURABLE_TICKET')
  try:minted=_AuditFundingTicket.fingerprint(ticket)
  except (TypeError,ValueError)as malformed:raise ValueError('AUDIT_WINDOW_IMMUTABLE_MINTED_SCHEMA')from malformed
  if minted!=self._audit_funding_snapshots.get(id(producer)):raise ValueError('AUDIT_WINDOW_IMMUTABLE_MINTED_BATCH')
  with self._locked():
   state=self._state();self._ready(state)
   self._audit_writer_locked(state,producer)
   if not state.get('storageProfile')or state['phase']not in('LIVE','NORMAL_DRAIN')or state['failed']or state['sourceIdentity']!=ticket.source or state['evidenceRoot']!=ticket.root:raise ValueError('AUDIT_WINDOW_NO_FAILED_REPLENISHMENT')
   if state['phase']!=ticket.phase and not(ticket.phase=='LIVE'and state['phase']=='NORMAL_DRAIN'and self._normal_actor(state)):raise ValueError('AUDIT_WINDOW_PHASE_REGRESSION_OR_FOREIGN_GRANT')
   self._path(self.evidence/'guardian/health-audit.bin','guardian',state['phase']=='NORMAL_DRAIN')
   if state['phase']=='NORMAL_DRAIN':self._normal_close_billing(state,'guardian',self.evidence/'guardian/health-audit.bin')
   row=state['leaseActors'].get(producer.lease,{})
   if row.get('parentPID')!=ticket.pid or row.get('childPID')is not None or cap['source']!=ticket.source:raise ValueError('AUDIT_WINDOW_TICKET_SOURCE_LEASE')
   balance=state['inFlight'].get(producer.lease,{}).get(producer.funding_owner)
   if type(balance)is not int or balance!=AUDIT_WINDOW:raise ValueError('AUDIT_WINDOW_DURABLE_FUNDED_BALANCE')
   ref=state.get('logicalMemberRefs',{}).get('health-audit.bin')
   if encoded(ref)!=encoded(ticket.reference)or encoded(producer.last_member_ref)!=encoded(ticket.reference)or producer.committed!=ticket.last or producer.committed_bytes!=ticket.reference['logicalBytes']or producer.digest.hexdigest()!=ticket.reference['logicalSHA256']:raise ValueError('AUDIT_WINDOW_TICKET_BATCH_OR_REFERENCE')
   if type(ticket.first)is not int or type(ticket.last)is not int or type(ticket.offset)is not int or not 1<=ticket.first<=ticket.last or ticket.last-ticket.first>=8 or not 0<=ticket.offset<producer.committed_bytes:raise ValueError('AUDIT_WINDOW_TICKET_ORIGINAL_BATCH_BOUND')
   # Global phase and local acquisition credits share one linearization point.
   # No caller can grant credits in a gap after this function has returned.
   with producer.permit_lock:
    from .storage_profile import AUDIT_PERMITS
    if producer.credits_frozen or type(producer.permits)is not int or not 0<=producer.permits<=AUDIT_PERMITS or producer.permits+len(producer.pending_permits)+len(producer.acquiring)!=AUDIT_PERMITS or any(n not in producer.pending_permits for n in range(ticket.first,ticket.last+1)):raise ValueError('AUDIT_WINDOW_TICKET_ORIGINAL_PERMITS')
    ticket.used=True;self._audit_funding_tickets.pop(id(producer));self._audit_funding_snapshots.pop(id(producer))
    for n in range(ticket.first,ticket.last+1):producer.pending_permits.pop(n)
    producer.permits+=ticket.last-ticket.first+1
   return ticket.replenished
 def write_member_value(self,name,value,*,closing=False):
  """Fund a fixed source JSON record before bounded serialization."""
  from .member_stage import MemberStage
  from .storage_profile import encode_member_value
  with self._locked():selected=self._state().get('storageProfile');phase=self._state()['phase']
  if not selected:return self.write('guardian',self.evidence/'guardian'/name,encode_member_value(name,value),closing=closing)
  if phase=='FAILURE_DRAIN':
   # Original emergency evidence remains bounded by the original pools. This
   # cannot mint a new staged producer or protected normal credit.
   return self.write('guardian',self.evidence/'guardian'/name,encode_member_value(name,value),closing=True)
  stage=self._create_member_stage(name);primary=None
  try:
   raw=stage.produce(value)
   with self.use_lease(stage.lease):
    previous=getattr(self.local,'member_stage',None);self.local.member_stage=stage
    try:
     result=self.write('guardian',stage.path,raw,closing=closing)
     if result.get('logicalReference',{}).get('failureOnly')is True:raise ValueError('MEMBER_STAGE_COMPLETED_FAILURE_ONLY_NOT_NORMAL')
     return result
    except BaseException as error:
     if not self.uncertain_member_publication()and str(error)in('STORAGE_PROFILE_NORMAL_ALLOCATED_EXHAUSTED','DRAIN_FAILURE_NO_NORMAL_IO','DRAIN_NORMAL_TERMINAL_FAILURE_MARKER','MEMBER_STAGE_NORMAL_LOGICAL_CAP')and self.metadata_phase()=='FAILURE_DRAIN':
      try:self.failure_reserved_write(stage,raw)
      except BaseException as secondary:error.add_note('MEMBER_STAGE_FAILURE_FINISH_SECONDARY:'+str(secondary))
     raise
    finally:self.local.member_stage=previous
  except BaseException as error:
   primary=error;self.begin_failure_drain(error);raise
  finally:
   if self.metadata_phase()!='FAILURE_DRAIN':
    with self._locked():
     state=self._state();active=state.get('memberStageActive')
     if active!={'lease':stage.lease,'member':name,'PID':stage.parent,'thread':stage.thread_id}:raise ValueError('MEMBER_STAGE_FINALIZATION_BINDING')
     self.local.stage_finalize=stage.lease
     try:self.release_lease(stage.lease)
     finally:self.local.stage_finalize=None
     state=self._state();state['memberStageActive']=None;self._save(state)
     cap=self._failure_producers.get(id(stage))
     if cap is None or cap['producer']()is not stage or cap['lease']!=stage.lease:raise ValueError('MEMBER_STAGE_FINAL_CAPABILITY_BINDING')
     self._failure_producers.pop(id(stage))
 def seal_member(self,name):
  from .member_pack import APPEND_MEMBERS
  with self._locked():
   state=self._state()
   if not state.get('storageProfile'):return None
   self._check_member_writer(state)
   if name not in APPEND_MEMBERS or self._member_encoder is None:raise ValueError('MEMBER_SEAL_FINITE_EXISTING_STREAM')
   if state['phase']=='FAILURE_DRAIN':return self.member_reference(name)
   encoder=self._member_encoder;token,raw=encoder.prepare(name,b'',final=True)
   previous=getattr(self.local,'member_publication',None);previous_io=getattr(self.local,'member_publication_io_started',False);logical=self.evidence/'guardian'/name;self.local.member_publication=(logical,b'',token,raw);self.local.member_publication_io_started=False
   try:
    self._write('guardian',self.evidence/'guardian/normal-evidence.pack',raw,append=True,closing=state['phase']=='NORMAL_DRAIN')
    ref=encoder.preview_reference(token);state=self._state();state['logicalMemberRefs'][name]=ref;self._save(state);encoder.commit(token);return ref
   except BaseException as primary:
    try:encoder.abandon_uncertain(token)
    except BaseException as secondary:primary.add_note('MEMBER_SEAL_UNCERTAIN_SECONDARY:'+type(secondary).__name__+':'+str(secondary))
    raise
   finally:self.local.member_publication=previous;self.local.member_publication_io_started=previous_io
 def _write(self,owner,path,raw,*,append=False,closing=False,_failure=False):
  with self._span('payload_write'):
   path=self._path(path,owner,closing)
   if type(raw)not in(bytes,bytearray,memoryview)or len(raw)>(CLOSURE if closing else OWNERS.get(owner,0)):raise ValueError('METADATA_INPUT_BUFFER_SOURCE_BOUND')
   raw=bytes(raw)
   if owner=='closure'and path.relative_to(self.evidence).as_posix()=='reports/product-writer-stage15.bin'and(append or len(raw)>4096):raise ValueError('SOURCE_PRODUCT_WRITER_STAGE15_EXACT4KiB')
   if owner=='closure'and path.relative_to(self.evidence).as_posix()=='reports/host-disk-attribution.bin'and(append or len(raw)>65536):raise ValueError('SOURCE_HOSTDISK_EXACT64KiB')
   if owner=='closure'and path.relative_to(self.evidence).as_posix()in('reports/hosthealth-ipc-client.bin','guardian/hosthealth-ipc-server.bin')and(append or len(raw)>49152):raise ValueError('SOURCE_HOSTHEALTH_IPC_EXACT48KiB')
   if owner=='closure'and path.relative_to(self.evidence).as_posix()in('reports/owner-terminal.json','reports/owner-error.txt','reports/ui-failure-final.json')and(append or len(raw)>(4096 if path.name=='owner-terminal.json'else 16384 if path.name=='owner-error.txt'else 32768)):raise ValueError('SOURCE_OWNER_TERMINAL_OR_TRACE_EXACT_BOUND')
   with self._locked():
    state=self._state();self._ready(state,closing);self._path(path,owner,closing)
    if path==self.evidence/'guardian/normal-evidence.pack'and state.get('storageProfile'):
     self._check_member_writer(state)
     if owner!='guardian'or getattr(self.local,'member_publication',None)is None:raise ValueError('MEMBER_PHYSICAL_PUBLICATION_ONLY')
    self._failure_reserved_validate(state,owner,path,raw)
    self._normal_payload(state,path,raw)
    if _failure:
     if state['failureRecords']>=56:raise ValueError('CLOSURE_FAILURE_RECORD56_BOUND')
     state['failureRecords']+=1;path=self.root/('failure-%06d.json'%state['writes'])
    if owner not in state['remaining']and not closing:raise ValueError('METADATA_UNKNOWN_OWNER')
    if owner=='campaign'and state.get('storageProfile'):
     name=path.relative_to(self.evidence).as_posix()
     if name not in('campaign-clock.json','campaign-attempt-01.json','campaign-attempt-01-case-01.json','campaign-attempt-01-case-02.json'):raise ValueError('CAMPAIGN_SOURCE_FLAT_PRODUCER_CATALOGUE')
     if append or len(raw)>(4096 if name=='campaign-clock.json' else 8192):raise ValueError('CAMPAIGN_SOURCE_RECORD_PHYSICAL_PROFILE')
    if path.exists()and not append:raise FileExistsError('METADATA_NO_OVERWRITE:'+str(path))
    charge=_bound(path,len(raw),append)
    if self.free()-charge<10*2**30+256*MIB:raise ValueError('METADATA_PER_WRITE_DISK_FLOOR')
    source_stream=path.relative_to(self.evidence).as_posix()
    if owner=='external_task'and source_stream in('reports/runtime-event-details.jsonl','reports/ui-workload.jsonl'):
     if not append or len(raw)>32768:raise ValueError('SOURCE_EVENT_STREAM_APPEND32KiB')
     value=json.loads(raw)
     if encoded(value)!=raw:raise ValueError('SOURCE_EVENT_STREAM_CANONICAL_ORIGINAL')
     key='runtimeEventDetailCount'if source_stream=='reports/runtime-event-details.jsonl'else'uiWorkloadCount'
     expected=state.get(key,0)+1
     if type(value.get('sequence'))is not int or value['sequence']!=expected or expected>128:raise ValueError('SOURCE_EVENT_STREAM_SEQUENCE128')
     state[key]=expected
    if owner=='external_task'and source_stream=='reports/runtime-event-details.jsonl':
     used=state.get('runtimeEventDetailAllocatedBytes',0)
     if type(used)is not int or used<0 or used+charge>64*1024:raise ValueError('RUNTIME_EVENT_DETAILS_TASK64KiB_ALLOCATED')
     logical=state.get('runtimeEventDetailLogicalBytes',0)
     if type(logical)is not int or logical<0 or logical+len(raw)>64*1024:raise ValueError('RUNTIME_EVENT_DETAILS_TASK64KiB_LOGICAL')
     state['runtimeEventDetailAllocatedBytes']=used+charge
     state['runtimeEventDetailLogicalBytes']=logical+len(raw)
    subclass=_product_dto_domain(path,self.evidence,owner)or _product_lifecycle_domain(path,self.evidence,owner)
    if subclass is not None:
     key,limit=subclass;used=state.setdefault('productDTOAllocatedBytes'if owner=='dto'else'productLifecycleAllocatedBytes',{});current=used.get(key,0)
     if type(current)is not int or current<0 or current+charge>limit:raise ValueError('PRODUCT_TASK_SUBALLOCATION:'+owner+':'+key)
     # Before-write credit, including allocation rounding; unknown writes never
     # refund this task-wide balance and another case cannot reset it.
     used[key]=current+charge
    with self._span('quota_charge'):self._spend(state,owner,charge,closing,path)
    state['writes']+=1
    if getattr(self.local,'member_publication',None)is not None:self.local.member_publication_io_started=True
    self._save(state)
    try:
     namespace_changes=set();relative=path.relative_to(self.evidence).as_posix();product_path=re.fullmatch(r'sessions/[A-Za-z0-9_-]{1,64}/product/(?:journal|state|media|reports)/[A-Za-z0-9_.-]{1,96}',relative)is not None or relative=='reports/product-clock-proofs.jsonl'
     with self._parent(path,create=True,namespace_changes=namespace_changes)as(parent,fds):
      flags=os.O_WRONLY|getattr(os,'O_NOFOLLOW',0)
      if append:
       try:fd=os.open(path.name,flags|os.O_CREAT|os.O_EXCL,0o600,dir_fd=parent);namespace_changes.add(parent)
       except FileExistsError:fd=os.open(path.name,flags,0o600,dir_fd=parent)
      else:fd=os.open(path.name,flags|os.O_CREAT|os.O_EXCL,0o600,dir_fd=parent);namespace_changes.add(parent)
      try:
       st=os.fstat(fd)
       if not stat.S_ISREG(st.st_mode)or st.st_nlink!=1:raise ValueError('METADATA_PAYLOAD_REGULAR_SINGLE_LINK')
       old_end=st.st_size;offset=old_end if append else 0;new_end=offset+len(raw)
       # APFS sequential-append preallocation may run about1MiB ahead. Extend
       # sparse EOF FIRST and write at a position strictly within that EOF.
       # This controls allocation before write; it is not an observed-size refund.
       os.lseek(fd,offset,os.SEEK_SET)
       try:
        with self._span('payload_data_write'):
         os.ftruncate(fd,new_end);view=memoryview(raw)
         while view:
          n=os.write(fd,view)
          if type(n)is not int or not 0<n<=len(view):raise OSError('METADATA_PARTIAL_WRITE')
          view=view[n:]
        if os.lseek(fd,0,os.SEEK_CUR)!=new_end:raise OSError('METADATA_WRITE_POSITION')
        with self._span('payload_fsync'),self._span('payload_file_fsync'):os.fsync(fd)
       except BaseException as primary:
        try:os.ftruncate(fd,max(old_end,min(new_end,os.lseek(fd,0,os.SEEK_CUR))))
        except BaseException as shrink:primary.add_note('UNCERTAIN_PADDING_PREFIX:'+str(shrink))
        raise
      finally:close_fd(fd)
      # File content and immediate parent always sync. Only unchanged higher
      # product ancestors are omitted; every successful mkdir parent is kept.
      for directory in reversed(fds):
       if not product_path or directory==parent or directory in namespace_changes:
        with self._span('payload_fsync'),self._span('payload_dir_fsync'):os.fsync(directory)
    except BaseException as e:
     self._failure_state(state,e)
     try:self._save(state)
     except BaseException:pass
     raise
    result={'bytes':len(raw),'chargedBytes':charge,'writeSequence':state['writes'],'sha256':hashlib.sha256(raw).hexdigest()}
    if owner=='external_task'and path.relative_to(self.evidence).as_posix()in('reports/runtime-event-details.jsonl','reports/ui-workload.jsonl'):result['offset']=offset
    return result

 def append_json(self,owner,path,value,*,maximum,closing=False):
  raw=encoded(value)
  if len(raw)>maximum:raise ValueError('METADATA_JSON_SOURCE_BOUND:'+owner)
  return self.write(owner,path,raw,append=True,closing=closing)
 def failure(self,error,*,detail=None):
  self.begin_failure_drain(error)
  row={'format':'aeris-metadata-failure','version':3,'failure':type(error).__name__+':'+str(error)[:1024],'detail':detail,'failureNotes':[str(n)[:256]for n in getattr(error,'__notes__',())[-8:]],'flightAcceptance':False,'hostNs':time.monotonic_ns()};raw=encoded(row)
  if len(raw)>4096:raw=encoded({**row,'detail':'DETAIL_EXCEEDS_CLOSURE_BOUND'})
  if len(raw)>4096:raise ValueError('METADATA_FAILURE_RECORD_SOURCE4KiB_INCOMPLETE')
  return self.write('closure',self.root/'failure.json',raw,closing=True,_failure=True)
 def snapshot(self):
  with self._locked():return self._state()
 def observe_inventory(self,actual):
  with self._locked():
   state=self._state();self._ready(state)
   observed=actual.get('metadataAccountingUpperBoundAtScan',state['usedUpperBound']+LEDGER)
   if type(observed)is not int or actual['metadataBytes']>observed or actual['metadataBytes']>state['usedUpperBound']+LEDGER:raise ValueError('UNACCOUNTED_OUT_OF_DOMAIN_METADATA_WRITER')
  return actual
 def check(self):
  from .inventory import Inventory
  started=time.monotonic_ns()
  with self._locked(started+2_000_000_000)as token:
   state=self._state();self._ready(state)
   if self.inventory is not None:
    actual=self._scan_inventory(self.inventory,started,token)['metadataBytes']if type(self.inventory)is Inventory else self.inventory()['metadataBytes']
    if actual>state['usedUpperBound']+LEDGER:raise ValueError('UNACCOUNTED_OUT_OF_DOMAIN_METADATA_WRITER')
   if self.inventory is not None:self._deadline(started+2_000_000_000)
   return state
 def poison(self,error):
  with self._locked():
   state=self._state();self._failure_state(state,error)
   try:self._save(state)
   except BaseException:error.add_note('METADATA_POISON_LEDGER_UNDURABLE')
 def write_fd(self,owner,path,fd,raw,operation,*,closing=False):
  path=self._path(path,owner,closing);raw=bytes(raw)
  with self._locked():
   state=self._state();self._ready(state,closing);self._path(path,owner,closing);actual=os.fstat(fd);named=path.lstat()
   if not stat.S_ISREG(actual.st_mode)or actual.st_nlink!=1 or(actual.st_dev,actual.st_ino)!=(named.st_dev,named.st_ino):raise ValueError('METADATA_FD_PATH_IDENTITY')
   old=actual.st_size;position=os.lseek(fd,0,os.SEEK_CUR);new=max(old,position+len(raw));key=str(path.relative_to(self.evidence));registered=state['fileHighWater'].get(key)
   if registered is None or registered['owner']!=owner:raise ValueError('METADATA_FD_NOT_REGISTERED_BY_EXCLUSIVE_OPEN')
   high=((new+4095)//4096)*4096;charge=max(0,high-registered['bytes']);registered['bytes']=max(high,registered['bytes'])
   allowance=(min(state['normalReserve'].get(self._normal_close_billing(state,owner,path),-1),state['normalLogicalRemaining'].get(owner,-1))if state['phase']=='NORMAL_DRAIN'else state['closureRemaining'])if closing else state['remaining'].get(owner,-1)
   if charge>allowance or self.free()-charge<10*2**30+256*MIB:raise ValueError('METADATA_EXTERNAL_FD_PREWRITE_REFUSAL')
   self._spend(state,owner,charge,closing,path);state['writes']+=1;self._save(state)
   try:
    if fcntl.fcntl(fd,fcntl.F_GETFL)&os.O_APPEND:raise ValueError('BUDGET_FD_APPEND_FLAG_NOT_ALLOCATION_CONTROLLED')
    os.ftruncate(fd,new);os.lseek(fd,position,os.SEEK_SET);n=operation()
    if type(n)is not int or not 0<n<=len(raw)or os.lseek(fd,0,os.SEEK_CUR)!=position+n:raise OSError('BUDGET_FD_SHORT_OR_INVALID_WRITE')
    # Short writes expose only their actual written prefix until the journal's
    # existing write loop supplies the rest. Never leave accepted artificial0s.
    if n<len(raw):os.ftruncate(fd,max(old,position+n))
    return n
   except BaseException as e:
    try:os.ftruncate(fd,max(old,min(new,os.lseek(fd,0,os.SEEK_CUR))))
    except BaseException as shrink:e.add_note('UNCERTAIN_PADDING_PREFIX:'+str(shrink))
    self._failure_state(state,e)
    try:self._save(state)
    except BaseException:pass
    raise
 def reserve_export(self,target,maximum_bytes):
  target=Path(target).absolute()
  if '..'in target.parts or not target.is_relative_to(self.evidence)or target.name not in('native-closed.tar','native-restart-metadata.tar','native-original-before-quarantine.tar','product-full-raw.tar.gz','native-journal17-after-migration.tar','native-journal17-after-first-close.tar')or any(p.is_symlink()for p in[target,*target.parents])or type(maximum_bytes)is not int or not 0<maximum_bytes<=168*MIB:raise ValueError('ORIGINAL_EXPORT_DOMAIN')
  relative=target.relative_to(self.evidence).parts
  if len(relative)!=3 or relative[0]!='sessions':raise ValueError('ORIGINAL_REGISTERED_SESSION_EXPORT_DOMAIN')
  registered=False
  from .raw_retention import case_receipts,validate_case_receipt
  for receipt in case_receipts(self.evidence,(self.evidence/'attempts').glob('attempt-*-cases/case-*.json')):
   if receipt.is_symlink()or not receipt.is_file()or not 0<receipt.stat().st_size<=32768:raise ValueError('EXPORT_CASE_RECEIPT_BOUND')
   value=json.loads(receipt.read_bytes());validate_case_receipt(self.evidence,receipt,value)
   if value.get('context',{}).get('run')==relative[1]:registered=True
  if not registered:raise ValueError('EXPORT_CASE_NOT_REGISTERED_IN_ORIGINAL_INVENTORY')
  with self._locked():
   state=self._state();self._ready(state);exports=state.setdefault('exports',{});key=str(target.relative_to(self.evidence))
   if key in exports or sum(v['reservedBytes']for v in exports.values())+state.get('campaignPriorExportBytes',0)+maximum_bytes>192*MIB:raise ValueError('EXPORT192MiB_AGGREGATE_RESERVATION')
   exports[key]={'reservedBytes':maximum_bytes,'closed':False};self._save(state);return exports[key]
 def finish_export(self,target):
  target=Path(target).absolute();key=str(target.relative_to(self.evidence))
  with self._locked():
   state=self._state();self._ready(state,True);row=state['exports'][key];actual=target.stat().st_size
   if actual>row['reservedBytes']:raise ValueError('EXPORT_ORIGINAL_CAP_VIOLATION')
   h=hashlib.sha256()
   with target.open('rb')as f:
    for block in iter(lambda:f.read(65536),b''):h.update(block)
   row.update(reservedBytes=actual,closed=True,sha256=h.hexdigest());self._save(state);return row

class BoundedCapture:
 """Parent-owned pipe pump. Output is checked before write, never direct FD.

 On overflow the known prefix is durable and capture is incomplete. This owner
 does not terminate an AP or imply ground; its caller retains ownership.
 """
 def __init__(self,budget,owner,path,maximum_bytes,*,closing=False):
  self.budget=budget;self.owner=owner;self.path=Path(path);self.maximum=maximum_bytes;self.closing=closing;self.bytes=0;self.failure=None;self.complete=False;self.budget.write(owner,self.path,b'',append=True,closing=closing)
 def feed(self,raw):
  raw=bytes(raw);room=self.maximum-self.bytes
  if len(raw)>room:
   prefix=raw[:max(0,room)]
   self.failure='CAPTURE_OVERFLOW_FAILED_PREFIX';primary=ValueError(self.failure)
   try:
    if prefix:self.budget.write(self.owner,self.path,prefix,append=True,closing=self.closing);self.bytes+=len(prefix)
   except BaseException as storage:primary.add_note('PREFIX_STORAGE_SECONDARY:'+str(storage));raise primary from storage
   raise primary
  try:self.budget.write(self.owner,self.path,raw,append=True,closing=self.closing);self.bytes+=len(raw)
  except BaseException as error:self.failure=type(error).__name__+':'+str(error);raise
 def finish(self,eof=True):
  self.complete=eof and self.failure is None
  if self.complete and self.owner=='guardian'and self.path==self.budget.evidence/'guardian/console.txt'and self.budget.snapshot().get('storageProfile'):
   ref=self.budget.seal_member('console.txt')
   return {'path':str(self.path.parent/'normal-evidence.pack'),'logicalPath':str(self.path),'logicalReference':ref,'storageLayout':'LOGICAL_MEMBER_PACK_V2','bytes':self.bytes,'captureComplete':True,'failure':None}
  return {'path':str(self.path),'bytes':self.bytes,'captureComplete':self.complete,'failure':self.failure}

def capture_command(budget,owner,argv,*,deadline_ns,stdout_limit=131072,stderr_limit=16384,now=time.monotonic_ns,spawn=subprocess.Popen,trace=None,check_live=None):
 """Bounded in-memory command capture; caller persists prefix/receipt explicitly."""
 if type(stdout_limit)is not int or not 0<=stdout_limit<=131072 or type(stderr_limit)is not int or not 0<=stderr_limit<=16384:raise ValueError('CAPTURE_SOURCE_LIMIT')
 if budget is not None:budget.ensure(owner,((stdout_limit+stderr_limit+8191)//4096)*4096)
 sel=selectors.DefaultSelector()
 try:
  if check_live is not None:check_live()
  with trace_span(trace,'popen'):p=spawn(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 except BaseException:
  finish_cleanup([('unspawned-selector-close',sel.close)]);raise
 out={'stdout':bytearray(),'stderr':bytearray()};failure=None;eof=set();first=set()
 try:
  for name,stream in[('stdout',p.stdout),('stderr',p.stderr)]:os.set_blocking(stream.fileno(),False);sel.register(stream,selectors.EVENT_READ,name)
  while sel.get_map():
   if check_live is not None:check_live()
   if now()>=deadline_ns:raise TimeoutError('BOUNDED_COMMAND_DEADLINE')
   for key,_ in sel.select(min(.05,max(0,(deadline_ns-now())/1e9))):
    name=key.data;limit=stdout_limit if name=='stdout'else stderr_limit;raw=os.read(key.fileobj.fileno(),min(65536,limit+1-len(out[name])))
    if not raw:
     trace.point('eof_'+name)if trace is not None else None;sel.unregister(key.fileobj);eof.add(name);continue
    if name not in first:
     trace.point('first_'+name)if trace is not None else None;first.add(name)
    out[name].extend(raw)
    if len(out[name])>limit:raise ValueError('BOUNDED_COMMAND_OVERFLOW_FAILED_PREFIX:'+name)
  if check_live is not None:check_live()
  with trace_span(trace,'wait'):
   if check_live is None:code=p.wait(timeout=max(.001,(deadline_ns-now())/1e9))
   else:
    while p.poll()is None:
     check_live();remaining=deadline_ns-now()
     if remaining<=0:raise TimeoutError('BOUNDED_COMMAND_DEADLINE')
     try:p.wait(timeout=min(.05,max(.001,remaining/1e9)))
     except subprocess.TimeoutExpired:pass
    code=p.returncode
  if check_live is not None:check_live()
  if now()>=deadline_ns:raise TimeoutError('BOUNDED_COMMAND_FINAL_DEADLINE_AFTER_EOF')
  if code:raise RuntimeError('BOUNDED_COMMAND_EXIT:'+str(code))
 except BaseException as e:failure=e
 finally:
  def stop_owned():
   if p.poll()is None:p.terminate()
   try:p.wait(timeout=2)
   except subprocess.TimeoutExpired:p.kill();p.wait(timeout=2)
  def drain_ready_prefix():
   # A late Popen/EOF may leave already-available bytes in a pipe. Read only a
   # bounded nonblocking prefix; a failed command never becomes complete here.
   for name,stream in[('stdout',p.stdout),('stderr',p.stderr)]:
    if name in eof:continue
    os.set_blocking(stream.fileno(),False);limit=stdout_limit if name=='stdout'else stderr_limit
    while len(out[name])<=limit:
     try:raw=os.read(stream.fileno(),min(65536,limit+1-len(out[name])))
     except BlockingIOError:break
     if not raw:
      trace.point('eof_'+name)if trace is not None else None;eof.add(name);break
     out[name].extend(raw)
     if name not in first:
      trace.point('first_'+name)if trace is not None else None;first.add(name)
  prior=failure
  with trace_span(trace,'cleanup'):failure=cleanup(failure,[('command-stop-wait',stop_owned),('failed-ready-prefix-drain',drain_ready_prefix),('selector-close',sel.close),('stdout-close',p.stdout.close),('stderr-close',p.stderr.close)])
  if now()>=deadline_ns:
   late=TimeoutError('BOUNDED_COMMAND_FINAL_DEADLINE_AFTER_CLEANUP')
   if failure is None:failure=late
   else:failure.add_note(str(late))
  if failure is not prior or len(getattr(failure,'__notes__',())):
   if budget is not None:
    try:budget.failure(failure,detail={'operation':'capture_command.cleanup','captureComplete':False})
    except BaseException as storage:failure.add_note('CAPTURE_CLEANUP_DIAGNOSTIC_UNDURABLE:'+type(storage).__name__+':'+str(storage)[:256])
 if failure is not None and budget is not None:
  try:budget.begin_failure_drain(failure)
  except BaseException as storage:failure.add_note('CAPTURE_FAILURE_REVOCATION_UNDURABLE:'+type(storage).__name__+':'+str(storage)[:192])
 if trace is not None and trace.failure is not None:
  if failure is None:failure=trace.failure
  else:failure.add_note('CAPTURE_TRACE_SECONDARY:'+str(trace.failure)[:256])
 if failure is not None and budget is not None:
  try:budget.begin_failure_drain(failure)
  except BaseException as storage:failure.add_note('CAPTURE_FINAL_REVOCATION_UNDURABLE:'+type(storage).__name__+':'+str(storage)[:192])
 return {'stdout':bytes(out['stdout']),'stderr':bytes(out['stderr']),'exit':p.returncode,'pid':p.pid,'captureComplete':failure is None and len(eof)==2,'failure':failure}
