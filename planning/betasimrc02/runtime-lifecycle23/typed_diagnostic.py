"""Finite diagnostic JSON wire codec; no stream capture or authority semantics.

The dictionary consists only of selected source-authored strings. Hex digests
and primitive prefix bytes have deterministic encodings, never compression.
Every reader reconstructs and checks the original canonical JSON byte string.
"""
import base64,hashlib,json,struct

MAGIC=b'TD20'
HEADER=struct.Struct('<4sB3xII32s32s')
MAX_LOGICAL=8192
MAX_WIRE=4096
MAX_DEPTH=12
HEX=set('0123456789abcdef')
SCHEMA_KEYS_RAW='pipeEOF resultCommitted captureObservation streams committedCountsKnown durableSHA256 arenaOriginal observedCountsKnown physicalSHA256 physicalBytes committedCounts pending physicalArena sparseLogicalBytes observedBytesNotSparseEOF durableCounts countsUncertain refusedCaptureRecord wholeControlPhysicalBytes globalAndRoleRaw128KiB common stream sourceContextSHA256 wholeControlProfileBytes format version qualificationScope candidateSHA256 profileSHA256 auditReceiptSHA256 roles kind role candidate argvSHA256 argvSourceRef authorizationRef adminSourceSHA256 maximumSeconds captureBoundBytes phaseEligibility rawStart startedHostNs path bytes sha256 supported fixedAdministrativeAllocationProfile140KiB typedDiagnostic4KiBProfile typedDiagnosticProfileSHA256 reasons sourceSHA256 requiredRootAndAdminFlags offlineAuditExecutedByRuntime preactorEmittedBytes preactorContainerBytes runtimeRawBytes runtimeFailureBytes historyFailureBytes knownOSWritersSourceChecked originalAuthorizationSchemaUnchanged actorAuthorityGranted stdout stderr runtimeFailureObserved status rootPID rootExit durationNs wrapperFailure originalCaptureComplete flightAcceptance raw observedRaw physicalRawSuffix observedBytes observedSHA256 capturedPrefixBytes capturedPrefixSHA256 durableBytes durableComplete offset fileBytes fullFileSHA256 prefixBase64 prefixComplete sourceFrames primitiveArgumentCaptured filePrefix functionPrefix line resultAppendRetried failure rawOriginals authorityRestored secondary originalCaptureResult rawDurabilityScope'
SCHEMA_KEYS=tuple(SCHEMA_KEYS_RAW.split())
SOURCE_VALUES_RAW='SOURCE_CAPTURE_ORIGINALS_NOT_REVALIDATED aeris-capture-observation-witness PHYSICAL_ARENA_PRESERVED_NOT_SPARSE_EOF_PROOF RAW_GLOBAL_OR_ROLE_QUOTA_REACHED_EOF_NOT_OBSERVED aeris-lifecycle23-failed-final aeris-raw-arena-forensic-descriptor PHYSICAL_ARENA_PRESERVED_NOT_SPARSE_EOF RUNTIME_LIFECYCLE23_SHORT7 sdk-first sdk-second native-gate unused-maintenance polygon corridor aeris-raw-arena-range aeris-runtime-lifecycle23-diagnostic-context RUNTIME_LIFECYCLE23_FRESH1 fresh-install intent result -I -S -B aeris-runtimelifecycle23-preactor-source-eligibility ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE aeris-unified-source-error-prefix aeris-unified-controller-failed-final UNSAFE_OR_UNCERTAIN_NOT_READ NOT_OBSERVED_NO_FILE VERIFIED_FILE_BYTES_NOT_UNOBSERVED_STREAM aeris-runtimelifecycle23-qualified-child-failure ORIGINAL_CAPTURE_OBSERVATION_NOT_CURRENT_REVALIDATION OWNED_ROOT_TIMEOUT ORIGINAL_RAW_CAPTURE_128K_BOUND_INCOMPLETE_PREFIX NORMAL_SOURCE_ADMIN_PROFILE_BOUND'
SOURCE_VALUES=tuple(SOURCE_VALUES_RAW.split())

def need(ok,code):
 if not ok:raise ValueError('TYPED_DIAGNOSTIC20_'+code)


