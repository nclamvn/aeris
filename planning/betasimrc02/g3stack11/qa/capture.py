"""Observe the exact frozen STORE10 join30 failure before fixture cleanup.

This process creates no product actors. The only seam supplies original mock
OS arrivals; wrappers observe the original methods and unchanged timeouts.
"""
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout,redirect_stderr
import argparse,base64,hashlib,io,json,os,sys,tempfile,threading,time,traceback,unittest

ROOT=Path(__file__).resolve().parents[4]
BASE=ROOT/'planning/betasimrc02/g3store10'
HERE=Path(__file__).resolve().parent
MANIFEST_SHA='f2584be6621e763b30c48ea0d842fb44a4e404f82f884f8da60c780b331d0bb0'
PINS_SHA='b1220e81f300afec79f690a8fb718252152a59a75f3284c271afac4380bd2600'
TEST_SHA='f4c35d55d0feb09f7824500ea291340f87f0184585253763abb0f27aee60e6ab'
FIXTURE_SHA='0ae127ee71cfdaf810c5748fb0805cc6fb80495e2e6289de94d93f8cf2f5dccc'
METHOD='test_genuine_stream_writer_full330_and900_schedules_and_original_cold_semantics'
MAX_STDOUT=65536

class BoundedText(io.TextIOBase):
 """Count/hash every fixture text byte, retain only an explicit finite prefix."""
 def __init__(self,maximum):self.maximum=maximum;self.prefix=bytearray();self.count=0;self.digest=hashlib.sha256();self.lock=threading.Lock()
 @property
 def encoding(self):return 'utf-8'
 def writable(self):return True
 def write(self,text):
  if type(text)is not str:raise TypeError('STACK11_TEXT_CAPTURE_EXPECTS_STR')
  raw=text.encode('utf-8','backslashreplace')
  with self.lock:
   self.count+=len(raw);self.digest.update(raw);room=self.maximum-len(self.prefix)
   if room>0:self.prefix.extend(raw[:room])
  return len(text)
 def summary(self):
  with self.lock:return {'observedBytes':self.count,'observedSHA256':self.digest.hexdigest(),'retainedPrefixBytes':len(self.prefix),'retainedPrefixSHA256':sha(self.prefix),'prefixBase64':base64.b64encode(self.prefix).decode(),'captureComplete':self.count==len(self.prefix),'encoding':'UTF8_BACKSLASHREPLACE_TEXT_NOT_OS_PIPE_CAPTURE'}

def bounded_json(report):
 """The final summary itself must fit, even if original failure text is huge."""
 raw=json.dumps(report,sort_keys=True,separators=(',',':')).encode()
 if len(raw)+1<=MAX_STDOUT:return raw
 primary=''.join(report.get('originalFailures',[])[:1]+report.get('originalErrors',[])[:1]).encode('utf-8','backslashreplace')
 prefix=primary[:2048]
 summary={'format':'aeris-stack11-observational-capture','version':2,'runID':str(report.get('runID',''))[:64],
  'reportTooLarge':True,'originalReportBytes':len(raw),'originalReportSHA256':sha(raw),
  'testPassed':report.get('testPassed')is True,'captureComplete':False,
  'originalPrimaryBytes':len(primary),'originalPrimarySHA256':sha(primary),
  'retainedPrimaryPrefixBytes':len(prefix),'primaryPrefixBase64':base64.b64encode(prefix).decode(),
  'scope':'BOUNDED_INCOMPLETE_QA_OBSERVATION_NOT_NATURAL_TIMEOUT_REPROOF'}
 result=json.dumps(summary,sort_keys=True,separators=(',',':')).encode()
 if len(result)+1>MAX_STDOUT:raise ValueError('STACK11_FIXED_SUMMARY_BOUND_DEFECT')
 return result

