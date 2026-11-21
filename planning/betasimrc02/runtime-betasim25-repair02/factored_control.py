"""Finite campaign source equalities, not compression or reused execution proof."""
import hashlib,json,struct
ROLES=('fresh-install', 'sdk-first', 'sdk-second', 'native-gate', 'unused-maintenance', 'polygon', 'corridor', 'polygon-1', 'archive-auto-first', 'polygon-2', 'polygon-3', 'corridor-1', 'archive-auto-second', 'corridor-2', 'corridor-3', 'archive-auto-third', 'link-loss', 'ap-reboot', 'ap-observation', 'native-restart', 'integrated')
INTENT=struct.Struct('<B32sH32sH32sQII')
NORMAL=struct.Struct('<BQQI32s')
CONTEXT_BYTES=512
CURSOR_BYTES=256
CURSOR_COUNT=2
FRAME_BYTES=64
CONTROL_BYTES=16384
RAW_BYTES=131072
FAILURE_LOGICAL_BYTES=4096

def need(ok,code):
 if not ok:raise ValueError('LIFECYCLE23_CONTROL_'+code)
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def digest(value):
 need(type(value)is str and len(value)==64 and all(c in'0123456789abcdef'for c in value),'SHA256');return bytes.fromhex(value)
def uint(v,maximum=2**64-1):need(type(v)is int and 0<=v<=maximum,'INTEGER_BOUND');return v

def validate_context(ctx):
 need(type(ctx)is dict and set(ctx)=={'format','version','qualificationScope','candidateSHA256','profileSHA256','auditReceiptSHA256','roles','common'},'CONTEXT_SCHEMA')
 need(ctx['format']=='aeris-runtime-betasim25-diagnostic-context'and type(ctx['version'])is int and ctx['version']==1 and ctx['qualificationScope']=='BETA_SIM25_FULL21'and ctx['roles']==list(ROLES),'CONTEXT_SOURCE_ROLE_SCOPE')
 for key in('candidateSHA256','profileSHA256','auditReceiptSHA256'):digest(ctx[key])
 common=ctx['common'];need(type(common)is dict and set(common)=={'adminSourceSHA256','phaseEligibility'},'COMMON_SOURCE_SCHEMA');digest(common['adminSourceSHA256'])
 phase=common['phaseEligibility'];keys='format version supported fixedAdministrativeAllocationProfile148KiB typedDiagnostic4KiBProfile typedDiagnosticProfileSHA256 reasons sourceSHA256 requiredRootAndAdminFlags offlineAuditExecutedByRuntime preactorEmittedBytes preactorContainerBytes runtimeRawBytes runtimeFailureBytes historyFailureBytes knownOSWritersSourceChecked originalAuthorizationSchemaUnchanged actorAuthorityGranted wholeControlPhysicalBytes globalAndRoleRaw128KiB'.split()
 need(type(phase)is dict and set(phase)==set(keys),'EXACT_COMPLETE_SOURCE_ELIGIBILITY_SCHEMA')
 need(phase['format']=='aeris-betasim25-preactor-source-eligibility'and phase['reasons']==[]and phase['requiredRootAndAdminFlags']==['-I','-S','-B'],'SOURCE_ELIGIBILITY_SOURCE_AND_FLAGS')
 for key in('supported','fixedAdministrativeAllocationProfile148KiB','typedDiagnostic4KiBProfile','knownOSWritersSourceChecked','originalAuthorizationSchemaUnchanged','globalAndRoleRaw128KiB'):need(phase[key]is True,'SOURCE_ELIGIBILITY_TRUE_FIELDS')
 for key in('offlineAuditExecutedByRuntime','actorAuthorityGranted'):need(phase[key]is False,'SOURCE_ELIGIBILITY_NOT_AUTHORITY')
 for key,value in(('version',1),('preactorEmittedBytes',8192),('preactorContainerBytes',32768),('runtimeRawBytes',131072),('runtimeFailureBytes',163840),('historyFailureBytes',32768),('wholeControlPhysicalBytes',16384)):need(type(phase[key])is int and phase[key]==value,'SOURCE_ELIGIBILITY_ORIGINAL_LIMITS')
 digest(phase['sourceSHA256']);digest(phase['typedDiagnosticProfileSHA256'])
 return ctx

def _source_context_tail(strings):
 from .typed_diagnostic import dictionary
 rows,_=dictionary(strings);ids={s:i for i,s in enumerate(rows)}
 need(all(s in ids for s in('roles','version',*ROLES)),'SOURCE_ROLES_DICTIONARY')
 word=lambda s:b'd'+struct.pack('<H',ids[s])
 roles=word('roles')+b'l'+struct.pack('<H',len(ROLES))+b''.join(word(r)for r in ROLES)
 version=word('version')+b'u'+struct.pack('<Q',1)
 return roles,version

