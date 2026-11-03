"""Isolated causal socket prototype. NOT production, SDK or health authority.
Both variants use frozen primitives. A warm channel removes connection churn,
but cannot remove request-ready scheduling or live kernel credential waits.
"""
from pathlib import Path
import contextlib,copy,hashlib,json,os,selectors,socket,stat,sys,threading,time
from types import SimpleNamespace as NS
ROOT=Path(__file__).resolve().parents[4]
CANDIDATE='8ab57d3a8ab128a6745172e0d0a741e545e721f2b2bb5c4211bcfbe67521092c'
SOURCE=ROOT/'evidence/nativejournal17/candidates'/CANDIDATE/'source'
os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_SHA256=CANDIDATE,PYTHONDONTWRITEBYTECODE='1');sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(ROOT)]
from aeris_runtime import host_health as H,ipc_trace10 as IPC
from aeris_runtime.stage_trace import StageTrace
GUARD_NS=100_000_000;MAX_PEERS=4

class Alive:
 def is_alive(self):return True
class Budget:
 mock=True
 def charge_ephemeral_socket(self,*a):pass
 def publication(self):return contextlib.nullcontext()

def fixture_health():
 q=ROOT/'evidence/betarc01/m1101';l=json.loads((q/'guardian/launch.json').read_bytes());v=IPC.decode((q/'guardian/hosthealth-ipc-server.bin').read_bytes(),expected_candidate=CANDIDATE,expected_binding=l['healthBinding']);dto=copy.deepcopy(v['rows'][-1]['responseParsed'])
 h=H.HostHealth.__new__(H.HostHealth);h.state_lock=threading.RLock();h.guard_lock=threading.RLock();h.stop_event=threading.Event();h.failure=None;h.inventory_inflight=None;h.prime=True;h.closed=None;h.managed_closing=False;h.threads=[Alive(),Alive(),Alive()];h.power_worker=NS(check_alive=lambda:None);h.power_trace=StageTrace();h.budget=Budget();h.owner='guardian';h.rows=1;h.power_rows=2;h.inventory_rows=1;h.row_credits=dto['rowCredits']['reservation']
 a=H.AuditQueue.__new__(H.AuditQueue);a.trace=StageTrace();a.lock=threading.RLock();a.produced=97;a.committed=97;a.failure=None;a.thread=Alive();a.closed=None;a.committed_bytes=0;a.digest=hashlib.sha256();h.audit=a
 original=h.check
 def check(n=None,*,trace=None):
  # Explicit typed MOCK observations, not real disk/power/inventory samples.
  now=time.monotonic_ns();h.latest={**dto['disk'],'hostNs':now,'completedHostNs':now};h.power={**dto['power'],'queryStartedHostNs':now,'queryCompletedHostNs':now};h.inventory_latest={**dto['inventory'],'startedHostNs':now,'completedHostNs':now}
  return original(n,trace=trace)
 h.check=check;check();return h

