"""One cross-process ORIGINAL ephemeral Unix component observation.
Mock health cannot admit actors. C-profile intervals are NOT kernel-entry traces.
No production mutation, warm channel, QoS change, CPU stress or automatic retry.
"""
from pathlib import Path
import base64,contextlib,copy,hashlib,json,os,platform,select,socket,stat,subprocess,sys,threading,time
from types import SimpleNamespace as NS
ROOT=Path(__file__).resolve().parents[5];HERE=Path(__file__).resolve().parent
D='8ab57d3a8ab128a6745172e0d0a741e545e721f2b2bb5c4211bcfbe67521092c';SOURCE=ROOT/'evidence/nativejournal17/candidates'/D/'source'
os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_SHA256=D,PYTHONDONTWRITEBYTECODE='1');sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(ROOT)]
from aeris_runtime import host_health as H,ipc_trace10 as I
from aeris_runtime.stage_trace import StageTrace
FIELDS=('sequence','nativeThreadID','socketFD','outerEnterNs','outerEnterCPUNs','cEnterNs','cEnterCPUNs','cExitNs','cExitCPUNs','outerExitNs','outerExitCPUNs','cException')

class Profile:
 def __init__(self):self.rows=[[None]*len(FIELDS)for _ in range(512)];self.count=0;self.local=threading.local();self.failure=None;self.owner=None;self.original=H.peer_pid
 def hook(self,frame,event,arg):
  if event not in('c_call','c_return','c_exception')or getattr(arg,'__name__',None)!='getsockopt':return
  current=getattr(self.local,'current',None)
  if current is None or getattr(arg,'__self__',None)is not current[0]:return
  try:
   row=current[1];at=5 if event=='c_call'else 7;row[at]=time.monotonic_ns();row[at+1]=time.thread_time_ns()
   if event=='c_exception':row[11]=True
  except BaseException as e:self.failure=type(e).__name__+':'+str(e)[:128]
 def peer(self,s):
  if self.count>=512:self.failure='BOUNDED512_OVERFLOW';return self.original(s)
  row=self.rows[self.count];self.count+=1;row[:5]=[self.owner.trace.total,threading.get_native_id(),s.fileno(),time.monotonic_ns(),time.thread_time_ns()];row[11]=False;self.local.current=(s,row)
  try:return self.original(s)
  finally:
   row[9]=time.monotonic_ns();row[10]=time.thread_time_ns();self.local.current=None
 def enable(self):H.peer_pid=self.peer;threading.setprofile(self.hook);sys.setprofile(self.hook)
 def disable(self):sys.setprofile(None);threading.setprofile(None);H.peer_pid=self.original
 def value(self):return {'format':'aeris-filtered-peer-c-boundary-mock-profile','version':1,'pid':os.getpid(),'fields':FIELDS,'rows':self.rows[:self.count],'capacity':512,'failure':self.failure,'capabilityObserved':any(r[5]is not None and r[7]is not None for r in self.rows[:self.count]),'meaning':'CPYTHON_C_CALL_WRAPPER_ENTRY_RETURN_NOT_KERNEL_SYSCALL_BOUNDARIES; WALL_MINUS_CPU_INCLUDES_OS_AND_GIL_WAIT','guardTimersChanged':False,'diagnosticTimeSubtracted':False}

class Alive:
 def is_alive(self):return True
class Budget:
 mock=True
 def charge_ephemeral_socket(self,*a):pass
 def publication(self):return contextlib.nullcontext()

def mock_health():
 root=ROOT/'evidence/betarc01/m1101';launch=json.loads((root/'guardian/launch.json').read_bytes());old=I.decode((root/'guardian/hosthealth-ipc-server.bin').read_bytes(),expected_candidate=D,expected_binding=launch['healthBinding']);dto=copy.deepcopy(old['rows'][-1]['responseParsed'])
 h=H.HostHealth.__new__(H.HostHealth);h.state_lock=threading.RLock();h.guard_lock=threading.RLock();h.stop_event=threading.Event();h.failure=None;h.inventory_inflight=None;h.prime=True;h.closed=None;h.managed_closing=False;h.threads=[Alive(),Alive(),Alive()];h.power_worker=NS(check_alive=lambda:None);h.power_trace=StageTrace();h.budget=Budget();h.owner='guardian';h.rows=1;h.power_rows=2;h.inventory_rows=1;h.row_credits=dto['rowCredits']['reservation']
 a=H.AuditQueue.__new__(H.AuditQueue);a.trace=StageTrace();a.lock=threading.RLock();a.produced=97;a.committed=97;a.failure=None;a.thread=Alive();a.closed=None;a.committed_bytes=0;a.digest=hashlib.sha256();h.audit=a;original=h.check
 def refreshed(n=None,*,trace=None):
  now=time.monotonic_ns();h.latest={**dto['disk'],'hostNs':now,'completedHostNs':now};h.power={**dto['power'],'queryStartedHostNs':now,'queryCompletedHostNs':now};h.inventory_latest={**dto['inventory'],'startedHostNs':now,'completedHostNs':now};return original(n,trace=trace)
 h.check=refreshed;refreshed();return h

