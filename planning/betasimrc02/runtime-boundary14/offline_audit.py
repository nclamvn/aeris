"""Actor-inert ORIGINAL historical audit, outside the deployed runtime graph.
No runtime/candidate/SDK module is imported before the original old proof.
Only original root-observed stdout/stderr are called complete; nested process
observations are not inferred. Oversize publication is a failure, never a PASS.
"""
from pathlib import Path
import argparse,base64,hashlib,importlib,importlib.util,json,os,runpy,selectors,signal,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
RAW_PROFILE=131072;ORIGINAL_CAPTURE_HARD=2**20;RECEIPT_MAX=4096
GATE=ROOT/'planning/betasimrc02/g3gate/gate.py'
CODEC=HERE/'runtime/source/aeris_runtime/receipt_codec.py'
def need(ok,reason):
 if not ok:raise ValueError('OFFLINE_AUDIT_'+reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def codec():
 spec=importlib.util.spec_from_file_location('aeris_boundary14_pure_receipt',CODEC);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def lifecycle():
 sys.path.insert(0,str(ROOT));return importlib.import_module('planning.betasimrc02.runtime-boundary14.lifecycle')
def preflight():
 L=lifecycle();actual=L.physical(L.ENVELOPE_ROOT)
 return {'currentDiagnosticBytes':actual,'capBytes':L.LIMIT,'offlineReceiptBytes':4096,'normalRuntimeBytes':24*1024,'oneMutuallyExclusiveFailureBytes':140*1024,'oneFinalBytes':8192,'projectedBytes':actual+176*1024,'admitted':actual+176*1024<=L.LIMIT,'actorsAuthorized':False,'newDiagnosticDomain':False}
def capture_profile(argv,*,spawn=subprocess.Popen,timeout_ns=300_000_000_000):
 """A funded stricter observer profile inside the unchanged1MiB outer guard.
At128KiB with EOF still unknown stop BEFORE reading another observed byte.
"""
 process=spawn(argv,cwd=ROOT,env={**{k:v for k,v in os.environ.items()if k not in('PYTHONPATH','PYTHONHOME')},'PYTHONDONTWRITEBYTECODE':'1'},stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 started=time.monotonic_ns();output={k:bytearray()for k in('stdout','stderr')};selector=selectors.DefaultSelector();complete=False;failure=None
 try:
  for label,stream in(('stdout',process.stdout),('stderr',process.stderr)):
   os.set_blocking(stream.fileno(),False);selector.register(stream,selectors.EVENT_READ,label)
  while selector.get_map():
   if time.monotonic_ns()-started>=timeout_ns:failure='ORIGINAL_CHECKER_TIMEOUT';break
   for key,_ in selector.select(.2):
    remaining=RAW_PROFILE-sum(map(len,output.values()))
    if not remaining:failure='INCOMPLETE_CAPTURE_PROFILE_EOF_UNKNOWN';break
    raw=os.read(key.fd,min(65536,remaining))
    if raw:output[key.data].extend(raw)
    else:selector.unregister(key.fileobj)
   if failure:break
  if not failure:complete=True;code=process.wait(timeout=2)
  else:code=None
 except BaseException as error:failure=source_reason(error);code=None
 finally:
  if process.poll()is None:process.kill();process.wait(timeout=5)
  code=process.poll();selector.close();process.stdout.close();process.stderr.close()
 return {'stdout':bytes(output['stdout']),'stderr':bytes(output['stderr']),'exit':code,'startedHostNs':started,'finishedHostNs':time.monotonic_ns(),'complete':complete,'failure':failure,'rootObservedBytes':sum(map(len,output.values())),'originalOuterCaptureBytes':ORIGINAL_CAPTURE_HARD,'sourceObserverProfileBytes':RAW_PROFILE,'nestedCaptureCompleteness':'NOT_INFERRED'}
def receipt_bytes(capture,identity,policy,classification):
 need(capture['complete']is True and capture['failure']is None,'NO_RECEIPT_FROM_INCOMPLETE_CAPTURE')
 original={k:capture[k]for k in('exit','startedHostNs','finishedHostNs')};original['checkerSHA256']=policy['anchors'][policy['checker']]
 for label in('stdout','stderr'):
  raw=capture[label];original[label]={'base64':base64.b64encode(raw).decode(),'bytes':len(raw),'sha256':sha(raw)}
 report=json.loads(capture['stdout']);gap=report['missing']
 value={'format':'aeris-offline-historical-audit-receipt','version':1,'scope':'AS_OF_AUDIT','actorsAuthorized':False,'currentArchiveIntegrityClaim':False,'currentCandidateQualification':'NOT_CHECKED','historicalCompleteness':classification['historicalCompleteness'],'knownHistoricalGap':gap[0]if gap else None,'gateSourceSHA256':identity['gateSHA256'],'policySHA256':identity['policySHA256'],'archiveBaselineSHA256':sha(json.dumps(policy['protectedManifestSHA256'],sort_keys=True,separators=(',',':')).encode()),'producerSHA256':sha(Path(__file__).read_bytes()),'producerRole':'OFFLINE_ONLY_NO_ACTORS','decoderSHA256':sha(CODEC.read_bytes()),'oldRuntimeProofScope':'FROZEN_G3LIVE_BASE_ONLY_NOT_CURRENT_CANDIDATE','original':original}
 raw=canonical(value);need(len(raw)<=RECEIPT_MAX,'NORMAL_LOSSLESS_RECEIPT4K_PROFILE')
 parsed=codec().decode_receipt(raw);need(parsed==value,'COMPLETE_RECEIPT_INDEPENDENT_ROUNDTRIP');return raw

def source_reason(error):
 """Original primitive predicate prefix/hash/count, without hostile formatting."""
 if type(error)is dict:
  need(set(error)=={'format','kind','observedBytes','observedSHA256','prefixBase64','prefixComplete'}and error['format']=='aeris-offline-source-reason-prefix'and len(canonical(error))<=512,'EXACT_EXISTING_SOURCE_REASON');return dict(error)
 if type(error)is str:body=error.encode('utf-8','surrogatepass');kind='SOURCE_PRIMITIVE_STRING'
 elif isinstance(error,BaseException):
  args=BaseException.args.__get__(error,type(error))
  if type(args)is tuple and args and type(args[0])is str:body=args[0].encode('utf-8','surrogatepass');kind='SOURCE_EXCEPTION_PRIMITIVE_ARG0'
  else:body=(type(error).__module__+'.'+type(error).__qualname__).encode('utf-8','surrogatepass');kind='SOURCE_EXCEPTION_TYPE_ONLY_INCOMPLETE'
 else:body=type(error).__name__.encode();kind='UNKNOWN_TYPE_ONLY_INCOMPLETE'
 value={'format':'aeris-offline-source-reason-prefix','kind':kind,'observedBytes':len(body),'observedSHA256':sha(body),'prefixBase64':base64.b64encode(body[:96]).decode(),'prefixComplete':len(body)<=96}
 need(len(canonical(value))<=512,'SOURCE_REASON512');return value

def publish_failure(capture,reason,*,phase='CAPTURE'):

 """One failure branch; all root-observed bytes remain exact and separate."""
 L=lifecycle();need(sum(len(capture[k])for k in('stdout','stderr'))<=RAW_PROFILE,'OBSERVED_PREFIX128K')
 refs={}
 for label in('stdout','stderr'):
  raw=capture[label]
  if raw:refs[label]=L.write_new(L.EVIDENCE/('root-'+label+'.raw10'),raw,expected_offset=0)
  else:refs[label]={'path':str((L.EVIDENCE/('root-'+label+'.raw10')).relative_to(ROOT)),'bytes':0,'sha256':sha(b'')}
 need(type(phase)is str and len(phase)<=64,'FINITE_FAILURE_PHASE')
 value={'format':'aeris-offline-audit-failure','version':1,'status':'FAILED_STOP_NO_RUNTIME_ELIGIBILITY','phase':phase,'reason':source_reason(reason),'rootObservedOriginals':refs,'captureComplete':capture['complete'],'rootObservedBytes':capture['rootObservedBytes'],'nestedCaptureCompleteness':'NOT_INFERRED','originalExit':capture['exit'],'actorsAuthorized':False,'historicalCompleteness':'NOT_CLAIMED'}
 raw=canonical(value);need(len(raw)<=4096,'BOUNDED_FAILURE_METADATA4K');return L.write_new(L.EVIDENCE/'offline-audit-failure.json',raw)
def run_offline(*,publish=False):
 budget=preflight();need(budget['admitted'],'WHOLE_PROFILE_BEFORE_OFFLINE_CHILD')
 if publish:
  L=lifecycle();need(not L.EVIDENCE.exists(),'EXCLUSIVE_OFFLINE_CAMPAIGN_NO_RETRY');L.EVIDENCE.mkdir();fd=os.open(L.ENVELOPE_ROOT,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
 stage='CLEAN_OFFLINE_PROCESS'
 try:
  need(not any(k=='aeris_runtime'or k.startswith('aeris_runtime.')for k in sys.modules),'CLEAN_OFFLINE_PROCESS')
  stage='ORIGINAL_GATE_SOURCE';gate=runpy.run_path(str(GATE),run_name='aeris_boundary14_original_offline_gate');identity=gate['source_identity']()
  stage='ORIGINAL_POLICY_AND_ANCHORS';policy=gate['policy']();gate['require_same_source'](identity);gate['anchors'](policy)
  stage='ORIGINAL_INTERPRETER';need(gate['digest'](Path(sys.executable).resolve())==policy['interpreterSHA256'],'ORIGINAL_INTERPRETER')
  stage='ORIGINAL_CHECKER_CAPTURE';capture=capture_profile([sys.executable,'-I','-B',str(ROOT/policy['checker'])])
 except BaseException as error:
  empty={'stdout':b'','stderr':b'','exit':None,'complete':False,'rootObservedBytes':0}
  return {'status':'FAILED_OFFLINE_PRECAPTURE_NOT_ELIGIBLE','phase':stage,'reason':source_reason(error),'capture':empty,'failureRef':publish_failure(empty,error,phase=stage)if publish else None,'actorsAuthorized':False}
 if capture['failure']or not capture['complete']:
  return {'status':'FAILED_OFFLINE_CAPTURE_NOT_ELIGIBLE','capture':capture,'failureRef':publish_failure(capture,capture['failure'],phase='ORIGINAL_CHECKER_CAPTURE')if publish else None,'actorsAuthorized':False}
 try:
  stage='ORIGINAL_REPORT_DECODE';report=gate['decode'](capture['stdout']);stage='ORIGINAL_OLD_RUNTIME_PROOF';runtime=gate['runtime_proof'](policy);gate['anchors'](policy);gate['require_same_source'](identity)
  runtime['anchorsVerifiedBeforeAndAfter']=True;runtime['capture']={'freshOriginalSubprocess':True,'exit':capture['exit'],'stderrBytes':len(capture['stderr']),'complete':capture['complete'],'startedHostNs':capture['startedHostNs'],'finishedHostNs':capture['finishedHostNs'],'classifiedHostNs':time.monotonic_ns(),'originalCheckerSHA256':policy['anchors'][policy['checker']],'stdoutSHA256':sha(capture['stdout'])}
  stage='ORIGINAL_CLASSIFICATION';classification=gate['classify'](report,policy,runtime);stage='LOSSLESS_RECEIPT4K_PROFILE';raw=receipt_bytes(capture,identity,policy,classification)
 except BaseException as error:
  return {'status':'FAILED_OFFLINE_CLASSIFICATION_OR_PUBLICATION_PROFILE','phase':stage,'reason':source_reason(error),'capture':capture,'failureRef':publish_failure(capture,error,phase=stage)if publish else None,'actorsAuthorized':False}
 ref=lifecycle().write_new(lifecycle().EVIDENCE/'offline-audit-receipt.json',raw)if publish else None
 return {'status':'AS_OF_AUDIT_RECEIPT_PREPARED_NOT_ACTOR_QUALIFICATION','receiptBytes':raw,'receiptRef':ref,'originalCapture':capture,'actorsAuthorized':False}
def main():
 p=argparse.ArgumentParser();p.add_argument('--execute-offline',action='store_true');p.add_argument('--publish',action='store_true');a=p.parse_args()
 if not a.execute_offline:print(json.dumps(preflight(),sort_keys=True));return 0
 need(a.publish,'CLI_EXECUTION_REQUIRES_DURABLE_ORIGINAL_PUBLICATION')
 value=run_offline(publish=True)
 # The orchestrator receives complete originals in memory; no unbounded or
 # misleading success JSON is emitted by this actor-inert command.
 print(json.dumps({k:v for k,v in value.items()if k not in('capture','originalCapture','receiptBytes')},sort_keys=True));return 0 if value['status'].startswith('AS_OF')else 1
if __name__=='__main__':
 try:raise SystemExit(main())
 except Exception as error:
  # This actor-inert controller never formats hostile/unbounded exception text.
  print(json.dumps({'status':'OFFLINE_CONTROLLER_REFUSED','errorType':type(error).__name__[:64],'reason':source_reason(error),'actorsAuthorized':False,'freshReceiptEligible':False},sort_keys=True));raise SystemExit(71)
