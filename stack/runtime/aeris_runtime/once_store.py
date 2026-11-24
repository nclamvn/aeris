"""Version3 original bytes once, compact bounded append receipt journals."""
from pathlib import Path
import hashlib,json,threading,os,secrets
from contextlib import contextmanager
from .metadata_budget import encoded

class CapturedOperation:
 """Same source operation's retained bytes, never a dispatch capability.

 The operation's original durable lease is kept through all original bytes,
 wire proof and receipt publication. On failure no reservation is released.
 This object cannot claim money, send commands, or revive an old lease.
 """
 def __init__(self,store,producer):
  from .android import AndroidDevice
  from .native import NativeBridge
  from .status_socket import StatusSocket
  from .io_broker import DeviceIOBroker
  device=producer if isinstance(producer,AndroidDevice)else getattr(producer,'device',None)
  valid=isinstance(producer,AndroidDevice)or type(producer)in(NativeBridge,StatusSocket,DeviceIOBroker)
  if not valid or device is None or device.budget is not store.budget or not(device.store is store or type(producer)is DeviceIOBroker and producer.original_store is store):raise ValueError('CAPTURE_EXACT_SOURCE_PRODUCER_STORE')
  self.budget=store.budget;self.store=store;self.producer=producer;self.parent=os.getpid();self.thread_id=threading.get_ident();self.lease=getattr(self.budget.local,'claim',None);self.path=store.root/'command-stream.raw';self.owner='commands';self.maximum=2**20;self.failure_reserved_io=None;self.active=True;self.completed=False;self.counter=0;self.pending=None;self.source_nonce=secrets.token_hex(16);self.observed=[];self.dto_counter_reserved=False;self.dto_counter_consumed=False
  if self.lease is None:raise ValueError('CAPTURE_ORIGINAL_OPERATION_REQUIRED_BEFORE_READ')
  with self.budget._locked():
   funding=self.budget._state()['inFlight'].get(self.lease,{})
   self.owner='commands'if'commands'in funding else'requests'if'requests'in funding else None
  if self.owner is None:raise ValueError('CAPTURE_EXACT_COMMAND_OR_REQUEST_FUNDING_REQUIRED')
  self.budget.register_failure_producer(self)
 def validate_source(self):
  if not self.active or self.parent!=os.getpid()or self.thread_id!=threading.get_ident()or getattr(self.budget.local,'claim',None)!=self.lease or self.store.budget is not self.budget:raise ValueError('CAPTURE_SOURCE_THREAD_LEASE_SCOPE')
 def lease_child_pid(self):
  from .io_broker import DeviceIOBroker
  return self.producer.process.pid if type(self.producer)is DeviceIOBroker and self.producer.process is not None else None
 def observe_original(self,raw):
  """Called by the selected capture consumer with its original OS bytes.
  No owner/path/dictionary grant; subsequent publication must match once.
  """
  self.validate_source();raw=bytes(raw)
  cap=self.budget._failure_producers[id(self)];observed=cap['observedOriginals']
  if cap['sourceNonce']!=self.source_nonce or len(raw)>131073 or len(observed)>=32:raise ValueError('CAPTURE_OBSERVED_SOURCE_BOUND')
  observed.append(raw)
 def reserve_dto_counter(self):
  self.validate_source()
  if self.dto_counter_reserved:raise ValueError('CAPTURE_DTO_ONE_PREDISPATCH_COUNTER')
  counter=self.budget.tick('dtoSnapshots');self.dto_counter_reserved=True
  self.budget._failure_producers[id(self)]['dtoCounter']=counter
 def consume_dto_counter(self):
  self.validate_source()
  cap=self.budget._failure_producers[id(self)]
  if not self.dto_counter_reserved or self.dto_counter_consumed or type(cap.get('dtoCounter'))is not int or cap.get('dtoConsumed',False)or cap['sourceNonce']!=self.source_nonce:raise ValueError('CAPTURE_DTO_EXACT_RESERVED_COUNTER')
  self.dto_counter_consumed=True;cap['dtoConsumed']=True
 def write(self,owner,path,raw,*,append=False):
  self.validate_source();raw=bytes(raw);path=Path(path)
  allowed={'command-stream.raw':('commands',131073),'broker-wire.jsonl':('commands',1280),'status15-wire.jsonl':('commands',4096),'receipts/command.jsonl':('command_receipts',1280),'receipts/request.jsonl':('requests',16384),'receipts/diagnostic.jsonl':('command_receipts',4096),'receipts/close.jsonl':('command_receipts',4096),'receipts/barrier.jsonl':('barriers',512)}
  rel=path.relative_to(self.store.root).as_posix()
  if rel.startswith('objects/'):
   if owner!='dto'or len(raw)>16384 or rel!='objects/'+hashlib.sha256(raw).hexdigest()or append:raise ValueError('CAPTURE_EXACT_DTO_ORIGINAL')
  elif rel not in allowed or owner!=allowed[rel][0]or len(raw)>allowed[rel][1]or not append:raise ValueError('CAPTURE_FINITE_OUTPUT_DOMAIN')
  if self.counter>=32 or self.pending is not None:raise ValueError('CAPTURE_FINITE_NO_REENTRANT_PUBLICATION')
  if rel=='command-stream.raw'or rel.startswith('objects/'):
   cap=self.budget._failure_producers[id(self)];observed=cap['observedOriginals']
   match=next((i for i,original in enumerate(observed)if original is not None and original==raw),None)
   if match is None:raise ValueError('CAPTURE_ORIGINAL_BYTES_NOT_OBSERVED_OR_REPLAYED')
   observed[match]=None
  if not self.budget.mock:
   try:self.budget.handoff.check(ingress=True)
   except BaseException as primary:self.budget.begin_failure_drain(primary)
  self.counter+=1;offset=path.stat().st_size if path.exists()else 0
  self.pending={'owner':owner,'path':path,'raw':raw,'append':append,'offset':offset,'ticket':self.counter}
  self.budget._failure_producers[id(self)]['storePublication']=(owner,path,raw,append,offset,self.counter,self.source_nonce)
  try:
   if self.budget.metadata_phase()=='FAILURE_DRAIN':return self.budget.failure_reserved_write(self,raw)
   return self.budget.write(owner,path,raw,append=append,closing=self.budget.metadata_phase()=='NORMAL_DRAIN')
  except BaseException:
   # A failed physical publication cannot become a second prefix attempt just
   # because its owning operation still has money. Preserve its original hold.
   cap=self.budget._failure_producers.get(id(self))
   if cap is not None:cap['uncertain']=True
   raise
  finally:
   self.pending=None;self.budget._failure_producers[id(self)].pop('storePublication',None)
 def failure_reserved_request(self,raw):
  self.validate_source();request=self.pending
  if request is None or raw is not request['raw']or self.budget.metadata_phase()!='FAILURE_DRAIN':raise ValueError('CAPTURE_EXACT_PENDING_ORIGINAL_BYTES')
  cap=self.budget._failure_producers[id(self)]
  if cap['sourceNonce']!=self.source_nonce or cap.get('storePublication')!=(request['owner'],request['path'],raw,request['append'],request['offset'],request['ticket'],self.source_nonce):raise ValueError('CAPTURE_PUBLICATION_DRIFT')
  return dict(request)

