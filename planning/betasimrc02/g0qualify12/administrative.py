"""One source-bound diagnostic journal, no authorization or actor fallback."""
from pathlib import Path
import hashlib,json,os
from . import lifecycle as L
from .diagnostic_pack import Journal,canonical,need,sha,read_reference,ADMIN_BOUNDS,HISTORY_DELTA,history_clock_delta
PACK=L.EVIDENCE/'control.pack10'
RAW={key:L.EVIDENCE/('root-'+key+'.raw10')for key in('stdout','stderr')}

def context():
 from aeris_runtime.integrated_release import roles
 from aeris_runtime.storage_profile import profile_contract
 candidate=os.environ.get('AERIS_CANDIDATE_SHA256','')
 return {'format':'aeris-qualify12-diagnostic-context','version':1,'candidateSHA256':candidate,
  'profileSHA256':sha(canonical(profile_contract())),'roles':list(roles())}
def open_journal():return Journal(PACK,context(),publish=L.write_new)
def read(ref):return read_reference(ref,expected_path=PACK,expected_context=context())
def offsets():return{k:p.stat().st_size if p.exists()else 0 for k,p in RAW.items()}
def append_raw(label,raw,*,start,role_encoded_bytes):
 need(label in RAW and type(raw)is bytes and len(raw)<=8192,'RAW_CALLBACK_BOUND')
 # Full original raw128KiB plus at most32KiB record/framing/alignment reserve.
 now=offsets();total=sum(now[k]-start[k]for k in RAW)
 need(0<=total<=131072 and total+len(raw)<=131072,'ORIGINAL_RAW_128K')
 need(role_encoded_bytes+total+len(raw)+8192<=160*1024,'ORIGINAL_FAILURE_CONTAINER_160K')
 path=RAW[label];return L.write_new(path,raw,append=path.exists())
def raw_reference(start,output):
 refs={}
 for key,raw in output.items():
  path=RAW[key];refs[key]={'path':str(path),'offset':start[key],'bytes':len(raw),'sha256':sha(raw)}
  if raw:
   with path.open('rb')as stream:
    stream.seek(start[key]);body=stream.read(len(raw));need(body==bytes(raw),'DURABLE_ORIGINAL_RAW_JOIN')
 return refs

def progress(journal):
 completed=[];active=None;history_seen=False
 for row in journal.state['rows']:
  if row['kind']=='context':continue
  role=row['role']
  if row['kind']=='intent':need(active is None and role==journal.context['roles'][len(completed)],'SINGLE_NEXT_ROLE_NO_RETRY');active=role;history_seen=False
  elif row['kind']=='history':need(active==role and not history_seen and not row['failure'],'FRESH_HISTORY_ROLE_ONCE');history_seen=True
  elif row['kind']=='result':
   value=json.loads(row['raw']);need(active==role and value.get('candidate')==journal.context['candidateSHA256']and value.get('role')==role,'RESULT_EXACT_ROLE')
   need(value.get('status')=='ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE'and not row['failure']and history_seen,'FAILED_OR_MISSING_HISTORY_STOPS_CAMPAIGN');completed.append(role);active=None
 need(active is None,'PENDING_ROLE_NO_RETRY')
 return completed

def history_append(role,plain):
 journal=open_journal();rows=[x for x in journal.state['rows']if x['kind']!='context']
 need(rows and rows[-1]['kind']=='intent'and rows[-1]['role']==role and not rows[-1]['failure'],'EXACT_CURRENT_INTENT_BEFORE_HISTORY')
 prior=[x for x in rows if x['kind']=='history']
 # The original standalone4KiB lossless-history check runs before this tighter
 # delta profile. First fullbase8KiB funds its first history member.
 limit=4096+64 if not prior else HISTORY_DELTA
 if prior:need(history_clock_delta(plain,journal.state['dictionaries']['history'])is not None,'HISTORY_SOURCE_CLOCK_ONLY_DELTA')
 return journal.append('history',plain,role=role,encoded_limit=limit)

