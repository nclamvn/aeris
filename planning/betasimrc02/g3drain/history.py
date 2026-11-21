"""Fresh historical check in an isolated child, with no old diagnostic writer.
The original source/checker/classifier remain immutable; only inspection's disk
writer is replaced by the new cumulative source-bounded diagnostic publisher.
"""
from pathlib import Path
import base64,hashlib,json,os,re,runpy,selectors,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3]
GATE='planning/betasimrc02/g3gate/gate.py';POLICY='planning/betasimrc02/g3gate/policy.json'
MAX_CAPTURE=3*2**20
_IMPORTED_SOURCE=Path(__file__).read_bytes()
if compile(_IMPORTED_SOURCE,__file__,'exec',dont_inherit=True,optimize=sys.flags.optimize)!=sys._getframe().f_code:raise RuntimeError('LIFE_HISTORY_LOADED_SOURCE_DRIFT')

def need(v,n):
 if not v:raise ValueError('LIFE_HISTORY_'+n)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def decode(raw):
 def pairs(items):
  out={}
  for k,v in items:need(k not in out,'DUPLICATE_KEY');out[k]=v
  return out
 return json.loads(raw,object_pairs_hook=pairs)
def child():
 # -I starts with stdlib only; no current candidate or staged runtime may be
 # imported before original runtime_proof selects the old frozen source itself.
 need(not any(n=='aeris_runtime'or n.startswith('aeris_runtime.')for n in sys.modules),'CLEAN_CHILD_RUNTIME')
 g=runpy.run_path(str(ROOT/GATE),run_name='aeris_g3drain_original_readonly_gate')
 identity=g['source_identity']();value=g['policy']();g['require_same_source'](identity);g['anchors'](value)
 argv,buffers,capture=g['capture_checker'](value);report=g['decode'](buffers['stdout']);runtime=g['runtime_proof'](value)
 g['anchors'](value);g['require_same_source'](identity);runtime['anchorsVerifiedBeforeAndAfter']=True
 capture['classifiedHostNs']=time.monotonic_ns();runtime['capture']=capture
 result=g['classify'](report,value,runtime);g['require_same_source'](identity)
 oldroot=(ROOT/'planning/betasimrc02/g3live/runtime/source/aeris_runtime').resolve();origins={}
 for name,module in tuple(sys.modules.items()):
  if name=='aeris_runtime'or name.startswith('aeris_runtime.'):
   path=Path(module.__file__).resolve();need(path.is_relative_to(oldroot)and path.is_file(),'OLD_RUNTIME_ORIGIN');origins[name]={'path':str(path.relative_to(ROOT)),'sha256':sha(path.read_bytes())}
 need(bool(origins),'OLD_RUNTIME_ORIGINS_REQUIRED')
 result['readonlyAdapter']={'cleanRuntimeBeforeProof':True,'oldRuntimeOrigins':origins,'adapterSHA256':sha(Path(__file__).read_bytes())}
 result.update(format='aeris-g3-separated-history-runtime-check',version=1,policySHA256=identity['policySHA256'],gateSourceSHA256=identity['gateSHA256'],originalCheckerArgv=argv,runtime=runtime,rawOriginalReportSHA256=sha(buffers['stdout']))
 return {'format':'aeris-g3drain-fresh-history-child','version':1,'pid':os.getpid(),'result':result,
         'originalStdoutBase64':base64.b64encode(buffers['stdout']).decode('ascii'),
         'originalStderrBase64':base64.b64encode(buffers['stderr']).decode('ascii')}
