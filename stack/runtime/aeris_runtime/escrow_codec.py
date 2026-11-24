"""Finite lossless escrow wire schema. No compression or actor authority."""
from dataclasses import dataclass
import hashlib,json,re,struct,zlib
MAGIC=b'ES20';VERSION=1
HEADER=struct.Struct('>4sBBHII32s32s')
LOGICAL_LIMIT=8192;PHYSICAL_LIMIT=4096
MAX_ENCODED=HEADER.size+128+5+8+14*4+7*4+41+21*65
KEYS={'release','planSHA256','mockOnly','sourceIdentity','remaining','closureRemaining','closingOwners','completed','active','history','exportUsedBytes','previousSHA256','sequence'}
def need(v,code):
 if not v:raise ValueError('ESCROW_CODEC20_'+code)
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def digest(raw):return hashlib.sha256(raw).digest()
def integer(v,maximum,code):need(type(v)is int and 0<=v<=maximum,code);return v
def hashbytes(v):
 need(type(v)is str and re.fullmatch('[a-f0-9]{64}',v)is not None,'SHA256');return bytes.fromhex(v)
@dataclass(frozen=True)
class Context:
 slots:tuple
 owners:tuple
 closing:tuple
 closure:int

def context(plan,owners,closing,closure):
 need(type(plan)is dict and type(plan.get('steps'))is list and (len(plan['steps'])in(15,21) or len(plan['steps'])==6 and plan.get('qualificationScope')=='SHORT_NATIVE_SITL_QUALIFICATION_V1' and tuple(r['id']for r in plan['steps'])==('install','cold-first','cold-second','native-journey','archive-native','short-polygon')),'PLAN21')
 slots=tuple(row['slot']for row in plan['steps']);need(len(set(slots))==len(slots) and all(type(s)is str and re.fullmatch('[mgr][0-9]{3,4}',s)is not None for s in slots),'SOURCE_SLOTS')
 need(type(owners)is dict and len(owners)==14 and type(closing)is dict and len(closing)==7,'SOURCE_VECTORS')
 for vector in(owners,closing):need(all(type(k)is str and re.fullmatch('[a-z_]{1,32}',k)is not None and type(v)is int and 0<v<2**32 for k,v in vector.items()),'SOURCE_VECTOR_BOUNDS')
 integer(closure,2**32-1,'SOURCE_CLOSURE')
 return Context(slots,tuple(sorted(owners.items())),tuple(sorted(closing.items())),closure)

def validate(v,c):
 need(type(c)is Context and (len(c.slots)in(15,21) or c.slots in (('m7201','m7202','m7203','r995','m7204','r996'),('m6201','m6202','m6203','r975','m6204','r976'),('m6801','m6802','m6803','r987','m6804','r988'),('m7001','m7002','m7003','r991','m7004','r992'))) and len(c.owners)==14 and len(c.closing)==7,'EXACT_CONTEXT')
 need(type(v)is dict and set(v)==KEYS,'STATE_SCHEMA')
 for key in('release','planSHA256','sourceIdentity','previousSHA256'):hashbytes(v[key])
 need(type(v['mockOnly'])is bool,'MOCK_BOOL');integer(v['sequence'],2*len(c.slots),'SEQUENCE');integer(v['completed'],len(c.slots),'COMPLETED')
 integer(v['closureRemaining'],c.closure,'CLOSURE');integer(v['exportUsedBytes'],192*2**20,'EXPORT')
 for field,bounds in(('remaining',c.owners),('closingOwners',c.closing)):
  need(type(v[field])is dict and set(v[field])=={k for k,_ in bounds},'VECTOR_KEYS')
  for k,maximum in bounds:integer(v[field][k],maximum,'VECTOR_BOUND')
 history=v['history'];need(type(history)is list and len(history)==v['completed'],'HISTORY')
 for index,row in enumerate(history):
  need(type(row)is dict and set(row)=={'slot','terminalSHA256','ledgerSHA256'}and row['slot']==c.slots[index],'ORDERED_HISTORY')
  hashbytes(row['terminalSHA256']);hashbytes(row['ledgerSHA256'])
 active=v['active']
 if active is not None:
  need(type(active)is dict and set(active)=={'slot','sourceIdentity','entryMetadataBytes','ownerPID'}and v['completed']<len(c.slots) and active['slot']==c.slots[v['completed']],'ACTIVE_SCHEMA')
  need(active['sourceIdentity']==v['sourceIdentity'],'ACTIVE_SOURCE');hashbytes(active['sourceIdentity']);integer(active['entryMetadataBytes'],101*2**20,'ENTRY_METADATA');integer(active['ownerPID'],2**32-1,'OWNER_PID');need(active['ownerPID']>1,'OWNER_PID_POSITIVE')
 return v