def original_dispatch_argv(intent):
 """Independent original dispatch bytes from the typed qualification source.
 The host file owns launch inputs; this reference neither grants nor restores
 authority. Root still reads the original unchanged authorization capsule.
 """
 from types import SimpleNamespace
 from .run_role import build_argv
 from aeris_runtime.integrated_release import roles
 candidate=context()['candidateSHA256'];role=intent['role'];need(role in context()['roles']and intent['candidate']==candidate,'INTENT_CONTEXT')
 ref=intent['argvSourceRef'];path=Path(ref['path']);expected=L.ROOT/'evidence/betarc01/reports'/('qualify12-'+role+'-host01.json')
 need(path==expected and not any(q.is_symlink()for q in[path,*path.parents])and path.is_file()and path.stat().st_nlink==1 and path.stat().st_size<=8192,'ORIGINAL_DISPATCH_HOST_SCOPE')
 raw=path.read_bytes();need(len(raw)==ref['bytes']and sha(raw)==ref['sha256'],'ORIGINAL_DISPATCH_HOST_SHA');host=json.loads(raw)
 need(host['role']==role and host['candidateSHA256']==candidate and host['slot']==roles()[role]['slot']and host['adminSourceSHA256']==sha(Path(__file__).with_name('run_role.py').read_bytes()),'ORIGINAL_DISPATCH_SOURCE')
 inputs=host['dispatchInput'];need(type(inputs)is dict and inputs['candidate']==candidate and inputs['role']==role,'SOURCE_CLI_INPUTS')
 argv=build_argv(SimpleNamespace(**inputs),roles()[role],L.ROOT/'evidence/nativejournal17/candidates'/candidate,intent['authorizationRef'])
 need(sha(canonical(argv))==intent['argvSHA256'],'ORIGINAL_EXACT_ARGV_SHA')
 return argv

def normal_layout_allocated(journal):
 """Credit only physically existing successful NEW diagnostic layout, never a
 failed actor lease, old evidence, an empty intent or an arbitrary file."""
 completed=progress(journal)
 if not completed:return 0
 ends={k:0 for k in RAW}
 results=[json.loads(x['raw'])for x in journal.state['rows']if x['kind']=='result']
 for role,value in zip(completed,results):
  need(value['role']==role and value.get('rootExit')==0 and value.get('runtimeFailureObserved')is False and value.get('originalCaptureComplete')is True and value.get('wrapperFailure')is None,'NORMAL_LAYOUT_ORIGINAL_COMPLETE')
  refs=value['raw'];need(set(refs)==set(RAW),'NORMAL_LAYOUT_STREAMS')
  for key,ref in refs.items():
   need(type(ref)is dict and set(ref)=={'path','offset','bytes','sha256'}and ref['path']==str(RAW[key])and type(ref['offset'])is int and ref['offset']==ends[key]and type(ref['bytes'])is int and 0<=ref['bytes']<=4096,'NORMAL_LAYOUT_EXACT_RAW_REF')
   need(key!='stderr'or ref['bytes']==0,'NORMAL_LAYOUT_NO_ERROR')
   if ref['bytes']:
    path=RAW[key];need(path.is_file()and not any(q.is_symlink()for q in[path,*path.parents])and path.stat().st_nlink==1,'NORMAL_LAYOUT_ORIGINAL_FILE')
    with path.open('rb')as f:f.seek(ends[key]);raw=f.read(ref['bytes'])
    need(len(raw)==ref['bytes']and sha(raw)==ref['sha256'],'NORMAL_LAYOUT_RAW_SHA')
   else:need(ref['sha256']==sha(b''),'NORMAL_LAYOUT_EMPTY_SHA')
   ends[key]+=ref['bytes']
 total=0
 for key,path in RAW.items():
  if path.exists():
   need(path.is_file()and not path.is_symlink()and path.stat().st_nlink==1 and path.stat().st_size==ends[key],'NORMAL_LAYOUT_NO_UNCONFIRMED_TAIL');total+=path.stat().st_blocks*512
  else:need(ends[key]==0,'NORMAL_LAYOUT_MISSING_RAW')
 need(PACK.is_file()and PACK.stat().st_nlink==1 and PACK.read_bytes()==journal.original,'NORMAL_LAYOUT_EXACT_PACK')
 total+=PACK.stat().st_blocks*512;need(total<=36*1024,'NORMAL_LAYOUT_WHOLE_SOURCE_BOUND')
 return total