def _run(graph,trace):
 from . import lifecycle
 helper_names=('planning/betasimrc02/g3drain/history.py','planning/betasimrc02/g3drain/lifecycle.py')
 for name in helper_names:
  path=ROOT/name;need(not any(q.is_symlink()for q in[path,*path.parents])and path.is_file()and graph['pins'].get(name)==sha(path.read_bytes()),'HELD_NEW_HELPER_SOURCE')
 lifecycle.closed_writers()
 for name in (GATE,POLICY):
  p=ROOT/name;need(not any(q.is_symlink()for q in[p,*p.parents])and p.is_file()and graph['pins'].get(name)==sha(p.read_bytes()),'HELD_ORIGINAL_SOURCE')
 env={k:v for k,v in os.environ.items()if k not in ('PYTHONPATH','PYTHONHOME','AERIS_CANDIDATE_DIR','AERIS_CANDIDATE_SHA256')}
 env['PYTHONDONTWRITEBYTECODE']='1';start=time.monotonic_ns()
 p=subprocess.Popen([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--child'],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 buffers={'stdout':bytearray(),'stderr':bytearray()};trace.update(buffers=buffers,pid=p.pid,observed={'stdout':0,'stderr':0},digests={'stdout':hashlib.sha256(),'stderr':hashlib.sha256()});selector=selectors.DefaultSelector()
 try:
  for label,stream in [('stdout',p.stdout),('stderr',p.stderr)]:os.set_blocking(stream.fileno(),False);selector.register(stream,selectors.EVENT_READ,label)
  while selector.get_map():
   need(time.monotonic_ns()-start<360_000_000_000,'CHILD_TIMEOUT')
   for key,_ in selector.select(.2):
    raw=os.read(key.fd,8192)
    if not raw:selector.unregister(key.fileobj)
    else:
     trace['observed'][key.data]+=len(raw);trace['digests'][key.data].update(raw);buffers[key.data].extend(raw);need(len(buffers[key.data])<=(MAX_CAPTURE if key.data=='stdout'else 8192),'CHILD_CAPTURE_BOUND')
  code=p.wait(timeout=2);trace['exit']=code
 finally:
  primary=sys.exc_info()[1]
  operations=[('selector-close',selector.close)]
  if p.poll()is None:operations += [('child-kill',p.kill),('child-wait',lambda:p.wait(timeout=5))]
  operations += [('stdout-close',p.stdout.close),('stderr-close',p.stderr.close)]
  for name,operation in operations:
   try:operation()
   except BaseException as secondary:
    if primary is None:primary=secondary
    else:primary.add_note(name+':'+type(secondary).__name__+':'+str(secondary)[:128])
  if sys.exc_info()[1]is None and primary is not None:raise primary
 end=time.monotonic_ns()
 if code!=0 or buffers['stderr']:raise ValueError('LIFE_HISTORY_FRESH_CHILD_FAILED:'+str(code))
 body=decode(buffers['stdout']);need(set(body)=={'format','version','pid','result','originalStdoutBase64','originalStderrBase64'}and body['format']=='aeris-g3drain-fresh-history-child'and type(body['version'])is int and body['version']==1 and type(body['pid'])is int and body['pid']==p.pid,'FRESH_CHILD_IDENTITY')
 raw=base64.b64decode(body['originalStdoutBase64'],validate=True);stderr=base64.b64decode(body['originalStderrBase64'],validate=True);result=body['result'];original=decode(raw)
 need(len(raw)+len(stderr)<=2**20 and not stderr,'ORIGINAL_CAPTURE_BOUND')
 need(original.get('status')=='FAIL'and original.get('missing')==['research/gcs34/__pycache__/capture.cpython-314.pyc'],'ORIGINAL_KNOWN_GAP')
 expected={'format':'aeris-g3-separated-history-runtime-check','version':1,'historicalCompleteness':'INCOMPLETE_KNOWN_GAP','historicalPreservationDelta':'STABLE_KNOWN_GAP_ONLY','currentRuntimeSourceIntegrity':'PASS','historicalEligibilityOnly':True,'actorsAuthorized':False,'historicalOriginalCheckerStatus':'FAIL','executionAdmission':'NOT_GRANTED_ALL_EXISTING_GATES_STILL_REQUIRED','targetRestored':False,'guardsChanged':False,'ENDUREHistoryRewritten':False}
 for k,v in expected.items():need(type(result.get(k))is type(v)and result[k]==v,'RESULT_'+k)
 cap=result.get('runtime',{}).get('capture',{})
 need(cap.get('freshOriginalSubprocess')is True and cap.get('complete')is True and cap.get('exit')==0 and type(cap.get('exit'))is int and cap.get('stderrBytes')==0 and cap.get('stdoutSHA256')==sha(raw)and result.get('rawOriginalReportSHA256')==sha(raw),'FRESH_RAW_CAPTURE_JOIN')
 need(all(type(cap.get(k))is int for k in ('startedHostNs','finishedHostNs','classifiedHostNs'))and start<=cap['startedHostNs']<=cap['finishedHostNs']<=cap['classifiedHostNs']<=end,'FRESH_CAPTURE_CLOCKS')
 for name,key in ((GATE,'gateSourceSHA256'),(POLICY,'policySHA256')):need(result.get(key)==graph['pins'][name]==sha((ROOT/name).read_bytes()),'ORIGINAL_SOURCE_POSTCHECK')
 adapter=result.get('readonlyAdapter',{});need(adapter.get('adapterSHA256')==graph['pins'][helper_names[0]]and adapter.get('cleanRuntimeBeforeProof')is True and type(adapter.get('oldRuntimeOrigins'))is dict and adapter['oldRuntimeOrigins'],'ACTUAL_OLD_RUNTIME_ORIGINS')
 for name,row in adapter['oldRuntimeOrigins'].items():
  need((name=='aeris_runtime'or name.startswith('aeris_runtime.'))and row['path'].startswith('planning/betasimrc02/g3live/runtime/source/aeris_runtime/')and sha((ROOT/row['path']).read_bytes())==row['sha256'],'OLD_RUNTIME_SOURCE_JOIN')
 for name in helper_names:need(graph['pins'][name]==sha((ROOT/name).read_bytes()),'NEW_HELPER_SOURCE_POSTCHECK')
 lifecycle.closed_writers()
 report=(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n').encode()
 refs=lifecycle.publish('history-'+str(start),{'original-checker.stdout':raw,'original-checker.stderr':stderr,'result.json':report})
 return {'report':refs['result.json']['path'],'sha256':refs['result.json']['sha256'],'historicalEligibilityOnly':True,'actorsAuthorized':False}
def run(graph):
 trace={}
 try:return _run(graph,trace)
 except BaseException as primary:
  from . import lifecycle
  buffers=trace.get('buffers',{});observed=trace.get('observed',{});digests=trace.get('digests',{})
  prefixes={name:bytes(buffers.get(name,b''))[:maximum]for name,maximum in [('stdout',16384),('stderr',4096)]}
  summary={'format':'aeris-g3drain-history-failure-capture','version':1,'primaryFailure':type(primary).__name__+':'+str(primary)[:768],
   'cleanupNotes':[str(x)[:192]for x in getattr(primary,'__notes__',[])][:8],
   'childPID':trace.get('pid'),'childExit':trace.get('exit'),'captureComplete':False,'acceptance':False,
   'streams':{name:{'observedBytes':observed.get(name,0),'observedPrefixSHA256':digests[name].hexdigest()if name in digests else sha(b''),'retainedPrefixBytes':len(raw),'retainedPrefixSHA256':sha(raw),'captureComplete':False}for name,raw in prefixes.items()}}
  raw=(json.dumps(summary,sort_keys=True,separators=(',',':'))+'\n').encode()
  try:lifecycle.publish('history-failed-'+str(time.monotonic_ns()),{'stdout.prefix':prefixes['stdout'],'stderr.prefix':prefixes['stderr'],'failure.json':raw})
  except BaseException as secondary:primary.add_note('FAILURE_CAPTURE_SECONDARY:'+type(secondary).__name__+':'+str(secondary)[:192])
  raise
if __name__=='__main__':
 need(sys.argv[1:]==['--child'],'FIXED_CHILD_ONLY')
 print(json.dumps(child(),sort_keys=True,separators=(',',':')))
