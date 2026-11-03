"""Actual H12 Unix socket/server/client code with finite mock health and faults."""
from pathlib import Path
import base64,contextlib,copy,hashlib,importlib.util,json,os,random,shutil,struct,sys,threading,time,unittest,zlib
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3];SOURCE=ROOT/'planning/betarc01/runtime-h13/source'
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);os.environ['AERIS_CANDIDATE_SHA256']='a'*64;sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(ROOT)]
from aeris_runtime import host_health as H,ipc_trace10 as I,health_stage_h12 as S
from aeris_runtime.stage_trace import StageTrace

class Alive:
 def is_alive(self):return True
class Budget:
 mock=True
 def charge_ephemeral_socket(self,*a):pass
 def publication(self):return contextlib.nullcontext()

def fixture_health():
 # Use an original typed DTO only as mock data. It grants no live host authority.
 p=ROOT/'planning/betarc01/runtime-h11/source/aeris_runtime/ipc_trace10.py';spec=importlib.util.spec_from_file_location('legacy_ipc_for_mock',p);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
 dto=old.decode((ROOT/'evidence/betarc01/g106/guardian/hosthealth-ipc-server.bin').read_bytes())['rows'][-1]['responseParsed'];dto=copy.deepcopy(dto);now=time.monotonic_ns()
 for name in('disk','power','inventory'):
  for key in dto[name]:
   if key in('hostNs','completedHostNs','queryStartedHostNs','queryCompletedHostNs','startedHostNs'):dto[name][key]=now
 h=H.HostHealth.__new__(H.HostHealth);h.state_lock=threading.RLock();h.guard_lock=threading.RLock();h.stop_event=threading.Event();h.failure=None;h.latest=dto['disk'];h.power=dto['power'];h.inventory_latest=dto['inventory'];h.inventory_inflight=None;h.prime=True;h.closed=None;h.managed_closing=False;h.threads=[Alive(),Alive(),Alive()];h.power_worker=NS(check_alive=lambda:None);h.power_trace=StageTrace();h.budget=Budget();h.owner='guardian';h.rows=1;h.power_rows=2;h.inventory_rows=1;h.row_credits=dto['rowCredits']['reservation']
 a=H.AuditQueue.__new__(H.AuditQueue);a.trace=StageTrace();a.lock=threading.RLock();a.produced=97;a.committed=97;a.failure=None;a.thread=Alive();a.closed=None;a.committed_bytes=0;a.digest=hashlib.sha256();h.audit=a
 return h

