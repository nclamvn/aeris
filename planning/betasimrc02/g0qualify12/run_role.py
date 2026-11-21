"""One explicit role with original Root/authorization and durable exact raw IO.
No actor retry, old evidence change or hidden diagnostic quota is permitted.
"""
from pathlib import Path
import argparse,hashlib,json,os,selectors,signal,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from planning.betasimrc02.g0qualify12 import lifecycle as L,administrative as A
from planning.betasimrc02.g0qualify12.diagnostic_pack import canonical,sha,need,full_campaign_budget,ADMIN_BOUNDS,BASE_BOUND
HERE=L.EVIDENCE;NORMAL_ROLE_BYTES=2048;FAILURE_ROLE_BYTES=160*1024
RAW_CAPTURE_BYTES=131072;SUCCESS_STDOUT_BYTES=4096;FINAL_REPORT_RESERVE=8192

def prefix_budget(order,through,*,allocated,journal_bytes=0,completed=0,normal_allocated=0,source_eligibility=None):
 need(through in order and type(completed)is int and 0<=completed<=len(order)and set(order)==set(ADMIN_BOUNDS),'FINITE_EXACT_ROLE_PREFIX')
 need(type(normal_allocated)is int and 0<=normal_allocated<=36*1024 and(completed>0 or normal_allocated==0),'ORIGINAL_NORMAL_LAYOUT_WITNESS')
 value=full_campaign_budget(allocated=allocated,cap=L.LIMIT,source_eligibility=source_eligibility)
 # The total source normal container is36KiB including its4KiB append slack.
 # New completed bytes already counted in allocated replace ONLY this same
 # normal-layout obligation. No failed actor or old diagnostic credit exists.
 value['normalAlreadyAllocatedBytes']=normal_allocated
 value['futurePhysicalBoundBytes']-=normal_allocated
 value['projectedBytes']=allocated+value['futurePhysicalBoundBytes'];value['admitted']=value['projectedBytes']<=L.LIMIT
 value.update(through=through,completedRoles=completed,snapshotOnlyRuntimeGatesStillRequired=True)
 return value

def put_report(path,value,*,kind):
 bound=8192 if kind=='host' else 4096 if kind=='authorization' else 0
 from aeris_runtime.integrated_release import roles
 role_name=value.get('role');need(type(role_name)is str and role_name in roles()and value.get('slot')==roles()[role_name]['slot'],'SOURCE_AUTHORITY_ROLE')
 expected='qualify12-'+role_name+('-host01.json'if kind=='host'else'-authorization01.json')
 raw=canonical(value);need(bound and len(raw)<=bound and path.name==expected,'SOURCE_AUTHORITY_PAIR_BOUND')
 need(path.parent==ROOT/'evidence/betarc01/reports'and path.name.startswith('qualify12-')and not path.exists()and not any(p.is_symlink()for p in[path,*path.parents]),'ORIGINAL_AUTHORITY_REPORT_SCOPE')
 from aeris_runtime.metadata_campaign import disk_guard
 disk_guard(ROOT,bound);path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('xb')as stream:
  stream.write(raw);stream.flush();os.fsync(stream.fileno());need(os.fstat(stream.fileno()).st_blocks*512<=bound,'SOURCE_AUTHORITY_PAIR_PHYSICAL_BOUND')
 fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
 return {'path':str(path),'bytes':len(raw),'sha256':sha(raw)}

def build_argv(args,planned,selected,cap):
 argv=[sys.executable,'-I','-S','-B',str(ROOT/'planning/betasimrc02/g0qualify12/root.py'),'--candidate',str(selected),'--candidate-sha',args.candidate,'--role',args.role,'--execute-authorization',cap['path'],'--execute-authorization-sha',cap['sha256']]
 if planned['driver']in('native','maintenance','owner'):
  import shutil
  node=args.node or shutil.which('node');need(node is not None and Path(node).is_absolute()and Path(node).is_file(),'NATIVE_NODE_REQUIRED');argv+=['--node',node]
 if planned['driver']in('maintenance','owner','observe'):
  for name in('storage-anchor','storage-anchor-sha'):
   value=getattr(args,name.replace('-','_'));need(bool(value),'REQUIRED_'+name);argv+=['--'+name,value]
 if planned['driver']in('owner','observe'):
  need(bool(args.image),'REQUIRED_IMAGE');argv+=['--image',args.image]
 if planned['driver']=='owner':
  for value in args.gate_proof:argv+=['--gate-proof',value]
  if planned['kind']=='integrated':
   need(bool(args.accepted_short)and bool(args.accepted_short_sha),'REQUIRED_ORIGINAL_SHORT_PROOF');argv+=['--accepted-short',args.accepted_short,'--accepted-short-sha',args.accepted_short_sha]
 if planned['driver']=='maintenance':
  for value in args.approved_source:argv+=['--approved-source',value]
 if planned['driver']=='observe':
  need(bool(args.old_fault)and bool(args.old_fault_sha),'REQUIRED_ORIGINAL_OLD_FAULT');argv+=['--old-fault',args.old_fault,'--old-fault-sha',args.old_fault_sha]
 return argv

