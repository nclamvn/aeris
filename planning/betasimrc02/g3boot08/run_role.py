"""Single-role contractor launcher. Durable lossless admin frames, no auto retry.
Runtime prerequisites, deadlines, source/candidate checks and guards stay original.
"""
from pathlib import Path
import argparse,ast,base64,gzip,hashlib,json,os,selectors,signal,struct,subprocess,sys,time,zlib
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from planning.betasimrc02.g3boot08 import lifecycle as ADMIN_LIFECYCLE
HERE=ADMIN_LIFECYCLE.EVIDENCE
JOURNAL=HERE/'roles.ajz08';NORMAL_ROLE_BYTES=2048;FAILURE_ROLE_BYTES=160*1024
RAW_CAPTURE_BYTES=131072;SUCCESS_STDOUT_BYTES=4096;FINAL_REPORT_RESERVE=8192
HEADER=struct.Struct('>4sI');MAGIC=b'AR08';MAX_FRAME_JSON=196608;BLOCK=4096
def need(ok,name):
 if not ok:raise ValueError('META101_ADMIN_'+name)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
def encode_record(value):
 raw=canonical(value);need(len(raw)<=MAX_FRAME_JSON,'RECORD_JSON_BOUND')
 packed=gzip.compress(raw,mtime=0);return HEADER.pack(MAGIC,len(packed))+packed
def decode_records(raw):
 need(type(raw)is bytes and len(raw)<=2**20,'JOURNAL_ORIGINAL_BOUND');rows=[];offset=0
 while offset<len(raw):
  need(offset+HEADER.size<=len(raw),'WHOLE_FRAME_HEADER');magic,n=HEADER.unpack_from(raw,offset);start=offset;offset+=HEADER.size
  need(magic==MAGIC and 0<n<=MAX_FRAME_JSON and offset+n<=len(raw),'WHOLE_FRAME_LENGTH')
  d=zlib.decompressobj(16+zlib.MAX_WBITS);body=d.decompress(raw[offset:offset+n],MAX_FRAME_JSON+1)
  need(d.eof and not d.unconsumed_tail and not d.unused_data and len(body)<=MAX_FRAME_JSON,'FRAME_DECOMPRESS_BOUND')
  value=json.loads(body);need(canonical(value)==body and type(value)is dict,'EXACT_CANONICAL_FRAME');offset+=n
  if value.get('kind')=='raw':
   original=base64.b64decode(value['data'],validate=True);need(len(original)==value['bytes']and sha(original)==value['sha256'],'ORIGINAL_RAW_SHA')
  rows.append((value,offset-start))
 return rows
def existing_records():
 if not JOURNAL.exists():return []
 need(not any(p.is_symlink()for p in[JOURNAL,*JOURNAL.parents])and JOURNAL.is_file()and JOURNAL.stat().st_nlink==1,'JOURNAL_NO_ALIAS')
 return decode_records(JOURNAL.read_bytes())
