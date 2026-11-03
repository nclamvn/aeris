"""Bounded component/source mocks only. No SDK, APK, AP or actual admission."""
from pathlib import Path
import base64,contextlib,copy,hashlib,importlib.util,json,os,random,socket,struct,sys,threading,time,unittest,zlib
from types import SimpleNamespace as NS
from unittest.mock import patch
B=Path(__file__).resolve().parent;ROOT=B.parents[2];sys.dont_write_bytecode=True;sys.path[:0]=[str(B/'source'),str(ROOT)];os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from aeris_runtime import host_health as H,health_stage_h12 as S,ipc_trace10 as I,release_plan_h13 as P,history_storage as HS

class Epoch(unittest.TestCase):
 def setUp(self):
  self.a,self.b=socket.socketpair();self.prior=sys.getprofile();self.ring=I.TraceRing('server',{},'mock',(1,2),candidate='f'*64);self.r=self.ring.begin('a'*32,'guardian-server');self.r.mark('begin')
 def tearDown(self):sys.setprofile(self.prior);self.a.close();self.b.close()
 def observe(self,function=None):
  self.r.mark('peer_begin');value=S.observe_peer(function or H.peer_pid,self.a,self.r);self.r.mark('peer_end');return value
 def decoded(self):self.ring.finish(self.r);return I.decode(self.ring.export())['rows'][0]
 def test_real_pid_c_marker_and_original_ns(self):
  self.r.mark('peer_begin');self.assertEqual(self.observe(),os.getpid());self.r.mark('peer_end');row=self.decoded();c=row['auxiliaryStages'][-1];self.assertEqual(c['stage'],'peer_c');self.assertEqual(row['peerCObservation'],'CAPTURED');self.assertLessEqual(row['times']['begin']+c['startOffsetUs']*1000,self.r.slot.aux.peer_clock[0]);self.assertLess(self.r.slot.aux.peer_clock[0]-(row['times']['begin']+c['startOffsetUs']*1000),1000)
  self.assertIs(sys.getprofile(),self.prior);self.assertEqual(self.r.slot.aux.count,0);self.assertEqual(c['precisionNs'],1000)
 def test_foreign_profiler_unchanged_and_unmeasured(self):
  def foreign(*args):pass
  sys.setprofile(foreign);self.assertEqual(self.observe(),os.getpid());self.assertIs(sys.getprofile(),foreign);self.assertEqual(S.peer_row(self.r.slot.aux),(None,'NOT_MEASURED_FOREIGN_PROFILER'))
 def test_install_after_effect_failure_restores_prior(self):
  real=sys.setprofile
  def after(value):
   real(value)
   if value is not None:raise RuntimeError('INJECT_AFTER_INSTALL')
  with patch.object(sys,'setprofile',after):self.assertEqual(self.observe(),os.getpid())
  self.assertIs(sys.getprofile(),self.prior);self.assertEqual(S.peer_row(self.r.slot.aux)[1],'NOT_MEASURED_INSTALL')
 def test_restore_after_effect_failure_primary_identity_preserved(self):
  real=sys.setprofile;error=OSError('EXACT_PEER_PRIMARY')
  def after(value):
   real(value)
   if value is None:raise RuntimeError('INJECT_AFTER_RESTORE')
  def fail(s):raise error
  with patch.object(sys,'setprofile',after):
   try:self.observe(fail)
   except BaseException as actual:self.assertIs(actual,error)
   else:self.fail('PRIMARY_ERASED')
  self.assertIs(sys.getprofile(),self.prior);self.assertEqual(S.peer_row(self.r.slot.aux)[1],'NOT_MEASURED_RESTORE')
 def test_restore_before_effect_failure_bounded_cleanup_retires_hook(self):
  real=sys.setprofile;failed=[]
  def before(value):
   if value is None and not failed:failed.append(True);raise RuntimeError('BEFORE_RESTORE')
   real(value)
  with patch.object(sys,'setprofile',before):self.assertEqual(self.observe(),os.getpid())
  self.assertIs(sys.getprofile(),self.prior);self.assertEqual(S.peer_row(self.r.slot.aux)[1],'NOT_MEASURED_RESTORE');self.assertIsNone(self.ring.recorder_error)
 def test_persistent_cleanup_failure_latches_recorder_preserves_primary(self):
  real=sys.setprofile;error=OSError('ORIGINAL_PEER')
  def before(value):
   if value is None:raise RuntimeError('PERSISTENT_RESTORE')
   real(value)
  def fail(s):raise error
  try:
   with patch.object(sys,'setprofile',before):
    try:self.observe(fail)
    except BaseException as actual:self.assertIs(actual,error)
    else:self.fail('PRIMARY_LOST')
  finally:real(self.prior)
  self.assertEqual(self.ring.recorder_error,'IPC10_RECORDER_peer_profiler_restore')
 def test_actual_c_exception_and_foreign_socket_filter(self):
  def query(s):self.b.getsockopt(socket.SOL_SOCKET,socket.SO_TYPE);return H.peer_pid(s)
  self.assertEqual(self.observe(query),os.getpid());self.assertEqual(S.peer_row(self.r.slot.aux)[1],'CAPTURED')
  self.a.close();self.r.slot.aux.reset()
  with self.assertRaises(OSError):self.observe()
  self.assertEqual(S.peer_row(self.r.slot.aux)[1],'CAPTURED_C_EXCEPTION')
 def test_c_exception_original_failure_finish_is_valid_outer_boundary(self):
  self.a.close()
  try:self.observe()
  except OSError as primary:self.ring.finish(self.r,primary)
  else:self.fail('REAL_C_EXCEPTION_EXPECTED')
  row=I.decode(self.ring.export())['rows'][0];self.assertEqual(row['peerCObservation'],'CAPTURED_C_EXCEPTION');self.assertIsNone(row['times']['peer_end']);self.assertTrue(row['flags']['exception'])
 def test_wrong_thread_provenance_unmeasured_original_call_still_runs(self):
  self.r.slot.aux.thread_id+=1;self.assertEqual(self.observe(),os.getpid());self.assertEqual(S.peer_row(self.r.slot.aux)[1],'NOT_MEASURED_THREAD_MISMATCH')
 def test_double_target_query_is_unmeasured_and_first_clocks_not_overwritten(self):
  first=[]
  def twice(s):
   H.peer_pid(s);first[:]=self.r.slot.aux.peer_clock;return H.peer_pid(s)
  self.assertEqual(self.observe(twice),os.getpid());self.assertEqual(self.r.slot.aux.peer_clock,first);self.assertEqual(S.peer_row(self.r.slot.aux)[1],'NOT_MEASURED_C_EVENT_SEQUENCE')
 def test_observer_clock_fault_does_not_replace_real_peer(self):
  with patch.object(S.time,'thread_time_ns',side_effect=RuntimeError('DIAGNOSTIC_CLOCK')):self.assertEqual(self.observe(),os.getpid())
  self.assertEqual(S.peer_row(self.r.slot.aux)[1],'NOT_MEASURED_OBSERVER_FAULT');self.assertIsNone(sys.getprofile())
 def test_all_original_28_retained_and_29th_still_refused(self):
  self.observe();a=self.r.slot.aux;base=self.r.slot.times[0]
  for _ in range(28):a.append('check',base,base+10,5)
  original=copy.deepcopy(a.rows);row=self.decoded();self.assertEqual(a.rows,original);self.assertEqual(len(row['auxiliaryStages']),28);self.assertEqual(row['peerCObservation'],'C_NOT_RETAINED_NO_CAPACITY')
  with self.assertRaises(ValueError):a.append('send',base,base+10,5)
 def test_reset_does_not_leak_previous_c_clocks(self):
  self.observe();self.r.slot.aux.reset();self.assertEqual(S.peer_row(self.r.slot.aux),(None,'NOT_MEASURED'))
 def test_worst_width_27_original_plus_optional_c_within_same_meta(self):
  rng=random.Random(1203)
  for _ in range(100):
   ring=I.TraceRing('server',{},'mock',(1,2),candidate='f'*64);r=ring.begin('f'*32,'guardian-server');base=2**62;r.mark('begin',base);r.peer=2**31;r.slot.times[:]=[base+rng.randrange(1_000_000)for _ in I.TIMES];r.slot.times[0]=base
   for i in range(27):r.slot.aux.append(S.CODES[i%len(S.CODES)],base+rng.randrange(1_000_000_000),base+2_000_000_000,rng.randrange(1_000_000_000))
   r.slot.aux.peer_clock=[base+103000,1000,base+203000,9000];r.slot.aux.peer_status='CAPTURED';r.capture('request',b'q'*I.REQUEST);r.capture('response',b'r'*I.RESPONSE);r.slot.error='Z'*192;r.slot.outbound_lengths=[8192,8192];r.slot.active=False
   raw=ring.export();self.assertLessEqual(len(raw),49152);_,hn=I.FILE.unpack_from(raw);mn,*_=I.RECORD.unpack_from(raw,I.FILE.size+hn);self.assertLessEqual(mn,1024)
 def test_all8_real_binding_rows_header_stays4096(self):
  binding=json.loads((ROOT/'evidence/betarc01/m1101/guardian/launch.json').read_bytes())['healthBinding'];ring=I.TraceRing('server',binding,ROOT/'evidence/betarc01/m1201/guardian/health.sock',(2**63-1,2**63-1),candidate='e'*64)
  for _ in range(8):
   r=ring.begin('f'*32,'guardian-server');r.mark('begin');r.mark('peer_begin');S.observe_peer(H.peer_pid,self.a,r);r.mark('peer_end');ring.finish(r)
  raw=ring.export();self.assertLessEqual(I.FILE.unpack_from(raw)[1],4096);self.assertEqual(len(I.decode(raw)['rows']),8)
 def test_genuine_legacy_m1001_m1101_replayed_strictly(self):
  for slot in('m1001','m1101'):
   launch=json.loads((ROOT/f'evidence/betarc01/{slot}/guardian/launch.json').read_bytes());binding=launch['healthBinding']
   for kind in('client','server'):
    area='reports'if kind=='client'else'guardian';raw=(ROOT/f'evidence/betarc01/{slot}/{area}/hosthealth-ipc-{kind}.bin').read_bytes();v=I.decode(raw,expected_binding=binding);self.assertEqual(v['header']['version'],2)
    with self.assertRaises(ValueError):I.decode(raw,expected_candidate='a'*64)
 def test_new_c_row_cannot_be_grafted_into_legacy_or_unknown_descriptor(self):
  self.observe();self.ring.finish(self.r);raw=self.ring.export();magic,n=I.FILE.unpack_from(raw);h=json.loads(raw[I.FILE.size:I.FILE.size+n]);tail=raw[I.FILE.size+n:]
  for change in('legacy','unknown','coverage','new-on-legacy-candidate'):
   v=copy.deepcopy(h)
   if change=='legacy':v['version']=2;v['stageTiming']=S.legacy_descriptor();v['candidateSHA256']='8ab57d3a8ab128a6745172e0d0a741e545e721f2b2bb5c4211bcfbe67521092c';del v['peerCObservation']
   elif change=='unknown':v['stageTiming']['version']=999
   elif change=='coverage':v['peerCObservation'][0][1]='NOT_MEASURED'
   else:v['candidateSHA256']='8ab57d3a8ab128a6745172e0d0a741e545e721f2b2bb5c4211bcfbe67521092c'
   b=I.canonical(v)
   with self.assertRaises(ValueError):I.decode(I.FILE.pack(magic,len(b))+b+tail)
 def test_c_row_must_be_inside_original_outer_peer_clock(self):
  self.observe();a=self.r.slot.aux;original=list(a.peer_clock)
  for shift in(-10_000_000,10_000_000):
   a.peer_clock[:]=[original[0]+shift,original[1],original[2]+shift,original[3]];self.r.slot.active=False;raw=self.ring.export()
   with self.assertRaisesRegex(ValueError,'C_OUTER'):I.decode(raw)
 def test_c_exception_cannot_be_grafted_into_normal_peer_success(self):
  self.observe();self.r.slot.aux.peer_status='CAPTURED_C_EXCEPTION';self.r.flag('accepted');self.ring.finish(self.r)
  with self.assertRaisesRegex(ValueError,'C_EXCEPTION_PRIMARY'):I.decode(self.ring.export())
 def test_fresh_finite_sdk_epoch_and_closed_failed_history(self):
  self.assertEqual(P.sdk_slots(),('m1201','m1202'));self.assertEqual(len(P.plan()['roles']),18);self.assertFalse(P.plan()['historicalMeasurement']['qualification']);self.assertEqual(len(HS.history_roots(ROOT/'evidence/betarc01')),24)
  for name in('m1101','m1102','m1001'):
   with self.assertRaises(ValueError):P.role_for_slot(name)
  for r in('sdk-first','sdk-second'):self.assertEqual(P.role(r)['newGenerations'],0);self.assertEqual(P.role(r)['seconds'],180)
 def socket_fixture(self):
  spec=importlib.util.spec_from_file_location('epoch_inherited_socket_fixture',B/'test-health-inherited.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);fixture=m.SocketTests('test_baseline_double_snapshot_and_exact_wire');fixture.setUp();return fixture
 def test_generic_first_send_fault_preserves_all_28_original_rows(self):
  fixture=self.socket_fixture();original=H.health_span;seen=[]
  @contextlib.contextmanager
  def fault(record,code):
   with original(record,code):
    if code=='send'and not seen:seen.append(True);raise RuntimeError('GENERIC_FIRST_SEND_INJECTED')
    yield
  try:
   with patch.object(H,'health_span',fault):
    with self.assertRaises((RuntimeError,ValueError)):fixture.client()
    fixture.server.close()
   server=I.decode(fixture.server.trace.export());row=server['rows'][-1];self.assertEqual(len(row['auxiliaryStages']),28);self.assertEqual(row['peerCObservation'],'C_NOT_RETAINED_NO_CAPACITY');self.assertEqual([r['stage']for r in row['auxiliaryStages']].count('send'),2);self.assertTrue(row['flags']['multiple_send_buffers'])
  finally:fixture.tearDown()
 def test_wrong_kernel_pid_remains_primary_with_restore_fault(self):
  fixture=self.socket_fixture();original=H.peer_pid;real=sys.setprofile
  def wrong(s):return os.getpid()+1 if threading.current_thread()is threading.main_thread()else original(s)
  def cleanup(value):
   real(value)
   if value is None:raise RuntimeError('CLEANUP_FAULT_AFTER_EFFECT')
  try:
   with patch.object(H,'peer_pid',wrong),patch.object(sys,'setprofile',cleanup):
    with self.assertRaisesRegex(RuntimeError,'HOST_HEALTH_KERNEL_PID_BINDING'):fixture.client()
   self.assertIs(sys.getprofile(),self.prior)
  finally:fixture.tearDown()

if __name__=='__main__':unittest.main()
