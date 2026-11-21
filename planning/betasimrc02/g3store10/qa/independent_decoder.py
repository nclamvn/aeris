"""Independent byte decoder for S2, never a runtime authority or writer."""
import hashlib,json,re,struct,zlib

NAMES=('adb-server-setup.json','admission.json','launch.json','health-audit.bin',
 'console.txt','query-output.raw','queries.jsonl','guest-sync-h4.json',
 'power-helper-launch.json','power-helper-close.json','phase-timing.json','closure.json')
APPEND=frozenset(('health-audit.bin','console.txt','query-output.raw','queries.jsonl'))

def require(value,reason):
 if not value:raise ValueError('INDEPENDENT_S2_'+reason)

def context(value):
 require(type(value)is dict and set(value)=={'profile','role','case','sourceSHA256','owner'},'CONTEXT_KEYS')
 require(value['profile']=='SIM_BETA_STORAGE_V1'and value['owner']=='guardian','PROFILE_OWNER')
 require(type(value['role'])is str and re.fullmatch('[a-z][a-z0-9-]{0,63}',value['role'])is not None,'ROLE')
 require(type(value['case'])is str and re.fullmatch('(m[0-9]{4}|[gr][0-9]{3})',value['case'])is not None,'CASE')
 require(type(value['sourceSHA256'])is str and re.fullmatch('[0-9a-f]{64}',value['sourceSHA256'])is not None,'SOURCE')
 return value

def decode(blob,expected):
 """Parse V2 fixed offsets independently of production Struct/decoder."""
 require(type(blob)is bytes and 0<len(blob)<=3145728,'PHYSICAL_BOUND')
 expected=context(expected);pos=0;number=0;seen_context=False;dictionary=b'';members={};total=0
 while pos<len(blob):
  require(len(blob)-pos>=16,'TORN_HEADER');header=blob[pos:pos+16];pos+=16
  require(header[:2]==b'S2','MAGIC_VERSION')
  member,bits=header[2:4];codec=bits&1;sealed=bool(bits&2);failed=bool(bits&4)
  sequence=int.from_bytes(header[4:8],'little');logical=int.from_bytes(header[8:10],'little')
  stored=int.from_bytes(header[10:12],'little');crc=int.from_bytes(header[12:16],'little')
  footer_bytes=32 if sealed else 0
  require(bits<8 and logical<=32768 and stored<=logical+footer_bytes and stored<=len(blob)-pos,'FRAME_BOUNDS')
  payload=blob[pos:pos+stored];pos+=stored
  require(zlib.crc32(header[:12]+b'\0'*4+payload)==crc,'HEADER_BODY_CRC')
  if codec:
   reader=zlib.decompressobj(wbits=-15,zdict=dictionary)if dictionary else zlib.decompressobj(wbits=-15)
   try:raw=reader.decompress(payload,logical+footer_bytes+1)
   except zlib.error as error:raise ValueError('INDEPENDENT_S2_DEFLATE')from error
   require(reader.eof and not reader.unused_data and not reader.unconsumed_tail,'EXACT_DEFLATE')
  else:raw=payload
  require(len(raw)==logical+footer_bytes,'LOGICAL_LENGTH');footer=raw[logical:];raw=raw[:logical]
  if not seen_context:
   require(member==sequence==0 and not sealed and not failed and logical<=4096,'FIRST_CONTEXT')
   def pairs(items):
    value={}
    for key,item in items:
     require(key not in value,'DUPLICATE_CONTEXT_KEY');value[key]=item
    return value
   value=context(json.loads(raw,object_pairs_hook=pairs))
   require(value==expected and json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()==raw,'CONTEXT_BINDING')
   seen_context=True;continue
  require(1<=member<=12 and sequence==number+1,'MEMBER_SEQUENCE')
  name=NAMES[member-1];prior=members.get(name,{'bytes':b'','sealed':False})
  require(not prior['sealed'],'SEALED_DUPLICATE')
  require(name in APPEND or len(prior['bytes'])+logical<=131072,'SINGLETON_TOTAL')
  total+=logical;require(total<=8388608,'LOGICAL_TOTAL')
  members[name]={'bytes':prior['bytes']+raw,'sealed':sealed,'failureOnly':prior.get('failureOnly',False)or failed}
  require(not sealed or hashlib.sha256(members[name]['bytes']).digest()==footer,'FULL_MEMBER_SHA_FOOTER')
  dictionary=(dictionary+raw)[-32768:];number=sequence
 require(seen_context and number>0,'NO_MEMBERS')
 return {'context':expected,'throughSequence':number,'members':members}

def verify(blob,reference,sealed=False):
 require(type(reference)is dict and set(reference)=={'format','version','context','member','throughSequence','physicalBytes','physicalSHA256','logicalBytes','logicalSHA256','memberSealed','failureOnly'},'REFERENCE_KEYS')
 require(reference['format']=='aeris-logical-member-prefix'and type(reference['version'])is int and reference['version']==2,'REFERENCE_VERSION')
 require(type(reference['physicalBytes'])is int and len(blob)==reference['physicalBytes']and hashlib.sha256(blob).hexdigest()==reference['physicalSHA256'],'PHYSICAL_JOIN')
 parsed=decode(blob,reference['context']);require(type(reference['throughSequence'])is int and reference['throughSequence']==parsed['throughSequence'],'SEQUENCE_JOIN')
 require(reference['member']in parsed['members'],'MEMBER_JOIN');member=parsed['members'][reference['member']]
 require(type(reference['logicalBytes'])is int and len(member['bytes'])==reference['logicalBytes']and hashlib.sha256(member['bytes']).hexdigest()==reference['logicalSHA256'],'LOGICAL_JOIN')
 require(type(reference['memberSealed'])is bool and type(reference['failureOnly'])is bool and reference['memberSealed']==member['sealed']and reference['failureOnly']==member['failureOnly']and(not sealed or member['sealed']and not member['failureOnly']),'SEAL_JOIN')
 require(not sealed or not any(item['failureOnly']for item in parsed['members'].values()),'PREFIX_CONTAINS_FAILURE')
 return member['bytes']
