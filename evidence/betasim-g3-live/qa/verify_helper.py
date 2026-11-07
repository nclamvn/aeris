"""Independent actual-build verifier: bytes only, no compiler/helper/Android run."""
from pathlib import Path
import hashlib,json,os,stat,struct,sys,zipfile,zlib
R=Path(__file__).resolve().parents[3];E=R/'evidence/betasim-g3-live';Q=E/'qa';N=R/'planning/betasimrc02/g3live/native'
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(x,n):
 if not x:raise ValueError(n)
def pin(p):
 p=Path(p);need(p.is_file()and not any(q.is_symlink()for q in[p,*p.parents]),'regular-no-symlink:'+str(p));raw=p.read_bytes();return {'path':str(p.relative_to(R))if p.is_relative_to(R)else str(p),'bytes':len(raw),'sha256':sha(raw)}
def ref(q):
 p=R/q['path'];a=pin(p);need(a['bytes']==q['bytes']and a['sha256']==q['sha256'],'original-ref:'+q['path']);return p.read_bytes()
def dex(raw):
 need(len(raw)>=112 and raw[:4]==b'dex\n'and raw[4:7]in(b'035',b'037',b'038',b'039',b'040')and raw[7]==0,'DEX_MAGIC')
 need(struct.unpack_from('<I',raw,8)[0]==zlib.adler32(raw[12:])&0xffffffff,'DEX_ADLER32')
 need(raw[12:32]==hashlib.sha1(raw[32:]).digest(),'DEX_SHA1')
 size,header,endian=struct.unpack_from('<III',raw,32);need(size==len(raw)and header==112 and endian==0x12345678,'DEX_HEADER')
 counts={}
 for name,at,width in [('string',56,4),('type',64,4),('proto',72,12),('field',80,8),('method',88,8),('class',96,32)]:
  count,offset=struct.unpack_from('<II',raw,at);need(count>=0 and(count==0 and offset==0 or offset>=112 and offset+count*width<=len(raw)),'DEX_TABLE_'+name);counts[name]=(count,offset)
 data_size,data_offset=struct.unpack_from('<II',raw,104);need(data_offset>=112 and data_offset+data_size==size,'DEX_DATA')
 strings=[]
 for i in range(counts['string'][0]):
  at=struct.unpack_from('<I',raw,counts['string'][1]+4*i)[0];need(data_offset<=at<len(raw),'DEX_STRING_OFFSET');cursor=at
  for _ in range(5):
   q=raw[cursor];cursor+=1
   if q<128:break
  else:raise ValueError('DEX_ULEB')
  end=raw.index(b'\0',cursor);strings.append(raw[cursor:end].decode('utf8',errors='replace'))
 types=[]
 for i in range(counts['type'][0]):
  ix=struct.unpack_from('<I',raw,counts['type'][1]+4*i)[0];need(ix<len(strings),'DEX_TYPE');types.append(strings[ix])
 classes=[]
 for i in range(counts['class'][0]):
  ix=struct.unpack_from('<I',raw,counts['class'][1]+32*i)[0];need(ix<len(types),'DEX_CLASS');classes.append(types[ix])
 need('LAndroidG3Native;'in classes and 'Landroid/os/SystemClock;'in types and 'Landroid/system/Os;'in types,'DEX_EXPECTED_HELPER_AND_ANDROID_TYPES')
 return {'version':raw[4:7].decode(),'bytes':len(raw),'tableCounts':{k:q[0]for k,q in counts.items()},'definedClasses':classes,'internalChecksumsVerified':True}
entry=json.loads((E/'helper-build01-entry.json').read_bytes());result=json.loads((E/'helper-build01-result.json').read_bytes());build=json.loads((N/'helper-build.json').read_bytes());checks=[]
def check(name,fn):
 try:value=fn();checks.append({'name':name,'pass':True,'detail':value})
 except Exception as e:checks.append({'name':name,'pass':False,'error':type(e).__name__+':'+str(e)})
jar_raw=(N/'native-g3.jar').read_bytes()
def zip_dex():
 with zipfile.ZipFile(N/'native-g3.jar')as z:
  need(z.namelist()==['classes.dex']and z.testzip()is None,'JAR_EXACT_ENTRY_AND_CRC');i=z.infolist()[0];need(i.date_time==(1980,1,1,0,0,0)and i.compress_type==zipfile.ZIP_STORED,'DETERMINISTIC_JAR_HEADER');raw=z.read('classes.dex')
  value=dex(raw)
  for pos,label in[(8,'checksum'),(12,'signature'),(32,'file-size')]:
   bad=bytearray(raw);bad[pos]^=1
   try:dex(bytes(bad))
   except ValueError:continue
   raise ValueError('CORRUPTED_DEX_ACCEPTED_'+label)
  return value
check('actual-JAR-DEX-structure-and-corruption-rejection',zip_dex)
def source_binding():
 for name,h in build['sourcePins'].items():need(pin(N/name)['sha256']==h==entry['source'][name]['sha256'],'SOURCE_'+name)
 need(build['sourceSHA256']==build['sourcePins']['AndroidG3Native.java']and build['binarySHA256']==sha(jar_raw),'SOURCE_BINARY')
 need(build['wrapperSHA256']=={n:build['sourcePins'][n]for n in('identity.sh','run.sh')}and build['minimumAndroidAPI']==33 and build['developmentOnly']is True,'WRAPPERS_MINAPI')
 return {'sourceSHA256':build['sourceSHA256'],'jarSHA256':sha(jar_raw),'minimumAPI':33}
