"""One campaign control/arena producer; originals and authority remain distinct."""
from pathlib import Path
import hashlib,json,os
from . import lifecycle as L,factored_control as F
from .diagnostic_pack import Journal,canonical,need,sha,read_reference,ADMIN_BOUNDS,HISTORY_DELTA,history_clock_delta,peek_context
from .raw_arena import Arena,read_range
PACK=L.EVIDENCE/'control.pack10'
ARENA=L.EVIDENCE/'raw-arena.bin'
RAW={key:ARENA for key in('stdout','stderr')}
_LAST_CAPTURE: object=None
_CAPTURE_OBSERVATION: tuple | None=None
_CAPTURE_FAILURE: tuple | None=None

def context():
 from .funding_scope import context as scope_context
 from aeris_runtime.storage_profile import profile_contract
 from aeris_runtime.audit_receipt import boundary_contract
 candidate=os.environ.get('AERIS_CANDIDATE_SHA256','');receipt=boundary_contract().get('offlineReceiptRef');audit='0'*64 if receipt is None else receipt['sha256']
 base=scope_context(candidate,sha(canonical(profile_contract())),audit)
 admin=sha(Path(__file__).with_name('entry.py').read_bytes())
 if PACK.exists():
  ctx=peek_context(PACK);need({k:v for k,v in ctx.items()if k!='common'}==base and ctx['common']['adminSourceSHA256']==admin,'EXISTING_CONTEXT_CURRENT_SOURCE_C0_PROFILE')
  need(ctx['common']['phaseEligibility']['sourceSHA256']==sha(Path(__file__).with_name('history_phase.py').read_bytes()),'EXISTING_SOURCE_ELIGIBILITY_NOT_OLD_CODE')
  return ctx
 from aeris_runtime.product_inputs import CONTRACT
 from .history_phase import support_contract
 phase=support_contract(json.loads(CONTRACT.read_bytes()));need(phase['supported'],'CURRENT_SOURCE_ELIGIBILITY_BEFORE_CONTEXT')
 return {**base,'common':{'adminSourceSHA256':admin,'phaseEligibility':phase}}

def open_journal():return Journal(PACK,context(),publish=L.write_new)
def read(ref):return read_reference(ref,expected_path=PACK,expected_context=context())
def offsets():
 if not PACK.exists():return {'stdout':0,'stderr':0}
 s=open_journal().cursor;return {'stdout':s['stdout'],'stderr':s['stderr']}
def capture_arena():return Arena(open_journal())
def append_raw(*args,**kwargs):raise ValueError('SOURCE_READ_RESERVATION_REQUIRED_USE_ARENA_ACCEPT')
def raw_reference(start,output,*,arena):return arena.references(start,output)

def progress(journal):
 from .diagnostic_pack import verify_ranges
 if not journal.state['rows']:return []
 verify_ranges(journal.state)
 need(journal.cursor['phase']not in('ACTIVE','FAILED')and journal.cursor['pending']is None,'PENDING_OR_FAILED_ROLE_NO_RETRY')
 return list(journal.state['completed'])

def normal_layout_allocated(journal):
 done=progress(journal)
 if not done:return 0
 return L.physical(L.EVIDENCE)

def history_append(*args,**kwargs):raise ValueError('NO_HISTORY_PUBLICATION_IN_RUNTIME')

def require_consumer(role,candidate):
 """Only the exact held child may consume an ACTIVE intent, never restart it."""
 journal=open_journal();s=journal.cursor
 need(journal.context['candidateSHA256']==candidate and s['phase']=='ACTIVE'and s['role']==role and s['writerPID']==os.getppid()and s['childPID']in(0,os.getpid())and s['pending']is None,'EXACT_SUPERVISED_CHILD_NOT_ACTIVE_RESTART')
 return {'currentRole':role,'writerPID':s['writerPID'],'childPID':os.getpid(),'newActorAuthorityGranted':False}

