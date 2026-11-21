"""Exact logical evidence members in bounded, same-owner append records.

The codec grants no filesystem or quota authority. The caller must fund the
returned encoded bytes before durable publication. References name a physical
prefix and an explicit logical member, never a nonexistent original file.
"""
import hashlib,json,re,struct,zlib
from pathlib import Path

MAGIC=b'S2';VERSION=2
HEADER=struct.Struct('<2sBBIHHI')
DICT_BYTES=32768;MAX_RECORD=32768;MAX_MEMBER_RECORD=131072;MAX_PHYSICAL=3*2**20
MAX_LOGICAL=8*2**20
MEMBERS={
 'adb-server-setup.json':1,'admission.json':2,'launch.json':3,
 'health-audit.bin':4,'console.txt':5,'query-output.raw':6,
 'queries.jsonl':7,'guest-sync-h4.json':8,'power-helper-launch.json':9,
 'power-helper-close.json':10,'phase-timing.json':11,'closure.json':12}
APPEND_MEMBERS={'health-audit.bin','console.txt','query-output.raw','queries.jsonl'}
PROFILE='SIM_BETA_STORAGE_V1'

def _sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def _need(ok,code):
 if not ok:raise ValueError('MEMBER_PACK_'+code)
def _context(value):
 _need(type(value)is dict and set(value)=={'profile','role','case','sourceSHA256','owner'},'CONTEXT_SCHEMA')
 _need(value['profile']==PROFILE and value['owner']=='guardian','CONTEXT_PROFILE_OWNER')
 _need(type(value['role'])is str and re.fullmatch('[a-z][a-z0-9-]{0,63}',value['role'])is not None,'CONTEXT_ROLE')
 _need(type(value['case'])is str and re.fullmatch('(m[0-9]{4}|[gr][0-9]{3})',value['case'])is not None,'CONTEXT_CASE')
 _need(type(value['sourceSHA256'])is str and re.fullmatch('[a-f0-9]{64}',value['sourceSHA256'])is not None,'CONTEXT_SOURCE')
 return dict(value)

def _frame(member,sequence,raw,prior,*,final=False,failure_only=False,member_sha=None):
 _need(type(raw)is bytes and len(raw)<=MAX_RECORD,'RECORD_LOGICAL_BOUND')
 _need(type(sequence)is int and 0<=sequence<2**32,'RECORD_SEQUENCE_BOUND')
 _need(not final or type(member_sha)is bytes and len(member_sha)==32,'MEMBER_FOOTER_SHA_REQUIRED')
 payload=raw+(member_sha if final else b'')
 c=zlib.compressobj(6,zlib.DEFLATED,-15,zdict=prior)if prior else zlib.compressobj(6,zlib.DEFLATED,-15)
 compressed=c.compress(payload)+c.flush()
 codec=1 if len(compressed)<len(payload)else 0;body=compressed if codec else payload
 bits=codec|2*int(final)|4*int(failure_only)
 fields=(MAGIC,member,bits,sequence,len(raw),len(body))
 header=HEADER.pack(*fields,0);header=HEADER.pack(*fields,zlib.crc32(header+body))
 _need(len(header)==16 and len(header+body)<=len(raw)+48,'RAW_FALLBACK_BOUND')
 return header+body

