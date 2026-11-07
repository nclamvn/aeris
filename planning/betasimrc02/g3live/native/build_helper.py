"""Source-held engineering helper build, inspect-only unless --execute.

Requires existing SDK tools; never downloads, signs an APK or runs Android.
Publishing charges the existing 32MiB cumulative artifact pool, not an uncounted
readonly-input exemption. Source/runtime admission remains a separate gate.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
CAP=32*2**20;MAX_JAR=256*1024;MAX_RECEIPT=8192
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(v,n):
    if not v:raise ValueError('G3_HELPER_BUILD_'+n)
def encoded(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def tools(args):
    return {'androidJar':Path(args.android_jar).absolute()if args.android_jar else None,
            'd8':Path(args.d8).absolute()if args.d8 else None,
            'javac':Path(shutil.which('javac'))if shutil.which('javac')else None}
def main(argv=None):
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--android-jar');p.add_argument('--d8');p.add_argument('--execute',action='store_true')
    args=p.parse_args(argv);selected=tools(args)
    inputs={n:sha(HERE/n)for n in('AndroidG3Native.java','identity.sh','run.sh')}
    missing=[n for n,path in selected.items()if path is None or not path.is_file()]
    result={'format':'aeris-g3-native-helper-build-inspection','status':'MISSING_EXISTING_PLATFORM_TOOLS_NO_BUILD'if missing else'INSPECTED_NO_BUILD',
      'missing':missing,'sourcePins':inputs,'runtimeOutputs':['planning/betasimrc02/g3live/native/native-g3.jar','planning/betasimrc02/g3live/native/helper-build.json'],
      'newBinaryClassification':'NEW_ARTIFACT_CHARGED_CUMULATIVE_POOL_NOT_OLD_READONLY_INPUT',
      'artifactCapBytes':CAP,'maximumJarBytes':MAX_JAR,'maximumReceiptBytes':MAX_RECEIPT,
      'AndroidStarted':False,'APKCreated':False,'productionSigned':False,'buildPerformed':False}
    if not args.execute:print(json.dumps(result,indent=2));return
    need(not missing,'PLATFORM_TOOLS_NOT_INSTALLED_NO_FALLBACK')
    need(not(HERE/'native-g3.jar').exists()and not(HERE/'helper-build.json').exists(),'OUTPUTS_EXIST_NO_OVERWRITE')
    need(shutil.disk_usage(ROOT).free>=10*2**30+64*2**20,'DISK_FLOOR_AND_COMPILER_RESERVE')
    os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(ROOT/'planning/betasimrc02/g3live/runtime/source'),str(ROOT)]
    from aeris_runtime.candidate import allocated_artifact_union
    pool=ROOT/'evidence/nativejournal17/candidates';current=allocated_artifact_union(pool)
    need(current+MAX_JAR+MAX_RECEIPT+8*4096<=CAP,'CUMULATIVE_ARTIFACT_RESERVATION')
    for path in selected.values():need(not any(q.is_symlink()for q in[path,*path.parents]),'EXPLICIT_TOOL_NO_ALIAS')
    with tempfile.TemporaryDirectory(prefix='codex-tmp-g3-native-build-'+datetime.date.today().strftime('%Y%m%d')+'-',dir=HERE)as scratch:
        work=Path(scratch);classes=work/'classes';dex=work/'dex';classes.mkdir();dex.mkdir()
        commands=[[str(selected['javac']),'-encoding','UTF-8','-source','11','-target','11','-classpath',str(selected['androidJar']),'-d',str(classes),str(HERE/'AndroidG3Native.java')]]
        logs=[]
        def run(argv):
            r=subprocess.run(argv,cwd=ROOT,capture_output=True,timeout=60,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            need(len(r.stdout)<=32768 and len(r.stderr)<=32768,'BUILD_OUTPUT_BOUND')
            logs.append({'argv':argv,'exit':r.returncode,'stdout':r.stdout.decode(errors='replace'),'stderr':r.stderr.decode(errors='replace')})
            need(r.returncode==0,'TOOL_EXIT_NONZERO_NO_PUBLICATION')
            need(sum(x.stat().st_size for x in work.rglob('*')if x.is_file())<=8*2**20,'COMPILER_OUTPUT8M')
        run(commands[0]);classjar=work/'classes.jar'
        with zipfile.ZipFile(classjar,'w',compression=zipfile.ZIP_STORED)as z:
            for path in sorted(classes.rglob('*.class')):
                info=zipfile.ZipInfo(str(path.relative_to(classes)),date_time=(1980,1,1,0,0,0));z.writestr(info,path.read_bytes())
        run([str(selected['d8']),'--lib',str(selected['androidJar']),'--min-api','33','--output',str(dex),str(classjar)])
        dexfile=dex/'classes.dex';need(dexfile.is_file()and not dexfile.is_symlink(),'DEX_OUTPUT')
        jar=work/'native-g3.jar'
        with zipfile.ZipFile(jar,'w',compression=zipfile.ZIP_STORED)as z:
            info=zipfile.ZipInfo('classes.dex',date_time=(1980,1,1,0,0,0));z.writestr(info,dexfile.read_bytes())
        need(jar.stat().st_size<=MAX_JAR,'DEX_JAR256K')
        receipt={'format':'aeris-g3-native-helper-build-binding','version':1,'sourceSHA256':inputs['AndroidG3Native.java'],
          'binarySHA256':sha(jar),'wrapperSHA256':{n:inputs[n]for n in('identity.sh','run.sh')},'developmentOnly':True,
          'sourcePins':inputs,'toolsSHA256':{k:sha(v)for k,v in selected.items()},'minimumAndroidAPI':33,
          'artifactClassification':'NEW_CUMULATIVE_ARTIFACT','rawToolOutputs':logs,'AndroidStarted':False,'APKCreated':False}
        raw_receipt=encoded(receipt);need(len(raw_receipt)<=MAX_RECEIPT,'BUILD_RECEIPT8K')
        need(all(sha(HERE/name)==digest for name,digest in inputs.items()),'INPUT_SOURCE_CHANGED_DURING_BUILD')
        values=[('native-g3.jar',jar.read_bytes()),('helper-build.json',raw_receipt)]
        need(allocated_artifact_union(pool)+sum(((len(b)+4095)//4096)*4096 for _,b in values)+8*4096<=CAP,'PUBLICATION_ARTIFACT32M')
        for name,raw in values:
            need(shutil.disk_usage(ROOT).free-len(raw)>=10*2**30+256*2**20,'PUBLICATION_DISK_FLOOR')
            obj=pool/'objects'/hashlib.sha256(raw).hexdigest()
            if obj.exists():need(obj.is_file()and not obj.is_symlink()and sha(obj)==obj.name,'IMMUTABLE_OBJECT_EXACT')
            else:
                with obj.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
                obj.chmod(0o444)
            os.link(obj,HERE/name)
        for directory in(pool/'objects',HERE):
            fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(fd)
            finally:os.close(fd)
        need(allocated_artifact_union(pool)<=CAP,'FINAL_ARTIFACT32M')
    print(json.dumps({'status':'HELPER_BUILT_NEW_ARTIFACTS_HELD_NOT_ANDROID_QUALIFICATION','sourcePins':inputs,
      'jarSHA256':sha(HERE/'native-g3.jar'),'receiptSHA256':sha(HERE/'helper-build.json'),'AndroidStarted':False,'APKCreated':False}))

if __name__=='__main__':main()