def original_dispatch_argv(intent):
    """Independent original dispatch bytes from the typed qualification source.
 The host file owns launch inputs; this reference neither grants nor restores
 authority. Root still reads the original unchanged authorization capsule.
 """
    from types import SimpleNamespace
    from .entry_delta import supervisor_build_argv as build_argv,controller_source
    from aeris_runtime.integrated_release import roles
    candidate = context()['candidateSHA256']
    role = intent['role']
    need(role in context()['roles'] and intent['candidate'] == candidate, 'INTENT_CONTEXT')
    ref = intent['argvSourceRef']
    path = Path(ref['path'])
    expected = L.ROOT / 'evidence/betarc01/reports' / ('runtimelifecycle23-' + role + '-host01.json')
    need(path == expected and (not any((q.is_symlink() for q in [path, *path.parents]))) and path.is_file() and (path.stat().st_nlink == 1) and (path.stat().st_size <= 8192), 'ORIGINAL_DISPATCH_HOST_SCOPE')
    raw = path.read_bytes()
    need(len(raw) == ref['bytes'] and sha(raw) == ref['sha256'], 'ORIGINAL_DISPATCH_HOST_SHA')
    host = json.loads(raw)
    need(host['role'] == role and host['candidateSHA256'] == candidate and (host['slot'] == roles()[role]['slot']) and (host['adminSourceSHA256'] == sha(controller_source().read_bytes())), 'ORIGINAL_DISPATCH_SOURCE')
    inputs = host['dispatchInput']
    need(type(inputs) is dict and inputs['candidate'] == candidate and (inputs['role'] == role), 'SOURCE_CLI_INPUTS')
    argv = build_argv(SimpleNamespace(**inputs), roles()[role], L.ROOT / 'evidence/nativejournal17/candidates' / candidate, intent['authorizationRef'])
    need(sha(canonical(argv)) == intent['argvSHA256'], 'ORIGINAL_EXACT_ARGV_SHA')
    return argv

def source_failure(value):
 """Primitive cause bytes and relevant source frames; never arbitrary __str__."""
 import base64
 if value is None:return None
 if type(value)is dict:
  required={'format','kind','observedBytes','observedSHA256','prefixBase64','prefixComplete'}
  need(required<=set(value)<=required|{'sourceFrames','primitiveArgumentCaptured'} and value['format']=='aeris-unified-source-error-prefix'and type(value['kind'])is str and len(value['kind'])<=64 and type(value['observedBytes'])is int and value['observedBytes']>=0 and type(value['prefixComplete'])is bool and len(canonical(value))<=1536,'SOURCE_INTERNAL_TYPED_ERROR')
  return dict(value)
 frames=[];primitive=True
 if type(value)is str:raw=value.encode('utf-8','surrogatepass');kind='SOURCE_INTERNAL_STRING'
 elif isinstance(value,BaseException):
  kind=(type(value).__module__+'.'+type(value).__qualname__)[:64]
  arg=value.args[0]if type(value.args)is tuple and value.args else None
  if type(arg)is str:raw=arg.encode('utf-8','surrogatepass')
  elif type(arg)is bytes:raw=arg
  elif type(arg)in(int,bool,type(None)):raw=canonical(arg)
  else:raw=b'NON_PRIMITIVE_EXCEPTION_ARGUMENT_NOT_FORMATTED';primitive=False
  tb=value.__traceback__
  while tb is not None and len(frames)<4:
   code=tb.tb_frame.f_code;frames.append({'filePrefix':code.co_filename[-96:],'line':tb.tb_lineno,'functionPrefix':code.co_name[:48]});tb=tb.tb_next
 else:raise ValueError('UNIFIED_INTERNAL_ERROR_TYPE')
 return {'format':'aeris-unified-source-error-prefix','kind':kind,'observedBytes':len(raw),'observedSHA256':sha(raw),'prefixBase64':base64.b64encode(raw[:96]).decode(),'prefixComplete':len(raw)<=96,'sourceFrames':frames,'primitiveArgumentCaptured':primitive}


