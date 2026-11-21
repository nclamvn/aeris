"""STORE10 exact diagnostic byte members, without actor or authority semantics.

A dictionary is only original prior bytes. Every fresh proof is executed before
publication and is compared with its independently decoded original bytes.
"""
from pathlib import Path
import hashlib, json, os, re, stat, struct, zlib
from . import typed_diagnostic as TD
HEADER = struct.Struct('<4sBBBBQIII32sB3x')
MAGIC = b'AD10'
VERSION = 1
KINDS = {'context': 0, 'intent': 1, 'history': 2, 'result': 3}
DICT = 32768
MAX_LOGICAL = 131072
MAX_PACK = 224 * 1024
BASE_BOUND = 12288
HISTORY_DELTA = 128
ADMIN_BOUNDS = {'fresh-install': 2048}

def typed_strings():
    """Finite selected source/interpreter vocabulary, never observed payloads."""
    from . import lifecycle as L
    fixed=[str(L.EVIDENCE/'control.pack10'),str(L.TERMINAL)]
    fixed.extend(str(L.EVIDENCE/('root-'+s+'.raw10'))for s in('stdout','stderr'))
    fixed.extend(str(L.ROOT/'evidence/betarc01/reports'/('runtimecampaign22-fresh-install-'+suffix+'.json'))for suffix in('host01','authorization01'))
    return TD.selected_dictionary(fixed)

def need(ok, name):
    if not ok:
        raise ValueError('STORE10_DIAGNOSTIC_' + name)

def identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()
CLOCK_KEYS = ('startedHostNs', 'finishedHostNs', 'classifiedHostNs')

def history_clock_delta(raw, prior):
    """Only exact source-known clock leaves differ; never fresh PASS reuse."""
    try:
        old = json.loads(prior)
        new = json.loads(raw)
        if canonical(old) != prior or canonical(new) != raw:
            return None
        before = old['result']['runtime']['capture']
        after = new['result']['runtime']['capture']
        values = [after[key] for key in CLOCK_KEYS]
        if not all((type(x) is int and 0 <= x < 2 ** 64 for x in values)) or values != sorted(values):
            return None
        if not all((type(before[key]) is int and 0 <= before[key] < 2 ** 64 for key in CLOCK_KEYS)):
            return None
        for key, value in zip(CLOCK_KEYS, values):
            before[key] = value
        if canonical(old) != raw:
            return None
        return struct.pack('<QQQ', *values)
    except (KeyError, TypeError, ValueError, UnicodeError):
        return None

def _decode_clock_delta(body, prior):
    need(len(body) == 24 and bool(prior), 'CLOCK_DELTA_LENGTH_OR_BASE')
    try:
        old = json.loads(prior)
        need(canonical(old) == prior, 'CLOCK_BASE_CANONICAL')
        values = struct.unpack('<QQQ', body)
        need(list(values) == sorted(values), 'CLOCK_DELTA_ORDER')
        capture = old['result']['runtime']['capture']
        need(all((type(capture[key]) is int and 0 <= capture[key] < 2 ** 64 for key in CLOCK_KEYS)), 'CLOCK_BASE_SOURCE_SHAPE')
        for key, value in zip(CLOCK_KEYS, values):
            capture[key] = value
        return canonical(old)
    except (KeyError, TypeError, ValueError, UnicodeError) as error:
        raise ValueError('STORE10_DIAGNOSTIC_CLOCK_SOURCE_SHAPE') from error

def _frame(kind, sequence, raw, prior, *, role_index=255, failure=False):
    need(kind in KINDS and type(raw) is bytes and (len(raw) <= MAX_LOGICAL), 'SOURCE_MEMBER_BOUND')
    body=TD.encode_record(kind,raw,typed_strings())
    return HEADER.pack(MAGIC,VERSION,KINDS[kind],3,int(failure),sequence,len(raw),len(body),zlib.crc32(body),hashlib.sha256(raw).digest(),role_index)+body