def sha(raw):return hashlib.sha256(raw).hexdigest()
def error(e):return type(e).__name__+':'+str(e)
def number(v):return {'value':v,'hex':v.hex()}if type(v)is float else v
def source_identity():
 path=BASE/'source-manifest-revision01.json';raw=path.read_bytes()
 if sha(raw)!=MANIFEST_SHA:raise ValueError('STACK11_FROZEN_MANIFEST_SHA')
 source=BASE/'runtime/source';manifest=json.loads(raw)
 for rel,expected in manifest['sourceSHA256'].items():
  p=source/rel
  if p.is_symlink()or not p.is_file()or sha(p.read_bytes())!=expected:raise ValueError('STACK11_SOURCE_PIN:'+rel)
 pins=source/'aeris_runtime/assets/pipeline-writer-pins.json'
 if sha(pins.read_bytes())!=PINS_SHA:raise ValueError('STACK11_FROZEN_PINS_SHA')
 test_sha=sha((BASE/'qa/test_audit_writer.py').read_bytes());fixture_sha=sha((BASE/'qa/stream_fixture.py').read_bytes())
 if test_sha!=TEST_SHA:raise ValueError('STACK11_FROZEN_TEST_SHA')
 if fixture_sha!=FIXTURE_SHA:raise ValueError('STACK11_FROZEN_FIXTURE_SHA')
 return {'manifestSHA256':MANIFEST_SHA,'pipelinePinsSHA256':PINS_SHA,
  'verifiedSourceFiles':len(manifest['sourceSHA256']),
  'originalTestSHA256':test_sha,'fixtureSHA256':fixture_sha,
  'runnerSHA256':sha(Path(__file__).read_bytes())}

