"""One owned SDK console-stop request. ACK never proves process exit or storage."""
from pathlib import Path
import hashlib,json,os,re,stat,time
from .metadata_budget import capture_command,encoded
from .native17 import decode
SERIAL='emulator-5582';PORT=5582
ACKS=(b'OK: killing emulator, bye bye\r\n',b'OK: killing emulator, bye bye\n',b'OK: killing emulator, bye bye\r\nOK\r\n',b'OK: killing emulator, bye bye\nOK\n')
def need(value,code):
 if not value:raise RuntimeError('SDK_STOP05_'+code)
def integer(v,minimum=0):return type(v)is int and minimum<=v<2**63
def digest(raw):return hashlib.sha256(raw).hexdigest()
def original(path,maximum=131072):
 path=Path(path)
 from .member_pack import selected_logical_path,logical_original
 if selected_logical_path(path):return logical_original(path,maximum)
 need(path.is_absolute()and path.is_file()and not any(p.is_symlink()for p in[path,*path.parents])and path.stat().st_size<=maximum,'ORIGINAL_REGULAR_BOUND');raw=path.read_bytes();need(len(raw)<=maximum,'ORIGINAL_READ_BOUND');return raw
def listener(raw,pid):
 need(integer(pid,1)and type(raw)is bytes and 0<len(raw)<=2048 and raw.endswith(b'\n')and all(n==10 or 32<=n<=126 for n in raw),'LISTENER_PID_OR_TERMINATED_ASCII_BOUND')
 lines=raw[:-1].decode('ascii').split('\n');need(len(lines)in(4,6)and all(lines)and lines[0]=='p'+str(pid)and lines[1].startswith('c')and 1<len(lines[1])<=129 and bool(lines[1][1:].strip()),'EXACT_OWNED_LOOPBACK_LISTENER');fds=set();addresses=set()
 for i in range(2,len(lines),2):
  fd=re.fullmatch(r'f(0|[1-9][0-9]{0,9})([rwu]?)',lines[i]);address=lines[i+1];need(fd is not None and int(fd[1])<2**31 and int(fd[1])not in fds and address in('n127.0.0.1:5582','n[::1]:5582')and address not in addresses,'EXACT_UNIQUE_LOOPBACK_FD_PAIR');fds.add(int(fd[1]));addresses.add(address)
 need('n127.0.0.1:5582'in addresses,'REQUIRED_IPV4_CONSOLE_ROUTE');return True
def bootstrap_boot(root,candidate):
 """Join an available existing SDK sample, never issue a bootstrap mutation."""
 path=Path(root).parent/'reports/coldboot-h13.json'
 from .release_plan_h13 import role_for_slot
 from .installclosure_h4 import original_command
 from .paths import repository
 if candidate=='9be2101b65340451f7e8642599201f68a4bb2508b8e3c398af9d7f6ca6e11b56'and Path(root)==repository()/'evidence/betarc01/m1105/guardian':
  need(not path.exists(),'HISTORICAL_FORENSIC_HAS_NO_SDK_SAMPLE');return None
 if candidate=='994f88fa1eeb5e744c42164ef87349a9896a7e6f161523a69b70af18598e3e0c'and Path(root)==repository()/'evidence/betarc01/m1605/guardian':
  need(not path.exists(),'HISTORICAL_FORENSIC_HAS_NO_SDK_SAMPLE');return None
 name,role=role_for_slot(Path(root).parent.name)
 if name not in('sdk-first','sdk-second')and not path.exists():return None
 fresh=Path(root).parent/'reports/fresh-sdk.json'
 if fresh.exists():
  need(not path.exists()and name in('sdk-first','sdk-second'),'ONE_EXACT_SDK_SAMPLE_FORMAT')
  from types import SimpleNamespace
  from .fresh_qualification import verify_sdk
  raw=original(fresh);value=decode(raw);scope=Path(root).parent
  selected=Path(os.environ['AERIS_CANDIDATE_DIR'])
  if '!/' in __file__:
   from .runtime_zip import archive_identity, selected_candidate
   base,manifest,_=selected_candidate(archive_identity(),candidate)
   need(selected==base,'FRESH_SELECTED_SOURCE')
  else:
   need(selected.name==candidate,'FRESH_SELECTED_SOURCE')
   manifest=decode(original(selected/'candidate.json',2*2**20))
  owner=SimpleNamespace(root=scope,digest=candidate,manifest=manifest,case={'device':SimpleNamespace(root=scope/'sessions'/role['run']/'android-api',adb=value['adb'])})
  proof=verify_sdk(owner,{'freshSDK':value})
  return {'bootUUID':proof['actualKernelBootUUID'],'reportSHA256':digest(raw),'commandRef':value['samples'][-1]['refs']['boot']}
 need(path.is_file(),'SDK_BOOT_ORIGINAL_REQUIRED')
 need(name in('sdk-first','sdk-second'),'SDK_SAMPLE_SCOPE');raw=original(path);v=decode(raw);need(v.get('candidateSHA256')==candidate and len(v.get('samples',[]))==2,'SDK_SAMPLE_SOURCE');api=Path(root).parent/'sessions'/role['run']/'android-api';ref=v['samples'][-1]['commandRefs']['boot'];row,out,_=original_command(api,ref,['cat','/proc/sys/kernel/random/boot_id']);boot=out.decode().strip();need(re.fullmatch(r'[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}',boot)is not None,'SDK_BOOT_ORIGINAL');return {'bootUUID':boot,'reportSHA256':digest(raw),'commandRef':ref}