def decode(raw, *, expected_context=None):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_PACK, 'PHYSICAL_BOUND')
    at = 0
    sequence = 0
    dictionaries = {}
    rows = []
    reverse = {v: k for k, v in KINDS.items()}
    while at < len(raw):
        start = at
        need(len(raw) - at >= 64, 'TORN_HEADER')
        need(raw[at + 61:at + 64] == b'\x00' * 3, 'RESERVED_BYTES')
        magic, version, member, codec, flags, n, size, encoded, crc, digest, role_index = HEADER.unpack_from(raw, at)
        at += 64
        need(magic == MAGIC and version == VERSION and (member in reverse) and codec==3 and (flags in (0, 1)), 'HEADER_SCHEMA')
        need(n == sequence and size <= MAX_LOGICAL and encoded<=4096 and (encoded <= len(raw) - at), 'SEQUENCE_OR_LENGTH')
        kind = reverse[member]
        need(kind in('context','intent','result'),'FUNDED_RUNTIME_MEMBER_ONLY')
        body = raw[at:at + encoded]
        at += encoded
        need(zlib.crc32(body) == crc, 'CRC')
        prior = dictionaries.get(kind, b'')
        if codec==3:
            logical=TD.decode(body,typed_strings());TD.validate_record(kind,json.loads(logical),typed_strings())
        elif codec == 2:
            need(kind == 'history', 'CLOCK_ONLY_HISTORY')
            logical = _decode_clock_delta(body, prior)
        elif codec:
            d = zlib.decompressobj(-15, zdict=prior) if prior else zlib.decompressobj(-15)
            try:
                logical = d.decompress(body, size + 1)
            except zlib.error as error:
                raise ValueError('STORE10_DIAGNOSTIC_DICTIONARY') from error
            need(d.eof and (not d.unconsumed_tail) and (not d.unused_data), 'EXACT_DEFLATE_EOF')
        else:
            logical = body
        need(len(logical) == size and hashlib.sha256(logical).digest() == digest, 'LOGICAL_SHA_LENGTH')
        if sequence == 0:
            need(kind == 'context' and role_index == 255 and (not flags) and (size <= 4096), 'FIRST_CONTEXT')
            context = json.loads(logical)
            need(canonical(context) == logical and set(context) == {'format', 'version', 'qualificationScope', 'candidateSHA256', 'profileSHA256', 'auditReceiptSHA256','roles'} and (context['format'] == 'aeris-runtime-campaign22-diagnostic-context') and context['qualificationScope']=='RUNTIME_CAMPAIGN22_FRESH1' and (type(context['version']) is int) and (context['version'] == 1), 'CONTEXT_SCHEMA')
            need(type(context['auditReceiptSHA256'])is str and re.fullmatch('[a-f0-9]{64}',context['auditReceiptSHA256'])is not None and type(context['candidateSHA256']) is str and re.fullmatch('[a-f0-9]{64}', context['candidateSHA256']) is not None and (type(context['profileSHA256']) is str) and (re.fullmatch('[a-f0-9]{64}', context['profileSHA256']) is not None) and (type(context['roles']) is list) and (context['roles'] == ['fresh-install']) and all((type(x) is str and re.fullmatch('[a-z][a-z0-9-]{0,63}', x) is not None for x in context['roles'])) and (len(set(context['roles'])) == 1), 'FINITE_CONTEXT')
            if expected_context is not None:
                need(context == expected_context, 'CONTEXT_IDENTITY')
        else:
            need(kind != 'context' and 0 <= role_index < len(context['roles']), 'MEMBER_ROLE_OR_CONTEXT')
        dictionaries[kind] = logical[-DICT:]
        rows.append({'kind': kind, 'raw': logical, 'failure': bool(flags), 'sequence': sequence, 'offset': start, 'encodedBytes': at - start, 'role': None if kind == 'context' else context['roles'][role_index]})
        sequence += 1
    return {'context': context, 'rows': rows, 'dictionaries': dictionaries, 'physicalBytes': len(raw), 'physicalSHA256': sha(raw)}