class Probe:
 def __init__(self,run_id):
  self.run_id=run_id;self.queues=[];self.events=[];self.captures=[];self.temps=[];self.cleanup=[]
  self.started=time.monotonic_ns();self.cpu_started=time.process_time_ns()
 def state(self,q):
  # No writer/trace/permit/queue lock is acquired by this observation.
  scheduler=q.queue_scheduler;next_event=getattr(scheduler,'next',None)
  if next_event is not None:
   when,kind,raw=next_event;next_value={'virtualNs':when,'kind':kind,'originalBytes':len(raw),'originalSHA256':sha(raw)}
  else:next_value=None
  trace=q.trace
  try:aggregates={str(k):list(v)for k,v in trace.stats.items()};active={str(k):[list(x)for x in v]for k,v in trace.active.items()if v}
  except RuntimeError as changing:aggregates={};active={'observationRace':str(changing)}
  m=q._stack11_metrics
  return {'case':str(q.budget.evidence),'role':q._stack11_role,'threadID':q.thread.ident,
   'threadAlive':q.thread.is_alive(),'produced':q.produced,'committed':q.committed,
   'logicalObservedBytes':q.total_bytes,'logicalCommittedBytes':q.committed_bytes,
   'pendingRows':q.produced-q.committed,'queuedRowsLockFree':len(q.q.queue),
   'availablePermits':q.permits,'acquiringPermits':len(q.acquiring),'pendingPermits':len(q.pending_permits),
   'creditsFrozen':q.credits_frozen,'done':q.done.is_set(),'flushRequested':q.flush_requested.is_set(),
   'failure':None if q.failure is None else error(q.failure),
   'writerFailure':None if q.writer_failure is None else error(q.writer_failure),
   'pendingWrite':None if q.failure_pending is None else {'bytes':len(q.failure_pending[0]),'logicalOffset':q.failure_pending[1],'lastSequence':q.failure_pending[2]},
   'virtualClock':number(getattr(scheduler,'clock',None)),'nextArrival':next_value,
   'schedulerOriginalRows':len(getattr(scheduler,'original',[])),
   'methodMetrics':json.loads(json.dumps(m)),
   'stageTrace':{'total':trace.total,'aggregates':aggregates,'active':active,
    'lastRows':[list(x)for x in list(trace.rows)[-8:]],'firstFailure':trace.first_failure,
    'failure':None if trace.failure is None else error(trace.failure)},
   'physicalPrefixBytes':None if q.last_member_ref is None else q.last_member_ref['physicalBytes']}
 def observation(self,label,q=None,*,stacks=False):
  value={'label':label,'atHostNs':time.monotonic_ns(),'elapsedNs':time.monotonic_ns()-self.started,
   'processCPUNs':time.process_time_ns()-self.cpu_started,'observationalNotAtomic':True,
   'queues':[self.state(x)for x in(self.queues if q is None else[q])]}
  if stacks:
   frames=sys._current_frames();names={t.ident:t.name for t in threading.enumerate()}
   value['threadStacks']=[{'threadID':tid,'name':names.get(tid),'stack':traceback.format_stack(frame)}for tid,frame in frames.items()]
   value['allPythonThreadStacksCaptured']=True
   self.captures.append(value)
  else:self.events.append(value)
  return value
 def register(self,q):
  q._stack11_role=q.budget.snapshot().get('storageProfile',{}).get('role')
  q._stack11_metrics={name:{'calls':0,'completed':0,'sumWallNs':0,'maxWallNs':0,'active':None,'last':[],
   'unchangedClockStreak':0,'maxUnchangedClockStreak':0}for name in('_get','_emit')}
  self.queues.append(q)
  for name in('_get','_emit'):
   original=getattr(q,name);metric=q._stack11_metrics[name]
   def wrapped(*args,_original=original,_metric=metric,_name=name,**kwargs):
    start=time.monotonic_ns();before=getattr(q.queue_scheduler,'clock',None)
    detail={'enteredHostNs':start,'virtualBefore':number(before)}
    if _name=='_get':detail['timeout']=number(args[0])
    else:detail.update(logicalBytes=len(args[0]),lastSequence=args[1])
    _metric['calls']+=1;_metric['active']=detail
    try:return _original(*args,**kwargs)
    finally:
     end=time.monotonic_ns();after=getattr(q.queue_scheduler,'clock',None);wall=end-start
     detail.update(finishedHostNs=end,wallNs=wall,virtualAfter=number(after))
     _metric['completed']+=1;_metric['sumWallNs']+=wall;_metric['maxWallNs']=max(_metric['maxWallNs'],wall)
     if _name=='_get':
      _metric['unchangedClockStreak']=_metric['unchangedClockStreak']+1 if before==after else 0
      _metric['maxUnchangedClockStreak']=max(_metric['maxUnchangedClockStreak'],_metric['unchangedClockStreak'])
     _metric['last'].append(detail);_metric['last']=_metric['last'][-4:];_metric['active']=None
   setattr(q,name,wrapped)
 def join(self,original,thread,timeout=None):
  q=next((x for x in self.queues if x.thread is thread),None)
  if q is None or timeout!=30:return original(thread,timeout)
  begin=time.monotonic_ns();stop=threading.Event()
  def observe():
   for seconds in(10,20):
    left=begin+seconds*1_000_000_000-time.monotonic_ns()
    if left>0 and stop.wait(left/1e9):return
    self.observation('join30-progress-'+str(seconds),q)
  observer=threading.Thread(target=observe,name='stack11-progress',daemon=True);observer.start()
  self.observation('join30-enter',q)
  try:
   result=original(thread,30) # The frozen test's original deadline, unmodified.
   if thread.is_alive():self.observation('ORIGINAL_JOIN30_TIMEOUT_BEFORE_ASSERT_OR_CLEANUP',q,stacks=True)
   else:self.observation('join30-completed',q)
   return result
  finally:stop.set();original(observer,1)
 def temporary(self,original,*args,**kwargs):
  # Redirect only this frozen fixture's scratch path into the new QA scope.
  if kwargs.get('prefix')=='fixture-stage-'and Path(kwargs.get('dir',''))==BASE/'qa':kwargs['dir']=HERE
  value=original(*args,**kwargs);self.temps.append(value);cleanup=value.cleanup
  def guarded_cleanup():
   owned=[q for q in self.queues if q.budget.evidence.is_relative_to(value.name)]
   alive=[q for q in owned if q.thread.is_alive()]
   if alive:
    value._finalizer.detach();self.cleanup.append({'fixture':value.name,'removed':False,'reason':'ORIGINAL_JOIN8_LEFT_OWNED_WRITER_ALIVE'})
    return
   cleanup();self.cleanup.append({'fixture':value.name,'removed':not Path(value.name).exists()})
  value.cleanup=guarded_cleanup;return value

