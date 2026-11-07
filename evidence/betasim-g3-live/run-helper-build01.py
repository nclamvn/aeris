"""One transparent compiler trace; original helper commands/results unchanged."""
from pathlib import Path
import contextlib,datetime,hashlib,importlib.util,io,json,os,shutil,subprocess,sys,time
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];E=Path(__file__).resolve().parent
N=ROOT/'planning/betasimrc02/g3live/native';J=Path('/opt/homebrew/Cellar/openjdk/26.0.2.1/libexec/openjdk.jdk/Contents/Home')
ANDROID=Path('/opt/homebrew/share/android-commandlinetools/platforms/android-37.0/android.jar')
D8=Path('/opt/homebrew/share/android-commandlinetools/build-tools/36.0.0/d8')
MAX=8*2**20

def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(65536),b''):h.update(b)
 return h.hexdigest()
def write(name,raw):
 path=E/name
 with path.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return {'path':str(path.relative_to(ROOT)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def doc(name,value):return write(name,(json.dumps(value,sort_keys=True,indent=2)+'\n').encode())
def old_seal():
 expected=json.loads((ROOT/'evidence/betasim-g3/final-source-readback01.json').read_bytes())['files'];actual={}
 for name,row in expected.items():
  p=ROOT/name
  if not p.is_file()or p.is_symlink():raise RuntimeError('OLD_SOURCE_MISSING_OR_ALIAS:'+name)
  actual[name]={'bytes':p.stat().st_size,'sha256':sha(p)}
  digest=row['sha256']if isinstance(row,dict)else row
  if actual[name]['sha256']!=digest:raise RuntimeError('OLD_SOURCE_DRIFT:'+name)
 return actual

def main():
 if not (N/'build_helper.py').is_file():raise RuntimeError('NEW_STAGE_NOT_READY')
 if (E/'helper-build01-entry.json').exists():raise RuntimeError('ONCE_ONLY_TRACE_ENTRY_EXISTS')
 if shutil.disk_usage(ROOT).free<10*2**30+64*2**20:raise RuntimeError('COMPILE_DISK_ADMISSION_REFUSED')
 os.environ['PATH']=str(J/'bin')+':/usr/bin:/bin:/usr/sbin:/sbin'
 os.environ['JAVA_HOME']=str(J);os.environ['PYTHONDONTWRITEBYTECODE']='1'
 tools={name:{'path':str(path),'bytes':path.stat().st_size,'sha256':sha(path)}for name,path in
  {'javac':J/'bin/javac','java':J/'bin/java','androidJar':ANDROID,'d8':D8,'d8RuntimeJar':D8.parent/'lib/d8.jar'}.items()}
 before=old_seal();sources={n:{'bytes':(N/n).stat().st_size,'sha256':sha(N/n)}for n in('build_helper.py','AndroidG3Native.java','identity.sh','run.sh')}
 entry={'format':'aeris-g3-live-helper-build-trace-entry','version':1,'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
  'source':sources,'tools':tools,'wrapperSHA256':sha(__file__),'oldSourceCount':len(before),
  'oldSourceSHA256':hashlib.sha256(json.dumps(before,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
  'freeBytes':shutil.disk_usage(ROOT).free,'AndroidStarted':False,'SITLStarted':False,'APKCreated':False,'candidateCreated':False,
  'environment':{'JAVA_HOME':os.environ['JAVA_HOME'],'PATH':os.environ['PATH'],'PYTHONDONTWRITEBYTECODE':'1'},
  'singleAttempt':True,'compilerLogCapBytes':MAX,'resultOrTimeoutAdjusted':False,'newOnlyNamespace':str(N.relative_to(ROOT))}
 doc('helper-build01-entry.json',entry)
 spec=importlib.util.spec_from_file_location('g3_live_actual_helper_build',N/'build_helper.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 sys.path[:0]=[str(ROOT/'planning/betasimrc02/g3live/runtime/source'),str(ROOT)];os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
 from aeris_runtime.candidate import allocated_artifact_union
 pool=ROOT/'evidence/nativejournal17/candidates';pool_before=allocated_artifact_union(pool);real_run=subprocess.run;calls=[];retained=0
 def trace(argv,*args,**kwargs):
  nonlocal retained
  if len(calls)>=2 or argv[0]not in(str(J/'bin/javac'),str(D8)):raise RuntimeError('UNEXPECTED_COMPILER_TRACE_COMMAND')
  if shutil.disk_usage(ROOT).free<10*2**30+64*2**20:raise RuntimeError('PRETOOL_DISK_ADMISSION_REFUSED')
  ordinal=len(calls)+1;started=time.monotonic_ns();result=None;failure=None
  try:result=real_run(argv,*args,**kwargs)
  except BaseException as exc:failure=exc
  stdout=result.stdout if result is not None else getattr(failure,'stdout',b'')or b''
  stderr=result.stderr if result is not None else getattr(failure,'stderr',b'')or b''
  if not isinstance(stdout,bytes)or not isinstance(stderr,bytes):raise RuntimeError('EXPECTED_RAW_COMPILER_BYTES')
  out=stdout[:max(0,MAX-retained)];retained+=len(out);err=stderr[:max(0,MAX-retained)];retained+=len(err)
  row={'format':'aeris-g3-live-original-compiler-command','version':1,'ordinal':ordinal,'argv':argv,'cwd':str(ROOT),
   'startedHostNs':started,'finishedHostNs':time.monotonic_ns(),'exit':None if result is None else result.returncode,
   'stdoutRef':write('helper-build01-tool%02d.stdout.bin'%ordinal,out),'stderrRef':write('helper-build01-tool%02d.stderr.bin'%ordinal,err),
   'retainedCompleteOriginal':len(out)==len(stdout)and len(err)==len(stderr),'observedStdoutBytes':len(stdout),'observedStderrBytes':len(stderr),
   'failure':None if failure is None else type(failure).__name__+':'+str(failure),'timeoutSecondsUnchanged':kwargs.get('timeout')}
  calls.append(row);doc('helper-build01-tool%02d.json'%ordinal,row)
  if failure is not None:raise failure
  if not row['retainedCompleteOriginal']:raise RuntimeError('COMPILER_TRACE_OVERFLOW_ORIGINAL_PREFIX_PRESERVED')
  return result
 module.subprocess.run=trace;out=io.StringIO();err=io.StringIO();failure=None;started=time.monotonic_ns()
 try:
  with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):module.main(['--android-jar',str(ANDROID),'--d8',str(D8),'--execute'])
 except BaseException as exc:failure=exc
 finally:module.subprocess.run=real_run
 stdout=out.getvalue().encode();stderr=err.getvalue().encode()
 outer_out=write('helper-build01.stdout.bin',stdout[:MAX]);outer_err=write('helper-build01.stderr.bin',stderr[:MAX])
 after=old_seal();outputs={}
 for name in('native-g3.jar','helper-build.json'):
  p=N/name
  if p.exists():outputs[name]={'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p),'device':p.stat().st_dev,'inode':p.stat().st_ino,'links':p.stat().st_nlink}
 result={'format':'aeris-g3-live-actual-helper-build-result','version':1,'status':'BUILT_NOT_ANDROID_QUALIFIED'if failure is None else'FAILED_FIRST_ATTEMPT_NO_RETRY',
  'failure':None if failure is None else type(failure).__name__+':'+str(failure),'startedHostNs':started,'finishedHostNs':time.monotonic_ns(),
  'stdoutRef':outer_out,'stderrRef':outer_err,'retainedCompleteOuterOutputs':len(stdout)<=MAX and len(stderr)<=MAX,
  'compilerCommands':calls,'outputs':outputs,'artifactPool':str(pool.relative_to(ROOT)),'artifactAllocatedBeforeBytes':pool_before,
  'artifactAllocatedAfterBytes':allocated_artifact_union(pool),'artifactCapBytes':32*2**20,'oldSourceUnchanged':before==after,
  'oldSourceCount':len(after),'oldSourceSHA256After':hashlib.sha256(json.dumps(after,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
  'sourcesUnchanged':all(sha(N/name)==row['sha256']for name,row in sources.items()),'freeBytes':shutil.disk_usage(ROOT).free,
  'temporaryCompilerDirectoriesRemaining':[str(p.relative_to(ROOT))for p in N.glob('codex-tmp-g3-native-build-*')],
  'AndroidStarted':False,'SITLStarted':False,'AVDCreated':False,'APKCreated':False,'candidateCreated':False,'productionSigned':False,'qualification':'NOT_CHECKED'}
 doc('helper-build01-result.json',result);print(json.dumps(result,indent=2))
 if failure is not None:raise SystemExit(1)

if __name__=='__main__':main()
