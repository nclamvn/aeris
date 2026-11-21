"""Finite one-shot G0 QA runner, with the unchanged STACK11 observation oracle.

Imports only its pure Probe/Result classes. No old runtime, identity() or run()
is called. Real writer deadlines remain30/8; product actors are never granted.
"""
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout,redirect_stderr
import argparse,base64,gzip,hashlib,io,json,os,sys,tempfile,threading,time,unittest
from . import suite as S
ROOT=S.ROOT;HERE=Path(__file__).resolve().parent;STAGE=S.STAGE
ORACLE=ROOT/'planning/betasimrc02/g3stack11/qa/capture.py'
ORACLE_SHA='ac5d7b320fb2ac17edaa0728028d913f7ed7e404af3ce9ba07bfc13a2afc69fa'
if hashlib.sha256(ORACLE.read_bytes()).hexdigest()!=ORACLE_SHA:raise ValueError('QUALIFY12_HELD_QA_ORACLE')
from planning.betasimrc02.g3stack11.qa.capture import Probe,Result
MAX_WIRE=65536
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
def files():return{str(p.relative_to(ROOT)):sha(p.read_bytes())for p in sorted(HERE.glob('*.py'))}
def fixture_files():
 names=['adb-server-setup.json','admission.json','launch.json','console.txt','query-output.raw','queries.jsonl','guest-sync-h4.json','power-helper-close.json','phase-timing.json','closure.json']
 paths=[ROOT/'evidence/betarc01/m3302/guardian'/name for name in names]+[ROOT/'evidence/betasim-g3-life/boot08/history-442122615119791/result.bundle.gz',HERE/'legacy-port.json']
 return{str(p.relative_to(ROOT)):sha(p.read_bytes())for p in paths}

def prepare(path,manifest,manifest_sha):
 raw=manifest.read_bytes()
 if sha(raw)!=manifest_sha:raise ValueError('QUALIFY12_PLAN_MANIFEST_SHA')
 suite=S.load_suite();ids=[test.id()for test in suite]
 if path.parent.resolve()!=HERE.resolve()or path.is_symlink():raise ValueError('QUALIFY12_PLAN_NEW_QA_SCOPE')
 value={'format':'aeris-qualify12-predeclared-qa-plan','version':1,'sourceManifest':{'path':str(manifest.relative_to(ROOT)),'sha256':manifest_sha},'qaFiles':files(),'fixtureFiles':fixture_files(),'qaOracleSHA256':ORACLE_SHA,'testIDs':ids,'legacyCoverage':39,'schedule':['full-suite-once','workload-only-once','workload-only-once'],'failurePolicy':'STOP_FIRST_UNEXPECTED_FAILURE_NO_RETRY','joinSeconds':30,'cleanupJoinSeconds':8,'actorsAuthorized':False}
 raw=canonical(value)
 with path.open('xb')as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
 return {'path':str(path),'sha256':sha(raw),'tests':len(ids),'actorStarted':False}

def identity(plan):
 ref=plan['sourceManifest'];path=ROOT/ref['path'];raw=path.read_bytes()
 if sha(raw)!=ref['sha256']or files()!=plan['qaFiles']or fixture_files()!=plan['fixtureFiles']or sha(ORACLE.read_bytes())!=ORACLE_SHA:raise ValueError('QUALIFY12_FROZEN_QA_OR_MANIFEST_DRIFT')
 value=json.loads(raw);expected=value['sourceSHA256'];actual={}
 for p in STAGE.rglob('*'):
  if p.is_symlink():raise ValueError('QUALIFY12_SOURCE_ALIAS')
  if p.is_file():actual[str(p.relative_to(STAGE))]=sha(p.read_bytes())
 if actual!=expected:raise ValueError('QUALIFY12_EXACT_NEW_SOURCE_MEMBERSHIP_SHA')
 closure=json.loads((STAGE/'aeris_runtime/assets/product-input-closure.json').read_bytes())
 for name,h in closure['pins'].items():
  p=ROOT/name
  if any(q.is_symlink()for q in[p,*p.parents])or not p.is_file()or sha(p.read_bytes())!=h:raise ValueError('QUALIFY12_FROZEN_PRODUCT_INPUT:'+name)
 return {'manifestSHA256':ref['sha256'],'sourceFiles':len(actual),'productPins':len(closure['pins']),'sourceMapSHA256':sha(canonical(actual)),'qaMapSHA256':sha(canonical(plan['qaFiles'])),'oracleSHA256':ORACLE_SHA}