def request_stop(child,process_start,spec,budget,root,check,deadline,receipt,*,adb_sha,now=time.monotonic_ns):
 """Only fixed source commands. Caller owns the unchanged overall25s wait."""
 candidate=os.environ.get('AERIS_CANDIDATE_SHA256');started=deadline-25_000_000_000;pid=child.pid;adb=spec['ADB'];receipt.update(format='aeris-owned-sdk-console-stop',version=1,candidateSHA256=candidate,SDKPID=pid,SDKProcessStart=process_start,serial=SERIAL,consolePort=PORT,startedHostNs=started,deadlineHostNs=deadline,queries=[],requestAttempts=0,sourceSpecCanonicalSHA256=digest(encoded(spec)),failure=None,status='NOT_DISPATCHED_NOT_ACCEPTANCE',SDKExit=None)
 def alive():
  check();need(type(pid)is int and pid>0 and child.pid==pid and child.poll()is None and list(child.args)==spec['argv'],'OWNED_LIVE_SOURCE_CHILD');need(now()<deadline,'ORIGINAL25S_DEADLINE')
 def query(name,argv,maximum):
  alive();begin=now();end=min(deadline,begin+2_000_000_000);row={'name':name,'argv':argv,'startedHostNs':begin,'deadlineHostNs':end,'finishedHostNs':None,'stdoutHex':None,'stderrHex':None,'exit':None,'captureComplete':False,'failure':None};receipt['queries'].append(row)
  try:
   value=capture_command(budget,'guardian',argv,deadline_ns=end,stdout_limit=maximum,stderr_limit=128,check_live=check);row.update(stdoutHex=value['stdout'].hex(),stderrHex=value['stderr'].hex(),exit=value['exit'],captureComplete=value['captureComplete'],failure=None if value['failure']is None else type(value['failure']).__name__+':'+str(value['failure'])[:192]);row['finishedHostNs']=now()
   if value['failure']is not None:raise value['failure']
   need(value['captureComplete']is True and type(value['exit'])is int and value['exit']==0 and value['stderr']==b''and row['finishedHostNs']<end,'COMPLETE_COMMAND_DEADLINE');return value['stdout']
  except BaseException as error:row['finishedHostNs']=now();row['failure']=type(error).__name__+':'+str(error)[:192];raise
 try:
  alive();need(type(candidate)is str and re.fullmatch('[a-f0-9]{64}',candidate)and type(process_start)is str and 0<len(process_start)<=128,'SOURCE_CONTEXT');need(spec['prerequisites']['adb']=={'path':adb,'sha256':adb_sha}and digest(Path(adb).read_bytes())==adb_sha,'PINNED_ADB_SOURCE');receipt['ADBExecutableSHA256']=adb_sha;receipt['bootstrapBoot']=bootstrap_boot(root,candidate)
  with (budget.cleanup_operation({'guardian':65536})if budget.metadata_phase()=='NORMAL_DRAIN'else budget.operation({'guardian':65536})):
   need(query('serial',[adb,'-s',SERIAL,'get-serialno'],64)==(SERIAL+'\n').encode(),'SERIAL_TARGET')
   if receipt['bootstrapBoot']is not None:need(query('boot',[adb,'-s',SERIAL,'shell','cat','/proc/sys/kernel/random/boot_id'],64)==(receipt['bootstrapBoot']['bootUUID']+'\n').encode(),'BOOT_TARGET')
   need(query('process-start',['ps','-p',str(pid),'-o','lstart='],256).decode().strip()==process_start,'PROCESS_START')
   listener(query('listener',['/usr/sbin/lsof','-nP','-a','-p',str(pid),'-iTCP:5582','-sTCP:LISTEN','-Fpcfn'],2048),pid)
   need(query('final-process-start',['ps','-p',str(pid),'-o','lstart='],256).decode().strip()==process_start,'FINAL_PROCESS_START');alive();receipt['requestAttempts']=1
   # ACK may arrive as the emulator exits, so don't require child still alive
   # after the one request. Health closing checks remain authoritative.
   begin=now();end=min(deadline,begin+2_000_000_000);row={'name':'kill','argv':[adb,'-s',SERIAL,'emu','kill'],'startedHostNs':begin,'deadlineHostNs':end,'finishedHostNs':None,'stdoutHex':None,'stderrHex':None,'exit':None,'captureComplete':False,'failure':None};receipt['queries'].append(row)
   value=capture_command(budget,'guardian',row['argv'],deadline_ns=end,stdout_limit=128,stderr_limit=128,check_live=check);row.update(finishedHostNs=now(),stdoutHex=value['stdout'].hex(),stderrHex=value['stderr'].hex(),exit=value['exit'],captureComplete=value['captureComplete'],failure=None if value['failure']is None else type(value['failure']).__name__+':'+str(value['failure'])[:192])
   if value['failure']is not None:raise value['failure']
   need(value['captureComplete']is True and type(value['exit'])is int and value['exit']==0 and value['stderr']==b''and value['stdout']in ACKS and row['finishedHostNs']<end,'COMPLETE_KILL_ACK_ONLY');receipt['status']='ONE_ACK_OBSERVED_NOT_SDK_EXIT_ACCEPTANCE';need(len(encoded(receipt))<=16384,'RECEIPT16KiB');return receipt
 except BaseException as error:receipt['failure']=type(error).__name__+':'+str(error)[:256];receipt['status']='FAILED_NOT_NORMAL_ACCEPTANCE';raise