FAILURE_RESULT_PROFILE_BYTES=4096
ORIGINAL_RESULT_HARD_BYTES=8192
FAILURE_PROFILE_ALLOCATED_BYTES=136*1024

def failure_result_bytes(value):
 need(type(value)is dict,'SOURCE_FAILURE_RESULT_OBJECT');result=dict(value)
 if result.get('wrapperFailure')is not None:result['wrapperFailure']=source_failure(result['wrapperFailure'])
 need(type(result.get('raw'))is dict and set(result['raw'])=={'stdout','stderr'},'VERSIONED_RAW_STREAM_REFS')
 for stream,ref in result['raw'].items():
  need(type(ref)is dict and set(ref)=={'format','version','path','stream','offset','bytes','sha256','sourceContextSHA256'}and ref['format']=='aeris-raw-arena-range'and type(ref['version'])is int and ref['version']==1 and ref['path']==str(ARENA)and ref['stream']==stream,'SOURCE_ARENA_RANGE_SCHEMA')
  need(type(ref['offset'])is int and type(ref['bytes'])is int and 0<=ref['offset']<=131072 and 0<=ref['bytes']<=131072,'SOURCE_RAW_COUNTS')
  for key in('sha256','sourceContextSHA256'):need(type(ref[key])is str and len(ref[key])==64 and all(c in'0123456789abcdef'for c in ref[key]),'SOURCE_RAW_SHA')
 need(sum(ref['bytes']for ref in result['raw'].values())<=131072,'UNCHANGED_ROLE_RAW128K')
 raw=canonical(result);need(len(raw)<=ORIGINAL_RESULT_HARD_BYTES,'ORIGINAL_RESULT8K');need(len(raw)<=FAILURE_RESULT_PROFILE_BYTES,'SOURCE_FAILURE_PROFILE4K_BEFORE_PUBLICATION');return raw

def record_capture_observation(role,context,streams,pipe_eof,result_committed,raw_start):
 """Source-owned facts known BEFORE any subsequent storage/formatter failure.
 Received bytes are distinct from cursor commits and sparse allocation.
 """
 global _CAPTURE_OBSERVATION
 from .typed_diagnostic import validate_observation
 candidate=os.environ.get('AERIS_CANDIDATE_SHA256')
 need(role in context['roles']and context['candidateSHA256']==candidate,'OBSERVATION_CURRENT_CAPTURE')
 value={'format':'aeris-capture-observation-witness','version':1,'sourceContextSHA256':sha(canonical(context)),'streams':streams,'pipeEOF':dict(pipe_eof),'resultCommitted':result_committed,'rawStart':dict(raw_start)}
 validate_observation(value)
 _CAPTURE_OBSERVATION=(os.getpid(),candidate,role,value)

def remember_capture_failure(role,candidate,failure):
 """Keep the original transport primary before a later cold-read can fail."""
 global _CAPTURE_FAILURE
 from .typed_diagnostic import _validate_error
 need(candidate==os.environ.get('AERIS_CANDIDATE_SHA256')and role in F.ROLES,'CAPTURE_FAILURE_CURRENT_ROLE')
 value=failure if type(failure)is dict else source_failure(failure)
 _validate_error(value)
 binding=(os.getpid(),candidate,role)
 if type(_CAPTURE_FAILURE)is tuple and len(_CAPTURE_FAILURE)==4 and _CAPTURE_FAILURE[:3]==binding:return
 _CAPTURE_FAILURE=(*binding,dict(value))

def remember_capture(value):
 global _LAST_CAPTURE
 need(type(value)is dict and value.get('candidate')==os.environ.get('AERIS_CANDIDATE_SHA256'),'CAPTURE_MEMORY_SAME_C0');_LAST_CAPTURE=value