check('source-wrapper-and-binary-binding',source_binding)
def tools():
 for name,q in entry['tools'].items():need(pin(Path(q['path']))==q,'TOOL_'+name)
 need(build['toolsSHA256']=={k:entry['tools'][k]['sha256']for k in('androidJar','d8','javac')},'RECEIPT_TOOLS')
 return {'verifiedTools':list(entry['tools']),'fullToolchainOuterTraceBoundByQA':True}
check('actual-tool-byte-hashes-including-java-d8jar',tools)
def logs():
 need(len(result['compilerCommands'])==len(build['rawToolOutputs'])==2,'TWO_COMMANDS');last=0
 for original,embedded in zip(result['compilerCommands'],build['rawToolOutputs']):
  q=json.loads((E/f'helper-build01-tool{original["ordinal"]:02d}.json').read_bytes());need(q==original,'ORIGINAL_COMMAND_RECORD')
  out=ref(q['stdoutRef']);err=ref(q['stderrRef']);need(q['exit']==0 and q['failure']is None and q['retainedCompleteOriginal']is True and last<=q['startedHostNs']<=q['finishedHostNs']<=q['startedHostNs']+60_000_000_000,'COMMAND_EXIT_CLOCK')
  last=q['finishedHostNs'];need(embedded=={'argv':q['argv'],'exit':0,'stdout':out.decode(),'stderr':err.decode()},'EMBEDDED_LOGS_EXACT')
 need(result['status']=='BUILT_NOT_ANDROID_QUALIFIED'and result['failure']is None,'RESULT_STATUS')
 ref(result['stdoutRef']);ref(result['stderrRef']);return {'compilerCalls':2,'javacExit':0,'d8Exit':0,'javacWarningPreserved':True}
check('actual-compiler-original-logs-and-receipt-join',logs)
def cas():
 pool=R/'evidence/nativejournal17/candidates';charged=0;objects=[]
 for name in('native-g3.jar','helper-build.json'):
  p=N/name;a=pin(p);o=pool/'objects'/a['sha256'];need(pin(o)['sha256']==a['sha256'],'CAS_SHA');s=p.stat();t=o.stat();need((s.st_dev,s.st_ino)==(t.st_dev,t.st_ino)and s.st_nlink==2 and not s.st_mode&0o222,'CAS_IMMUTABLE_HARDLINK');charged+=s.st_blocks*512;objects.append(a)
 need(result['artifactAllocatedAfterBytes']-result['artifactAllocatedBeforeBytes']==charged and result['artifactAllocatedAfterBytes']<=32*2**20,'CAS_DELTA_CAP')
 os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.path[:0]=[str(R/'planning/betasimrc02/g3live/runtime/source'),str(R)];from aeris_runtime.candidate import allocated_artifact_union
 current=allocated_artifact_union(pool);need(current==result['artifactAllocatedAfterBytes'],'CURRENT_CUMULATIVE_POOL')
 return {'chargedBytes':charged,'poolBefore':result['artifactAllocatedBeforeBytes'],'poolAfter':current,'cap':32*2**20,'outputs':objects}
check('cumulative-original-pool-actual-new-artifact-charge',cas)
def preserved():
 baseline=json.loads((E/'entry-baseline01.json').read_bytes());drift=[]
 for name,h in baseline['frozenG3SourceFiles'].items():
  p=R/name
  if not p.is_file()or sha(p.read_bytes())!=h:drift.append(name)
 need(len(baseline['frozenG3SourceFiles'])==210 and not drift,'OLD210_DRIFT:'+','.join(drift));need(not list(N.glob('codex-tmp-*')),'COMPILER_SCRATCH_REMAINS')
 return {'oldFiles':210,'drift':drift,'compilerScratchRemaining':[]}
check('frozen-old210-and-clean-compiler-scratch',preserved)
report={'format':'aeris-g3-live-independent-helper-byte-verification','version':1,'status':'PASS_BUILT_NOT_ANDROID_QUALIFIED'if all(x['pass']for x in checks)else'FAIL','checks':checks,'actualArtifactPins':{'jar':pin(N/'native-g3.jar'),'receipt':pin(N/'helper-build.json')},'outerBuildTracePins':[pin(E/n)for n in ['helper-build01-entry.json','helper-build01-result.json','helper-build01-tool01.json','helper-build01-tool02.json']],'provenance':'ACTUAL_COMPILER_LOGS_AND_ACTUAL_DEX_BYTES_READ_ONLY_VERIFICATION; NO_RECOMPILE_OR_ANDROID_EXECUTION','AndroidStarted':False,'SITLStarted':False,'candidateCreated':False,'APKCreated':False,'compilationPerformedByQA':False,'flightAcceptance':False};p=Q/('helper-verification%02d.json'%(len(list(Q.glob('helper-verification*.json')))+1));p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'passed':sum(x['pass']for x in checks),'count':len(checks),'failures':[x for x in checks if not x['pass']],'report':str(p)}))