def canonical(value):
 return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def dictionary(strings):
 need(type(SCHEMA_KEYS)is tuple and SCHEMA_KEYS==tuple(SCHEMA_KEYS_RAW.split())and type(SOURCE_VALUES)is tuple and SOURCE_VALUES==tuple(SOURCE_VALUES_RAW.split())and type(HEADER)is struct.Struct and HEADER.format=='<4sB3xII32s32s'and HEADER.size==80 and type(HEX)is set and HEX==set('0123456789abcdef'),'SOURCE_SCHEMA_CONSTANTS')
 need(type(strings)in(tuple,list,set,frozenset)and all(type(x)is str for x in strings),'DICTIONARY_TYPE')
 rows=tuple(sorted(set(strings)));need(len(rows)<65536,'DICTIONARY_SIZE')
 return rows,hashlib.sha256(canonical(rows)).digest()


def selected_dictionary(fixed_paths):
 need(type(fixed_paths)in(tuple,list)and all(type(p)is str for p in fixed_paths),'SOURCE_FIXED_PATHS')
 return dictionary((*SCHEMA_KEYS,*SOURCE_VALUES,*fixed_paths))[0]


def _codepoints(value):
 bits=0;count=0;out=bytearray()
 for char in value:
  n=ord(char)
  if n<128:word,width=n,8
  elif n<=65535:word,width=(2<<16)|n,18
  else:word,width=(3<<21)|n,23
  bits=(bits<<width)|word;count+=width
  while count>=8:
   count-=8;out.append((bits>>count)&255);bits&=(1<<count)-1
 if count:out.append(bits<<(8-count))
 return bytes(out)


