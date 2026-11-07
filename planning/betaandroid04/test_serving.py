"""Thread policy mocks, native startup proof and original Unix socket tests."""
from pathlib import Path
from unittest.mock import patch
import ctypes,json,os,sys,threading,unittest,copy
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'planning/betaandroid01/runtime/source'),str(R)];os.environ['AERIS_REPOSITORY_ROOT']=str(R)
from aeris_runtime import serving_qos as Q
class Fn:
 def __init__(self,fn):self.fn=fn
 def __call__(self,*args):return self.fn(*args)
class Native:
 def __init__(self,fail=0,observed=None):
  self.kind=21;self.priority=-2;self.calls=[];self.fail=fail;self.observed=observed
  self.pthread_self=Fn(lambda:1);self.pthread_get_qos_class_np=Fn(self.get);self.pthread_set_qos_class_self_np=Fn(self.set)
 def get(self,thread,kind,priority):kind._obj.value=self.observed or self.kind;priority._obj.value=self.priority;return 0
 def set(self,kind,priority):
  self.calls.append((kind,priority))
  if self.fail:return self.fail
  self.kind=kind;self.priority=priority;return 0
class Serving(unittest.TestCase):
 def test_native_thread_changes_and_restores_only_itself(self):
  rows=[];errors=[]
  def run():
   q=Q.ServingQoS()
   try:
    row=q.enter();Q.validate_record(row);self.assertEqual(row['observedClass'],33);self.assertEqual(row['nativeThreadID'],threading.get_native_id());q.close();rows.append(row)
   except BaseException as e:errors.append(e)
  t=threading.Thread(target=run);t.start();t.join(2);self.assertFalse(t.is_alive());self.assertFalse(errors,errors);self.assertEqual(len(rows),1)
 def test_mock_request_and_exact_original_relative_priority_restore(self):
  native=Native()
  with patch.object(Q.ctypes,'CDLL',return_value=native):q=Q.ServingQoS();row=q.enter();q.close();q.close()
  self.assertEqual(native.calls,[(33,0),(21,-2)]);self.assertEqual(row['observedClass'],33)
 def test_set_failure_refuses(self):
  with patch.object(Q.ctypes,'CDLL',return_value=Native(fail=1)):
   q=Q.ServingQoS()
   with self.assertRaisesRegex(RuntimeError,'REQUEST_FAILED'):q.enter()
   q.close()
 def test_mismatched_observation_refuses(self):
  native=Native(observed=21)
  with patch.object(Q.ctypes,'CDLL',return_value=native):
   q=Q.ServingQoS()
   with self.assertRaisesRegex(RuntimeError,'NOT_OBSERVED'):q.enter()
   q.close()
  self.assertEqual(native.calls[-1],(21,-2))
 def test_restore_failure_not_hidden(self):
  native=Native()
  with patch.object(Q.ctypes,'CDLL',return_value=native):
   q=Q.ServingQoS();q.enter();native.fail=1
   with self.assertRaisesRegex(RuntimeError,'RESTORE_FAILED'):q.close()
 def test_foreign_thread_cannot_restore(self):
  native=Native();error=[]
  with patch.object(Q.ctypes,'CDLL',return_value=native):
   q=Q.ServingQoS();q.enter()
   def close():
    try:q.close()
    except BaseException as e:error.append(e)
   t=threading.Thread(target=close);t.start();t.join();q.close()
  self.assertIn('THREAD_MISMATCH',str(error[0]))
 def test_bad_cold_record_refused(self):
  native=Native()
  with patch.object(Q.ctypes,'CDLL',return_value=native):q=Q.ServingQoS();row=q.enter();q.close()
  for key,value in [('observedClass',21),('nativeThreadID',0),('relativePriority',1),('status','REQUESTED_ONLY')]:
   v={**row,key:value}
   with self.assertRaises(ValueError):Q.validate_record(v)
if __name__=='__main__':unittest.main()