def context_digest(c):return digest(canonical({'slots':c.slots,'owners':c.owners,'closing':c.closing,'closure':c.closure}))

def encode(raw,c):
 need(type(raw)is bytes and 0<len(raw)<=LOGICAL_LIMIT,'LOGICAL8K')
 v=validate(json.loads(raw),c);need(canonical(v)==raw,'CANONICAL_ORIGINAL')
 body=b''.join(hashbytes(v[k])for k in('release','planSHA256','sourceIdentity','previousSHA256'))
 body+=bytes((v['sequence'],v['completed'],int(v['mockOnly']),len(v['history']),int(v['active']is not None)))
 body+=struct.pack('>II',v['closureRemaining'],v['exportUsedBytes'])
 body+=b''.join(struct.pack('>I',v[f][k])for f,bounds in(('remaining',c.owners),('closingOwners',c.closing))for k,_ in bounds)
 if v['active']is not None:
  a=v['active'];body+=bytes((c.slots.index(a['slot']),))+hashbytes(a['sourceIdentity'])+struct.pack('>II',a['entryMetadataBytes'],a['ownerPID'])
 for row in v['history']:body+=bytes((c.slots.index(row['slot']),))+hashbytes(row['terminalSHA256'])+hashbytes(row['ledgerSHA256'])
 header=HEADER.pack(MAGIC,VERSION,0,len(body),len(raw),0,digest(raw),context_digest(c));crc=zlib.crc32(header+body)
 encoded=HEADER.pack(MAGIC,VERSION,0,len(body),len(raw),crc,digest(raw),context_digest(c))+body
 need(len(encoded)<=MAX_ENCODED<=PHYSICAL_LIMIT,'DETERMINISTIC_PHYSICAL4K')
 return encoded

def decode(raw,c):
 need(type(raw)is bytes and HEADER.size<=len(raw)<=MAX_ENCODED,'WIRE_BOUND')
 magic,version,flags,n,logical,crc,sha,context_sha=HEADER.unpack_from(raw)
 need(context_sha==context_digest(c),'SOURCE_CONTEXT')
 need(magic==MAGIC and version==VERSION and flags==0 and len(raw)==HEADER.size+n and 0<logical<=LOGICAL_LIMIT,'WIRE_HEADER')
 body=raw[HEADER.size:];need(zlib.crc32(HEADER.pack(magic,version,flags,n,logical,0,sha,context_sha)+body)==crc,'WIRE_CRC')
 at=0
 def take(size):
  nonlocal at
  need(at+size<=len(body),'TORN_FIELD');v=body[at:at+size];at+=size;return v
 def number():return struct.unpack('>I',take(4))[0]
 def slot():
  index=take(1)[0];need(index<len(c.slots),'SLOT_INDEX');return c.slots[index]
 v={k:take(32).hex()for k in('release','planSHA256','sourceIdentity','previousSHA256')}
 seq,completed,mock,count,active=take(5);need(mock in(0,1)and active in(0,1),'BOOLEAN_BYTES')
 v.update(sequence=seq,completed=completed,mockOnly=bool(mock),closureRemaining=number(),exportUsedBytes=number())
 for field,bounds in(('remaining',c.owners),('closingOwners',c.closing)):v[field]={k:number()for k,_ in bounds}
 v['active']=None if not active else{'slot':slot(),'sourceIdentity':take(32).hex(),'entryMetadataBytes':number(),'ownerPID':number()}
 v['history']=[{'slot':slot(),'terminalSHA256':take(32).hex(),'ledgerSHA256':take(32).hex()}for _ in range(count)]
 need(at==len(body),'TRAILING_FIELDS');validate(v,c);logical_raw=canonical(v)
 need(len(logical_raw)==logical and digest(logical_raw)==sha,'LOGICAL_ORIGINAL_SHA')
 need(encode(logical_raw,c)==raw,'UNIQUE_WIRE_REPRESENTATION')
 return logical_raw