class Journal:

    def __init__(self, path, context, *, publish):
        self.path = Path(path)
        self.context = context
        self.publish = publish
        self.poisoned = False
        if self.path.exists():
            need(not any((q.is_symlink() for q in [self.path, *self.path.parents])) and self.path.is_file() and (self.path.stat().st_nlink == 1), 'ORIGINAL_NO_ALIAS')
            fd = os.open(self.path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
            with os.fdopen(fd, 'rb') as stream:
                before = os.fstat(stream.fileno())
                need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and (before.st_size <= MAX_PACK), 'ORIGINAL_READ_BOUND')
                self.original = stream.read(MAX_PACK + 1)
                need(identity(os.fstat(stream.fileno())) == identity(before) and len(self.original) == before.st_size, 'ORIGINAL_STABLE_PREFIX')
            self.state = decode(self.original, expected_context=context)
        else:
            self.original = b''
            self.state = {'rows': [], 'dictionaries': {}, 'physicalBytes': 0}

    def encoded_size(self, kind, raw, *, role, failure=False):
        need(kind in('intent','result'),'FUNDED_RUNTIME_MEMBER_ONLY')
        need(role in self.context['roles'], 'DECLARED_ROLE')
        return len(_frame(kind, max(1, len(self.state['rows'])), raw, self.state['dictionaries'].get(kind, b''), role_index=self.context['roles'].index(role), failure=failure))

    def append(self, kind, raw, *, role, failure=False, encoded_limit=None):
        need(kind in('intent','result'),'FUNDED_RUNTIME_MEMBER_ONLY')
        need(not self.poisoned, 'UNCERTAIN_NO_RETRY')
        need(role in self.context['roles'], 'DECLARED_ROLE')
        sequence = len(self.state['rows'])
        prefix = b''
        if not sequence:
            prefix = _frame('context', 0, canonical(self.context), b'')
            need(len(prefix) <= 512, 'SOURCE_CONTEXT512')
            sequence = 1
        frame = _frame(kind, sequence, raw, self.state['dictionaries'].get(kind, b''), role_index=self.context['roles'].index(role), failure=failure)
        need(encoded_limit is None or len(frame) <= encoded_limit, 'NORMAL_SOURCE_PROFILE_BOUND')
        if kind=='intent':
            need(sequence==1 and not self.original and not failure and len(frame)<=2048,'FRESH_SINGLE_INTENT2048')
        else:
            need(sequence==2 and len(raw)<=4096 and len(frame)<=4160,'FRESH_SINGLE_RESULT4K_PLUS_HEADER')
        combined = prefix + frame
        need(len(self.original)+len(combined)<=4096,'FRESH_TYPED_PACK_PHYSICAL4K')
        need(len(self.original) + len(combined) <= MAX_PACK, 'PHYSICAL_HARD_BOUND')
        proposed = self.original + combined
        checked = decode(proposed, expected_context=self.context)
        need(checked['rows'][-1]['raw'] == raw, 'INDEPENDENT_PREPUBLICATION_ROUNDTRIP')
        try:
            self.publish(self.path, combined, append=bool(self.original))
        except BaseException:
            self.poisoned = True
            raise
        self.original = proposed
        self.state = checked
        row = checked['rows'][-1]
        return {'format': 'aeris-runtimecampaign22-diagnostic-prefix', 'version': 1, 'path': str(self.path), 'physicalBytes': len(proposed), 'physicalSHA256': sha(proposed), 'sequence': row['sequence'], 'kind': kind, 'role': role, 'logicalBytes': len(raw), 'logicalSHA256': sha(raw), 'candidateSHA256': self.context['candidateSHA256'], 'profileSHA256': self.context['profileSHA256']}

