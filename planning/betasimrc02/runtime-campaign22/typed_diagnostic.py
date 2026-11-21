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
SCHEMA_KEYS_RAW='format version qualificationScope candidateSHA256 profileSHA256 auditReceiptSHA256 roles kind role candidate argvSHA256 argvSourceRef authorizationRef adminSourceSHA256 maximumSeconds captureBoundBytes phaseEligibility rawStart startedHostNs path bytes sha256 supported fixedAdministrativeAllocationProfile140KiB typedDiagnostic4KiBProfile typedDiagnosticProfileSHA256 reasons sourceSHA256 requiredRootAndAdminFlags offlineAuditExecutedByRuntime preactorEmittedBytes preactorContainerBytes runtimeRawBytes runtimeFailureBytes historyFailureBytes knownOSWritersSourceChecked originalAuthorizationSchemaUnchanged actorAuthorityGranted stdout stderr runtimeFailureObserved status rootPID rootExit durationNs wrapperFailure originalCaptureComplete flightAcceptance raw observedRaw physicalRawSuffix observedBytes observedSHA256 capturedPrefixBytes capturedPrefixSHA256 durableBytes durableComplete offset fileBytes fullFileSHA256 prefixBase64 prefixComplete sourceFrames primitiveArgumentCaptured filePrefix functionPrefix line resultAppendRetried failure rawOriginals authorityRestored secondary originalCaptureResult rawDurabilityScope'
SCHEMA_KEYS=tuple(SCHEMA_KEYS_RAW.split())
SOURCE_VALUES_RAW='aeris-runtime-campaign22-diagnostic-context RUNTIME_CAMPAIGN22_FRESH1 fresh-install intent result -I -S -B aeris-runtimecampaign22-preactor-source-eligibility ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE aeris-unified-source-error-prefix aeris-unified-controller-failed-final UNSAFE_OR_UNCERTAIN_NOT_READ NOT_OBSERVED_NO_FILE VERIFIED_FILE_BYTES_NOT_UNOBSERVED_STREAM aeris-runtimecampaign22-qualified-child-failure ORIGINAL_CAPTURE_OBSERVATION_NOT_CURRENT_REVALIDATION OWNED_ROOT_TIMEOUT ORIGINAL_RAW_CAPTURE_128K_BOUND_INCOMPLETE_PREFIX NORMAL_SOURCE_ADMIN_PROFILE_BOUND'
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

