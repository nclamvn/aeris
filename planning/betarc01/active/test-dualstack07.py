"""Exact m1401 listener originals and bounded shared live/cold hostile cases."""
from pathlib import Path
import copy,hashlib,importlib.util,json,sys,unittest
B=Path(__file__).resolve().parent;spec=importlib.util.spec_from_file_location('shutdown06_tests',B/'test-shutdown05.py');OLD=importlib.util.module_from_spec(spec);spec.loader.exec_module(OLD);S=OLD.S;ROOT=OLD.ROOT
class CRegression(OLD.CRegression):pass
class AdmissionRegression(OLD.AdmissionRegression):pass
class DualStack(OLD.Shutdown):
 def capture(self,*args,**kwargs):
  value=super().capture(*args,**kwargs)
  if args[2][0]=='/usr/sbin/lsof':value['stdout']=value['stdout'].replace(b'p48592\n',('p'+str(self.child.pid)+'\n').encode())
  return value
 def actual_raw(self):
  p=ROOT/'evidence/betarc01/qa/SHUTDOWN06-M1401-COLD01.json';raw=p.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),'83f9e94b59d77aedb4cf41ca123626b66529465724d7987608c4a00f62043087');qa=json.loads(raw);name='evidence/betarc01/m1401/guardian/closure.json';body=(ROOT/name).read_bytes();ref=qa['rawOriginalRefs'][name];self.assertEqual(len(body),ref['bytes']);self.assertEqual(hashlib.sha256(body).hexdigest(),ref['sha256']);g=json.loads(body);stop=g['SDKStop'];q=next(q for q in stop['queries']if q['name']=='listener');self.assertTrue(q['captureComplete']);self.assertEqual(q['exit'],0);return bytes.fromhex(q['stdoutHex']),stop['SDKPID']
 def live_and_cold(self,raw,pid):
  self.commands=[];self.receipt={'forcedDisposal':False};self.clock=OLD.Clock();self.child=OLD.Child(self.spec['argv'],pid=pid)
  def observed(*args,**kwargs):
   value=self.capture(*args,**kwargs)
   if args[2][0]=='/usr/sbin/lsof':value['stdout']=raw
   return value
  self.request(observed);self.receipt.update(SDKExit=0,SDKExitObservedHostNs=self.clock());self.assertEqual(sum(v[-2:]==['emu','kill']for v in self.commands),1);self.assertTrue(S.verify_stop(self.receipt,{'pid':pid,'processStart':'Tue Nov  3 18:50:52 2026'},self.spec,'a'*64));return copy.deepcopy(self.receipt)
 def test_actual_original_dual_stack_both_pair_orders_and_single_ipv4(self):
  raw,pid=self.actual_raw();self.assertEqual(pid,21077);self.assertTrue(S.listener(raw,pid));lines=raw.splitlines();reverse=b'\n'.join(lines[:2]+lines[4:6]+lines[2:4])+b'\n';single=b'\n'.join(lines[:4])+b'\n'
  for value in(raw,reverse,single):self.live_and_cold(value,pid)
 def test_bounded_hostile_matrix_refuses_live_before_kill_and_cold(self):
  pid=48592;header=b'p48592\ncqemu\n';v4=b'f41\nn127.0.0.1:5582\n';v6=b'f42\nn[::1]:5582\n';valid=header+v4+v6;baseline=self.live_and_cold(valid,pid)
  bads=[valid.replace(b'p48592',b'p1',1),header+v4+b'p1\n'+v6,header+v6,header+v4+v4,header+v4+b'f41u\nn[::1]:5582\n',header+v4+b'f041\nn[::1]:5582\n',header+v4+b'f42\nn127.0.0.1:5582\n',header+v4+v6+b'f43\nn[::1]:5582\n',header+v4+b'f42\n',header+b'f41\n',header+b'n127.0.0.1:5582\nf41\n',valid[:-1],valid+b'\n',valid+b'xunknown\n',valid.replace(b'\n',b'\r\n'),valid.replace(b'cqemu',b'cqe\tm u'),valid.replace(b'cqemu',b'cq\x00emu'),valid.replace(b'cqemu',b'cq\xffemu'),valid.replace(b'cqemu',b'cq\x0bemu'),valid.replace(b'cqemu',b'cq\x0cemu'),valid.replace(b'f41\n',b'f-1\n'),valid.replace(b'f41\n',b'f+41\n'),valid.replace(b'f41\n',b'f2147483648\n'),valid.replace(b'cqemu',b'c'),valid.replace(b'cqemu',b'c   '),valid.replace(b'p48592',b'p048592')]
  for address in(b'n*:*',b'n*:5582',b'n0.0.0.0:5582',b'n[::]:5582',b'n192.0.2.1:5582',b'n[2001:db8::1]:5582',b'n127.0.0.1:5583',b'n[::ffff:127.0.0.1]:5582'):bads.append(header+b'f41\n'+address+b'\n')
  for raw in bads:
   with self.subTest(raw=raw[:80]):
    with self.assertRaises(RuntimeError):S.listener(raw,pid)
    cold=copy.deepcopy(baseline);next(v for v in cold['queries']if v['name']=='listener')['stdoutHex']=raw.hex()
    with self.assertRaises(RuntimeError):S.verify_stop(cold,{'pid':pid,'processStart':'Tue Nov  3 18:50:52 2026'},self.spec,'a'*64)
    self.commands=[];self.receipt={'forcedDisposal':False};self.clock=OLD.Clock();self.child=OLD.Child(self.spec['argv'])
    def hostile(*args,**kwargs):
     value=self.capture(*args,**kwargs)
     if args[2][0]=='/usr/sbin/lsof':value['stdout']=raw
     return value
    with self.assertRaises(RuntimeError):self.request(hostile)
    self.assertFalse(any(v[-2:]==['emu','kill']for v in self.commands))
 def test_expected_pid_and_capture_bounds_are_strict(self):
  raw=b'p1\ncqemu\nf0\nn127.0.0.1:5582\n'
  for pid in(True,1.0,0,-1,'1',2**63):
   with self.assertRaises(RuntimeError):S.listener(raw,pid)
  for value in(raw.decode(),bytearray(raw),b'',b'X'*2048+b'\n'):
   with self.assertRaises(RuntimeError):S.listener(value,1)
 def test_valid_dual_stack_ack_cannot_accept_sdk_nonzero(self):
  raw,pid=self.actual_raw();receipt=self.live_and_cold(raw,pid);receipt['SDKExit']=-6
  with self.assertRaises(RuntimeError):S.verify_stop(receipt,{'pid':pid,'processStart':'Tue Nov  3 18:50:52 2026'},self.spec,'a'*64)
 def test_current_finite_roles_history(self):
  self.assertEqual(OLD.R.sdk_slots(),('m1501','m1502'));self.assertEqual(len(OLD.R.plan()['roles']),18);self.assertFalse(OLD.R.plan()['historicalMeasurement']['qualification']);self.assertEqual(len(OLD.HS.history_roots(ROOT/'evidence/betarc01')),27)
  for name in('m1401','m1402','m1301','m1001'):
   with self.assertRaises(ValueError):OLD.R.role_for_slot(name)

if __name__=='__main__':unittest.main()
