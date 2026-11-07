"""One bounded cached development build; no installation or runtime launch."""
from pathlib import Path
import datetime,gzip,hashlib,io,json,os,shutil,stat,subprocess,tarfile,time,zipfile,sys
N=Path(__file__).resolve().parent;R=N.parents[2];E=R/'evidence/betaandroid01';OUT=R/'evidence/nativejournal17/candidates';WORK=N/'.build'
JAVA=Path('/opt/homebrew/opt/openjdk/libexec/openjdk.jdk/Contents/Home')
TOOLS=Path('/opt/homebrew/share/android-commandlinetools/build-tools/36.0.0');ANDROID=TOOLS.parents[1]/'platforms/android-37.0/android.jar'
CERT='3b3652341ec954f4640892e73df124f41cbb0efc81ace1d6ba83cfdddd319800';CAP=22*2**20
def sha(raw):return hashlib.sha256(raw).hexdigest()
def inputs():return sorted([*N.glob('src/**/*.java'),N/'AndroidManifest.xml',*N.glob('protocols/*.json'),Path(__file__).resolve()])
def pins():return{str(p.relative_to(R)):sha(p.read_bytes())for p in inputs()}
def main():
 assert shutil.disk_usage(R).free>=10*2**30+288*2**20,'BUILD_FLOOR_AND_SCRATCH_RESERVE'
 assert not WORK.exists()and not(E/'fresh-native-build01.json').exists()and not(E/'fresh-native-build-log01.json').exists(),'ONE_BUILD_ATTEMPT'
 stage=json.loads((E/'stage04.json').read_bytes())
 for name,h in {**stage['originalSourcePins'],**stage['stagedPins']}.items():assert sha((R/name).read_bytes())==h,'SOURCE_DRIFT:'+name
 sys.path[:0]=[str(R/'planning/betarc01/active/source'),str(R)];os.environ['AERIS_REPOSITORY_ROOT']=str(R)
 from aeris_runtime.candidate import allocated_artifact_union
 union=lambda:allocated_artifact_union(OUT)
 selected=pins();assert len(selected)==18 and len(list(N.glob('src/**/*.java')))==14,'EXACT_FRESH_NATIVE18'
 source=sha(json.dumps(selected,sort_keys=True).encode());archive_bound=sum(p.stat().st_size+2048 for p in inputs())+131072;apk_bound=256*1024
 before=union();assert before+archive_bound+apk_bound+32768<=CAP,'CUMULATIVE22MIB_BUILD_FORECAST'
 logs=[];success=False;failure=None
 def scratch():return sum(p.stat().st_size for p in WORK.rglob('*')if p.is_file())
 def run(argv):
  assert shutil.disk_usage(R).free>=10*2**30+256*2**20 and scratch()<=32*2**20,'BUILD_LIVE_RESOURCE_GUARD'
  env={k:v for k,v in os.environ.items()if k not in('JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS')};env['JAVA_HOME']=str(JAVA);env['PYTHONDONTWRITEBYTECODE']='1'
  start=time.monotonic_ns();p=subprocess.run([str(x)for x in argv],cwd=R,env=env,capture_output=True,text=True,timeout=90)
  logs.append({'argv':[str(x)for x in argv],'exit':p.returncode,'startedHostNs':start,'finishedHostNs':time.monotonic_ns(),'stdout':p.stdout,'stderr':p.stderr})
  assert len((p.stdout+p.stderr).encode())<=65536 and p.returncode==0,'BUILD_TOOL_FAILED:'+str(argv[0]);assert scratch()<=32*2**20,'SCRATCH32MIB';return p.stdout+p.stderr
 archive=OUT/(source+'-inputs.tar.gz')
 try:
  WORK.mkdir();assert not archive.exists()
  with archive.open('xb')as target:
   with gzip.GzipFile(fileobj=target,mode='wb',mtime=0)as stream:
    with tarfile.open(fileobj=stream,mode='w')as tar:
     for p in inputs():tar.add(p,arcname=str(p.relative_to(R)),recursive=False)
   target.flush();os.fsync(target.fileno())
  assert archive.stat().st_size<=archive_bound
  classes=WORK/'classes';classes.mkdir();run([JAVA/'bin/javac','-J-Xmx256m','-source','8','-target','8','-bootclasspath',str(TOOLS/'core-lambda-stubs.jar')+os.pathsep+str(ANDROID),'-d',classes,*sorted(N.glob('src/**/*.java'))])
  assets=WORK/'assets';assets.mkdir()
  for p in N.glob('protocols/*.json'):shutil.copyfile(p,assets/p.name)
  identity={'format':'aeris-betasim-product-source-identity','version':1,'sourceSHA256':source,'package':'vn.rtr.aeris.betasim09','productKind':'BETASIM_INTEGRATED','productProtocolSHA256':sha((N/'protocols/product-protocol.json').read_bytes()),'journalLifecycleProtocolSHA256':sha((N/'protocols/journal-lifecycle17.json').read_bytes()),'production':False,'development':True,'M1OperationalProviderIncluded':False,'freshRegistry17':True}
  (assets/'source-identity.json').write_text(json.dumps(identity,sort_keys=True)+'\n')
  run([TOOLS/'aapt2','link','-I',ANDROID,'--manifest',N/'AndroidManifest.xml','-A',assets,'-o',WORK/'unsigned.apk'])
  dex=WORK/'dex';dex.mkdir();run([TOOLS/'d8','-JXmx256m','--min-api','26','--lib',ANDROID,'--output',dex,*sorted(classes.rglob('*.class'))])
  with zipfile.ZipFile(WORK/'unsigned.apk','a')as z:z.write(dex/'classes.dex','classes.dex')
  with zipfile.ZipFile(WORK/'unsigned.apk')as z:
   code=z.read('classes.dex');assert b'Lvn/rtr/aeris/mission/FreshRegistryReceiver17;'in code and b'Lvn/rtr/aeris/mission/ProductActivity;'in code
   assert b'Lvn/rtr/aeris/control01/'not in code,'NO_HIDDEN_LEGACY_CONTROL'
  run([TOOLS/'zipalign','-f','4',WORK/'unsigned.apk',WORK/'aligned.apk'])
  keys=R/'.local/native31';run([TOOLS/'apksigner','sign','--ks',keys/'development.p12','--ks-key-alias','native31-development','--ks-pass','file:'+str(keys/'password'),'--out',WORK/'signed.apk',WORK/'aligned.apk'])
  signature=run([TOOLS/'apksigner','verify','--verbose','--print-certs',WORK/'signed.apk']);assert CERT in signature
  raw=(WORK/'signed.apk').read_bytes();assert len(raw)<=apk_bound and union()+((len(raw)+4095)//4096)*4096+32768<=CAP,'CUMULATIVE22MIB_FINAL'
  apk=OUT/(sha(raw)+'.apk');assert not apk.exists()
  with apk.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
  apk.chmod(0o444);archive.chmod(0o444);assert pins()==selected,'BUILD_SOURCE_CHANGED'
  receipt={'format':'aeris-development-build','version':2,'productKind':'BETASIM_INTEGRATED','package':'vn.rtr.aeris.betasim09','activity':'vn.rtr.aeris.mission.ProductActivity','sourcePins':selected,'sourceCount':len(selected),'sourceSHA256':source,'apk':str(apk.relative_to(R)),'sha256':sha(raw),'bytes':len(raw),'inputArchive':str(archive.relative_to(R)),'inputArchiveSHA256':sha(archive.read_bytes()),'productProtocolSHA256':identity['productProtocolSHA256'],'journalLifecycleProtocolSHA256':identity['journalLifecycleProtocolSHA256'],'certificateSHA256':CERT,'signature':signature,'productionSigning':False,'freshRegistry17Authorized':True,'installOrRuntimeLaunch':False,'stageReceiptSHA256':sha((E/'stage04.json').read_bytes()),'artifactUnionBeforeBytes':before,'artifactUnionAfterBytes':union(),'toolPins':{str(p):sha(p.read_bytes())for p in[TOOLS/'aapt2',TOOLS/'d8',TOOLS/'apksigner',TOOLS/'zipalign',JAVA/'bin/javac',JAVA/'bin/java',ANDROID]},'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
  with(E/'fresh-native-build01.json').open('x')as f:json.dump(receipt,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  success=True;print(json.dumps({k:receipt[k]for k in('apk','sha256','sourceSHA256','bytes','artifactUnionAfterBytes')}))
 except BaseException as error:failure=type(error).__name__+':'+str(error);raise
 finally:
  size=scratch()
  if WORK.exists():shutil.rmtree(WORK)
  with(E/'fresh-native-build-log01.json').open('x')as f:json.dump({'success':success,'failure':failure,'logs':logs,'scratchBytes':size,'scratchRemoved':str(WORK.relative_to(R)),'existsAfter':WORK.exists()},f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
if __name__=='__main__':main()