def verify_stop(row,launch,spec,candidate):
 """Cold original request replay. Actual process0/capture is checked separately."""
 need(type(row)is dict and row.get('format')=='aeris-owned-sdk-console-stop'and type(row.get('version'))is int and row['version']==1 and row.get('status')=='ONE_ACK_OBSERVED_NOT_SDK_EXIT_ACCEPTANCE'and row.get('failure')is None and row.get('SDKExit')==0 and type(row.get('SDKExit'))is int and row.get('candidateSHA256')==candidate and integer(row.get('SDKPID'),1)and row['SDKPID']==launch['pid']and row.get('SDKProcessStart')==launch['processStart']and row.get('serial')==SERIAL and type(row.get('consolePort'))is int and row['consolePort']==PORT and type(row.get('requestAttempts'))is int and row['requestAttempts']==1 and row.get('forcedDisposal')is False and row.get('sourceSpecCanonicalSHA256')==digest(encoded(spec))and row.get('ADBExecutableSHA256')==spec['prerequisites']['adb']['sha256'],'NORMAL_REQUEST_CONTEXT');need(type(row['startedHostNs'])is int and type(row['deadlineHostNs'])is int and row['deadlineHostNs']-row['startedHostNs']==25_000_000_000,'ORIGINAL25S_REQUEST_DEADLINE');need(type(row.get('SDKExitObservedHostNs'))is int and row['startedHostNs']<=row['SDKExitObservedHostNs']<row['deadlineHostNs'],'SDK_EXIT_WITHIN_ORIGINAL_DEADLINE')
 pid=launch['pid'];adb=spec['ADB'];boot=row.get('bootstrapBoot');expected=[('serial',[adb,'-s',SERIAL,'get-serialno'])]+([]if boot is None else[('boot',[adb,'-s',SERIAL,'shell','cat','/proc/sys/kernel/random/boot_id'])])+[('process-start',['ps','-p',str(pid),'-o','lstart=']),('listener',['/usr/sbin/lsof','-nP','-a','-p',str(pid),'-iTCP:5582','-sTCP:LISTEN','-Fpcfn']),('final-process-start',['ps','-p',str(pid),'-o','lstart=']),('kill',[adb,'-s',SERIAL,'emu','kill'])];queries=row.get('queries');need(type(queries)is list and len(queries)==len(expected),'FINITE_QUERY_SEQUENCE');prior=row['startedHostNs']
 for q,(name,argv)in zip(queries,expected):
  need(q.get('name')==name and q.get('argv')==argv and q.get('captureComplete')is True and type(q.get('exit'))is int and q['exit']==0 and q.get('failure')is None and q.get('stderrHex')==''and all(type(q.get(k))is int for k in('startedHostNs','finishedHostNs','deadlineHostNs'))and prior<=q['startedHostNs']<=q['finishedHostNs']<q['deadlineHostNs']<=row['deadlineHostNs']and q['deadlineHostNs']==min(row['deadlineHostNs'],q['startedHostNs']+2_000_000_000),'QUERY_ORIGINAL_TIMING_CAPTURE');prior=q['finishedHostNs'];raw=bytes.fromhex(q['stdoutHex'])
  if name=='serial':need(raw==(SERIAL+'\n').encode(),'COLD_SERIAL')
  elif name=='boot':need(raw==(boot['bootUUID']+'\n').encode(),'COLD_BOOT')
  elif name.endswith('start'):need(raw.decode().strip()==launch['processStart'],'COLD_START')
  elif name=='listener':listener(raw,pid)
  else:need(raw in ACKS,'COLD_KILL_ACK')
 need(prior<=row['SDKExitObservedHostNs'],'SDK_EXIT_OBSERVED_AFTER_ACK_CAPTURE')
 return True

