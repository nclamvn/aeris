"""Real AF_UNIX sockets with mock health, source-bound old/new client A/B."""
from pathlib import Path
import ast,copy,hashlib,importlib.util,json,os,sys,threading,time,unittest,contextlib
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];S=R/'planning/betaandroid01/runtime/source';sys.path[:0]=[str(S),str(R)];os.environ['AERIS_REPOSITORY_ROOT']=str(R)
from aeris_runtime import host_health as H,ipc_trace10 as I
spec=importlib.util.spec_from_file_location('existing_socket_fixture',R/'planning/betarc01/active/test-health-inherited.py');F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
C=R/'evidence/nativejournal17/candidates/f25421039bbc61698b22e426ba1b88d6d47f820776adcce5ac9f479633826cb8';tree=ast.parse((C/'source/aeris_runtime/host_health.py').read_bytes());node=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='GuardianClient');method=next(n for n in node.body if isinstance(n,ast.FunctionDef)and n.name=='__call__');method.name='original_call';ns=vars(H).copy();exec(compile(ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[])),'ORIGINAL_FROZEN_CLIENT','exec'),ns);old_call=ns['original_call']
class IPC(unittest.TestCase):
 def setUp(self):self.f=F.SocketTests('test_baseline_double_snapshot_and_exact_wire');self.f.setUp()
 def tearDown(self):self.f.tearDown()
 @contextlib.contextmanager
 def delays(self,peer=0,server=0):
  actual=H.peer_pid;span=H.health_span
  def pid(sock):
   if threading.current_thread()is threading.main_thread():time.sleep(peer)
   return actual(sock)
  @contextlib.contextmanager
  def slow(record,code):
   with span(record,code):
    if code=='encode'and record.ring.role=='server':time.sleep(server)
    yield
  with patch.object(H,'peer_pid',pid),patch.object(H,'health_span',slow),patch.dict(ns,{'peer_pid':pid,'health_span':slow}):yield
 def test_new_pipeline_overlaps_waits(self):
  with self.delays(peer=.07,server=.04):self.assertTrue(self.f.client()['alive'])
  cl,sv=self.f.decoded();row=cl['rows'][-1];self.assertLess(row['elapsedNs'],100_000_000);self.assertLess(row['times']['send_end'],row['times']['peer_begin']);self.assertTrue(row['flags']['accepted']);self.assertEqual(I.correlate(cl,sv)[-1]['status'],'EXACT_NONCE_AND_RAW_BYTES_JOINED')
 def test_original_serial_path_fails_same_delays(self):
  with self.delays(peer=.07,server=.04):
   with self.assertRaisesRegex(RuntimeError,'FRESH_RESPONSE_BINDING'):old_call(self.f.client)
 def test_wrong_peer_never_consumes_or_accepts_response(self):
  actual=H.peer_pid
  with patch.object(H,'peer_pid',lambda s:os.getpid()+1 if threading.current_thread()is threading.main_thread()else actual(s)):
   with self.assertRaisesRegex(RuntimeError,'KERNEL_PID_BINDING'):self.f.client()
  cl=I.decode(self.f.client.trace.export());row=cl['rows'][-1];self.assertTrue(row['flags']['request_complete']);self.assertFalse(row['flags']['parsed']);self.assertFalse(row['flags']['accepted']);self.assertIsNone(row['times']['first_recv'])
 def test_late_exchange_still_rejected(self):
  actual=H._strict
  def late_parse(raw):
   if threading.current_thread()is threading.main_thread()and b'responseHostNs'in raw:time.sleep(.11)
   return actual(raw)
  with patch.object(H,'_strict',late_parse):
   with self.assertRaisesRegex(RuntimeError,'FRESH_RESPONSE_BINDING'):self.f.client()
  row=I.decode(self.f.client.trace.export())['rows'][-1];self.assertTrue(row['subpredicates']['elapsedExceeds100ms']);self.assertFalse(row['flags']['accepted'])
 def test_stale_observation_still_rejected(self):
  self.f.health.latest['hostNs']=time.monotonic_ns()-3_000_000_000
  with self.assertRaises((ValueError,RuntimeError,OSError)):self.f.client()
 def test_forged_challenge_still_rejected(self):
  actual=H._json
  def change(v):
   if 'responseHostNs'in v:v={**v,'challenge':'f'*32}
   return actual(v)
  with patch.object(H,'_json',change):
   with self.assertRaisesRegex(RuntimeError,'FRESH_RESPONSE_BINDING'):self.f.client()
 def test_binding_still_rejected(self):
  actual=H._json
  def change(v):
   if 'responseHostNs'in v:v={**v,'instance':'e'*32}
   return actual(v)
  with patch.object(H,'_json',change):
   with self.assertRaisesRegex(RuntimeError,'FRESH_RESPONSE_BINDING'):self.f.client()
 def test_original_captured_v3_still_decodes(self):
  row=I.decode((R/'evidence/betarc01/m2102/reports/hosthealth-ipc-client.bin').read_bytes())['rows'][-1];self.assertEqual(row['elapsedNs'],121442459)
 def test_v4_cannot_be_relabelled_as_v3(self):
  self.f.client();raw=self.f.client.trace.export();magic,n=I.FILE.unpack_from(raw);h=json.loads(raw[I.FILE.size:I.FILE.size+n]);h['version']=3;b=I.canonical(h)
  with self.assertRaises(ValueError):I.decode(I.FILE.pack(magic,len(b))+b+raw[I.FILE.size+n:])
if __name__=='__main__':unittest.main()