def prefix_budget(order,through,*,allocated,journal_bytes,completed=0):
 from planning.betasimrc02.g3boot08.lifecycle import LIMIT
 need(through in order and 0<=completed<=len(order),'FINITE_PREFIX')
 n=max(0,order.index(through)+1-completed)
 normal=n*NORMAL_ROLE_BYTES
 one_failure=max(0,n-1)*NORMAL_ROLE_BYTES+FAILURE_ROLE_BYTES if n else 0
 future_journal=max(normal,one_failure)
 journal_growth=((journal_bytes+future_journal+BLOCK-1)//BLOCK-(journal_bytes+BLOCK-1)//BLOCK)*BLOCK
 # Success history publication is one lossless gzip file, source-enforced4KiB.
 # A failure stops the prefix, with its bounded metadata/framing in160KiB.
 required=journal_growth+n*4096+(32768 if n else 0)+FINAL_REPORT_RESERVE
 return {'format':'aeris-meta101-admin-prefix-budget','version':1,'through':through,'remainingRoles':n,'currentAllocatedBytes':allocated,'hardEnvelopeBytes':LIMIT,'normalRoleCompressedBytes':NORMAL_ROLE_BYTES,'normalHistoryCompressedBytes':4096,'oneFailureRoleBytes':FAILURE_ROLE_BYTES,'oneHistoryFailureAllowanceBytes':32768 if n else 0,'originalTotalRawCaptureBytes':RAW_CAPTURE_BYTES,'failureIncludesMetadataFramingAllowanceBytes':FAILURE_ROLE_BYTES-RAW_CAPTURE_BYTES,'futurePhysicalUpperBoundBytes':required,'projectedPhysicalBytes':allocated+required,'admitted':allocated+required<=LIMIT,'stopAtFirstFailure':True,'newDiagnosticRootQuotaBytes':0,'authorizedEnvelopeIncreaseBytes':LIMIT-2**20,'snapshotOnlyRuntimeGatesStillRequired':True}
def append_record(value,*,role_start,limit,reserve_result=False):
 from planning.betasimrc02.g3boot08.lifecycle import write_new
 frame=encode_record(value);size=JOURNAL.stat().st_size if JOURNAL.exists()else 0
 need(size+len(frame)-role_start<=limit-(4096 if reserve_result else 0),'ROLE_CONTAINER_BOUND')
 write_new(JOURNAL,frame,append=JOURNAL.exists());return len(frame)
def put_report(path,value):
 raw=canonical(value);need(len(raw)<=16384,'HOST_REPORT16KiB')
 need(path.parent==ROOT/'evidence/betarc01/reports'and not path.exists()and not any(p.is_symlink()for p in[path,*path.parents]),'ORIGINAL_HOST_REPORT_SCOPE')
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('xb')as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
 fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
 return {'path':str(path),'bytes':len(raw),'sha256':sha(raw)}
OLD_ADMIN_SHA='0cf57bcba5d99051fd4ecd434d872a9ac7bc6f2536f033be351a3b7a5afccff2'
OLD_ADMIN_SNAPSHOT=ROOT/'planning/betasimrc02/g3boot08/prelaunch/run_role-before-scopefix.py'
def resume_first_dispatch(fragment,*,candidate,planned,manifest,spec,admission):
 """Structural nonlaunch proof, never a claimed physical run receipt or retry.
 Original failed controller could not reach capture_root after its scope refusal.
 """
 need(fragment.count('#')==1,'EXISTING_AUTHORIZATION_PATH_SHA')
 name,digest=fragment.rsplit('#',1);path=Path(name).absolute()
 expected=ROOT/'evidence/betarc01/reports/boot08-fresh-install-authorization01.json'
 need(path==expected and candidate=='b9a8bc16477948e9b4f7480ffa092a42b57c6f8f07116c79c52ce5266a16cb56'and planned['slot']=='m3301','FIRST_FRESH_EXACT_EXISTING_AUTHORIZATION')
 def read(path,maximum):
  need(not any(q.is_symlink()for q in[path,*path.parents])and path.is_file()and path.stat().st_nlink==1 and path.stat().st_size<=maximum,'EXISTING_ORIGINAL_REF_SCOPE')
  return path.read_bytes()
 raw=read(path,8192);need(sha(raw)==digest,'EXISTING_AUTHORIZATION_SHA');cap=json.loads(raw)
 from aeris_runtime.release_plan_h13 import require_execution
 require_execution('fresh-install',candidate,str(path),digest)
 ref=cap['hostQualificationRef'];host_path=Path(ref['path']).absolute();need(host_path==ROOT/'evidence/betarc01/reports/boot08-fresh-install-host01.json','EXISTING_HOST_SCOPE')
 host_raw=read(host_path,16384);need(len(host_raw)==ref['bytes']and sha(host_raw)==ref['sha256'],'EXISTING_HOST_SHA');host=json.loads(host_raw)
 need(host['candidateSHA256']==candidate and host['role']=='fresh-install'and host['slot']==planned['slot']and host['adminSourceSHA256']==OLD_ADMIN_SHA,'EXISTING_HOST_IDENTITIES')
 need(any(row['path']==str(spec.relative_to(ROOT))and row['sha256']==sha(spec.read_bytes())for row in host['readerRehearsal']['inputs'])and manifest['productInputClosure']['pins'][str(spec.relative_to(ROOT))]==sha(spec.read_bytes()),'EXISTING_SELECTED_SPEC_SHA')
 old=read(OLD_ADMIN_SNAPSHOT,32768);need(sha(old)==OLD_ADMIN_SHA,'ORIGINAL_CONTROLLER_SNAPSHOT_SHA');tree=ast.parse(old)
 here=[n for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='HERE'for t in n.targets)]
 need(len(here)==1 and isinstance(here[0].value,ast.BinOp)and isinstance(here[0].value.left,ast.Name)and here[0].value.left.id=='ROOT'and isinstance(here[0].value.op,ast.Div)and isinstance(here[0].value.right,ast.Constant)and here[0].value.right.value=='evidence/betasim-g3-life/meta10107','ORIGINAL_WRONG_SCOPE_SOURCE')
 main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');intent=[];capture=[]
 for call in ast.walk(main):
  if not isinstance(call,ast.Call)or not isinstance(call.func,ast.Name):continue
  if call.func.id=='capture_root':capture.append(call.lineno)
  if call.func.id=='append_record'and call.args and isinstance(call.args[0],ast.Dict):
   fields={k.value:v.value for k,v in zip(call.args[0].keys,call.args[0].values)if isinstance(k,ast.Constant)and isinstance(v,ast.Constant)}
   if fields.get('kind')=='intent':intent.append(call.lineno)
 need(len(intent)==len(capture)==1 and intent[0]<capture[0],'ORIGINAL_INTENT_BEFORE_OWNED_ROOT_DISPATCH')
 wrong=ROOT/'evidence/betasim-g3-life/meta10107/roles.ajz08'
 from aeris_runtime.integrated_release import config
 for target in(wrong,JOURNAL,ROOT/'evidence/betarc01'/planned['slot'],ROOT/config()['metadataRoot'],ROOT/config()['profileHome']):need(not target.exists()and not target.is_symlink(),'FIRST_DISPATCH_ABSENT_CASE_ESCROW_PROFILE_JOURNALS')
 need(HERE==ADMIN_LIFECYCLE.EVIDENCE and JOURNAL.parent==HERE and wrong.parent!=HERE,'CURRENT_SINGLE_DIAGNOSTIC_SCOPE')
 try:ADMIN_LIFECYCLE.write_new(wrong,b'source-guard-negative-probe')
 except ValueError as error:need(str(error).endswith('ADMIN_FIXED_DIAGNOSTIC_SCOPE'),'ORIGINAL_SCOPE_GUARD_REASON')
 else:raise ValueError('META101_ADMIN_SCOPE_GUARD_DID_NOT_REFUSE')
 q=subprocess.run(['/bin/ps','-axo','pid=,command='],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=2)
 need(q.returncode==0 and not q.stderr and len(q.stdout)<=2**20,'CURRENT_ROOT_PROCESS_OBSERVATION')
 root_entry=str(ROOT/'planning/betasimrc02/g3boot08/root.py')
 import re
 need(not any(re.search(r'(?:^|\s)'+re.escape(root_entry)+r'(?:\s|$)',line)for line in q.stdout.decode('utf-8','strict').splitlines()),'NO_OWNED_ROOT_PROCESS_PRESENT')
 need(all(admission[k]is True for k in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')),'FRESH_CONTINUATION_ADMISSION')
 return {'path':str(path),'bytes':len(raw),'sha256':digest},{'scope':'FIRST_DISPATCH_CONTINUATION_AFTER_ADMIN_PRELAUNCH_REFUSAL_NOT_RETRY','oldAdminSourceSHA256':OLD_ADMIN_SHA,'nonlaunchEvidence':'EXACT_SOURCE_AST_ORDER_AND_REAL_PATH_GUARD_PLUS_CURRENT_ABSENCE_NOT_PHYSICAL_RUN_RECEIPT','oldRejectedScope':str(wrong.relative_to(ROOT)),'noPriorRoleIntentOrCaseOrEscrow':True,'noOwnedRootProcessPresent':True,'freshAdmissionSHA256':sha(canonical(admission))}


def main():
 parser=argparse.ArgumentParser(allow_abbrev=False);parser.add_argument('--candidate');parser.add_argument('--role',default='fresh-install');parser.add_argument('--through');parser.add_argument('--inspect-prefix-budget',action='store_true');parser.add_argument('--existing-authorization')
 for name in('node','image','storage-anchor','storage-anchor-sha','accepted-short','accepted-short-sha','old-fault','old-fault-sha'):parser.add_argument('--'+name)
 parser.add_argument('--gate-proof',action='append',default=[]);parser.add_argument('--approved-source',action='append',default=[]);args=parser.parse_args()
 sys.dont_write_bytecode=True;stage=ROOT/'planning/betasimrc02/g3boot08/runtime/source'
 selected=ROOT/'evidence/nativejournal17/candidates'/args.candidate if args.candidate else None
 os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),PYTHONDONTWRITEBYTECODE='1')
 if selected is not None:os.environ.update(AERIS_CANDIDATE_DIR=str(selected),AERIS_CANDIDATE_SHA256=args.candidate)
 sys.path[:0]=[str(selected/'source'if selected else stage),str(ROOT)]
 from aeris_runtime.integrated_release import roles,config
 from planning.betasimrc02.g3boot08 import lifecycle as L
 need(HERE==L.EVIDENCE and JOURNAL.parent==L.EVIDENCE,'SINGLE_DIAGNOSTIC_SCOPE_BEFORE_REPORT_OR_DISPATCH')
 declared=roles();order=list(declared);need(args.role in order,'DECLARED_ROLE');through=args.through or('corridor'if order.index(args.role)<=order.index('corridor')else args.role)
 need(through in order and order.index(through)>=order.index(args.role),'REQUESTED_PREFIX_COVERS_ROLE')
 rows=existing_records();completed=[];pending=None
 for row,_ in rows:
  if args.candidate is not None:need(row.get('candidate')==args.candidate,'JOURNAL_CANDIDATE_IDENTITY')
  if row['kind']=='intent':need(pending is None,'UNFINISHED_ROLE_NO_RETRY');pending=row['role']
  elif row['kind']=='result':
   need(row['role']==pending and row.get('status')=='ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE','PRIOR_FAILURE_STOPS_CAMPAIGN');completed.append(pending);pending=None
 need(pending is None and completed==order[:len(completed)],'PRIOR_PENDING_OR_OUT_OF_ORDER')
 q=prefix_budget(order,through,allocated=L.physical(L.ENVELOPE_ROOT),journal_bytes=JOURNAL.stat().st_size if JOURNAL.exists()else 0,completed=len(completed))
 if args.inspect_prefix_budget:print(json.dumps(q));return
 need(selected is not None and args.role==order[len(completed)],'EXACT_NEXT_SINGLE_ROLE')
 need(q['admitted'],'REQUESTED_ADMIN_PREFIX_CANNOT_FIT_UNCHANGED_ENVELOPE')
 from aeris_runtime.candidate import load
 from aeris_runtime.entry import module_origin_receipt
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.release_plan_h13 import role,case_root
 from aeris_runtime.monitor import host_power
 from planning.betasimrc02.g3boot08.admission import assess
 from planning.betasimrc02.g3boot08.reader_contract import rehearse
 from planning.betasimrc02.g3boot08.root import preserved_failed_slot
 from types import SimpleNamespace
 manifest=load(selected,args.candidate);module_origin_receipt(selected);contract=require_closed_contract();planned=role(args.role);need(not case_root(args.role).exists(),'EXISTING_SLOT_NO_RETRY')
 preserved=preserved_failed_slot(manifest['productInputClosure']);spec=ROOT/config()['profileSpec'];raw=spec.read_bytes();reader=rehearse(SimpleNamespace(repo=ROOT,manifest=manifest,spec_path=spec,specSHA256=sha(raw),spec=json.loads(raw)))
 admission=assess(args.role);power=host_power();need(all(admission[k]is True for k in ('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')),'ORIGINAL_WHOLE_ADMISSION_REFUSED');need(power['AC']or power['batteryPercent']>=30,'ORIGINAL_POWER_REFUSED')
 source_sha=sha(Path(__file__).read_bytes())
 host={'format':'aeris-meta101-root-host-qualification','version':1,'candidateSHA256':args.candidate,'role':args.role,'slot':planned['slot'],'status':'SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED','selectedModuleOriginVerified':True,'sourceContract':contract,'readerRehearsal':reader,'preservedRetainedSlots':preserved,'admission':admission,'hostPower':power,'adminPrefixBudget':q,'adminSourceSHA256':source_sha,'flightAcceptance':False,'automaticRetry':False,'authorityRestorable':False}
 continuation=None
 if args.existing_authorization:
  need(args.role=='fresh-install'and not rows and not completed,'FIRST_FRESH_CONTINUATION_ONLY')
  cap,continuation=resume_first_dispatch(args.existing_authorization,candidate=args.candidate,planned=planned,manifest=manifest,spec=spec,admission=admission)
 else:
  host_ref=put_report(ROOT/'evidence/betarc01/reports'/('boot08-'+args.role+'-host01.json'),host)
  capsule={'format':'aeris-h13-root-role-execution-authorization','version':1,'status':'ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE','candidateSHA256':args.candidate,'role':args.role,'slot':planned['slot'],'rolePlanSHA256':sha((selected/'source/aeris_runtime/assets/release-plan-h13.json').read_bytes()),'userResumedActualExecution':True,'automaticRetry':False,'authorityRestorable':False,'hostQualificationRef':host_ref}
  cap=put_report(ROOT/'evidence/betarc01/reports'/('boot08-'+args.role+'-authorization01.json'),capsule)
 argv=[sys.executable,'-B',str(ROOT/'planning/betasimrc02/g3boot08/root.py'),'--candidate',str(selected),'--candidate-sha',args.candidate,'--role',args.role,'--execute-authorization',cap['path'],'--execute-authorization-sha',cap['sha256']]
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
 maximum=1200 if planned['kind']=='integrated'else 600;role_start=JOURNAL.stat().st_size if JOURNAL.exists()else 0
 append_record({'kind':'intent','version':1,'role':args.role,'candidate':args.candidate,'argv':argv,'authorizationRef':cap,'adminSourceSHA256':source_sha,'maximumSeconds':maximum,'captureBoundBytes':RAW_CAPTURE_BYTES,'firstDispatchContinuation':continuation,'startedHostNs':time.monotonic_ns()},role_start=role_start,limit=NORMAL_ROLE_BYTES)
 result=capture_root(argv,role=args.role,candidate=args.candidate,role_start=role_start,maximum=maximum)
 print(json.dumps(result));raise SystemExit(0 if result['status'].startswith('ROOT_EXIT0')else 1)