def self_sha():return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
def emit(value):
 raw=H._json(value)
 if len(raw)>256*1024:raise RuntimeError('COLD_OUTPUT256K')
 sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()

def server():
 os.chmod(HERE,0o700);assert not(HERE/'health.sock').exists()and not(HERE/'launch.json').exists()
 ps=subprocess.run(['ps','-p',str(os.getpid()),'-o','lstart='],capture_output=True,timeout=2,check=True);assert not ps.stderr
 binding={'version':1,'instance':os.urandom(16).hex(),'pid':os.getpid(),'processStart':ps.stdout.decode().strip(),'guardianSourceSHA256':self_sha(),'healthSourceSHA256':H.source_sha(),'budgetSourceIdentity':hashlib.sha256(b'EXPLICIT_MOCK_BUDGET_NO_ACTOR_ADMISSION').hexdigest(),'budgetRoot':str(HERE),'evidenceRoot':str(HERE)}
 (HERE/'launch.json').write_bytes(H._json({'healthBinding':binding,'guardianPID':os.getpid(),'guardianProcessStart':binding['processStart']}));p=Profile();s=H.HealthServer(HERE,mock_health(),binding);p.owner=s;p.enable();s.start();emit({'status':'READY_MOCK_ONLY','pid':os.getpid(),'binding':binding})
 try:assert sys.stdin.buffer.readline(64)==b'STOP\n'
 finally:s.close();p.disable()
 emit({'status':'ORIGINAL_EPHEMERAL_SERVER_CLOSED_MOCK_ONLY','pid':os.getpid(),'failure':None if s.failure is None else str(s.failure),'profile':p.value(),'ipcBase64':base64.b64encode(s.trace.export()).decode(),'threadStopped':not s.thread.is_alive(),'actorAuthority':False})

def client():
 c=H.GuardianClient(HERE,self_sha(),allow_mock=True);p=Profile();p.owner=c;p.enable();started=time.monotonic_ns();end=started+20_000_000_000;calls=0;accepted=0;error=None;samples=[]
 try:
  while calls<400 and time.monotonic_ns()<end:
   calls+=1;a=time.monotonic_ns();cpu=time.thread_time_ns()
   try:c();accepted+=1
   except BaseException as e:error=type(e).__name__+':'+str(e)[:512];samples.append([calls,a,time.monotonic_ns()-a,time.thread_time_ns()-cpu,False]);break
   samples.append([calls,a,time.monotonic_ns()-a,time.thread_time_ns()-cpu,True]);time.sleep(.05)
 finally:p.disable()
 emit({'status':'MOCK_OBSERVATION_FAILED_NO_RETRY'if error else'MOCK_OBSERVATION_ENDED_NOT_HOST_QUALIFICATION','pid':os.getpid(),'attempted':calls,'accepted':accepted,'failure':error,'startedHostNs':started,'finishedHostNs':time.monotonic_ns(),'profile':p.value(),'ipcBase64':base64.b64encode(c.trace.export()).decode(),'callSamplesFields':['sequence','outerCallStartedNs','outerCallWallNs','outerCallThreadCPUNs','accepted'],'callSamples':samples,'actorAuthority':False,'reconnectedOrRetried':False})

def checked_source():
 hold=ROOT/'planning/betarc01/active/BUILDER-HOLD02.json';assert hashlib.sha256(hold.read_bytes()).hexdigest()=='c0650540f50d3b875f9f5352ae11587a4511f56069c54ce111146ad4751e1e76';v=json.loads(hold.read_bytes())
 for n,d in v['sourceFiles'].items():assert hashlib.sha256((ROOT/'planning/betarc01/active/source'/n).read_bytes()).hexdigest()==d['sha256']
 return {n:hashlib.sha256((SOURCE/'aeris_runtime'/n).read_bytes()).hexdigest()for n in('host_health.py','ipc_trace10.py','health_stage_h12.py')}

def close_owned(process,deadline):
 try:return process.communicate(timeout=max(.05,deadline-time.monotonic()))
 except subprocess.TimeoutExpired:
  process.terminate()
  try:return process.communicate(timeout=1)
  except subprocess.TimeoutExpired:process.kill();return process.communicate(timeout=1)

def summary_profile(profile):
 out=[]
 for row in profile['rows']:
  q=dict(zip(FIELDS,row));c_complete=q['cEnterNs']is not None and q['cExitNs']is not None
  out.append({'sequence':q['sequence'],'outerEnterNs':q['outerEnterNs'],'outerWallNs':q['outerExitNs']-q['outerEnterNs'],'outerThreadCPUNs':q['outerExitCPUNs']-q['outerEnterCPUNs'],'preCWallNs':None if not c_complete else q['cEnterNs']-q['outerEnterNs'],'CWrapperWallNs':None if not c_complete else q['cExitNs']-q['cEnterNs'],'CWrapperThreadCPUNs':None if not c_complete else q['cExitCPUNs']-q['cEnterCPUNs'],'postCWallNs':None if not c_complete else q['outerExitNs']-q['cExitNs'],'CException':q['cException']})
 return out