def read_reference(ref, *, expected_path, expected_context):
    need(type(ref) is dict and set(ref) == {'format', 'version', 'path', 'physicalBytes', 'physicalSHA256', 'sequence', 'kind', 'role', 'logicalBytes', 'logicalSHA256', 'candidateSHA256', 'profileSHA256'} and (ref['format'] == 'aeris-runtimecampaign22-diagnostic-prefix') and (type(ref['version']) is int) and (ref['version'] == 1), 'REFERENCE_SCHEMA')
    need(type(ref['path']) is str and type(ref['kind']) is str and (ref['kind'] in KINDS) and (type(ref['role']) is str) and (ref['role'] in expected_context['roles']) and (type(ref['logicalBytes']) is int) and (0 <= ref['logicalBytes'] <= MAX_LOGICAL) and all((type(ref[k]) is str and re.fullmatch('[a-f0-9]{64}', ref[k]) is not None for k in ('physicalSHA256', 'logicalSHA256', 'candidateSHA256', 'profileSHA256'))), 'REFERENCE_TYPES')
    path = Path(ref['path'])
    need(path == Path(expected_path) and (not any((q.is_symlink() for q in [path, *path.parents]))), 'REFERENCE_FIXED_SCOPE')
    need(ref['candidateSHA256'] == expected_context['candidateSHA256'] and ref['profileSHA256'] == expected_context['profileSHA256'], 'REFERENCE_CONTEXT')
    need(type(ref['physicalBytes']) is int and 0 < ref['physicalBytes'] <= MAX_PACK, 'REFERENCE_PREFIX_BOUND')
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
    with os.fdopen(fd, 'rb') as stream:
        st = os.fstat(stream.fileno())
        need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and (st.st_size >= ref['physicalBytes']), 'REFERENCE_ORIGINAL')
        raw = stream.read(ref['physicalBytes'])
        need(identity(os.fstat(stream.fileno())) == identity(st), 'REFERENCE_STABLE')
    need(sha(raw) == ref['physicalSHA256'], 'REFERENCE_PREFIX_SHA')
    value = decode(raw, expected_context=expected_context)
    need(type(ref['sequence']) is int and 0 < ref['sequence'] < len(value['rows']), 'REFERENCE_SEQUENCE')
    row = value['rows'][ref['sequence']]
    need(row['kind'] == ref['kind'] and row['role'] == ref['role'] and (len(row['raw']) == ref['logicalBytes']) and (sha(row['raw']) == ref['logicalSHA256']), 'REFERENCE_LOGICAL_JOIN')
    return row['raw']

def _receipt_at_cut(allocated):
 from . import lifecycle as L
 from aeris_runtime import audit_receipt as R,receipt_codec
 from aeris_runtime.obligation_reader import read_original
 policy=R.boundary_contract();ref=policy.get('offlineReceiptRef')
 need(type(ref)is dict and set(ref)=={'path','bytes','sha256'}and type(ref['path'])is str and ref['path']=='evidence/betasim-g3-life/boundary14/offline-audit-receipt.json'and type(ref['bytes'])is int and 0<ref['bytes']<=4096 and type(ref['sha256'])is str and re.fullmatch('[a-f0-9]{64}',ref['sha256']),'RECEIPT_REUSED_FIXED_SOURCE_REF_NO_NEW_WRITER')
 fixed=L.ROOT/ref['path']
 need(L.physical(L.ENVELOPE_ROOT)==allocated,'RECEIPT_SAME_COLD_ALLOCATION_CUT')
 original=read_original(L.ROOT,ref['path'],maximum_logical=4096,maximum_physical=4096)
 need(original.physical>0 and len(original.raw)==ref['bytes']and original.sha256==ref['sha256'],'RECEIPT_ORIGINAL_SHA_AND_PHYSICAL')
 value=R.decode_receipt(original.raw);producer=policy.get('offlineProducerRef')
 need(type(producer)is dict and set(producer)=={'path','sha256'}and value.get('producerSHA256')==producer['sha256']and value.get('producerRole')=='OFFLINE_ONLY_NO_ACTORS','RECEIPT_CURRENT_PRODUCER_BINDING')
 need(value.get('decoderSHA256')==sha(Path(receipt_codec.__file__).read_bytes()),'RECEIPT_CURRENT_DECODER_BINDING')
 st=fixed.lstat();current=(st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_size,st.st_blocks,st.st_mtime_ns,st.st_ctime_ns)
 need(current==original.identity and any(q==fixed for q in L.ENVELOPE_ROOT.rglob('*'))and L.physical(L.ENVELOPE_ROOT)==allocated,'RECEIPT_IN_SAME_SCAN_STABLE_MEMBERSHIP')
 return {'futureBytes':0,'materializedBytes':original.physical,'publication':'REUSED_PUBLISHED_ORIGINAL_AS_OF_NOT_AUTHORITY','sameOriginalOnly':True,'sha256':original.sha256,'oldEvidenceCreditBytes':0}

