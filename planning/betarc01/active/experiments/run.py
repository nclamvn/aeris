"""Bounded real Unix MOCK A/B. No SDK/AP/browser/production mutation."""
from pathlib import Path
import contextlib,hashlib,json,os,platform,shutil,socket,statistics,tempfile,threading,time
from unittest.mock import patch
import channel as C
START=time.monotonic();DEADLINE=START+45;HERE=Path(__file__).resolve().parent
ORIGINAL_PEER=C.H.peer_pid;ORIGINAL_JSON=C.H._json

def budget():
 if time.monotonic()>DEADLINE:raise RuntimeError('EXPERIMENT45S_TOTAL_BOUND')
@contextlib.contextmanager
def fixture(variant):
 budget()
 with tempfile.TemporaryDirectory(prefix='s',dir=HERE)as tmp:
  f=C.Fixture(tmp,variant)
  try:yield f
  finally:f.close()

def percent(values,p):
 values=sorted(values);return values[min(len(values)-1,max(0,int((len(values)-1)*p))) ]if values else None

def summarize(samples):
 walls=[x['wallNs']for x in samples];cpus=[x['threadCPUNs']for x in samples]
 return {'samples':len(samples),'failures':sum(not x['experimentAccepted']for x in samples),'wallNs':{'p50':percent(walls,.5),'p95':percent(walls,.95),'p99':percent(walls,.99),'max':max(walls,default=None)},'threadCPUNs':{'p50':percent(cpus,.5),'p95':percent(cpus,.95),'p99':percent(cpus,.99),'max':max(cpus,default=None)}}

def bench(variant,n=100):
 calls={'client':0,'server':0};cost=[]
 def peer(s):
  role='server'if threading.current_thread().name=='aeris-health-readonly'else'client';a=time.monotonic_ns();cpu=time.thread_time_ns();v=ORIGINAL_PEER(s);cost.append({'role':role,'wallNs':time.monotonic_ns()-a,'threadCPUNs':time.thread_time_ns()-cpu});calls[role]+=1;return v
 with fixture(variant)as f,patch.object(C.H,'peer_pid',peer):
  c=f.client()
  for _ in range(n):
   budget()
   try:c()
   except Exception:break # no retry/reconnect after ANY failure
  result={'variant':variant,'rawScalarMeasurements':list(c.samples),'summary':summarize(c.samples),'kernelPeerQueries':calls,'connections':c.inner.connections if variant=='warm'else c.calls,'serverRequests':f.server.trace.total,'serverRecorderFailure':f.server.trace.recorder_error,'clientRecorderFailure':c.inner.trace.recorder_error,'sourceInnerAcceptedTail':sum(bool(r['flags']['accepted'])for r in C.IPC.decode(c.inner.trace.export())['rows']),'peerQueryWallNs':{role:{'p50':percent([x['wallNs']for x in cost if x['role']==role],.5),'max':max([x['wallNs']for x in cost if x['role']==role],default=None)}for role in calls},'mockInputs':'SAME_FROZEN_TYPED_MOCK_SCHEMA_FRESH_SYNTHETIC_OBSERVATIONS_NOT_HOST_HEALTH_AUTHORITY'}
  assert calls['client']>=len(c.samples)and calls['server']>=sum(x['experimentAccepted']for x in c.samples)
  assert result['serverRecorderFailure']is None and result['clientRecorderFailure']is None
  return result

def reject(f,c,operation):
 before=c.calls;error=None
 try:operation()
 except Exception as e:error=type(e).__name__+':'+str(e)
 assert error is not None,'NEGATIVE_WAS_ACCEPTED'
 calls=c.calls
 try:c()
 except Exception:pass
 else:raise AssertionError('AUTOMATIC_RETRY_AFTER_FAILURE')
 assert c.calls==calls,'FAILED_CLIENT_RETRIED'
 return {'error':error,'callsBefore':before,'callsAfter':calls,'noRetryOrReconnect':True}