class Encoder:
 """Pure sequential preparation. Commit only after the exact bytes are fsynced."""
 def __init__(self,context):
  self.context=_context(context);self.sequence=0;self.dictionary=b'';self.physical=bytearray();self.members={};self.pending=None;self._preview=None
 def prepare(self,name,raw,*,final=False,failure_only=False):
  _need(self.pending is None,'ONE_PENDING_PUBLICATION')
  _need(name in MEMBERS and type(final)is bool and type(failure_only)is bool,'FINITE_MEMBER')
  _need(type(raw)is bytes and len(raw)<=MAX_MEMBER_RECORD,'RECORD_LOGICAL_BOUND')
  old=self.members.get(name,{'raw':b'','sealed':False})
  _need(not old['sealed'],'MEMBER_ALREADY_SEALED')
  _need(name in APPEND_MEMBERS or not old['raw'],'SINGLETON_NO_DUPLICATE')
  if name not in APPEND_MEMBERS:_need(final,'SINGLETON_MUST_SEAL')
  prefix=b''
  if not self.physical:
   prefix=_frame(0,0,canonical(self.context),b'')
  seq=self.sequence;parts=[raw[i:i+MAX_RECORD]for i in range(0,len(raw),MAX_RECORD)]or[b''];frames=[];prior=self.dictionary
  for i,part in enumerate(parts):
   seq+=1;last=final and i==len(parts)-1
   frames.append(_frame(MEMBERS[name],seq,part,prior,final=last,failure_only=failure_only,member_sha=hashlib.sha256(old['raw']+raw).digest()if last else None));prior=(prior+part)[-DICT_BYTES:]
  encoded=prefix+b''.join(frames)
  _need(len(self.physical)+len(encoded)<=MAX_PHYSICAL,'PHYSICAL_HARD_BOUND')
  _need(sum(len(x['raw'])for x in self.members.values())+len(raw)<=MAX_LOGICAL,'ALL_LOGICAL_BOUND')
  token=object();self.pending=(token,name,raw,final,seq,encoded,failure_only);self._preview=None
  return token,encoded
 def preview_reference(self,token):
  """Pure proposed bytes, not durable publication or acquisition authority."""
  _need(type(token)is object and self.pending is not None and self.pending[0]is token,'EXACT_PENDING_PREVIEW_TOKEN')
  if self._preview is None:
   _,name,raw,final,seq,encoded,failure_only=self.pending
   old=self.members.get(name,{'raw':b'','sealed':False})
   logical=old['raw']+raw
   self._preview={'format':'aeris-logical-member-prefix','version':2,'context':dict(self.context),
    'member':name,'throughSequence':seq,'physicalBytes':len(self.physical)+len(encoded),
    'physicalSHA256':_sha(bytes(self.physical)+encoded),'logicalBytes':len(logical),
    'logicalSHA256':_sha(logical),'memberSealed':final,'failureOnly':old.get('failureOnly',False)or failure_only}
  return json.loads(json.dumps(self._preview))
 def commit(self,token):
  _need(type(token)is object and self.pending is not None and self.pending[0]is token,'EXACT_PENDING_TOKEN')
  reference=self.preview_reference(token)
  _,name,raw,final,seq,encoded,failure_only=self.pending
  old=self.members.get(name,{'raw':b'','sealed':False})
  self.physical.extend(encoded);self.dictionary=(self.dictionary+raw)[-DICT_BYTES:]
  self.members[name]={'raw':old['raw']+raw,'sealed':final,'failureOnly':old.get('failureOnly',False)or failure_only};self.sequence=seq;self.pending=None;self._preview=None
  return reference
 def abandon_uncertain(self,token):
  _need(self.pending is not None and self.pending[0]is token,'EXACT_UNCERTAIN_TOKEN')
  # An uncertain publication cannot be reused, repaired or silently retried.
  self.pending=('UNCERTAIN',*self.pending[1:]);self._preview=None
 def reference(self,name):
  _need(self.pending is None and name in self.members,'COMMITTED_MEMBER_REQUIRED')
  member=self.members[name]
  return {'format':'aeris-logical-member-prefix','version':2,'context':self.context,
   'member':name,'throughSequence':self.sequence,'physicalBytes':len(self.physical),
   'physicalSHA256':_sha(self.physical),'logicalBytes':len(member['raw']),
   'logicalSHA256':_sha(member['raw']),'memberSealed':member['sealed'],'failureOnly':member.get('failureOnly',False)}