def validate_record(kind,value,strings):
 """The bounded source-produced schemas, not an arbitrary JSON compressor.

 Unknown frame strings remain literal and byte-preserving. The Unicode
 codepoint representation bounds them without adding payload-derived entries.
 """
 rows=set(strings)
 def obj(v,keys):need(type(v)is dict and set(v)==set(keys.split()),'FINITE_OBJECT')
 def uint(v):need(type(v)is int and 0<=v<2**64,'FINITE_U64')
 def digest(v):need(type(v)is str and len(v)==64 and set(v)<=HEX,'FINITE_SHA')
 def fixed(v):need(type(v)is str and v in rows,'SOURCE_STRING_DICTIONARY')
 def boolean(v):need(type(v)is bool,'FINITE_BOOL')
 def ref(v):
  obj(v,'path offset bytes sha256');fixed(v['path']);uint(v['offset']);uint(v['bytes']);digest(v['sha256']);need(v['bytes']<=131072,'RAW128K')
 def error(v):
  need(type(v)is dict and {'format','kind','observedBytes','observedSHA256','prefixBase64','prefixComplete'}<=set(v)<={'format','kind','observedBytes','observedSHA256','prefixBase64','prefixComplete','sourceFrames','primitiveArgumentCaptured'},'SOURCE_ERROR_SCHEMA')
  need(v['format']=='aeris-unified-source-error-prefix','SOURCE_ERROR_FORMAT');fixed(v['format']);need(type(v['kind'])is str and len(v['kind'])<=64,'SOURCE_ERROR_KIND64CHARS');uint(v['observedBytes']);digest(v['observedSHA256']);boolean(v['prefixComplete'])
  need(type(v['prefixBase64'])is str,'SOURCE_ERROR_PREFIX_TYPE')
  b=base64.b64decode(v['prefixBase64'],validate=True);need(len(b)<=96 and base64.b64encode(b).decode()==v['prefixBase64'],'SOURCE_ERROR_ORIGINAL_PREFIX96')
  if 'primitiveArgumentCaptured'in v:boolean(v['primitiveArgumentCaptured'])
  if 'sourceFrames'in v:
   need(type(v['sourceFrames'])is list and len(v['sourceFrames'])<=4,'SOURCE_ERROR_FRAMES4')
   for f in v['sourceFrames']:
    obj(f,'filePrefix functionPrefix line');need(type(f['filePrefix'])is str and len(f['filePrefix'])<=96 and type(f['functionPrefix'])is str and len(f['functionPrefix'])<=48,'ORIGINAL_SOURCE_FRAME_CHARACTER_BOUNDS');uint(f['line'])
 if kind=='context':
  obj(value,'format version qualificationScope candidateSHA256 profileSHA256 auditReceiptSHA256 roles')
  for k in('format','qualificationScope'):fixed(value[k])
  need(value['format']=='aeris-runtime-campaign22-diagnostic-context'and value['qualificationScope']=='RUNTIME_CAMPAIGN22_FRESH1','EXACT_CONTEXT_SOURCE')
  need(type(value['version'])is int and value['version']==1 and value['roles']==['fresh-install'],'FINITE_CONTEXT')
  for k in('candidateSHA256','profileSHA256','auditReceiptSHA256'):digest(value[k])
 elif kind=='intent':
  obj(value,'kind version role candidate argvSHA256 argvSourceRef authorizationRef adminSourceSHA256 maximumSeconds captureBoundBytes phaseEligibility rawStart startedHostNs')
  for k in('kind','role'):fixed(value[k])
  need(value['kind']=='intent','EXACT_INTENT_KIND')
  for k in('candidate','argvSHA256','adminSourceSHA256'):digest(value[k])
  for k in('argvSourceRef','authorizationRef'):
   v=value[k];obj(v,'path bytes sha256');fixed(v['path']);uint(v['bytes']);digest(v['sha256']);need(v['bytes']<=8192,'AUTHORITY_ORIGINAL_BOUND')
  need(type(value['version'])is int and value['version']==1 and value['role']=='fresh-install'and type(value['maximumSeconds'])is int and value['maximumSeconds']==600 and type(value['captureBoundBytes'])is int and value['captureBoundBytes']==131072,'FINITE_INTENT')
  obj(value['rawStart'],'stdout stderr');need(all(type(x)is int and x==0 for x in value['rawStart'].values()),'FRESH_ZERO_START');uint(value['startedHostNs'])
  p=value['phaseEligibility'];obj(p,'format version supported fixedAdministrativeAllocationProfile140KiB typedDiagnostic4KiBProfile typedDiagnosticProfileSHA256 reasons sourceSHA256 requiredRootAndAdminFlags offlineAuditExecutedByRuntime preactorEmittedBytes preactorContainerBytes runtimeRawBytes runtimeFailureBytes historyFailureBytes knownOSWritersSourceChecked originalAuthorizationSchemaUnchanged actorAuthorityGranted')
  fixed(p['format']);digest(p['sourceSHA256']);need(p['reasons']==[] and p['supported']is True and p['fixedAdministrativeAllocationProfile140KiB']is True and p['requiredRootAndAdminFlags']==['-I','-S','-B'],'FINITE_SOURCE_ELIGIBILITY')
  need(p['format']=='aeris-runtimecampaign22-preactor-source-eligibility','EXACT_ELIGIBILITY_FORMAT')
  need(p['offlineAuditExecutedByRuntime']is False and p['actorAuthorityGranted']is False and p['knownOSWritersSourceChecked']is True and p['originalAuthorizationSchemaUnchanged']is True,'FINITE_SOURCE_FLAGS')
  need(p['typedDiagnostic4KiBProfile']is True,'FINITE_TYPED_PROFILE');digest(p['typedDiagnosticProfileSHA256'])
  for k,n in(('version',1),('preactorEmittedBytes',8192),('preactorContainerBytes',32768),('runtimeRawBytes',131072),('runtimeFailureBytes',163840),('historyFailureBytes',32768)):need(type(p[k])is int and p[k]==n,'FINITE_SOURCE_LIMITS')
 elif kind=='result':
  required={'runtimeFailureObserved','kind','version','role','candidate','status','rootPID','rootExit','durationNs','wrapperFailure','originalCaptureComplete','flightAcceptance','raw'}
  need(type(value)is dict and required<=set(value)<=required|{'observedRaw','physicalRawSuffix'},'FINITE_RESULT_SCHEMA')
  need(len(canonical(value))<=4096,'UNCHANGED_RESULT_LOGICAL4K_PROFILE')
  for k in('kind','role','status'):fixed(value[k])
  need(value['kind']=='result'and value['status']in('ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE','FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'),'EXACT_RESULT_KIND_STATUS')
  digest(value['candidate']);uint(value['rootPID']);uint(value['durationNs']);need(value['rootExit']is None or type(value['rootExit'])is int and -(2**63)<=value['rootExit']<2**63,'EXIT_SIGNED64')
  need(type(value['version'])is int and value['version']==1 and value['role']=='fresh-install','FINITE_RESULT')
  for k in('runtimeFailureObserved','originalCaptureComplete','flightAcceptance'):boolean(value[k])
  v=value['wrapperFailure']
  if type(v)is str:fixed(v)
  elif v is not None:error(v)
  obj(value['raw'],'stdout stderr')
  for v in value['raw'].values():ref(v)
  need(sum(v['bytes']for v in value['raw'].values())<=131072,'RAW128K')
  if 'observedRaw'in value:
   obj(value['observedRaw'],'stdout stderr')
   for v in value['observedRaw'].values():
    obj(v,'observedBytes observedSHA256 capturedPrefixBytes capturedPrefixSHA256 durableBytes durableComplete')
    for k in('observedBytes','capturedPrefixBytes','durableBytes'):uint(v[k])
    for k in('observedSHA256','capturedPrefixSHA256'):digest(v[k])
    boolean(v['durableComplete'])
  if 'physicalRawSuffix'in value:
   obj(value['physicalRawSuffix'],'stdout stderr')
   for v in value['physicalRawSuffix'].values():
    obj(v,'offset fileBytes fullFileSHA256');uint(v['offset']);uint(v['fileBytes']);digest(v['fullFileSHA256'])
 elif kind=='terminal':
  required={'format','version','status','candidateSHA256','flightAcceptance','resultAppendRetried'}
  need(type(value)is dict and required<=set(value),'FINITE_TERMINAL')
  for k in('format','status'):fixed(value[k])
  need(value['status']=='FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE','EXACT_FINAL_STATUS')
  digest(value['candidateSHA256']);need(type(value['version'])is int and value['version']==1 and value['flightAcceptance']is False and value['resultAppendRetried']is False,'FINITE_TERMINAL_FLAGS')
  if 'failure'in value:
   need(set(value)==required|{'failure','rawOriginals','authorityRestored'},'FINITE_FAILURE_TERMINAL')
   need(value['format']=='aeris-unified-controller-failed-final'and value['authorityRestored']is False,'EXACT_FAILURE_TERMINAL_FORMAT')
   error(value['failure']);boolean(value['authorityRestored']);obj(value['rawOriginals'],'stdout stderr')
   for v in value['rawOriginals'].values():
    fixed(v['path']);fixed(v['status'])
    if 'secondary'in v:obj(v,'path status secondary');need(v['status']=='UNSAFE_OR_UNCERTAIN_NOT_READ','EXACT_UNCERTAIN_STATUS');error(v['secondary'])
    else:obj(v,'path status bytes sha256');need(v['status']in('NOT_OBSERVED_NO_FILE','VERIFIED_FILE_BYTES_NOT_UNOBSERVED_STREAM'),'EXACT_RAW_ORIGINAL_STATUS');uint(v['bytes']);digest(v['sha256'])
  else:
   need(set(value)==required|{'role','originalCaptureResult','rawDurabilityScope'},'FINITE_CHILD_TERMINAL')
   need(value['format']=='aeris-runtimecampaign22-qualified-child-failure'and value['role']=='fresh-install'and value['rawDurabilityScope']=='ORIGINAL_CAPTURE_OBSERVATION_NOT_CURRENT_REVALIDATION','EXACT_CHILD_FINAL_FORMAT')
   fixed(value['role']);fixed(value['rawDurabilityScope']);validate_record('result',value['originalCaptureResult'],strings)
 else:raise ValueError('TYPED_DIAGNOSTIC20_UNKNOWN_RECORD')
 return True