def normal_close(root,physical,candidate,manifest,*,spec=None):
 """After physical wait/EOF only; never reads a not-yet-written owner terminal."""
 root=Path(root);need(type(physical)is dict and type(physical.get('exit'))is int and physical['exit']==0 and type(physical.get('pid'))is int,'GUARDIAN_EXIT_ZERO');proc=decode(original(root/'diagnostics/guardian-process/close.json'));need(proc==physical,'ORIGINAL_PROCESS_CLOSE');childlaunch=decode(original(root/'diagnostics/guardian-process/launch.json'));need(childlaunch.get('pid')==physical['pid'],'ORIGINAL_GUARDIAN_PID')
 if spec is None:
  argv=childlaunch['argv'];need(argv.count('--spec')==1,'ORIGINAL_SPEC_ARG');spec=decode(original(Path(argv[argv.index('--spec')+1])))
 g=decode(original(root/'guardian/closure.json'));launch=decode(original(root/'guardian/launch.json'));need(type(g.get('exit'))is int and g['exit']==0 and g.get('failure')is None and g.get('exceptionalPhysicalDisposal')is False and g.get('cleanupNotes')==[]and g.get('durablyDrained')is True and g.get('APStarted')is False and g.get('flightAcceptance')is False and type(g.get('flightCommands'))is int and g['flightCommands']==0,'SDK_ZERO_NORMAL_CLOSURE');need(launch.get('guardianPID')==physical['pid']and launch.get('guardianSourceSHA256')==manifest['sourceSHA256']['aeris_runtime/emulator.py'],'NORMAL_SOURCE_PID')
 for caps,paths in[(physical.get('capture'),{'stdout':root/'diagnostics/guardian-process/stdout','stderr':root/'diagnostics/guardian-process/stderr'}),(g.get('outputCapture'),{'stdout':root/'guardian/console.txt'})]:
  need(type(caps)is dict and set(caps)==set(paths),'CAPTURE_ROLES')
  for name,path in paths.items():
   cap=caps[name]
   if cap.get('storageLayout')=='AERIS_SDK_RAW_CONSOLE_V1':
    from .sdk_raw_console import read_console
    raw=read_console(root,cap);need(path==root/'guardian/console.txt'and cap['producerPID']==launch['pid']and cap['parentPID']==launch['guardianPID']==physical['pid'],'RAW_CONSOLE_ORIGINAL_PROCESS');continue
   raw=original(path,500*1024)
   packed=cap.get('storageLayout')=='LOGICAL_MEMBER_PACK_V2'
   if packed:
    from .member_pack import read_reference
    need(path.parent.name=='guardian'and cap.get('logicalPath')==str(path)and cap.get('path')==str(path.parent/'normal-evidence.pack'),'CAPTURE_PACK_PATHS')
    need(read_reference(Path(cap['path']),cap['logicalReference'],require_sealed=True)==raw,'CAPTURE_PACK_ORIGINAL')
   need((packed or cap.get('path')==str(path))and integer(cap.get('bytes'))and cap['bytes']==len(raw)and cap.get('captureComplete')is True and cap.get('failure')is None,'CAPTURE_ORIGINAL_COMPLETE')
   if path.parent.name=='guardian-process':need(raw==b'','GUARDIAN_EMPTY_CAPTURE')
 sync=g.get('guestSyncH4');need(type(sync)is dict and sync.get('format')=='aeris-h4-guarded-guest-sync'and type(sync.get('version'))is int and sync['version']==1 and sync.get('flightAcceptance')is False and sync.get('freshBootQualificationStillRequired')is True and sync.get('argv')==[spec['ADB'],'-s',SERIAL,'shell','sync']and type(sync.get('exit'))is int and sync['exit']==0 and sync.get('captureComplete')is True and sync.get('failure')is None and sync.get('stdoutHex')==sync.get('stderrHex')==''and sync.get('status')=='BARRIER_OBSERVED_NOT_STORAGE_CERTIFICATION'and all(integer(sync.get(k))for k in('startedHostNs','finishedHostNs','deadlineHostNs'))and sync['deadlineHostNs']-sync['startedHostNs']==2_000_000_000 and sync['startedHostNs']<=sync['finishedHostNs']<sync['deadlineHostNs'],'GENUINE_GUEST_SYNC')
 for key in('managedBefore','managedAfter'):
  value=g.get(key);need(type(value)is dict and value.get('nonaccepting')is True and type(value.get('inventory'))is dict and value['inventory'].get('failure')is None,'DURABLE_MANAGED_CENSUS')
 health=g.get('health');audit=None if type(health)is not dict else health.get('audit');need(type(health)is dict and health.get('durablyDrained')is True and health.get('failure')is None and type(audit)is dict and audit.get('durablyDrained')is True and all(integer(audit.get(k))for k in('pendingRows','producedSeq','committedSeq','bytes'))and audit['pendingRows']==0 and audit['producedSeq']==audit['committedSeq'],'DRAINED_HEALTH_AUDIT');raw=original(root/'guardian/health-audit.bin',3*2**20)
 packed=audit.get('storageLayout')=='LOGICAL_MEMBER_PACK_V2'
 need((packed and audit.get('path')==str(root/'guardian/normal-evidence.pack')and audit.get('logicalPath')==str(root/'guardian/health-audit.bin')or not packed and audit.get('path')==str(root/'guardian/health-audit.bin'))and audit.get('bytes')==len(raw)and audit.get('sha256')==digest(raw),'AUDIT_ORIGINAL_BYTES')
 from .host_health import verify_audit_prefix,HEADER
 finalref={'path':audit['path'],'bytes':audit['bytes'],'sha256':audit['sha256'],'throughSeq':audit['committedSeq'],'durable':True}
 if packed:finalref.update(storageLayout=audit['storageLayout'],logicalPath=audit['logicalPath'],logicalReference=audit['logicalReference'])
 verify_audit_prefix(finalref,'guardian',expected_root=root/'guardian')
 inventories={}
 offset=0
 while offset<len(raw):
  sequence,kind,size=HEADER.unpack_from(raw,offset);offset+=HEADER.size;payload=raw[offset:offset+size];offset+=size
  if kind==3:inventories[sequence]=decode(payload)
 for key in('managedBefore','managedAfter'):
  value=g[key];ref=value.get('auditRef');need(type(ref)is dict and integer(value.get('hostNs')),'CENSUS_ORIGINAL_REF');verify_audit_prefix(ref,'guardian',expected_root=root/'guardian');inventory=value['inventory'];need(all(integer(inventory.get(k))for k in('startedHostNs','completedHostNs'))and integer(ref.get('barrierHostNs'))and inventory['startedHostNs']<=inventory['completedHostNs']<=ref['barrierHostNs']<=value['hostNs'],'CENSUS_ORIGINAL_TIME_ORDER');sequence=inventory.get('auditSeq');need(integer(sequence,1)and sequence<=ref['throughSeq']and set(inventory)=={'startedHostNs','completedHostNs','counters','failure','auditSeq'}and encoded({k:v for k,v in inventory.items()if k!='auditSeq'})==encoded(inventories.get(sequence)),'CENSUS_ORIGINAL_KIND3_JOIN')
 stop=g.get('SDKStop');verify_stop(stop,launch,spec,candidate);need(sync['finishedHostNs']<=g['managedBefore']['auditRef']['barrierHostNs']<=g['managedBefore']['hostNs']<=stop['startedHostNs']<=stop['SDKExitObservedHostNs']<=g['managedAfter']['inventory']['startedHostNs'],'NORMAL_CLOSE_ORDER');need(health.get('managedBefore')==g['managedBefore']and health.get('managedAfter')==g['managedAfter'],'HEALTH_CENSUS_JOIN');need(stop.get('bootstrapBoot')==bootstrap_boot(root/'guardian',candidate),'AVAILABLE_BOOT_ORIGINAL_JOIN');return {'physicalClose':physical,'exceptional':False,'normalSDKAndGuardianExitZero':True,'flightAcceptance':False}