def decode(raw,*,expected_context=None):
 """Bounded independent replay; no Encoder state or serialized PASS is used."""
 _need(type(raw)is bytes and 0<len(raw)<=MAX_PHYSICAL,'PHYSICAL_READ_BOUND')
 at=0;seq=0;context=None;prior=b'';members={};logical=0
 reverse={v:k for k,v in MEMBERS.items()}
 while at<len(raw):
  _need(len(raw)-at>=HEADER.size,'TORN_HEADER')
  header_offset=at
  magic,member,bits,n,size,encoded_size,crc=HEADER.unpack_from(raw,at);at+=HEADER.size
  codec=bits&1;flags=bits>>1
  _need(magic==MAGIC and bits<8,'HEADER_SCHEMA')
  _need(size<=MAX_RECORD and encoded_size<=size+(32 if flags&1 else 0)and encoded_size<=len(raw)-at,'LENGTH_BOUND')
  body=raw[at:at+encoded_size];at+=encoded_size
  crc_header=raw[header_offset:header_offset+12]+b'\0'*4
  _need(zlib.crc32(crc_header+body)==crc,'ENCODED_CRC')
  if codec:
   d=zlib.decompressobj(-15,zdict=prior)if prior else zlib.decompressobj(-15)
   try:part=d.decompress(body,size+(33 if flags&1 else 1))
   except zlib.error as error:raise ValueError('MEMBER_PACK_DICTIONARY_OR_DEFLATE')from error
   _need(d.eof and not d.unused_data and not d.unconsumed_tail,'DEFLATE_EXACT_EOF')
  else:part=body
  _need(len(part)==size+(32 if flags&1 else 0),'LOGICAL_LENGTH')
  footer=part[-32:]if flags&1 else None;part=part[:size]
  if context is None:
   _need(member==0 and n==0 and flags==0 and len(part)<=4096,'INITIAL_CONTEXT')
   try:context=_context(json.loads(part))
   except (UnicodeError,json.JSONDecodeError)as error:raise ValueError('MEMBER_PACK_CONTEXT_JSON')from error
   _need(canonical(context)==part,'CONTEXT_CANONICAL')
   if expected_context is not None:_need(context==_context(expected_context),'EXPECTED_CONTEXT')
   continue
  _need(member in reverse and n==seq+1,'MEMBER_SEQUENCE')
  name=reverse[member];previous=members.get(name,{'raw':b'','sealed':False})
  _need(not previous['sealed'],'DUPLICATE_SEALED_MEMBER')
  _need(name in APPEND_MEMBERS or len(previous['raw'])+size<=MAX_MEMBER_RECORD,'SINGLETON_FORM')
  logical+=size;_need(logical<=MAX_LOGICAL,'ALL_LOGICAL_BOUND')
  members[name]={'raw':previous['raw']+part,'sealed':bool(flags&1),'failureOnly':previous.get('failureOnly',False)or bool(flags&2)}
  if footer is not None:_need(hashlib.sha256(members[name]['raw']).digest()==footer,'MEMBER_FOOTER_SHA')
  prior=(prior+part)[-DICT_BYTES:];seq=n
 _need(context is not None and seq>0,'NONEMPTY_MEMBERS')
 return {'context':context,'throughSequence':seq,'members':members}

def verify_reference(raw,reference,*,require_sealed=False):
 keys={'format','version','context','member','throughSequence','physicalBytes','physicalSHA256','logicalBytes','logicalSHA256','memberSealed','failureOnly'}
 _need(type(reference)is dict and set(reference)==keys and reference['format']=='aeris-logical-member-prefix'and type(reference['version'])is int and reference['version']==2,'REFERENCE_SCHEMA')
 _need(type(require_sealed)is bool and type(reference['memberSealed'])is bool and type(reference['failureOnly'])is bool,'REFERENCE_BOOL')
 _need(type(reference['throughSequence'])is int and 0<reference['throughSequence']<2**63 and type(reference['logicalBytes'])is int and 0<=reference['logicalBytes']<=MAX_LOGICAL,'REFERENCE_TYPED_LENGTH_SEQUENCE')
 _need(type(reference['physicalBytes'])is int and reference['physicalBytes']==len(raw)and reference['physicalSHA256']==_sha(raw),'PHYSICAL_PREFIX_SHA')
 value=decode(raw,expected_context=reference['context'])
 _need(reference['throughSequence']==value['throughSequence']and reference['member']in value['members'],'REFERENCE_SEQUENCE_MEMBER')
 member=value['members'][reference['member']]
 _need(reference['logicalBytes']==len(member['raw'])and reference['logicalSHA256']==_sha(member['raw'])and reference['memberSealed']==member['sealed']and reference['failureOnly']==member['failureOnly'],'REFERENCE_LOGICAL_JOIN')
 _need(not require_sealed or member['sealed']and not member['failureOnly'],'NORMAL_MEMBER_NOT_SEALED')
 _need(not require_sealed or not any(m['failureOnly']for m in value['members'].values()),'NORMAL_PREFIX_CONTAINS_FAILURE_PUBLICATION')
 return member['raw']

def physical_prefix(path,reference):
 path=Path(path)
 _need(path.is_absolute()and path.name=='normal-evidence.pack'and path.resolve()==path and not any(p.is_symlink()for p in(path,*path.parents)),'EXACT_PHYSICAL_PATH')
 import os,stat
 fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
 try:
  st=os.fstat(fd);n=reference.get('physicalBytes')if type(reference)is dict else None
  _need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and type(n)is int and 0<n<=min(st.st_size,MAX_PHYSICAL),'REGULAR_PREFIX_BOUND')
  with os.fdopen(fd,'rb',closefd=False)as stream:raw=stream.read(n)
 finally:os.close(fd)
 verify_reference(raw,reference);return raw

