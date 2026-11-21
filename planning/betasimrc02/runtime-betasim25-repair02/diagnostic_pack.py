"""Versioned whole-campaign control, exact source factoring and fixed cursor cells."""
from pathlib import Path
import hashlib,json,os,re,stat,struct,zlib
from . import lifecycle as L,typed_diagnostic as TD,factored_control as F
HEADER=struct.Struct('<4sBBBBQIII32sB3x')
CELL=struct.Struct('<4sBBHQ6I4Q32s32s32s')
CELL_BYTES=256
LOG_START=1024
MAX_PACK=224*1024
CONTROL_BYTES=16384
HISTORY_DELTA=128
ADMIN_BOUNDS={r:2048 for r in F.ROLES}
PHASES={'IDLE':0,'ACTIVE':1,'CLOSED':2,'FAILED':3}

def need(ok,code):
 if not ok:raise ValueError('LIFECYCLE23_JOURNAL_'+code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(v):return F.canonical(v)
def history_clock_delta(*a,**k):return None

def typed_strings():
 fixed=[str(L.EVIDENCE/'control.pack10'),str(L.EVIDENCE/'raw-arena.bin'),str(L.TERMINAL)]
 fixed.extend(str(L.ROOT/'evidence/betarc01/reports'/('betasim25-repair02-'+role+'-'+suffix+'.json'))for role in F.ROLES for suffix in('host01','authorization01'))
 return TD.selected_dictionary(fixed+list(F.ROLES))

def _cell_pack(s,context_sha,previous):
 role=F.ROLES.index(s['role']);pending=0 if s['pending']is None else 1+('stdout','stderr').index(s['pending'])
 raw=CELL.pack(b'CS23',1,PHASES[s['phase']],role|(pending<<8),s['generation'],s['logEnd'],s['stdout'],s['stderr'],s['start_stdout'],s['start_stderr'],s['pendingMaximum'],s['device'],s['inode'],s['writerPID'],s['childPID'],bytes.fromhex(context_sha),bytes.fromhex(previous),bytes.fromhex(s['logSHA256']))
 need(len(raw)<=224,'CELL_SCHEMA');raw+=b'\0'*(224-len(raw));return raw+hashlib.sha256(raw).digest()

def _cell_read(raw,context_sha):
 need(len(raw)==256 and sha(raw[:224])==raw[224:].hex(),'CURSOR_TORN_OR_SHA')
 values=CELL.unpack_from(raw);magic,version,phase,rolebits,generation,*rest=values
 need(magic==b'CS23'and version==1 and phase in PHASES.values()and not any(raw[CELL.size:224]),'CURSOR_VERSION_OR_RESERVED')
 role=rolebits&255;pending=rolebits>>8;need(role<len(F.ROLES)and pending in(0,1,2),'CURSOR_ROLE')
 end,out,err,startout,starterr,maximum,device,inode,pid,child,ctx,previous,logsha=rest
 need(ctx.hex()==context_sha and LOG_START<=end<=CONTROL_BYTES and out+err<=F.RAW_BYTES and startout<=out and starterr<=err and 0<=maximum<=8192,'CURSOR_BOUNDS')
 need((pending==0)==(maximum==0),'CURSOR_PENDING_JOIN')
 return {'phase':next(k for k,v in PHASES.items()if v==phase),'role':F.ROLES[role],'generation':generation,'logEnd':end,'stdout':out,'stderr':err,'start_stdout':startout,'start_stderr':starterr,'pending':None if pending==0 else('stdout','stderr')[pending-1],'pendingMaximum':maximum,'device':device,'inode':inode,'writerPID':pid,'childPID':child,'contextSHA256':ctx.hex(),'previousCellSHA256':previous.hex(),'logSHA256':logsha.hex()}

def _state(block,ctx):
 rows=[]
 for index in range(2):
  raw=block[512+index*256:768+index*256]
  if not any(raw):continue
  rows.append((_cell_read(raw,sha(canonical(ctx))),raw))
 need(rows,'DURABLE_CURSOR_REQUIRED');rows.sort(key=lambda pair:pair[0]['generation'])
 if len(rows)==2:need(rows[1][0]['generation']==rows[0][0]['generation']+1 and rows[1][0]['previousCellSHA256']==sha(rows[0][1]),'CURSOR_PREVIOUS_GENERATION_JOIN')
 current,raw=rows[-1];return current,raw

def _frame(kind,n,raw,ctx,intent,role,failure):
 if kind=='intent':body=F.encode_intent(raw,ctx,L.ROOT);codec=4
 elif not failure:body=F.encode_normal(raw,ctx,intent,L.EVIDENCE/'raw-arena.bin');codec=5
 else:
  need(type(raw)is bytes and len(raw)<=4096 and canonical(json.loads(raw))==raw,'UNCHANGED_SELECTED_FAILURE_CANONICAL4K');body=raw;codec=0
 need(len(raw)<=8192,'ORIGINAL_RESULT_LOGICAL8K')
 return HEADER.pack(b'CP23',1,1 if kind=='intent'else 3,codec,int(failure),n,len(raw),len(body),zlib.crc32(body),hashlib.sha256(raw).digest(),F.ROLES.index(role))+body

def decode(raw,*,expected_context=None,allow_active=True):
 need(type(raw)is bytes and len(raw)==CONTROL_BYTES,'CONTROL_FIXED_SPARSE_SIZE')
 ctx=F.context_read(raw[:512],typed_strings());need(expected_context is None or ctx==expected_context,'EXACT_CONTEXT')
 cursor,cell=_state(raw,ctx);end=cursor['logEnd'];need(sha(raw[LOG_START:end])==cursor['logSHA256']and not any(raw[end:]),'IMMUTABLE_LOG_OR_UNCOMMITTED_TAIL')
 rows=[{'kind':'context','raw':canonical(ctx),'role':None,'sequence':0,'offset':0,'encodedBytes':512,'failure':False}];at=LOG_START;active=None;done=[];counts={'stdout':0,'stderr':0};intent=None
 while at<end:
  start=at;need(end-at>=64,'TORN_FRAME');header=raw[at:at+64];need(not any(header[61:64]),'FRAME_RESERVED')
  magic,version,kind,codec,flags,seq,size,length,crc,digest,index=HEADER.unpack(header);at+=64
  need(magic==b'CP23'and version==1 and kind in(1,3)and flags in(0,1)and seq==len(rows)and index<len(F.ROLES)and length<=end-at and size<=8192,'FRAME_SCHEMA')
  role=F.ROLES[index];body=raw[at:at+length];at+=length;need(zlib.crc32(body)==crc,'FRAME_CRC')
  if kind==1:
   need(codec==4 and flags==0 and active is None and len(done)<len(F.ROLES) and role==F.ROLES[len(done)],'ONE_ORDERED_INTENT_NO_RETRY')
   logical=F.decode_intent(body,ctx,L.ROOT);intent=json.loads(logical);need(intent['role']==role and intent['rawStart']==counts,'INTENT_CURRENT_RAW_PREFIX');active=role
  else:
   need(active==role and intent is not None,'RESULT_CURRENT_ROLE')
   if codec==5:need(not flags,'NORMAL_CODEC_FLAGS');logical=F.decode_normal(body,ctx,intent,L.EVIDENCE/'raw-arena.bin')
   else:need(codec==0 and flags==1 and len(body)<=4096,'FAILURE_RAW_CODEC');logical=body;need(canonical(json.loads(logical))==logical,'FAILURE_CANONICAL')
   value=json.loads(logical);need(value['candidate']==ctx['candidateSHA256']and value['role']==role,'RESULT_CANDIDATE_ROLE')
   for stream in('stdout','stderr'):
    ref=value['raw'][stream];need(ref['offset']==counts[stream]and type(ref['bytes'])is int and 0<=ref['bytes']<=F.RAW_BYTES,'ROLE_RAW_CONTIGUITY');counts[stream]+=ref['bytes']
   need(sum(counts.values())<=F.RAW_BYTES,'GLOBAL_AND_ROLE_RAW128K')
   if flags:need(at==end,'FAILED_ROLE_NO_NEXT');active=None
   else:done.append(role);active=None
  need(len(logical)==size and hashlib.sha256(logical).digest()==digest,'INDEPENDENT_LOGICAL_ORIGINAL_SHA')
  rows.append({'kind':'intent'if kind==1 else'result','raw':logical,'role':role,'sequence':seq,'offset':start,'encodedBytes':at-start,'failure':bool(flags)})
 need(cursor['stdout']>=counts['stdout']and cursor['stderr']>=counts['stderr'],'COMMITTED_RAW_CANNOT_REGRESS')
 if cursor['phase']=='CLOSED':need(active is None and done and cursor['role']==done[-1]and cursor['pending']is None and counts=={'stdout':cursor['stdout'],'stderr':cursor['stderr']},'NORMAL_CLOSED_EXACT_CURSOR')
 if cursor['phase']=='ACTIVE':need(active==cursor['role'],'ACTIVE_EXACT_INTENT')
 if cursor['phase']=='FAILED':need(rows[-1]['failure']or cursor['pending']is not None,'FAILED_DISPOSITION')
 if not allow_active:need(cursor['phase']=='CLOSED'and cursor['pending']is None,'ACTIVE_OR_FAILED_RESTART_STOP')
 return {'context':ctx,'rows':rows,'cursor':cursor,'cursorWire':cell,'completed':done,'active':active,'physicalBytes':len(raw),'physicalSHA256':sha(raw)}

def peek_context(path):
 with Path(path).open('rb')as f:raw=f.read(512)
 return F.context_read(raw,typed_strings())

class Journal:
 def __init__(self,path,context,*,publish=None):
  need(Path(path)==L.EVIDENCE/'control.pack10'and(publish is None or publish is L.write_new),'FIXED_SOURCE_CONTROL_WRITER');self.path=Path(path);self.context=F.validate_context(context);self.poisoned=False
  self.original=b'';self._cell=b''
  self.state={'rows':[],'completed':[],'active':None};self.cursor={'phase':'IDLE','role':F.ROLES[0],'generation':0,'logEnd':LOG_START,'stdout':0,'stderr':0,'start_stdout':0,'start_stderr':0,'pending':None,'pendingMaximum':0,'device':0,'inode':0,'writerPID':os.getpid(),'childPID':0,'logSHA256':sha(b'')}
  if self.path.exists():
   need(not any(p.is_symlink()for p in[self.path,*self.path.parents])and self.path.stat().st_nlink==1,'CONTROL_ORIGINAL_NO_ALIAS')
   self.original=self.path.read_bytes();self.state=decode(self.original,expected_context=context);self.cursor=dict(self.state['cursor']);self._cell=self.state['cursorWire']
 def _write(self,offset,body,create=False):
  need(not self.poisoned and str(self.path)not in L._POISONED,'POISONED_NO_RETRY')
  with L.locked():
   fd=None
   try:
    if create:need(not self.path.exists(),'CONTROL_EXCLUSIVE_GENESIS')
    flags=os.O_RDWR|os.O_NOFOLLOW|(os.O_CREAT|os.O_EXCL if create else 0);fd=os.open(self.path,flags,0o600);before=os.fstat(fd)
    need(stat.S_ISREG(before.st_mode)and before.st_nlink==1 and before.st_size in(0,CONTROL_BYTES),'CONTROL_ORIGINAL')
    need(L.physical(L.ENVELOPE_ROOT)+max(0,CONTROL_BYTES-before.st_blocks*512)<=L.LIMIT,'CONTROL_WHOLE_ENVELOPE_RESERVATION')
    if create:os.ftruncate(fd,CONTROL_BYTES)
    need(0<=offset<=CONTROL_BYTES and offset+len(body)<=CONTROL_BYTES,'CONTROL_EXACT_RANGE')
    view=memoryview(body);at=offset
    while view:
     n=os.pwrite(fd,view,at);need(type(n)is int and 0<n<=len(view),'CONTROL_PARTIAL_PWRITE');at+=n;view=view[n:]
    os.fsync(fd);after=os.fstat(fd);need(after.st_size==CONTROL_BYTES and after.st_blocks*512<=CONTROL_BYTES and os.pread(fd,len(body),offset)==body and(after.st_dev,after.st_ino)==(self.path.stat().st_dev,self.path.stat().st_ino),'CONTROL_DURABLE_READBACK')
    directory=os.open(self.path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(directory)
    finally:os.close(directory)
   except BaseException:self.poisoned=True;L._POISONED.add(str(self.path));raise
   finally:
    if fd is not None:os.close(fd)
 def _store(self,new):
  need(new['writerPID']==os.getpid(),'SOURCE_PROCESS_CURSOR_WRITER')
  new={**new,'generation':self.cursor['generation']+1};wire=_cell_pack(new,sha(canonical(self.context)),sha(self._cell)if self._cell else'0'*64)
  self._write(512+((new['generation']-1)%2)*256,wire);self.cursor=new;self._cell=wire
 def _ensure(self):
  if self.path.exists():return
  self._write(0,F.context_wire(self.context,typed_strings()),create=True);self._store(self.cursor)
 def encoded_size(self,kind,raw,*,role,failure=False):
  intent=next((json.loads(r['raw'])for r in reversed(self.state['rows'])if r['kind']=='intent'and r['role']==role),None)
  return len(_frame(kind,max(1,len(self.state['rows'])),raw,self.context,intent,role,failure))
 def append(self,kind,raw,*,role,failure=False,encoded_limit=None):
  need(kind in('intent','result')and role in F.ROLES and not self.poisoned,'SOURCE_FRAME_REQUEST')
  with L.locked():
   self._ensure();rows=self.state['rows'];done=self.state.get('completed',[]);seq=max(1,len(rows))
   if not rows:seq=1
   if kind=='intent':need(self.cursor['phase']in('IDLE','CLOSED')and len(done)<len(F.ROLES) and role==F.ROLES[len(done)],'NEW_ORDERED_ROLE_ONLY')
   else:need(self.cursor['phase']=='ACTIVE'and self.cursor['role']==role and self.cursor['pending']is None,'RESULT_AFTER_COMMITTED_RAW')
   intent=next((json.loads(r['raw'])for r in reversed(rows)if r['kind']=='intent'and r['role']==role),None)
   frame=_frame(kind,seq,raw,self.context,intent,role,failure);need(encoded_limit is None or len(frame)<=encoded_limit,'ORIGINAL_NORMAL_MEMBER_BOUND')
   start=self.cursor['logEnd'];need(start+len(frame)<=CONTROL_BYTES,'FULL_21_CONTROL_BOUND')
   self._write(start,frame);new=dict(self.cursor);new.update(logEnd=start+len(frame),logSHA256=sha((self.path.read_bytes())[LOG_START:start+len(frame)]),writerPID=os.getpid(),childPID=0)
   if kind=='intent':new.update(phase='ACTIVE',role=role,start_stdout=new['stdout'],start_stderr=new['stderr'])
   else:new.update(phase='FAILED'if failure else'CLOSED')
   self._store(new);self.original=self.path.read_bytes();self.state=decode(self.original,expected_context=self.context)
   return {'format':'aeris-betasim25-immutable-control-range','version':1,'path':str(self.path),'offset':start,'bytes':len(frame),'sha256':sha(frame),'sequence':seq,'kind':kind,'role':role,'logicalBytes':len(raw),'logicalSHA256':sha(raw),'sourceContextSHA256':sha(canonical(self.context))}
 def bind_arena(self,device,inode):
  new=dict(self.cursor);need(new['device']==new['inode']==0,'ONE_ARENA_INODE_BINDING');new.update(device=device,inode=inode);self._store(new)
 def reserve_read(self,stream,maximum):
  new=dict(self.cursor);need(new['phase']=='ACTIVE'and new['pending']is None,'ONE_PENDING_READ');new.update(pending=stream,pendingMaximum=maximum);self._store(new)
 def commit_read(self,stream,count):
  new=dict(self.cursor);need(new['pending']==stream and 0<count<=new['pendingMaximum'],'EXACT_PENDING_READ_COMMIT');new[stream]+=count;new.update(pending=None,pendingMaximum=0);self._store(new)
 def cancel_read(self):
  new=dict(self.cursor);need(new['pending']is not None,'PENDING_EOF_READ');new.update(pending=None,pendingMaximum=0);self._store(new)
 def child_started(self,pid):
  new=dict(self.cursor);need(type(pid)is int and pid>0,'CHILD_PID');new['childPID']=pid;self._store(new)

def read_reference(ref,*,expected_path,expected_context):
 need(type(ref)is dict and ref.get('format')=='aeris-betasim25-immutable-control-range'and ref.get('version')==1 and ref.get('path')==str(expected_path)and ref.get('sourceContextSHA256')==sha(canonical(expected_context)),'VERSIONED_IMMUTABLE_REFERENCE')
 raw=Path(expected_path).read_bytes();state=decode(raw,expected_context=expected_context);row=next((r for r in state['rows']if r['sequence']==ref['sequence']),None)
 need(row is not None and row['offset']==ref['offset']and row['encodedBytes']==ref['bytes']and sha(raw[ref['offset']:ref['offset']+ref['bytes']])==ref['sha256']and len(row['raw'])==ref['logicalBytes']and sha(row['raw'])==ref['logicalSHA256'],'IMMUTABLE_FRAME_NOT_MUTABLE_PREFIX_SHA')
 return row['raw']

def _receipt_at_cut(allocated):
 from . import lifecycle as L
 from aeris_runtime import audit_receipt as R,receipt_codec
 from aeris_runtime.obligation_reader import read_original
 policy=R.boundary_contract();ref=policy.get('offlineReceiptRef')
 need(type(ref)is dict and set(ref)=={'path','bytes','sha256'}and type(ref['path'])is str and ref['path']=='evidence/betasim-g3-life/boundary14/offline-audit-receipt.json'and type(ref['bytes'])is int and 0<ref['bytes']<=4096 and type(ref['sha256'])is str and re.fullmatch('[a-f0-9]{64}',ref['sha256']),'RECEIPT_REUSED_FIXED_SOURCE_REF_NO_NEW_WRITER')
 fixed=L.ROOT/ref['path']
 need(L.physical(L.ENVELOPE_ROOT)==allocated,'RECEIPT_SAME_COLD_ALLOCATION_CUT')
 original=read_original(L.ROOT,ref['path'],maximum_logical=4096,maximum_physical=4096)
 need(original.physical>0 and len(original.raw)==ref['bytes']and original.sha256==ref['sha256'],'RECEIPT_ORIGINAL_SHA_AND_PHYSICAL')
 value=R.decode_receipt(original.raw);producer=policy.get('offlineProducerRef')
 need(type(producer)is dict and set(producer)=={'path','sha256'}and value.get('producerSHA256')==producer['sha256']and value.get('producerRole')=='OFFLINE_ONLY_NO_ACTORS','RECEIPT_CURRENT_PRODUCER_BINDING')
 need(value.get('decoderSHA256')==sha(Path(receipt_codec.__file__).read_bytes()),'RECEIPT_CURRENT_DECODER_BINDING')
 st=fixed.lstat();current=(st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_size,st.st_blocks,st.st_mtime_ns,st.st_ctime_ns)
 need(current==original.identity and any(q==fixed for q in L.ENVELOPE_ROOT.rglob('*'))and L.physical(L.ENVELOPE_ROOT)==allocated,'RECEIPT_IN_SAME_SCAN_STABLE_MEMBERSHIP')
 return {'futureBytes':0,'materializedBytes':original.physical,'publication':'REUSED_PUBLISHED_ORIGINAL_AS_OF_NOT_AUTHORITY','sameOriginalOnly':True,'sha256':original.sha256,'oldEvidenceCreditBytes':0}

def _intent_original(intent,role,context):
 """Read-only original H13 publication joins; never grants execution authority."""
 from . import administrative as A,lifecycle as L
 from .entry_delta import controller_source
 from aeris_runtime.integrated_release import roles,PACKAGE_ROOT
 from aeris_runtime.obligation_reader import read_original
 need(type(intent)is dict and set(intent)=={'kind','version','role','candidate','argvSHA256','argvSourceRef','authorizationRef','adminSourceSHA256','maximumSeconds','captureBoundBytes','phaseEligibility','rawStart','startedHostNs'},'NORMAL_ORIGINAL_INTENT_SCHEMA')
 need(intent['kind']=='intent'and type(intent['version'])is int and intent['version']==1 and intent['role']==role and intent['candidate']==context['candidateSHA256']and intent['adminSourceSHA256']==sha(controller_source().read_bytes()),'NORMAL_INTENT_CONTEXT_SOURCE')
 need(type(intent['startedHostNs'])is int and 0<intent['startedHostNs']<2**64 and type(intent['captureBoundBytes'])is int and intent['captureBoundBytes']==131072,'NORMAL_INTENT_SOURCE_BOUNDS')
 originals=[]
 for kind,key,bound in(('host','argvSourceRef',8192),('authorization','authorizationRef',4096)):
  ref=intent[key];path=L.ROOT/'evidence/betarc01/reports'/('betasim25-repair02-'+role+'-'+kind+'01.json')
  need(type(ref)is dict and set(ref)=={'path','bytes','sha256'}and ref['path']==str(path)and type(ref['bytes'])is int and 0<ref['bytes']<=bound,'NORMAL_FIXED_AUTHORITY_REF')
  original=read_original(L.ROOT,str(path.relative_to(L.ROOT)),maximum_logical=bound,maximum_physical=bound)
  need(len(original.raw)==ref['bytes']and original.sha256==ref['sha256'],'NORMAL_ORIGINAL_AUTHORITY_SHA');originals.append(original)
 host,auth=map(lambda o:json.loads(o.raw),originals)
 from aeris_runtime.control_publications import validate_authorization
 validate_authorization(auth,candidate=context['candidateSHA256'],role=role,slot=roles()[role]['slot'],role_plan_sha=sha((PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()),host_ref=intent['argvSourceRef'])
 need(host.get('format')=='aeris-betasim25-root-host-qualification'and host.get('role')==role and host.get('candidateSHA256')==context['candidateSHA256']and host.get('slot')==roles()[role]['slot']and host.get('adminSourceSHA256')==intent['adminSourceSHA256'],'NORMAL_ORIGINAL_HOST_SOURCE')
 need(host.get('selectedModuleOriginVerified')is True and host.get('status')=='SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED'and host.get('automaticRetry')is False and host.get('authorityRestorable')is False and host.get('flightAcceptance')is False and all(host.get('admission',{}).get(k)is True for k in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')),'NORMAL_ORIGINAL_HOST_SOURCE_GATES')
 argv=A.original_dispatch_argv(intent);need(sha(canonical(argv))==intent['argvSHA256'],'NORMAL_ORIGINAL_DISPATCH_ARGV')
 for original in originals:
  repeated=read_original(L.ROOT,str(Path(original.path).relative_to(L.ROOT)),maximum_logical=8192,maximum_physical=8192)
  need(repeated==original,'NORMAL_AUTHORITY_CHANGED_DURING_CUT')


def verify_ranges(state):
 from .raw_arena import read_range
 cursor=state['cursor'];counts={'stdout':cursor['stdout'],'stderr':cursor['stderr']};path=L.EVIDENCE/'raw-arena.bin'
 for row in state['rows']:
  if row['kind']!='result':continue
  value=json.loads(row['raw'])
  for stream in('stdout','stderr'):
   read_range(value['raw'][stream],path=path,context=state['context'],counts=counts,arena_identity=(cursor['device'],cursor['inode']))
 return True

def future_cohort_names():
 names=L.COHORT_NAMES;current=L.EVIDENCE.name
 need(type(names)is tuple and len(names)==3 and len(set(names))==3 and current in names,'SOURCE_COHORT_CATALOGUE')
 index=names.index(current)
 for previous in names[:index]:
  need(previous+'-terminal.json' in L.RETAINED_HISTORY and any(n.startswith(previous+'/')for n in L.RETAINED_HISTORY),'PREVIOUS_COHORT_EXACT_RETAINED_ORIGINALS')
 for reserved in names[index+1:]:
  need(not(L.ENVELOPE_ROOT/reserved).exists()and not(L.ENVELOPE_ROOT/(reserved+'-terminal.json')).exists(),'RESERVED_COHORT_ALREADY_MATERIALIZED')
 return names[index+1:]

def administrative_cut(*,allocated):
 from . import administrative as A
 need(type(allocated)is int and 0<=allocated<=L.LIMIT,'TYPED_CURRENT')
 with L.envelope_locked():
  need(L.physical(L.ENVELOPE_ROOT)==allocated,'SAME_COLD_ALLOCATION_CUT')
  history=L.verify_retained_history();receipt=_receipt_at_cut(allocated);cohort=0;final=0;blockers=[];phase='UNPUBLISHED';done=[];cursor=None
  if L.EVIDENCE.exists():
   need(L.EVIDENCE.is_dir()and not L.EVIDENCE.is_symlink(),'COHORT_NO_ALIAS');members={p.name for p in L.EVIDENCE.iterdir()};need(members<= {'control.pack10','raw-arena.bin'},'SOURCE_MEMBER_SET')
   cohort=L.physical(L.EVIDENCE)
   if A.PACK.exists():
    before=A.PACK.stat();raw=A.PACK.read_bytes();state=decode(raw,expected_context=A.context());verify_ranges(state);cursor=state['cursor'];done=state['completed'];phase=cursor['phase']
    for row in state['rows']:
     if row['kind']=='intent':_intent_original(json.loads(row['raw']),row['role'],state['context'])
    if (L.EVIDENCE/'raw-arena.bin').exists():
     from .raw_arena import _open
     fd,arena_stat=_open(L.EVIDENCE/'raw-arena.bin',(cursor['device'],cursor['inode']));os.close(fd)
    after=A.PACK.stat();need((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns),'CONTROL_CHANGED_DURING_COLD_CUT')
    if phase=='ACTIVE':
     try:os.kill(cursor['writerPID'],0)
     except ProcessLookupError:blockers.append('ACTIVE_PRODUCER_LOST_NO_RESUME')
     if cursor['pending']is not None:blockers.append('PENDING_CAPTURE_OBSERVATION_UNCERTAIN_STOP')
    elif phase=='FAILED':blockers.append('FAILED_COHORT_NO_NEXT_ROLE')
    elif phase=='IDLE':blockers.append('CONTEXT_WITHOUT_DURABLE_INTENT_STOP')
   else:need(not members,'UNBOUND_ARENA_WITHOUT_INTENT');phase='GENESIS_PRE_INTENT'
  if L.TERMINAL.exists()or L.TERMINAL.is_symlink():
   need(L.TERMINAL.is_file()and not any(p.is_symlink()for p in[L.TERMINAL,*L.TERMINAL.parents])and L.TERMINAL.stat().st_nlink==1,'SOLE_TERMINAL_ORIGINAL')
   wire=L.TERMINAL.read_bytes();value=json.loads(TD.decode(wire,typed_strings()));TD.validate_record('terminal',value,typed_strings());need(value.get('candidateSHA256')==os.environ.get('AERIS_CANDIDATE_SHA256'),'TERMINAL_CANDIDATE')
   final=L.TERMINAL.stat().st_blocks*512;need(final<=4096,'TERMINAL_PHYSICAL4K');blockers.append('TERMINAL_DISPOSITION_STOP');phase='TERMINAL'
  need(cohort<=144*1024 and final<=4096 and L.physical(L.ENVELOPE_ROOT)==allocated,'SOURCE_SAME_CUT_GEOMETRY')
  complete=len(done)==len(F.ROLES) and not blockers
  remaining_control_raw=0 if complete else max(0,144*1024-cohort)
  future=remaining_control_raw+max(0,4096-final)+len(future_cohort_names())*148*1024
  return {'format':'aeris-betasim25-diagnostic-publication-cut','version':1,'phase':phase,'receipt':receipt,'cohortMaterializedBytes':cohort,'terminalMaterializedBytes':final,'cohortUnspentBytes':remaining_control_raw,'terminalUnspentBytes':max(0,4096-final),'actualBytes':allocated,'futureBytes':future,'projectedBytes':allocated+future,'capacityAdmitted':allocated+future<=L.LIMIT,'admitted':not blockers and allocated+future<=L.LIMIT,'blockers':blockers,'completedRoles':done,'cohortComplete':complete,'activeNotComplete':phase=='ACTIVE','sameLockedAllocationCut':True,'actorsAuthorized':False,'oldEvidenceCreditBytes':0,'failedOwnerRefundBytes':0}

def offline_receipt_future(*,allocated):return administrative_cut(allocated=allocated)['receipt']

def full_campaign_budget(*,allocated,cap,source_eligibility=None):
 need(type(cap)is int and cap==1608*1024 and type(allocated)is int and 0<=allocated<=cap,'EXACT_EXISTING_CAP')
 eligible=type(source_eligibility)is dict and source_eligibility.get('supported')is True and source_eligibility.get('wholeControlPhysicalBytes')==16384 and source_eligibility.get('globalAndRoleRaw128KiB')is True
 cut=None
 if eligible:
  try:cut=administrative_cut(allocated=allocated);future=cut['futureBytes'];blockers=cut['blockers']
  except (ValueError,OSError,KeyError,TypeError)as error:future=3*148*1024;blockers=['UNCERTAIN_ORIGINAL_FULL_HOLD_STOP:'+type(error).__name__]
 else:future=3*148*1024;blockers=['UNPROVED_WHOLE_SOURCE_PROFILE_STOP']
 return {'format':'aeris-betasim25-admin-whole-profile','version':1,'sourceBoundPhaseEligible':eligible,'phaseEligibility':source_eligibility,'diagnosticPublicationCut':cut,'blockers':blockers,'sourceControlBound':F.bounds(),'cohortRawHardBytes':131072,'perRoleRawHardBytes':131072,'oneFailureAdminHardBytes':160*1024,'resultHardBytes':8192,'selectedFailureCanonicalProfileBytes':4096,'terminalLogicalHardBytes':8192,'terminalPhysicalProfileBytes':4096,'currentAllocatedBytes':allocated,'futurePhysicalBoundBytes':future,'hardEnvelopeBytes':cap,'projectedBytes':allocated+future,'admitted':not blockers and allocated+future<=cap,'stopAtFirstFailure':True,'ratioAssumption':False,'actorsAuthorized':False}