def supervisor():
 assert not(HERE/'RESULT01.json').exists()and not(HERE/'health.sock').exists()and not(HERE/'launch.json').exists(),'ONE_NEW_OBSERVATION_NO_RETRY';before=checked_source();began=time.monotonic();deadline=began+30;host={'loadStart':os.getloadavg(),'python':sys.version,'platform':platform.platform(),'executable':sys.executable,'pid':os.getpid(),'mockHealth':True};env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'};s=None;c=None;records={};primary=None
 try:
  s=subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),'server'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
  ready,_,_=select.select([s.stdout],[],[],min(3,max(0,deadline-time.monotonic())))
  if not ready:raise RuntimeError('MOCK_SERVER_READY3S')
  raw=s.stdout.readline(4097);assert len(raw)<=4096;records['readyRaw']=raw;ready=json.loads(raw);assert ready['pid']==s.pid
  c=subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),'client'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env);co,ce=close_owned(c,deadline-3);records['clientOut']=co;records['clientErr']=ce;assert len(co)<=256*1024 and len(ce)<=16384
 except BaseException as error:primary=type(error).__name__+':'+str(error)[:512]
 finally:
  if s is not None:
   try:s.stdin.write(b'STOP\n');s.stdin.flush();s.stdin.close();s.stdin=None
   except(BrokenPipeError,OSError):pass
   so,se=close_owned(s,deadline);records['serverOut']=so;records['serverErr']=se
 for name,raw in records.items():(HERE/(name+'.raw')).write_bytes(raw)
 if primary is not None or c is None or s.returncode!=0 or c.returncode!=0 or records.get('clientErr')or records.get('serverErr'):
  result={'status':'MOCK_SETUP_OR_CLOSURE_FAILED_UNKNOWN_NO_RETRY','primary':primary,'serverExit':None if s is None else s.returncode,'clientExit':None if c is None else c.returncode,'capturedBytes':{k:len(v)for k,v in records.items()},'SDKRetryAuthorized':False,'runtimeSeconds':time.monotonic()-began};(HERE/'RESULT01.json').write_bytes(H._json(result));print(json.dumps(result));return
 cr=json.loads(records['clientOut']);sr=json.loads(records['serverOut']);launch=json.loads((HERE/'launch.json').read_bytes());assert cr['pid']==c.pid and sr['pid']==s.pid and s.pid!=c.pid and sr['threadStopped']and not(HERE/'health.sock').exists()
 decoded={};metrics={}
 for name,value in(('client',cr),('server',sr)):
  raw=base64.b64decode(value.pop('ipcBase64'),validate=True);(HERE/(name+'-ipc.bin')).write_bytes(raw);decoded[name]=I.decode(raw,expected_candidate=D,expected_binding=launch['healthBinding']);assert decoded[name]['header']['pid']==value['pid'];profile=value.pop('profile');(HERE/(name+'-profile.json')).write_bytes(H._json(profile));metrics[name]=summary_profile(profile);assert all(row['metadata']['p']==(s.pid if name=='client'else c.pid)for row in decoded[name]['rows'])
 assert checked_source()==before;host['loadEnd']=os.getloadavg();failed=cr['failure']is not None
 result={'format':'aeris-cross-process-original-ephemeral-C-boundary-diagnostic','version':1,'status':'ORIGINAL_COMPONENT_FAILURE_CAUSE_NOT_AUTOMATICALLY_PROVEN'if failed else'NO_REPRODUCTION_UNKNOWN_NOT_HOST_CLEARANCE','host':host,'runtimeSeconds':time.monotonic()-began,'sourceCandidate':D,'frozenSourceSHA256':before,'experimentCodeSHA256':self_sha(),'server':sr,'client':cr,'metrics':metrics,'rawTraceSummaries':{name:{'header':v['header'],'retainedSequences':[q['metadata']['s']for q in v['rows']]}for name,v in decoded.items()},'sameOriginalTimerBoundary':True,'perRequestKernelPIDCached':False,'diagnosticTimeSubtracted':False,'hotDiagnosticFileWrites':0,'mockHealthCannotAdmitActors':True,'actualSDKAPVideoOrFlightActors':0,'kernelVsOSVsGIL':'UNKNOWN_C_PROFILE_WRAPPER_IS_NOT_KERNEL_ENTRY_EXIT','SDKRetryAuthorized':False,'productionFixProven':False,'allChildrenExited':True,'endpointRemoved':True,'retries':0};(HERE/'RESULT01.json').write_bytes(H._json(result));print(json.dumps({'status':result['status'],'requests':cr['attempted'],'accepted':cr['accepted'],'failure':cr['failure'],'runtimeSeconds':result['runtimeSeconds'],'serverPID':s.pid,'clientPID':c.pid}))

if __name__=='__main__':
 if len(sys.argv)==1:supervisor()
 elif sys.argv[1]=='server':server()
 elif sys.argv[1]=='client':client()
 else:raise SystemExit('ROLE_UNKNOWN')