def negative(variant,kind):
 saved=[]
 def encode(value):
  body=ORIGINAL_JSON(value)
  if 'responseHostNs'in value:
   if kind=='source':return ORIGINAL_JSON({**value,'healthSourceSHA256':'f'*64})
   if kind=='budget':return ORIGINAL_JSON({**value,'budgetSourceIdentity':'f'*64})
   if kind=='instance':return ORIGINAL_JSON({**value,'instance':'f'*32})
   if kind=='nonce':return ORIGINAL_JSON({**value,'challenge':'0'*32})
   if kind=='replay':return saved[0]
   if kind=='EOF':return b''
   if kind=='partial':return b'{'
   if kind=='oversize':return b'x'*4097
   if kind=='late':time.sleep(.12)
  return body
 with fixture(variant)as f:
  c=f.client()
  # Every injected case follows a successful warmup; no failure gets retried.
  value=c();saved.append(ORIGINAL_JSON({k:v for k,v in value.items()if k not in('alive','sourceVerified')}))
  # Original response has closed:false; return wrapper kept that exact field.
  if kind=='PID':
   def wrong(s):return ORIGINAL_PEER(s)+1 if threading.current_thread()is threading.main_thread()else ORIGINAL_PEER(s)
   with patch.object(C.H,'peer_pid',wrong):out=reject(f,c,c)
  elif kind=='endpoint':
   f.expectedCloseError='HOST_HEALTH_ENDPOINT_REPLACED';old=f.root/'health.sock.old';f.server.path.rename(old);replacement=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);replacement.bind(str(f.server.path));replacement.listen(1)
   try:out=reject(f,c,c)
   finally:replacement.close()
  else:
   with patch.object(C.H,'_json',encode):out=reject(f,c,c)
  out.update(variant=variant,kind=kind,scope='EXPLICITLY_INJECTED_ORIGINAL_GUARD_NEGATIVE_NOT_REAL_INCIDENT');return out

def generic_wait_fault(variant):
 counters={'server':0,'client':0};enabled=False
 def delayed(s):
  role='server'if threading.current_thread().name=='aeris-health-readonly'else'client';counters[role]+=1
  if enabled and role=='server':
   time.sleep(.05) # MODEL generic request-ready scheduling, NOT accept syscall
   time.sleep(.06) # MODEL credential wait; actual kernel cause is UNKNOWN
  return ORIGINAL_PEER(s)
 with fixture(variant)as f,patch.object(C.H,'peer_pid',delayed):
  c=f.client();c();enabled=True;out=reject(f,c,c);out.update(variant=variant,injection='SAME_GENERIC_REQUEST_READY50MS_PLUS_LIVE_CREDENTIAL60MS_AFTER_WARMUP_BOTH_VARIANTS',peerQueries=counters,samples=c.samples);return out

def fairness(variant,adversaries=False):
 with fixture(variant)as f:
  raw=[];clients=[f.client(),f.client()];errors=[];barrier=threading.Barrier(3)
  if adversaries:
   for _ in range(2):
    s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.connect(str(f.server.path));raw.append(s)
   raw[1].sendall(b'{') # bounded slow/partial peer; deadline on first byte
   time.sleep(.01)
  def work(c):
   barrier.wait()
   for _ in range(20):
    try:c()
    except Exception as e:errors.append(type(e).__name__+':'+str(e));break
  threads=[threading.Thread(target=work,args=(c,),name='experiment-client-'+str(i))for i,c in enumerate(clients)]
  for t in threads:t.start()
  barrier.wait()
  for t in threads:t.join(timeout=.5)
  for s in raw:s.close()
  assert not any(t.is_alive()for t in threads),'FAIRNESS_UNCLOSED_LOAD_THREAD'
  return {'variant':variant,'idleAndPartialAdversaries':adversaries,'healthySamples':[summarize(c.samples)for c in clients],'errors':errors,'serverMaxPeers':getattr(f.server,'maxPeers',None),'defaultServerThreads':1,'defaultServerExtraProcesses':0,'productionFairnessAccepted':False}

def capacity():
 with fixture('warm')as f:
  peers=[]
  try:
   for _ in range(5):
    s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.settimeout(.15);s.connect(str(f.server.path));peers.append(s)
   time.sleep(.03);assert f.server.maxPeers==4 and f.server.rejectedCapacity>=1
   assert peers[-1].recv(1)==b''
   return {'maxPeers':f.server.maxPeers,'capacityRejected':f.server.rejectedCapacity,'fixedRequestBufferBytesPerPeer':256,'fixedResponseBufferBytesPerPeer':4096,'extraWorkerPerPeer':False}
  finally:
   for s in peers:s.close()

def recorder_fault_equivalence(variant):
 # Adversarial source counterexample, not an optimization/fix demonstration.
 with fixture(variant)as f:
  c=f.client();c();original=f.health.check
  def contaminated(n=None,*,trace=None):
   value=original(n,trace=trace)
   if trace is not None:trace.fault('INJECTED_SERVER_AUX_AFTER_CHECK')
   return value
  accepted=False;error=None
  with patch.object(f.health,'check',contaminated):
   try:c();accepted=True
   except Exception as e:error=type(e).__name__+':'+str(e)
  return {'variant':variant,'injection':'SERVER_RECORDER_FAULT_AFTER_REAL_FROZEN_CHECK','experimentClientAccepted':accepted,'error':error,'serverRecorderFailure':f.server.trace.recorder_error,'guardEquivalencePassed':not accepted,'scope':'EXPLICIT_FAULT_INJECTION_NO_RUNTIME_REPAIR_AUTHORITY'}

