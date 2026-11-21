"""Independent AD10 decoder, no runtime/admin authority and no file writes."""
import hashlib,json,re,zlib
KINDS=('context','intent','history','result')
def need(value,reason):
 if not value:raise ValueError('INDEPENDENT_AD10_'+reason)
def decode(blob,expected):
 need(type(blob)is bytes and 0<len(blob)<=224*1024,'PHYSICAL_BOUND')
 pos=0;rows=[];dictionaries={};context=None
 while pos<len(blob):
  start=pos;need(len(blob)-pos>=64,'TORN_HEADER');h=blob[pos:pos+64];pos+=64
  magic,version,member,codec,flag=h[:4],h[4],h[5],h[6],h[7]
  n=int.from_bytes(h[8:16],'little');size=int.from_bytes(h[16:20],'little');stored=int.from_bytes(h[20:24],'little');crc=int.from_bytes(h[24:28],'little');role=h[60]
  need(magic==b'AD10'and version==1 and member<4 and codec<3 and flag<2 and h[61:64]==b'\0'*3,'HEADER')
  need(n==len(rows)and size<=131072 and stored<=size and stored<=len(blob)-pos,'SEQUENCE_LENGTH')
  body=blob[pos:pos+stored];pos+=stored;need(zlib.crc32(body)==crc,'CRC');kind=KINDS[member]
  if codec==2:
   need(kind=='history'and stored==24 and kind in dictionaries,'CLOCK_DELTA_BASE')
   prior=dictionaries[kind];value=json.loads(prior)
   need((json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()==prior,'CLOCK_BASE_CANONICAL')
   capture=value['result']['runtime']['capture'];keys=('startedHostNs','finishedHostNs','classifiedHostNs')
   need(all(type(capture[k])is int and 0<=capture[k]<2**64 for k in keys),'CLOCK_SOURCE_SHAPE')
   clocks=[int.from_bytes(body[i:i+8],'little')for i in(0,8,16)];need(clocks==sorted(clocks),'CLOCK_ORDER')
   for key,timestamp in zip(keys,clocks):capture[key]=timestamp
   raw=(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
  elif codec:
   prior=dictionaries.get(kind,b'');reader=zlib.decompressobj(-15,zdict=prior)if prior else zlib.decompressobj(-15)
   try:raw=reader.decompress(body,size+1)
   except zlib.error as error:raise ValueError('INDEPENDENT_AD10_DICTIONARY')from error
   need(reader.eof and not reader.unused_data and not reader.unconsumed_tail,'DEFLATE_EOF')
  else:raw=body
  need(len(raw)==size and hashlib.sha256(raw).digest()==h[28:60],'ORIGINAL_SHA')
  if not rows:
   need(kind=='context'and role==255 and flag==0 and size<=4096,'FIRST_CONTEXT')
   context=json.loads(raw);need(type(context)is dict and set(context)=={'format','version','candidateSHA256','profileSHA256','roles'},'CONTEXT_KEYS')
   need(context['format']=='aeris-qualify12-diagnostic-context'and type(context['version'])is int and context['version']==1,'CONTEXT_VERSION')
   need(all(type(context[k])is str and re.fullmatch('[a-f0-9]{64}',context[k])for k in('candidateSHA256','profileSHA256')),'CONTEXT_SHA')
   need(type(context['roles'])is list and len(context['roles'])==len(set(context['roles']))==21 and all(type(r)is str and re.fullmatch('[a-z][a-z0-9-]{0,63}',r)for r in context['roles']),'CONTEXT_ROLES')
   need(context==expected and (json.dumps(context,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()==raw,'EXACT_EXPECTED_CONTEXT')
  else:need(kind!='context'and role<21,'MEMBER_ROLE')
  dictionaries[kind]=raw[-32768:]
  rows.append({'kind':kind,'raw':raw,'failure':bool(flag),'sequence':n,'role':None if not n else context['roles'][role],'offset':start,'encodedBytes':pos-start})
 need(context is not None,'CONTEXT_REQUIRED');return rows

def verify(blob,reference,expected):
 need(type(reference)is dict and set(reference)=={'format','version','path','physicalBytes','physicalSHA256','sequence','kind','role','logicalBytes','logicalSHA256','candidateSHA256','profileSHA256'},'REFERENCE_KEYS')
 need(reference['format']=='aeris-qualify12-diagnostic-prefix'and type(reference['version'])is int and reference['version']==1,'REFERENCE_VERSION')
 need(type(reference['physicalBytes'])is int and len(blob)==reference['physicalBytes']and hashlib.sha256(blob).hexdigest()==reference['physicalSHA256'],'PHYSICAL_JOIN')
 need(reference['candidateSHA256']==expected['candidateSHA256']and reference['profileSHA256']==expected['profileSHA256'],'SOURCE_JOIN')
 rows=decode(blob,expected);sequence=reference['sequence'];need(type(sequence)is int and 0<sequence<len(rows),'SEQUENCE_JOIN');row=rows[sequence]
 need(row['kind']==reference['kind']and row['role']==reference['role'],'ROLE_KIND_JOIN')
 need(type(reference['logicalBytes'])is int and len(row['raw'])==reference['logicalBytes']and hashlib.sha256(row['raw']).hexdigest()==reference['logicalSHA256'],'LOGICAL_JOIN')
 return row['raw']