def read_reference(path,reference,*,require_sealed=False):
 return verify_reference(physical_prefix(path,reference),reference,require_sealed=require_sealed)

def read_sibling(path,reference,name):
 """A sealed sibling from the same independently checked committed prefix."""
 _need(name in MEMBERS,'SIBLING_FINITE_MEMBER')
 value=decode(physical_prefix(path,reference),expected_context=reference['context'])
 _need(name in value['members']and value['members'][name]['sealed'],'SIBLING_SEALED_MEMBER')
 return value['members'][name]['raw']

def selected_logical_path(path):
 """Source/layout discrimination, never missing-file format selection."""
 path=Path(path).absolute()
 if path.parent.name!='guardian'or path.name not in MEMBERS:return False
 from .integrated_release import config,roles
 from .paths import repository
 v=config();root=path.parent.parent
 selected={r['slot']for r in roles(v).values()}
 if root.parent==repository()/'evidence/betarc01'and root.name in selected:
  _need(v.get('storageProfile')==PROFILE,'SELECTED_SOURCE_LAYOUT')
  return True
 return False

def read_member(path,name,*,expected_context,require_sealed=True,allow_failure=False):
 """Read a sibling member using an already explicit physical/source locator."""
 path=Path(path).absolute();_need(name in MEMBERS,'READ_FINITE_MEMBER')
 _need(path.name=='normal-evidence.pack'and path.resolve()==path and not any(p.is_symlink()for p in(path,*path.parents)),'READ_PHYSICAL_PATH')
 import os,stat
 fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
 try:
  st=os.fstat(fd);_need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and 0<st.st_size<=MAX_PHYSICAL,'READ_REGULAR_BOUND')
  with os.fdopen(fd,'rb',closefd=False)as stream:raw=stream.read(MAX_PHYSICAL+1)
 finally:os.close(fd)
 value=decode(raw,expected_context=expected_context);_need(name in value['members'],'READ_MEMBER_REQUIRED');member=value['members'][name]
 _need(type(allow_failure)is bool,'READ_FAILURE_MODE_BOOL')
 _need(not require_sealed or member['sealed'],'READ_MEMBER_SEAL')
 _need(allow_failure or not any(x['failureOnly']for x in value['members'].values()),'READ_NORMAL_MEMBER_SEAL')
 return member['raw']

def logical_original(path,maximum=131072,*,require_sealed=True):
 """Explicit source-selected member read; legacy bytes remain legacy bytes.

 New selected cases require the pack even if a forged raw logical path exists.
 Old retained cases are read as raw only because their source-selected slot is
 different, never because a pack or original path happens to be missing.
 """
 path=Path(path).absolute()
 _need(type(maximum)is int and 0<=maximum<=MAX_LOGICAL,'ORIGINAL_MAXIMUM')
 if selected_logical_path(path):
  from .storage_profile import selected_profile
  profile=selected_profile(path.parent.parent);pack=path.parent/'normal-evidence.pack'
  _need(not path.exists(),'NO_FAKE_ORIGINAL_PATH')
  _need(pack.is_file()and not any(p.is_symlink()for p in(pack,*pack.parents)),'PACK_ORIGINAL_REQUIRED')
  _need(pack.stat().st_size<=profile['normalAllocatedBytes'],'PACK_PROFILE_PHYSICAL_LENGTH_BOUND')
  from .metadata_budget import MetadataBudget
  expected={'profile':PROFILE,'role':profile['role'],'case':profile['case'],'sourceSHA256':MetadataBudget.source_identity(None),'owner':'guardian'}
  raw=read_member(pack,path.name,expected_context=expected,require_sealed=require_sealed)
  _need(len(raw)<=maximum,'ORIGINAL_LOGICAL_BOUND');return raw
 _need(path.is_file()and not any(p.is_symlink()for p in(path,*path.parents))and path.stat().st_size<=maximum,'LEGACY_ORIGINAL_REGULAR_BOUND')
 raw=path.read_bytes();_need(len(raw)<=maximum,'LEGACY_ORIGINAL_READ_BOUND');return raw