def encode_record(kind,raw,strings,*,maximum=MAX_WIRE):
 value=json.loads(raw);validate_record(kind,value,strings)
 def keys(v):
  if type(v)is dict:
   need(all(k in strings for k in v),'SOURCE_SCHEMA_KEYS')
   for child in v.values():keys(child)
  elif type(v)is list:
   for child in v:keys(child)
 keys(value)
 return encode(raw,strings,maximum=maximum)

def schema_bounds():
 """Sum every largest source-shaped tag; no ratio or sampled byte count.

 Known strings(keys, enums, paths) use3B; SHA strings33B; u64/i64 use9B;
 bool/null1B; container header3B. Unknown frame/kind characters use at most
 23bits per character plus5B per string, preserving surrogates as well.
 """
 error=3+8*3+(3+259+9+33+98+1+(3+4*(3+3*3+3+3+9))+1)
 literal_error=error-259+(5+(64*23+7)//8)-111+(3+4*(3+3*3+(5+(96*23+7)//8)+(5+(48*23+7)//8)+9))
 raw_ref=3+4*3+3+9+9+33
 observed=3+6*3+3*9+2*33+1
 suffix=3+3*3+2*9+33
 result=3+15*3+(1+3+9+3+33+3+9+9+9+literal_error+1+1)+(3+2*3+2*raw_ref)+(3+2*3+2*observed)+(3+2*3+2*suffix)
 context=3+7*3+3+9+3+3*33+(3+3)
 proof=3+18*3+3+9+1+1+3+33+(3+3*3)+1+5*9+1+1+1+1+33
 intent=3+13*3+3+9+3+33+33+2*(3+3*3+3+9+33)+33+9+9+proof+(3+2*3+2*9)+9
 terminal=3+9*3+3+9+3+33+1+1+error+(3+2*3+2*(3+3*3+3+3+error))+1
 child_terminal=3+9*3+3+9+3+33+1+1+3+result+3
 return {'sourceErrorInternedFramesBody':error,'sourceErrorLiteralUnicodeBody':literal_error,'contextBody':context,'intentBody':intent,'resultBody':result,
  'controlWire':context+intent+result+3*(HEADER.size+64),
  'failureTerminalInternedFramesWire':terminal+HEADER.size,'childTerminalWire':child_terminal+HEADER.size,
  'failureTerminalLiteralUnicodeNeedsJSONKnapsack':True,'physicalControl':4096,'physicalTerminal':4096,
  'rawTwoFilesPhysical':132*1024,'wholeFailureAndTerminalPhysical':140*1024,'originalRawLogical':131072,
  'proofScope':'EXACT_FINITE_SOURCE_DICTIONARY_SCHEMA_NOT_ARBITRARY_JSON'}

def terminal_profile_proof(strings,raw_paths):
 """Finite Unicode knapsack bound, including unknown literal frame names.

 For a string of n ASCII codepoints the literal body costs n+3 bytes.
 Replacing b ASCII points by BMP and a by astral points adds at least
 5b+11a canonical-JSON bytes, but at most(10b+15a)/8 wire bytes.
 Consequently all replacements add at most JSON-surplus/4, plus3 bytes
 per variable string for the alternate tag/length and final bit padding.
 Integer wires stay9 bytes: every template uses the shortest decimal0.
 False boolean is never shorter thanTrue. Omitted optional fields are
 enumerated, not assumed to help. All source-fixed strings are dictionaryIDs.
 """
 need(type(raw_paths)is dict and set(raw_paths)=={'stdout','stderr'},'PROOF_PATHS')
 rows=set(strings)
 def plain(n):
  for k in range(10000):
   s=('!'+str(k)+'x'*n)[:n]
   if s not in rows:return s
  raise ValueError('TYPED_DIAGNOSTIC20_PROOF_LITERAL_COLLISION')
 def measure(v):
  raw=canonical(v);wire=encode(raw,strings);return len(raw),len(wire)-HEADER.size
 variants=[]
 for frame_count in(-1,0,1,2,3,4):
  for primitive in(False,True):
   v={'format':'aeris-unified-source-error-prefix','kind':plain(64),'observedBytes':0,'observedSHA256':'e'*64,'prefixBase64':base64.b64encode(bytes(range(96))).decode(),'prefixComplete':True}
   if frame_count>=0:v['sourceFrames']=[{'filePrefix':plain(96),'functionPrefix':plain(48),'line':0}for _ in range(frame_count)]
   if primitive:v['primitiveArgumentCaptured']=True
   logical,body=measure(v);variants.append((v,logical,body,1+2*max(0,frame_count)))
 base={'format':'aeris-unified-controller-failed-final','version':1,'status':'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE','failure':None,'rawOriginals':{k:{'path':raw_paths[k],'status':'UNSAFE_OR_UNCERTAIN_NOT_READ','secondary':None}for k in raw_paths},'candidateSHA256':'a'*64,'flightAcceptance':False,'authorityRestored':False,'resultAppendRetried':False}
 base_j,base_b=measure(base);worst=0;witness=None
 # Each raw original is either a complete source-error or a fixed original
 # byte reference. The latter has no variable Unicode strings.
 choices={}
 for label in raw_paths:
  out=[]
  for _,j,b,n in variants:out.append((j-4,b-1,n))
  old=base['rawOriginals'][label];oldj,oldb=measure(old)
  for status in('NOT_OBSERVED_NO_FILE','VERIFIED_FILE_BYTES_NOT_UNOBSERVED_STREAM'):
   new={'path':raw_paths[label],'status':status,'bytes':0,'sha256':'e'*64};j,b=measure(new);out.append((j-oldj,b-oldb,0))
  choices[label]=out
 for _,j,b,n in variants:
  for j1,b1,n1 in choices['stdout']:
   for j2,b2,n2 in choices['stderr']:
    ascii_j=base_j+j-4+j1+j2;ascii_b=base_b+b-1+b1+b2;count=n+n1+n2
    if ascii_j>8192:continue
    bound=HEADER.size+ascii_b+(8192-ascii_j+3)//4+3*count
    if bound>worst:worst=bound;witness={'asciiLogical':ascii_j,'asciiWire':HEADER.size+ascii_b,'variableStrings':count,'jsonSurplus':8192-ascii_j}
 need(worst<=4096,'TERMINAL_ANALYTIC_BOUND_NOT_FUNDED')
 return {'format':'aeris-budget20-terminal-finite-bound','version':1,'maximumWireBytes':worst,'physicalBytes':4096,'originalLogicalHardBytes':8192,'variableStringModes':[8,18,23],'allOptionalErrorShapesEnumerated':True,'shortestIntegerSpellingsUsed':True,'dictionaryOnlySourceAuthored':True,'witness':witness}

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