def _intent_original(intent,role,context):
 """Read-only original H13 publication joins; never grants execution authority."""
 from . import administrative as A,lifecycle as L
 from .entry_delta import controller_source
 from aeris_runtime.integrated_release import roles,PACKAGE_ROOT
 from aeris_runtime.obligation_reader import read_original
 need(type(intent)is dict and set(intent)=={'kind','version','role','candidate','argvSHA256','argvSourceRef','authorizationRef','adminSourceSHA256','maximumSeconds','captureBoundBytes','phaseEligibility','rawStart','startedHostNs'},'NORMAL_ORIGINAL_INTENT_SCHEMA')
 need(intent['kind']=='intent'and type(intent['version'])is int and intent['version']==1 and intent['role']==role and intent['candidate']==context['candidateSHA256']and intent['adminSourceSHA256']==sha(controller_source().read_bytes()),'NORMAL_INTENT_CONTEXT_SOURCE')
 need(type(intent['startedHostNs'])is int and 0<intent['startedHostNs']<2**64 and type(intent['captureBoundBytes'])is int and intent['captureBoundBytes']==131072,'NORMAL_INTENT_SOURCE_BOUNDS')
 originals=[]
 for kind,key,bound in(('host','argvSourceRef',8192),('authorization','authorizationRef',4096)):
  ref=intent[key];path=L.ROOT/'evidence/betarc01/reports'/('runtimecampaign22-'+role+'-'+kind+'01.json')
  need(type(ref)is dict and set(ref)=={'path','bytes','sha256'}and ref['path']==str(path)and type(ref['bytes'])is int and 0<ref['bytes']<=bound,'NORMAL_FIXED_AUTHORITY_REF')
  original=read_original(L.ROOT,str(path.relative_to(L.ROOT)),maximum_logical=bound,maximum_physical=bound)
  need(len(original.raw)==ref['bytes']and original.sha256==ref['sha256'],'NORMAL_ORIGINAL_AUTHORITY_SHA');originals.append(original)
 host,auth=map(lambda o:json.loads(o.raw),originals);expected={'format':'aeris-h13-root-role-execution-authorization','version':1,'status':'ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE','candidateSHA256':context['candidateSHA256'],'role':role,'slot':roles()[role]['slot'],'rolePlanSHA256':sha((PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()),'userResumedActualExecution':True,'automaticRetry':False,'authorityRestorable':False}
 need(set(auth)==set(expected)|{'hostQualificationRef'}and all(type(auth.get(k))is type(v)and auth[k]==v for k,v in expected.items())and auth['hostQualificationRef']==intent['argvSourceRef'],'NORMAL_EXACT_ORIGINAL_H13_SCHEMA')
 need(host.get('format')=='aeris-runtimecampaign22-root-host-qualification'and host.get('role')==role and host.get('candidateSHA256')==context['candidateSHA256']and host.get('slot')==roles()[role]['slot']and host.get('adminSourceSHA256')==intent['adminSourceSHA256'],'NORMAL_ORIGINAL_HOST_SOURCE')
 need(host.get('selectedModuleOriginVerified')is True and host.get('status')=='SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED'and host.get('automaticRetry')is False and host.get('authorityRestorable')is False and host.get('flightAcceptance')is False and all(host.get('admission',{}).get(k)is True for k in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')),'NORMAL_ORIGINAL_HOST_SOURCE_GATES')
 argv=A.original_dispatch_argv(intent);need(sha(canonical(argv))==intent['argvSHA256'],'NORMAL_ORIGINAL_DISPATCH_ARGV')
 for original in originals:
  repeated=read_original(L.ROOT,str(Path(original.path).relative_to(L.ROOT)),maximum_logical=8192,maximum_physical=8192)
  need(repeated==original,'NORMAL_AUTHORITY_CHANGED_DURING_CUT')

def administrative_cut(*,allocated):
 """ONE cold diagnostic cut used by whole admission and prefix admission.
 All four finite obligations keep the original hard guards. Source-owned
 publication replaces only the SAME hold, including a durable pending intent.
 Ambiguous output/failure/final blocks actors but never refunds failed owners.
 """
 from contextlib import nullcontext
 from . import lifecycle as L,administrative as A
 from aeris_runtime.obligation_reader import read_original
 need(type(allocated)is int and 0<=allocated<=L.LIMIT,'DIAGNOSTIC_TYPED_CURRENT')
 need(A.PACK==L.EVIDENCE/'control.pack10'and A.RAW=={k:L.EVIDENCE/('root-'+k+'.raw10')for k in('stdout','stderr')},'DIAGNOSTIC_FIXED_MEMBER_NAMESPACE')
 with L.envelope_locked():
  need(L.physical(L.ENVELOPE_ROOT)==allocated,'DIAGNOSTIC_SAME_COLD_ALLOCATION_CUT');need(not L._POISONED,'DIAGNOSTIC_POISONED_NO_RETRY')
  receipt=_receipt_at_cut(allocated);originals={};blockers=[];phase='UNPUBLISHED';normal=0;failed=0;final=0
  def original(path,maximum):
   if not path.exists():need(not path.is_symlink(),'DIAGNOSTIC_DANGLING_ALIAS');return None
   row=read_original(L.ROOT,str(path.relative_to(L.ROOT)),maximum_logical=maximum,maximum_physical=maximum);originals[str(path)]=row;return row
  pack=original(A.PACK,MAX_PACK);streams={k:original(p,196608)for k,p in A.RAW.items()};final_row=original(L.TERMINAL,8192);audit_failure=original(L.EVIDENCE/'offline-audit-failure.json',4096)
  if pack is None:
   need(not any(streams.values())or audit_failure is not None,'RAW_WITHOUT_SOURCE_RESERVATION_STOP')
   if audit_failure:
    body=json.loads(audit_failure.raw);need(body.get('format')=='aeris-offline-audit-failure'and body.get('actorsAuthorized')is False and body.get('status')=='FAILED_STOP_NO_RUNTIME_ELIGIBILITY','AUDIT_FAILURE_ORIGINAL_SCHEMA')
    seen=0
    for key,row in streams.items():
     ref=body['rootObservedOriginals'][key];raw=b''if row is None else row.raw
     need(ref['path']==str(A.RAW[key].relative_to(L.ROOT))and type(ref['bytes'])is int and ref['bytes']==len(raw)and ref['sha256']==sha(raw),'AUDIT_FAILURE_ORIGINAL_STREAM')
     seen+=len(raw)
    need(seen==body['rootObservedBytes']and seen<=131072,'AUDIT_FAILURE_CAPTURE_BOUND');failed=audit_failure.physical+sum(r.physical for r in streams.values()if r);blockers.append('OFFLINE_AUDIT_FAILED_STOP');phase='FAILED'
  else:
   need(audit_failure is None and receipt['publication']!='UNPUBLISHED','ACTOR_PACK_REQUIRES_BOUND_RECEIPT')
   context=A.context();need(re.fullmatch('[a-f0-9]{64}',context['candidateSHA256'])is not None and context['candidateSHA256']!='0'*64,'NORMAL_SELECTED_CANDIDATE_CONTEXT')
   journal=decode(pack.raw,expected_context=context);active=None;completed=[];ends={'stdout':0,'stderr':0};normal_prefix=0;failed_result=None;active_encoded=0
   for row in journal['rows']:
    if row['kind']=='context':normal_prefix=row['offset']+row['encodedBytes'];continue
    role=row['role'];value=json.loads(row['raw']);need(canonical(value)==row['raw'],'NORMAL_CANONICAL_ORIGINAL_RECORD')
    if row['kind']=='intent':
     need(active is None and len(completed)<len(context['roles'])and role==context['roles'][len(completed)]and not row['failure'],'NORMAL_SINGLE_NEXT_INTENT');_intent_original(value,role,context);active=role;active_encoded=row['encodedBytes']
     need(value['rawStart']==ends,'NORMAL_INTENT_EXACT_RAW_PREFIX');normal_prefix=row['offset']+row['encodedBytes']
    elif row['kind']=='result':
     need(active==role and value.get('role')==role and value.get('candidate')==context['candidateSHA256'],'NORMAL_RESULT_CONTEXT')
     if row['failure']or value.get('status')!='ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE':
      need(row is journal['rows'][-1]and A.failure_result_bytes(value)==row['raw'],'ONE_TYPED_FAILURE_RESULT');failed_result=value;blockers.append('RUNTIME_FAILED_STOP');phase='FAILED';break
     need(type(value.get('rootExit'))is int and value.get('rootExit')==0 and value.get('runtimeFailureObserved')is False and value.get('wrapperFailure')is None and value.get('originalCaptureComplete')is True,'NORMAL_COMPLETE_ORIGINAL_RESULT')
     need(active_encoded+row['encodedBytes']+sum(v['bytes']for v in value['raw'].values())<=ADMIN_BOUNDS[role],'NORMAL_ROLE_TOTAL_ORIGINAL_PROFILE')
     for key in ends:
      ref=value['raw'][key];raw=b''if streams[key]is None else streams[key].raw
      need(set(ref)=={'path','offset','bytes','sha256'}and ref['path']==str(A.RAW[key])and type(ref['offset'])is int and ref['offset']==ends[key]and type(ref['bytes'])is int and 0<=ref['bytes']<=4096 and(key!='stderr'or ref['bytes']==0),'NORMAL_RESULT_SOURCE_RANGE')
      body=raw[ends[key]:ends[key]+ref['bytes']];need(len(body)==ref['bytes']and sha(body)==ref['sha256'],'NORMAL_RESULT_EXACT_DURABLE_RAW');ends[key]+=ref['bytes']
     completed.append(role);active=None;normal_prefix=row['offset']+row['encodedBytes'];phase='NORMAL_COMPLETED_PREFIX'
    else:raise ValueError('OFFLINE_EXECUTION_FRAME_IN_RUNTIME_STOP')
   if len(journal['rows'])==1:blockers.append('CONTEXT_WITHOUT_DURABLE_INTENT_STOP');phase='CONTEXT_ONLY'
   normal=min(pack.physical,((normal_prefix+4095)//4096)*4096)
   for key,row in streams.items():
    size=0 if row is None else len(row.raw);need(size>=ends[key],'NORMAL_DURABLE_PREFIX_MISSING')
    normal+=0 if row is None else min(row.physical,((ends[key]+4095)//4096)*4096)
   tail={k:(0 if r is None else len(r.raw))-ends[k]for k,r in streams.items()}
   if failed_result is not None:
    need(sum(tail.values())<=131072,'FAILURE_RESERVED_RAW128K')
    for key in tail:
     ref=failed_result['raw'][key];body=b''if streams[key]is None else streams[key].raw[ends[key]:]
     need(ref=={'path':str(A.RAW[key]),'offset':ends[key],'bytes':len(body),'sha256':sha(body)},'FAILURE_EXACT_SOURCE_PREFIX')
   elif any(tail.values()):
    need(active is not None and sum(tail.values())<=131072,'PENDING_RAW_EXACT_SOURCE_RESERVATION');blockers.append('PENDING_OUTPUT_UNCONFIRMED_STOP');phase='ACTIVE_OUTPUT_UNCONFIRMED'
   elif active is not None:phase='PENDING_INTENT_MATERIALIZED_NOT_AUTHORITY'
   failed=pack.physical+sum(r.physical for r in streams.values()if r)-normal
   need(0<=normal<=8*1024 and 0<=failed<=140*1024,'SAME_SOURCE_PHYSICAL_PROFILE_BOUNDS')
  if final_row:
   logical=TD.decode(final_row.raw,typed_strings());value=json.loads(logical);TD.validate_record('terminal',value,typed_strings());need(canonical(value)==logical and value.get('candidateSHA256')==os.environ.get('AERIS_CANDIDATE_SHA256')and value.get('flightAcceptance',False)is False,'SOLE_SOURCE_FINAL_CONTEXT');final=final_row.physical;blockers.append('FINAL_PUBLICATION_STOP');phase='FINAL'
  for path,row in originals.items():
   repeated=read_original(L.ROOT,str(Path(path).relative_to(L.ROOT)),maximum_logical=MAX_PACK,maximum_physical=MAX_PACK);need(repeated==row and any(q==Path(path)for q in L.ENVELOPE_ROOT.rglob('*')),'DIAGNOSTIC_ORIGINAL_SAME_CUT_MEMBERSHIP')
  need(L.physical(L.ENVELOPE_ROOT)==allocated,'DIAGNOSTIC_CUT_DRIFT')
  complete=pack is not None and len(completed)==1 and active is None and failed_result is None
  if complete:
   if phase!='FINAL':phase='COHORT_COMPLETE_STOP'
   blockers.append('FUNDED_FRESH_ROLE_COMPLETE_NO_MORE_ACTORS')
  normal_future=0
  # First-role normal and failed dispositions share the same actual prefix.
  # The original140K failure envelope includes context+intent+both raw files.
  failure_future=0 if complete else max(0,136*1024-normal-failed)
  future=receipt['futureBytes']+failure_future+4096-final
  return {'format':'aeris-runtimecampaign22-diagnostic-publication-cut','version':1,'phase':phase,'receipt':receipt,'normalMaterializedBytes':normal,'failureMaterializedBytes':failed,'finalMaterializedBytes':final,'normalFutureBytes':normal_future,'failureFutureBytes':failure_future,'cohortComplete':complete,'actualBytes':allocated,'futureBytes':future,'projectedBytes':allocated+future,'capacityAdmitted':allocated+future<=L.LIMIT,'blockers':blockers,'admitted':not blockers and allocated+future<=L.LIMIT,'actorsAuthorized':False,'oldEvidenceCreditBytes':0,'failedOwnerRefundBytes':0,'sameLockedAllocationCut':True}

def offline_receipt_future(*,allocated):
 return administrative_cut(allocated=allocated)['receipt']

def full_campaign_budget(*,allocated,cap,source_eligibility=None):
 need(type(allocated)is int and type(cap)is int and 0<=allocated<=cap and cap==1164*1024,'EXACT_ENVELOPE')
 eligible=type(source_eligibility)is dict and source_eligibility.get('format')=='aeris-runtimecampaign22-preactor-source-eligibility'and source_eligibility.get('supported')is True and source_eligibility.get('fixedAdministrativeAllocationProfile140KiB')is True and source_eligibility.get('typedDiagnostic4KiBProfile')is True and source_eligibility.get('offlineAuditExecutedByRuntime')is False
 combined=sum(ADMIN_BOUNDS.values())+512;need(combined==2560,'NORMAL_FRESH_PLUS_CONTEXT_SOURCE_BOUND')
 normal=((combined+4095)//4096+1)*4096;need(normal==8*1024,'NORMAL_TWOFILE_INTEGER_CEIL_BOUND')
 cut=None;blockers=[]
 if eligible:
  try:cut=administrative_cut(allocated=allocated);future=cut['futureBytes'];blockers=cut['blockers']
  except (ValueError,OSError,KeyError,TypeError)as error:future=148*1024;blockers=['UNCERTAIN_ORIGINAL_FULL_HOLD_STOP:'+type(error).__name__]
 else:future=172*1024;blockers=['UNKNOWN_SOURCE_ADDITIVE_PROFILE_STOP']
 return {'format':'aeris-runtimecampaign22-admin-whole-profile','version':1,'sourceBoundPhaseEligible':eligible,'phaseEligibility':source_eligibility,'diagnosticPublicationCut':cut,'blockers':blockers,'offlineReceiptBytes':4096,'normalRuntimeBytes':normal,'normalCombinedLogicalAndEncodedBytes':combined,'oneFailureAdminHardBytes':160*1024,'sourceFailureProfileBytes':136*1024,'controlPhysicalProfileBytes':4096,'terminalPhysicalProfileBytes':4096,'rawCaptureHardBytes':131072,'finalBytes':8192,'futurePhysicalBoundBytes':future,'currentAllocatedBytes':allocated,'hardEnvelopeBytes':cap,'projectedBytes':allocated+future,'admitted':not blockers and allocated+future<=cap,'stopAtFirstFailure':True,'ratioAssumption':False,'actorsAuthorized':False}