def context_wire(ctx,strings):
 from .typed_diagnostic import encode,decode,HEADER
 validate_context(ctx);raw=canonical(ctx);wire=encode(raw,strings)
 need(decode(wire,strings)==raw,'CONTEXT_ORIGINAL_ROUNDTRIP')
 body=wire[HEADER.size:];roles,version=_source_context_tail(strings)
 # Sorted exact context schema places source-constant roles before version.
 # Omit only that fixed subtree; original full logical length/SHA stay stored.
 need(body.endswith(roles+version),'SOURCE_ROLES_EXACT_CANONICAL_TAIL')
 body=body[:-len(roles+version)]+version
 head=b'CX25'+struct.pack('<II',len(raw),len(body))+hashlib.sha256(raw).digest()
 need(len(head)+len(body)<=CONTEXT_BYTES,'WHOLE_CONTEXT512')
 return head+body+b'\0'*(CONTEXT_BYTES-len(head)-len(body))

def context_read(block,strings):
 from .typed_diagnostic import decode,HEADER,MAGIC,dictionary
 need(type(block)is bytes and len(block)==CONTEXT_BYTES and block[:4]==b'CX25','CONTEXT_HEADER')
 logical,n=struct.unpack_from('<II',block,4)
 need(0<logical<=8192 and 0<n<=CONTEXT_BYTES-44 and not any(block[44+n:]),'CONTEXT_RESERVED')
 roles,version=_source_context_tail(strings);body=block[44:44+n]
 need(body.endswith(version),'SOURCE_VERSION_CANONICAL_TAIL')
 body=body[:-len(version)]+roles+version
 wire=HEADER.pack(MAGIC,1,logical,len(body),block[12:44],dictionary(strings)[1])+body
 return validate_context(json.loads(decode(wire,strings)))

def authority_path(root,role,kind):return str(root/'evidence/betarc01/reports'/('betasim25-repair02-'+role+'-'+('host01'if kind=='host'else'authorization01')+'.json'))

def range_ref(arena,context,stream,offset,size,digest_value):
 return {'format':'aeris-raw-arena-range','version':1,'path':str(arena),'stream':stream,'offset':offset,'bytes':size,'sha256':digest_value,'sourceContextSHA256':sha(canonical(context))}

def encode_intent(raw,ctx,root):
 ctx=validate_context(ctx);v=json.loads(raw);role=v.get('role');need(role in ROLES,'INTENT_ROLE');i=ROLES.index(role)
 need(type(v)is dict and set(v)=={'kind','version','role','candidate','argvSHA256','argvSourceRef','authorizationRef','adminSourceSHA256','maximumSeconds','captureBoundBytes','phaseEligibility','rawStart','startedHostNs'},'INTENT_SCHEMA')
 a=v['argvSourceRef'];b=v['authorizationRef'];need(type(a)is dict and set(a)=={'path','bytes','sha256'}and type(b)is dict and set(b)==set(a),'AUTHORITY_REFS')
 need(v['kind']=='intent'and type(v['version'])is int and v['version']==1 and v['candidate']==ctx['candidateSHA256']and v['adminSourceSHA256']==ctx['common']['adminSourceSHA256']and v['phaseEligibility']==ctx['common']['phaseEligibility'],'EXACT_FRESH_INTENT_CONTEXT')
 need(type(v['maximumSeconds'])is int and v['maximumSeconds']==(1200 if role=='integrated'else 600) and type(v['captureBoundBytes'])is int and v['captureBoundBytes']==RAW_BYTES,'UNCHANGED_INTENT_LIMITS')
 need(a['path']==authority_path(root,role,'host')and b['path']==authority_path(root,role,'authorization'),'SOURCE_AUTHORITY_PATHS')
 need(type(v['rawStart'])is dict and set(v['rawStart'])=={'stdout','stderr'},'INTENT_RAW_PREFIX')
 body=INTENT.pack(i,digest(v['argvSHA256']),uint(a['bytes'],8192),digest(a['sha256']),uint(b['bytes'],4096),digest(b['sha256']),uint(v['startedHostNs']),uint(v['rawStart']['stdout'],RAW_BYTES),uint(v['rawStart']['stderr'],RAW_BYTES))
 need(decode_intent(body,ctx,root)==raw,'INTENT_CANONICAL_ORIGINAL_ROUNDTRIP');return body