class OnceStore:
 def __init__(self,root,*,budget):
  if budget is None:raise ValueError('EXPLICIT_METADATA_BUDGET_REQUIRED')
  self.root=Path(root).absolute();self.budget=budget;self.lock=threading.RLock();self.stream_offset=0;self.capture_local=threading.local()
  if (self.root/'ack-stream.raw').exists()or(self.root/'command-stream.raw').exists():raise ValueError('ONCE_STORE_NO_STREAM_RESUME')
 def ref(self,path,offset,raw):return {'format':'aeris-original-byte-ref','version':3,'path':path,'offset':offset,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
 @contextmanager
 def capture(self,producer,*,dto=False):
  previous=getattr(self.capture_local,'operation',None)
  if previous is not None and previous.lease==getattr(self.budget.local,'claim',None):
   previous.validate_source();yield previous;return
  operation=CapturedOperation(self,producer);self.capture_local.operation=operation
  try:
   if dto:operation.reserve_dto_counter()
   yield operation
   operation.completed=True
  finally:operation.active=False;self.capture_local.operation=previous
 @contextmanager
 def use_capture(self,operation):
  if type(operation)is not CapturedOperation or operation.store is not self:raise ValueError('CAPTURE_EXACT_RETAINED_OPERATION')
  operation.validate_source();previous=getattr(self.capture_local,'operation',None);self.capture_local.operation=operation
  try:yield operation
  finally:self.capture_local.operation=previous
 def _write(self,owner,path,raw,*,append=False,closing=False):
  capture=getattr(self.capture_local,'operation',None)
  if capture is not None:return capture.write(owner,path,raw,append=append)
  return self.budget.write(owner,path,raw,append=append,closing=closing)
 def observe_original(self,raw):
  capture=getattr(self.capture_local,'operation',None)
  if capture is not None:capture.observe_original(raw)
 def blob(self,raw,owner='dto'):
  raw=bytes(raw)
  if len(raw)>16384:raise ValueError('DTO_ACCEPTED16KiB_BOUND')
  capture=getattr(self.capture_local,'operation',None)
  if capture is None:self.budget.tick('dtoSnapshots')
  else:capture.consume_dto_counter()
  h=hashlib.sha256(raw).hexdigest();name='objects/'+h;path=self.root/name
  with self.lock:
   if path.exists():
    if path.is_symlink()or path.read_bytes()!=raw:raise ValueError('ONCE_BLOB_CONFLICT')
   else:self._write(owner,path,raw)
  return self.ref(name,0,raw)
 def command_bytes(self,raw,*,closing=False):
  closing=closing or self.budget.metadata_phase()!='LIVE'
  raw=bytes(raw)
  if len(raw)>131073:raise ValueError('COMMAND_PREFIX_SOURCE_BOUND')
  with self.lock:
   path=self.root/'command-stream.raw';offset=path.stat().st_size if path.exists()else 0
   self._write('commands',path,raw,append=True,closing=closing)
   return self.ref('command-stream.raw',offset,raw)
 def stream(self,raw):
  raw=bytes(raw)
  with self.lock:
   if self.stream_offset+len(raw)>4*2**20:raise ValueError('ACK_STREAM4MiB_BOUND')
   offset=self.stream_offset;self.budget.write('stream',self.root/'ack-stream.raw',raw,append=True);self.stream_offset+=len(raw)
   return self.ref('ack-stream.raw',offset,raw)
 def retain_failed_stream_chunk(self,raw,offset):
  """Retain already-read failed prefix with closure funds, never publish ACK."""
  raw=bytes(raw);path=self.root/'ack-stream.raw';size=path.stat().st_size if path.exists()else 0
  if not offset<=size<=offset+len(raw):raise ValueError('FAILED_STREAM_PREFIX_OFFSET')
  if size>offset:
   with path.open('rb')as f:f.seek(offset);existing=f.read(size-offset)
   if existing!=raw[:size-offset]:raise ValueError('FAILED_STREAM_PREFIX_BYTES')
  self.budget.write('stream',path,raw[size-offset:],append=True,closing=True);self.stream_offset=offset+len(raw)
 def receipt(self,name,value,owner='command_receipts',closing=False):
  closing=closing or self.budget.metadata_phase()!='LIVE'
  if name.startswith('request-'):kind='request';owner='requests';maximum=16384 if value.get('action')=='BOOTSTRAP'else 2048
  elif name.startswith('command-'):kind='command';owner='command_receipts';maximum=1280
  elif name.startswith('barrier-'):kind='barrier';owner='barriers';maximum=512
  elif name=='stream-close.json':kind='close';maximum=4096
  else:kind='diagnostic';maximum=4096
  raw=encoded(value)
  if len(raw)>maximum:raise ValueError('ONCE_'+kind.upper()+'_RECEIPT_BOUND')
  with self.lock:
   rel='receipts/'+kind+'.jsonl';path=self.root/rel;offset=path.stat().st_size if path.exists()else 0;self._write(owner,path,raw,append=True,closing=closing)
   return self.ref(rel,offset,raw)
 def broker_proof(self,value):
  """Original wire header/footer/provenance once in the commands owner."""
  if type(value)is not dict or value.get('format')not in('aeris-device-io-broker-command','aeris-device-io-broker-command-failure')or type(value.get('version'))is not int or value['version']!=1:raise ValueError('BROKER_WIRE_TYPED_PROOF')
  raw=encoded(value)
  if len(raw)>1280:raise ValueError('BROKER_WIRE_ROW1280')
  with self.lock:
   path=self.root/'broker-wire.jsonl';offset=path.stat().st_size if path.exists()else 0
   if offset+len(raw)>3700*1280:raise ValueError('BROKER_WIRE3700_ROWS_ENVELOPE')
   self._write('commands',path,raw,append=True)
   return self.ref('broker-wire.jsonl',offset,raw)
 def status15_proof(self,value):
  if type(value)is not dict or value.get('format')not in('aeris-status15-exchange','aeris-status15-failed-prefix')or type(value.get('version'))is not int or value['version']!=1:raise ValueError('STATUS15_TYPED_WIRE_PROOF')
  raw=encoded(value)
  if len(raw)>4096:raise ValueError('STATUS15_PROOF4096')
  with self.lock:
   path=self.root/'status15-wire.jsonl';offset=path.stat().st_size if path.exists()else 0
   if offset+len(raw)>900*4096:raise ValueError('STATUS15_900_EXCHANGE_ENVELOPE')
   self._write('commands',path,raw,append=True)
   return self.ref('status15-wire.jsonl',offset,raw)
 def receipts(self,kind='request'):
  if kind not in('request','command','barrier','close','diagnostic'):raise ValueError('TYPED_RECEIPT_JOURNAL')
  from .once_reader import unique
  path=self.root/'receipts'/(kind+'.jsonl')
  if not path.exists():return []
  result=[]
  with path.open('rb')as f:
   while True:
    line=f.readline(16385)
    if not line:break
    if len(line)>16384 or not line.endswith(b'\n'):raise ValueError('RECEIPT_JOURNAL_INCOMPLETE')
    result.append(json.loads(line,object_pairs_hook=unique))
  return result