class WarmServer(H.HealthServer):
 """One bounded selector thread; no per-peer worker or process.
 Idle peers own no receive loop. Partial request deadline starts on first byte.
 Only one request/response in flight per peer; pipelining refuses.
 """
 def __init__(self,*a,**k):super().__init__(*a,**k);self.maxPeers=0;self.rejectedCapacity=0;self.completed=0;self.peerQueries=0;self.requestErrors=[]
 def _run(self):
  selector=selectors.DefaultSelector();peers={};self.socket.setblocking(False);selector.register(self.socket,selectors.EVENT_READ,None)
  def drop(s,error=None):
   st=peers.pop(s,None)
   try:selector.unregister(s)
   except KeyError:pass
   s.close()
   if st and st['record']is not None:
    if error is not None:self.requestErrors.append(type(error).__name__)
    self.trace.finish(st['record'],error)
  def fresh():return{'request':bytearray(),'response':None,'sent':0,'record':None,'first':None,'peer':None}
  try:
   while not self.done.is_set():
    for key,mask in selector.select(.005):
     if key.fileobj is self.socket:
      try:s,_=self.socket.accept()
      except BlockingIOError:continue
      if len(peers)>=MAX_PEERS:self.rejectedCapacity+=1;s.close();continue
      s.setblocking(False);peers[s]=fresh();self.maxPeers=max(self.maxPeers,len(peers));selector.register(s,selectors.EVENT_READ,True);continue
     s=key.fileobj;st=peers.get(s)
     if st is None:continue
     try:
      if mask&selectors.EVENT_READ:
       if st['record']is None:
        st['first']=time.monotonic_ns();st['record']=self.trace.begin(None,'warm-mock-server');st['record'].mark('begin',st['first']);st['record'].mark('peer_begin')
       rec=st['record'];actual=H.peer_pid(s);self.peerQueries+=1
       if st['peer']is not None and st['peer']!=actual:raise ValueError('EXPERIMENT_CHANGED_PEER_DURING_PARTIAL_REQUEST')
       st['peer']=actual;rec.peer=actual
       if not st['request']:rec.mark('peer_end')
       try:b=s.recv(257-len(st['request']))
       except BlockingIOError:continue
       rec.receive('request',b,time.monotonic_ns())
       if not b:raise ValueError('HOST_HEALTH_INCOMPLETE_IPC')
       st['request'].extend(b)
       if len(st['request'])>256:raise ValueError('HOST_HEALTH_IPC_BOUND')
       if b'\n'in st['request']:
        raw=bytes(st['request']);rec.mark('recv_end');rec.mark('parse_begin')
        try:q=H._strict(raw)
        finally:rec.mark('parse_end')
        if raw.count(b'\n')!=1 or not raw.endswith(b'\n')or type(q)is not dict or set(q)!={'challenge','instance'}or not H._hex(q.get('challenge'),32)or q.get('instance')!=self.binding['instance']:raise ValueError('HOST_HEALTH_CHALLENGE_BINDING')
        rec.nonce=q['challenge'];rec.flag('request_complete');rec.flag('parsed');self.health.check(trace=rec);value={**self.binding,**self.health.snapshot(trace=rec),'challenge':q['challenge'],'responseHostNs':time.monotonic_ns()}
        with H.health_span(rec,'encode'):body=H._json(value)
        if len(body)>4096:raise ValueError('HOST_HEALTH_RESPONSE_BOUND')
        rec.capture('response',body,intended=True);rec.slot.outbound_lengths.append(len(body));st['response']=body;selector.modify(s,selectors.EVENT_WRITE,True)
      if s in peers and mask&selectors.EVENT_WRITE:
       rec=st['record'];body=st['response']
       if rec.slot.times[IPC.TIMES.index('send_begin')]is None:rec.mark('send_begin')
       try:
        with H.health_span(rec,'send'):n=s.send(body[st['sent']:])
       except BlockingIOError:continue
       if n<=0:raise ValueError('EXPERIMENT_NO_SEND_PROGRESS')
       st['sent']+=n
       if st['sent']==len(body):
        rec.mark('send_end');rec.mark('exchange_end');rec.flag('send_success');rec.flag('accepted');self.trace.finish(rec);self.completed+=1;peers[s]=fresh();selector.modify(s,selectors.EVENT_READ,True)
     except Exception as error:drop(s,error)
    now=time.monotonic_ns()
    for s,st in tuple(peers.items()):
     if st['first']is not None and now-st['first']>=GUARD_NS:drop(s,TimeoutError('EXPERIMENT_PARTIAL_OR_REPLY_DEADLINE100MS'))
  except BaseException as error:self.failure=error
  finally:
   for s in tuple(peers):drop(s,RuntimeError('EXPERIMENT_MANAGED_CLOSE_INFLIGHT'))
   selector.close()