def decode_intent(body,ctx,root):
 need(type(body)is bytes and len(body)==INTENT.size,'INTENT_WIRE');i,argv,ha,hs,aa,az,t,out,err=INTENT.unpack(body);need(i<len(ROLES)and out+err<=RAW_BYTES,'INTENT_ROLE_OR_RAW_BOUND');role=ROLES[i]
 v={'kind':'intent','version':1,'role':role,'candidate':ctx['candidateSHA256'],'argvSHA256':argv.hex(),'argvSourceRef':{'path':authority_path(root,role,'host'),'bytes':ha,'sha256':hs.hex()},'authorizationRef':{'path':authority_path(root,role,'authorization'),'bytes':aa,'sha256':az.hex()},'adminSourceSHA256':ctx['common']['adminSourceSHA256'],'maximumSeconds':1200 if role=='integrated'else 600,'captureBoundBytes':RAW_BYTES,'phaseEligibility':ctx['common']['phaseEligibility'],'rawStart':{'stdout':out,'stderr':err},'startedHostNs':t}
 need(ha<=8192 and aa<=4096,'ORIGINAL_AUTHORITY_LIMITS');return canonical(v)

def encode_normal(raw,ctx,intent,arena):
 v=json.loads(raw);role=v.get('role');need(role in ROLES,'NORMAL_ROLE')
 required={'runtimeFailureObserved','kind','version','role','candidate','status','rootPID','rootExit','durationNs','wrapperFailure','originalCaptureComplete','flightAcceptance','raw'}
 need(type(v)is dict and set(v)==required,'NORMAL_SCHEMA')
 need(v['runtimeFailureObserved']is False and v['kind']=='result'and type(v['version'])is int and v['version']==1 and v['candidate']==ctx['candidateSHA256']and v['status']=='ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE'and type(v['rootExit'])is int and v['rootExit']==0 and v['wrapperFailure']is None and v['originalCaptureComplete']is True and v['flightAcceptance']is False,'NORMAL_SOURCE_FLAGS_NEW_OBSERVATION')
 refs=v['raw'];need(type(refs)is dict and set(refs)=={'stdout','stderr'},'NORMAL_RAW_STREAMS')
 out=refs['stdout'];need(type(out)is dict,'NORMAL_STDOUT_REF');n=uint(out.get('bytes'),4096)
 expected={'stdout':range_ref(arena,ctx,'stdout',intent['rawStart']['stdout'],n,out.get('sha256')),'stderr':range_ref(arena,ctx,'stderr',intent['rawStart']['stderr'],0,sha(b''))}
 need(refs==expected,'NORMAL_EXACT_NEW_RANGE_REFS')
 body=NORMAL.pack(ROLES.index(role),uint(v['rootPID']),uint(v['durationNs']),n,digest(out['sha256']))
 need(decode_normal(body,ctx,intent,arena)==raw,'NORMAL_CANONICAL_ORIGINAL_ROUNDTRIP');return body

def decode_normal(body,ctx,intent,arena):
 need(type(body)is bytes and len(body)==NORMAL.size,'NORMAL_WIRE');i,pid,duration,n,h=NORMAL.unpack(body);need(i<len(ROLES)and ROLES[i]==intent['role']and n<=4096,'NORMAL_ROLE_OR_STDOUT')
 return canonical({'runtimeFailureObserved':False,'kind':'result','version':1,'role':ROLES[i],'candidate':ctx['candidateSHA256'],'status':'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE','rootPID':pid,'rootExit':0,'durationNs':duration,'wrapperFailure':None,'originalCaptureComplete':True,'flightAcceptance':False,'raw':{'stdout':range_ref(arena,ctx,'stdout',intent['rawStart']['stdout'],n,h.hex()),'stderr':range_ref(arena,ctx,'stderr',intent['rawStart']['stderr'],0,sha(b''))}})

def bounds():
 # Deliberately fund160/80 although exact structs are117/53. The RAW failure
 # member is bounded by the existing selected canonical4KiB result profile;
 # the original8KiB hard limit and independent closure remain unchanged.
 need(INTENT.size<=160 and NORMAL.size<=80,'SOURCE_STRUCT_BOUND')
 total=CONTEXT_BYTES+CURSOR_COUNT*CURSOR_BYTES+43*FRAME_BYTES+21*160+20*80+FAILURE_LOGICAL_BYTES
 need(total<=CONTROL_BYTES,'WHOLE_21_CONTROL_BOUND')
 return {'format':'aeris-betasim25-whole-control-bound','version':1,'roles':21,'contextBytes':CONTEXT_BYTES,'cursorBytes':CURSOR_COUNT*CURSOR_BYTES,'maximumFrames':43,'frameBytes':FRAME_BYTES,'intentWireMaximum':160,'normalResultWireMaximum':80,'singleFailureCanonicalProfileBytes':FAILURE_LOGICAL_BYTES,'originalResultLogicalHardBytes':8192,'wholeControlMaximumBytes':total,'controlPhysicalBytes':CONTROL_BYTES,'rawArenaPhysicalBytes':RAW_BYTES,'independentTerminalPhysicalBytes':4096,'wholePhysicalMaximumBytes':RAW_BYTES+CONTROL_BYTES+4096,'ratioAssumption':False,'executionProofReuse':False}