def capture_root(argv,*,role,candidate,role_start,maximum,spawn=subprocess.Popen,append=None):
 """Durable original capture. Runtime errors consume reserved failure storage;
 normal2KiB packaging never terminates a runtime already reporting failure.
 Only original timeout/raw/container guards can request exceptional stop.
 """
 need(maximum in(600,1200),'ORIGINAL_WRAPPER_DEADLINE')
 append=append_record if append is None else append
 process=spawn(argv,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE);sel=selectors.DefaultSelector();start=time.monotonic_ns();output={'stdout':bytearray(),'stderr':bytearray()};failure=None;complete=False;stop_deadline=None;runtime_failure=False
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
    accepted=block[:max(0,RAW_CAPTURE_BYTES-count)]
    if accepted:
     output[key.data].extend(accepted)
     append({'kind':'raw','version':1,'role':role,'candidate':candidate,'stream':key.data,'bytes':len(accepted),'sha256':sha(accepted),'data':base64.b64encode(accepted).decode('ascii')},role_start=role_start,limit=FAILURE_ROLE_BYTES,reserve_result=True)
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
 result={'runtimeFailureObserved':runtime_failure or code not in(None,0),'kind':'result','version':1,'role':role,'candidate':candidate,'status':status,'rootPID':process.pid,'rootExit':code,'durationNs':time.monotonic_ns()-start,'wrapperFailure':failure,'originalCaptureComplete':complete,'flightAcceptance':False,'raw':{k:{'bytes':len(v),'sha256':sha(v)}for k,v in output.items()}}
 frame=encode_record(result)
 if status.startswith('ROOT_EXIT0')and JOURNAL.stat().st_size-role_start+len(frame)>NORMAL_ROLE_BYTES:result.update(status='FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE',wrapperFailure='NORMAL_ADMIN_2K_PACKAGING_BOUND')
 append(result,role_start=role_start,limit=FAILURE_ROLE_BYTES)
 return result
if __name__=='__main__':main()