class WarmClient(H.GuardianClient):
 """Same live source/path/inode/PID/schema/nonce guards; NO cached peer PID."""
 def __init__(self,*a,**k):super().__init__(*a,**k);self.channel=None;self.connections=0;self.closed=False;self.failure=None
 def __call__(self):
  if self.closed or self.failure is not None:raise RuntimeError('EXPERIMENT_CHANNEL_LATCHED_NO_RECONNECT')
  b=self.binding;os.kill(b['pid'],0)
  if self.root.resolve()!=self.root or any(p.is_symlink()for p in[self.root,*self.root.parents]):raise RuntimeError('HOST_HEALTH_PRIVATE_ROOT_NO_ALIAS')
  rootstat=self.root.lstat();st=self.path.lstat()
  if(st.st_dev,st.st_ino)!=self.socket_identity:raise RuntimeError('HOST_HEALTH_ENDPOINT_INODE_REPLACED')
  if not stat.S_ISDIR(rootstat.st_mode)or rootstat.st_uid!=os.geteuid()or stat.S_IMODE(rootstat.st_mode)!=0o700 or not stat.S_ISSOCK(st.st_mode)or st.st_uid!=os.geteuid()or stat.S_IMODE(st.st_mode)!=0o600:raise RuntimeError('HOST_HEALTH_PRIVATE_ENDPOINT')
  challenge=H.secrets.token_hex(16);record=self.trace.begin(challenge,'warm-mock-client');primary=None;value=None;started=time.monotonic_ns();record.mark('begin',started)
  try:
   if self.channel is None:
    self.channel=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);self.channel.settimeout(.1);record.mark('connect_begin');self.channel.connect(str(self.path));self.connections+=1;record.mark('connect_end')
   s=self.channel;record.mark('peer_begin');actual=H.peer_pid(s);record.peer=actual;record.mark('peer_end')
   if actual!=b['pid']:raise RuntimeError('HOST_HEALTH_KERNEL_PID_BINDING')
   request=H._json({'challenge':challenge,'instance':b['instance']});record.capture('request',request,intended=True);record.slot.outbound_lengths.append(len(request));record.mark('send_begin');s.sendall(request);record.mark('send_end');record.flag('send_success');record.flag('request_complete')
   with H.health_span(record,'client_receive'):value=H._receive(s,4096,record,'response')
   ended=time.monotonic_ns();record.mark('exchange_end',ended);record.mark('schema_begin')
   try:H._health_schema(value)
   finally:record.mark('schema_end')
   record.flag('schema');record.mark('validate_begin')
   if ended-started>GUARD_NS or value.get('challenge')!=challenge or any(value.get(k)!=v for k,v in b.items()):raise RuntimeError('HOST_HEALTH_FRESH_RESPONSE_BINDING')
   if value.get('mockOnly')is True and not self.allow_mock:raise RuntimeError('HOST_HEALTH_MOCK_CANNOT_ADMIT_ACTORS')
   if value.get('failure')is not None or not value.get('samplerAlive')or value.get('closed')or not value.get('primed')or not 0<=ended-value.get('hostNs',-H.FRESH_NS)<=H.FRESH_NS or not started<=value.get('responseHostNs',-1)<=ended or not 0<=ended-value.get('power',{}).get('queryStartedHostNs',-H.FRESH_NS)<=H.FRESH_NS:raise RuntimeError('HOST_HEALTH_ORIGINAL_OBSERVATION_STALE_OR_FAILED')
   if value.get('audit',{}).get('failure')or not value.get('audit',{}).get('writerAlive'):raise RuntimeError('HOST_HEALTH_AUDIT_FAILURE')
   record.mark('validate_end');record.flag('accepted');return{**value,'alive':True,'closed':False,'sourceVerified':True}
  except BaseException as error:primary=error;self.failure=error;self.close();raise
  finally:self.trace.finish(record,primary)
 def close(self):
  self.closed=True
  if self.channel is not None:self.channel.close();self.channel=None

class Client:
 """Experiment admission100ms includes full validation/path/finalization.
 Inner frozen exchange timer and full-call measurements are reported separately.
 """
 def __init__(self,inner):self.inner=inner;self.failed=None;self.closed=False;self.samples=[];self.calls=0
 def __call__(self):
  if self.closed or self.failed is not None:raise RuntimeError('EXPERIMENT_CLIENT_LATCHED_NO_RETRY')
  self.calls+=1;a=time.monotonic_ns();cpu=time.thread_time_ns();error=None
  try:
   value=self.inner()
   if time.monotonic_ns()-a>GUARD_NS:raise TimeoutError('EXPERIMENT_FULL_CALL100MS')
   return value
  except BaseException as e:self.failed=e;error=e;raise
  finally:self.samples.append({'wallNs':time.monotonic_ns()-a,'threadCPUNs':time.thread_time_ns()-cpu,'experimentAccepted':error is None,'error':None if error is None else type(error).__name__})
 def close(self):
  self.closed=True
  if isinstance(self.inner,WarmClient):self.inner.close()

class Fixture:
 def __init__(self,root,variant):
  self.root=Path(root);os.chmod(self.root,0o700);IPC._rings.clear();self.variant=variant;self.health=fixture_health();self.clients=[];self.binding={'version':1,'instance':os.urandom(16).hex(),'pid':os.getpid(),'processStart':'EXPERIMENT_MOCK_NOT_GUARDIAN_ACTOR','guardianSourceSHA256':'c'*64,'healthSourceSHA256':H.source_sha(),'budgetSourceIdentity':'d'*64,'budgetRoot':str(self.root),'evidenceRoot':str(self.root)}
  (self.root/'launch.json').write_bytes(H._json({'healthBinding':self.binding,'guardianPID':os.getpid(),'guardianProcessStart':self.binding['processStart']}));self.server=(H.HealthServer if variant=='ephemeral'else WarmServer)(self.root,self.health,self.binding);self.server.start()
 def client(self):
  c=Client((H.GuardianClient if self.variant=='ephemeral'else WarmClient)(self.root,'c'*64,allow_mock=True));self.clients.append(c);return c
 def close(self):
  for c in self.clients:c.close()
  try:self.server.close()
  except RuntimeError as error:
   if str(error)!=getattr(self,'expectedCloseError',None):raise
   self.observedExpectedCloseError=str(error)
  finally:
   assert not self.server.thread.is_alive();IPC._rings.clear()
  assert self.server.failure is None
