"""Darwin thread-only serving QoS. No realtime policy or deadline changes."""
import ctypes,sys,threading,time
TARGET=0x21
CLASSES={9,17,21,25,33}
class ServingQoS:
 def __init__(self):
  self.lib=None;self.original=None;self.changed=False;self.thread=None;self.record=None;self.closed=False
  # Resolve the API before publishing the endpoint; query/set still run on the
  # actual serving thread. Startup import/dlopen cannot delay its first request.
  if sys.platform=='darwin':
   lib=ctypes.CDLL(None);self.lib=lib
   lib.pthread_self.argtypes=[];lib.pthread_self.restype=ctypes.c_void_p
   lib.pthread_get_qos_class_np.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint),ctypes.POINTER(ctypes.c_int)];lib.pthread_get_qos_class_np.restype=ctypes.c_int
   lib.pthread_set_qos_class_self_np.argtypes=[ctypes.c_uint,ctypes.c_int];lib.pthread_set_qos_class_self_np.restype=ctypes.c_int
 def enter(self):
  if self.thread is not None:raise RuntimeError('HEALTH_QOS_ONE_THREAD_ENTRY')
  self.thread=threading.get_native_id();begin=time.monotonic_ns()
  if sys.platform!='darwin':
   self.record={'platform':sys.platform,'nativeThreadID':self.thread,'status':'NOT_APPLICABLE','startedHostNs':begin};return dict(self.record)
  lib=self.lib
  def get():
   kind=ctypes.c_uint();priority=ctypes.c_int();code=lib.pthread_get_qos_class_np(lib.pthread_self(),ctypes.byref(kind),ctypes.byref(priority))
   if code!=0 or kind.value not in CLASSES or not -15<=priority.value<=0:raise RuntimeError('HEALTH_QOS_ORIGINAL_UNAVAILABLE')
   return kind.value,priority.value
  self.original=get();code=lib.pthread_set_qos_class_self_np(TARGET,0)
  if code!=0:raise RuntimeError('HEALTH_QOS_REQUEST_FAILED:'+str(code))
  self.changed=True;observed=get()
  if observed!=(TARGET,0):raise RuntimeError('HEALTH_QOS_REQUEST_NOT_OBSERVED')
  self.record={'platform':'darwin','nativeThreadID':self.thread,'status':'REQUESTED_AND_OBSERVED','priorClass':self.original[0],'priorRelativePriority':self.original[1],'requestedClass':TARGET,'observedClass':observed[0],'relativePriority':observed[1],'startedHostNs':begin,'observedHostNs':time.monotonic_ns()};return dict(self.record)
 def close(self):
  if self.closed:return
  if self.thread is not None and self.thread!=threading.get_native_id():raise RuntimeError('HEALTH_QOS_CLOSE_THREAD_MISMATCH')
  if self.changed:
   code=self.lib.pthread_set_qos_class_self_np(*self.original)
   if code!=0:raise RuntimeError('HEALTH_QOS_RESTORE_FAILED:'+str(code))
  self.closed=True

def validate_record(value):
 if type(value)is not dict or type(value.get('nativeThreadID'))is not int or value['nativeThreadID']<=0 or type(value.get('startedHostNs'))is not int:raise ValueError('IPC_QOS_RECORD_IDENTITY')
 if value.get('platform')=='darwin':
  keys={'platform','nativeThreadID','status','priorClass','priorRelativePriority','requestedClass','observedClass','relativePriority','startedHostNs','observedHostNs'}
  if set(value)!=keys or value['status']!='REQUESTED_AND_OBSERVED'or value['priorClass']not in CLASSES or value['requestedClass']!=TARGET or value['observedClass']!=TARGET or value['relativePriority']!=0 or type(value['observedHostNs'])is not int or not value['startedHostNs']<=value['observedHostNs']:raise ValueError('IPC_QOS_RECORD_OBSERVATION')
 elif set(value)!={'platform','nativeThreadID','status','startedHostNs'}or type(value['platform'])is not str or value['status']!='NOT_APPLICABLE':raise ValueError('IPC_QOS_PLATFORM')
 return value