class SocketTests(unittest.TestCase):
 def setUp(self):
  self.root=ROOT/('.h12mock-'+os.urandom(3).hex());self.root.mkdir(mode=0o700);I._rings.clear();self.health=fixture_health()
  self.binding={'version':1,'instance':'b'*32,'pid':os.getpid(),'processStart':'MOCK_NO_RUNTIME_ACTOR','guardianSourceSHA256':'c'*64,'healthSourceSHA256':H.source_sha(),'budgetSourceIdentity':'d'*64,'budgetRoot':str(self.root),'evidenceRoot':str(self.root)}
  (self.root/'launch.json').write_text(json.dumps({'healthBinding':self.binding,'guardianPID':os.getpid(),'guardianProcessStart':self.binding['processStart']}))
  self.server=H.HealthServer(self.root,self.health,self.binding);self.server.start();self.client=H.GuardianClient(self.root,'c'*64,allow_mock=True)
 def tearDown(self):
  self.server.close();shutil.rmtree(self.root);I._rings.clear()
 def decoded(self):
  self.server.close();return I.decode(self.client.trace.export()),I.decode(self.server.trace.export())
 @contextlib.contextmanager
 def inject(self,code,*,cpu=False,fail=False,role='server'):
  original=S.span;seen=[]
  @contextlib.contextmanager
  def instrument(record,name):
   with original(record,name):
    selected=record is not None and record.ring.role==role and name==code and not seen
    if selected:
     seen.append(True)
     if fail:
      record.fault('injected_stage')
     elif cpu:
      end=time.monotonic()+.13
      while time.monotonic()<end:pass
     else:time.sleep(.13)
    yield
  with patch.object(S,'span',instrument),patch.object(H,'health_span',instrument):yield seen
 def test_baseline_double_snapshot_and_exact_wire(self):
  self.assertTrue(self.client()['alive']);c,s=self.decoded();row=s['rows'][-1]
  self.assertEqual([r['stage']for r in row['auxiliaryStages']].count('snapshot'),2)
  self.assertEqual([r['stage']for r in row['auxiliaryStages']].count('failure_check'),2)
  self.assertEqual(I.correlate(c,s)[0]['status'],'EXACT_NONCE_AND_RAW_BYTES_JOINED')
  self.assertTrue(c['rows'][-1]['flags']['accepted']);self.assertEqual(I.SLOTS,8);self.assertEqual(I.META,1024);self.assertEqual(I.MAX_FILE,49152)
 def delayed(self,stage,*,cpu=False):
  with self.inject(stage,cpu=cpu)as seen:
   with self.assertRaises((TimeoutError,RuntimeError)):self.client()
   self.assertTrue(seen);time.sleep(.16)
  c,s=self.decoded();self.assertFalse(c['rows'][-1]['flags']['accepted'])
  rows=[r for r in s['rows'][-1]['auxiliaryStages']if r['stage']==stage];self.assertTrue(any(r['wallUs']>=120000 for r in rows))
  if cpu:self.assertTrue(any(r['threadCPUUs']>=50000 for r in rows))
 def test_audit_lock_wait(self):self.delayed('audit_wait')
 def test_check_delay(self):self.delayed('check')
 def test_snapshot_delay(self):self.delayed('snapshot')
 def test_encode_delay(self):self.delayed('encode')
 def test_cpu_lock_hold(self):self.delayed('audit_hold',cpu=True)
 def test_accept_return_delay(self):
  underlying=self.server.socket
  class DelayedAccept:
   def accept(self):
    sock,addr=underlying.accept();time.sleep(.13);return sock,addr
   def close(self):return underlying.close()
  # Stop the initial idle accept by letting its unchanged100ms timeout elapse.
  self.server.socket=DelayedAccept()
  time.sleep(.11)
  with self.assertRaises(TimeoutError):self.client()
  time.sleep(.16);c,s=self.decoded();a=[x for x in s['rows'][-1]['auxiliaryStages']if x['stage']=='accept'][0];self.assertGreaterEqual(a['wallUs'],120000)
 def test_client_exception_and_close_do_not_erase_timeout(self):
  with self.inject('encode'):
   with self.inject('client_exception',role='client'):
    with self.assertRaises(TimeoutError):self.client()
  c,s=self.decoded();stages={x['stage']:x for x in c['rows'][-1]['auxiliaryStages']};self.assertGreaterEqual(stages['client_exception']['wallUs'],120000);self.assertIn('client_socket',stages);self.assertIn('client_finalize',stages)
 def test_client_finalize_recorder_failure_revokes_acceptance(self):
  original=S.Stages.append
  def late(aux,code,*args):
   if code=='client_finalize':raise RuntimeError('AFTER_TRACE_FINISH')
   return original(aux,code,*args)
  with patch.object(S.Stages,'append',late):
   with self.assertRaisesRegex(RuntimeError,'RECORDER'):self.client()
  c,s=self.decoded();self.assertFalse(c['rows'][-1]['flags']['accepted']);self.assertTrue(c['rows'][-1]['flags']['recorder_failed']);self.assertEqual(c['header']['firstFailedSequence'],c['rows'][-1]['metadata']['s'])
 def test_late_finalize_fault_preserves_primary_timeout(self):
  original=S.Stages.append
  def late(aux,code,*args):
   if code=='client_finalize':raise RuntimeError('AFTER_TRACE_FINISH')
   return original(aux,code,*args)
  with self.inject('encode'),patch.object(S.Stages,'append',late):
   with self.assertRaises(TimeoutError):self.client()
  c,s=self.decoded();self.assertTrue(c['rows'][-1]['flags']['timeout']);self.assertTrue(c['rows'][-1]['flags']['recorder_failed'])
 def test_postsend_recorder_fault_preserves_delivery_boundary(self):
  original=S.Stages.append
  def late(aux,code,*args):
   if code=='send':raise RuntimeError('AFTER_SENDALL_RETURNED')
   return original(aux,code,*args)
  with patch.object(S.Stages,'append',late):
   # Data can already be delivered before server finalization faults. This is
   # diagnostic failure, not proof that client health acceptance was revoked.
   try:self.client()
   except RuntimeError:pass
   time.sleep(.03)
  c,s=self.decoded();self.assertFalse(s['rows'][-1]['flags']['accepted']);self.assertIsNotNone(self.server.failure);self.assertIsNotNone(self.health.failure)

