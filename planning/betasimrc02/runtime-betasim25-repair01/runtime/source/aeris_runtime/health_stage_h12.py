"""Finite auxiliary wall/thread-CPU stages. No health authority or hot-path IO.

Export quantizes auxiliary start/wall/CPU to microseconds (floor). Original IPC
and guard nanosecond timestamps remain exact. offCPU combines waiting/scheduling.
"""
from contextlib import contextmanager,nullcontext
import base64,struct,sys,threading,time,zlib

LEGACY_CODES=('accept','parse','check','failure_check','audit_wait','audit_hold','state_wait','state_hold','liveness','snapshot','encode','send','client_socket','client_receive','client_exception','client_finalize')
CODES=LEGACY_CODES
WIRE_CODES=CODES+('peer_c',)
LIMIT=28
ROW=struct.Struct('>BiII')
TIME=struct.Struct('>18q')
MAX_RAW=TIME.size+1+LIMIT*ROW.size

class Stages:
 def __init__(self):self.rows=[[0,0,0,0]for _ in range(LIMIT)];self.count=0;self.thread_id=threading.get_native_id();self.peer_clock=[None]*4;self.peer_status='NOT_MEASURED';self.peer_events=0
 def reset(self):self.count=0;self.thread_id=threading.get_native_id();self.peer_clock[:]=[None]*4;self.peer_status='NOT_MEASURED';self.peer_events=0
 def append(self,code,start,end,cost):
  if threading.get_native_id()!=self.thread_id or code not in LEGACY_CODES or self.count>=LIMIT or type(start)is not int or type(end)is not int or not 0<=start<=end<2**63 or type(cost)is not int or not 0<=cost<2**63:raise ValueError('HEALTH_H12_AUX_BOUNDED_THREAD_CLOCK_OR_ROWS')
  r=self.rows[self.count];r[:]=[CODES.index(code),start,end-start,cost];self.count+=1

def observe_peer(function,sock,record):
 """Diagnostic only. C wrapper timing is not kernel entry/exit or a GIL proof.
 No foreign profiler is replaced; original peer call/result/error stays primary.
 """
 if record is None:return function(sock)
 aux=record.slot.aux
 if threading.get_native_id()!=aux.thread_id:
  aux.peer_status='NOT_MEASURED_THREAD_MISMATCH';return function(sock)
 try:prior=sys.getprofile()
 except BaseException:
  aux.peer_status='NOT_MEASURED_PROFILER_QUERY';return function(sock)
 if prior is not None:
  aux.peer_status='NOT_MEASURED_FOREIGN_PROFILER';return function(sock)
 def hook(frame,event,arg):
  if event not in('c_call','c_return','c_exception')or getattr(arg,'__name__',None)!='getsockopt'or getattr(arg,'__self__',None)is not sock:return
  try:
   expected=0 if event=='c_call'else 1
   if aux.peer_events!=expected:aux.peer_status='NOT_MEASURED_C_EVENT_SEQUENCE';return
   aux.peer_events=expected+1
   i=0 if event=='c_call'else 2;aux.peer_clock[i]=time.monotonic_ns();aux.peer_clock[i+1]=time.thread_time_ns();aux.peer_status=('CAPTURED_C_EXCEPTION'if event=='c_exception'else'CAPTURED')if aux.peer_status in('NOT_MEASURED','CAPTURED','CAPTURED_C_EXCEPTION')else aux.peer_status
  except BaseException:aux.peer_status='NOT_MEASURED_OBSERVER_FAULT'
 attempted=False
 try:
  try:attempted=True;sys.setprofile(hook)
  except BaseException:aux.peer_status='NOT_MEASURED_INSTALL'
  return function(sock)
 finally:
  if attempted:
   try:
    if sys.getprofile()is not prior:sys.setprofile(prior)
   except BaseException:
    aux.peer_status='NOT_MEASURED_RESTORE'
    # Bounded profiler cleanup, never a peer/RPC retry. A persistent inability
    # to retire our hook uses the existing recorder fail-closed path.
    try:
     if sys.getprofile()is not prior:sys.setprofile(prior)
    except BaseException:record.fault('peer_profiler_restore')

def peer_row(aux):
 """Cold-only optional row. Never calls append or consumes original capacity."""
 if aux.peer_status not in('CAPTURED','CAPTURED_C_EXCEPTION'):return None,aux.peer_status
 a,c,b,d=aux.peer_clock
 if any(type(n)is not int for n in(a,b,c,d))or not 0<=a<=b<2**63 or not 0<=c<=d<2**63:return None,'NOT_MEASURED_INCOMPLETE_CLOCK'
 if aux.count==LIMIT:return None,'C_NOT_RETAINED_NO_CAPACITY'
 return [len(LEGACY_CODES),a,b-a,d-c],aux.peer_status