def main():
 parser=argparse.ArgumentParser(allow_abbrev=False);parser.add_argument('--candidate');parser.add_argument('--role',default='fresh-install');parser.add_argument('--through');parser.add_argument('--inspect-prefix-budget',action='store_true');
 for name in('node','image','storage-anchor','storage-anchor-sha','accepted-short','accepted-short-sha','old-fault','old-fault-sha'):parser.add_argument('--'+name)
 parser.add_argument('--gate-proof',action='append',default=[]);parser.add_argument('--approved-source',action='append',default=[]);args=parser.parse_args()
 sys.dont_write_bytecode=True;stage=ROOT/'planning/betasimrc02/g0qualify12/runtime/source'
 selected=ROOT/'evidence/nativejournal17/candidates'/args.candidate if args.candidate else None
 os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),PYTHONDONTWRITEBYTECODE='1')
 if selected is not None:os.environ.update(AERIS_CANDIDATE_DIR=str(selected),AERIS_CANDIDATE_SHA256=args.candidate)
 sys.path[:0]=[str(selected/'source'if selected else stage),str(ROOT)]
 from aeris_runtime.integrated_release import roles,config
 from planning.betasimrc02.g0qualify12 import lifecycle as L
 need(HERE==L.EVIDENCE and A.PACK.parent==L.EVIDENCE and all(p.parent==L.EVIDENCE for p in A.RAW.values()),'SINGLE_DIAGNOSTIC_SCOPE_BEFORE_REPORT_OR_DISPATCH')
 declared=roles();order=list(declared);need(args.role in order,'DECLARED_ROLE');through=args.through or('corridor'if order.index(args.role)<=order.index('corridor')else args.role)
 need(through in order and order.index(through)>=order.index(args.role),'REQUESTED_PREFIX_COVERS_ROLE')
 journal=A.open_journal();completed=A.progress(journal);rows=[];pending=None
 from aeris_runtime.product_inputs import CONTRACT
 from planning.betasimrc02.g0qualify12.history_phase import support_contract
 source_eligibility=support_contract(json.loads(CONTRACT.read_bytes()))
 q=prefix_budget(order,through,allocated=L.physical(L.ENVELOPE_ROOT),journal_bytes=0,completed=len(completed),normal_allocated=A.normal_layout_allocated(journal),source_eligibility=source_eligibility)
 if args.inspect_prefix_budget:print(json.dumps(q));return
 need(selected is not None and args.role==order[len(completed)],'EXACT_NEXT_SINGLE_ROLE')
 need(q['admitted'],'REQUESTED_ADMIN_PREFIX_CANNOT_FIT_UNCHANGED_ENVELOPE')
 from aeris_runtime.candidate import load
 from aeris_runtime.entry import module_origin_receipt
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.release_plan_h13 import role,case_root
 from aeris_runtime.monitor import host_power
 from planning.betasimrc02.g0qualify12.admission import assess
 from planning.betasimrc02.g0qualify12.reader_contract import rehearse
 from planning.betasimrc02.g0qualify12.root import preserved_failed_slot
 from types import SimpleNamespace
 manifest=load(selected,args.candidate);module_origin_receipt(selected);contract=require_closed_contract();planned=role(args.role);need(not case_root(args.role).exists(),'EXISTING_SLOT_NO_RETRY')
 preserved=preserved_failed_slot(manifest['productInputClosure']);spec=ROOT/config()['profileSpec'];raw=spec.read_bytes();reader=rehearse(SimpleNamespace(repo=ROOT,manifest=manifest,spec_path=spec,specSHA256=sha(raw),spec=json.loads(raw)))
 admission=assess(args.role);power=host_power();need(all(admission[k]is True for k in ('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')),'ORIGINAL_WHOLE_ADMISSION_REFUSED');need(power['AC']or power['batteryPercent']>=30,'ORIGINAL_POWER_REFUSED')
 if planned['driver']in('native','maintenance','owner')and args.node is None:
  import shutil
  args.node=shutil.which('node')
 source_sha=sha(Path(__file__).read_bytes())
 host={'format':'aeris-qualify12-root-host-qualification','version':1,'candidateSHA256':args.candidate,'role':args.role,'slot':planned['slot'],'status':'SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED','selectedModuleOriginVerified':True,
  'dispatchInput':vars(args),'sourceContractSHA256':sha(canonical(contract)),'readerRehearsalSHA256':sha(canonical(reader)),'preservedRetainedSlotsSHA256':sha(canonical(preserved)),
  'verifiers':{str(p.relative_to(ROOT)):sha(p.read_bytes())for p in(Path(__file__),ROOT/'planning/betasimrc02/g0qualify12/admission.py',ROOT/'planning/betasimrc02/g0qualify12/reader_contract.py',ROOT/'planning/betasimrc02/g0qualify12/root.py')},
  'admission':{k:admission[k]for k in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted','actualFreeBytes','requiredWholeFreeBytes','currentHostMetadataBytes','futureSharedMetadataBytes','metadataCapBytes','artifactCurrentBytes')},'admissionFullResultSHA256':sha(canonical(admission)),
  'hostPower':power,'adminPrefixBudget':q,'adminSourceSHA256':source_sha,'flightAcceptance':False,'automaticRetry':False,'authorityRestorable':False}

 host_ref=put_report(ROOT/'evidence/betarc01/reports'/('qualify12-'+args.role+'-host01.json'),host,kind='host')
 capsule={'format':'aeris-h13-root-role-execution-authorization','version':1,'status':'ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE','candidateSHA256':args.candidate,'role':args.role,'slot':planned['slot'],'rolePlanSHA256':sha((selected/'source/aeris_runtime/assets/release-plan-h13.json').read_bytes()),'userResumedActualExecution':True,'automaticRetry':False,'authorityRestorable':False,'hostQualificationRef':host_ref}
 cap=put_report(ROOT/'evidence/betarc01/reports'/('qualify12-'+args.role+'-authorization01.json'),capsule,kind='authorization')
 argv=build_argv(args,planned,selected,cap)
 maximum=1200 if planned['kind']=='integrated'else 600
 raw_start=A.offsets()
 intent={'kind':'intent','version':1,'role':args.role,'candidate':args.candidate,'argvSHA256':sha(canonical(argv)),'argvSourceRef':host_ref,'authorizationRef':cap,'adminSourceSHA256':source_sha,'maximumSeconds':maximum,'captureBoundBytes':RAW_CAPTURE_BYTES,'phaseEligibility':source_eligibility,'rawStart':raw_start,'startedHostNs':time.monotonic_ns()}
 journal.append('intent',canonical(intent),role=args.role,encoded_limit=NORMAL_ROLE_BYTES)
 result=capture_root(argv,role=args.role,candidate=args.candidate,maximum=maximum,raw_start=raw_start)
 print(json.dumps(result));raise SystemExit(0 if result['status'].startswith('ROOT_EXIT0')else 1)

def capture_root(argv,*,role,candidate,maximum,raw_start=None,spawn=subprocess.Popen):
 """Exact raw streams are durably appended as observed, without per-read framing.
 A runtime traceback/nonzero consumes the already funded failure disposition.
 Normal packing is assessed only after natural exit, never a reason to kill.
 """
 need(maximum in(600,1200)and role in ADMIN_BOUNDS,'ORIGINAL_DEADLINE_AND_ROLE')
 journal=A.open_journal();raw_start=A.offsets()if raw_start is None else raw_start
 need(raw_start==A.offsets(),'RAW_START_EXACT_PREFIX')
 row=[x for x in journal.state['rows']if x['role']==role]
 need(len(row)==1 and row[0]['kind']=='intent'and not row[0]['failure'],'EXACT_DURABLE_INTENT_BEFORE_SPAWN')
 from aeris_runtime.product_inputs import CONTRACT
 from planning.betasimrc02.g0qualify12.history_phase import support_contract,child_environment
 eligibility=support_contract(json.loads(CONTRACT.read_bytes()));need(eligibility['supported'],'UNKNOWN_SOURCE_ADDITIVE_PROFILE_REFUSED_BEFORE_ROOT_SPAWN')
 intent=json.loads(row[0]['raw']);need(intent.get('phaseEligibility')==eligibility,'ORIGINAL_ELIGIBILITY_CHANGED_BEFORE_DISPATCH')
 need(len(argv)>=5 and argv[0]==sys.executable and argv[1:4]==['-I','-S','-B']and argv[4]==str(ROOT/'planning/betasimrc02/g0qualify12/root.py'),'ISOLATED_HELD_ROOT_STARTUP_REQUIRED')
 need(intent.get('role')==role and intent.get('candidate')==candidate and intent.get('argvSHA256')==sha(canonical(argv)),'ORIGINAL_DISPATCH_ARGV_SOURCE_JOIN')
 role_encoded=row[0]['encodedBytes'];process=spawn(argv,cwd=ROOT,env=child_environment(),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 sel=selectors.DefaultSelector();start=time.monotonic_ns();output={'stdout':bytearray(),'stderr':bytearray()};durable_output={'stdout':bytearray(),'stderr':bytearray()};observed={k:0 for k in output};observed_sha={k:hashlib.sha256()for k in output};failure=None;complete=False;stop_deadline=None;runtime_failure=False
 try:
  for label,stream in [('stdout',process.stdout),('stderr',process.stderr)]:os.set_blocking(stream.fileno(),False);sel.register(stream,selectors.EVENT_READ,label)
  while sel.get_map():
   now=time.monotonic_ns()
   if failure is None and now-start>maximum*10**9:failure='OWNED_ROOT_TIMEOUT'
   if failure is not None and stop_deadline is None:
    if process.poll()is None:process.send_signal(signal.SIGTERM)
    stop_deadline=now+60*10**9
   if stop_deadline is not None and now>stop_deadline:raise TimeoutError('OWNED_ROOT_CLOSE_STILL_PENDING')
   for key,_ in sel.select(.2):
    count=sum(map(len,output.values()));block=os.read(key.fd,min(8192,RAW_CAPTURE_BYTES+1-count))
    if not block:sel.unregister(key.fileobj);continue
    observed[key.data]+=len(block);observed_sha[key.data].update(block)
    accepted=block[:max(0,RAW_CAPTURE_BYTES-count)]
    if accepted:
     output[key.data].extend(accepted)
     A.append_raw(key.data,accepted,start=raw_start,role_encoded_bytes=role_encoded)
     durable_output[key.data].extend(accepted)
    if len(accepted)!=len(block):failure='ORIGINAL_RAW_CAPTURE_128K_BOUND_INCOMPLETE_PREFIX';raise ValueError(failure)
    if key.data=='stderr':runtime_failure=True
   observed_exit=process.poll()
   if observed_exit is not None and observed_exit!=0:runtime_failure=True
  complete=True;code=process.wait(timeout=5)
 except BaseException as error:
  failure=failure or(type(error).__name__+':'+str(error))
  if process.poll()is None:
   process.send_signal(signal.SIGTERM)
   try:process.wait(timeout=60)
   except subprocess.TimeoutExpired:failure+=';OWNED_ROOT_CLOSE_STILL_PENDING'
  code=process.poll()
 finally:sel.close();process.stdout.close();process.stderr.close()
 typed=False
 try:
  value=json.loads(bytes(output['stdout']));typed=type(value)is dict and len(output['stdout'])<=SUCCESS_STDOUT_BYTES and not output['stderr']and type(value.get('status'))is str and bool(value['status'])and 'FAIL'not in value['status']
 except (ValueError,UnicodeError):pass
 status='ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE'if code==0 and failure is None and complete and typed else'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'
 result={'runtimeFailureObserved':runtime_failure or code not in(None,0),'kind':'result','version':1,'role':role,'candidate':candidate,'status':status,'rootPID':process.pid,'rootExit':code,'durationNs':time.monotonic_ns()-start,'wrapperFailure':failure,'originalCaptureComplete':complete and output==durable_output,'flightAcceptance':False,'raw':A.raw_reference(raw_start,durable_output)}
 if not result['status'].startswith('ROOT_EXIT0'):
  result['observedRaw']={k:{'observedBytes':observed[k],'observedSHA256':observed_sha[k].hexdigest(),'capturedPrefixBytes':len(v),'capturedPrefixSHA256':sha(v),'durableBytes':len(durable_output[k]),'durableComplete':observed[k]==len(durable_output[k])}for k,v in output.items()}
  result['physicalRawSuffix']={k:{'offset':raw_start[k],'fileBytes':p.stat().st_size if p.exists()else 0,'fullFileSHA256':sha(p.read_bytes())if p.exists()else sha(b'')}for k,p in A.RAW.items()}
 # Root appended its freshly validated history while this process owned the raw
 # streams. Reload that exact prefix before appending the final role result.
 journal=A.open_journal();normal=canonical(result);normal_size=journal.encoded_size('result',normal,role=role)
 admin_size=role_encoded+normal_size+sum(map(len,output.values()))
 if status.startswith('ROOT_EXIT0'):
  if admin_size>min(NORMAL_ROLE_BYTES,ADMIN_BOUNDS[role]):result.update(status='FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE',wrapperFailure='NORMAL_SOURCE_ADMIN_PROFILE_BOUND')
  elif not any(x['kind']=='history'and x['role']==role and not x['failure']for x in journal.state['rows']):result.update(status='FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE',wrapperFailure='MISSING_FRESH_ORIGINAL_HISTORY_MEMBER')
 encoded_result=canonical(result);need(len(encoded_result)<=8192,'BOUNDED_RESULT8K_OR_PENDING_NO_RETRY')
 journal.append('result',encoded_result,role=role,failure=not result['status'].startswith('ROOT_EXIT0'))
 # Byte bounds above imply the selected physical normal/failure reservations;
 # actual shared envelope remains independently enforced by every append.
 return result

if __name__=='__main__':main()