def final_failure_once(error,*,role='fresh-install'):
 from .diagnostic_pack import typed_strings,decode as control_decode
 observation=None;capture_primary=None
 binding=(os.getpid(),os.environ.get('AERIS_CANDIDATE_SHA256'),role)
 if type(_CAPTURE_OBSERVATION)is tuple and len(_CAPTURE_OBSERVATION)==4 and _CAPTURE_OBSERVATION[:3]==binding:observation=_CAPTURE_OBSERVATION[3]
 if type(_CAPTURE_FAILURE)is tuple and len(_CAPTURE_FAILURE)==4 and _CAPTURE_FAILURE[:3]==binding:capture_primary=_CAPTURE_FAILURE[3]
 later=source_failure(error);primary=capture_primary if capture_primary is not None else later
 descriptor={'format':'aeris-raw-arena-forensic-descriptor','version':1,'path':str(ARENA),'status':'NOT_OBSERVED_NO_ARENA','observedCountsKnown':False,'committedCountsKnown':False}
 known_capture_error=observation is not None and(capture_primary is not None or str(PACK)in L._POISONED or str(ARENA)in L._POISONED)
 if known_capture_error:
  # The original capture cause wins. Do not reread known-poisoned state merely
  # to replace it with a later CRC error; that already-observed error is explicit.
  descriptor.update(status='SOURCE_CAPTURE_ORIGINALS_NOT_REVALIDATED',secondary=later if canonical(later)!=canonical(primary)else None)
 else:
  try:
   if ARENA.exists()or ARENA.is_symlink():
    need(ARENA.is_file()and not any(p.is_symlink()for p in[ARENA,*ARENA.parents])and ARENA.stat().st_nlink==1 and ARENA.stat().st_size==131072,'FORENSIC_ARENA_ORIGINAL')
    fd=os.open(ARENA,os.O_RDONLY|os.O_NOFOLLOW)
    try:
     before=os.fstat(fd);body=os.pread(fd,131073,0);after=os.fstat(fd);need(len(body)==131072 and(before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns),'FORENSIC_ARENA_CHANGED')
    finally:os.close(fd)
    descriptor.update(status='PHYSICAL_ARENA_PRESERVED_NOT_SPARSE_EOF_PROOF',physicalSHA256=sha(body),physicalBytes=after.st_blocks*512)
    if PACK.exists():
     state=control_decode(PACK.read_bytes(),expected_context=context());cursor=state['cursor'];descriptor.update(committedCounts={'stdout':cursor['stdout'],'stderr':cursor['stderr']},sourceContextSHA256=sha(canonical(state['context'])),pending=cursor['pending']is not None,committedCountsKnown=True)
  except (OSError,ValueError,KeyError)as secondary:
   descriptor={'format':'aeris-raw-arena-forensic-descriptor','version':1,'path':str(ARENA),'status':'UNSAFE_OR_UNCERTAIN_NOT_READ','observedCountsKnown':False,'committedCountsKnown':False,'secondary':source_failure(secondary)}
 value={'captureObservation':observation,'format':'aeris-lifecycle23-failed-final','version':1,'status':'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE','failure':primary,'arenaOriginal':descriptor,'candidateSHA256':os.environ.get('AERIS_CANDIDATE_SHA256','UNKNOWN'),'role':role,'flightAcceptance':False,'authorityRestored':False,'resultAppendRetried':False}
 ref=final_record_once(value);return {'status':value['status'],'finalRef':ref,'arenaOriginal':descriptor,'resultAppendRetried':False,'flightAcceptance':False}

def final_record_once(value):
 from .typed_diagnostic import encode_record
 from .diagnostic_pack import typed_strings
 need(type(value)is dict and value.get('candidateSHA256')==os.environ.get('AERIS_CANDIDATE_SHA256')and value.get('flightAcceptance',False)is False,'SOURCE_FINAL_CANDIDATE')
 raw=canonical(value);need(len(raw)<=8192,'SOURCE_SHARED_FINAL8K');wire=encode_record('terminal',raw,typed_strings());return L.write_terminal(value['candidateSHA256'],wire)