class Result(unittest.TestResult):
 def __init__(self,probe):super().__init__();self.probe=probe;self.failfast=True
 def capture_failure(self,label):
  if not self.probe.captures:self.probe.observation(label,stacks=True)
 def addFailure(self,test,err):self.capture_failure('ORIGINAL_TEST_FAILURE_BEFORE_CLEANUP');super().addFailure(test,err)
 def addError(self,test,err):self.capture_failure('ORIGINAL_TEST_ERROR_BEFORE_CLEANUP');super().addError(test,err)
 def addSubTest(self,test,subtest,err):
  if err is not None:self.capture_failure('ORIGINAL_SUBTEST_FAILURE_BEFORE_CLEANUP')
  super().addSubTest(test,subtest,err)

def run(run_id):
 identity=source_identity();sys.path[:0]=[str(BASE/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
 from planning.betasimrc02.g3store10.qa import test_audit_writer as fixture
 from aeris_runtime import host_health as H
 if Path(H.__file__).resolve()!=BASE/'runtime/source/aeris_runtime/host_health.py':raise ValueError('STACK11_MODULE_ORIGIN')
 probe=Probe(run_id);result=Result(probe);original_init=H.AuditQueue.__init__;original_join=threading.Thread.join;original_tmp=tempfile.TemporaryDirectory
 def construct(q,*args,**kwargs):original_init(q,*args,**kwargs);probe.register(q)
 fixture_stdout=BoundedText(2048);fixture_stderr=BoundedText(4096)
 with redirect_stdout(fixture_stdout),redirect_stderr(fixture_stderr),patch.object(H.AuditQueue,'__init__',construct),patch.object(threading.Thread,'join',lambda thread,timeout=None:probe.join(original_join,thread,timeout)),patch.object(tempfile,'TemporaryDirectory',lambda *a,**k:probe.temporary(original_tmp,*a,**k)):
  fixture.AuditWriterQA(METHOD).run(result)
 identity_after=source_identity()
 fixture_io={'stdout':fixture_stdout.summary(),'stderr':fixture_stderr.summary()}
 complete=all(row['captureComplete']for row in fixture_io.values())and fixture_io['stderr']['observedBytes']==0
 report={'format':'aeris-stack11-observational-capture','version':2,'probeRevision':3,'runID':run_id,'PID':os.getpid(),
  'source':identity,'sourcePreserved':identity==identity_after,'method':METHOD,'testsRun':result.testsRun,
  'testPassed':result.wasSuccessful(),'originalFailures':[text for _,text in result.failures],
  'originalErrors':[text for _,text in result.errors],'captures':probe.captures,'progress':probe.events,
  'elapsedNs':time.monotonic_ns()-probe.started,'processCPUNs':time.process_time_ns()-probe.cpu_started,
  'cleanup':probe.cleanup,'remainingOwnedWriterThreads':[q.thread.ident for q in probe.queues if q.thread.is_alive()],
  'scope':'QA_MOCK_ONLY_NOT_ANDROID_SITL_OR_MISSION_ACCEPTANCE','joinDeadlineSeconds':30,'cleanupJoinSeconds':8,
  'observationOverhead':'extra lock-free snapshots, method timers, one observer thread; scheduling perturbation is possible',
  'clockDomains':'ORIGINAL_OS_FIXTURE_VIRTUAL_ARRIVALS_UNCHANGED;OBSERVATION_REAL_MONOTONIC_NS',
  'fixtureIO':fixture_io,'captureComplete':complete,'inputFreshnessMs':250,
  'authorityRestorable':False,'actorStarted':False}
 raw=bounded_json(report);print(raw.decode())
 return 0 if result.wasSuccessful()and report['sourcePreserved']is True and json.loads(raw).get('captureComplete')is True else 1

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--run-id',required=True);args=parser.parse_args()
 if not args.run_id or len(args.run_id)>64:raise ValueError('STACK11_RUN_ID')
 raise SystemExit(run(args.run_id))