class BinaryTextCapture(io.RawIOBase):
 """Preserves TextIOWrapper type; bytes are QA text, not observed OS pipes."""
 def __init__(self,bound):self.bound=bound;self.count=0;self.digest=hashlib.sha256();self.prefix=bytearray();self.lock=threading.Lock()
 def writable(self):return True
 def write(self,raw):
  raw=bytes(raw)
  with self.lock:self.count+=len(raw);self.digest.update(raw);self.prefix.extend(raw[:max(0,self.bound-len(self.prefix))])
  return len(raw)
 def summary(self):return{'observedBytes':self.count,'observedSHA256':self.digest.hexdigest(),'prefixBase64':base64.b64encode(self.prefix).decode(),'retainedPrefixBytes':len(self.prefix),'captureComplete':len(self.prefix)==self.count,'scope':'UTF8_WRAPPED_PYTHON_TEXT_NOT_OS_PIPE'}

class G0Probe(Probe):
 def __init__(self,run_id):
  super().__init__(run_id);self.registered=0;self.omitted_queues=0;self.cleanup_counts={'seen':0,'removed':0,'retained':0};self.cleanup_digest=hashlib.sha256()
 def register(self,q):
  super().register(q);self.registered+=1
  alive=[x for x in self.queues if x.thread.is_alive()];dead=[x for x in self.queues if not x.thread.is_alive()]
  keep=alive+dead[-4:];self.omitted_queues+=len(self.queues)-len(keep);self.queues=keep
 def state(self,q):
  value=super().state(q);value['ledgerSaveCount']=q.trace.stats.get('ledger_save',[0])[0];return value
 def temporary(self,original,*args,**kwargs):
  value=original(*args,**kwargs);self.temps.append(value);cleanup=value.cleanup
  def guarded_cleanup():
   live=[t for t in threading.enumerate()if t is not threading.current_thread()and t.is_alive()]
   self.cleanup_counts['seen']+=1
   if live:
    value._finalizer.detach();row={'fixture':value.name,'removed':False,'reason':'QA_WRITER_OR_THREAD_STILL_ALIVE','threadIDs':[t.ident for t in live]};self.cleanup_counts['retained']+=1
   else:
    cleanup();row={'fixture':value.name,'removed':not Path(value.name).exists()};self.cleanup_counts['removed']+=int(row['removed'])
   self.cleanup_digest.update(canonical(row));self.cleanup.append(row);self.cleanup=self.cleanup[-4:]
  value.cleanup=guarded_cleanup;return value

class G0Result(Result):
 def __init__(self,probe):super().__init__(probe);self.outcomes=[]
 def startTest(self,test):self.test_started=time.monotonic_ns();self.before_bad=len(self.failures)+len(self.errors);super().startTest(test)
 def stopTest(self,test):
  self.outcomes.append({'testID':test.id(),'elapsedNs':time.monotonic_ns()-self.test_started,'unexpectedFailureOrError':len(self.failures)+len(self.errors)>self.before_bad});super().stopTest(test)

def wire(report):
 raw=canonical(report)
 if len(raw)<=MAX_WIRE:return raw
 packed=gzip.compress(raw,mtime=0);outer={'format':'aeris-qualify12-lossless-qa-report-gzip','version':1,'logicalBytes':len(raw),'logicalSHA256':sha(raw),'gzipBase64':base64.b64encode(packed).decode(),'captureComplete':True}
 encoded=canonical(outer)
 if len(encoded)<=MAX_WIRE:return encoded
 # Oversize never becomes a successful or silently truncated capture. Keep all
 # stack observations; primary text is an explicit prefix with full count/SHA.
 reduced={k:v for k,v in report.items()if k not in('originalFailures','originalErrors')}
 reduced.update(captureComplete=False,reportTooLarge=True,originalReportBytes=len(raw),originalReportSHA256=sha(raw),primaryTexts={key:[{'bytes':len(text.encode('utf-8','backslashreplace')),'sha256':sha(text.encode('utf-8','backslashreplace')),'prefixBase64':base64.b64encode(text.encode('utf-8','backslashreplace')[:2048]).decode(),'complete':len(text.encode('utf-8','backslashreplace'))<=2048}for text in report[key]]for key in('originalFailures','originalErrors')})
 encoded=canonical(reduced)
 if len(encoded)>MAX_WIRE:raise ValueError('QUALIFY12_QA_WIRE_CANNOT_RETAIN_ALL_THREAD_STACKS_STOP')
 return encoded