@contextmanager
def span(record,code):
 if record is None:
  yield;return
 active=False
 try:start=time.monotonic_ns();cpu=time.thread_time_ns();active=True
 except BaseException:record.fault('aux_begin')
 try:yield
 finally:
  if active:
   try:record.slot.aux.append(code,start,time.monotonic_ns(),time.thread_time_ns()-cpu)
   except BaseException:record.fault('aux_finish')

@contextmanager
def lock(lock,record,prefix):
 with span(record,prefix+'_wait'):lock.acquire()
 try:
  with span(record,prefix+'_hold'):yield
 finally:lock.release()

def completed(record,code,start,cpu):
 if record is not None:
  try:record.slot.aux.append(code,start,time.monotonic_ns(),time.thread_time_ns()-cpu)
  except BaseException:record.fault('aux_completed')

@contextmanager
def socket_scope(sock,record):
 try:yield sock
 finally:
  with span(record,'client_socket'):sock.close()

def pack(times,aux):
 if len(times)!=18 or times[0]is None:raise ValueError('HEALTH_H12_AUX_BASE')
 base=times[0];rows=aux.rows[:aux.count];extra,_=peer_row(aux)
 if extra is not None:rows=rows+[extra]
 raw=bytearray(TIME.pack(*(-1 if t is None else t-base for t in times)));raw.append(len(rows))
 for code,start,duration,cpu in rows:
  offset=(start-base)//1000;wall=duration//1000;cost=cpu//1000
  if not(-2**31<=offset<2**31 and 0<=wall<2**32 and 0<=cost<2**32):raise ValueError('HEALTH_H12_AUX_EXPORT_CLOCK_OVERFLOW')
  raw.extend(ROW.pack(code,offset,wall,cost))
 return base,base64.b85encode(zlib.compress(bytes(raw),9)).decode('ascii')

def unpack(base,value,*,legacy=False):
 if type(base)is not int or not 0<=base<2**63 or type(value)is not str or not 1<=len(value)<=1024:raise ValueError('HEALTH_H12_AUX_ENCODING_BOUND')
 try:
  compressed=base64.b85decode(value);d=zlib.decompressobj();raw=d.decompress(compressed,MAX_RAW+1)
 except (ValueError,zlib.error)as e:raise ValueError('HEALTH_H12_AUX_ENCODING')from e
 if len(raw)>MAX_RAW or not d.eof or d.unused_data or d.unconsumed_tail or len(raw)<TIME.size+1:raise ValueError('HEALTH_H12_AUX_DECOMPRESS_BOUND')
 count=raw[TIME.size]
 if count>LIMIT or len(raw)!=TIME.size+1+count*ROW.size:raise ValueError('HEALTH_H12_AUX_ROWS_BOUND')
 times=[None if n==-1 else base+n for n in TIME.unpack_from(raw)]
 if any(n is not None and not 0<=n<2**63 for n in times)or times[0]!=base:raise ValueError('HEALTH_H12_AUX_TIME_BOUND')
 rows=[]
 for i in range(count):
  code,start,wall,cpu=ROW.unpack_from(raw,TIME.size+1+i*ROW.size)
  if code>=len(LEGACY_CODES if legacy else WIRE_CODES)or not 0<=base+start*1000<=base+(start+wall)*1000<2**63:raise ValueError('HEALTH_H12_AUX_CODE_OR_CLOCK')
  rows.append({'stage':WIRE_CODES[code],'startOffsetUs':start,'wallUs':wall,'threadCPUUs':cpu,'combinedWaitOrSchedulingUs':max(0,wall-cpu),'precisionNs':1000})
 return times,rows

def legacy_descriptor():return {'version':1,'codes':list(LEGACY_CODES),'maximumRowsPerExchange':LIMIT,'auxiliaryPrecisionNs':1000,'originalGuardTimersPrecisionNs':1,'offCPU':'COMBINED_WAIT_OR_SCHEDULING_NOT_GIL_OR_OS_PROOF','overflow':'RECORDER_FAULT_NO_AUTHORITY','serialization':'COLD_EXPORT_ONLY','doubleSnapshotBaselinePreserved':True,'acceptMeaning':'ACCEPT_CALL_IDLE_WAIT_AND_RETURN_NOT_CLIENT_QUEUE_LATENCY','parseMeaning':'REQUEST_RECEIVE_PLUS_PARSE','postSendFault':'ALREADY_DELIVERED_RESPONSE_NOT_RETROACTIVELY_REVOKED_SERVER_ENDPOINT_LATCHED'}

def descriptor():return {**legacy_descriptor(),'version':2,'codes':list(WIRE_CODES),'peerCObservation':'OPTIONAL_COLD_RESIDUAL_ROW_ONLY_NO_ORIGINAL_ROW_DROP','peerCMeaning':'CPYTHON_C_WRAPPER_NOT_KERNEL_SYSCALL;WALL_MINUS_CPU_OS_OR_GIL_OR_KERNEL_UNKNOWN','foreignProfiler':'NOT_REPLACED_NOT_MEASURED'}