def _uncodepoints(raw,n):
 position=0;total=len(raw)*8
 def bits(k):
  nonlocal position
  need(position+k<=total,'CODEPOINT_TORN');v=0
  for _ in range(k):v=(v<<1)|((raw[position//8]>>(7-position%8))&1);position+=1
  return v
 result=[]
 for _ in range(n):
  first=bits(1)
  if first==0:v=bits(7)
  elif bits(1)==0:
   v=bits(16);need(v>=128,'CODEPOINT_BMP_CANONICAL')
  else:
   v=bits(21);need(65536<=v<=0x10ffff,'CODEPOINT_NONBMP_CANONICAL')
  result.append(chr(v))
 need(total-position<8 and bits(total-position)==0,'CODEPOINT_PADDING')
 return ''.join(result)


def encode(raw,strings,*,maximum=MAX_WIRE):
 need(type(raw)is bytes and 0<len(raw)<=MAX_LOGICAL,'ORIGINAL_LOGICAL_BOUND')
 value=json.loads(raw);need(canonical(value)==raw,'ORIGINAL_CANONICAL')
 rows,digest=dictionary(strings);ids={s:n for n,s in enumerate(rows)}
 def visit(v,depth):
  need(depth<=MAX_DEPTH,'DEPTH')
  if v is None:return b'n'
  if type(v)is bool:return b't'if v else b'f'
  if type(v)is int:
   need(-(2**63)<=v<2**64,'INTEGER_BOUND')
   return (b'u'+struct.pack('<Q',v))if v>=0 else(b'i'+struct.pack('<q',v))
  if type(v)is str:
   if v in ids:return b'd'+struct.pack('<H',ids[v])
   if len(v)==64 and all(c in'0123456789abcdef'for c in v):return b'h'+bytes.fromhex(v)
   try:
    body=base64.b64decode(v,validate=True)
    if len(body)<=255 and base64.b64encode(body).decode()==v and len(body)+2<len(v.encode()):return b'b'+bytes([len(body)])+body
   except (ValueError,UnicodeError):pass
   body=v.encode('utf-8','surrogatepass');need(len(body)<=MAX_LOGICAL,'STRING_BOUND')
   packed=_codepoints(v)
   if len(packed)+5<len(body)+3:return b'c'+struct.pack('<HH',len(v),len(packed))+packed
   return b's'+struct.pack('<H',len(body))+body
  if type(v)is list:
   need(len(v)<=256,'LIST_BOUND');return b'l'+struct.pack('<H',len(v))+b''.join(visit(x,depth+1)for x in v)
  need(type(v)is dict and len(v)<=256 and all(type(k)is str for k in v),'OBJECT_BOUND')
  return b'o'+struct.pack('<H',len(v))+b''.join(visit(k,depth+1)+visit(v[k],depth+1)for k in sorted(v))
 body=visit(value,0);wire=HEADER.pack(MAGIC,1,len(raw),len(body),hashlib.sha256(raw).digest(),digest)+body
 need(type(maximum)is int and 0<maximum<=MAX_WIRE and len(wire)<=maximum,'PHYSICAL_PROFILE')
 need(decode(wire,rows)==raw,'PREPUBLICATION_ORIGINAL_ROUNDTRIP')
 return wire


def decode(wire,strings):
 need(type(wire)is bytes and HEADER.size<len(wire)<=MAX_WIRE,'WIRE_BOUND')
 magic,version,logical,size,sha,digest=HEADER.unpack_from(wire)
 need(wire[5:8]==b'\0\0\0','RESERVED_HEADER')
 rows,expected=dictionary(strings)
 need(magic==MAGIC and type(version)is int and version==1 and 0<logical<=MAX_LOGICAL and size==len(wire)-HEADER.size and digest==expected,'HEADER_OR_SOURCE_DICTIONARY')
 at=HEADER.size
 def take(n):
  nonlocal at
  need(0<=n<=len(wire)-at,'TORN');body=wire[at:at+n];at+=n;return body
 def visit(depth):
  need(depth<=MAX_DEPTH,'DEPTH');tag=take(1)
  if tag==b'n':return None
  if tag in(b't',b'f'):return tag==b't'
  if tag==b'u':return struct.unpack('<Q',take(8))[0]
  if tag==b'i':
   v=struct.unpack('<q',take(8))[0];need(v<0,'SIGNED_CANONICAL');return v
  if tag==b'd':
   n=struct.unpack('<H',take(2))[0];need(n<len(rows),'DICTIONARY_INDEX');return rows[n]
  if tag==b'h':return take(32).hex()
  if tag==b'b':return base64.b64encode(take(take(1)[0])).decode()
  if tag==b's':return take(struct.unpack('<H',take(2))[0]).decode('utf-8','surrogatepass')
  if tag==b'c':
   n,size=struct.unpack('<HH',take(4));return _uncodepoints(take(size),n)
  need(tag in(b'l',b'o'),'TAG');n=struct.unpack('<H',take(2))[0];need(n<=256,'MEMBER_BOUND')
  if tag==b'l':return[visit(depth+1)for _ in range(n)]
  value={};previous=None
  for _ in range(n):
   key=visit(depth+1);need(type(key)is str and(previous is None or key>previous),'OBJECT_KEYS');previous=key;value[key]=visit(depth+1)
  return value
 value=visit(0);need(at==len(wire),'TRAILING');raw=canonical(value)
 need(len(raw)==logical and hashlib.sha256(raw).digest()==sha,'ORIGINAL_SHA_OR_LENGTH')
 return raw


def _validate_error(v):
 required={'format','kind','observedBytes','observedSHA256','prefixBase64','prefixComplete'}
 need(type(v)is dict and required<=set(v)<=required|{'sourceFrames','primitiveArgumentCaptured'},'ERROR_SCHEMA')
 need(v['format']=='aeris-unified-source-error-prefix'and type(v['kind'])is str and len(v['kind'])<=64,'ERROR_KIND')
 need(type(v['observedBytes'])is int and 0<=v['observedBytes']<2**64 and type(v['prefixComplete'])is bool,'ERROR_ORIGINAL_COUNTS')
 need(type(v['observedSHA256'])is str and len(v['observedSHA256'])==64 and set(v['observedSHA256'])<=HEX,'ERROR_SHA')
 prefix=base64.b64decode(v['prefixBase64'],validate=True);need(len(prefix)<=96 and base64.b64encode(prefix).decode()==v['prefixBase64'],'ERROR_PREFIX')
 if 'primitiveArgumentCaptured'in v:need(type(v['primitiveArgumentCaptured'])is bool,'ERROR_PRIMITIVE_FLAG')
 if 'sourceFrames'in v:
  need(type(v['sourceFrames'])is list and len(v['sourceFrames'])<=4,'ERROR_FRAMES')
  for f in v['sourceFrames']:
   need(type(f)is dict and set(f)=={'filePrefix','functionPrefix','line'}and type(f['filePrefix'])is str and len(f['filePrefix'])<=96 and type(f['functionPrefix'])is str and len(f['functionPrefix'])<=48 and type(f['line'])is int and 0<=f['line']<2**64,'ERROR_FRAME_BOUNDS')

def validate_observation(v):
 need(type(v)is dict and set(v)=={'format','version','sourceContextSHA256','streams','pipeEOF','resultCommitted','rawStart'}and v['format']=='aeris-capture-observation-witness'and type(v['version'])is int and v['version']==1,'OBSERVATION_WITNESS_SCHEMA')
 need(type(v['sourceContextSHA256'])is str and len(v['sourceContextSHA256'])==64 and set(v['sourceContextSHA256'])<=HEX,'OBSERVATION_CONTEXT_SHA')
 need(type(v['pipeEOF'])is dict and set(v['pipeEOF'])=={'stdout','stderr'}and all(type(x)is bool for x in v['pipeEOF'].values())and type(v['resultCommitted'])is bool,'OBSERVATION_EOF_AND_RESULT_COMMIT')
 need(type(v['rawStart'])is dict and set(v['rawStart'])=={'stdout','stderr'}and all(type(x)is int and 0<=x<=131072 for x in v['rawStart'].values()),'OBSERVATION_ADMITTED_RANGE_START')
 streams=v['streams'];need(type(streams)is dict and set(streams)=={'stdout','stderr'},'OBSERVATION_STREAMS')
 for r in streams.values():
  need(type(r)is dict and set(r)=={'observedBytes','observedSHA256','capturedPrefixBytes','capturedPrefixSHA256','durableBytes','durableSHA256','durableComplete'},'OBSERVATION_ORIGINAL_SCHEMA')
  for key in('observedBytes','capturedPrefixBytes','durableBytes'):need(type(r[key])is int and 0<=r[key]<=131072,'OBSERVATION_COUNT_BOUND')
  for key in('observedSHA256','capturedPrefixSHA256','durableSHA256'):need(type(r[key])is str and len(r[key])==64 and set(r[key])<=HEX,'OBSERVATION_HASH')
  need(r['durableBytes']<=r['capturedPrefixBytes']<=r['observedBytes']and type(r['durableComplete'])is bool and r['durableComplete']==(r['durableBytes']==r['observedBytes']),'OBSERVATION_DURABILITY_DISTINCTION')
 need(sum(v['rawStart'].values())+sum(r['observedBytes']for r in streams.values())<=131072,'OBSERVATION_ROLE_AND_GLOBAL_HARD_BOUND')
 return True

def _validate_result(v,strings):
 from .factored_control import ROLES
 required={'runtimeFailureObserved','kind','version','role','candidate','status','rootPID','rootExit','durationNs','wrapperFailure','originalCaptureComplete','flightAcceptance','raw'}
 need(type(v)is dict and required<=set(v)<=required|{'observedRaw','physicalArena'},'RESULT_SCHEMA')
 need(v['kind']=='result'and type(v['version'])is int and v['version']==1 and v['role']in ROLES and v['status']in('ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE','FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'),'RESULT_SOURCE_ENUMS')
 need(v['flightAcceptance']is False and type(v['runtimeFailureObserved'])is bool and type(v['originalCaptureComplete'])is bool,'RESULT_FLAGS')
 need(type(v['rootPID'])is int and 0<=v['rootPID']<2**64 and type(v['durationNs'])is int and 0<=v['durationNs']<2**64 and(v['rootExit']is None or type(v['rootExit'])is int and -(2**63)<=v['rootExit']<2**63),'RESULT_CLOCK_PID_EXIT')
 need(type(v['candidate'])is str and len(v['candidate'])==64 and set(v['candidate'])<=HEX,'RESULT_C0')
 if v['wrapperFailure']is not None:
  if type(v['wrapperFailure'])is str:need(v['wrapperFailure']in strings,'SOURCE_FAILURE_LITERAL')
  else:_validate_error(v['wrapperFailure'])
 need(type(v['raw'])is dict and set(v['raw'])=={'stdout','stderr'},'RESULT_RANGE_STREAMS')
 for stream,r in v['raw'].items():
  need(type(r)is dict and set(r)=={'format','version','path','stream','offset','bytes','sha256','sourceContextSHA256'}and r['format']=='aeris-raw-arena-range'and type(r['version'])is int and r['version']==1 and r['stream']==stream and r['path']in strings,'VERSIONED_ARENA_REFERENCE')
  need(type(r['offset'])is int and 0<=r['offset']<=131072 and type(r['bytes'])is int and 0<=r['bytes']<=131072,'RAW_ROLE_COUNTS')
  for key in('sha256','sourceContextSHA256'):need(type(r[key])is str and len(r[key])==64 and set(r[key])<=HEX,'RANGE_SHA')
 need(sum(r['bytes']for r in v['raw'].values())<=131072,'ORIGINAL_ROLE_RAW128K')
 if 'observedRaw'in v:
  need(type(v['observedRaw'])is dict and set(v['observedRaw'])=={'stdout','stderr'},'OBSERVED_STREAMS')
  for r in v['observedRaw'].values():
   need(type(r)is dict and set(r)=={'observedBytes','observedSHA256','capturedPrefixBytes','capturedPrefixSHA256','durableBytes','durableSHA256','durableComplete'},'OBSERVED_SCHEMA')
   for key in('observedBytes','capturedPrefixBytes','durableBytes'):need(type(r[key])is int and 0<=r[key]<2**64,'OBSERVED_COUNT')
   for key in('observedSHA256','capturedPrefixSHA256','durableSHA256'):need(type(r[key])is str and len(r[key])==64 and set(r[key])<=HEX,'OBSERVED_SHA')
   need(type(r['durableComplete'])is bool,'OBSERVED_COMPLETE')
 if 'physicalArena'in v:
  r=v['physicalArena'];need(type(r)is dict and set(r)=={'path','sparseLogicalBytes','observedBytesNotSparseEOF','durableCounts','countsUncertain'}and r['path']in strings and type(r['sparseLogicalBytes'])is int and r['sparseLogicalBytes']==131072 and type(r['countsUncertain'])is bool,'PHYSICAL_ARENA_NOT_OBSERVED_EOF')
  need(type(r['observedBytesNotSparseEOF'])is int and 0<=r['observedBytesNotSparseEOF']<=131072 and type(r['durableCounts'])is dict and set(r['durableCounts'])=={'stdout','stderr'},'PHYSICAL_ARENA_COUNTS')
  need(all(type(x)is int and 0<=x<=131072 for x in r['durableCounts'].values())and sum(r['durableCounts'].values())<=131072,'COMMITTED_GLOBAL_RAW128K')


def validate_record(kind,value,strings):
 from .factored_control import ROLES
 need(kind=='terminal'and type(value)is dict,'ONLY_TERMINAL_TYPED_RECORD')
 common={'format','version','status','candidateSHA256','role','flightAcceptance','resultAppendRetried'}
 need(common<=set(value)and type(value['version'])is int and value['version']==1 and value['status']=='FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'and value['role']in ROLES and value['flightAcceptance']is False and value['resultAppendRetried']is False,'TERMINAL_SOURCE_FLAGS')
 need(type(value['candidateSHA256'])is str and len(value['candidateSHA256'])==64 and set(value['candidateSHA256'])<=HEX,'TERMINAL_C0')
 if value['format']=='aeris-runtimelifecycle23-qualified-child-failure':
  need(set(value)==common|{'originalCaptureResult','rawDurabilityScope'}and value['rawDurabilityScope']=='ORIGINAL_CAPTURE_OBSERVATION_NOT_CURRENT_REVALIDATION','CHILD_TERMINAL_SOURCE')
  _validate_result(value['originalCaptureResult'],strings);need(value['originalCaptureResult']['candidate']==value['candidateSHA256']and value['originalCaptureResult']['role']==value['role'],'CHILD_TERMINAL_C0_ROLE')
 else:
  need(value['format']=='aeris-lifecycle23-failed-final'and set(value)==common|{'failure','arenaOriginal','authorityRestored','captureObservation'}and value['authorityRestored']is False,'FAILURE_TERMINAL_SOURCE')
  _validate_error(value['failure'])
  if value['captureObservation']is not None:validate_observation(value['captureObservation'])
  r=value['arenaOriginal'];base={'format','version','path','status','observedCountsKnown','committedCountsKnown'}
  need(type(r)is dict and base<=set(r)and r['format']=='aeris-raw-arena-forensic-descriptor'and type(r['version'])is int and r['version']==1 and r['path']in strings and r['observedCountsKnown']is False and type(r['committedCountsKnown'])is bool,'ARENA_FORENSIC_SCHEMA')
  if r['status']=='SOURCE_CAPTURE_ORIGINALS_NOT_REVALIDATED':
   need(set(r)==base|{'secondary'}and r['committedCountsKnown']is False and value['captureObservation']is not None,'SOURCE_CAPTURE_NOT_REVALIDATED')
   if r['secondary']is not None:_validate_error(r['secondary'])
  elif r['status']=='UNSAFE_OR_UNCERTAIN_NOT_READ':
   need(set(r)==base|{'secondary'}and r['committedCountsKnown']is False,'ARENA_UNCERTAIN_SCHEMA');_validate_error(r['secondary'])
  elif r['status']=='NOT_OBSERVED_NO_ARENA':need(set(r)==base and r['committedCountsKnown']is False,'NO_ARENA_NOT_EOF')
  else:
   need(r['status']=='PHYSICAL_ARENA_PRESERVED_NOT_SPARSE_EOF_PROOF'and base|{'physicalSHA256','physicalBytes'}<=set(r)<=base|{'physicalSHA256','physicalBytes','committedCounts','sourceContextSHA256','pending'},'ARENA_PHYSICAL_NOT_RAW')
   need(type(r['physicalBytes'])is int and 0<=r['physicalBytes']<=131072 and type(r['physicalSHA256'])is str and len(r['physicalSHA256'])==64 and set(r['physicalSHA256'])<=HEX,'ARENA_PHYSICAL_SHA')
   if r['committedCountsKnown']:
    need(set(r)==base|{'physicalSHA256','physicalBytes','committedCounts','sourceContextSHA256','pending'}and type(r['pending'])is bool,'ARENA_COMMITTED_CURSOR')
    need(type(r['committedCounts'])is dict and set(r['committedCounts'])=={'stdout','stderr'}and all(type(x)is int and 0<=x<=131072 for x in r['committedCounts'].values())and sum(r['committedCounts'].values())<=131072,'ARENA_GLOBAL_CURSOR')
    need(type(r['sourceContextSHA256'])is str and len(r['sourceContextSHA256'])==64 and set(r['sourceContextSHA256'])<=HEX,'ARENA_CONTEXT_SHA')
 return True

def encode_record(kind,raw,strings,*,maximum=MAX_WIRE):
 value=json.loads(raw);validate_record(kind,value,strings)
 def keys(v):
  if type(v)is dict:
   need(all(k in strings for k in v),'SOURCE_SCHEMA_KEYS')
   for x in v.values():keys(x)
  elif type(v)is list:
   for x in v:keys(x)
 keys(value);return encode(raw,strings,maximum=maximum)

def lifecycle_terminal_profile_proof(strings,arena_path):
 """All optional source-error shapes + literal Unicode under logical8KiB.
 Scalar wire sizes are fixed; templates use shortest decimal0 andTrue.
 8/18/23 bit literals grow at most JSON-surplus/4 +3B perstring.
 """
 from .factored_control import ROLES
 rows=set(strings)
 def plain(n):
  for i in range(1000):
   s=('!'+str(i)+'x'*n)[:n]
   if s not in rows:return s
  raise ValueError('LIFECYCLE23_TERMINAL_PROOF_COLLISION')
 def measure(v):
  raw=canonical(v);wire=encode(raw,strings);return len(raw),len(wire)-HEADER.size
 variants=[]
 for count in(-1,0,1,2,3,4):
  for primitive in(False,True):
   v={'format':'aeris-unified-source-error-prefix','kind':plain(64),'observedBytes':0,'observedSHA256':'e'*64,'prefixBase64':base64.b64encode(bytes(range(96))).decode(),'prefixComplete':True}
   if count>=0:v['sourceFrames']=[{'filePrefix':plain(96),'functionPrefix':plain(48),'line':0}for _ in range(count)]
   if primitive:v['primitiveArgumentCaptured']=True
   j,b=measure(v);variants.append((j,b,1+2*max(0,count)))
 base={'format':'aeris-lifecycle23-failed-final','version':1,'status':'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE','captureObservation':None,'failure':None,'arenaOriginal':{'format':'aeris-raw-arena-forensic-descriptor','version':1,'path':arena_path,'status':'UNSAFE_OR_UNCERTAIN_NOT_READ','observedCountsKnown':False,'committedCountsKnown':False,'secondary':None},'candidateSHA256':'a'*64,'role':min(ROLES,key=len),'flightAcceptance':False,'authorityRestored':False,'resultAppendRetried':False}
 bj,bb=measure(base);worst=0
 for j,b,n in variants:
  for j2,b2,n2 in variants:
   logical=bj+j-4+j2-4;body=bb+b-1+b2-1;bound=HEADER.size+body+(8192-logical+3)//4+3*(n+n2)
   worst=max(worst,bound)
 # Enumerate the other actual producer descriptors with their EXACT fixed
 # fields. Sparse-size/physical SHA never substitutes for committed counts.
 descriptors=[{'format':'aeris-raw-arena-forensic-descriptor','version':1,'path':arena_path,'status':'NOT_OBSERVED_NO_ARENA','observedCountsKnown':False,'committedCountsKnown':False}]
 physical={'format':'aeris-raw-arena-forensic-descriptor','version':1,'path':arena_path,'status':'PHYSICAL_ARENA_PRESERVED_NOT_SPARSE_EOF_PROOF','observedCountsKnown':False,'committedCountsKnown':False,'physicalSHA256':'e'*64,'physicalBytes':0}
 descriptors.append({'format':'aeris-raw-arena-forensic-descriptor','version':1,'path':arena_path,'status':'SOURCE_CAPTURE_ORIGINALS_NOT_REVALIDATED','observedCountsKnown':False,'committedCountsKnown':False,'secondary':None})
 descriptors.extend((physical,{**physical,'committedCountsKnown':True,'committedCounts':{'stdout':0,'stderr':0},'sourceContextSHA256':'e'*64,'pending':True}))
 for descriptor in descriptors:
  template={**base,'arenaOriginal':descriptor};tj,tb=measure(template)
  for j,b,n in variants:
   logical=tj+j-4;body=tb+b-1
   worst=max(worst,HEADER.size+body+(8192-logical+3)//4+3*n)
 # Exact largest source-body tags: keys/known strings3B, SHA33B, ints9B,
 # bool/null1B, container3B. Error unknown strings use23bits/codepoint.
 error=3+8*3+3+(5+(64*23+7)//8)+9+33+98+1+(3+4*(3+3*3+(5+(96*23+7)//8)+(5+(48*23+7)//8)+9))+1
 rawref=3+8*3+3+9+3+3+9+9+33+33
 observed=3+7*3+3*9+3*33+1
 physical=3+5*3+3+9+9+(3+2*3+2*9)+1
 result=3+15*3+(1+3+9+3+33+3+9+9+9+error+1+1)+(3+2*3+2*rawref)+(3+2*3+2*observed)+physical
 child=3+9*3+3+9+3+33+3+1+1+result+3+HEADER.size
 observation=3+7*3+3+9+33+(3+2*3+2*observed)+(3+2*3+2)+1+(3+2*3+2*9)
 worst+=observation-1
 need(worst<=4096 and child<=4096,'TERMINAL_ANALYTIC4K_PROFILE')
 return {'format':'aeris-lifecycle23-terminal-bound','version':1,'unknownFrameUnicodePreserved':True,'optionalErrorShapesEnumerated':True,'logicalHardBytes':8192,'sourceErrorWireBodyMaximum':error,'captureObservationWireBodyMaximum':observation,'resultWireBodyMaximum':result,'failureWireMaximumBytes':worst,'childWireMaximumBytes':child,'maximumWireBytes':max(worst,child),'physicalBytes':4096,'rawSparseLengthIsNotObservedCount':True}