def run(plan,run_id,workload_only):
 before=identity(plan);suite=S.load_suite(only_workload=workload_only);ids=[test.id()for test in suite]
 if ids!=([S.WORKLOAD]if workload_only else plan['testIDs']):raise ValueError('QUALIFY12_PREDECLARED_TEST_LIST')
 from aeris_runtime import host_health as H
 probe=G0Probe(run_id);result=G0Result(probe);original_init=H.AuditQueue.__init__;original_join=threading.Thread.join;original_tmp=tempfile.TemporaryDirectory
 def construct(q,*args,**kwargs):original_init(q,*args,**kwargs);probe.register(q)
 bins=[BinaryTextCapture(2048),BinaryTextCapture(4096)];streams=[io.TextIOWrapper(io.BufferedWriter(b),encoding='utf-8',errors='backslashreplace',write_through=True)for b in bins]
 with redirect_stdout(streams[0]),redirect_stderr(streams[1]),patch.object(H.AuditQueue,'__init__',construct),patch.object(threading.Thread,'join',lambda thread,timeout=None:probe.join(original_join,thread,timeout)),patch.object(tempfile,'TemporaryDirectory',lambda *a,**k:probe.temporary(original_tmp,*a,**k)):
  suite.run(result)
 for stream in streams:stream.flush()
 after_error=None
 try:after=identity(plan);S.source_origin_check()
 except BaseException as error:after=None;after_error={'class':type(error).__name__,'messagePrefix':str(error)[:512]}
 io_report={key:value.summary()for key,value in zip(('stdout','stderr'),bins)}
 report={'format':'aeris-qualify12-observational-qa-run','version':1,'runID':run_id,'scope':'QA_MOCK_NOT_ANDROID_SITL_OR_FLIGHT_ACCEPTANCE','source':before,'sourcePreserved':before==after,'sourceAfterError':after_error,'testPassed':result.wasSuccessful(),'testsRun':result.testsRun,'testOutcomes':result.outcomes,'originalFailures':[text for _,text in result.failures],'originalErrors':[text for _,text in result.errors],'captures':probe.captures,'progress':probe.events,'queuesRegistered':probe.registered,'omittedInactiveQueueStates':probe.omitted_queues,'queuesRetainedPolicy':'ALL_ACTIVE_PLUS_LAST4_INACTIVE','cleanupCounts':probe.cleanup_counts,'cleanupRecordsSHA256':probe.cleanup_digest.hexdigest(),'lastCleanupRecords':probe.cleanup,'remainingOwnedWriterThreads':[q.thread.ident for q in probe.queues if q.thread.is_alive()],'elapsedNs':time.monotonic_ns()-probe.started,'processCPUNs':time.process_time_ns()-probe.cpu_started,'joinDeadlineSeconds':30,'cleanupJoinSeconds':8,'fixtureIO':io_report,'captureComplete':all(row['captureComplete']for row in io_report.values())and io_report['stderr']['observedBytes']==0,'observationOverhead':'STACK11 lock-free snapshots/timers and10/20s observer; scheduling perturbation possible','historicalTimeoutCause':'UNKNOWN','authorityRestorable':False,'actorStarted':False}
 encoded=wire(report);print(encoded.decode(),end='');return 0 if result.wasSuccessful()and report['sourcePreserved']and not report['remainingOwnedWriterThreads']and json.loads(encoded).get('captureComplete')is True else 1

def main():
 p=argparse.ArgumentParser();p.add_argument('--prepare-plan');p.add_argument('--manifest');p.add_argument('--manifest-sha');p.add_argument('--plan');p.add_argument('--plan-sha');p.add_argument('--run-id');p.add_argument('--workload-only',action='store_true');a=p.parse_args()
 if a.prepare_plan:print(json.dumps(prepare(Path(a.prepare_plan),Path(a.manifest),a.manifest_sha)));return 0
 raw=Path(a.plan).read_bytes()
 if sha(raw)!=a.plan_sha:raise ValueError('QUALIFY12_QA_PLAN_SHA')
 return run(json.loads(raw),a.run_id,a.workload_only)

if __name__=='__main__':raise SystemExit(main())