class CodecTests(unittest.TestCase):
 def test_maximum_counter_contradictions_rejected(self):
  ring=I.TraceRing('client',{},'mock',(1,2),candidate='e'*64);r=ring.begin('f'*32,'root-client');base=time.monotonic_ns()-10000;r.mark('begin',base);r.mark('exchange_end',base+5000);ring.finish(r);raw=ring.export();magic,n=I.FILE.unpack_from(raw);h=json.loads(raw[I.FILE.size:I.FILE.size+n]);tail=raw[I.FILE.size+n:]
  for change in('server','missing','lower'):
   v=copy.deepcopy(h)
   if change=='server':v['role']='server'
   elif change=='missing':v['completedExchangeMaximum']=None
   else:v['completedExchangeMaximum']['elapsedNs']=1
   encoded=I.canonical(v)
   with self.assertRaises(ValueError):I.decode(I.FILE.pack(magic,len(encoded))+encoded+tail)
 def test_maximum_counter_explicitly_not_raw_replayed_after_overwrite(self):
  ring=I.TraceRing('client',{},'mock',(1,2),candidate='e'*64)
  for n in range(12):
   r=ring.begin('f'*32,'root-client');base=time.monotonic_ns()-10000;r.mark('begin',base);r.mark('exchange_end',base+(5000 if n==0 else 100));ring.finish(r)
  d=I.decode(ring.export());self.assertEqual(d['header']['completedExchangeMaximum']['sequence'],1);self.assertFalse(d['header']['completedExchangeMaximum']['rawRetained']);self.assertEqual(len(d['rows']),8)
 def test_aux_strict_clock_types_and_reconstructed_range(self):
  for end in(True,1.5):
   with self.assertRaises(ValueError):S.Stages().append('check',0,end,0)
  for base,start,wall in((1,-1,0),(2**63-1,0,1)):
   raw=S.TIME.pack(*([0]*18))+bytes([1])+S.ROW.pack(0,start,wall,0)
   with self.assertRaises(ValueError):S.unpack(base,base64.b85encode(zlib.compress(raw)).decode())
 def test_compression_bomb_trailing_and_unknown_stage_rejected(self):
  for data in(zlib.compress(b'X'*(S.MAX_RAW+1)),zlib.compress(b'\0'*(S.TIME.size+1))+b'junk'):
   with self.assertRaises(ValueError):S.unpack(1,base64.b85encode(data).decode())
  raw=S.TIME.pack(*([0]*18))+bytes([1])+S.ROW.pack(255,0,0,0)
  with self.assertRaises(ValueError):S.unpack(1,base64.b85encode(zlib.compress(raw)).decode())
 def test_aux_overflow_is_visible_and_primary_survives(self):
  ring=I.TraceRing('client',{},'mock',(1,2),candidate='e'*64);r=ring.begin('f'*32,'root-client');r.mark('begin')
  for _ in range(S.LIMIT):r.slot.aux.append('check',1000,2000,1000)
  with S.span(r,'check'):pass
  primary=TimeoutError('ORIGINAL_TIMEOUT');ring.finish(r,primary)
  self.assertIn('aux_finish',ring.recorder_error);self.assertTrue(ring.frozen);self.assertTrue(r.flags&(1<<I.FLAGS.index('recorder_failed')));self.assertTrue(r.flags&(1<<I.FLAGS.index('timeout')))
 def test_worst_width_finite_export(self):
  rng=random.Random(12)
  for _ in range(200):
   ring=I.TraceRing('server',{},'mock',(1,2),candidate='f'*64);r=ring.begin('f'*32,'guardian-server');base=2**62;r.mark('begin',base);r.peer=2**31
   r.slot.times[:]=[base+rng.randrange(1_000_000)for _ in I.TIMES];r.slot.times[0]=base
   for i in range(S.LIMIT):r.slot.aux.append(S.CODES[i%len(S.CODES)],base+rng.randrange(1_000_000_000),base+2_000_000_000,rng.randrange(1_000_000_000))
   r.capture('request',b'q'*I.REQUEST);r.capture('response',b'r'*I.RESPONSE);r.slot.error='Z'*192;r.slot.flags=(1<<len(I.FLAGS))-1;r.slot.outbound_lengths=[8192,8192];r.slot.active=False
   self.assertLessEqual(len(ring.export()),I.MAX_FILE)

if __name__=='__main__':unittest.main()