def source_state():
 p=C.ROOT/'planning/betarc01/active/BUILDER-HOLD02.json';v=json.loads(p.read_bytes());checked={}
 assert hashlib.sha256(p.read_bytes()).hexdigest()=='c0650540f50d3b875f9f5352ae11587a4511f56069c54ce111146ad4751e1e76'
 for n,d in v['sourceFiles'].items():
  raw=(C.ROOT/'planning/betarc01/active/source'/n).read_bytes();assert hashlib.sha256(raw).hexdigest()==d['sha256'];checked[n]=d['sha256']
 return checked

def main():
 original=source_state();host={'python':platform.python_version(),'platform':platform.platform(),'pid':os.getpid(),'loadStart':os.getloadavg(),'freeBytesStart':shutil.disk_usage(C.ROOT).free};runs=[]
 # AB then BA mitigates simple ordering bias; no claim of controlled boot load.
 for variant in('ephemeral','warm','warm','ephemeral'):runs.append(bench(variant))
 negatives=[negative(v,k)for v in('ephemeral','warm')for k in('source','budget','instance','PID','nonce','replay','endpoint','EOF','partial','oversize','late')]
 injected=[generic_wait_fault(v)for v in('ephemeral','warm')]
 fair=[fairness(v,a)for a in(False,True)for v in('ephemeral','warm')];cap=capacity();counterexamples=[recorder_fault_equivalence(v)for v in('ephemeral','warm')];budget();assert source_state()==original
 host.update(loadEnd=os.getloadavg(),freeBytesEnd=shutil.disk_usage(C.ROOT).free);medians={v:statistics.median([x['summary']['wallNs']['p50']for x in runs if x['variant']==v])for v in('ephemeral','warm')};reduction=1-medians['warm']/medians['ephemeral']
 result={'format':'aeris-bounded-guardian-channel-causal-prototype','version':1,'scope':'REAL_UNIX_MOCK_ONLY_NOT_SDK_BETA_OR_CAUSAL_REPAIR','sourceCandidate':C.CANDIDATE,'host':host,'elapsedSeconds':time.monotonic()-START,'runs':runs,'pairedOrder':['ephemeral','warm','warm','ephemeral'],'medianP50WallReductionFraction':reduction,'negatives':negatives,'sameGenericFaultBothReject':injected,'fairness':fair,'capacity':cap,'adversarialRecorderEquivalence':counterexamples,'guardEquivalencePassed':all(x['guardEquivalencePassed']for x in counterexamples),'knownPrototypeGaps':['MISSING_ORIGINAL_PRE_SEND_RECORDER_FAULT_VETO','INNER_FINALIZER_FAILURE_DOES_NOT_LATCH_CLOSE_WITHOUT_OUTER_WRAPPER','REQUEST_ERROR_DIAGNOSTIC_LIST_NOT_INTRINSICALLY_BOUNDED'],'guardScope':'FROZEN_INNER100MS_EXCHANGE_TIMER_PRESERVED; SAME_EXTERNAL_EXPERIMENT100MS_FULL_CALL_INCLUDING_VALIDATION; NOT_PRODUCTION_CHANGE','mechanism':'REMOVES_PER_REQUEST_CONNECTION_AND_ACCEPT_LIFECYCLE_ONLY; DOES_NOT_REMOVE_KERNEL_PID_OR_REQUEST_READY_WAKEUP','verdict':'REJECT_PRODUCTION_GUARD_EQUIVALENCE_FAILED; SYNTHETIC_ONLY_OR_SMALL_LATENCY_GAIN_DOES_NOT_JUSTIFY_PROTOCOL_COMPLEXITY','rootCauseFixed':False,'actualRuntimeActors':0,'SDKRetryAuthorized':False,'sourceHOLD02Unchanged':True,'newDependencies':0,'fixturesRemaining':[p.name for p in HERE.glob('s*')if p.is_dir()]};assert not result['fixturesRemaining'];p=HERE/'RESULT01.json';assert not p.exists();p.write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps({'report':str(p.relative_to(C.ROOT)),'elapsedSeconds':result['elapsedSeconds'],'medianP50WallReductionFraction':reduction,'runs':[{k:v for k,v in x.items()if k!='rawScalarMeasurements'}for x in runs],'fairness':fair,'recorderEquivalence':counterexamples,'verdict':result['verdict']}))
if __name__=='__main__':main()
